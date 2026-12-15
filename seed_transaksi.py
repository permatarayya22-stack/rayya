"""seed_transaksi.py - penanam data simulasi multi-periode KOSPACE.

Lapisan tipis di root untuk memuat/mengulang simulasi transaksi lewat
`kospace.logic` (sumber yang sama dengan halaman pengaturan aplikasi):

  * `muat_simulasi()`    - panggil `seed_demo()` (3 periode Okt-Des 2026,
    2 transaksi dibatalkan lengkap dengan alasan + jejak audit, tagihan
    terlambat, 1 akun menunggu verifikasi).
  * `reset_lalu_muat()`  - `reset_all()` kemudian `seed_demo()`.
  * `ringkasan_simulasi()` - jumlah baris & periode yang tersedia.

Simulasi dijalankan sebagai aksi Admin; tanpa sesi (CLI/test) penjagaan role
dilewati oleh `kospace.logic` sehingga aman dipanggil langsung dari skrip.
"""

from __future__ import annotations

from kospace import db as _db
from kospace import logic as _logic

from kospace.logic import (  # noqa: F401
    clear_tenants,
    pastikan_data_simulasi,
    reset_all,
    reset_transactions,
    seed_demo,
)


def muat_simulasi() -> None:
    """Muat ulang data simulasi 3 periode (Okt-Des 2026)."""
    _logic.seed_demo()


def reset_lalu_muat() -> None:
    """Kosongkan seluruh transaksi lalu muat ulang data simulasi."""
    _logic.reset_all()
    _logic.seed_demo()


def ringkasan_simulasi() -> dict:
    """Ringkas isi simulasi: jumlah baris + daftar periode pembayaran aktif."""
    with _db.connection() as conn:
        periode = conn.execute(
            "SELECT periode_tahun AS tahun, periode_bulan AS bulan, "
            "COUNT(*) AS jumlah, SUM(nominal) AS nominal "
            "FROM pembayaran WHERE dibatalkan = 0 "
            "GROUP BY periode_tahun, periode_bulan "
            "ORDER BY periode_tahun, periode_bulan"
        ).fetchall()
        batal = conn.execute(
            "SELECT COUNT(*) AS n FROM pembayaran WHERE dibatalkan = 1"
        ).fetchone()["n"]
    return {
        "kamar": _db.count_table("kamar"),
        "penghuni": _db.count_table("penghuni"),
        "sewa": _db.count_table("sewa"),
        "pembayaran": _db.count_table("pembayaran"),
        "pembayaran_dibatalkan": batal,
        "periode": [dict(r) for r in periode],
    }


if __name__ == "__main__":  # pragma: no cover - diagnosa manual
    import json

    print(json.dumps(ringkasan_simulasi(), indent=2))
