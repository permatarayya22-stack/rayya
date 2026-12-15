"""laporan.py - pintu masuk perhitungan laporan & KPI KOSPACE.

Lapisan tipis di folder root yang meneruskan fungsi laporan dari
`kospace/logic.py`. Semua angka berasal dari SATU fungsi: `rekap_bisnis()`,
sehingga kartu KPI, grafik, tabel, dan ekspor CSV dijamin identik (U11).

Istilah:
  * **KPI Periode** - berubah mengikuti filter bulan/tahun: pendapatan
    diterima, jumlah transaksi pembayaran, sewa baru aktif, pertumbuhan
    pendapatan.
  * **KPI Kondisi Kini** - menggambarkan keadaan hari ini dan TIDAK
    terpengaruh filter: okupansi, kamar tersedia, tagihan terlambat, belum
    lunas, menunggu verifikasi.
  * **Pembanding setara** - bulan penuh sebelumnya (mis. November 2026
    dibanding Oktober 2026 penuh), bukan "tanggal 1 s.d. hari ini".
  * **Ekspor CSV** - `rekap_csv_rows(rekap)` memformat ulang objek rekap yang
    sama tanpa menghitung ulang apa pun.
"""

from __future__ import annotations

from kospace import logic as _logic

from kospace.logic import (  # noqa: F401
    _periode_sebelumnya,
    _persen,
    build_bills,
    dashboard_metrics,
    month_label,
    period_label,
    rekap_bisnis,
    rekap_csv_rows,
    revenue_series,
    room_financials,
    room_type_breakdown,
    tenant_financials,
    timeline_events,
    today_iso,
    today_label,
    unpaid_periods,
)

# ---------------------------------------------------------------------------
# Alias eksplisit agar nama fungsi mudah dicari dari berkas root
# ---------------------------------------------------------------------------
hitung_rekap = rekap_bisnis
baris_csv = rekap_csv_rows
kpi_dashboard = dashboard_metrics


def kpi_periode(bulan: int | None = None, tahun: int | None = None) -> dict:
    """Subset KPI yang BERUBAH mengikuti filter periode (U07)."""
    r = rekap_bisnis(bulan, tahun)
    return {
        "periode_label": r["periode_label"],
        "pendapatan_periode": r["pendapatan_periode"],
        "transaksi_periode": r["transaksi_periode"],
        "sewa_baru_periode": r["sewa_baru_periode"],
        "pertumbuhan_pendapatan": r["pertumbuhan_pendapatan"],
        "pertumbuhan_sewa": r["pertumbuhan_sewa"],
    }


def kpi_kondisi_kini(bulan: int | None = None, tahun: int | None = None) -> dict:
    """Subset KPI kondisi hari ini; nilainya TIDAK terpengaruh filter (U08)."""
    r = rekap_bisnis(bulan, tahun)
    return {
        "okupansi": r["okupansi"],
        "ditempati": r["ditempati"],
        "tersedia": r["tersedia"],
        "total_kamar": r["total_kamar"],
        "tagihan_terlambat": r["tagihan_terlambat"],
        "nominal_terlambat": r["nominal_terlambat"],
        "tagihan_belum": r["tagihan_belum"],
        "nominal_belum": r["nominal_belum"],
        "menunggu_verifikasi": r["menunggu_verifikasi"],
    }


def pembanding_setara(bulan: int, tahun: int) -> tuple[int, int]:
    """Periode pembanding setara: bulan PENUH sebelumnya (U09)."""
    return _periode_sebelumnya(bulan, tahun)


def persen_pertumbuhan(naik: int | float, dasar: int | float) -> float | None:
    """Persentase pertumbuhan; `None` bila dasar nol (tanpa ZeroDivisionError)."""
    return _persen(naik, dasar)


def csv_rekap(bulan: int | None = None, tahun: int | None = None) -> str:
    """CSV rekap (teks) untuk periode terpilih - angka sama dengan kartu KPI."""
    import pandas as pd

    rekap = rekap_bisnis(bulan, tahun)
    return pd.DataFrame(rekap_csv_rows(rekap)).to_csv(index=False)


logic = _logic

__all__ = [
    "rekap_bisnis", "rekap_csv_rows", "dashboard_metrics", "build_bills",
    "revenue_series", "room_type_breakdown", "room_financials",
    "tenant_financials", "timeline_events", "month_label", "period_label",
    "today_iso", "today_label", "unpaid_periods",
    "hitung_rekap", "baris_csv", "kpi_dashboard", "kpi_periode",
    "kpi_kondisi_kini", "pembanding_setara", "persen_pertumbuhan",
    "csv_rekap", "logic",
]
