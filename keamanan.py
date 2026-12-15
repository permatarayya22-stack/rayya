"""keamanan.py - pintu masuk keamanan akun KOSPACE.

Lapisan tipis di folder root yang meneruskan seluruh simbol dari
`kospace/auth.py` dan `kospace/users.py`:

* **Hash sandi Argon2id** - `hash_password()`, `verify_password()`;
* **Login & sesi** - `authenticate()`, `start_session()`, `logout()`,
  `current_user()`, `current_role()`;
* **Wajib ganti sandi sementara** - `reset_password()` menandai
  `harus_ganti_password = True` sehingga `must_change_password()` bernilai
  benar dan login berikutnya dipaksa mengganti sandi lewat
  `change_password()`;
* **Kelola akun** - `register()`, `approve_registration()`,
  `reject_registration()`, `create_admin()`, `set_account_status()`,
  `update_user_profile()`;
* **Matriks izin** - `PERMISSIONS`, `require()`, `require_admin()`,
  `require_read()`, `require_accounts()`.

Tidak ada logika yang digandakan; semua tetap milik paket `kospace`.
"""

from __future__ import annotations

from kospace import auth as _auth
from kospace import users as _users

# ---------------------------------------------------------------------------
# Dari `kospace/auth.py`
# ---------------------------------------------------------------------------
from kospace.auth import (  # noqa: F401
    MAKS_PASSWORD,
    MAKS_PERCOBAAN,
    MENIT_KUNCI,
    MIN_PASSWORD,
    PERMISSIONS,
    ROLE_ADMIN,
    ROLE_OWNER,
    ROLE_PENGHUNI,
    ROLES,
    STATUS_AKTIF,
    STATUS_DITOLAK,
    STATUS_MENUNGGU,
    STATUS_NONAKTIF,
    STATUSES,
    AuthError,
    AuthorizationError,
    admin_can_reset,
    allowed,
    approve_registration,
    authenticate,
    bootstrap,
    can_export,
    can_manage_accounts,
    can_manage_admins,
    can_manage_operational,
    can_view_reports,
    change_password,
    check_registration_status,
    create_admin,
    current_role,
    current_user,
    hash_password,
    is_admin,
    is_admin_only,
    is_logged_in,
    is_owner,
    is_penghuni,
    is_staff,
    logout,
    must_change_password,
    normalize_role,
    normalize_username,
    pending_registrations,
    refresh_session,
    register,
    reject_registration,
    require,
    require_accounts,
    require_admin,
    require_operational,
    require_owner,
    require_penghuni_sendiri,
    require_read,
    reset_initial_accounts,
    reset_password,
    role_label,
    seed_demo_users,
    seed_initial_accounts,
    set_account_status,
    start_session,
    update_own_profile,
    update_user_profile,
    user_count,
    validate_nama,
    validate_password,
    validate_role,
    validate_telepon,
    validate_username,
    verify_password,
)

# ---------------------------------------------------------------------------
# Dari `kospace/users.py` (tabel `users` - SQLite/Postgres)
# ---------------------------------------------------------------------------
from kospace.users import (  # noqa: F401
    USER_COLUMNS,
    count_pending,
    count_role,
    count_users,
    database_url,
    ensure_schema,
    find_by_penghuni,
    find_by_username,
    get_user,
    insert_user,
    is_sqlite,
    link_penghuni,
    list_users,
    record_login_failure,
    record_login_success,
    set_active,
    set_password_hash,
    set_profile,
    set_status,
    username_exists,
)


def okupansi_sandi() -> dict:
    """Konfigurasi kebijakan sandi yang berlaku (untuk diagnosa/dokumentasi)."""
    return {
        "algoritma": "Argon2id",
        "panjang_minimum": MIN_PASSWORD,
        "panjang_maksimum": MAKS_PASSWORD,
        "maks_percobaan_gagal": MAKS_PERCOBAAN,
        "menit_kunci": MENIT_KUNCI,
    }


# Nama modul asli tetap terbuka lewat atribut (`keamanan.auth.PERMISSIONS`, dst.)
auth = _auth
users = _users

__all__ = [
    "MAKS_PASSWORD", "MAKS_PERCOBAAN", "MENIT_KUNCI", "MIN_PASSWORD",
    "PERMISSIONS", "ROLE_ADMIN", "ROLE_OWNER", "ROLE_PENGHUNI", "ROLES",
    "STATUS_AKTIF", "STATUS_DITOLAK", "STATUS_MENUNGGU", "STATUS_NONAKTIF",
    "STATUSES", "AuthError", "AuthorizationError", "admin_can_reset",
    "allowed", "approve_registration", "authenticate", "bootstrap",
    "can_export", "can_manage_accounts", "can_manage_admins",
    "can_manage_operational", "can_view_reports", "change_password",
    "check_registration_status", "create_admin", "current_role",
    "current_user", "hash_password", "is_admin", "is_admin_only",
    "is_logged_in", "is_owner", "is_penghuni", "is_staff", "logout",
    "must_change_password", "normalize_role", "normalize_username",
    "pending_registrations", "refresh_session", "register",
    "reject_registration", "require", "require_accounts", "require_admin",
    "require_operational", "require_owner", "require_penghuni_sendiri",
    "require_read", "reset_initial_accounts", "reset_password", "role_label",
    "seed_demo_users", "seed_initial_accounts", "set_account_status",
    "start_session", "update_own_profile", "update_user_profile",
    "user_count", "validate_nama", "validate_password", "validate_role",
    "validate_telepon", "validate_username", "verify_password",
    "USER_COLUMNS", "count_pending", "count_role", "count_users",
    "database_url", "ensure_schema", "find_by_penghuni", "find_by_username",
    "get_user", "insert_user", "is_sqlite", "link_penghuni", "list_users",
    "record_login_failure", "record_login_success", "set_active",
    "set_password_hash", "set_profile", "set_status", "username_exists",
    "okupansi_sandi", "auth", "users",
]
