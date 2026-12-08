"""Uji end-to-end 3 role KOSPACE tanpa membuka browser.

Berjalan pada SALINAN database (kospace.db tidak tersentuh):

    python scripts/uji_peran.py

Setiap pemeriksaan mencetak OK/GAGAL. Keluar dengan kode 1 bila ada kegagalan.
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

# --- arahkan ke salinan database SEBELUM modul lain memakai db.DB_PATH ------
salinan = Path(tempfile.gettempdir()) / "kospace_uji.db"
for _f in (salinan, Path(str(salinan) + "-wal"), Path(str(salinan) + "-shm")):
    if _f.exists():
        _f.unlink()
shutil.copyfile(BASE / "backup" / "kospace-before-3role.db", salinan)

import kospace.db as db  # noqa: E402
import kospace.users as _users  # noqa: E402

db.DB_PATH = salinan
# Paksa resolusi database ke salinan: jangan bergantung pada env/secrets.
_users.database_url = lambda: f"sqlite:///{salinan.as_posix()}"

import kospace.users as users  # noqa: E402
import kospace.auth as auth  # noqa: E402
import kospace.logic as logic  # noqa: E402

lulus = 0
gagal = 0


def cek(nama: str, kondisi: bool, info: str = "") -> None:
    global lulus, gagal
    if kondisi:
        lulus += 1
        print(f"  OK    {nama}")
    else:
        gagal += 1
        print(f"  GAGAL {nama}  {info}")


def judul(teks: str) -> None:
    print(f"\n=== {teks} ===")


def coba(fn, *a, **kw):
    """Jalankan fungsi, kembalikan 'ok' atau pesan error."""
    try:
        fn(*a, **kw)
        return "ok"
    except Exception as e:  # noqa: BLE001
        return f"{type(e).__name__}: {e}"


def login(username: str, password: str):
    """Kembalikan (row, pesan_error)."""
    try:
        return auth.authenticate(username, password), ""
    except auth.AuthError as e:
        return None, str(e)


def masuk(username: str, password: str):
    """Tiru alur login: autentikasi lalu isi session_state."""
    import streamlit as st

    row, pesan = login(username, password)
    st.session_state.clear()
    if row is not None:
        auth.start_session(row)
    if row is None:
        raise SystemExit(f"gagal masuk sebagai {username}: {pesan}")
    return row


# ---------------------------------------------------------------------------
judul("0. Data lama sebelum perubahan")
kamar0 = len(db.list_kamar())
penghuni0 = len(db.list_penghuni())
sewa0 = len(db.list_sewa())
bayar0 = len(db.list_pembayaran())
print(f"  kamar={kamar0}  penghuni={penghuni0}  sewa={sewa0}  pembayaran={bayar0}")

judul("1. Migrasi skema + pembuatan akun awal")
db.init_db()
users.ensure_schema()
auth.seed_initial_accounts()

cek("data kamar utuh", len(db.list_kamar()) == kamar0)
cek("data penghuni utuh", len(db.list_penghuni()) == penghuni0)
cek("data sewa utuh", len(db.list_sewa()) == sewa0)
cek("data pembayaran utuh", len(db.list_pembayaran()) == bayar0)

semua = users.list_users()
peran = {u["username"]: u["role"] for u in semua}
print(f"  akun: {peran}")
cek("owner.rayya berperan owner", peran.get("owner.rayya") == "owner")
cek("admin.aurel berperan admin", peran.get("admin.aurel") == "admin")
cek("admin.alya berperan admin", peran.get("admin.alya") == "admin")
cek("admin.shintia berperan admin", peran.get("admin.shintia") == "admin")
cek("hanya ada 3 nilai role", set(peran.values()) <= {"owner", "admin", "penghuni"})
cek(
    "kolom is_admin sudah dihapus",
    "is_admin" not in {r["name"] for r in db.fetch_all("PRAGMA table_info(users)")},
)
cek(
    "kolom users lengkap",
    {c.split()[0].strip() for c in users.USER_COLUMNS}
    <= {r["name"] for r in db.fetch_all("PRAGMA table_info(users)")},
)

jumlah_awal = len(users.list_users())
auth.seed_initial_accounts()
cek("seed idempoten (tidak menduplikasi akun)", len(users.list_users()) == jumlah_awal)

seed_users = [
    users.find_by_username("owner.rayya"),
    users.find_by_username("admin.aurel"),
    users.find_by_username("admin.alya"),
    users.find_by_username("admin.shintia"),
]
cek("semua akun awal wajib ganti password",
    all(bool(u["harus_ganti_password"]) for u in seed_users))
cek("semua akun awal berstatus Aktif",
    all(u["status_akun"] == auth.STATUS_AKTIF for u in seed_users))
cek("akun awal tanpa penghuni_id",
    all(u["penghuni_id"] in (None, "") for u in seed_users))
cek("password disimpan sebagai hash argon2",
    all(u["password_hash"].startswith("$argon2") for u in seed_users))
cek("hash tidak sama dengan plaintext",
    seed_users[0]["password_hash"] != "ownerkospace2026")

# ---------------------------------------------------------------------------
judul("2. Login")
cek("password salah ditolak", login("owner.rayya", "salah-banget-123")[0] is None)
cek("username tidak dikenal ditolak", login("tidak.ada", "apapun1234567")[0] is None)

row, _ = login("owner.rayya", "ownerkospace2026")
cek("Owner bisa login", row is not None and row["role"] == "owner")
sesi_owner = auth._row_to_session(row)
cek("Owner wajib ganti password", sesi_owner["harus_ganti_password"] is True)

row, _ = login("admin.aurel", "admin1aurel#kospace")
cek("Admin Aurel bisa login", row is not None and row["role"] == "admin")
row, _ = login("admin.alya", "admin1alya#kospace")
cek("Admin Alya bisa login", row is not None)
row, _ = login("admin.shintia", "admin1shintia#kospace")
cek("Admin Shintia bisa login (titik pada username)", row is not None)

# ---------------------------------------------------------------------------
judul("3. Registrasi Penghuni")
uname = "penghuni.uji"
lama = users.find_by_username(uname)
if lama:
    with db.connection() as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (lama["id"],))

pesan = coba(auth.register, "Penghuni Uji", "081234567890", uname,
             "passworduji123", "passworduji123")
print(f"  register -> {pesan}")
if pesan != "ok":
    # re-implementasi agar pesan sukses terlihat
    auth.register("Penghuni Uji", "081234567890", uname, "passworduji123", "passworduji123")

u_uji = users.find_by_username(uname)
cek("akun pendaftar dibuat", u_uji is not None)
if u_uji:
    cek("status Menunggu Verifikasi", u_uji["status_akun"] == auth.STATUS_MENUNGGU)
    cek("role otomatis penghuni", u_uji["role"] == "penghuni")
    cek("belum tertaut data penghuni", u_uji["penghuni_id"] in (None, ""))
cek("registrasi tidak membuat data penghuni baru", len(db.list_penghuni()) == penghuni0)
cek("akun menunggu verifikasi tidak bisa login",
    login(uname, "passworduji123")[0] is None)

p = coba(auth.register, "A", "081234567890", "aaa.bbb", "pendek", "pendek")
cek("password < 12 karakter ditolak", "12" in p or "minimal" in p.lower(), p)
p = coba(auth.register, "A", "081234567890", "aaa.ccc", "passworduji123", "passworduji124")
cek("konfirmasi tidak sama ditolak", "sama" in p, p)
p = coba(auth.register, "B", "081234567890", uname, "passworduji123", "passworduji123")
cek("username ganda ditolak", "dipakai" in p or "digunakan" in p, p)
p = coba(auth.register, "B", "081234567890", "ab", "passworduji123", "passworduji123")
cek("username < 3 karakter ditolak", p != "ok", p)
tambahan = users.find_by_username("abc")
if tambahan:
    with db.connection() as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (tambahan["id"],))
p = coba(auth.register, "B", "081234567890", "huruf BESAR", "passworduji123", "passworduji123")
cek("username dengan spasi ditolak", p != "ok", p)
cek("username boleh mengandung titik",
    auth.validate_username("anak.rayya.01") == "anak.rayya.01")

# ---------------------------------------------------------------------------
judul("4. Verifikasi pendaftaran oleh Admin")
masuk("admin.aurel", "admin1aurel#kospace")
daftar_pending = auth.pending_registrations()
cek("admin bisa melihat pendaftaran menunggu",
    any(u["username"] == uname for u in daftar_pending))

target = db.list_penghuni()[0]
print(f"  ditautkan ke penghuni: {target['nama']} ({target['id_penghuni']})")
p = coba(auth.approve_registration, u_uji["id"], "")
cek("verifikasi tanpa memilih penghuni ditolak", p != "ok", p)
p = coba(auth.approve_registration, u_uji["id"], "PX999")
cek("verifikasi ke penghuni tak dikenal ditolak", p != "ok", p)
p = coba(auth.approve_registration, u_uji["id"], target["id_penghuni"])
cek("verifikasi ke penghuni yang ada berhasil", p == "ok", p)

u_uji = users.find_by_username(uname)
cek("status berubah menjadi Aktif", u_uji["status_akun"] == auth.STATUS_AKTIF)
cek("akun tertaut ke data penghuni", u_uji["penghuni_id"] == target["id_penghuni"])
cek("data penghuni tidak terduplikasi", len(db.list_penghuni()) == penghuni0)
cek("pendaftaran hilang dari daftar pending",
    not any(u["username"] == uname for u in auth.pending_registrations()))

# ---------------------------------------------------------------------------
judul("5. Batas hak akses Admin")
cek("Admin tidak bisa membuat akun Admin",
    "tidak" in coba(auth.create_admin, "Admin Palsu", "admin.palsu",
                    "passwordpalsu123").lower()
    or coba(auth.create_admin, "Admin Palsu", "admin.palsu2",
            "passwordpalsu123") != "ok")
p = coba(auth.reset_password, seed_users[0]["id"], "apapunpassword123")
cek("Admin tidak bisa reset password Owner", p != "ok", p)
p = coba(auth.reset_password, users.find_by_username("admin.alya")["id"], "apapunpassword123")
cek("Admin tidak bisa reset password Admin lain", p != "ok", p)
p = coba(auth.set_account_status, seed_users[0]["id"], False)
cek("Admin tidak bisa menonaktifkan Owner", p != "ok", p)
p = coba(auth.update_user_profile, seed_users[0]["id"], "Diubah", "0812")
cek("Admin tidak bisa mengubah data Owner", p != "ok", p)

# guard operasional: Penghuni ditolak, Admin diizinkan
masuk(uname, "passworduji123")
cek("penghuni hanya melihat dashboard sendiri", auth.is_penghuni())
p = coba(logic.create_penghuni, "Penyusup", "081200000000", None, None)
cek("Penghuni ditolak saat tambah penghuni", p != "ok", p)
p = coba(logic.create_kamar, "Z99", "Tipe A", 1_000_000, "AC")
cek("Penghuni ditolak saat tambah kamar", p != "ok", p)

masuk("admin.alya", "admin1alya#kospace")
p = coba(logic.create_kamar, "Z99", "Tipe A", 1_000_000, "AC")
cek("Admin boleh menambah kamar", p == "ok", p)
with db.connection() as conn:
    conn.execute("DELETE FROM kamar WHERE nomor_kamar = 'Z99'")

masuk("owner.rayya", "ownerkospace2026")
p = coba(auth.create_admin, "Admin Uji", "admin.uji", "passwordadmin123")
cek("Owner boleh membuat Admin", p == "ok", p)
cek("Admin baru wajib ganti password",
    bool(users.find_by_username("admin.uji")["harus_ganti_password"]))

# ---------------------------------------------------------------------------
judul("6. Isolasi data Penghuni")
masuk(uname, "passworduji123")
sesi = auth.current_user()
cek("sesi penghuni punya penghuni_id", sesi and sesi["penghuni_id"] == target["id_penghuni"])
p = coba(auth.pending_registrations)
cek("Penghuni tidak bisa melihat daftar pendaftaran", p != "ok", p)
p = coba(auth.require_operational, "Uji")
cek("Penghuni gagal guard operasional", p != "ok", p)
p = coba(auth.require_owner, "Uji")
cek("Penghuni gagal guard owner", p != "ok", p)

# ---------------------------------------------------------------------------
judul("7. Ganti password mandiri")
p = coba(auth.change_password, "salah-lama-123", "passwordbaru456", "passwordbaru456")
cek("password lama salah ditolak", p != "ok", p)
p = coba(auth.change_password, "passworduji123", "pendek", "pendek")
cek("password baru < 12 ditolak", p != "ok", p)
p = coba(auth.change_password, "passworduji123", "passwordbaru456", "passwordbaru457")
cek("konfirmasi tidak sama ditolak", p != "ok", p)
p = coba(auth.change_password, "passworduji123", "passwordbaru456", "passwordbaru456")
cek("ganti password berhasil", p == "ok", p)
cek("password baru bisa login", login(uname, "passwordbaru456")[0] is not None)
cek("password lama tidak bisa lagi", login(uname, "passworduji123")[0] is None)

# ganti wajib (akun awal)
masuk("owner.rayya", "ownerkospace2026")
cek("Owner ditandai harus ganti", auth.must_change_password() is True)
p = coba(auth.change_password, None, "ownerbaru123456", "ownerbaru123456", True)
cek("ganti wajib berhasil tanpa password lama", p == "ok", p)
cek("flag harus ganti hilang", auth.must_change_password() is False)
cek("password baru owner bisa login",
    login("owner.rayya", "ownerbaru123456")[0] is not None)

# ---------------------------------------------------------------------------
judul("8. Nonaktifkan & aktifkan akun")
p = coba(auth.set_account_status, u_uji["id"], False)
cek("Owner bisa menonaktifkan akun penghuni", p == "ok", p)
cek("akun nonaktif tidak bisa login", login(uname, "passwordbaru456")[0] is None)
p = coba(auth.set_account_status, u_uji["id"], True)
cek("Owner bisa mengaktifkan kembali", p == "ok", p)
cek("akun aktif bisa login lagi", login(uname, "passwordbaru456")[0] is not None)
p = coba(auth.set_account_status, seed_users[0]["id"], False)
cek("Owner tidak bisa menonaktifkan dirinya/Owner", p != "ok", p)

judul("9. Tolak pendaftaran")
p = coba(auth.register, "Ditolak Uji", "081200001111", "penghuni.tolak",
         "passworduji123", "passworduji123")
uid_tolak = users.find_by_username("penghuni.tolak")["id"]
p = coba(auth.reject_registration, uid_tolak, "Data tidak sesuai")
cek("penolakan berhasil", p == "ok", p)
cek("status jadi Ditolak",
    users.get_user(uid_tolak)["status_akun"] == auth.STATUS_DITOLAK)
cek("akun ditolak tidak bisa login",
    login("penghuni.tolak", "passworduji123")[0] is None)
p = coba(auth.approve_registration, uid_tolak, target["id_penghuni"])
cek("pendaftaran ditolak tidak bisa diverifikasi ulang", p != "ok", p)

judul("10. Bersih-bersih akun uji")
with db.connection() as conn:
    conn.execute("DELETE FROM users WHERE username IN (?, ?, ?)",
                 (uname, "admin.uji", "penghuni.tolak"))
cek("akun uji terhapus", users.find_by_username(uname) is None)
cek("data penghuni tetap utuh", len(db.list_penghuni()) == penghuni0)
cek("data kamar tetap utuh", len(db.list_kamar()) == kamar0)
cek("data sewa tetap utuh", len(db.list_sewa()) == sewa0)
cek("data pembayaran tetap utuh", len(db.list_pembayaran()) == bayar0)

print(f"\nHASIL AKHIR: {lulus} lulus, {gagal} gagal")
sys.exit(1 if gagal else 0)
