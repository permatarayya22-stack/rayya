"""Uji alur UI pendaftaran -> verifikasi -> login (lewat form asli).

    python scripts/uji_alur_daftar.py
"""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

salinan = Path(tempfile.gettempdir()) / "kospace_alur.db"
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

lulus = gagal = 0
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


def login_form(at: AppTest, username: str, password: str) -> None:
    for el in at.text_input:
        label = (el.label or "").lower()
        if label == "username":
            el.set_value(username)
        elif label == "password":
            el.set_value(password)
    tombol = [b for b in at.button if (b.label or "").lower() == "masuk"]
    if tombol:
        tombol[0].click().run()


# ---------------------------------------------------------------------------
print("=== 1. Daftar lewat form UI ===")
at = buka()
at.run()
# isi tab Daftar (form kedua)
label_input = [t.label for t in at.text_input]
print("  input:", label_input)
daftar_inputs = at.text_input[2:7] if len(at.text_input) >= 7 else []
nilai = ["Sari Dewi", "081298765432", "sari.dewi", "passwordku12345", "passwordku12345"]
for el, v in zip(daftar_inputs, nilai):
    el.set_value(v)
tombol = [b for b in at.button if (b.label or "").lower() == "daftar"]
if tombol:
    tombol[0].click().run()
cek("tidak ada exception saat daftar", not at.exception,
    " | ".join(str(e.value)[:200] for e in at.exception))

row = users.find_by_username("sari.dewi")
cek("akun terbuat lewat form", row is not None)
if row:
    cek("status Menunggu Verifikasi", row["status_akun"] == auth.STATUS_MENUNGGU, row["status_akun"])
    cek("role penghuni", row["role"] == "penghuni")

pesan = teks(at)
cek("UI menampilkan Menunggu Verifikasi",
    "menunggu verifikasi" in pesan.lower(), pesan[-300:])

print("\n=== 2. Cek status lewat form UI ===")
at2 = buka()
at2.run()
inp = [t for t in at2.text_input if (t.label or "").lower() == "username"]
if inp:
    inp[-1].set_value("sari.dewi")
tombol = [b for b in at2.button if "status" in (b.label or "").lower()]
if tombol:
    tombol[0].click().run()
pesan = teks(at2).lower()
cek("status terlihat oleh pendaftar", "menunggu verifikasi" in pesan, teks(at2)[-300:])

print("\n=== 3. Login sebelum verifikasi harus gagal ===")
at3 = buka()
at3.run()
login_form(at3, "sari.dewi", "passwordku12345")
cek("belum bisa masuk", at3.session_state.get("auth_user") is None)
pesan = teks(at3).lower()
cek("pesan menunggu verifikasi muncul",
    "menunggu verifikasi" in pesan, pesan[:300])

print("\n=== 4. Admin memverifikasi lewat UI ===")
arow = users.find_by_username("admin.aurel")
users.set_password_hash(arow["id"], auth.hash_password("admin1aurel#kospace"), harus_ganti=False)
at4 = buka()
at4.run()
login_form(at4, "admin.aurel", "admin1aurel#kospace")
cek("admin masuk", at4.session_state.get("auth_user") is not None)
at4.session_state["nav_radio"] = "Verifikasi Penghuni"
at4.run()
at4.run()
cek("halaman verifikasi tanpa exception", not at4.exception,
    " | ".join(str(e.value)[:300] for e in at4.exception))
print("  selectbox:", [s.label for s in at4.selectbox])
print("  buttons:", [b.label for b in at4.button])

# setujui: pilih akun lalu tombol setujui
pilih = [s for s in at4.selectbox if "pendaftar" in (s.label or "").lower()]
cek("selectbox pendaftar tersedia", bool(pilih), str([s.label for s in at4.selectbox]))
if pilih:
    target_label = next((o for o in pilih[0].options if "sari" in o.lower()), pilih[0].options[0])
    pilih[0].set_value(target_label)
    at4.run()
    taut = [s for s in at4.selectbox if "penghuni" in (s.label or "").lower()]
    print("  selectbox tautan:", [(s.label, len(s.options)) for s in taut])
    cek("selectbox data penghuni tersedia", bool(taut))
    if taut:
        # pilih penghuni yang namanya cocok / pertama
        taut[0].set_value(taut[0].options[0])
        at4.run()
    setuju = [b for b in at4.button if "setujui" in (b.label or "").lower()]
    cek("tombol Setujui ada", bool(setuju), str([b.label for b in at4.button]))
    if setuju:
        setuju[0].click().run()
        cek("verifikasi tanpa exception", not at4.exception,
            " | ".join(str(e.value)[:300] for e in at4.exception))
        status = users.find_by_username("sari.dewi")["status_akun"]
        print(f"  status setelah klik: {status}")
        cek("status menjadi Aktif", status == auth.STATUS_AKTIF, status)
        cek("tertaut ke data penghuni",
            bool(users.find_by_username("sari.dewi")["penghuni_id"]))

print("\n=== 5. Login setelah disetujui ===")
at5 = buka()
at5.run()
login_form(at5, "sari.dewi", "passwordku12345")
sesi = at5.session_state.get("auth_user")
print("  pesan:", teks(at5)[:300])
cek("login setelah verifikasi", sesi is not None, teks(at5)[:300])

print(f"\nHASIL: {lulus} lulus, {gagal} gagal")
for m in masalah:
    print(" -", m[:300])
sys.exit(1 if gagal else 0)
