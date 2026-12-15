"""database.py - pintu masuk skema SQLite, koneksi, dan transaksi KOSPACE.

Berkas ini adalah **lapisan tipis** di folder root yang meneruskan seluruh
simbol dari paket `kospace` (`kospace/db.py` dan `kospace/logic.py`) agar
penamaan berkas di root mengikuti pola repositori acuan dosen (`uasp-main`).
Tidak ada logika bisnis yang digandakan di sini: semua fungsi tetap milik
paket `kospace`, sehingga `app.py`, skrip, dan pengujian memakai satu sumber
kebenaran yang sama.

Pemekaran nama umum:

    import database
    database.init_db()                 # skema + migrasi + 25 kamar standar
    with database.connection() as c:   # koneksi SQLite (foreign_keys ON)
        c.execute(...)

Nama bertitik boleh diakses lewat atribut modul, misalnya
`database.DB_PATH`, `database.SCHEMA`, `database.fetch_all()`, dsb.
"""

from __future__ import annotations

from kospace import db as _db

# ---------------------------------------------------------------------------
# Bagian dari `kospace/db.py`: skema, koneksi, migrasi, baca data
# ---------------------------------------------------------------------------
from kospace.db import (  # noqa: F401
    BASE_DIR,
    DB_PATH,
    KOLOM_JEJAK_BAYAR,
    KOLOM_JEJAK_SEWA,
    SCHEMA,
    active_path,
    connection,
    count_table,
    current_actor,
    data_kosong,
    database_info,
    fetch_all,
    fetch_one,
    get_kamar,
    get_meta,
    get_pembayaran,
    get_penghuni,
    get_sewa,
    init_db,
    list_kamar,
    list_log,
    list_pembayaran,
    list_penghuni,
    list_sewa,
    next_id,
    payments_map,
    pembayaran_for_kamar,
    pembayaran_for_penghuni,
    pembayaran_for_sewa,
    scalar,
    sewa_for_kamar,
    sewa_for_penghuni,
    set_actor,
    set_meta,
)

# ---------------------------------------------------------------------------
# Bagian transaksi dari `kospace/logic.py` (satu sumber aturan bisnis)
# ---------------------------------------------------------------------------
from kospace.logic import (  # noqa: F401
    BusinessError,
    build_bills,
    cancel_pembayaran,
    cancel_sewa,
    create_kamar,
    create_pembayaran,
    create_penghuni,
    create_sewa,
    delete_kamar,
    delete_penghuni,
    delete_penghuni_aman,
    delete_sewa,
    end_sewa,
    payment_progress,
    refresh_statuses,
    unpaid_periods,
    update_kamar,
    update_penghuni,
    update_sewa,
)


def ringkas() -> dict:
    """Ringkasan singkat kondisi basis data (untuk diagnosa/skrip)."""
    return {
        "path": str(active_path()),
        "kamar": count_table("kamar"),
        "penghuni": count_table("penghuni"),
        "sewa": count_table("sewa"),
        "pembayaran": count_table("pembayaran"),
        "log": count_table("log_aktivitas"),
    }


# Nama bertitik tetap terbuka lewat atribut modul (`database.db.SCHEMA`, dst.)
db = _db


__all__ = [
    "BASE_DIR", "DB_PATH", "SCHEMA", "KOLOM_JEJAK_BAYAR", "KOLOM_JEJAK_SEWA",
    "active_path", "connection", "init_db", "count_table", "current_actor",
    "data_kosong", "database_info", "fetch_all", "fetch_one", "get_kamar",
    "get_meta", "get_pembayaran", "get_penghuni", "get_sewa", "list_kamar",
    "list_log", "list_pembayaran", "list_penghuni", "list_sewa", "next_id",
    "payments_map", "pembayaran_for_kamar", "pembayaran_for_penghuni",
    "pembayaran_for_sewa", "scalar", "sewa_for_kamar", "sewa_for_penghuni",
    "set_actor", "set_meta", "BusinessError", "build_bills",
    "cancel_pembayaran", "cancel_sewa", "create_kamar", "create_pembayaran",
    "create_penghuni", "create_sewa", "delete_kamar", "delete_penghuni",
    "delete_penghuni_aman", "delete_sewa", "end_sewa", "payment_progress",
    "refresh_statuses", "unpaid_periods", "update_kamar", "update_penghuni",
    "update_sewa", "ringkas", "db",
]
