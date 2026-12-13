"""Kelola data simulasi KOSPACE dari terminal (tanpa membuka Streamlit).

Perintah:
    python scripts/seed_simulasi.py --status   # tampilkan isi database
    python scripts/seed_simulasi.py --reset    # kosongkan seluruh data (kamar + transaksi)
    python scripts/seed_simulasi.py --isi      # isi ulang data simulasi (Oktober-Desember 2026)

Semua data simulasi 100% fiktif dan dipakai untuk pengujian lokal maupun
Streamlit Community Cloud yang penyimpanannya bersifat sementara.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from kospace import auth, db, logic, users  # noqa: E402


def _siapkan() -> None:
    """Skema + akun awal (Owner & Admin) siap sebelum operasi apa pun.

    Bila `DATABASE_URL` belum diatur (pemakaian lokal tanpa Secrets), skrip
    memakai berkas SQLite `kospace.db` di root proyek agar tetap bisa dipakai
    tanpa konfigurasi tambahan.
    """
    if users.database_url() is None:
        os.environ["DATABASE_URL"] = f"sqlite:///{(ROOT / 'kospace.db').as_posix()}"
    users.ensure_schema()
    db.init_db()
    try:
        auth.seed_initial_accounts()
    except Exception:
        pass


def _status() -> None:
    info = db.database_info()
    print(f"Database       : {info['path']}")
    print(f"Ukuran         : {info['size_kb']} KB")
    print(f"Kamar          : {info['kamar']}")
    print(f"Penghuni       : {db.count_table('penghuni')}")
    print(f"Sewa           : {db.count_table('sewa')}")
    print(f"Pembayaran     : {db.count_table('pembayaran')}")
    print(f"Akun pengguna  : {users.count_users()}")
    print(f"Data simulasi  : {'ya' if db.get_meta('demo_data') == '1' else 'tidak'}")
    print(f"Periode simulasi: {db.get_meta('simulasi_periode') or '-'}")

    for bulan in (10, 11, 12):
        r = logic.rekap_bisnis(bulan, 2026)
        baris = (
            f"  {r['periode_label']:<18} pendapatan Rp{r['pendapatan_periode']:>12,} "
            f"| transaksi {r['transaksi_periode']:>2} | sewa baru {r['sewa_baru_periode']:>2}"
        )
        print(baris.replace(",", "."))


def _reset() -> None:
    logic.reset_all()
    print("Seluruh data dikosongkan; 25 kamar standar dibuat ulang.")
    print("Jalankan `python scripts/seed_simulasi.py --isi` untuk mengisi simulasi.")


def _isi() -> None:
    if not db.data_kosong():
        print("Database masih berisi data. Jalankan --reset lebih dulu bila ingin mulai bersih.")
        print("Melanjutkan dengan menambahkan data simulasi (baris yang sudah ada dilewati).")
    logic.seed_demo()
    print("Data simulasi Oktober-Desember 2026 dimuat.")
    _status()


def main() -> int:
    parser = argparse.ArgumentParser(description="Kelola data simulasi KOSPACE.")
    grup = parser.add_mutually_exclusive_group()
    grup.add_argument("--status", action="store_true", help="tampilkan isi database")
    grup.add_argument("--reset", action="store_true", help="kosongkan seluruh data")
    grup.add_argument("--isi", action="store_true", help="isi ulang data simulasi")
    args = parser.parse_args()

    _siapkan()
    if args.reset:
        _reset()
    elif args.isi:
        _isi()
    else:
        _status()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
