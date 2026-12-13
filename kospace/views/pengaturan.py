"""Halaman Pengaturan, pengelolaan akun, ekspor data, dan dokumentasi aturan."""

import io
import zipfile
from datetime import datetime, timezone

import pandas as pd
import streamlit as st

from .. import auth, db, logic, ui


def _csv(rows: list[dict]) -> bytes:
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig")


def _fmt_auth_time(value) -> str:
    """Timestamp auth disimpan dalam UTC; tampilkan dalam zona waktu lokal."""
    if value in (None, ""):
        return "-"
    if isinstance(value, datetime):
        waktu = value
    else:
        try:
            waktu = datetime.fromisoformat(str(value)[:19])
        except ValueError:
            return str(value)
    if waktu.tzinfo is None:
        waktu = waktu.replace(tzinfo=timezone.utc)
    return waktu.astimezone().strftime("%d-%m-%Y %H:%M")


_STATUS_BADGE = {
    auth.STATUS_AKTIF: "🟢 Aktif",
    auth.STATUS_MENUNGGU: "🟡 Menunggu Verifikasi",
    auth.STATUS_DITOLAK: "🔴 Ditolak",
    auth.STATUS_NONAKTIF: "⚪ Nonaktif",
}


def _zip_semua() -> bytes:
    kamar = [
        {
            "id_kamar": k["id_kamar"], "nomor_kamar": k["nomor_kamar"], "tipe": k["tipe"],
            "harga_bulanan": k["harga_bulanan"], "fasilitas": k["fasilitas"], "status": k["status"],
        }
        for k in db.list_kamar()
    ]
    penghuni = [
        {
            "id_penghuni": p["id_penghuni"], "nama": p["nama"], "telepon": p["telepon"],
            "telepon_ortu": p["telepon_ortu"], "alamat": p["alamat"],
        }
        for p in db.list_penghuni()
    ]
    sewa = [
        {
            "id_sewa": s["id_sewa"], "id_penghuni": s["id_penghuni"], "nama": s["nama"],
            "id_kamar": s["id_kamar"], "nomor_kamar": s["nomor_kamar"],
            "tanggal_mulai": s["tanggal_mulai"], "tanggal_selesai": s["tanggal_selesai"],
            "durasi": s["durasi"], "harga_bulanan": s["harga_bulanan"],
            "status_sewa": s["status_sewa"],
        }
        for s in db.list_sewa()
    ]
    pembayaran = [
        {
            "id_pembayaran": p["id_pembayaran"], "id_sewa": p["id_sewa"],
            "periode_bulan": p["periode_bulan"], "periode_tahun": p["periode_tahun"],
            "tanggal_bayar": p["tanggal_bayar"], "nominal": p["nominal"],
            "status_pembayaran": p["status_pembayaran"],
            "dibatalkan": p["dibatalkan"], "alasan_batal": p["alasan_batal"],
            "dibatalkan_pada": p["dibatalkan_pada"],
        }
        for p in db.list_pembayaran()
    ]
    tagihan = [
        {
            "id_sewa": b["id_sewa"], "penghuni": b["nama"], "kamar": b["nomor_kamar"],
            "periode_bulan": b["bulan"], "periode_tahun": b["tahun"],
            "jatuh_tempo": b["jatuh_tempo"], "nominal": b["nominal"], "status": b["status"],
        }
        for b in logic.build_bills()
    ]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as arsip:
        for nama, rows in [
            ("kamar.csv", kamar),
            ("penghuni.csv", penghuni),
            ("sewa.csv", sewa),
            ("pembayaran.csv", pembayaran),
            ("tagihan.csv", tagihan),
        ]:
            arsip.writestr(nama, pd.DataFrame(rows).to_csv(index=False).encode("utf-8-sig"))
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# Akun Pengguna (khusus Admin)
# ---------------------------------------------------------------------------
def render_akun_admin() -> None:
    auth.require_admin("Halaman Akun Admin")
    ui.page_header("👥", "Akun Pengguna", "Hanya Admin yang dapat membuat dan mengelola akun pengguna")
    ui.show_flash()

    st.caption(
        f"Password di-hash Argon2id (minimal {auth.MIN_PASSWORD} karakter). Password asli "
        "tidak pernah ditampilkan. Akun Admin baru wajib mengganti password saat login pertama."
    )

    try:
        admins = auth.users.list_users(role=auth.ROLE_ADMIN)
    except Exception:
        st.error("Tidak bisa memuat daftar Admin. Periksa koneksi database.")
        return

    c1, c2, c3 = st.columns(3)
    with c1:
        ui.stat_card("Total Admin", str(len(admins)), "Akun berperan Admin", "👥", "indigo")
    with c2:
        ui.stat_card(
            "Admin aktif", str(sum(1 for a in admins if a.get("status_akun") == auth.STATUS_AKTIF)),
            "Dapat masuk ke dashboard", "✅", "green",
        )
    with c3:
        ui.stat_card(
            "Nonaktif", str(sum(1 for a in admins if a.get("status_akun") == auth.STATUS_NONAKTIF)),
            "Akses dicabut", "⚪", "slate",
        )

    st.write("")
    ui.section("Daftar Admin", "Data akun Admin yang terdaftar")
    st.dataframe(
        [
            {
                "Nama": a.get("nama") or "—",
                "Username": a["username"],
                "Telepon": a.get("telepon") or "—",
                "Status": _STATUS_BADGE.get(a.get("status_akun"), a.get("status_akun")),
                "Wajib ganti password": "Ya" if a.get("harus_ganti_password") else "Tidak",
                "Login terakhir": _fmt_auth_time(a.get("last_login_at")),
            }
            for a in admins
        ],
        hide_index=True,
        width="stretch",
    )

    st.write("")
    tab_tambah, tab_ubah = st.tabs(["➕ Tambah Admin", "✏️ Ubah / Reset"])

    with tab_tambah:
        with st.form("form_tambah_admin", clear_on_submit=True):
            k1, k2 = st.columns(2)
            with k1:
                nama = st.text_input("Nama lengkap", placeholder="mis. Aurel")
                username = st.text_input(
                    "Username", placeholder="mis. admin.aurel",
                    help="3-50 karakter, huruf kecil/angka/titik/garis bawah.",
                )
            with k2:
                telepon = st.text_input("Nomor telepon (opsional)")
                password = st.text_input(
                    "Password awal", type="password",
                    help=f"Minimal {auth.MIN_PASSWORD} karakter. Wajib diganti saat login pertama.",
                )
            simpan = st.form_submit_button("Buat akun Admin", type="primary")
        if simpan:
            try:
                uname = auth.create_admin(nama, username, password, telepon)
            except auth.AuthError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Gagal membuat akun Admin. Periksa koneksi database.")
            else:
                ui.flash(
                    "success",
                    f"Akun Admin {uname} dibuat. Sampaikan password awal secara pribadi — "
                    "pengguna wajib menggantinya saat login pertama.",
                )
                st.rerun()

    with tab_ubah:
        if not admins:
            st.caption("Belum ada akun Admin.")
        else:
            label = {f"{a.get('nama') or a['username']} · @{a['username']}": a for a in admins}
            pilih = st.selectbox("Pilih Admin", list(label), key="admin_edit_target")
            akun = label[pilih]

            with st.container(border=True):
                st.markdown("**Informasi akun**")
                with st.form("form_edit_admin"):
                    nama_baru = st.text_input("Nama lengkap", value=akun.get("nama") or "")
                    telp_baru = st.text_input("Nomor telepon", value=akun.get("telepon") or "")
                    simpan = st.form_submit_button("Simpan perubahan")
                if simpan:
                    try:
                        auth.update_user_profile(akun["id"], nama_baru, telp_baru)
                    except auth.AuthError as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Gagal menyimpan perubahan.")
                    else:
                        ui.flash("success", f"Data akun {akun['username']} diperbarui.")
                        st.rerun()

            k1, k2 = st.columns(2)
            with k1:
                with st.container(border=True):
                    st.markdown("**Status akun**")
                    aktif = akun.get("status_akun") == auth.STATUS_AKTIF
                    label_tombol = "Nonaktifkan akun" if aktif else "Aktifkan akun"
                    if st.button(label_tombol, key="btn_admin_status"):
                        try:
                            auth.set_account_status(akun["id"], not aktif)
                        except auth.AuthError as exc:
                            st.error(str(exc))
                        except Exception:
                            st.error("Gagal mengubah status akun.")
                        else:
                            ui.flash("success", f"Status akun {akun['username']} diperbarui.")
                            st.rerun()
            with k2:
                with st.container(border=True):
                    st.markdown("**Reset password**")
                    sandi = st.text_input(
                        "Password sementara", type="password", key="admin_reset_pw",
                        help="Wajib diganti Admin saat login berikutnya.",
                    )
                    if st.button("Simpan password sementara", key="btn_admin_reset"):
                        try:
                            auth.reset_password(akun["id"], sandi)
                        except auth.AuthError as exc:
                            st.error(str(exc))
                        except Exception:
                            st.error("Gagal menyimpan password baru.")
                        else:
                            ui.flash(
                                "success",
                                f"Password {akun['username']} direset. Admin wajib menggantinya "
                                "saat login berikutnya.",
                            )
                            st.rerun()

    st.write("")
    with st.expander("🔁 Akun awal Owner & Admin"):
        st.caption(
            "Membuat ulang akun awal yang hilang. **Akun yang masih ada tidak diubah**, "
            "sehingga password yang sudah Anda ganti tetap berlaku."
        )
        st.dataframe(
            [
                {"Nama": nama, "Username": u, "Peran": auth.role_label(role)}
                for nama, u, _sandi, role in auth.SEED_ACCOUNTS
            ],
            hide_index=True,
            width="stretch",
        )
        if st.button("Buat akun awal yang hilang", key="btn_seed_awal"):
            try:
                hasil = auth.reset_initial_accounts()
            except Exception:
                st.error("Gagal menyiapkan akun awal. Periksa koneksi database.")
            else:
                if hasil:
                    ui.flash("success", "Akun awal dibuat: " + ", ".join(hasil))
                else:
                    ui.flash(
                        "info",
                        "Semua akun awal sudah ada. Tidak ada yang diubah.",
                    )
                st.rerun()

        st.divider()
        with st.form("form_timpa_akun_awal", clear_on_submit=True):
            st.warning(
                "**Hanya bila Anda lupa password.** Tindakan di bawah ini "
                "mengembalikan password Owner & Admin ke password awal dan "
                "menghapus password yang sekarang. Setelah itu semua wajib "
                "mengganti password saat login."
            )
            konfirmasi = st.text_input(
                "Ketik `TIMPA` untuk melanjutkan", key="input_timpa_akun_awal"
            )
            timpa = st.form_submit_button("Kembalikan ke password awal")
        if timpa:
            if str(konfirmasi or "").strip().upper() != "TIMPA":
                st.error("Konfirmasi tidak sesuai. Ketik TIMPA (huruf besar).")
            else:
                try:
                    hasil = auth.reset_initial_accounts(timpa_password=True)
                except Exception:
                    st.error("Gagal menyiapkan akun awal. Periksa koneksi database.")
                else:
                    ui.flash(
                        "success",
                        "Password dikembalikan ke nilai awal: " + ", ".join(hasil),
                    )
                    st.rerun()


# ---------------------------------------------------------------------------
# Akun pengguna (semua akun) - ringkasan & aksi sesuai peran
# ---------------------------------------------------------------------------
def _render_users(aktor: dict) -> None:
    ui.section("Akun pengguna", "Ringkasan akun sesuai kewenangan Anda")
    sumber = "SQLite lokal (mode preview)" if auth.is_local_preview() else "Supabase Postgres"
    st.caption(
        f"Akun tersimpan di {sumber}. Password di-hash Argon2id dan minimal "
        f"{auth.MIN_PASSWORD} karakter."
    )
    try:
        rows = auth.users.list_users()
    except Exception:
        st.error("Tidak bisa memuat daftar pengguna. Periksa koneksi database.")
        return

    nama_penghuni = {p["id_penghuni"]: p["nama"] for p in db.list_penghuni()}
    st.dataframe(
        [
            {
                "Nama": r.get("nama") or "—",
                "Username": r["username"],
                "Peran": auth.role_label(r.get("role")),
                "Data penghuni": (
                    nama_penghuni.get(r.get("penghuni_id"), r.get("penghuni_id") or "—")
                    if r.get("penghuni_id")
                    else "—"
                ),
                "Status": _STATUS_BADGE.get(r.get("status_akun"), r.get("status_akun")),
                "Dibuat": _fmt_auth_time(r.get("created_at")),
                "Login terakhir": _fmt_auth_time(r.get("last_login_at")),
            }
            for r in rows
        ],
        hide_index=True,
        width="stretch",
    )

    # Reset password sesuai kewenangan (sejak revisi UAS: HANYA Admin).
    if auth.is_admin():
        boleh = [
            r for r in rows
            if auth.normalize_role(r.get("role")) in (auth.ROLE_ADMIN, auth.ROLE_PENGHUNI)
        ]
        catatan = "Admin dapat mereset password Admin lain dan Penghuni."
    else:
        boleh = []
        catatan = "Owner bersifat baca-saja sehingga tidak dapat mereset password."

    kiri, kanan = st.columns(2)
    with kiri:
        with st.container(border=True):
            st.markdown("**Reset password**")
            st.caption(catatan)
            if not boleh:
                st.caption("Tidak ada akun yang dapat Anda reset.")
            else:
                opsi = {f"{r['username']} · {auth.role_label(r.get('role'))}": r for r in boleh}
                pilih = st.selectbox("Akun", list(opsi), key="user_reset_target")
                sandi_baru = st.text_input("Password sementara", type="password", key="user_reset_password")
                if st.button("Simpan password baru", key="btn_user_reset"):
                    try:
                        auth.reset_password(opsi[pilih]["id"], sandi_baru)
                    except auth.AuthError as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Gagal menyimpan password baru.")
                    else:
                        ui.flash(
                            "success",
                            f"Password {opsi[pilih]['username']} direset. Pengguna wajib "
                            "menggantinya saat login berikutnya.",
                        )
                        st.rerun()

    with kanan:
        with st.container(border=True):
            st.markdown("**Aktif / nonaktifkan akun**")
            if not auth.is_admin():
                st.caption(
                    "Owner bersifat baca-saja. Pengelolaan status akun dilakukan Admin "
                    "melalui menu **Akun Pengguna**."
                )
            else:
                lain = [
                    r for r in rows
                    if auth.normalize_role(r.get("role")) in (auth.ROLE_ADMIN, auth.ROLE_PENGHUNI)
                ]
                if not lain:
                    st.caption("Belum ada akun lain.")
                else:
                    opsi = {f"{r['username']} · {auth.role_label(r.get('role'))}": r for r in lain}
                    pilih = st.selectbox("Akun", list(opsi), key="user_active_target")
                    data = opsi[pilih]
                    aktif = data.get("status_akun") == auth.STATUS_AKTIF
                    if st.button("Nonaktifkan akun" if aktif else "Aktifkan akun", key="btn_user_active"):
                        try:
                            auth.set_account_status(data["id"], not aktif)
                        except auth.AuthError as exc:
                            st.error(str(exc))
                        except Exception:
                            st.error("Gagal mengubah status akun.")
                        else:
                            ui.flash("success", f"Status akun {data['username']} diperbarui.")
                            st.rerun()

    # Profil sendiri
    with st.container(border=True):
        st.markdown("**Profil saya**")
        me = auth.users.get_user(aktor.get("id")) or {}
        with st.form("form_profil_sendiri"):
            nama = st.text_input("Nama tampilan", value=me.get("nama") or "")
            telp = st.text_input("Nomor telepon", value=me.get("telepon") or "")
            st.caption(f"Username: `{me.get('username')}`")
            simpan = st.form_submit_button("Simpan profil")
        if simpan:
            try:
                auth.update_own_profile(nama, telp)
            except auth.AuthError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Gagal menyimpan profil.")
            else:
                ui.flash("success", "Profil diperbarui.")
                st.rerun()


# ---------------------------------------------------------------------------
# Halaman
# ---------------------------------------------------------------------------
def render() -> None:
    auth.require_read("Halaman pengaturan")
    info = db.database_info()
    user = auth.current_user() or {}
    ui.page_header("⚙️", "Pengaturan", "Database, ekspor data, dan aturan bisnis KOSPACE")
    ui.show_flash()

    st.markdown(
        f"""
        <div style="background:#fff;border:1px solid #e6edf0;border-radius:16px;padding:16px 18px;margin-bottom:14px;
                    display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap;align-items:center;">
          <div>
            <div style="font-size:11px;letter-spacing:1.2px;text-transform:uppercase;color:#0e7490;font-weight:800;">Lokasi database</div>
            <div style="font-family:monospace;font-size:12.5px;color:#334155;margin-top:3px;">{ui.esc(info['path'])}</div>
          </div>
          <div style="font-size:12px;color:#64748b;">SQLite · {info['size_kb']} KB · 4 tabel utama + log</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.stat_card("Kamar", str(info["kamar"]), "Baris pada tabel kamar", "🚪", "teal")
    with c2:
        ui.stat_card("Penghuni", str(info["penghuni"]), "Baris pada tabel penghuni", "👤", "indigo")
    with c3:
        ui.stat_card("Sewa", str(info["sewa"]), "Baris pada tabel sewa", "📄", "amber")
    with c4:
        ui.stat_card("Pembayaran", str(info["pembayaran"]), "Baris pada tabel pembayaran", "💳", "green")

    st.write("")
    labels = ["🗄️ Database", "⬇️ Ekspor data", "📖 Aturan bisnis", "👥 Pengguna"]
    labels.append("ℹ️ Tentang")
    tabs = dict(zip(labels, ui.tabbed("Pengaturan", labels)))

    # ------------------------------------------------------------------
    # DATABASE
    # ------------------------------------------------------------------
    with tabs["🗄️ Database"]:
        ui.section("Pemeliharaan database", "Semua tindakan di bawah bersifat permanen")
        boleh_pemeliharaan = auth.is_admin()
        if not boleh_pemeliharaan:
            st.caption(
                "Tindakan pemeliharaan database (reset/muat ulang data) hanya dapat "
                "dijalankan oleh Admin. Owner bersifat baca-saja dan tetap dapat "
                "mengunduh berkas CSV pada tab Ekspor data."
            )
        kiri, kanan = st.columns(2)

        with kiri:
            with st.container(border=True):
                st.markdown("**🎬 Muat ulang data contoh**")
                st.caption(
                    "Menghapus seluruh sewa, pembayaran, dan penghuni, lalu mengisi ulang data contoh "
                    "yang tanggalnya relatif terhadap hari ini. 25 kamar tetap dipertahankan."
                )
                cek_demo = st.checkbox("Saya memahami data transaksi akan diganti.", key="cek_demo")
                if st.button(
                    "Muat data contoh",
                    type="primary",
                    disabled=not (cek_demo and boleh_pemeliharaan),
                    key="btn_demo",
                ):
                    logic.seed_demo()
                    ui.flash("success", "Data contoh berhasil dimuat ulang.")
                    st.rerun()

            with st.container(border=True):
                st.markdown("**🧹 Hapus semua sewa & pembayaran**")
                st.caption(
                    "Kamar dan penghuni tetap disimpan. Berguna untuk memulai administrasi baru "
                    "tanpa menghapus master data."
                )
                cek_trans = st.checkbox("Saya memahami seluruh sewa dan pembayaran akan dihapus.", key="cek_trans")
                if st.button(
                    "Hapus transaksi",
                    disabled=not (cek_trans and boleh_pemeliharaan),
                    key="btn_trans",
                ):
                    logic.reset_transactions()
                    ui.flash("success", "Seluruh sewa dan pembayaran telah dihapus.")
                    st.rerun()

        with kanan:
            with st.container(border=True):
                st.markdown("**🧍 Bersihkan penghuni tanpa riwayat**")
                st.caption(
                    "Menghapus penghuni yang belum pernah memiliki sewa. Penghuni dengan riwayat "
                    "sewa tidak akan tersentuh."
                )
                cek_orang = st.checkbox("Saya memahami tindakan ini.", key="cek_orang")
                if st.button(
                    "Bersihkan penghuni",
                    disabled=not (cek_orang and boleh_pemeliharaan),
                    key="btn_orang",
                ):
                    logic.clear_tenants()
                    ui.flash("success", "Penghuni tanpa riwayat sewa telah dibersihkan.")
                    st.rerun()

            with st.container(border=True):
                st.markdown("**⚠️ Reset total database**")
                st.caption(
                    "Menghapus **semua** data (kamar, penghuni, sewa, pembayaran, log) lalu membuat "
                    "ulang 25 kamar kosong. Tindakan ini tidak dapat dibatalkan."
                )
                teks = st.text_input("Ketik RESET untuk mengonfirmasi", key="reset_teks")
                if st.button(
                    "Reset total sekarang",
                    type="primary",
                    disabled=teks.strip().upper() != "RESET" or not boleh_pemeliharaan,
                    key="btn_reset",
                ):
                    logic.reset_all()
                    ui.flash("success", "Database berhasil direset ke 25 kamar kosong.")
                    st.rerun()

        st.write("")
        ui.section("Struktur tabel", "Empat entitas utama + tabel pengguna")
        st.dataframe(
            [
                {"Tabel": "kamar", "Primary Key": "id_kamar", "Atribut": "nomor_kamar, tipe, harga_bulanan, fasilitas, status"},
                {"Tabel": "penghuni", "Primary Key": "id_penghuni", "Atribut": "nama, telepon, telepon_ortu, alamat"},
                {"Tabel": "sewa", "Primary Key": "id_sewa", "Atribut": "id_penghuni (FK), id_kamar (FK), tanggal_mulai, tanggal_selesai, durasi, harga_bulanan, status_sewa, dibuat_oleh, dibuat_pada, dibatalkan, alasan_batal, dibatalkan_oleh, dibatalkan_pada"},
                {"Tabel": "pembayaran", "Primary Key": "id_pembayaran", "Atribut": "id_sewa (FK), periode_bulan, periode_tahun, tanggal_bayar, nominal, status_pembayaran, dibuat_oleh, dibuat_pada, dibatalkan, alasan_batal, dibatalkan_oleh, dibatalkan_pada"},
                {"Tabel": "users", "Primary Key": "id", "Atribut": "nama, username, telepon, password_hash, role (Owner/Admin/Penghuni), penghuni_id (FK, opsional), status_akun, harus_ganti_password, created_at, last_login_at"},
            ],
            hide_index=True,
            width="stretch",
        )

    # ------------------------------------------------------------------
    # EKSPOR
    # ------------------------------------------------------------------
    with tabs["⬇️ Ekspor data"]:
        ui.section("Ekspor data", "Unduh CSV (UTF-8) untuk diolah di Excel atau alat lain")
        st.download_button(
            "🗂️ Unduh semua data (ZIP berisi 5 CSV)",
            data=_zip_semua(),
            file_name="kospace_export.zip",
            mime="application/zip",
            type="primary",
            key="unduh_zip",
        )
        st.write("")

        kamar_rows = [
            {
                "id_kamar": k["id_kamar"], "nomor_kamar": k["nomor_kamar"], "tipe": k["tipe"],
                "harga_bulanan": k["harga_bulanan"], "fasilitas": k["fasilitas"], "status": k["status"],
            }
            for k in db.list_kamar()
        ]
        penghuni_rows = [
            {
                "id_penghuni": p["id_penghuni"], "nama": p["nama"], "telepon": p["telepon"],
                "telepon_ortu": p["telepon_ortu"], "alamat": p["alamat"],
            }
            for p in db.list_penghuni()
        ]
        sewa_rows = [
            {
                "id_sewa": s["id_sewa"], "id_penghuni": s["id_penghuni"], "nama": s["nama"],
                "id_kamar": s["id_kamar"], "nomor_kamar": s["nomor_kamar"],
                "tanggal_mulai": s["tanggal_mulai"], "tanggal_selesai": s["tanggal_selesai"],
                "durasi": s["durasi"], "harga_bulanan": s["harga_bulanan"],
                "status_sewa": s["status_sewa"],
            }
            for s in db.list_sewa()
        ]
        bayar_rows = [
            {
                "id_pembayaran": p["id_pembayaran"], "id_sewa": p["id_sewa"],
                "periode_bulan": p["periode_bulan"], "periode_tahun": p["periode_tahun"],
                "tanggal_bayar": p["tanggal_bayar"], "nominal": p["nominal"],
                "status_pembayaran": p["status_pembayaran"],
                "dibatalkan": p["dibatalkan"], "alasan_batal": p["alasan_batal"],
                "dibatalkan_pada": p["dibatalkan_pada"],
            }
            for p in db.list_pembayaran()
        ]
        tagihan_rows = [
            {
                "id_sewa": b["id_sewa"], "penghuni": b["nama"], "kamar": b["nomor_kamar"],
                "periode_bulan": b["bulan"], "periode_tahun": b["tahun"],
                "jatuh_tempo": b["jatuh_tempo"], "nominal": b["nominal"], "status": b["status"],
            }
            for b in logic.build_bills()
        ]

        e1, e2, e3 = st.columns(3)
        with e1:
            st.download_button(
                "⬇️ Kamar (CSV)", data=_csv(kamar_rows), file_name="kamar.csv",
                mime="text/csv", key="exp_kamar", width="stretch",
            )
            st.download_button(
                "⬇️ Sewa (CSV)", data=_csv(sewa_rows), file_name="sewa.csv",
                mime="text/csv", key="exp_sewa", width="stretch",
            )
        with e2:
            st.download_button(
                "⬇️ Penghuni (CSV)", data=_csv(penghuni_rows), file_name="penghuni.csv",
                mime="text/csv", key="exp_penghuni", width="stretch",
            )
            st.download_button(
                "⬇️ Tagihan (CSV)", data=_csv(tagihan_rows), file_name="tagihan.csv",
                mime="text/csv", key="exp_tagihan", width="stretch",
            )
        with e3:
            st.download_button(
                "⬇️ Pembayaran (CSV)", data=_csv(bayar_rows), file_name="pembayaran.csv",
                mime="text/csv", key="exp_bayar", width="stretch",
            )
            st.download_button(
                "⬇️ Log aktivitas (CSV)",
                data=_csv(
                    [
                        {
                            "waktu": log["waktu"], "pelaku": log["pengguna"] or "sistem",
                            "aksi": log["aksi"],
                            "entitas": log["entitas"], "keterangan": log["keterangan"],
                        }
                        for log in db.list_log(1000)
                    ]
                ),
                file_name="log_aktivitas.csv", mime="text/csv", key="exp_log", width="stretch",
            )

        st.caption(
            "Tanggal pada CSV tetap menggunakan format database **YYYY-MM-DD** agar mudah diolah. "
            "Tampilan aplikasi menggunakan format DD-MM-YYYY."
        )

    # ------------------------------------------------------------------
    # ATURAN
    # ------------------------------------------------------------------
    with tabs["📖 Aturan bisnis"]:
        ui.section("Aturan bisnis KOSPACE", "Rujukan lengkap perilaku sistem — 6 aturan bernomor (B01, B06, B08, B10, B14, B15) + aturan perilaku pendukung")
        with st.expander("👑 Tiga peran & hak akses", expanded=True):
            st.markdown(
                "- **Owner — baca-saja (read-only).** Hanya melihat: Dashboard Keputusan Bisnis, "
                "seluruh data kamar/penghuni/sewa/pembayaran, riwayat operasional, log aktivitas, "
                "dan mengunduh laporan CSV/ZIP. **Tidak dapat menulis apa pun** — termasuk "
                "membuat/mengubah data, membatalkan transaksi, mengelola akun, maupun "
                "memelihara database.\n"
                "- **Admin — pelaksana operasional.** Satu-satunya peran yang boleh menulis: "
                "kamar, penghuni, sewa, pembayaran, pembatalan transaksi (soft-cancel), "
                "verifikasi pendaftaran, pengelolaan akun Admin & Penghuni, reset password "
                "Penghuni, serta pemeliharaan database. **Tidak dapat membuat/mengubah akun "
                "Owner maupun Admin lain.**\n"
                "- **Penghuni — hanya data sendiri.** Portal pribadi: kamar yang dihuni, masa "
                "sewa, status & riwayat pembayaran sendiri, cetak kuitansi, serta profil dan "
                "password sendiri.\n\n"
                "Pembagian ini adalah inti **segregation of duties**: Owner memutuskan, Admin "
                "melaksanakan, Penghuni melaporkan. Karena Owner tidak boleh menulis, angka "
                "yang ia baca tidak bisa diubah oleh pihak yang melaksanakan. Pembatasan "
                "diperiksa **di lapisan backend** (`auth.PERMISSIONS` + `auth.require()`), "
                "bukan sekadar dengan menyembunyikan tombol."
            )
        with st.expander("🔑 Username & password"):
            st.markdown(
                "- Username **unik** (tidak peka huruf besar/kecil), 3-50 karakter, "
                "boleh huruf, angka, **titik (.)**, garis bawah, dan strip.\n"
                "- Password minimal **12 karakter**, disimpan sebagai hash **Argon2id**.\n"
                "- Password asli tidak pernah ditampilkan di halaman pengelolaan akun.\n"
                "- Akun awal Owner/Admin wajib mengganti password pada login pertama."
            )
        with st.expander("🛡️ Verifikasi pendaftaran Penghuni"):
            st.markdown(
                "- Halaman Daftar hanya membuat akun berperan **Penghuni**.\n"
                "- Status awal **Menunggu Verifikasi**; akun belum dapat masuk ke dashboard.\n"
                "- **Admin** mencocokkan pendaftar dengan data **Penghuni** yang sudah ada lalu "
                "menghubungkannya. Data penghuni **tidak** dibuat ganda.\n"
                "- Pendaftaran yang tidak sesuai dapat **ditolak**."
            )
        with st.expander("🔑 B01 — Nomor kamar unik"):
            st.markdown(
                "Nomor kamar adalah kode bisnis yang dikenal pemilik (A01, B01, C01) dan "
                "**tidak boleh kembar**. Contoh ditolak: menambah **A01** saat A01 sudah ada."
            )
        with st.expander("📅 B06 — Tanggal selesai harus setelah tanggal mulai"):
            st.markdown(
                "Sistem menolak sewa bila tanggal selesai sama dengan atau sebelum tanggal mulai."
            )
        with st.expander("💵 B08 — Nominal pembayaran"):
            st.markdown(
                "Nominal pembayaran harus **lebih dari 0** dan **sama dengan harga_bulanan pada sewa**."
            )
        with st.expander("🗑️ B10 — Larangan hapus data yang punya riwayat"):
            st.markdown(
                "- Kamar tidak bisa dihapus jika punya riwayat sewa.\n"
                "- Penghuni tidak bisa dihapus jika punya catatan sewa **atau masih terhubung "
                "dengan akun pengguna** (putuskan/nonaktifkan akunnya lebih dulu).\n"
                "- Sewa tidak bisa dihapus jika sudah ada pembayaran.\n"
                "- Pembayaran tidak dihapus permanen: gunakan **Batalkan** dengan alasan."
            )
        with st.expander("🔁 B14 — Satu periode hanya sekali"):
            st.markdown(
                "Sewa hanya boleh memiliki **satu pembayaran aktif untuk bulan dan tahun yang sama**. "
                "Ditegakkan indeks unik parsial `uq_bayar_aktif` pada "
                "`(id_sewa, periode_bulan, periode_tahun) WHERE dibatalkan = 0`, sehingga periode "
                "yang **sudah dibatalkan boleh dibayar ulang**."
            )
        with st.expander("⚔️ B15 — Jadwal sewa tidak boleh bertabrakan"):
            st.markdown(
                "Dua sewa pada kamar yang sama dianggap bentrok bila:\n\n"
                "```\nmulai_baru <= selesai_lama  DAN  selesai_baru >= mulai_lama\n```\n\n"
                "Sistem menampilkan sewa yang bentrok dan menyarankan tanggal mulai setelah "
                "sewa terakhir berakhir. Diperiksa saat **membuat** dan **mengubah** sewa "
                "(`logic.check_room_conflict()`)."
            )
        with st.expander("⚪ Pembatalan transaksi (soft-cancel) — bukan aturan bernomor"):
            st.markdown(
                "Pembatalan **tidak menghapus baris**. Yang disimpan: **pembuat**, **pembatal**, "
                "**waktu pembatalan**, dan **alasan** (alasan **wajib** diisi).\n\n"
                "- Baris yang dibatalkan tidak dihitung dalam pendapatan, tagihan, maupun KPI.\n"
                "- Tetap tampil di halaman **Riwayat** dengan label ⚪ Dibatalkan.\n"
                "- Hanya **Admin** yang boleh membatalkan — Owner bersifat baca-saja.\n"
                "- Membatalkan **sewa** otomatis mengembalikan status kamar ke **Tersedia**.\n"
                "- Sewa yang masih punya pembayaran aktif **tidak dapat** dibatalkan; "
                "batalkan pembayarannya lebih dulu agar jejak keuangannya konsisten."
            )
        with st.expander("🚦 Status kamar otomatis"):
            st.markdown(
                "**Ditempati** — kamar punya sewa `Aktif` (belum dibatalkan) dengan hari ini "
                "di antara tanggal mulai dan selesai.\n\n"
                "**Tersedia** — tidak ada sewa seperti itu."
            )
        with st.expander("📄 Status sewa"):
            st.markdown(
                "**Aktif** — tanggal selesai belum terlewati.\n\n"
                "**Selesai** — tanggal selesai sudah terlewati, atau sewa diakhiri lebih awal.\n\n"
                "**⚪ Dibatalkan** — sewa dibatalkan Admin beserta alasannya (tidak dihitung)."
            )
        with st.expander("💳 Status pembayaran"):
            st.markdown(
                "**Lunas** — ada pembayaran aktif untuk periode tersebut.\n\n"
                "**Belum Dibayar** — belum dibayar dan belum melewati jatuh tempo.\n\n"
                "**Terlambat** — belum dibayar dan sudah melewati jatuh tempo.\n\n"
                "**⚪ Dibatalkan** — pernah dicatat lalu dibatalkan; tetap tampil di riwayat "
                "tetapi tidak dihitung sebagai penerimaan.\n\n"
                "Jatuh tempo adalah **tanggal 10** setiap bulan. Untuk periode pertama, jatuh "
                "tempo tidak boleh mendahului tanggal masuk sewa."
            )
        with st.expander("🔢 Format ID otomatis"):
            st.markdown(
                "| Entitas | Format | Contoh |\n|---|---|---|\n"
                "| Kamar | K + 3 digit | K001 |\n"
                "| Penghuni | P + 3 digit | P001 |\n"
                "| Sewa | S + 3 digit | S001 |\n"
                "| Pembayaran | BY + 3 digit | BY001 |\n"
            )
        with st.expander("🏠 Data kamar standar (25 kamar)"):
            st.markdown(
                "| Tipe | Nomor | Jumlah | Harga/bulan | Fasilitas |\n|---|---|---|---|---|\n"
                "| Tipe A | A01–A05 | 5 | Rp1.300.000 | AC, Wi-Fi, kamar mandi dalam |\n"
                "| Tipe B | B01–B10 | 10 | Rp950.000 | AC, Wi-Fi, kamar mandi luar |\n"
                "| Tipe C | C01–C10 | 10 | Rp700.000 | Kipas angin, Wi-Fi, kamar mandi luar |\n\n"
                "Total: **25 kamar**, dibuat otomatis saat database masih kosong."
            )
        with st.expander("🧮 Normalisasi basis data"):
            st.markdown(
                "**1NF** — setiap kolom berisi satu nilai dan setiap tabel punya primary key.\n\n"
                "**2NF** — primary key satu kolom, sehingga tidak ada ketergantungan parsial.\n\n"
                "**3NF** — data penghuni dan kamar tidak diduplikasi di sewa/pembayaran, "
                "kecuali `harga_bulanan` yang sengaja **disalin sebagai snapshot harga kontrak** "
                "agar riwayat tidak berubah ketika harga kamar berubah."
            )

    # ------------------------------------------------------------------
    # PENGGUNA
    # ------------------------------------------------------------------
    with tabs["👥 Pengguna"]:
        _render_users(user)

    # ------------------------------------------------------------------
    # TENTANG
    # ------------------------------------------------------------------
    with tabs["ℹ️ Tentang"]:
        ui.section("Tentang KOSPACE", "Sistem Administrasi Pengelolaan Kos")
        st.markdown(
            """
            <div class="ks-panel" style="margin-bottom:14px;">
              <div class="ks-panel-title" style="font-size:18px;">🏡 KOSPACE</div>
              <div class="ks-panel-sub" style="margin-bottom:10px;">Sistem administrasi kos · multi user 3 peran</div>
              <div style="font-size:13px;color:#475569;line-height:1.7;">
                KOSPACE membantu pemilik kos mengelola data kamar, identitas penghuni, masa sewa, dan
                pembayaran dalam satu sistem, dengan akses terpisah untuk <b>Owner</b>, <b>Admin</b>,
                dan <b>Penghuni</b>. Dibangun dengan <b>Python</b>, <b>Streamlit</b>, dan <b>SQLite</b>.
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        a, b = st.columns(2)
        with a:
            ui.panel(
                "Lingkup sistem",
                "Versi multi user 3 peran",
                """
                <ul style="font-size:12.5px;color:#475569;line-height:1.8;padding-left:18px;margin:0;">
                  <li>Dashboard berbeda per peran</li>
                  <li>Tiga peran: Owner, Admin, Penghuni</li>
                  <li>Pendaftaran akun Penghuni + verifikasi</li>
                  <li>Pengelolaan akun Admin & Penghuni oleh Admin</li>
                  <li>Ganti & reset password dengan aturan peran</li>
                  <li>Data kamar, penghuni, sewa, dan pembayaran</li>
                  <li>Pembayaran per periode + status otomatis</li>
                  <li>Kuitansi siap cetak & pembatalan beralasan</li>
                  <li>Log aktivitas beserta pelaku</li>
                </ul>
                """,
            )
        with b:
            ui.panel(
                "Batasan sistem",
                "Di luar lingkup versi ini",
                """
                <ul style="font-size:12.5px;color:#475569;line-height:1.8;padding-left:18px;margin:0;">
                  <li>Belum ada booking kamar mandiri</li>
                  <li>Belum ada pembayaran online</li>
                  <li>Belum ada deposit dan token listrik</li>
                  <li>Belum ada pengingat WhatsApp</li>
                  <li>Penghuni tidak dapat mengubah data kamar/sewa/pembayaran</li>
                </ul>
                <div style="font-size:11px;color:#94a3b8;margin-top:10px;">
                  Aplikasi dapat dijalankan lokal atau di Streamlit Community Cloud.
                </div>
                """,
            )

        st.write("")
        ui.section("Tim penyusun", "Kelompok 4 · Pemrograman Bisnis & Perancangan Sistem Administrasi")
        st.dataframe(
            [
                {"Nama": "Alya Nafisah", "NIM": "4.52.24.3.02"},
                {"Nama": "Marensya Aurellya", "NIM": "4.52.24.3.15"},
                {"Nama": "Permata Rayya A. A.", "NIM": "4.52.24.3.21"},
                {"Nama": "Shintia Nova P. A.", "NIM": "4.52.24.3.25"},
            ],
            hide_index=True,
            width="stretch",
        )
        st.caption(
            "Dosen pengampu: Dwi Budi Santoso, S.Kom., M.Kom. · "
            f"Versi aplikasi 1.2 · Database SQLite · {info['size_kb']} KB"
        )
