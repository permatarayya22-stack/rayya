"""Diagnosa koneksi DATABASE_URL untuk KOSPACE.

Pakai dengan Supabase tanpa mengubah secrets lokal (PowerShell):

    $env:DATABASE_URL="postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres"
    .venv\\Scripts\\python scripts\\cek_database.py

Tanpa env, skrip membaca .streamlit/secrets.toml.
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / ".streamlit" / "secrets.toml"
SQLITE_PREFIX = "sqlite:///"


def _from_secrets() -> str | None:
    if not SECRETS.exists():
        return None
    try:
        import tomllib

        data = tomllib.loads(SECRETS.read_text(encoding="utf-8"))
    except Exception:
        return None
    nilai = data.get("DATABASE_URL")
    return str(nilai).strip() if nilai else None


def _url() -> str | None:
    return (os.environ.get("DATABASE_URL") or "").strip() or _from_secrets()


def _ringkas(url: str) -> str:
    if url.startswith("sqlite:"):
        return url
    bagian = urlsplit(url)
    return (
        f"{bagian.scheme}://{bagian.username or '?'}:***@"
        f"{bagian.hostname or '?'}:{bagian.port or 5432}{bagian.path}"
    )


def _cek_sqlite(url: str) -> None:
    raw = url[len(SQLITE_PREFIX):] if url.startswith(SQLITE_PREFIX) else url.split("sqlite:", 1)[-1].lstrip("/")
    path = Path(raw)
    path = path if path.is_absolute() else ROOT / path
    print("File :", path, "(ada)" if path.exists() else "(BELUM ADA)")
    if not path.exists():
        return
    with sqlite3.connect(path) as conn:
        jumlah = conn.execute("select count(*) from users").fetchone()[0]
        nama = [baris[0] for baris in conn.execute("select username from users order by username")]
    print("Koneksi SQLite OK. Baris users:", jumlah, "->", ", ".join(nama) or "-")


def _petunjuk(pesan: str, host: str) -> None:
    p = pesan.lower()
    print("\nPetunjuk:")
    if "could not translate host name" in p or "network is unreachable" in p:
        print("- Host tidak terjangkau. Untuk Supabase, ganti host db.<ref>.supabase.co")
        print("  dengan Session Pooler: aws-0-<region>.pooler.supabase.com:5432")
        print("  dan username postgres.<ref>.")
    if "password authentication failed" in p:
        print("- Password salah, atau karakter khusus belum di-URL-encode")
        print("  (@ -> %40, # -> %23, / -> %2F, ? -> %3F, & -> %26).")
    if "tenant or user not found" in p:
        print("- Username salah. Session Pooler memakai postgres.<project-ref>.")
    if "does not exist" in p and "database" in p:
        print("- Nama database salah. Supabase default: postgres.")
    if "timeout" in p or "timed out" in p:
        print("- Timeout: cek region di host dan port 5432.")
    if "does not exist" in p and ("relation" in p or "users" in p):
        print("- Tabel users belum dibuat. Jalankan app sekali agar ensure_schema membuatnya,")
        print("  atau buat lewat SQL Editor Supabase.")
    if host.endswith(".supabase.co"):
        print("- Catatan: host db.<ref>.supabase.co hanya IPv6; Streamlit Cloud gagal konek.")


def main() -> None:
    url = _url()
    if not url:
        print("DATABASE_URL tidak ditemukan (env maupun .streamlit/secrets.toml).")
        raise SystemExit(1)

    print("URL  :", _ringkas(url))
    if url.startswith("sqlite:"):
        _cek_sqlite(url)
        return

    host = urlsplit(url).hostname or ""
    try:
        import psycopg
    except ImportError:
        print("psycopg belum terpasang. Jalankan: .venv\\Scripts\\pip install \"psycopg[binary]>=3.2\"")
        raise SystemExit(1) from None

    try:
        with psycopg.connect(url, connect_timeout=10) as conn:
            jumlah = conn.execute("select count(*) from users").fetchone()[0]
            nama = [baris[0] for baris in conn.execute("select username from users order by username")]
    except Exception as exc:
        print("GAGAL :", type(exc).__name__)
        print(str(exc).strip()[:600])
        _petunjuk(str(exc), host)
        raise SystemExit(1) from None

    print("Koneksi Postgres OK. Baris users:", jumlah, "->", ", ".join(nama) or "-")
    if jumlah == 0:
        print("Tabel kosong: admin akan dibuat otomatis saat app start dari ADMIN_*.")
    else:
        print("Tabel sudah berisi: ADMIN_PASSWORD di Secrets TIDAK dipakai ulang.")
        print("Jika password admin tidak diketahui, kosongkan tabel uji lalu reboot app:")
        print("  delete from users;")


if __name__ == "__main__":
    sys.exit(main())
