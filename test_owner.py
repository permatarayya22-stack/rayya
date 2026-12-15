"""Uji sudut pandang Owner: kartu KPI, prioritas tindak lanjut, dan CSV.

Berkas ini menguji lapisan `laporan_owner.py` yang dipakai dashboard Owner
(baca-saja). Semua angka harus berasal dari SATU objek rekap sehingga kartu
KPI, tabel, dan berkas CSV identik 100% (U11).

Cakupan:
1. Kartu KPI memuat KPI periode & KPI kondisi kini dengan nilai yang benar.
2. Owner boleh melihat laporan/ekspor, tetapi TIDAK boleh menulis data.
3. CSV Owner identik dengan nilai kartu KPI (tanpa hitung ulang).
4. Daftar prioritas tindak lanjut tersedia dan memuat tagihan terlambat.
5. Nama berkas CSV deskriptif dan aman.
"""

from __future__ import annotations

import csv
import io

import pytest

from kospace import auth

import laporan
import laporan_owner


# ---------------------------------------------------------------------------
# 1. Kartu KPI
# ---------------------------------------------------------------------------
def test_kartu_kpi_owner_mengikuti_periode(app_env):
    kartu = {k["kunci"]: k for k in laporan_owner.kartu_kpi(11, 2026)}

    assert kartu["pendapatan_periode"]["nilai"] == 3_000_000
    assert kartu["transaksi_periode"]["nilai"] == 2
    assert kartu["sewa_baru_periode"]["nilai"] == 1
    assert kartu["pertumbuhan_pendapatan"]["nilai"] == pytest.approx(100.0, abs=0.1)
    assert kartu["pendapatan_periode"]["jenis"] == "periode"
    assert kartu["okupansi"]["jenis"] == "kondisi"


def test_kartu_kpi_kondisi_kini_sama_untuk_semua_periode(app_env):
    okt = {k["kunci"]: k["nilai"] for k in laporan_owner.kartu_kpi(10, 2026)}
    des = {k["kunci"]: k["nilai"] for k in laporan_owner.kartu_kpi(12, 2026)}
    for kunci in ("okupansi", "tersedia", "tagihan_terlambat", "tagihan_belum"):
        assert kunci in okt, f"kartu kondisi '{kunci}' harus ada"
        assert okt[kunci] == des[kunci], f"{kunci} tidak boleh berubah oleh filter periode"


def test_ringkasan_owner_identik_dengan_rekap_bisnis(app_env):
    a = laporan_owner.ringkasan_owner(11, 2026)
    b = laporan.rekap_bisnis(11, 2026)
    # `dihitung_pada` adalah cap waktu; semua angka harus identik.
    a.pop("dihitung_pada", None)
    b.pop("dihitung_pada", None)
    assert a == b


# ---------------------------------------------------------------------------
# 2. Hak lihat & ekspor Owner
# ---------------------------------------------------------------------------
def test_owner_boleh_melihat_laporan_dan_ekspor(app_env, login):
    login("owner.uji")
    assert auth.can_view_reports() is True
    assert auth.can_export() is True
    laporan_owner.pastikan_boleh_ekspor()  # tidak boleh melempar


def test_penghuni_ditolak_ekspor_laporan(app_env, login):
    login("penghuni.uji")
    assert auth.can_export() is False
    with pytest.raises(auth.AuthorizationError):
        laporan_owner.csv_owner(11, 2026)


def test_owner_tidak_bisa_menulis_lewat_laporan_owner(app_env, login):
    login("owner.uji")
    with pytest.raises(auth.AuthorizationError):
        auth.require_operational("Mencatat pembayaran")
    assert auth.can_manage_operational() is False


# ---------------------------------------------------------------------------
# 3. CSV identik dengan kartu KPI (U11)
# ---------------------------------------------------------------------------
def test_csv_owner_identik_dengan_kartu_kpi(app_env, login):
    login("owner.uji")
    for bulan in (10, 11, 12):
        rekap = laporan_owner.ringkasan_owner(bulan, 2026)
        kartu = {k["kunci"]: k["nilai"] for k in laporan_owner.kartu_kpi(bulan, 2026)}
        pembaca = list(csv.DictReader(io.StringIO(laporan_owner.csv_owner(bulan, 2026))))
        peta = {b["Keterangan"]: b["Nilai"] for b in pembaca}

        assert float(peta["Pendapatan diterima (Rp)"]) == kartu["pendapatan_periode"]
        assert int(peta["Jumlah transaksi pembayaran"]) == kartu["transaksi_periode"]
        assert float(peta["Okupansi (%)"]) == round(kartu["okupansi"], 2)
        assert int(peta["Kamar tersedia"]) == kartu["tersedia"]
        assert rekap["pendapatan_periode"] == kartu["pendapatan_periode"]


def test_csv_owner_kolom_lengkap(app_env, login):
    login("owner.uji")
    pembaca = list(csv.DictReader(io.StringIO(laporan_owner.csv_owner(11, 2026))))
    assert pembaca
    for baris in pembaca:
        assert set(baris) == {"Bagian", "Keterangan", "Nilai"}


def test_csv_owner_periode_kosong_tetap_valid(app_env, login):
    login("owner.uji")
    pembaca = list(csv.DictReader(io.StringIO(laporan_owner.csv_owner(1, 2020))))
    peta = {b["Keterangan"]: b["Nilai"] for b in pembaca}
    assert float(peta["Pendapatan diterima (Rp)"]) == 0


# ---------------------------------------------------------------------------
# 4. Prioritas tindak lanjut
# ---------------------------------------------------------------------------
def test_prioritas_tindak_lanjut_owner_tersedia(app_env):
    daftar = laporan_owner.prioritas_tindak_lanjut(11, 2026)
    assert isinstance(daftar, list) and daftar
    jenis = {p.get("Jenis") for p in daftar}
    assert "Tagihan terlambat" in jenis


def test_prioritas_owner_sama_dengan_rekap(app_env):
    assert (
        laporan_owner.prioritas_tindak_lanjut(11, 2026)
        == laporan_owner.ringkasan_owner(11, 2026)["prioritas"]
    )


# ---------------------------------------------------------------------------
# 5. Nama berkas CSV
# ---------------------------------------------------------------------------
def test_nama_berkas_csv_deskriptif(app_env):
    assert laporan_owner.nama_berkas_csv(12, 2026) == "rekap-kospace-2026-12.csv"
    nama = laporan_owner.nama_berkas_csv()
    assert nama.startswith("rekap-kospace-") and nama.endswith(".csv")
