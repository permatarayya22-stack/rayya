"""KOSPACE - Tabel pengguna (akun login).

Mendukung dua backend:
  DATABASE_URL `postgresql://...` -> Supabase Postgres (produksi)
  DATABASE_URL `sqlite:///...`    -> SQLite lokal (mode preview)

Tiga peran: Owner, Admin, Penghuni. Status akun: Aktif, Menunggu Verifikasi,
Ditolak, Nonaktif.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg
import streamlit as st
from psycopg.rows import dict_row

BASE_DIR = Path(__file__).resolve().parent.parent
SQLITE_PREFIX = "sqlite:///"

# Kolom yang dipakai aplikasi (dipakai juga saat migrasi).
USER_COLUMNS = (
    "id",
    "nama",
    "username",
    "telepon",
    "password_hash",
    "role",
    "penghuni_id",
    "status_akun",
    "harus_ganti_password",
    "is_active",
    "failed_attempts",
    "locked_until",
    "created_at",
    "updated_at",
    "last_login_at",
)

PG_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id                   BIGSERIAL PRIMARY KEY,
    nama                 TEXT        NOT NULL DEFAULT '',
    username             TEXT        NOT NULL,
    telepon              TEXT,
    password_hash        TEXT        NOT NULL,
    role                 TEXT        NOT NULL DEFAULT 'penghuni',
    penghuni_id          TEXT,
    status_akun          TEXT        NOT NULL DEFAULT 'Menunggu Verifikasi',
    harus_ganti_password BOOLEAN     NOT NULL DEFAULT FALSE,
    is_active            BOOLEAN     NOT NULL DEFAULT TRUE,
    failed_attempts      INTEGER     NOT NULL DEFAULT 0,
    locked_until         TIMESTAMPTZ,
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    last_login_at        TIMESTAMPTZ
)
"""

SQLITE_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    nama                 TEXT NOT NULL DEFAULT '',
    username             TEXT NOT NULL,
    telepon              TEXT,
    password_hash        TEXT NOT NULL,
    role                 TEXT NOT NULL DEFAULT 'penghuni',
    penghuni_id          TEXT,
    status_akun          TEXT NOT NULL DEFAULT 'Menunggu Verifikasi',
    harus_ganti_password INTEGER NOT NULL DEFAULT 0,
    is_active            INTEGER NOT NULL DEFAULT 1,
    failed_attempts      INTEGER NOT NULL DEFAULT 0,
    locked_until         TEXT,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    last_login_at        TEXT
)
"""

USERNAME_INDEX = (
    "CREATE UNIQUE INDEX IF NOT EXISTS users_username_lower_idx "
    "ON users (lower(username))"
)


def database_url() -> str | None:
    """Ambil DATABASE_URL.

    Urutan prioritas: environment variable lebih dulu (memudahkan pengujian
    lokal dan override sementara), lalu Streamlit secrets (produksi/cloud).
    Bila keduanya kosong, aplikasi tetap harus jalan: pakai SQLite lokal
    `kospace.db` di folder proyek (perilaku yang dijanjikan README).
    """
    env = (os.environ.get("DATABASE_URL") or "").strip()
    if env:
        return env
    url = None
    try:
        if "DATABASE_URL" in st.secrets:
            url = st.secrets["DATABASE_URL"]
    except Exception:
        url = None
    bersih = str(url).strip() if url else ""
    return bersih or f"{SQLITE_PREFIX}{BASE_DIR / 'kospace.db'}"


def is_sqlite() -> bool:
    return (database_url() or "").startswith("sqlite:")


def _sqlite_path() -> Path:
    url = database_url() or ""
    raw = url[len(SQLITE_PREFIX):] if url.startswith(SQLITE_PREFIX) else url.split("sqlite:", 1)[-1].lstrip("/")
    path = Path(raw)
    return path if path.is_absolute() else BASE_DIR / path


@contextmanager
def connection():
    url = database_url()
    if not url:
        raise RuntimeError("DATABASE_URL belum diatur.")
    if url.startswith("sqlite:"):
        conn = sqlite3.connect(_sqlite_path(), timeout=20)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
    else:
        with psycopg.connect(url, row_factory=dict_row, connect_timeout=10) as conn:
            yield conn


def _sql(statement: str) -> str:
    return statement.replace("%s", "?") if is_sqlite() else statement


def _one(conn, statement: str, params: tuple = ()) -> dict | None:
    row = conn.execute(_sql(statement), params).fetchone()
    if row is None:
        return None
    return dict(row) if is_sqlite() else row


def _all(conn, statement: str, params: tuple = ()) -> list[dict]:
    rows = conn.execute(_sql(statement), params).fetchall()
    return [dict(row) for row in rows] if is_sqlite() else rows


# ---------------------------------------------------------------------------
# Skema & migrasi
# ---------------------------------------------------------------------------
def ensure_schema() -> None:
    with connection() as conn:
        conn.execute(SQLITE_SCHEMA if is_sqlite() else PG_SCHEMA)
        _migrate_schema(conn)
        conn.execute(USERNAME_INDEX)


def _columns(conn) -> set[str]:
    if is_sqlite():
        return {row["name"] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
    rows = conn.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'users'"
    ).fetchall()
    return {row["column_name"] for row in rows}


def _bool_default(conn, sqlite_value: str, pg_value: str) -> str:
    return sqlite_value if is_sqlite() else pg_value


def _migrate_schema(conn) -> None:
    """Skema lama (is_admin / role 'pengelola') dimigrasikan tanpa menghapus akun.

    Tahapan:
    1. Tambah kolom baru bila belum ada.
    2. Salin is_admin -> role lama (bila kolom is_admin masih ada).
    3. Samakan nilai role lama menjadi tiga peran: owner, admin, penghuni.
    4. Isi status_akun & harus_ganti_password untuk baris lama.
    """
    cols = _columns(conn)
    old_cols = set(cols)

    def tambah(nama: str, definisi: str) -> None:
        nonlocal cols
        if nama not in cols:
            conn.execute(f"ALTER TABLE users ADD COLUMN {nama} {definisi}")
            cols.add(nama)

    tambah("nama", "TEXT NOT NULL DEFAULT ''")
    tambah("telepon", "TEXT")
    tambah("role", "TEXT NOT NULL DEFAULT 'penghuni'")
    tambah("penghuni_id", "TEXT")
    tambah(
        "status_akun",
        "TEXT NOT NULL DEFAULT 'Menunggu Verifikasi'",
    )
    tambah(
        "harus_ganti_password",
        _bool_default(conn, "INTEGER NOT NULL DEFAULT 0", "BOOLEAN NOT NULL DEFAULT FALSE"),
    )

    if "is_admin" in cols:
        conn.execute(
            "UPDATE users SET role = CASE WHEN is_admin THEN 'admin' ELSE 'penghuni' END"
        )
        conn.execute("ALTER TABLE users DROP COLUMN is_admin")

    # Role lama -> tiga peran.
    conn.execute("UPDATE users SET role = 'owner' WHERE lower(role) = 'pemilik'")
    conn.execute(
        "UPDATE users SET role = 'penghuni' "
        "WHERE lower(role) NOT IN ('owner', 'admin', 'penghuni')"
    )

    # Penghuni wajib terhubung ke data penghuni; akun lama tanpa tautan
    # dinonaktifkan agar tidak melihat data kosong yang membingungkan.
    # Penting: normalisasi ini HANYA dijalankan saat migrasi pertama
    # (kolom status_akun baru dibuat). Bila dijalankan setiap start, akun
    # pendaftar baru (Menunggu Verifikasi, belum tertaut) akan ikut
    # berubah menjadi Nonaktif dan tidak bisa diverifikasi.
    if "status_akun" not in old_cols:
        conn.execute(
            "UPDATE users SET status_akun = 'Aktif' "
            "WHERE status_akun IS NULL OR trim(status_akun) = ''"
        )
        conn.execute(
            "UPDATE users SET status_akun = 'Nonaktif' "
            "WHERE role = 'penghuni' AND (penghuni_id IS NULL OR penghuni_id = '')"
        )
    if is_sqlite():
        conn.execute(
            "UPDATE users SET status_akun = "
            "CASE WHEN is_active = 1 THEN 'Aktif' ELSE 'Nonaktif' END "
            "WHERE status_akun NOT IN ('Aktif', 'Menunggu Verifikasi', 'Ditolak', 'Nonaktif')"
        )
    else:
        conn.execute(
            "UPDATE users SET status_akun = "
            "CASE WHEN is_active THEN 'Aktif' ELSE 'Nonaktif' END "
            "WHERE status_akun NOT IN ('Aktif', 'Menunggu Verifikasi', 'Ditolak', 'Nonaktif')"
        )
    if "harus_ganti_password" not in old_cols:
        conn.execute(
            "UPDATE users SET harus_ganti_password = %s" % (0 if is_sqlite() else "FALSE")
        )


def count_users() -> int:
    with connection() as conn:
        row = conn.execute("SELECT COUNT(*) AS jumlah FROM users").fetchone()
        return int(row["jumlah"])


def count_role(role: str) -> int:
    with connection() as conn:
        row = conn.execute(
            _sql("SELECT COUNT(*) AS jumlah FROM users WHERE role = %s"), (role,)
        ).fetchone()
        return int(row["jumlah"])


# ---------------------------------------------------------------------------
# Baca
# ---------------------------------------------------------------------------
def find_by_username(username: str) -> dict | None:
    with connection() as conn:
        return _one(
            conn,
            "SELECT * FROM users WHERE lower(username) = lower(%s)",
            (username,),
        )


def get_user(user_id) -> dict | None:
    with connection() as conn:
        return _one(conn, "SELECT * FROM users WHERE id = %s", (user_id,))


def find_by_penghuni(
    penghuni_id: str, hanya_aktif: bool = False, kecuali_id=None
) -> dict | None:
    """Cari akun yang sudah tertaut ke satu data penghuni.

    Dipakai saat verifikasi pendaftaran agar satu data penghuni tidak
    dihubungkan ke dua akun aktif sekaligus.
    """
    if not str(penghuni_id or "").strip():
        return None
    kueri = "SELECT * FROM users WHERE penghuni_id = %s"
    params: list = [penghuni_id]
    if hanya_aktif:
        kueri += " AND status_akun = %s"
        params.append("Aktif")
    if kecuali_id is not None:
        kueri += " AND id <> %s"
        params.append(kecuali_id)
    kueri += " ORDER BY id LIMIT 1"
    with connection() as conn:
        return _one(conn, kueri, tuple(params))


def list_users(role: str | None = None, status: str | None = None) -> list[dict]:
    kueri = (
        "SELECT id, nama, username, telepon, role, penghuni_id, status_akun, "
        "       harus_ganti_password, is_active, created_at, last_login_at "
        "  FROM users"
    )
    kondisi, params = [], []
    if role:
        kondisi.append("role = %s")
        params.append(role)
    if status:
        kondisi.append("status_akun = %s")
        params.append(status)
    if kondisi:
        kueri += " WHERE " + " AND ".join(kondisi)
    kueri += " ORDER BY CASE role WHEN 'owner' THEN 0 WHEN 'admin' THEN 1 ELSE 2 END, username"
    with connection() as conn:
        return _all(conn, kueri, tuple(params))


def count_pending() -> int:
    with connection() as conn:
        row = conn.execute(
            _sql("SELECT COUNT(*) AS jumlah FROM users WHERE status_akun = %s"),
            ("Menunggu Verifikasi",),
        ).fetchone()
        return int(row["jumlah"])


def username_exists(username: str) -> bool:
    return find_by_username(username) is not None


# ---------------------------------------------------------------------------
# Tulis
# ---------------------------------------------------------------------------
def insert_user(
    username: str,
    password_hash: str,
    role: str,
    penghuni_id: str | None = None,
    nama: str = "",
    telepon: str | None = None,
    status_akun: str = "Aktif",
    harus_ganti_password: bool = False,
) -> dict:
    aktif = 1 if status_akun == "Aktif" else 0
    ganti = 1 if harus_ganti_password else 0
    params = (
        nama,
        username,
        telepon,
        password_hash,
        role,
        penghuni_id,
        status_akun,
        ganti if is_sqlite() else bool(harus_ganti_password),
        aktif if is_sqlite() else bool(aktif),
    )
    kolom = (
        "INSERT INTO users (nama, username, telepon, password_hash, role, penghuni_id, "
        "status_akun, harus_ganti_password, is_active) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
    )
    with connection() as conn:
        if is_sqlite():
            conn.execute(_sql(kolom), params)
            return _one(
                conn,
                "SELECT * FROM users WHERE lower(username) = lower(%s)",
                (username,),
            )
        return conn.execute(_sql(kolom) + " RETURNING *", params).fetchone()


def set_password_hash(user_id, password_hash: str, harus_ganti: bool | None = None) -> None:
    nilai = "" if harus_ganti is None else ", harus_ganti_password = %s"
    params: list = [password_hash]
    if harus_ganti is not None:
        params.append(1 if (is_sqlite() and harus_ganti) else harus_ganti)
    params.append(user_id)
    with connection() as conn:
        conn.execute(
            _sql(
                "UPDATE users SET password_hash = %s, failed_attempts = 0, "
                "locked_until = NULL, updated_at = CURRENT_TIMESTAMP"
                + nilai
                + " WHERE id = %s"
            ),
            tuple(params),
        )


def set_status(user_id, status_akun: str) -> None:
    aktif = 1 if status_akun == "Aktif" else 0
    with connection() as conn:
        conn.execute(
            _sql(
                "UPDATE users SET status_akun = %s, is_active = %s, "
                "updated_at = CURRENT_TIMESTAMP WHERE id = %s"
            ),
            (status_akun, aktif if is_sqlite() else bool(aktif), user_id),
        )


def set_active(user_id, active: bool) -> None:
    set_status(user_id, "Aktif" if active else "Nonaktif")


def set_profile(user_id, nama: str, telepon: str | None) -> None:
    with connection() as conn:
        conn.execute(
            _sql(
                "UPDATE users SET nama = %s, telepon = %s, updated_at = CURRENT_TIMESTAMP "
                "WHERE id = %s"
            ),
            (nama, telepon, user_id),
        )


def link_penghuni(user_id, penghuni_id: str | None) -> None:
    with connection() as conn:
        conn.execute(
            _sql(
                "UPDATE users SET penghuni_id = %s, updated_at = CURRENT_TIMESTAMP "
                "WHERE id = %s"
            ),
            (penghuni_id, user_id),
        )


def record_login_success(user_id) -> None:
    with connection() as conn:
        conn.execute(
            _sql(
                """
                UPDATE users
                   SET failed_attempts = 0,
                       locked_until = NULL,
                       last_login_at = CURRENT_TIMESTAMP,
                       updated_at = CURRENT_TIMESTAMP
                 WHERE id = %s
                """
            ),
            (user_id,),
        )


def record_login_failure(user_id, maks_percobaan: int, menit_kunci: int) -> None:
    with connection() as conn:
        if is_sqlite():
            kunci_sampai = (
                datetime.now(timezone.utc) + timedelta(minutes=menit_kunci)
            ).strftime("%Y-%m-%d %H:%M:%S")
            conn.execute(
                _sql(
                    """
                    UPDATE users
                       SET failed_attempts = failed_attempts + 1,
                           locked_until = CASE
                               WHEN failed_attempts + 1 >= %s THEN %s
                               ELSE locked_until
                           END,
                           updated_at = CURRENT_TIMESTAMP
                     WHERE id = %s
                    """
                ),
                (maks_percobaan, kunci_sampai, user_id),
            )
            return
        conn.execute(
            """
            UPDATE users
               SET failed_attempts = failed_attempts + 1,
                   locked_until = CASE
                       WHEN failed_attempts + 1 >= %s
                       THEN now() + make_interval(mins => %s)
                       ELSE locked_until
                   END,
                   updated_at = now()
             WHERE id = %s
            """,
            (maks_percobaan, menit_kunci, user_id),
        )
