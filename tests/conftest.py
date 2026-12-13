"""Konfigurasi pytest KOSPACE.

Setiap pengujian memakai berkas SQLite sementara yang terpisah sehingga data
asli (`kospace.db`) tidak pernah tersentuh. Isolasi dilakukan dengan mengatur
`DATABASE_URL=sqlite:///<tmp>/kospace.db` **sebelum** modul `kospace`
diimpor: `kospace.db.active_path()` dan `kospace.users._sqlite_path()`
membaca variabel itu sehingga kedua lapisan memakai berkas yang sama.

Data uji dibuat **minimal** (bukan `logic.seed_demo()` yang penuh) supaya
pengujian cepat: 3 kamar, 2 penghuni, 1 sewa aktif 3 periode, 1 pembayaran.
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
for _p in (ROOT, ROOT / "tests"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

# Nilai aman khusus pengujian. Tidak dipakai di produksi.
os.environ.setdefault("KOSPACE_SECRET_KEY", "test-secret-key-0123456789abcdef")

# Password akun uji (dipakai conftest, bukan kode aplikasi).
SANDI_OWNER = "owner.uji.2026#ok"
SANDI_ADMIN = "admin.uji.2026#ok"
SANDI_PENGHUNI = "penghuni.uji.2026#ok"


def _bangun_data_minimal(db, auth, users) -> None:
    """Isi database uji dengan data kecil yang cukup untuk semua skenario."""
    with db.connection() as conn:
        # db.init_db() sudah mengisi kamar bawaan; bersihkan agar data uji pasti.
        for tabel in ("pembayaran", "sewa", "penghuni", "kamar", "log_aktivitas"):
            conn.execute(f"DELETE FROM {tabel}")
        conn.execute(
            "INSERT INTO kamar (id_kamar, nomor_kamar, tipe, harga_bulanan, fasilitas, status) "
            "VALUES ('K001','B01','Tipe B',1500000,'Kasur, Lemari','Ditempati')"
        )
        conn.execute(
            "INSERT INTO kamar (id_kamar, nomor_kamar, tipe, harga_bulanan, fasilitas, status) "
            "VALUES ('K002','B02','Tipe B',1500000,'Kasur, Lemari','Ditempati')"
        )
        conn.execute(
            "INSERT INTO kamar (id_kamar, nomor_kamar, tipe, harga_bulanan, fasilitas, status) "
            "VALUES ('K003','B03','Tipe A',2000000,'AC, Kasur, Lemari','Tersedia')"
        )
        conn.execute(
            "INSERT INTO penghuni (id_penghuni, nama, telepon, telepon_ortu, alamat) "
            "VALUES ('P001','Intan Permata','081200000001','081200000011','Jl. Melati 1')"
        )
        conn.execute(
            "INSERT INTO penghuni (id_penghuni, nama, telepon, telepon_ortu, alamat) "
            "VALUES ('P002','Salsabila Putri','081200000002','081200000012','Jl. Melati 2')"
        )
        # P003: penghuni tanpa akun portal dan tanpa riwayat sewa.
        # Dipakai untuk menguji bahwa penghuni yang tidak tertaut akun
        # tetap boleh dihapus.
        conn.execute(
            "INSERT INTO penghuni (id_penghuni, nama, telepon, telepon_ortu, alamat) "
            "VALUES ('P003','Belum Terdaftar','081200000003','081200000013','Jl. Melati 3')"
        )
        conn.execute(
            "INSERT INTO sewa (id_sewa, id_penghuni, id_kamar, tanggal_mulai, "
            "tanggal_selesai, durasi, harga_bulanan, status_sewa, dibuat_oleh, dibuat_pada) "
            "VALUES ('S001','P001','K001','2026-10-01','2026-12-31',3,1500000,'Aktif',"
            "'admin.uji','2026-09-28 10:00:00')"
        )
        conn.execute(
            "INSERT INTO sewa (id_sewa, id_penghuni, id_kamar, tanggal_mulai, "
            "tanggal_selesai, durasi, harga_bulanan, status_sewa, dibuat_oleh, dibuat_pada) "
            "VALUES ('S002','P002','K002','2026-11-01','2027-01-31',3,1500000,'Aktif',"
            "'admin.uji','2026-10-29 09:30:00')"
        )
        conn.execute(
            "INSERT INTO sewa (id_sewa, id_penghuni, id_kamar, tanggal_mulai, "
            "tanggal_selesai, durasi, harga_bulanan, status_sewa, dibuat_oleh, dibuat_pada) "
            "VALUES ('S003','P002','K003','2026-12-01','2027-02-28',3,2000000,'Aktif',"
            "'admin.uji','2026-11-20 16:00:00')"
        )
        conn.execute(
            "INSERT INTO pembayaran (id_pembayaran, id_sewa, periode_bulan, periode_tahun, "
            "tanggal_bayar, nominal, status_pembayaran, dibuat_oleh, dibuat_pada) "
            "VALUES ('BY001','S001',10,2026,'2026-10-05',1500000,'Lunas',"
            "'admin.uji','2026-10-05 11:00:00')"
        )
        conn.execute(
            "INSERT INTO pembayaran (id_pembayaran, id_sewa, periode_bulan, periode_tahun, "
            "tanggal_bayar, nominal, status_pembayaran, dibuat_oleh, dibuat_pada) "
            "VALUES ('BY002','S001',11,2026,'2026-11-04',1500000,'Lunas',"
            "'admin.uji','2026-11-04 08:15:00')"
        )
        conn.execute(
            "INSERT INTO pembayaran (id_pembayaran, id_sewa, periode_bulan, periode_tahun, "
            "tanggal_bayar, nominal, status_pembayaran, dibuat_oleh, dibuat_pada) "
            "VALUES ('BY003','S002',11,2026,'2026-11-06',1500000,'Lunas',"
            "'admin.uji','2026-11-06 14:20:00')"
        )

    akun = (
        ("Rayya Uji", "owner.uji", SANDI_OWNER, auth.ROLE_OWNER, None),
        ("Aurel Uji", "admin.uji", SANDI_ADMIN, auth.ROLE_ADMIN, None),
        ("Intan Uji", "penghuni.uji", SANDI_PENGHUNI, auth.ROLE_PENGHUNI, "P001"),
    )
    for nama, username, sandi, role, penghuni_id in akun:
        users.insert_user(
            username, auth.hash_password(sandi), role,
            penghuni_id=penghuni_id, nama=nama,
            status_akun=auth.STATUS_AKTIF, harus_ganti_password=False,
        )

    # Akun menunggu verifikasi (bahan uji Admin)
    users.insert_user(
        "calon.uji", auth.hash_password("calon.uji.2026#ok"), auth.ROLE_PENGHUNI,
        penghuni_id=None, nama="Calon Penghuni", telepon="081200000099",
        status_akun=auth.STATUS_MENUNGGU,
    )


@pytest.fixture()
def app_env(tmp_path, monkeypatch):
    """Database sementara + data uji minimal + sesi kosong."""
    db_path = tmp_path / "kospace.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")

    from kospace import auth, db, logic, users

    # Pastikan kedua lapisan menunjuk berkas yang sama.
    users.BASE_DIR = tmp_path
    monkeypatch.setattr(db, "DB_PATH", db_path, raising=False)
    db.set_actor(None)

    users.ensure_schema()
    db.init_db()
    _bangun_data_minimal(db, auth, users)
    db.set_meta("initialized", "1")
    logic.refresh_statuses()

    yield {"path": db_path, "db": db, "auth": auth, "logic": logic, "users": users}

    # Streamlit menyimpan session_state per proses; bersihkan agar tidak bocor
    # ke pengujian berikutnya.
    try:
        auth.st.session_state.clear()
    except Exception:
        pass
    db.set_actor(None)


@pytest.fixture()
def login(app_env):
    """Masuk sebagai pengguna tertentu tanpa melewati verifikasi password.

    Memuat baris pengguna dari tabel `users` lalu menaruhnya di
    `st.session_state["auth_user"]`, sama seperti `auth.start_session()`
    setelah password terverifikasi.
    """

    from kospace import auth, db, users

    def _login(username: str) -> dict:
        row = users.find_by_username(username)
        assert row is not None, f"akun {username} tidak ada"
        pengguna = {
            "id": row["id"],
            "username": row["username"],
            "nama": row.get("nama") or row["username"],
            "role": auth.normalize_role(row.get("role")),
            "status": row.get("status_akun"),
            "penghuni_id": row.get("penghuni_id"),
        }
        auth.st.session_state["auth_user"] = pengguna
        db.set_actor(pengguna["username"])
        return pengguna

    def _logout() -> None:
        auth.st.session_state.pop("auth_user", None)
        db.set_actor(None)

    _login.logout = _logout  # type: ignore[attr-defined]
    yield _login
    _logout()


# ---------------------------------------------------------------------------
# Utilitas bersama
# ---------------------------------------------------------------------------
def jumlah_baris(path) -> dict[str, int]:
    """Snapshot jumlah baris seluruh tabel agar bisa dibandingkan utuh.

    Dipakai untuk membuktikan bahwa aksi yang ditolak benar-benar tidak
    mengubah data (bukan sekadar tidak menampilkan pesan galat).
    """
    conn = sqlite3.connect(path)
    try:
        tabel = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%'"
            )
        ]
        return {
            t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tabel
        }
    finally:
        conn.close()
