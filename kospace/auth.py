"""KOSPACE - Autentikasi & otorisasi tiga peran (Owner, Admin, Penghuni).

Aturan penting:
- Satu halaman login untuk ketiga peran; pengalihan dashboard mengikuti role.
- Password selalu disimpan sebagai hash Argon2id, minimal 12 karakter.
- Hanya akun berstatus "Aktif" yang boleh masuk.
- Akun dengan harus_ganti_password = True wajib mengganti password dulu.
- Hak akses diperiksa lagi di lapisan proses (bukan hanya menyembunyikan menu).
"""

from __future__ import annotations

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

# ---------------------------------------------------------------------------
# Peran
# ---------------------------------------------------------------------------
ROLE_OWNER = "owner"
ROLE_ADMIN = "admin"
ROLE_PENGHUNI = "penghuni"

ROLES = {
    ROLE_OWNER: "Owner",
    ROLE_ADMIN: "Admin",
    ROLE_PENGHUNI: "Penghuni",
}

# Status akun
STATUS_AKTIF = "Aktif"
STATUS_MENUNGGU = "Menunggu Verifikasi"
STATUS_DITOLAK = "Ditolak"
STATUS_NONAKTIF = "Nonaktif"

STATUSES = (STATUS_AKTIF, STATUS_MENUNGGU, STATUS_DITOLAK, STATUS_NONAKTIF)

DASHBOARD = {
    ROLE_OWNER: "Dashboard Owner",
    ROLE_ADMIN: "Dashboard Admin",
    ROLE_PENGHUNI: "Dashboard Penghuni",
}

# Role lama yang masih mungkin muncul di database sebelum migrasi.
_LEGACY_ROLE = {"pengelola": ROLE_ADMIN, "pemilik": ROLE_OWNER}

_SESSION_KEY = "auth_user"
_USERNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,49}$")

_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=4)
_DUMMY_HASH = _hasher.hash("kospace-dummy-password")


class AuthError(Exception):
    """Kesalahan autentikasi yang aman ditampilkan ke pengguna."""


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


def validate_nama(value) -> str:
    nama = str(value or "").strip()
    if not nama:
        raise AuthError("Nama wajib diisi.")
    if len(nama) > 80:
        raise AuthError("Nama maksimal 80 karakter.")
    return nama


def validate_telepon(value: str, wajib: bool = True) -> str | None:
    teks = str(value or "").strip()
    if not teks:
        if wajib:
            raise AuthError("Nomor telepon wajib diisi.")
        return None
    bersih = re.sub(r"[\s\-]", "", teks)
    if not re.fullmatch(r"\+?\d{8,18}", bersih):
        raise AuthError("Nomor telepon tidak valid. Gunakan 8-18 digit angka.")
    return teks


def role_label(value) -> str:
    role = normalize_role(value)
    return ROLES.get(role or "", "-")


def normalize_role(value) -> str | None:
    role = str(value or "").strip().lower()
    role = _LEGACY_ROLE.get(role, role)
    return role if role in ROLES else None


def validate_role(value) -> str:
    role = normalize_role(value)
    if role is None:
        raise AuthError("Peran pengguna tidak dikenal.")
    return role


# ---------------------------------------------------------------------------
# Log
# ---------------------------------------------------------------------------
def _catat_log(aksi: str, keterangan: str) -> None:
    try:
        from . import db

        with db.connection() as conn:
            db.log(conn, aksi, "Pengguna", keterangan)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Sesi & pemeriksaan hak akses
# ---------------------------------------------------------------------------
def current_user() -> dict | None:
    return st.session_state.get(_SESSION_KEY)


def is_logged_in() -> bool:
    return current_user() is not None


def current_role() -> str | None:
    user = current_user()
    return normalize_role((user or {}).get("role"))


def is_owner() -> bool:
    return current_role() == ROLE_OWNER


def is_admin() -> bool:
    """True untuk Owner maupun Admin (keduanya mengelola operasional)."""
    return current_role() in (ROLE_OWNER, ROLE_ADMIN)


def is_admin_only() -> bool:
    return current_role() == ROLE_ADMIN


def is_penghuni() -> bool:
    return current_role() == ROLE_PENGHUNI


def can_manage_operational() -> bool:
    """Owner & Admin: kamar, penghuni, sewa, pembayaran."""
    return is_admin()


def can_manage_admins() -> bool:
    """Hanya Owner yang boleh membuat/mengubah akun Admin."""
    return is_owner()


def can_manage_accounts() -> bool:
    """Owner & Admin boleh memverifikasi pendaftaran penghuni."""
    return is_admin()


def require_operational(aksi: str = "Tindakan ini") -> None:
    if not can_manage_operational():
        raise AuthError(f"{aksi} hanya dapat dilakukan oleh Owner atau Admin.")


def require_owner(aksi: str = "Tindakan ini") -> None:
    if not can_manage_admins():
        raise AuthError(f"{aksi} hanya dapat dilakukan oleh Owner.")


def require_accounts(aksi: str = "Tindakan ini") -> None:
    if not can_manage_accounts():
        raise AuthError(f"{aksi} hanya dapat dilakukan oleh Owner atau Admin.")


def _row_to_session(row: dict) -> dict:
    role = normalize_role(row.get("role")) or ROLE_PENGHUNI
    nama = (row.get("nama") or "").strip() or row["username"]
    return {
        "id": row["id"],
        "username": row["username"],
        "nama": nama,
        "role": role,
        "penghuni_id": row.get("penghuni_id"),
        "harus_ganti_password": bool(row.get("harus_ganti_password")),
    }


def start_session(user: dict) -> None:
    st.session_state[_SESSION_KEY] = _row_to_session(user)


def refresh_session() -> None:
    """Segarkan data sesi dari database (mis. setelah verifikasi/tautan)."""
    user = current_user()
    if not user:
        return
    row = users.get_user(user["id"])
    if row:
        st.session_state[_SESSION_KEY] = _row_to_session(row)


def logout() -> None:
    for kunci in list(st.session_state):
        if kunci.startswith(("auth_user", "reg_", "login_")):
            st.session_state.pop(kunci, None)
    st.session_state.pop(_SESSION_KEY, None)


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
    """Kembalikan data user bila kredensial valid & akun aktif, selain itu raise."""
    nama = normalize_username(username)
    sandi = str(password or "")
    if not nama or not sandi:
        raise AuthError("Username dan password wajib diisi.")

    row = users.find_by_username(nama)
    if row is None:
        verify_password(_DUMMY_HASH, sandi)
        raise AuthError("Username atau password salah.")

    if _is_locked(row):
        sisa = _sisa_menit(row["locked_until"])
        raise AuthError(f"Akun terkunci sementara. Coba lagi dalam {sisa} menit.")

    if not verify_password(row["password_hash"], sandi):
        users.record_login_failure(row["id"], MAKS_PERCOBAAN, MENIT_KUNCI)
        raise AuthError("Username atau password salah.")

    status = str(row.get("status_akun") or "").strip()
    if status == STATUS_MENUNGGU:
        raise AuthError(
            "Akun masih menunggu verifikasi Owner atau Admin. "
            "Anda belum dapat masuk ke dashboard."
        )
    if status == STATUS_DITOLAK:
        raise AuthError("Pendaftaran akun ini ditolak. Hubungi pengelola kos.")
    if status == STATUS_NONAKTIF:
        raise AuthError("Akun ini dinonaktifkan. Hubungi Owner atau Admin.")
    if status != STATUS_AKTIF:
        raise AuthError("Status akun tidak valid. Hubungi Owner atau Admin.")

    if _needs_rehash(row["password_hash"]):
        users.set_password_hash(row["id"], hash_password(sandi))

    users.record_login_success(row["id"])
    return row


# ---------------------------------------------------------------------------
# Akun awal (Owner & Admin) - hanya dibuat sekali
# ---------------------------------------------------------------------------
SEED_ACCOUNTS = (
    ("Rayya", "owner.rayya", "ownerkospace2026", ROLE_OWNER),
    ("Aurel", "admin.aurel", "admin1aurel#kospace", ROLE_ADMIN),
    ("Alya", "admin.alya", "admin1alya#kospace", ROLE_ADMIN),
    ("Shintia", "admin.shintia", "admin1shintia#kospace", ROLE_ADMIN),
)

_SEED_FLAG = "akun_awal_v2"


def seed_initial_accounts() -> list[str]:
    """Buat akun awal Owner & Admin sekali saja.

    Ditandai lewat tabel meta agar tidak terduplikasi setiap aplikasi
    dijalankan, dan juga aman bila row sudah ada (dilewati, tidak ditimpa).
    """
    from . import db

    if db.get_meta("akun_awal") == "1":
        return []
    dibuat: list[str] = []
    for nama, username, sandi, role in SEED_ACCOUNTS:
        if users.find_by_username(username) is not None:
            continue
        try:
            users.insert_user(
                username,
                hash_password(sandi),
                role,
                penghuni_id=None,
                nama=nama,
                status_akun=STATUS_AKTIF,
                harus_ganti_password=True,
            )
            dibuat.append(f"{username} ({role_label(role)})")
        except (UniqueViolation, Exception):
            continue
    db.set_meta("akun_awal", "1")
    if dibuat:
        _catat_log("Sistem", "Akun awal dibuat: " + ", ".join(dibuat))
    return dibuat


def reset_initial_accounts(timpa_password: bool = False) -> list[str]:
    """Buat ulang akun awal bila terhapus (mis. database akun di-reset).

    Secara default akun yang SUDAH ADA tidak disentuh sama sekali, supaya
    password baru yang sudah diganti pengguna tidak ikut terhapus.

    `timpa_password=True` hanya dipakai bila pemilik sistem memang lupa
    password-nya: password dikembalikan ke nilai awal dan pengguna wajib
    menggantinya pada login berikutnya. Aksi ini tidak boleh otomatis.
    """
    from . import db

    dibuat: list[str] = []
    for nama, username, sandi, role in SEED_ACCOUNTS:
        row = users.find_by_username(username)
        if row is not None:
            if not timpa_password:
                # Akun sudah ada: biarkan apa adanya (password milik pengguna).
                continue
            users.set_password_hash(row["id"], hash_password(sandi), harus_ganti=True)
            users.set_status(row["id"], STATUS_AKTIF)
            users.link_penghuni(row["id"], None)
            users.set_profile(row["id"], nama, None)
            dibuat.append(f"{username} (password direset)")
            continue
        users.insert_user(
            username,
            hash_password(sandi),
            role,
            nama=nama,
            status_akun=STATUS_AKTIF,
            harus_ganti_password=True,
        )
        dibuat.append(f"{username} (dibuat)")
    db.set_meta("akun_awal", "1")
    if dibuat:
        _catat_log("Sistem", "Akun awal disiapkan ulang: " + ", ".join(dibuat))
    return dibuat


# Bila secrets masih menyediakan ADMIN_USERNAME/ADMIN_PASSWORD (instalasi lama),
# akun tersebut dipertahankan sebagai Owner pertama agar tidak ada yang terkunci.
def _seed_legacy_owner() -> None:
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
        users.insert_user(
            nama, hash_password(sandi), ROLE_OWNER,
            nama="Owner", status_akun=STATUS_AKTIF, harus_ganti_password=True,
        )
    except UniqueViolation:
        pass


def seed_demo_users() -> list[str]:
    """Akun penghuni contoh untuk demo (dihubungkan ke data penghuni)."""
    require_owner("Membuat akun demo")
    from . import db

    demo = (
        ("Intan Permata", "penghuni.intan", "IntanKos2026!", "Intan Permata"),
        ("Salsabila Putri", "penghuni.salsa", "SalsaKos2026!", "Salsabila Putri"),
    )
    siap: list[str] = []
    for nama, username, sandi, nama_penghuni in demo:
        with db.connection() as conn:
            row = conn.execute(
                "SELECT id_penghuni FROM penghuni WHERE nama = ?", (nama_penghuni,)
            ).fetchone()
        if row is None:
            continue
        tautan = row["id_penghuni"]
        ada = users.find_by_username(username)
        if ada is None:
            users.insert_user(
                username, hash_password(sandi), ROLE_PENGHUNI,
                penghuni_id=tautan, nama=nama, status_akun=STATUS_AKTIF,
            )
        else:
            users.set_password_hash(ada["id"], hash_password(sandi), harus_ganti=False)
            users.link_penghuni(ada["id"], tautan)
            users.set_profile(ada["id"], nama, ada.get("telepon"))
            users.set_status(ada["id"], STATUS_AKTIF)
        siap.append(username)
    if siap:
        _catat_log("Data contoh", "Akun demo disiapkan: " + ", ".join(siap))
    return siap


# ---------------------------------------------------------------------------
# Pendaftaran mandiri (calon Penghuni)
# ---------------------------------------------------------------------------
def register(nama, telepon, username, password, confirm) -> dict:
    """Daftar akun baru; role otomatis Penghuni, status Menunggu Verifikasi."""
    nama_bersih = validate_nama(nama)
    telepon_bersih = validate_telepon(telepon, wajib=True)
    user_bersih = validate_username(username)
    sandi = validate_password(password)
    if str(password) != str(confirm):
        raise AuthError("Konfirmasi password tidak sama.")
    if users.username_exists(user_bersih):
        raise AuthError(f"Username {user_bersih} sudah dipakai. Pilih username lain.")
    try:
        return users.insert_user(
            user_bersih,
            hash_password(sandi),
            ROLE_PENGHUNI,
            penghuni_id=None,
            nama=nama_bersih,
            telepon=telepon_bersih,
            status_akun=STATUS_MENUNGGU,
        )
    except UniqueViolation:
        raise AuthError(f"Username {user_bersih} sudah dipakai. Pilih username lain.") from None


def check_registration_status(username) -> dict | None:
    """Cek status pendaftaran tanpa login (butuh username + telepon)."""
    row = users.find_by_username(normalize_username(username))
    return row


# ---------------------------------------------------------------------------
# Verifikasi pendaftaran (Owner & Admin)
# ---------------------------------------------------------------------------
def pending_registrations() -> list[dict]:
    require_accounts("Melihat pendaftaran")
    return users.list_users(role=ROLE_PENGHUNI, status=STATUS_MENUNGGU)


def approve_registration(user_id, penghuni_id: str) -> None:
    """Setujui pendaftaran dan hubungkan ke data penghuni yang SUDAH ADA."""
    require_accounts("Memverifikasi akun")
    from . import db

    row = users.get_user(user_id)
    if row is None:
        raise AuthError("Pendaftaran tidak ditemukan.")
    if normalize_role(row.get("role")) != ROLE_PENGHUNI:
        raise AuthError("Hanya pendaftaran berperan Penghuni yang dapat diverifikasi.")
    if str(row.get("status_akun")) != STATUS_MENUNGGU:
        raise AuthError("Pendaftaran ini sudah diproses.")
    tautan = str(penghuni_id or "").strip()
    if not tautan:
        raise AuthError(
            "Pilih data penghuni yang sesuai agar akun bisa terhubung. "
            "Jangan membuat data penghuni baru bila orangnya sudah terdaftar."
        )
    # PENTING: tabel `users` bisa berada di database terpisah (Supabase/Postgres)
    # saat koneksi db lokal hanya SQLite. Karena itu semua akses ke `users`
    # WAJIB lewat modul `users`, tidak boleh lewat `db.connection()`.
    daftar_penghuni = {p["id_penghuni"]: p for p in db.list_penghuni()}
    if tautan not in daftar_penghuni:
        raise AuthError(
            "Data penghuni tidak ditemukan. Tambahkan dulu lewat menu Penghuni."
        )
    lain = users.find_by_penghuni(tautan, hanya_aktif=True, kecuali_id=user_id)
    if lain is not None:
        raise AuthError(
            f"Data penghuni tersebut sudah terhubung dengan akun {lain['username']}."
        )
    users.link_penghuni(user_id, tautan)
    users.set_status(user_id, STATUS_AKTIF)
    _catat_log(
        "Verifikasi", f"Pendaftaran {row['username']} disetujui → penghuni {tautan}"
    )


def reject_registration(user_id, alasan: str = "") -> None:
    require_accounts("Menolak pendaftaran")
    row = users.get_user(user_id)
    if row is None:
        raise AuthError("Pendaftaran tidak ditemukan.")
    if str(row.get("status_akun")) != STATUS_MENUNGGU:
        raise AuthError("Pendaftaran ini sudah diproses.")
    users.set_status(user_id, STATUS_DITOLAK)
    teks = f"Pendaftaran {row['username']} ditolak"
    if str(alasan or "").strip():
        teks += f": {str(alasan).strip()[:200]}"
    _catat_log("Verifikasi", teks)


# ---------------------------------------------------------------------------
# Kelola akun
# ---------------------------------------------------------------------------
def create_admin(nama, username, password, telepon=None) -> str:
    """Owner membuat akun Admin baru (password awal wajib diganti)."""
    require_owner("Membuat akun Admin")
    nama_bersih = validate_nama(nama)
    user_bersih = validate_username(username)
    sandi = validate_password(password)
    telp = validate_telepon(telepon, wajib=False)
    if users.username_exists(user_bersih):
        raise AuthError(f"Username {user_bersih} sudah dipakai. Username harus unik.")
    try:
        users.insert_user(
            user_bersih, hash_password(sandi), ROLE_ADMIN,
            nama=nama_bersih, telepon=telp, status_akun=STATUS_AKTIF,
            harus_ganti_password=True,
        )
    except UniqueViolation:
        raise AuthError(f"Username {user_bersih} sudah dipakai.") from None
    _catat_log("Tambah", f"Akun Admin {user_bersih} dibuat oleh owner")
    return user_bersih


def update_user_profile(user_id, nama, telepon=None) -> None:
    require_owner("Mengubah data akun")
    row = users.get_user(user_id)
    if row is None:
        raise AuthError("Akun tidak ditemukan.")
    if normalize_role(row.get("role")) == ROLE_OWNER:
        raise AuthError("Akun Owner tidak dapat diubah dari halaman ini.")
    users.set_profile(user_id, validate_nama(nama), validate_telepon(telepon, wajib=False))
    _catat_log("Ubah", f"Data akun {row['username']} diperbarui")


def set_account_status(user_id, aktif: bool) -> None:
    """Aktif/nonaktifkan akun. Owner tidak dapat dinonaktifkan siapa pun."""
    require_owner("Mengubah status akun")
    row = users.get_user(user_id)
    if row is None:
        raise AuthError("Akun tidak ditemukan.")
    role = normalize_role(row.get("role"))
    if role == ROLE_OWNER:
        raise AuthError("Akun Owner tidak dapat dinonaktifkan.")
    if row["id"] == (current_user() or {}).get("id"):
        raise AuthError("Anda tidak dapat mengubah status akun sendiri.")
    if not aktif and str(row.get("status_akun")) == STATUS_MENUNGGU:
        users.set_status(user_id, STATUS_DITOLAK)
    else:
        users.set_status(user_id, STATUS_AKTIF if aktif else STATUS_NONAKTIF)
    _catat_log(
        "Ubah", f"Akun {row['username']} {'diaktifkan' if aktif else 'dinonaktifkan'}"
    )


def reset_password(user_id, password) -> None:
    """Reset password dengan aturan peran:

    - Owner : Admin & Penghuni
    - Admin : Penghuni saja
    - Tidak ada yang boleh mereset password Owner / Admin lain (kecuali Owner
      mereset Admin), dan tidak ada yang mereset dirinya lewat jalur ini.
    """
    aktor = current_user()
    if not aktor:
        raise AuthError("Sesi berakhir. Silakan masuk kembali.")
    target = users.get_user(user_id)
    if target is None:
        raise AuthError("Akun tidak ditemukan.")
    role_target = normalize_role(target.get("role"))
    role_aktor = normalize_role(aktor.get("role"))
    if role_target == ROLE_OWNER:
        raise AuthError("Password akun Owner tidak dapat direset dari halaman ini.")
    if role_aktor == ROLE_ADMIN and role_target != ROLE_PENGHUNI:
        raise AuthError("Admin hanya dapat mengatur ulang password Penghuni.")
    if role_aktor == ROLE_OWNER and role_target not in (ROLE_ADMIN, ROLE_PENGHUNI):
        raise AuthError("Target reset password tidak valid.")
    if role_aktor not in (ROLE_OWNER, ROLE_ADMIN):
        raise AuthError("Anda tidak memiliki hak untuk mereset password.")
    if target["id"] == aktor["id"]:
        raise AuthError("Gunakan menu ganti password untuk akun sendiri.")
    sandi = validate_password(password)
    users.set_password_hash(target["id"], hash_password(sandi), harus_ganti=True)
    _catat_log("Ubah sandi", f"Password {target['username']} direset (wajib ganti) oleh {aktor['username']}")


def admin_can_reset(user: dict) -> bool:
    return normalize_role(user.get("role")) in (ROLE_OWNER, ROLE_ADMIN)


# ---------------------------------------------------------------------------
# Ganti password mandiri (semua peran)
# ---------------------------------------------------------------------------
def change_password(old, new, confirm=None, wajib: bool = False) -> dict:
    """Ganti sandi sendiri. Bila wajib=True (paksa ganti) password lama tidak diminta."""
    user = current_user()
    if user is None:
        raise AuthError("Sesi berakhir. Silakan masuk kembali.")
    sandi_baru = validate_password(new)
    if confirm is not None and str(new) != str(confirm):
        raise AuthError("Konfirmasi password baru tidak sama.")
    row = users.get_user(user["id"])
    if row is None:
        raise AuthError("Akun tidak ditemukan.")
    if not wajib:
        if not verify_password(row["password_hash"], str(old or "")):
            raise AuthError("Password lama salah.")
    if verify_password(row["password_hash"], sandi_baru):
        raise AuthError("Password baru harus berbeda dari password lama.")
    users.set_password_hash(row["id"], hash_password(sandi_baru), harus_ganti=False)
    st.session_state[_SESSION_KEY] = {**user, "harus_ganti_password": False}
    _catat_log("Ubah sandi", f"{row['username']} mengganti password sendiri")
    return users.get_user(row["id"]) or row


def must_change_password() -> bool:
    user = current_user() or {}
    return bool(user.get("harus_ganti_password"))


# ---------------------------------------------------------------------------
# Profil sendiri
# ---------------------------------------------------------------------------
def update_own_profile(nama=None, telepon=None) -> None:
    user = current_user()
    if user is None:
        raise AuthError("Sesi berakhir. Silakan masuk kembali.")
    row = users.get_user(user["id"])
    if row is None:
        raise AuthError("Akun tidak ditemukan.")
    nama_baru = validate_nama(nama) if nama is not None else row.get("nama") or ""
    telp_baru = validate_telepon(telepon, wajib=False) if telepon is not None else row.get("telepon")
    users.set_profile(row["id"], nama_baru, telp_baru)
    st.session_state[_SESSION_KEY] = {**user, "nama": nama_baru}


# ---------------------------------------------------------------------------
# Konfigurasi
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


def _secret(key: str) -> str | None:
    nilai = None
    try:
        if key in st.secrets:
            nilai = st.secrets[key]
    except Exception:
        nilai = None
    return str(nilai) if nilai else os.environ.get(key)


@st.cache_resource(show_spinner=False)
def _init_once() -> None:
    users.ensure_schema()
    seed_initial_accounts()
    _seed_legacy_owner()


def bootstrap() -> None:
    if users.database_url() is None:
        return
    try:
        _init_once()
    except Exception:
        # Halaman login menampilkan pesan koneksi bila database tidak terjangkau.
        pass


def user_count() -> int:
    return users.count_users()
