"""Uji laporan: rekap dashboard, KPI periode vs kondisi kini, dan CSV.

Cakupan (U07-U11):
1. KPI periode berubah mengikuti filter bulan/tahun.
2. KPI kondisi kini TIDAK berubah mengikuti filter periode.
3. Transaksi yang dibatalkan tidak dihitung sebagai pendapatan aktif.
4. Periode kosong / pembanding nol tidak menyebabkan ZeroDivisionError dan
   tidak mengarang persentase.
5. Angka dashboard dan CSV berasal dari satu fungsi rekap (identik 100%).
"""

from __future__ import annotations

import pytest

from kospace import logic


# ---------------------------------------------------------------------------
# 1. KPI periode mengikuti filter
# ---------------------------------------------------------------------------
def test_kpi_periode_mengikuti_filter_bulan(app_env):
    okt = logic.rekap_bisnis(10, 2026)
    nov = logic.rekap_bisnis(11, 2026)
    des = logic.rekap_bisnis(12, 2026)

    assert okt["pendapatan_periode"] == 1_500_000   # BY001
    assert nov["pendapatan_periode"] == 3_000_000   # BY002 + BY003
    assert des["pendapatan_periode"] == 0           # belum ada pembayaran Desember

    assert okt["transaksi_periode"] == 1
    assert nov["transaksi_periode"] == 2
    assert des["transaksi_periode"] == 0


def test_label_periode_pada_rekap(app_env):
    rekap = logic.rekap_bisnis(11, 2026)
    assert rekap["periode_bulan"] == 11
    assert rekap["periode_tahun"] == 2026
    assert "November" in rekap["periode_label"]
    assert "Oktober" in rekap["pembanding_label"]


def test_sewa_baru_dihitung_per_periode(app_env):
    # S001 mulai Oktober, S002 mulai November, S003 mulai Desember
    assert logic.rekap_bisnis(10, 2026)["sewa_baru_periode"] == 1
    assert logic.rekap_bisnis(11, 2026)["sewa_baru_periode"] == 1
    assert logic.rekap_bisnis(12, 2026)["sewa_baru_periode"] == 1


# ---------------------------------------------------------------------------
# 2. KPI kondisi kini tidak terpengaruh filter
# ---------------------------------------------------------------------------
def test_kpi_kondisi_kini_tidak_berubah_oleh_filter(app_env):
    okt = logic.rekap_bisnis(10, 2026)
    des = logic.rekap_bisnis(12, 2026)

    for kunci in ("okupansi", "ditempati", "tersedia", "total_kamar"):
        assert okt[kunci] == des[kunci], f"{kunci} tidak boleh berubah oleh filter periode"


def test_okupansi_dihitung_dari_kamar_terisi(app_env):
    rekap = logic.rekap_bisnis(11, 2026)
    assert rekap["total_kamar"] == 3
    assert rekap["ditempati"] == 3      # K001, K002, K003 semuanya terisi
    assert rekap["tersedia"] == 0
    assert rekap["okupansi"] == 100.0


def test_okupansi_berubah_setelah_sewa_dibatalkan(app_env, login):
    """Okupansi adalah kondisi kini: pembatalan langsung menurunkannya."""
    login("admin.uji")
    sebelum = logic.rekap_bisnis(11, 2026)["okupansi"]
    logic.cancel_sewa("S003", "Batal sebelum menempati")
    sesudah = logic.rekap_bisnis(11, 2026)["okupansi"]

    assert sebelum == 100.0
    assert sesudah < sebelum
    assert sesudah == pytest.approx(66.67, abs=0.01)


# ---------------------------------------------------------------------------
# 3. Pembatalan tidak dihitung
# ---------------------------------------------------------------------------
def test_pendapatan_mengecualikan_transaksi_dibatalkan(app_env, login):
    login("admin.uji")
    total_aktif = logic.rekap_bisnis(11, 2026)["pendapatan_periode"]
    assert total_aktif == 3_000_000

    logic.cancel_pembayaran("BY002", "Transfer ganda")
    rekap = logic.rekap_bisnis(11, 2026)

    assert rekap["pendapatan_periode"] == 1_500_000
    assert rekap["transaksi_periode"] == 1
    assert rekap["jumlah_batal_bayar"] >= 1
    assert rekap["nominal_batal_bayar"] >= 1_500_000


# ---------------------------------------------------------------------------
# 4. Periode kosong & pembanding nol
# ---------------------------------------------------------------------------
def test_periode_kosong_tidak_error(app_env):
    rekap = logic.rekap_bisnis(1, 2020)
    assert rekap["pendapatan_periode"] == 0
    assert rekap["transaksi_periode"] == 0
    assert rekap["sewa_baru_periode"] == 0


def test_pembanding_nol_tidak_mengarang_persentase(app_env):
    """Periode tanpa data & pembanding nol -> pertumbuhan None, bukan 0% atau error."""
    rekap = logic.rekap_bisnis(1, 2020)
    assert rekap["pendapatan_periode"] == 0
    assert rekap["pendapatan_pembanding"] == 0
    assert rekap["pertumbuhan_pendapatan"] is None
    assert rekap["pertumbuhan_sewa"] is None


def test_pertumbuhan_dihitung_terhadap_bulan_sebelumnya(app_env):
    # November 2026 = 3.000.000; Oktober 2026 = 1.500.000 -> +100%
    rekap = logic.rekap_bisnis(11, 2026)
    assert rekap["pendapatan_pembanding"] == 1_500_000
    assert rekap["pertumbuhan_pendapatan"] == pytest.approx(100.0, abs=0.1)


def test_pembanding_memakai_bulan_penuh_sebelumnya(app_env):
    assert logic._periode_sebelumnya(1, 2026) == (12, 2025)
    assert logic._periode_sebelumnya(11, 2026) == (10, 2026)


# ---------------------------------------------------------------------------
# 5. Dashboard <-> CSV identik
# ---------------------------------------------------------------------------
def test_csv_dibangun_dari_rekap_yang_sama(app_env):
    for bulan in (10, 11, 12):
        rekap = logic.rekap_bisnis(bulan, 2026)
        baris = logic.rekap_csv_rows(rekap)
        assert baris, f"CSV periode {bulan} kosong"

        peta = {b["Keterangan"]: b["Nilai"] for b in baris}
        assert peta["Pendapatan diterima (Rp)"] == rekap["pendapatan_periode"]
        assert peta["Jumlah transaksi pembayaran"] == rekap["transaksi_periode"]
        assert peta["Okupansi (%)"] == round(rekap["okupansi"], 2)
        assert peta["Kamar tersedia"] == rekap["tersedia"]


def test_csv_kolom_lengkap(app_env):
    rekap = logic.rekap_bisnis(11, 2026)
    baris = logic.rekap_csv_rows(rekap)
    for b in baris:
        assert set(b) == {"Bagian", "Keterangan", "Nilai"}


def test_csv_mencerminkan_pembatalan(app_env, login):
    login("admin.uji")
    sebelum = {b["Keterangan"]: b["Nilai"] for b in logic.rekap_csv_rows(logic.rekap_bisnis(11, 2026))}
    logic.cancel_pembayaran("BY003", "Bukti transfer tidak valid")
    sesudah = {b["Keterangan"]: b["Nilai"] for b in logic.rekap_csv_rows(logic.rekap_bisnis(11, 2026))}

    assert sesudah["Pendapatan diterima (Rp)"] == sebelum["Pendapatan diterima (Rp)"] - 1_500_000
    assert sesudah["Jumlah transaksi pembayaran"] == sebelum["Jumlah transaksi pembayaran"] - 1
    assert sesudah["Pembayaran dibatalkan (jumlah)"] == sebelum["Pembayaran dibatalkan (jumlah)"] + 1


# ---------------------------------------------------------------------------
# Prioritas tindak lanjut (U10)
# ---------------------------------------------------------------------------
def test_prioritas_tindak_lanjut_tersedia(app_env):
    rekap = logic.rekap_bisnis(11, 2026)
    assert isinstance(rekap["prioritas"], list)
    assert rekap["prioritas"], "harus ada daftar prioritas tindak lanjut"


def test_prioritas_memuat_tagihan_terlambat(app_env):
    rekap = logic.rekap_bisnis(11, 2026)
    jenis = {p.get("Jenis") for p in rekap["prioritas"]}
    assert "Tagihan terlambat" in jenis
    terlambat = [p for p in rekap["prioritas"] if p["Jenis"] == "Tagihan terlambat"]
    assert all(p["Prioritas"].startswith("1") for p in terlambat), "tagihan terlambat harus paling urgent"


# ---------------------------------------------------------------------------
# Konsistensi dashboard_metrics (kompatibilitas)
# ---------------------------------------------------------------------------
def test_dashboard_metrics_konsisten_dengan_rekap(app_env):
    rekap = logic.rekap_bisnis(11, 2026)
    metrik = logic.dashboard_metrics(11, 2026)

    assert metrik["pendapatan_periode"] == rekap["pendapatan_periode"]
    assert metrik["okupansi"] == rekap["okupansi"]
    assert metrik["total_kamar"] == rekap["total_kamar"]
