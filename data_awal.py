"""data_awal.py - inisialisasi awal database + data awal/simulasi KOSPACE.

Berkas tipis di folder root yang memanggil paket `kospace` apa adanya:

  * `mulai_dari_kosong()` - pastikan skema SQLite (tabel, indeks unik parsial
    `uq_bayar_aktif ... WHERE dibatalkan = 0`), 25 kamar standar, akun awal.
  * `isi_data_awal()`     - muat simulasi multi-periode bila database kosong.
  * `bootstrap_database()` - satu pintu: `auth.bootstrap()` + `logic.bootstrap()`.
  * `status_database()`   - ringkasan isi database (untuk diagnosa/CLI).

Dipakai oleh `app.py`, `scripts/seed_simulasi.py`, dan `test_data_awal.py`.
Tidak ada logika yang digandakan; semuanya tetap milik `kospace/`.
"""

from __future__ import annotations

from kospace import auth as _auth
from kospace import db as _db
from kospace import logic as _logic

from kospace.logic import (  # noqa: F401
    bootstrap,
    clear_tenants,
    pastikan_data_simulasi,
    refresh_statuses,
    reset_all,
    reset_transactions,
    seed_demo,
)

KEBUTUHAN_TABEL = ("kamar", "penghuni", "sewa", "pembayaran", "log_aktivitas", "meta")
INDEKS_WAJIB = "uq_bayar_aktif"
JUMLAH_KAMAR_STANDAR = 25


def mulai_dari_kosong() -> dict:
    """Buat skema SQLite + 25 kamar standar + akun awal pada database kosong.

    Mengembalikan ringkasan isi database setelah inisialisasi.
    """
    _db.init_db()
    _auth.bootstrap()
    _logic.refresh_statuses()
    return status_database()


def isi_data_awal() -> bool:
    """Muat simulasi multi-periode (Okt-Des 2026) bila tabel inti kosong.

    Return True jika simulasi benar-benar dimuat pada pemanggilan ini.
    """
    if _db.get_meta("initialized") is None:
        _logic.seed_demo()
        _db.set_meta("initialized", "1")
        _logic.refresh_statuses()
        return True
    return pastikan_data_simulasi()


def bootstrap_database() -> dict:
    """Satu pintu inisialisasi: akun & skema, lalu data simulasi bila kosong."""
    _auth.bootstrap()
    _logic.bootstrap()
    return status_database()


def tabel_tersedia() -> list[str]:
    """Daftar tabel pengguna (tanpa internal SQLite) pada database aktif."""
    rows = _db.fetch_all(
        "SELECT name FROM sqlite_master WHERE type = 'table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    return [r["name"] for r in rows]


def indeks_tersedia() -> list[str]:
    """Daftar indeks pada database aktif."""
    rows = _db.fetch_all(
        "SELECT name FROM sqlite_master WHERE type = 'index' AND name NOT LIKE 'sqlite_%'"
    )
    return [r["name"] for r in rows]


def status_database() -> dict:
    """Ringkasan kondisi database: jumlah baris, tabel, indeks, dan periode."""
    with _db.connection() as conn:
        periode = conn.execute(
            "SELECT DISTINCT periode_tahun, periode_bulan FROM pembayaran "
            "WHERE dibatalkan = 0 ORDER BY periode_tahun, periode_bulan"
        ).fetchall()
        batal_bayar = conn.execute(
            "SELECT COUNT(*) AS n FROM pembayaran WHERE dibatalkan = 1"
        ).fetchone()["n"]
        batal_sewa = conn.execute(
            "SELECT COUNT(*) AS n FROM sewa WHERE dibatalkan = 1"
        ).fetchone()["n"]
    return {
        "path": str(_db.active_path()),
        "tabel": tabel_tersedia(),
        "indeks": indeks_tersedia(),
        "kamar": _db.count_table("kamar"),
        "penghuni": _db.count_table("penghuni"),
        "sewa": _db.count_table("sewa"),
        "pembayaran": _db.count_table("pembayaran"),
        "log": _db.count_table("log_aktivitas"),
        "pembayaran_dibatalkan": batal_bayar,
        "sewa_dibatalkan": batal_sewa,
        "periode": [(r["periode_tahun"], r["periode_bulan"]) for r in periode],
    }


if __name__ == "__main__":  # pragma: no cover - diagnosa manual
    info = bootstrap_database()
    for k, v in info.items():
        print(f"{k}: {v}")
