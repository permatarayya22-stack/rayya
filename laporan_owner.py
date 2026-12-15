"""laporan_owner.py - tampilan & ekspor laporan untuk peran Owner (baca-saja).

Owner hanya boleh melihat laporan dan mengunduh CSV; tidak boleh menulis data
operasional. Berkas ini adalah lapisan tipis di root yang memakai ulang
`laporan.py` / `kospace.logic` tanpa menghitung ulang apa pun:

  * `ringkasan_owner(bulan, tahun)`  - satu objek rekap utuh untuk dashboard
  * `kartu_kpi(bulan, tahun)`        - daftar kartu (label, nilai, keterangan)
  * `prioritas_tindak_lanjut(...)`   - daftar prioritas yang bisa ditindaklanjuti
  * `csv_owner(bulan, tahun)`        - teks CSV (siap untuk `st.download_button`)
  * `nama_berkas_csv(bulan, tahun)`  - nama berkas CSV yang ramah pengguna
  * `pastikan_boleh_ekspor()`        - menolak selain Owner/Admin yang berhak

Semua angka berasal dari SATU fungsi `kospace.logic.rekap_bisnis` sehingga
kartu KPI, tabel, grafik, dan CSV dijamin identik (U11).
"""

from __future__ import annotations

from kospace import auth as _auth
from kospace import logic as _logic

from kospace.auth import AuthorizationError  # noqa: F401
from kospace.logic import (  # noqa: F401
    _periode_sebelumnya,
    _persen,
    rekap_bisnis,
    rekap_csv_rows,
)

# ---------------------------------------------------------------------------
# Alias agar mudah dicari dari berkas root
# ---------------------------------------------------------------------------
laporan = _logic


def ringkasan_owner(bulan: int | None = None, tahun: int | None = None) -> dict:
    """Rekap lengkap untuk dashboard Owner pada periode terpilih."""
    return rekap_bisnis(bulan, tahun)


def kartu_kpi(bulan: int | None = None, tahun: int | None = None) -> list[dict]:
    """Susun kartu KPI dari rekap yang sama, dipisah periode vs kondisi kini.

    Setiap kartu berisi: `kunci`, `judul`, `nilai`, `jenis` ('periode' atau
    'kondisi'), dan `keterangan`. Nilai `pertumbuhan_*` boleh `None` bila
    pembanding nol (bukan ZeroDivisionError).
    """
    r = rekap_bisnis(bulan, tahun)
    return [
        {
            "kunci": "pendapatan_periode",
            "judul": "Pendapatan diterima",
            "nilai": r["pendapatan_periode"],
            "jenis": "periode",
            "keterangan": r["periode_label"],
        },
        {
            "kunci": "transaksi_periode",
            "judul": "Jumlah transaksi pembayaran",
            "nilai": r["transaksi_periode"],
            "jenis": "periode",
            "keterangan": r["periode_label"],
        },
        {
            "kunci": "sewa_baru_periode",
            "judul": "Sewa baru aktif",
            "nilai": r["sewa_baru_periode"],
            "jenis": "periode",
            "keterangan": r["periode_label"],
        },
        {
            "kunci": "pertumbuhan_pendapatan",
            "judul": "Pertumbuhan pendapatan",
            "nilai": r["pertumbuhan_pendapatan"],
            "jenis": "periode",
            "keterangan": f"vs {r['pembanding_label']}",
        },
        {
            "kunci": "pertumbuhan_sewa",
            "judul": "Pertumbuhan sewa baru",
            "nilai": r["pertumbuhan_sewa"],
            "jenis": "periode",
            "keterangan": f"vs {r['pembanding_label']}",
        },
        {
            "kunci": "okupansi",
            "judul": "Okupansi",
            "nilai": r["okupansi"],
            "jenis": "kondisi",
            "keterangan": f"{r['ditempati']} dari {r['total_kamar']} kamar terisi",
        },
        {
            "kunci": "tersedia",
            "judul": "Kamar tersedia",
            "nilai": r["tersedia"],
            "jenis": "kondisi",
            "keterangan": f"dari {r['total_kamar']} kamar",
        },
        {
            "kunci": "tagihan_terlambat",
            "judul": "Tagihan terlambat",
            "nilai": r["tagihan_terlambat"],
            "jenis": "kondisi",
            "keterangan": f"Rp {r['nominal_terlambat']:,}",
        },
        {
            "kunci": "tagihan_belum",
            "judul": "Tagihan belum dibayar",
            "nilai": r["tagihan_belum"],
            "jenis": "kondisi",
            "keterangan": f"Rp {r['nominal_belum']:,}",
        },
        {
            "kunci": "menunggu_verifikasi",
            "judul": "Menunggu verifikasi",
            "nilai": r["menunggu_verifikasi"],
            "jenis": "kondisi",
            "keterangan": "pembayaran menunggu verifikasi",
        },
    ]


def prioritas_tindak_lanjut(bulan: int | None = None, tahun: int | None = None) -> list[dict]:
    """Daftar prioritas tindak lanjut untuk Owner pada periode terpilih."""
    return rekap_bisnis(bulan, tahun)["prioritas"]


def pastikan_boleh_ekspor() -> None:
    """Tolak pengguna yang tidak berhak mengunduh ekspor (Owner/Admin)."""
    if not _auth.can_export():
        raise AuthorizationError("Peran Anda tidak diizinkan mengunduh ekspor laporan.")


def csv_owner(bulan: int | None = None, tahun: int | None = None) -> str:
    """Teks CSV rekap periode terpilih (angka sama persis dengan kartu KPI)."""
    import pandas as pd

    pastikan_boleh_ekspor()
    rekap = rekap_bisnis(bulan, tahun)
    return pd.DataFrame(rekap_csv_rows(rekap)).to_csv(index=False)


def nama_berkas_csv(bulan: int | None = None, tahun: int | None = None) -> str:
    """Nama berkas CSV yang deskriptif, mis. `rekap-kospace-2026-12.csv`."""
    from datetime import date

    hari_ini = date.today()
    b = bulan if bulan is not None else hari_ini.month
    t = tahun if tahun is not None else hari_ini.year
    return f"rekap-kospace-{t}-{b:02d}.csv"


__all__ = [
    "ringkasan_owner", "kartu_kpi", "prioritas_tindak_lanjut",
    "pastikan_boleh_ekspor", "csv_owner", "nama_berkas_csv",
    "rekap_bisnis", "rekap_csv_rows", "_periode_sebelumnya", "_persen",
    "AuthorizationError", "laporan",
]
