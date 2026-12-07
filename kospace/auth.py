"""KOSPACE - Autentikasi pengguna dengan password Argon2id."""

from __future__ import annotations

import hmac
import os
import re
from datetime import datetime, timezone

import streamlit as st
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError
from psycopg.errors import UniqueViolation

from . import users

MAKS_PERCOBAAN = 5
MENIT_KUNCI = 15
MIN_PASSWORD = 12
MAKS_PASSWORD = 128

ROLES = {
    "admin": "Admin",
    "pengelola": "Pengelola",
    "penghuni": "Penghuni",
}

_SESSION_KEY = "auth_user"
_USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,49}$")

_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4)
_DUMMY_HASH = _hasher.hash("kospace-dummy-password")


class AuthError(Exception):
    """Kesalahan autentikasi yang aman ditampilkan ke pengguna."""


def _catat_log(aksi: str, keterangan: str) -> None:
    """Catat perubahan akun pada log aktivitas operasional (bila tersedia)."""
    try:
        from . import db

        with db.connection() as conn:
            db.log(conn, aksi, "Pengguna", keterangan)
    except Exception:
        pass


def _wajib_admin(aksi: str) -> None:
    user = current_user()
    if user is not None and user.get("role") != "admin":
        raise AuthError(f"{aksi} hanya dapat dilakukan oleh admin.")


# ---------------------------------------------------------------------------
# Hash & validasi
# ---------------------------------------------------------------------------
def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError):
        return False


def _needs_rehash(password_hash: str) -> bool:
    try:
        return _hasher.check_needs_rehash(password_hash)
    except Exception:
        return True


def normalize_username(value) -> str:
    return str(value or "").strip().lower()


def validate_username(value) -> str:
    username = normalize_username(value)
    if not _USERNAME_RE.fullmatch(username):
        raise AuthError(
            "Username 3-50 karakter dan hanya boleh berisi huruf, angka, titik, "
            "garis bawah, atau strip."
        )
    return username


def validate_password(value) -> str:
    password = str(value or "")
    if len(password) < MIN_PASSWORD:
        raise AuthError(f"Password minimal {MIN_PASSWORD} karakter.")
    if len(password) > MAKS_PASSWORD:
        raise AuthError(f"Password maksimal {MAKS_PASSWORD} karakter.")
    return password


def role_label(value) -> str:
    return ROLES.get(str(value or ""), "Pengelola")


def validate_role(value) -> str:
    role = str(value or "").strip().lower()
    if role not in ROLES:
        raise AuthError("Peran pengguna tidak dikenal.")
    return role


# ---------------------------------------------------------------------------
# Login
# ---------------------------------------------------------------------------
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _as_datetime(value) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str) and value:
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            return None
    else:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)


def _is_locked(row: dict) -> bool:
    locked = _as_datetime(row.get("locked_until"))
    return bool(locked and locked > _now())


def _sisa_menit(locked_until) -> int:
    locked = _as_datetime(locked_until)
    if locked is None:
        return 0
    sisa = (locked - _now()).total_seconds()
    return max(1, int(sisa // 60) + 1)


def authenticate(username, password) -> dict:
    """Kembalikan data user bila kredensial valid, selain itu raise AuthError."""
    nama = normalize_username(username)
    sandi = str(password or "")
    if not nama or not sandi:
        raise AuthError("Username dan password wajib diisi.")

    row = users.find_by_username(nama)
    if row is None:
        # Tetap verifikasi hash dummy agar waktu respons mirip dengan user yang ada.
        verify_password(_DUMMY_HASH, sandi)
        raise AuthError("Username atau password salah.")

    if _is_locked(row):
        sisa = _sisa_menit(row["locked_until"])
        raise AuthError(f"Akun terkunci sementara. Coba lagi dalam {sisa} menit.")

    if not verify_password(row["password_hash"], sandi):
        users.record_login_failure(row["id"], MAKS_PERCOBAAN, MENIT_KUNCI)
        raise AuthError("Username atau password salah.")

    if not row["is_active"]:
        raise AuthError("Akun ini dinonaktifkan. Hubungi admin.")

    if _needs_rehash(row["password_hash"]):
        users.set_password_hash(row["id"], hash_password(sandi))

    users.record_login_success(row["id"])
    return row


# ---------------------------------------------------------------------------
# Sesi
# ---------------------------------------------------------------------------
def current_user() -> dict | None:
    return st.session_state.get(_SESSION_KEY)


def is_logged_in() -> bool:
    return current_user() is not None


def start_session(user: dict) -> None:
    st.session_state[_SESSION_KEY] = {
        "id": user["id"],
        "username": user["username"],
        "role": user.get("role") or "pengelola",
        "penghuni_id": user.get("penghuni_id"),
    }


def logout() -> None:
    st.session_state.pop(_SESSION_KEY, None)


def is_admin() -> bool:
    user = current_user()
    return bool(user and user.get("role") == "admin")


def is_penghuni() -> bool:
    user = current_user()
    return bool(user and user.get("role") == "penghuni")


# ---------------------------------------------------------------------------
# Kelola pengguna (khusus admin)
# ---------------------------------------------------------------------------
def create_user(
    username, password, role: str = "pengelola", penghuni_id=None
) -> str:
    nama = validate_username(username)
    sandi = validate_password(password)
    peran = validate_role(role)
    tautan = None
    if peran == "penghuni":
        tautan = str(penghuni_id or "").strip()
        if not tautan:
            raise AuthError("Akun penghuni harus dihubungkan ke data penghuni.")
    try:
        users.insert_user(nama, hash_password(sandi), peran, tautan)
    except UniqueViolation:
        raise AuthError(f"Username {nama} sudah dipakai.") from None
    return nama


def signup_code() -> str | None:
    kode = _secret("SIGNUP_CODE")
    kode = kode.strip() if kode else ""
    return kode or None


def signup_enabled() -> bool:
    return signup_code() is not None


def demo_signup_code() -> str | None:
    """Tampilkan kode undangan pada mode demo lokal agar mudah dicoba."""
    return signup_code() if is_local_preview() else None


def register(username, password, confirm, code) -> dict:
    """Daftarkan akun non-admin baru dengan kode undangan dari admin."""
    kode_benar = signup_code()
    if kode_benar is None:
        raise AuthError(
            "Pendaftaran mandiri belum diaktifkan. Minta admin mengisi "
            "SIGNUP_CODE di Secrets."
        )
    if not hmac.compare_digest(str(code or "").strip(), kode_benar):
        raise AuthError("Kode undangan salah.")
    if str(password or "") != str(confirm or ""):
        raise AuthError("Konfirmasi password tidak sama.")
    nama = create_user(username, password, "pengelola")
    row = users.find_by_username(nama)
    if row is None:
        raise AuthError("Akun berhasil dibuat. Silakan masuk.")
    return row


def reset_password(username, password) -> None:
    _wajib_admin("Reset password pengguna")
    row = users.find_by_username(normalize_username(username))
    if row is None:
        raise AuthError("Pengguna tidak ditemukan.")
    users.set_password_hash(row["id"], hash_password(validate_password(password)))
    _catat_log("Ubah sandi", f"Admin mereset password {row['username']}")


def change_password(old, new, confirm=None) -> None:
    """Ganti sandi mandiri untuk pengguna yang sedang masuk."""
    user = current_user()
    if user is None:
        raise AuthError("Sesi berakhir. Silakan masuk kembali.")
    sandi_baru = validate_password(new)
    if confirm is not None and str(new) != str(confirm):
        raise AuthError("Konfirmasi password baru tidak sama.")
    row = users.find_by_username(normalize_username(user.get("username")))
    if row is None:
        raise AuthError("Akun tidak ditemukan.")
    if not verify_password(row["password_hash"], str(old or "")):
        raise AuthError("Password lama salah.")
    if verify_password(row["password_hash"], sandi_baru):
        raise AuthError("Password baru harus berbeda dari password lama.")
    users.set_password_hash(row["id"], hash_password(sandi_baru))
    _catat_log("Ubah sandi", f"{row['username']} mengganti password sendiri")


def list_users() -> list[dict]:
    return users.list_users()


def set_user_active(user_id: int, active: bool) -> None:
    _wajib_admin("Mengubah status akun")
    users.set_active(user_id, active)
    _catat_log("Ubah", f"Akun id {user_id} {'diaktifkan' if active else 'dinonaktifkan'}")


# ---------------------------------------------------------------------------
# Akun demo otomatis (khusus mode SQLite lokal)
# ---------------------------------------------------------------------------
DEMO_USERS = (
    ("aysalova", "KelolaKos2026!", "pengelola", None),
    ("penghuni.intan", "IntanKos2026!", "penghuni", "Intan Permata"),
    ("penghuni.salsa", "SalsaKos2026!", "penghuni", "Salsabila Putri"),
)


def seed_demo_users() -> list[str]:
    """Buat/segarkan akun demo terdokumentasi.

    Dipanggil otomatis saat data contoh dimuat pada mode SQLite lokal, dan
    lewat tombol admin pada mode Supabase agar akun dengan password default
    tidak dibuat diam-diam di server.
    """
    _wajib_admin("Membuat akun demo")
    from . import db

    siap: list[str] = []
    for username, password, role, nama_penghuni in DEMO_USERS:
        tautan = None
        if nama_penghuni:
            with db.connection() as conn:
                row = conn.execute(
                    "SELECT id_penghuni FROM penghuni WHERE nama = ?",
                    (nama_penghuni,),
                ).fetchone()
            if row is None:
                continue
            tautan = row["id_penghuni"]
        ada = users.find_by_username(username)
        if ada is None:
            create_user(username, password, role, tautan)
        else:
            users.set_password_hash(ada["id"], hash_password(password))
            users.set_active(ada["id"], True)
            users.set_access(ada["id"], role, tautan)
        siap.append(username)
    if siap:
        _catat_log("Data contoh", "Akun demo disiapkan: " + ", ".join(siap))
    return siap


# ---------------------------------------------------------------------------
# Inisialisasi & konfigurasi
# ---------------------------------------------------------------------------
def config_error() -> str | None:
    if users.database_url():
        return None
    return (
        "DATABASE_URL belum diatur. Tambahkan connection string Supabase pada "
        "Secrets (lokal: .streamlit/secrets.toml, cloud: Settings > Secrets)."
    )


def is_local_preview() -> bool:
    return users.is_sqlite()


def demo_credentials() -> tuple[str, str] | None:
    """Akun demo hanya ditampilkan pada mode preview lokal bila masih sinkron.

    Bila password sudah diganti lewat menu Pengaturan, info demo tidak
    ditampilkan agar layar login tidak memberi kredensial yang salah.
    """
    if not is_local_preview():
        return None
    username = _secret("ADMIN_USERNAME")
    password = _secret("ADMIN_PASSWORD")
    if not username or not password:
        return None
    try:
        row = users.find_by_username(normalize_username(username))
        if not row:
            return None
        _hasher.verify(row["password_hash"], password)
    except Exception:
        return None
    return username, password


def _secret(key: str) -> str | None:
    nilai = None
    try:
        if key in st.secrets:
            nilai = st.secrets[key]
    except Exception:
        nilai = None
    return str(nilai) if nilai else os.environ.get(key)


def _seed_admin() -> None:
    """Buat admin pertama hanya bila tabel users masih kosong."""
    if users.count_users() > 0:
        return
    username = _secret("ADMIN_USERNAME")
    password = _secret("ADMIN_PASSWORD")
    if not username or not password:
        return
    try:
        nama = validate_username(username)
        sandi = validate_password(password)
    except AuthError:
        return
    try:
        users.insert_user(nama, hash_password(sandi), "admin")
    except UniqueViolation:
        pass


@st.cache_resource(show_spinner=False)
def _init_once() -> None:
    users.ensure_schema()
    _seed_admin()


def bootstrap() -> None:
    if users.database_url() is None:
        return
    try:
        _init_once()
    except Exception:
        # Halaman login akan menampilkan pesan koneksi bila database tidak terjangkau.
        pass


def user_count() -> int:
    return users.count_users()
