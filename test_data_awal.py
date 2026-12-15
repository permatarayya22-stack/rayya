"""Uji data awal: database kosong terisi otomatis + simulasi multi-periode.

Cakupan:
1. `app.py` / `logic.bootstrap()` pada database yang BELUM ADA membuat berkas
   SQLite lengkap: semua tabel inti + indeks unik parsial `uq_bayar_aktif`
   (`WHERE dibatalkan = 0`).
2. 25 kamar standar (Tipe A/B/C) langsung tersedia.
3. Simulasi multi-periode dimuat otomatis (Okt-Des 2026) dengan transaksi
   aktif, transaksi dibatalkan lengkap alasan + jejak audit, tagihan
   terlambat, dan akun menunggu verifikasi.
4. Bootstrap bersifat idempoten: dipanggil dua kali tidak menggandakan data.
5. Lapisan `data_awal.py` dan `seed_transaksi.py` di root memakai data yang
   sama dengan paket `kospace`.
"""

from __future__ import annotations

import sqlite3

import pytest

from kospace import db, logic

import data_awal
import seed_transaksi


@pytest.fixture()
def db_kosong(tmp_path, monkeypatch):
    """Database yang benar-benar belum ada (tidak ada berkas, tidak ada tabel)."""
    db_path = tmp_path / "kosong" / "kospace.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    monkeypatch.setattr(db, "DB_PATH", db_path, raising=False)
    db.set_actor(None)
    return db_path


def _tabel(path) -> set[str]:
    conn = sqlite3.connect(path)
    try:
        return {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' "
                "AND name NOT LIKE 'sqlite_%'"
            )
        }
    finally:
        conn.close()


def _indeks(path) -> set[str]:
    conn = sqlite3.connect(path)
    try:
        return {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type = 'index' "
                "AND name NOT LIKE 'sqlite_%'"
            )
        }
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 1. Skema lengkap dari nol
# ---------------------------------------------------------------------------
def test_bootstrap_dari_nol_membuat_tabel_lengkap(db_kosong):
    assert not db_kosong.exists(), "prasyarat: database belum ada"

    logic.bootstrap()

    assert db_kosong.exists()
    assert set(data_awal.KEBUTUHAN_TABEL) <= _tabel(db_kosong)


def test_bootstrap_dari_nol_membuat_indeks_unik_parsial(db_kosong):
    logic.bootstrap()

    assert "uq_bayar_aktif" in _indeks(db_kosong)

    conn = sqlite3.connect(db_kosong)
    try:
        sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type = 'index' AND name = 'uq_bayar_aktif'"
        ).fetchone()[0]
    finally:
        conn.close()
    assert "UNIQUE" in sql.upper()
    assert "WHERE dibatalkan = 0" in sql


def test_bootstrap_dari_nol_membuat_25_kamar_standar(db_kosong):
    logic.bootstrap()

    kamar = db.list_kamar()
    assert len(kamar) == 25
    tipe = {k["tipe"] for k in kamar}
    assert tipe == {"Tipe A", "Tipe B", "Tipe C"}
    nomor = {k["nomor_kamar"] for k in kamar}
    assert {"A01", "A05", "B01", "B10", "C01", "C10"} <= nomor


# ---------------------------------------------------------------------------
# 2. Simulasi multi-periode otomatis
# ---------------------------------------------------------------------------
def test_bootstrap_dari_nol_memuat_simulasi_multi_periode(db_kosong):
    logic.bootstrap()

    assert db.count_table("penghuni") > 0
    assert db.count_table("sewa") > 0
    assert db.count_table("pembayaran") > 0

    with db.connection() as conn:
        periode = conn.execute(
            "SELECT DISTINCT periode_tahun, periode_bulan FROM pembayaran "
            "WHERE dibatalkan = 0 ORDER BY periode_tahun, periode_bulan"
        ).fetchall()
    assert [(r[0], r[1]) for r in periode] == [(2026, 10), (2026, 11), (2026, 12)]


def test_simulasi_memuat_transaksi_dibatalkan_dengan_jejak_audit(db_kosong):
    logic.bootstrap()

    with db.connection() as conn:
        batal_bayar = conn.execute(
            "SELECT * FROM pembayaran WHERE dibatalkan = 1"
        ).fetchall()
        batal_sewa = conn.execute("SELECT * FROM sewa WHERE dibatalkan = 1").fetchall()

    assert batal_bayar and batal_sewa
    for row in list(batal_bayar) + list(batal_sewa):
        assert row["alasan_batal"], "transaksi batal wajib punya alasan"
        assert row["dibatalkan_oleh"], "transaksi batal wajib punya jejak pelaku"
        assert row["dibatalkan_pada"], "transaksi batal wajib punya jejak waktu"


def test_simulasi_memuat_tagihan_terlambat_dan_kamar_kosong(db_kosong):
    logic.bootstrap()
    rekap = logic.rekap_bisnis(11, 2026)

    assert rekap["tagihan_terlambat"] >= 1, "harus ada bahan prioritas tindak lanjut"
    assert rekap["nominal_terlambat"] > 0
    assert rekap["ditempati"] > 0 and rekap["tersedia"] > 0
    assert rekap["total_kamar"] == 25


def test_rekap_simulasi_periode_pertama_sampai_terakhir_valid(db_kosong):
    logic.bootstrap()

    okt = logic.rekap_bisnis(10, 2026)
    nov = logic.rekap_bisnis(11, 2026)
    des = logic.rekap_bisnis(12, 2026)
    assert okt["pendapatan_periode"] > 0
    assert nov["pendapatan_periode"] > 0
    assert des["pendapatan_periode"] > 0
    # Data simulasi sengaja menanjak agar dashboard punya cerita bisnis.
    assert okt["pendapatan_periode"] < nov["pendapatan_periode"] < des["pendapatan_periode"]


# ---------------------------------------------------------------------------
# 3. Idempoten
# ---------------------------------------------------------------------------
def test_bootstrap_dua_kali_tidak_menggandakan_data(db_kosong):
    logic.bootstrap()
    pertama = {t: db.count_table(t) for t in ("kamar", "penghuni", "sewa", "pembayaran")}

    logic.bootstrap()
    kedua = {t: db.count_table(t) for t in ("kamar", "penghuni", "sewa", "pembayaran")}

    assert kedua == pertama


# ---------------------------------------------------------------------------
# 4. Lapisan root `data_awal.py` / `seed_transaksi.py`
# ---------------------------------------------------------------------------
def test_data_awal_bootstrap_database_mengisi_database_kosong(db_kosong):
    info = data_awal.bootstrap_database()

    assert "uq_bayar_aktif" in info["indeks"]
    assert set(data_awal.KEBUTUHAN_TABEL) <= set(info["tabel"])
    assert info["kamar"] == 25
    assert info["periode"] == [(2026, 10), (2026, 11), (2026, 12)]
    assert info["pembayaran_dibatalkan"] >= 1
    assert info["sewa_dibatalkan"] >= 1


def test_seed_transaksi_ringkasan_sama_dengan_database(db_kosong):
    logic.bootstrap()
    ringkas = seed_transaksi.ringkasan_simulasi()

    assert ringkas["kamar"] == db.count_table("kamar")
    assert ringkas["pembayaran"] == db.count_table("pembayaran")
    assert [p["bulan"] for p in ringkas["periode"]] == [10, 11, 12]
    assert all(p["nominal"] > 0 for p in ringkas["periode"])


def test_muat_simulasi_ulang_menghasilkan_angka_sama(db_kosong):
    logic.bootstrap()
    sebelum = logic.rekap_bisnis(11, 2026)["pendapatan_periode"]

    seed_transaksi.muat_simulasi()  # seed_demo() memuat ulang dari nol
    sesudah = logic.rekap_bisnis(11, 2026)["pendapatan_periode"]
    assert sesudah == sebelum
