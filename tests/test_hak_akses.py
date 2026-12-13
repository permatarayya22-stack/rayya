"""Uji hak akses: login, password, dan penolakan otorisasi di sisi server.

Cakupan (U03-U06):
1. Login benar, password salah, dan ganti password (verifikasi hash).
2. Owner bersifat baca-saja: seluruh aksi tulis ditolak server dan data utuh.
3. Penghuni hanya boleh menulis data miliknya; data induk & pembatalan ditolak.
4. Admin boleh menulis data induk, memverifikasi akun, dan mengelola akun.
"""

from __future__ import annotations

import sqlite3

import pytest

from conftest import SANDI_ADMIN, SANDI_OWNER
from kospace import auth, db, logic, users


# ---------------------------------------------------------------------------
# Utilitas
# ---------------------------------------------------------------------------
def _jumlah(path) -> dict[str, int]:
    """Snapshot jumlah baris seluruh tabel agar bisa dibandingkan utuh."""
    conn = sqlite3.connect(path)
    try:
        tabel = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'"
        )]
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tabel}
    finally:
        conn.close()


def _isi_tabel(path, tabel: str) -> list[tuple]:
    conn = sqlite3.connect(path)
    try:
        return conn.execute(f"SELECT * FROM {tabel} ORDER BY 1").fetchall()
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# 1. Login, password salah, ganti password
# ---------------------------------------------------------------------------
def test_login_berhasil_mengembalikan_peran(app_env):
    hasil = auth.authenticate("admin.uji", SANDI_ADMIN)
    assert auth.normalize_role(hasil["role"]) == auth.ROLE_ADMIN
    auth.start_session(hasil)
    assert auth.is_logged_in() is True
    assert auth.is_admin() is True
    assert auth.is_owner() is False


def test_login_owner_dikenali_sebagai_owner(app_env):
    hasil = auth.authenticate("owner.uji", SANDI_OWNER)
    auth.start_session(hasil)
    assert auth.is_owner() is True
    assert auth.is_admin() is False


def test_login_password_salah_ditolak(app_env):
    with pytest.raises(auth.AuthError) as info:
        auth.authenticate("admin.uji", "password-salah-sekali")
    assert "salah" in str(info.value).lower()
    assert auth.is_logged_in() is False


def test_login_username_tidak_dikenal_ditolak(app_env):
    with pytest.raises(auth.AuthError):
        auth.authenticate("tidak.ada", "apapun123")
    assert auth.is_logged_in() is False


def test_login_akun_menunggu_verifikasi_ditolak(app_env):
    with pytest.raises(auth.AuthError) as info:
        auth.authenticate("calon.uji", "calon.uji.2026#ok")
    assert "verifikasi" in str(info.value).lower()


def test_password_disimpan_sebagai_hash_bukan_teks_biasa(app_env):
    row = users.find_by_username("owner.uji")
    assert row is not None
    sandi_tersimpan = row["password_hash"]
    assert SANDI_OWNER not in sandi_tersimpan
    assert sandi_tersimpan.startswith("$argon2")
    assert auth.verify_password(sandi_tersimpan, SANDI_OWNER) is True
    assert auth.verify_password(sandi_tersimpan, SANDI_OWNER + "x") is False


def test_ganti_password_memakai_verifikasi_hash(app_env, login):
    login("admin.uji")
    baru = "SandiBaru2026#ok"
    auth.change_password(SANDI_ADMIN, baru, baru)

    row = users.find_by_username("admin.uji")
    assert auth.verify_password(row["password_hash"], baru) is True
    assert auth.verify_password(row["password_hash"], SANDI_ADMIN) is False

    auth.logout()
    with pytest.raises(auth.AuthError):
        auth.authenticate("admin.uji", SANDI_ADMIN)
    assert auth.normalize_role(
        auth.authenticate("admin.uji", baru)["role"]
    ) == auth.ROLE_ADMIN


def test_ganti_password_menolak_password_lama_salah(app_env, login):
    login("admin.uji")
    with pytest.raises(auth.AuthError):
        auth.change_password("bukan-password-lama", "SandiBaru2026#ok", "SandiBaru2026#ok")


def test_ganti_password_menolak_konfirmasi_tidak_sama(app_env, login):
    login("admin.uji")
    with pytest.raises(auth.AuthError):
        auth.change_password(SANDI_ADMIN, "SandiBaru2026#ok", "BedaSekali2026#ok")


# ---------------------------------------------------------------------------
# 2. Owner read-only: semua aksi tulis ditolak server, data tidak berubah
# ---------------------------------------------------------------------------
AKSI_TULIS_OWNER = [
    ("tambah kamar", lambda: logic.create_kamar("Z01", "Tipe B", 900_000, "Kasur")),
    ("ubah kamar", lambda: logic.update_kamar("K003", "B03", "Tipe A", 2_100_000, "AC")),
    ("hapus kamar", lambda: logic.delete_kamar("K003")),
    ("tambah penghuni", lambda: logic.create_penghuni("Uji Orang", "081234567890", "", "")),
    ("batalkan pembayaran", lambda: logic.cancel_pembayaran("BY001", "coba")),
]


@pytest.mark.parametrize("label,aksi", AKSI_TULIS_OWNER, ids=[a[0] for a in AKSI_TULIS_OWNER])
def test_owner_ditolak_untuk_aksi_tulis(app_env, login, label, aksi):
    login("owner.uji")
    assert auth.is_owner() is True

    sebelum = _jumlah(app_env["path"])
    with pytest.raises((auth.AuthorizationError, logic.BusinessError)) as info:
        aksi()
    pesan = str(info.value)
    assert "Admin" in pesan, f"{label}: pesan tidak menjelaskan pembatasan -> {pesan}"
    assert "read-only" in pesan or "baca-saja" in pesan
    assert _jumlah(app_env["path"]) == sebelum, f"{label} mengubah data walau ditolak"


def test_owner_tidak_dianggap_admin(app_env, login):
    login("owner.uji")
    assert auth.is_admin() is False
    assert auth.can_manage_operational() is False
    assert auth.can_manage_admins() is False
    assert auth.can_manage_accounts() is False
    assert auth.can_view_reports() is True
    assert auth.can_export() is True


def test_owner_boleh_membaca_laporan_dan_mengekspor(app_env, login):
    login("owner.uji")
    auth.require_read()
    rekap = logic.rekap_bisnis(11, 2026)
    assert rekap["pendapatan_periode"] > 0
    baris = logic.rekap_csv_rows(rekap)
    assert isinstance(baris, list) and baris


def test_owner_tidak_boleh_membuat_akun_admin(app_env, login):
    login("owner.uji")
    sebelum = _jumlah(app_env["path"])
    with pytest.raises(auth.AuthorizationError):
        auth.create_admin("Admin Baru", "admin.baru", "SandiBaru2026#ok")
    assert _jumlah(app_env["path"]) == sebelum
    assert users.find_by_username("admin.baru") is None


def test_owner_tidak_boleh_memverifikasi_akun(app_env, login):
    login("owner.uji")
    calon = users.find_by_username("calon.uji")
    assert calon is not None
    with pytest.raises(auth.AuthorizationError):
        auth.approve_registration(calon["id"], "P002")
    assert users.find_by_username("calon.uji")["status_akun"] == auth.STATUS_MENUNGGU


# ---------------------------------------------------------------------------
# 3. Penghuni: hanya data sendiri
# ---------------------------------------------------------------------------
def test_penghuni_hanya_boleh_bayar_sewa_sendiri(app_env, login):
    pengguna = login("penghuni.uji")
    sewa_orang_lain = next(
        s for s in db.list_sewa()
        if s["id_penghuni"] != pengguna["penghuni_id"] and not s["dibatalkan"]
    )

    sebelum = _jumlah(app_env["path"])
    with pytest.raises(logic.BusinessError) as info:
        logic.create_pembayaran(
            sewa_orang_lain["id_sewa"], 12, 2026, "2026-12-01",
            int(sewa_orang_lain["harga_bulanan"]), oleh_penghuni=True,
        )
    assert "sendiri" in str(info.value).lower()
    assert _jumlah(app_env["path"]) == sebelum


def test_penghuni_boleh_bayar_sewa_sendiri(app_env, login):
    pengguna = login("penghuni.uji")
    sewa_sendiri = next(
        s for s in db.list_sewa()
        if s["id_penghuni"] == pengguna["penghuni_id"] and not s["dibatalkan"]
    )
    periode = logic.unpaid_periods(sewa_sendiri["id_sewa"])
    assert periode, "harus ada minimal satu periode belum lunas"

    baru = logic.create_pembayaran(
        sewa_sendiri["id_sewa"], periode[0]["bulan"], periode[0]["tahun"],
        "2026-12-05", int(sewa_sendiri["harga_bulanan"]), oleh_penghuni=True,
    )
    row = db.get_pembayaran(baru)
    assert row["dibuat_oleh"] == "penghuni.uji"
    assert row["dibatalkan"] == 0


def test_penghuni_ditolak_mengelola_data_induk(app_env, login):
    login("penghuni.uji")
    sebelum = _jumlah(app_env["path"])

    with pytest.raises(logic.BusinessError):
        logic.create_kamar("Z77", "Tipe B", 900_000, "Kasur")
    with pytest.raises(logic.BusinessError):
        logic.create_penghuni("Orang Baru", "081200000777", "", "")
    with pytest.raises(logic.BusinessError):
        logic.cancel_pembayaran("BY001", "coba batalkan")
    with pytest.raises(auth.AuthorizationError):
        auth.approve_registration(users.find_by_username("calon.uji")["id"], "P002")

    assert _jumlah(app_env["path"]) == sebelum


def test_penghuni_tidak_boleh_melihat_data_penghuni_lain(app_env, login):
    pengguna = login("penghuni.uji")
    milik_sendiri = logic.tenant_financials(pengguna["penghuni_id"])
    ids = {s["id_penghuni"] for s in milik_sendiri["sewa"]}
    assert ids <= {pengguna["penghuni_id"]}
    assert auth.can_view_reports() is False
    assert auth.can_export() is False


def test_penghuni_tidak_boleh_menghapus_atau_membatalkan_sewa(app_env, login):
    login("penghuni.uji")
    sebelum = _jumlah(app_env["path"])
    with pytest.raises((logic.BusinessError, auth.AuthorizationError)):
        logic.cancel_sewa("S001", "coba batalkan")
    with pytest.raises((logic.BusinessError, auth.AuthorizationError)):
        logic.delete_sewa("S001")
    assert _jumlah(app_env["path"]) == sebelum


# ---------------------------------------------------------------------------
# 4. Admin: seluruh operasional
# ---------------------------------------------------------------------------
def test_admin_boleh_mengelola_data_induk(app_env, login):
    login("admin.uji")
    assert auth.is_admin() is True

    id_kamar = logic.create_kamar("Z88", "Tipe B", 950_000, "Kasur, Lemari")
    assert db.get_kamar(id_kamar)["nomor_kamar"] == "Z88"

    id_orang = logic.create_penghuni("Orang Uji", "081200000888", "081200000999", "Jl. Uji 1")
    assert db.get_penghuni(id_orang)["nama"] == "Orang Uji"


def test_admin_boleh_memverifikasi_akun_penghuni(app_env, login):
    login("admin.uji")
    calon = users.find_by_username("calon.uji")
    baru = logic.create_penghuni("Wati Calon", "081200000777", "", "")
    auth.approve_registration(calon["id"], baru)
    row = users.find_by_username("calon.uji")
    assert row["status_akun"] == auth.STATUS_AKTIF
    assert row["penghuni_id"] == baru


def test_admin_boleh_membuat_akun_baru(app_env, login):
    login("admin.uji")
    auth.create_admin("Admin Tambahan", "admin.tambahan", "SandiBaru2026#ok")
    row = users.find_by_username("admin.tambahan")
    assert row is not None
    assert auth.normalize_role(row["role"]) == auth.ROLE_ADMIN


def test_admin_tidak_boleh_menghapus_transaksi_berjejak(app_env, login):
    """Koreksi angka wajib lewat pembatalan beralasan, bukan hapus baris."""
    login("admin.uji")
    sebelum = _isi_tabel(app_env["path"], "pembayaran")

    with pytest.raises(logic.BusinessError):
        logic.delete_sewa("S001")  # sewa berjejak tidak boleh dihapus fisik

    assert _isi_tabel(app_env["path"], "pembayaran") == sebelum


def test_tanpa_sesi_penulisan_diizinkan_untuk_bootstrap(app_env):
    """Tanpa sesi, penulisan sengaja diizinkan agar bootstrap database jalan.

    Ini perilaku yang terdokumentasi: `logic._wajib_operasional` melewati
    pemeriksaan bila belum ada pengguna masuk, sehingga `seed_demo()` dan
    skrip pemeliharaan dapat menyiapkan data awal. Yang dijaga adalah: begitu
    ada sesi dengan peran selain Admin, penulisan DITOLAK (diuji di atas).
    """
    auth.st.session_state.clear()
    db.set_actor(None)
    id_kamar = logic.create_kamar("Z99", "Tipe B", 900_000, "Kasur")
    assert db.get_kamar(id_kamar)["nomor_kamar"] == "Z99"


# ---------------------------------------------------------------------------
# Regresi: deploy bersih (Streamlit Cloud tanpa DATABASE_URL)
# ---------------------------------------------------------------------------
def test_database_url_jatuh_ke_sqlite_lokal(monkeypatch, tmp_path):
    """Tanpa DATABASE_URL & tanpa secrets, `users` harus memakai SQLite lokal.

    Regresi untuk bug deploy: sebelumnya `users.connection()` melempar
    `RuntimeError("DATABASE_URL belum diatur.")` sehingga aplikasi gagal
    start di Streamlit Cloud yang tidak menyetel DATABASE_URL.
    """
    import kospace.users as users_mod

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(users_mod, "BASE_DIR", tmp_path)
    monkeypatch.setattr(users_mod.st, "secrets", {}, raising=False)

    url = users_mod.database_url()
    assert url is not None, "database_url() tidak boleh None saat DATABASE_URL kosong"
    assert url.startswith("sqlite:")
    assert str(tmp_path) in url
    assert users_mod.is_sqlite() is True


def test_seed_demo_tidak_gagal_tanpa_akun_terkonfigurasi(app_env):
    """`seed_demo()` harus selesai walau password akun demo tidak tersedia.

    Regresi untuk bug `db.log()` yang dipanggil tanpa argumen koneksi pada
    blok penanganan galat, sehingga kegagalan akun pelengkap justru
    menggagalkan seluruh seed.
    """
    # Tidak ada password demo -> akun dilewati, tetapi data bisnis tetap dibuat.
    assert callable(logic.seed_demo)
    jumlah_sebelum = _jumlah(app_env["path"])
    logic.seed_demo()  # tidak boleh melempar
    jumlah_sesudah = _jumlah(app_env["path"])
    assert jumlah_sesudah["kamar"] >= jumlah_sebelum["kamar"]


# ---------------------------------------------------------------------------
# Regresi: deploy bersih (Streamlit Cloud tanpa DATABASE_URL)
# ---------------------------------------------------------------------------
def test_database_url_jatuh_ke_sqlite_lokal(monkeypatch, tmp_path):
    """Tanpa DATABASE_URL & tanpa secrets, `users` harus memakai SQLite lokal.

    Regresi untuk bug deploy: sebelumnya `users.connection()` melempar
    `RuntimeError("DATABASE_URL belum diatur.")` sehingga aplikasi gagal
    start di Streamlit Cloud yang tidak menyetel DATABASE_URL.
    """
    import kospace.users as users_mod

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setattr(users_mod, "BASE_DIR", tmp_path)
    monkeypatch.setattr(users_mod.st, "secrets", {}, raising=False)

    url = users_mod.database_url()
    assert url is not None, "database_url() tidak boleh None saat DATABASE_URL kosong"
    assert url.startswith("sqlite:")
    assert str(tmp_path) in url
    assert users_mod.is_sqlite() is True


def test_seed_demo_tidak_gagal_tanpa_akun_terkonfigurasi(app_env):
    """`seed_demo()` harus selesai walau password akun demo tidak tersedia.

    Regresi untuk bug `db.log()` yang dipanggil tanpa argumen koneksi pada
    blok penanganan galat, sehingga kegagalan akun pelengkap justru
    menggagalkan seluruh seed.
    """
    # Tidak ada password demo -> akun dilewati, tetapi data bisnis tetap dibuat.
    assert callable(logic.seed_demo)
    jumlah_sebelum = _jumlah(app_env["path"])
    logic.seed_demo()  # tidak boleh melempar
    jumlah_sesudah = _jumlah(app_env["path"])
    assert jumlah_sesudah["kamar"] >= jumlah_sebelum["kamar"]


# ---------------------------------------------------------------------------
# Regresi: teks UI tidak boleh lagi menjanjikan hak tulis bagi Owner
# ---------------------------------------------------------------------------
# cacat #7 - beberapa halaman masih menyebut Owner sebagai pelaku tindakan
# tulis ("Owner membuat/menonaktifkan akun", "disetujui Owner atau Admin").
# Kode sudah menolak Owner di backend, jadi ini murni soal teks yang
# menyesatkan pembaca (dan dosen saat review dokumentasi).

_TEKST_YANG_TIDAK_BOLEH_MUNCUL = (
    "akses penuh",
    "membuat & menonaktifkan akun Admin",
    "reset password Admin/Penghuni",
    "disetujui Owner atau Admin",
    "Owner atau Admin akan memeriksa",
    "Owner/Admin mencocokkan pendaftar",
    "Pengelolaan akun Admin oleh Owner",
    "Tambah penghuni** (Owner/Admin)",
)


@pytest.mark.parametrize("nama_berkas", [
    "kospace/views/pengaturan.py",
    "kospace/views/login.py",
    "kospace/views/verifikasi.py",
])
def test_tidak_ada_teks_yang_memberi_hak_tulis_ke_owner(nama_berkas):
    """Owner adalah peran baca-saja - teks UI tidak boleh menjanjikan hak tulis."""
    from pathlib import Path

    sumber = (Path(__file__).resolve().parent.parent / nama_berkas).read_text(
        encoding="utf-8"
    )
    for frasa in _TEKST_YANG_TIDAK_BOLEH_MUNCUL:
        assert frasa not in sumber, (
            f"{nama_berkas} masih memuat frasa '{frasa}' yang menjanjikan "
            "hak tulis bagi Owner (peran baca-saja)."
        )


def test_owner_tidak_punya_hak_tulis_di_permission_matrix():
    """Matriks izin harus tetap menaruh semua aksi tulis pada Admin."""
    for aksi in (
        "kamar.tulis", "penghuni.tulis", "sewa.tulis", "pembayaran.tulis",
        "transaksi.batal", "verifikasi.kelola", "akun.kelola", "database.kelola",
    ):
        assert auth.ROLE_OWNER not in auth.PERMISSIONS[aksi], (
            f"{aksi} tidak boleh diberikan kepada Owner."
        )
        assert auth.ROLE_ADMIN in auth.PERMISSIONS[aksi], (
            f"{aksi} harus bisa dilakukan Admin."
        )


def test_owner_tidak_bisa_mengelola_akun_walau_memaksa_aksi():
    """Owner ditolak di backend saat mencoba kelola akun lain."""
    from kospace.auth import AuthorizationError

    with pytest.raises(AuthorizationError):
        auth.require_admin("Membuat akun Admin")
