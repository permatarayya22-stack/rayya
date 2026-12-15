"""Uji transaksi: pencatatan, pembatalan lunak (soft-cancel), dan jejak audit.

Cakupan (U02 & U06):
1. Pencatatan sewa & pembayaran menyimpan pembuat transaksi.
2. Pembatalan TIDAK menghapus baris; menyimpan pembuat, pembatal, waktu,
   dan alasan wajib.
3. Pembatalan sewa otomatis mengembalikan kamar ke status Tersedia.
4. Transaksi yang dibatalkan tidak dihitung sebagai pendapatan.
5. Alasan pembatalan wajib; tanpa alasan ditolak dan data utuh.
"""

from __future__ import annotations

import sqlite3

import pytest

from kospace import auth, db, logic

from conftest import jumlah_baris as _jumlah


def _row(path, sql: str, params: tuple = ()) -> tuple | None:
    conn = sqlite3.connect(path)
    try:
        return conn.execute(sql, params).fetchone()
    finally:
        conn.close()


def _hitung(path, sql: str, params: tuple = ()) -> int:
    conn = sqlite3.connect(path)
    try:
        return conn.execute(sql, params).fetchone()[0]
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 1. Pencatatan menyimpan pembuat
# ---------------------------------------------------------------------------
def test_create_sewa_menyimpan_pembuat(app_env, login):
    login("admin.uji")
    # B03 sedang dipakai S003 (2026-12-01..2027-02-28) -> mulai setelahnya.
    baru = logic.create_sewa("P002", "K003", "2027-03-01", "2027-05-31", 2_000_000)
    row = db.get_sewa(baru)
    assert row["dibuat_oleh"] == "admin.uji"
    assert row["dibuat_pada"]
    assert row["dibatalkan"] == 0


def test_create_pembayaran_menyimpan_pembuat(app_env, login):
    login("admin.uji")
    baru = logic.create_pembayaran("S001", 12, 2026, "2026-12-03", 1_500_000)
    row = db.get_pembayaran(baru)
    assert row["dibuat_oleh"] == "admin.uji"
    assert row["dibuat_pada"]
    assert row["dibatalkan"] == 0


# ---------------------------------------------------------------------------
# 2. Soft-cancel pembayaran
# ---------------------------------------------------------------------------
def test_cancel_pembayaran_tidak_menghapus_baris(app_env, login):
    login("admin.uji")
    sebelum = _hitung(app_env["path"], "SELECT COUNT(*) FROM pembayaran")

    hasil = logic.cancel_pembayaran("BY001", "Transfer ganda, dikoreksi Admin")

    sesudah = _hitung(app_env["path"], "SELECT COUNT(*) FROM pembayaran")
    assert sesudah == sebelum, "pembatalan tidak boleh menghapus baris"

    row = db.get_pembayaran("BY001")
    assert row is not None
    assert row["dibatalkan"] == 1
    assert row["alasan_batal"] == "Transfer ganda, dikoreksi Admin"
    assert row["dibuat_oleh"] == "admin.uji"
    assert row["dibatalkan_oleh"] == "admin.uji"
    assert row["dibatalkan_pada"]

    assert hasil["id_pembayaran"] == "BY001"
    assert hasil["alasan"] == "Transfer ganda, dikoreksi Admin"
    assert hasil["dibatalkan_oleh"] == "admin.uji"


def test_cancel_pembayaran_wajib_alasan(app_env, login):
    login("admin.uji")
    with pytest.raises(logic.BusinessError) as info:
        logic.cancel_pembayaran("BY001", "   ")
    assert "alasan" in str(info.value).lower()
    assert db.get_pembayaran("BY001")["dibatalkan"] == 0


def test_cancel_pembayaran_dua_kali_ditolak(app_env, login):
    login("admin.uji")
    logic.cancel_pembayaran("BY001", "Salah input nominal")
    with pytest.raises(logic.BusinessError):
        logic.cancel_pembayaran("BY001", "Salah input nominal lagi")


# ---------------------------------------------------------------------------
# 3. Soft-cancel sewa + kamar kembali Tersedia
# ---------------------------------------------------------------------------
def test_cancel_sewa_membebaskan_kamar(app_env, login):
    """S003 belum punya pembayaran, jadi bisa dibatalkan dan kamar dibebaskan."""
    login("admin.uji")
    sebelum = _hitung(app_env["path"], "SELECT COUNT(*) FROM sewa")
    assert db.get_kamar("K003")["status"] == "Ditempati"

    hasil = logic.cancel_sewa("S003", "Penyewa mengundurkan diri sebelum menempati")

    assert _hitung(app_env["path"], "SELECT COUNT(*) FROM sewa") == sebelum
    row = db.get_sewa("S003")
    assert row["dibatalkan"] == 1
    assert row["alasan_batal"] == "Penyewa mengundurkan diri sebelum menempati"
    assert row["dibatalkan_oleh"] == "admin.uji"
    assert row["dibatalkan_pada"]
    assert row["dibuat_oleh"] == "admin.uji"

    # Kamar otomatis kembali Tersedia (U06)
    assert db.get_kamar("K003")["status"] == "Tersedia"
    assert hasil["status_kamar"] == "Tersedia"
    assert hasil["kamar"] == "B03"


def test_cancel_sewa_wajib_alasan(app_env, login):
    login("admin.uji")
    with pytest.raises(logic.BusinessError) as info:
        logic.cancel_sewa("S002", "")
    assert "alasan" in str(info.value).lower()
    assert db.get_sewa("S002")["dibatalkan"] == 0


def test_cancel_sewa_ditolak_bila_ada_pembayaran_aktif(app_env, login):
    """Sewa yang sudah dibayar tidak boleh dibatalkan tanpa jejak koreksi dulu."""
    login("admin.uji")
    with pytest.raises(logic.BusinessError) as info:
        logic.cancel_sewa("S001", "coba batalkan padahal sudah ada pembayaran")
    assert "pembayaran" in str(info.value).lower()
    assert db.get_sewa("S001")["dibatalkan"] == 0


# ---------------------------------------------------------------------------
# 4. Transaksi dibatalkan keluar dari perhitungan
# ---------------------------------------------------------------------------
def test_pembayaran_dibatalkan_tidak_dihitung_pendapatan(app_env, login):
    login("admin.uji")
    sebelum = logic.rekap_bisnis(11, 2026)["pendapatan_periode"]
    assert sebelum == 3_000_000  # BY002 (S001 Nov) + BY003 (S002 Nov)

    logic.cancel_pembayaran("BY002", "Transfer tidak masuk rekening")
    sesudah = logic.rekap_bisnis(11, 2026)["pendapatan_periode"]

    assert sesudah == sebelum - 1_500_000
    assert sesudah == 1_500_000


def test_sewa_dibatalkan_tidak_membuat_tagihan_palsu(app_env, login):
    login("admin.uji")
    assert [b for b in logic.build_bills() if b["id_sewa"] == "S003"], "harus ada tagihan awal"
    logic.cancel_sewa("S003", "Batal sebelum menempati")

    tagihan = [b for b in logic.build_bills() if b["id_sewa"] == "S003"]
    assert tagihan == [], "sewa yang dibatalkan tidak boleh menghasilkan tagihan"


def test_jejak_pembatalan_muncul_di_riwayat(app_env, login):
    login("admin.uji")
    logic.cancel_pembayaran("BY003", "Bukti transfer tidak valid")

    peristiwa = [e for e in logic.timeline_events() if e["jenis"] == "Pembayaran dibatalkan"]
    assert peristiwa, "pembatalan harus muncul di linimasa"
    teks = " ".join(e["keterangan"] for e in peristiwa)
    assert "admin.uji" in teks
    assert "Bukti transfer tidak valid" in teks


def test_penghuni_tertaut_akun_tidak_bisa_dihapus(app_env, login):
    """Penghuni yang masih punya akun portal tidak boleh dihapus.

    Tabel `users` dapat berada di database terpisah (Postgres) sehingga tidak
    ada FK yang melindungi `users.penghuni_id`. Tanpa pemeriksaan di lapisan
    logika, penghapusan penghuni akan menyisakan `penghuni_id` yang menunjuk
    baris yang sudah tidak ada.
    """
    login("admin.uji")
    # P001 tertaut ke akun `penghuni.uji` (lihat fixture conftest).
    with pytest.raises(logic.BusinessError) as exc:
        logic.delete_penghuni_aman("P001")
    assert "penghuni.uji" in str(exc.value)

    # Penghuni tanpa akun tetap boleh dihapus.
    sebelum = _jumlah(app_env["path"])
    logic.delete_penghuni_aman("P003")
    sesudah = _jumlah(app_env["path"])
    assert sesudah["penghuni"] == sebelum["penghuni"] - 1


# ---------------------------------------------------------------------------
# 5. Pembayaran ulang pada periode yang SAMA setelah pembatalan (U02)
# ---------------------------------------------------------------------------
def test_bayar_ulang_periode_sama_setelah_dibatalkan(app_env, login):
    """Periode yang sama boleh dibayar lagi setelah pembayaran lama dibatalkan."""
    login("admin.uji")
    # BY002 = S001 periode November 2026 (aktif).
    with pytest.raises(logic.BusinessError) as info:
        logic.create_pembayaran("S001", 11, 2026, "2026-11-10", 1_500_000)
    assert "sudah memiliki pembayaran" in str(info.value).lower()

    # Batalkan pembayaran lama -> baris tetap ada (soft-cancel).
    logic.cancel_pembayaran("BY002", "Transfer ganda, dikoreksi Admin")
    assert db.get_pembayaran("BY002")["dibatalkan"] == 1

    # Pembayaran ulang untuk periode yang sama kini DITERIMA.
    baru = logic.create_pembayaran("S001", 11, 2026, "2026-11-12", 1_500_000)
    assert baru != "BY002"
    row = db.get_pembayaran(baru)
    assert row["dibatalkan"] == 0
    assert row["periode_bulan"] == 11 and row["periode_tahun"] == 2026
    assert row["nominal"] == 1_500_000
    assert row["dibuat_oleh"] == "admin.uji"

    # Rekap kembali menghitung pembayaran baru; baris lama tetap terjejak.
    rekap = logic.rekap_bisnis(11, 2026)
    assert rekap["pendapatan_periode"] == 3_000_000
    assert rekap["transaksi_periode"] == 2
    assert rekap["jumlah_batal_bayar"] >= 1
    assert _hitung(app_env["path"], "SELECT COUNT(*) FROM pembayaran") == 4


def test_indeks_unik_parsial_hanya_untuk_pembayaran_aktif(app_env, login):
    """`uq_bayar_aktif` mencegah duplikat aktif, tetapi mengizinkan baris batal."""
    login("admin.uji")
    logic.cancel_pembayaran("BY001", "Salah input nominal")
    # Baris batal tetap ada di tabel -> dua baris untuk S001/Oktober 2026.
    assert _hitung(
        app_env["path"],
        "SELECT COUNT(*) FROM pembayaran WHERE id_sewa = 'S001' "
        "AND periode_bulan = 10 AND periode_tahun = 2026",
    ) == 1

    # Pembayaran aktif pengganti untuk periode yang sama.
    baru = logic.create_pembayaran("S001", 10, 2026, "2026-10-07", 1_500_000)
    assert _hitung(
        app_env["path"],
        "SELECT COUNT(*) FROM pembayaran WHERE id_sewa = 'S001' "
        "AND periode_bulan = 10 AND periode_tahun = 2026 AND dibatalkan = 0",
    ) == 1
    assert _hitung(
        app_env["path"],
        "SELECT COUNT(*) FROM pembayaran WHERE id_sewa = 'S001' "
        "AND periode_bulan = 10 AND periode_tahun = 2026",
    ) == 2

    # Duplikat aktif (BY001 tetap aktif) tetap ditolak di lapisan logika.
    with pytest.raises(logic.BusinessError):
        logic.create_pembayaran("S001", 10, 2026, "2026-10-08", 1_500_000)
    assert db.get_pembayaran(baru)["dibatalkan"] == 0
