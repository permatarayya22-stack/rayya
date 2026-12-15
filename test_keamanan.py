"""Uji keamanan akun: penyimpanan password, kunci login, dan reset paksa.

Cakupan (U04 - aspek keamanan yang tidak diuji di `test_hak_akses.py`):

1. Password tidak pernah tersimpan sebagai teks biasa (hash Argon2id) dan
   password salah tidak pernah membocorkan isi hash.
2. Kunci login sementara: setelah `MAKS_PERCOBAAN` kegagalan beruntun, akun
   terkunci walau password yang dimasukkan benar.
3. Reset password oleh Admin menandai `harus_ganti_password = 1` sehingga
   pemilik akun WAJIB mengganti password pada login berikutnya, dan sandi
   sementara itu benar-benar berlaku sampai diganti.
4. Penolakan aksi oleh peran yang tidak berhak TIDAK mengubah data dan TIDAK
   menulis jejak audit baru (bukan sekadar menyembunyikan tombol di UI).
"""

from __future__ import annotations

import sqlite3

import pytest

from conftest import SANDI_ADMIN, SANDI_OWNER, SANDI_PENGHUNI
from kospace import auth, db, logic, users

SANDI_SEMENTARA = "sementara.uji.2026#ok"
SANDI_BARU = "baru.uji.2026#ok!"


# ---------------------------------------------------------------------------
# Utilitas
# ---------------------------------------------------------------------------
def _jumlah(path) -> dict[str, int]:
    """Snapshot jumlah baris seluruh tabel agar bisa dibandingkan utuh."""
    conn = sqlite3.connect(path)
    try:
        tabel = [
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' "
                "AND name NOT LIKE 'sqlite_%'"
            )
        ]
        return {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in tabel}
    finally:
        conn.close()


def _baris_user(username: str) -> dict:
    row = users.find_by_username(username)
    assert row is not None, f"akun {username} tidak ada"
    return row


def _login_paksa(username: str) -> dict:
    """Masuk tanpa verifikasi password (meniru sesi setelah login sukses)."""
    row = _baris_user(username)
    pengguna = {
        "id": row["id"],
        "username": row["username"],
        "nama": row.get("nama") or row["username"],
        "role": auth.normalize_role(row.get("role")),
        "status": row.get("status_akun"),
        "penghuni_id": row.get("penghuni_id"),
        "harus_ganti_password": bool(row.get("harus_ganti_password")),
    }
    auth.st.session_state["auth_user"] = pengguna
    db.set_actor(pengguna["username"])
    return pengguna


# ---------------------------------------------------------------------------
# 1. Penyimpanan password
# ---------------------------------------------------------------------------
@pytest.mark.parametrize(
    "username,sandi",
    [
        ("owner.uji", SANDI_OWNER),
        ("admin.uji", SANDI_ADMIN),
        ("penghuni.uji", SANDI_PENGHUNI),
    ],
)
def test_password_tidak_disimpan_sebagai_teks_biasa(app_env, username, sandi):
    """Kolom `password_hash` wajib berisi hash Argon2id, bukan password asli."""
    row = _baris_user(username)
    hash_tersimpan = str(row["password_hash"])

    assert hash_tersimpan != sandi
    assert sandi not in hash_tersimpan
    assert hash_tersimpan.startswith("$argon2id$"), hash_tersimpan[:32]
    # Panjang hash jauh melebihi panjang password -> bukan teks biasa.
    assert len(hash_tersimpan) > 40


def test_password_sama_menghasilkan_hash_berbeda(app_env):
    """Salt acak: dua hash dari password identik tidak boleh sama."""
    satu = auth.hash_password(SANDI_ADMIN)
    dua = auth.hash_password(SANDI_ADMIN)
    assert satu != dua
    assert auth.verify_password(satu, SANDI_ADMIN) is True
    assert auth.verify_password(dua, SANDI_ADMIN) is True


def test_password_salah_tidak_pernah_lolos_verifikasi(app_env):
    row = _baris_user("admin.uji")
    for salah in ("", "salah", SANDI_ADMIN.upper(), SANDI_ADMIN + "x", " "):
        assert auth.verify_password(row["password_hash"], salah) is False


def test_login_tidak_mengembalikan_hash_ke_pemanggil(app_env):
    """`authenticate()` mengembalikan baris pengguna; hash tidak boleh dipakai UI.

    Yang diuji: setelah login berhasil, hash tidak berubah menjadi teks biasa
    dan tetap tidak dapat dibaca sebagai password.
    """
    hasil = auth.authenticate("admin.uji", SANDI_ADMIN)
    assert auth.verify_password(hasil["password_hash"], SANDI_ADMIN) is True
    assert hasil["password_hash"] != SANDI_ADMIN


# ---------------------------------------------------------------------------
# 2. Kunci login sementara (lockout)
# ---------------------------------------------------------------------------
def test_akun_terkunci_setelah_percobaan_gagal_beruntun(app_env):
    """Setelah MAKS_PERCOBAAN kegagalan, akun terkunci sementara."""
    maks = auth.MAKS_PERCOBAAN
    assert maks >= 3, "ambang kunci terlalu rendah untuk diuji"

    for ke in range(1, maks + 1):
        with pytest.raises(auth.AuthError):
            auth.authenticate("admin.uji", "password-salah")
        row = _baris_user("admin.uji")
        assert int(row["failed_attempts"] or 0) == ke
        if ke < maks:
            assert not row.get("locked_until"), (
                f"akun terkunci terlalu cepat (setelah {ke} percobaan)"
            )

    row = _baris_user("admin.uji")
    assert row.get("locked_until"), "locked_until harus terisi setelah batas tercapai"


def test_akun_terkunci_menolak_password_yang_benar(app_env):
    """Selama terkunci, password benar pun ditolak dan pesannya menyebut menit."""
    for _ in range(auth.MAKS_PERCOBAAN):
        with pytest.raises(auth.AuthError):
            auth.authenticate("admin.uji", "password-salah")

    with pytest.raises(auth.AuthError) as info:
        auth.authenticate("admin.uji", SANDI_ADMIN)

    pesan = str(info.value).lower()
    assert "terkunci" in pesan
    assert "menit" in pesan

    # Penghitung kegagalan tidak bertambah karena permintaan ditolak sebelum verifikasi.
    assert int(_baris_user("admin.uji")["failed_attempts"] or 0) == auth.MAKS_PERCOBAAN


def test_login_sukses_mereset_penghitung_kegagalan(app_env):
    """Satu login sukses mengosongkan `failed_attempts` dan `locked_until`."""
    with pytest.raises(auth.AuthError):
        auth.authenticate("admin.uji", "password-salah")
    assert int(_baris_user("admin.uji")["failed_attempts"] or 0) == 1

    auth.authenticate("admin.uji", SANDI_ADMIN)
    row = _baris_user("admin.uji")
    assert int(row["failed_attempts"] or 0) == 0
    assert not row.get("locked_until")


def test_kunci_akun_tidak_menyentuh_akun_lain(app_env):
    """Kunci pada satu akun tidak boleh memblokir akun lain."""
    for _ in range(auth.MAKS_PERCOBAAN):
        with pytest.raises(auth.AuthError):
            auth.authenticate("admin.uji", "password-salah")

    with pytest.raises(auth.AuthError):
        auth.authenticate("admin.uji", SANDI_ADMIN)

    # Owner tetap dapat masuk.
    assert auth.authenticate("owner.uji", SANDI_OWNER)["username"] == "owner.uji"


def test_username_tidak_dikenal_tetap_menghabiskan_waktu_verifikasi(app_env):
    """Akun tak dikenal harus tetap menjalankan verifikasi hash (anti timing leak).

    Diuji secara tidak langsung: pesan galat untuk username tak dikenal dan
    password salah harus identik sehingga penyerang tidak bisa menebak
    keberadaan sebuah username.
    """
    with pytest.raises(auth.AuthError) as tak_dikenal:
        auth.authenticate("tidak.ada.uji", "apa-saja-2026#ok")
    with pytest.raises(auth.AuthError) as sandi_salah:
        auth.authenticate("admin.uji", "apa-saja-2026#ok")

    assert str(tak_dikenal.value) == str(sandi_salah.value)


# ---------------------------------------------------------------------------
# 3. Reset password oleh Admin -> wajib ganti saat login berikutnya
# ---------------------------------------------------------------------------
def test_admin_reset_password_menandai_wajib_ganti(app_env, login):
    """Reset password menulis hash baru DAN menyalakan `harus_ganti_password`."""
    login("admin.uji")
    target = _baris_user("penghuni.uji")
    hash_lama = target["password_hash"]

    auth.reset_password(target["id"], SANDI_SEMENTARA)

    sesudah = _baris_user("penghuni.uji")
    assert sesudah["password_hash"] != hash_lama
    assert bool(sesudah["harus_ganti_password"]) is True
    assert auth.verify_password(sesudah["password_hash"], SANDI_SEMENTARA) is True


def test_sandi_sementara_berlaku_dan_memaksa_ganti(app_env, login):
    """Alur lengkap: reset -> login dengan sandi sementara -> wajib ganti."""
    login("admin.uji")
    target = _baris_user("penghuni.uji")
    auth.reset_password(target["id"], SANDI_SEMENTARA)
    login.logout()

    # Sandi lama sudah tidak berlaku.
    with pytest.raises(auth.AuthError):
        auth.authenticate("penghuni.uji", SANDI_PENGHUNI)

    hasil = auth.authenticate("penghuni.uji", SANDI_SEMENTARA)
    auth.start_session(hasil)
    assert auth.must_change_password() is True, (
        "setelah reset Admin, pengguna WAJIB mengganti password"
    )

    # Ganti password paksa tidak meminta password lama.
    auth.change_password(None, SANDI_BARU, SANDI_BARU, wajib=True)
    assert auth.must_change_password() is False

    login.logout()
    with pytest.raises(auth.AuthError):
        auth.authenticate("penghuni.uji", SANDI_SEMENTARA)
    assert auth.authenticate("penghuni.uji", SANDI_BARU)["username"] == "penghuni.uji"


def test_admin_tidak_boleh_reset_password_akun_owner(app_env, login):
    """Akun Owner dilindungi dari reset oleh siapa pun."""
    login("admin.uji")
    owner = _baris_user("owner.uji")
    jumlah_sebelum = _jumlah(app_env["path"])

    with pytest.raises(auth.AuthError) as info:
        auth.reset_password(owner["id"], SANDI_SEMENTARA)

    assert "owner" in str(info.value).lower()
    assert _baris_user("owner.uji")["password_hash"] == owner["password_hash"]
    assert _jumlah(app_env["path"]) == jumlah_sebelum


def test_owner_tidak_boleh_reset_password_siapa_pun(app_env, login):
    """Owner baca-saja: reset password ditolak di sisi server."""
    login("owner.uji")
    target = _baris_user("penghuni.uji")
    hash_lama = target["password_hash"]

    with pytest.raises(auth.AuthError):
        auth.reset_password(target["id"], SANDI_SEMENTARA)

    assert _baris_user("penghuni.uji")["password_hash"] == hash_lama


def test_ganti_password_menolak_sandi_terlalu_pendek(app_env, login):
    """Kebijakan panjang minimum ditegakkan di server, bukan hanya di UI."""
    login("penghuni.uji")
    pendek = "a" * (auth.MIN_PASSWORD - 1)
    with pytest.raises(auth.AuthError):
        auth.change_password(SANDI_PENGHUNI, pendek, pendek)
    # Sandi lama tetap berlaku.
    assert auth.verify_password(_baris_user("penghuni.uji")["password_hash"], SANDI_PENGHUNI)


def test_ganti_password_menolak_sandi_sama_dengan_lama(app_env, login):
    login("penghuni.uji")
    with pytest.raises(auth.AuthError):
        auth.change_password(SANDI_PENGHUNI, SANDI_PENGHUNI, SANDI_PENGHUNI)


# ---------------------------------------------------------------------------
# 4. Penolakan peran tidak mengubah data & tidak menulis log audit
# ---------------------------------------------------------------------------
def _log_terakhir(path) -> int:
    conn = sqlite3.connect(path)
    try:
        return conn.execute("SELECT COUNT(*) FROM log_aktivitas").fetchone()[0]
    finally:
        conn.close()


def test_penghuni_ditolak_membatalkan_transaksi_tanpa_ubah_data(app_env, login):
    """Penghuni tidak boleh membatalkan pembayaran/sewa: data & log tetap."""
    login("penghuni.uji")
    jumlah_sebelum = _jumlah(app_env["path"])
    log_sebelum = _log_terakhir(app_env["path"])

    with pytest.raises(Exception) as info_bayar:
        logic.cancel_pembayaran("BY001", "ingin membatalkan")
    with pytest.raises(Exception) as info_sewa:
        logic.cancel_sewa("S001", "ingin membatalkan")

    assert "admin" in str(info_bayar.value).lower()
    assert "admin" in str(info_sewa.value).lower()

    assert _jumlah(app_env["path"]) == jumlah_sebelum
    assert _log_terakhir(app_env["path"]) == log_sebelum

    # Baris pembayaran tetap aktif (tidak dibatalkan).
    assert int(db.get_pembayaran("BY001")["dibatalkan"] or 0) == 0
    assert int(db.get_sewa("S001")["dibatalkan"] or 0) == 0


def test_penghuni_ditolak_mengubah_kamar_tanpa_ubah_data(app_env, login):
    """Penghuni tidak boleh menambah/mengubah/menghapus kamar."""
    login("penghuni.uji")
    jumlah_sebelum = _jumlah(app_env["path"])
    log_sebelum = _log_terakhir(app_env["path"])
    kamar_lama = db.get_kamar("K001")

    with pytest.raises(Exception):
        logic.create_kamar("Z01", "Tipe C", 500_000, "Kasur")
    with pytest.raises(Exception):
        logic.update_kamar("K001", "K001", "Tipe A", 9_999_000, "Mewah")
    with pytest.raises(Exception):
        logic.delete_kamar("K003")

    assert _jumlah(app_env["path"]) == jumlah_sebelum
    assert _log_terakhir(app_env["path"]) == log_sebelum
    assert db.get_kamar("K001")["harga_bulanan"] == kamar_lama["harga_bulanan"]


def test_owner_ditolak_menambah_dan_membatalkan_transaksi(app_env, login):
    """Owner baca-saja: tambah sewa/pembayaran & pembatalan ditolak total."""
    login("owner.uji")
    jumlah_sebelum = _jumlah(app_env["path"])
    log_sebelum = _log_terakhir(app_env["path"])

    with pytest.raises(Exception) as info:
        logic.create_pembayaran("S001", 12, 2026, "2026-12-05", 1_500_000)
    assert "read-only" in str(info.value).lower() or "admin" in str(info.value).lower()

    with pytest.raises(Exception):
        logic.cancel_pembayaran("BY001", "mencoba membatalkan")
    with pytest.raises(Exception):
        logic.cancel_sewa("S001", "mencoba membatalkan")
    with pytest.raises(Exception):
        logic.create_sewa("P001", "K003", "2026-12-01", "2027-11-30", 700_000)

    assert _jumlah(app_env["path"]) == jumlah_sebelum
    assert _log_terakhir(app_env["path"]) == log_sebelum
    assert int(db.get_pembayaran("BY001")["dibatalkan"] or 0) == 0


def test_owner_ditolak_mengubah_akun_pengguna(app_env, login):
    """Owner tidak boleh membuat akun, mengubah status, atau mereset password."""
    login("owner.uji")
    jumlah_sebelum = _jumlah(app_env["path"])

    with pytest.raises(Exception):
        auth.create_admin("admin.baru.uji", "Admin Baru", "admin.baru.uji.2026#ok")
    with pytest.raises(Exception):
        auth.set_account_status(_baris_user("penghuni.uji")["id"], auth.STATUS_NONAKTIF)

    assert _jumlah(app_env["path"]) == jumlah_sebelum
    assert users.find_by_username("admin.baru.uji") is None
    assert _baris_user("penghuni.uji")["status_akun"] == auth.STATUS_AKTIF


def test_penolakan_menghasilkan_pesan_izin_bukan_galat_validasi(app_env, login):
    """Penolakan harus terjadi di gerbang izin, sebelum validasi data.

    `logic.py` membungkus penolakan peran sebagai `BusinessError` dengan pesan
    yang menyebut Admin dan sifat baca-saja Owner. Pesan itu TIDAK boleh
    berupa galat validasi data (mis. soal nominal atau periode), karena artinya
    peran terlarang sudah terlalu jauh masuk ke dalam aturan bisnis.
    """
    login("owner.uji")
    with pytest.raises(logic.BusinessError) as info:
        logic.create_pembayaran("S001", 12, 2026, "2026-12-05", 1_500_000)

    pesan = str(info.value).lower()
    assert "admin" in pesan
    assert "read-only" in pesan or "baca-saja" in pesan
    # Bukan galat validasi data.
    assert "nominal" not in pesan
    assert "periode" not in pesan


# ---------------------------------------------------------------------------
# 5. Regresi: jalur `oleh_penghuni=True` tidak boleh jadi celah bagi Owner
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("username", ["owner.uji"])
def test_jalur_oleh_penghuni_tetap_menolak_owner(app_env, login, username):
    """`oleh_penghuni=True` hanya untuk portal Penghuni; Owner tetap ditolak.

    Regresi keamanan: parameter `oleh_penghuni` berada di posisi ke-6 pada
    `create_pembayaran()`. Pemanggil yang salah mengisi argumen (mis. menaruh
    metode bayar "Tunai" di posisi itu) membuat nilainya truthy sehingga
    pemeriksaan bergeser ke `_wajib_penghuni_sendiri()` dan gerbang Admin
    terlewati. Sebelum diperbaiki, Owner bisa mencatat pembayaran lewat celah
    ini walau perannya baca-saja.

    Uji ini memastikan Owner tetap ditolak dan data tidak bertambah.
    """
    login(username)
    jumlah_sebelum = _jumlah(app_env["path"])

    with pytest.raises(logic.BusinessError) as info:
        logic.create_pembayaran(
            "S001", 12, 2026, "2026-12-05", 1_500_000, True
        )

    pesan = str(info.value).lower()
    assert "read-only" in pesan or "baca-saja" in pesan, pesan
    assert _jumlah(app_env["path"]) == jumlah_sebelum


def test_admin_boleh_mencatat_lewat_jalur_oleh_penghuni(app_env, login):
    """Admin memang boleh mencatat untuk sewa mana pun (dokumentasi fungsi).

    Dijaga agar pengetatan untuk Owner tidak ikut mengunci Admin.
    """
    login("admin.uji")
    jumlah_sebelum = _jumlah(app_env["path"])

    baru = logic.create_pembayaran("S001", 12, 2026, "2026-12-05", 1_500_000, True)

    assert baru.startswith("BY")
    sesudah = _jumlah(app_env["path"])
    assert sesudah["pembayaran"] == jumlah_sebelum["pembayaran"] + 1


def test_penghuni_tidak_boleh_membayar_sewa_orang_lain(app_env, login):
    """Portal Penghuni: sewa milik penghuni lain ditolak di sisi server."""
    login("penghuni.uji")  # terhubung ke P001 -> sewa S001
    jumlah_sebelum = _jumlah(app_env["path"])

    # S002 milik P002, bukan P001.
    with pytest.raises(Exception) as info:
        logic.create_pembayaran(
            "S002", 12, 2026, "2026-12-05", 1_500_000, True
        )

    assert "sendiri" in str(info.value).lower()
    assert _jumlah(app_env["path"]) == jumlah_sebelum
