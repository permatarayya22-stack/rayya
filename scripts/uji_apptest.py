"""Uji UI lengkap via AppTest: login form asli, navigasi semua halaman per peran.

    python scripts/uji_apptest.py
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

salinan = Path(tempfile.gettempdir()) / "kospace_apptest.db"
for _f in (salinan, Path(str(salinan) + "-wal"), Path(str(salinan) + "-shm")):
    if _f.exists():
        _f.unlink()
shutil.copyfile(BASE / "backup" / "kospace-before-3role.db", salinan)

import kospace.db as db  # noqa: E402

db.DB_PATH = salinan

import kospace.users as _users  # noqa: E402

# Paksa resolusi database ke salinan (secrets/env bisa menimpanya).
_users.database_url = lambda: f"sqlite:///{salinan.as_posix()}"

import kospace.auth as auth  # noqa: E402
import kospace.users as users  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

lulus = 0
gagal = 0
masalah: list[str] = []


def cek(nama: str, kondisi: bool, info: str = "") -> None:
    global lulus, gagal
    if kondisi:
        lulus += 1
        print(f"  OK    {nama}")
    else:
        gagal += 1
        masalah.append(f"{nama} :: {info}")
        print(f"  GAGAL {nama}  {info}")


def buka() -> AppTest:
    return AppTest.from_file(str(BASE / "app.py"), default_timeout=90)


def teks(at: AppTest) -> str:
    bagian = []
    for attr in ("markdown", "header", "subheader", "title", "caption",
                 "success", "warning", "error", "info"):
        for el in getattr(at, attr):
            bagian.append(str(el.value))
    return " ".join(bagian)


def bersih(at: AppTest, judul: str) -> None:
    if at.exception:
        pesan = " | ".join(str(e.value)[:300] for e in at.exception)
        cek(f"{judul}: tanpa exception", False, pesan)
    else:
        cek(f"{judul}: tanpa exception", True)


def isi_form_login(at: AppTest, username: str, password: str) -> int:
    """Isi input pada tab Masuk lalu submit."""
    terisi = 0
    for el in at.text_input:
        label = (el.label or "").lower()
        if "username" in label:
            el.set_value(username)
            terisi += 1
        elif label.startswith("password") and "ulang" not in label and "baru" not in label:
            el.set_value(password)
            terisi += 1
    tombol = [b for b in at.button if "masuk" in (b.label or "").lower()]
    if tombol:
        tombol[0].click().run()
    else:
        at.run()
    return terisi


# ===========================================================================
print("=== A. Halaman login (belum masuk) ===")
at = buka()
at.run()
bersih(at, "login")
isi = teks(at).lower()
cek("tab Masuk tersedia", "masuk" in isi)
cek("tab Daftar tersedia", "daftar" in isi)
cek("tidak ada peringatan konfigurasi", "database_url belum diatur" not in isi)
print("  text_input:", [t.label for t in at.text_input])
print("  buttons:", [b.label for b in at.button])

# siapkan password yang diketahui untuk akun uji
for una, sandi in (
    ("owner.rayya", "ownerkospace2026"),
    ("admin.aurel", "admin1aurel#kospace"),
    ("admin.alya", "admin1alya#kospace"),
    ("admin.shintia", "admin1shintia#kospace"),
):
    row = users.find_by_username(una)
    users.set_password_hash(row["id"], auth.hash_password(sandi), harus_ganti=False)

print("\n=== B. Login via form sebagai Owner ===")
at = buka()
at.run()
terisi = isi_form_login(at, "owner.rayya", "ownerkospace2026")
sesi = at.session_state.get("auth_user")
print(f"  input terisi={terisi}")
print(f"  exception={[str(e.value)[:200] for e in at.exception]}")
cek("form login mengisi session", sesi is not None, teks(at)[:300])
if sesi:
    cek("role sesi = owner", sesi["role"] == "owner", str(sesi.get("role")))

# ===========================================================================
print("\n=== C. Semua halaman per peran ===")
PERAN = {
    "owner": ("owner.rayya", "ownerkospace2026"),
    "admin": ("admin.aurel", "admin1aurel#kospace"),
}
target = db.list_penghuni()[0]
u = users.find_by_username("penghuni.uji")
if u is None:
    auth.register("Penghuni Uji", "081234567890", "penghuni.uji",
                  "passworduji123", "passworduji123")
    u = users.find_by_username("penghuni.uji")
users.link_penghuni(u["id"], target["id_penghuni"])
users.set_status(u["id"], auth.STATUS_AKTIF)
users.set_password_hash(u["id"], auth.hash_password("passworduji123"), harus_ganti=False)
PERAN["penghuni"] = ("penghuni.uji", "passworduji123")

for peran, (uname, sandi) in PERAN.items():
    at = buka()
    at.run()
    isi_form_login(at, uname, sandi)
    sesi = at.session_state.get("auth_user")
    cek(f"{peran}: berhasil login", sesi is not None, teks(at)[:400])
    if not sesi:
        continue
    cek(f"{peran}: role sesuai", sesi["role"] == peran, str(sesi.get("role")))

    radio = at.sidebar.radio[0] if at.sidebar.radio else None
    if radio is None:
        cek(f"{peran}: sidebar punya navigasi", False, "radio tidak ada")
        continue
    opsi = list(radio.options)
    print(f"  {peran} melihat {len(opsi)} menu: {opsi}")
    cek(f"{peran}: jumlah menu > 0", len(opsi) > 0)

    if peran == "owner":
        cek("owner melihat Akun Admin", any("Akun Admin" in o for o in opsi), str(opsi))
        cek("owner melihat Verifikasi Penghuni", any("Verifikasi" in o for o in opsi), str(opsi))
        cek("owner melihat Dashboard Owner", any("Dashboard Owner" in o for o in opsi), str(opsi))
        cek("owner TIDAK melihat Dashboard Admin",
            not any("Dashboard Admin" in o for o in opsi), str(opsi))
    if peran == "admin":
        cek("admin TIDAK melihat Akun Admin", not any("Akun Admin" in o for o in opsi), str(opsi))
        cek("admin melihat Verifikasi Penghuni", any("Verifikasi" in o for o in opsi), str(opsi))
        cek("admin melihat Dashboard Admin", any("Dashboard Admin" in o for o in opsi), str(opsi))
        cek("admin tidak melihat Dashboard Owner",
            not any("Dashboard Owner" in o for o in opsi), str(opsi))
    if peran == "penghuni":
        cek("penghuni hanya 1 menu", len(opsi) == 1, str(opsi))
        cek("penghuni melihat Dashboard Penghuni",
            any("Dashboard Penghuni" in o for o in opsi), str(opsi))

    # Uji setiap halaman dengan menghapus widget radio dari state lalu
    # menyetel _nav_target (mekanisme navigasi internal app.py).
    for menu in opsi:
        at = buka()
        at.run()
        isi_form_login(at, uname, sandi)
        at.session_state["_nav_target"] = menu
        try:
            at.run()
        except Exception as exc:  # noqa: BLE001
            cek(f"{peran} -> {menu}", False, f"{type(exc).__name__}: {exc}"[:300])
            continue
        bersih(at, f"{peran} -> {menu}")

print("\n=== D. Paksa ganti password = render ===")
row = users.find_by_username("admin.alya")
users.set_password_hash(row["id"], auth.hash_password("admin1alya#kospace"), harus_ganti=True)
at = buka()
at.run()
isi_form_login(at, "admin.alya", "admin1alya#kospace")
sesi = at.session_state.get("auth_user")
cek("login akun wajib ganti tetap membuat sesi", sesi is not None)
bersih(at, "halaman ganti wajib")
isi = teks(at).lower()
cek("halaman meminta ganti password", "ganti" in isi and "password" in isi, isi[:200])
cek("dashboard tidak dapat diakses sebelum ganti password",
    not at.sidebar.radio, f"radio muncul: {[r.label for r in at.sidebar.radio]}")

print("\n=== E. Setujui pendaftaran lewat UI (regresi bug verifikasi) ===")
pending = users.list_users(role=auth.ROLE_PENGHUNI, status=auth.STATUS_MENUNGGU)
if not pending:
    auth.register("Calon Penghuni", "081234567891", "calon.uji",
                  "passworduji123", "passworduji123")
    pending = users.list_users(role=auth.ROLE_PENGHUNI, status=auth.STATUS_MENUNGGU)
    cek("pendaftaran uji dibuat", len(pending) == 1, str(pending))
at = buka()
at.run()
isi_form_login(at, *PERAN["owner"])
at.session_state["_nav_target"] = "Verifikasi Penghuni"
at.run()
bersih(at, "owner -> Verifikasi Penghuni (proses)")
tombol = [b for b in at.button if b.key == "btn_setujui"]
cek("tombol Setujui pendaftaran tersedia", len(tombol) == 1, str([b.key for b in at.button]))
if tombol:
    # Pilih data penghuni yang belum tertaut akun aktif mana pun.
    target_id = None
    for p in db.list_penghuni():
        if users.find_by_penghuni(p["id_penghuni"], hanya_aktif=True) is None:
            target_id = p["id_penghuni"]
            break
    cek("ada data penghuni yang belum tertaut", target_id is not None)
    if target_id:
        pilih = [s for s in at.selectbox if s.key == "verif_penghuni"]
        if pilih:
            cocok = [o for o in pilih[0].options if target_id in o]
            if cocok:
                pilih[0].select(cocok[0])
                at.run()
    tombol = [b for b in at.button if b.key == "btn_setujui"]
    cek("tombol Setujui aktif", tombol and not tombol[0].disabled,
        f"disabled={tombol[0].disabled if tombol else 'n/a'}")
    if tombol and not tombol[0].disabled:
        tombol[0].click().run()
        galat = [e.value for e in at.error if "Gagal menyetujui" in (e.value or "")]
        cek("klik Setujui tidak menampilkan 'Gagal menyetujui'", not galat, str(galat)[:300])
        sisa = users.list_users(role=auth.ROLE_PENGHUNI, status=auth.STATUS_MENUNGGU)
        cek("pendaftaran berubah jadi Aktif", len(sisa) == len(pending) - 1, str(sisa)[:200])
        tertaut = users.find_by_penghuni(target_id, hanya_aktif=True)
        cek("akun tertaut ke data penghuni yang sudah ada", tertaut is not None,
            "tidak ada akun tertaut")

print(f"\nHASIL: {lulus} lulus, {gagal} gagal")
if masalah:
    print("\nMASALAH:")
    for m in masalah:
        print(" -", m[:400])
sys.exit(1 if gagal else 0)
