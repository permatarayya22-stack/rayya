"""KOSPACE - Autentikasi & otorisasi tiga peran (Owner, Admin, Penghuni).

Matriks hak akses (lihat docs/02_rancangan_akses_dan_dasbor.md):

- Owner    : MURNI BACA-SAJA. Membaca dashboard keputusan bisnis, riwayat
             transaksi, log aktivitas, dan mengunduh CSV. Tidak boleh menulis.
- Admin    : Pengawas sekaligus pengelola operasional. Semua tindakan tulis
             (master data, verifikasi pendaftaran, transaksi, pembatalan,
             kelola akun) HANYA milik Admin.
- Penghuni : Pengguna layanan. Mendaftar sendiri, mengelola data dirinya,
             mengajukan sewa/pembayaran miliknya, mencetak kuitansi sendiri.

Aturan penting:
- Satu halaman login untuk ketiga peran; pengalihan dashboard mengikuti role.
- Password selalu disimpan sebagai hash Argon2id, minimal 12 karakter.
- Hanya akun berstatus "Aktif" yang boleh masuk.
- Akun dengan harus_ganti_password = True wajib mengganti password dulu.
- Hak akses diperiksa lagi di lapisan proses (bukan hanya menyembunyikan menu).
  Fungsi `require_*` di bawah ini adalah gerbang otorisasi sisi server; setiap
  fungsi tulis di `logic.py` memanggilnya sebelum menyentuh database.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone

import streamlit as st
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError

try:  # psycopg hanya wajib saat memakai Supabase/Postgres.
    from psycopg.errors import UniqueViolation as _PgUniqueViolation
except Exception:  # pragma: no cover - SQLite saja tidak butuh psycopg

    class _PgUniqueViolation(Exception):
        """Pengganti saat psycopg tidak tersedia (mode SQLite)."""


UniqueViolation = _PgUniqueViolation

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


class AuthorizationError(AuthError):
    """Akses ditolak oleh pemeriksaan izin sisi server.

    Dibedakan dari AuthError biasa agar pengujian dapat memastikan bahwa
    penolakan benar-benar berasal dari lapisan otorisasi, bukan dari validasi
    formulir atau kegagalan database.
    """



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
    """True HANYA untuk Admin.

    Sejak revisi UAS, Owner bersifat baca-saja sehingga tidak lagi dihitung
    sebagai pengelola operasional. Nama fungsi dipertahankan agar pemanggil
    lama tetap kompatibel, tetapi maknanya kini "Admin saja".
    """
    return current_role() == ROLE_ADMIN


def is_admin_only() -> bool:
    return current_role() == ROLE_ADMIN


def is_penghuni() -> bool:
    return current_role() == ROLE_PENGHUNI


def is_staff() -> bool:
    """Owner atau Admin: boleh melihat data seluruh kos."""
    return current_role() in (ROLE_OWNER, ROLE_ADMIN)


# ---------------------------------------------------------------------------
# Matriks izin - satu sumber kebenaran untuk seluruh aplikasi
# ---------------------------------------------------------------------------
# Setiap aksi bisnis dipetakan ke peran yang diizinkan. UI membaca matriks ini
# untuk menyembunyikan tombol, dan `require()` menegakkannya di sisi server.
PERMISSIONS: dict[str, frozenset[str]] = {
    # --- Tindakan tulis operasional: HANYA Admin (dipindah dari Owner) ------
    "kamar.tulis": frozenset({ROLE_ADMIN}),
    "penghuni.tulis": frozenset({ROLE_ADMIN}),
    "sewa.tulis": frozenset({ROLE_ADMIN}),
    "pembayaran.tulis": frozenset({ROLE_ADMIN}),
    "transaksi.batal": frozenset({ROLE_ADMIN}),
    "verifikasi.kelola": frozenset({ROLE_ADMIN}),
    "akun.kelola": frozenset({ROLE_ADMIN}),
    "database.kelola": frozenset({ROLE_ADMIN}),
    # --- Tindakan baca: Owner, Admin, dan Penghuni (data miliknya sendiri) --
    "laporan.baca": frozenset({ROLE_OWNER, ROLE_ADMIN}),
    "riwayat.baca": frozenset({ROLE_OWNER, ROLE_ADMIN}),
    "log.baca": frozenset({ROLE_OWNER, ROLE_ADMIN}),
    "ekspor.csv": frozenset({ROLE_OWNER, ROLE_ADMIN}),
    "portal.baca": frozenset({ROLE_PENGHUNI}),
    "portal.ajukan": frozenset({ROLE_PENGHUNI}),
    "kuitansi.cetak": frozenset({ROLE_OWNER, ROLE_ADMIN, ROLE_PENGHUNI}),
}


def allowed(aksi: str) -> bool:
    """True bila peran pengguna saat ini diizinkan melakukan `aksi`."""
    peran = current_role()
    if peran is None:
        return False
    return peran in PERMISSIONS.get(aksi, frozenset())


def require(aksi: str, pesan: str | None = None) -> None:
    """Gerbang otorisasi sisi server.

    Dipanggil oleh setiap fungsi tulis di `logic.py`/`auth.py`. Bila peran
    pengguna tidak berhak, `AuthorizationError` dilempar SEBELUM database
    disentuh sehingga data lama tetap utuh.
    """
    if not allowed(aksi):
        if pesan:
            raise AuthorizationError(pesan)
        raise AuthorizationError(
            f"Akses ditolak: tindakan '{aksi}' tidak diizinkan untuk peran "
            f"{role_label(current_role())}."
        )


def can_manage_operational() -> bool:
    """Admin saja: kamar, penghuni, sewa, pembayaran, pembatalan."""
    return allowed("kamar.tulis")


def can_manage_admins() -> bool:
    """Admin saja: membuat/mengubah akun Admin & pengguna lain."""
    return allowed("akun.kelola")


def can_manage_accounts() -> bool:
    """Admin saja: memverifikasi pendaftaran penghuni."""
    return allowed("verifikasi.kelola")


def can_view_reports() -> bool:
    return allowed("laporan.baca")


def can_export() -> bool:
    return allowed("ekspor.csv")


def require_operational(aksi: str = "Tindakan ini") -> None:
    if not can_manage_operational():
        raise AuthorizationError(
            f"{aksi} hanya dapat dilakukan oleh Admin. "
            "Owner bersifat baca-saja (read-only)."
        )


def require_admin(aksi: str = "Tindakan ini") -> None:
    """Alias tegas untuk `require_operational`."""
    require_operational(aksi)


def require_owner(aksi: str = "Tindakan ini") -> None:
    """Dipertahankan untuk kompatibilitas; kini berarti "hanya Admin"."""
    if not can_manage_admins():
        raise AuthorizationError(
            f"{aksi} hanya dapat dilakukan oleh Admin. "
            "Owner tidak mengelola akun pengguna."
        )


def require_accounts(aksi: str = "Tindakan ini") -> None:
    if not can_manage_accounts():
        raise AuthorizationError(
            f"{aksi} hanya dapat dilakukan oleh Admin."
        )


def require_read(aksi: str = "Tindakan ini") -> None:
    if not can_view_reports():
        raise AuthorizationError(f"{aksi} hanya dapat dilakukan oleh Owner atau Admin.")


def require_penghuni_sendiri(penghuni_id, aksi: str = "Tindakan ini") -> None:
    """Penghuni hanya boleh menyentuh data miliknya sendiri."""
    user = current_user() or {}
    if normalize_role(user.get("role")) != ROLE_PENGHUNI:
        return  # Owner/Admin tidak dibatasi oleh aturan ini.
    if str(user.get("penghuni_id") or "") != str(penghuni_id or ""):
        raise AuthorizationError(
            f"{aksi} hanya dapat dilakukan untuk data Anda sendiri."
        )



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
            "Akun masih menunggu verifikasi Admin. "
            "Anda belum dapat masuk ke dashboard."
        )
    if status == STATUS_DITOLAK:
        raise AuthError("Pendaftaran akun ini ditolak. Hubungi pengelola kos.")
    if status == STATUS_NONAKTIF:
        raise AuthError("Akun ini dinonaktifkan. Hubungi Admin.")
    if status != STATUS_AKTIF:
        raise AuthError("Status akun tidak valid. Hubungi Admin.")

    if _needs_rehash(row["password_hash"]):
        users.set_password_hash(row["id"], hash_password(sandi))

    users.record_login_success(row["id"])
    return row


# ---------------------------------------------------------------------------
# Akun awal (Owner & Admin) - hanya dibuat sekali
# ---------------------------------------------------------------------------
# PENTING: password demo TIDAK ditulis di dalam kode aplikasi. Nilainya dibaca
# dari Secrets/ENV (KOSPACE_SEED_PASSWORD_*) atau dari berkas lokal
# `scripts/akun_demo.py` yang tidak di-commit (lihat .gitignore). Bila tidak
# ada sumber mana pun, akun awal tidak dibuat dan aplikasi menampilkan
# petunjuk pada halaman login - tidak ada kredensial bawaan yang bisa ditebak.
SEED_ACCOUNTS = (
    # (nama tampilan, username, role, kunci password di Secrets/ENV)
    ("Rayya", "owner.rayya", ROLE_OWNER, "OWNER_RAYA"),
    ("Aurel", "admin.aurel", ROLE_ADMIN, "ADMIN_AUREL"),
    ("Alya", "admin.alya", ROLE_ADMIN, "ADMIN_ALYA"),
    ("Shintia", "admin.shintia", ROLE_ADMIN, "ADMIN_SHINTIA"),
)

_SEED_FLAG = "akun_awal_v3"


def _kunci_password(kunci: str) -> str | None:
    """Baca password akun awal dari Secrets/ENV, bukan dari kode."""
    nilai = _secret(f"KOSPACE_SEED_PASSWORD_{kunci}")
    if nilai:
        return nilai
    try:
        from scripts.akun_demo import PASSWORD_AWAL  # type: ignore

        return PASSWORD_AWAL.get(kunci)
    except Exception:
        return None


def _akun_awal_tersedia() -> list[tuple[str, str, str, str]]:
    """Daftar akun awal yang password-nya tersedia dari sumber aman."""
    hasil = []
    for nama, username, role, kunci in SEED_ACCOUNTS:
        sandi = _kunci_password(kunci)
        if sandi:
            hasil.append((nama, username, sandi, role))
    return hasil


def seed_initial_accounts() -> list[str]:
    """Buat akun awal Owner & Admin sekali saja.

    Ditandai lewat tabel meta agar tidak terduplikasi setiap aplikasi
    dijalankan, dan juga aman bila row sudah ada (dilewati, tidak ditimpa).
    """
    from . import db

    if db.get_meta(_SEED_FLAG) == "1":
        return []
    dibuat: list[str] = []
    for nama, username, sandi, role in _akun_awal_tersedia():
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
        except Exception:
            continue
    db.set_meta(_SEED_FLAG, "1")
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
    for nama, username, sandi, role in _akun_awal_tersedia():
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
    db.set_meta(_SEED_FLAG, "1")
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
    """Akun penghuni contoh untuk demo (dihubungkan ke data penghuni).

    Ini tindakan *bootstrap sistem*, bukan tindakan pengguna: ia dipanggil
    dari `logic.seed_demo()` saat database masih kosong (mis. Streamlit Cloud
    yang penyimpanannya bersifat sementara), ketika belum ada sesi sama sekali.
    Karena itu pemeriksaannya hanya berlaku bila ada pengguna yang sedang
    masuk — sama seperti `logic._wajib_operasional`.
    """
    pengguna = current_user()
    if pengguna is not None:
        require_admin("Membuat akun demo")
    from . import db

    # Password akun demo penghuni juga TIDAK ditulis di kode: dibaca dari
    # Secrets/ENV (KOSPACE_SEED_PASSWORD_PENGHUNI_INTAN, dst.) atau dari
    # `scripts/akun_demo.py`. Akun yang password-nya tidak tersedia dilewati.
    demo = (
        ("Intan Permata", "penghuni.intan", "PENGHUNI_INTAN", "Intan Permata"),
        ("Salsabila Putri", "penghuni.salsa", "PENGHUNI_SALSA", "Salsabila Putri"),
    )
    siap: list[str] = []
    for nama, username, kunci, nama_penghuni in demo:
        sandi = _kunci_password(kunci)
        if not sandi:
            continue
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
    """Admin membuat akun Admin baru (password awal wajib diganti)."""
    require_admin("Membuat akun Admin")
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
    _catat_log("Tambah", f"Akun Admin {user_bersih} dibuat oleh admin")
    return user_bersih


def update_user_profile(user_id, nama, telepon=None) -> None:
    require_admin("Mengubah data akun")
    row = users.get_user(user_id)
    if row is None:
        raise AuthError("Akun tidak ditemukan.")
    if normalize_role(row.get("role")) == ROLE_OWNER:
        raise AuthError("Akun Owner tidak dapat diubah dari halaman ini.")
    users.set_profile(user_id, validate_nama(nama), validate_telepon(telepon, wajib=False))
    _catat_log("Ubah", f"Data akun {row['username']} diperbarui")


def set_account_status(user_id, aktif: bool) -> None:
    """Aktif/nonaktifkan akun. Owner tidak dapat dinonaktifkan siapa pun."""
    require_admin("Mengubah status akun")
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
    """Reset password akun lain dengan aturan peran.

    - Admin : Admin & Penghuni (seluruh akun non-Owner)
    - Owner : tidak boleh mereset password siapa pun (baca-saja)
    - Tidak ada yang boleh mereset password akun Owner, dan tidak ada yang
      mereset dirinya sendiri lewat jalur ini (pakai menu ganti password).
    """
    require_admin("Mengatur ulang password")
    aktor = current_user()
    if not aktor:
        raise AuthError("Sesi berakhir. Silakan masuk kembali.")
    target = users.get_user(user_id)
    if target is None:
        raise AuthError("Akun tidak ditemukan.")
    role_target = normalize_role(target.get("role"))
    if role_target == ROLE_OWNER:
        raise AuthError("Password akun Owner tidak dapat direset dari halaman ini.")
    if role_target not in (ROLE_ADMIN, ROLE_PENGHUNI):
        raise AuthError("Target reset password tidak valid.")
    if target["id"] == aktor["id"]:
        raise AuthError("Gunakan menu ganti password untuk akun sendiri.")
    sandi = validate_password(password)
    users.set_password_hash(target["id"], hash_password(sandi), harus_ganti=True)
    _catat_log(
        "Ubah sandi",
        f"Password {target['username']} direset (wajib ganti) oleh {aktor['username']}",
    )


def admin_can_reset(user: dict) -> bool:
    """Hanya Admin yang boleh mereset password akun lain."""
    return normalize_role(user.get("role")) == ROLE_ADMIN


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
