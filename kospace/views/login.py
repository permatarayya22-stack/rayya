"""Halaman masuk, pendaftaran Penghuni, dan status pendaftaran KOSPACE."""

from __future__ import annotations

import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st

from .. import auth, ui

_ASSETS = Path(__file__).resolve().parents[2] / "assets"

_MASUK = "🔑 Masuk"
_DAFTAR = "📝 Daftar"
_STATUS = "🔎 Cek Status"

_LABELS = [_MASUK, _DAFTAR, _STATUS]


@lru_cache(maxsize=1)
def _logo_b64() -> str:
    return base64.b64encode((_ASSETS / "kospace-logo.png").read_bytes()).decode("ascii")


# ---------------------------------------------------------------------------
# Masuk
# ---------------------------------------------------------------------------
def _render_masuk() -> None:
    if "_prefill_username" in st.session_state:
        st.session_state["login_username"] = st.session_state.pop("_prefill_username")

    with st.form("form_login", clear_on_submit=True):
        username = st.text_input(
            "Username", placeholder="mis. owner.rayya / admin.aurel", key="login_username"
        )
        password = st.text_input("Password", type="password", key="login_password")
        masuk = st.form_submit_button("Masuk", type="primary", width="stretch")

    if masuk:
        try:
            user = auth.authenticate(username, password)
        except auth.AuthError as exc:
            st.error(str(exc))
        except Exception:
            st.error("Gagal masuk karena masalah koneksi database. Coba lagi.")
        else:
            auth.start_session(user)
            st.rerun()

    st.caption(
        "Satu halaman masuk untuk tiga peran: **Owner**, **Admin**, dan **Penghuni**. "
        "Setelah masuk, Anda diarahkan ke dashboard sesuai peran."
    )


# ---------------------------------------------------------------------------
# Daftar (hanya Penghuni)
# ---------------------------------------------------------------------------
def _render_daftar() -> None:
    st.caption(
        "Pendaftaran hanya untuk akun **Penghuni**. Akun baru berstatus "
        "**Menunggu Verifikasi** dan baru bisa dipakai masuk setelah disetujui "
        "Owner atau Admin. Pendaftaran akun tidak otomatis menjadikan Anda "
        "penghuni aktif kos."
    )

    with st.form("form_daftar", clear_on_submit=False):
        nama = st.text_input("Nama lengkap", placeholder="Nama sesuai data kos")
        telepon = st.text_input("Nomor telepon", placeholder="08xxxxxxxxxx")
        username = st.text_input(
            "Username", placeholder="mis. raya.penghuni",
            help="3-50 karakter: huruf, angka, titik, garis bawah, atau strip. Titik diperbolehkan.",
        )
        password = st.text_input(
            "Password", type="password",
            help=f"Minimal {auth.MIN_PASSWORD} karakter.",
        )
        confirm = st.text_input("Konfirmasi password", type="password")
        daftar = st.form_submit_button("Daftar", type="primary", width="stretch")

    if daftar:
        try:
            row = auth.register(nama, telepon, username, password, confirm)
        except auth.AuthError as exc:
            st.error(str(exc))
        except Exception:
            st.error("Pendaftaran gagal karena masalah koneksi database. Coba lagi.")
        else:
            st.session_state["reg_username"] = row["username"]
            ui.flash(
                "success",
                f"Pendaftaran akun {row['username']} berhasil. Status: **Menunggu Verifikasi**. "
                "Akun dapat dipakai setelah Owner atau Admin menyetujui pendaftaran Anda.",
            )
            st.session_state["_tab_target_Masuk"] = _STATUS
            st.rerun()

    st.caption(
        "Role akun otomatis **Penghuni** — tidak perlu memilih peran. "
        "Setelah disetujui, pastikan nama dan nomor telepon Anda cocok dengan "
        "data penghuni yang tersimpan di kos."
    )


# ---------------------------------------------------------------------------
# Cek status pendaftaran
# ---------------------------------------------------------------------------
def _render_status() -> None:
    st.caption(
        "Masukkan username yang Anda daftarkan untuk melihat status pendaftaran."
    )
    with st.form("form_status", clear_on_submit=False):
        username = st.text_input(
            "Username", value=st.session_state.get("reg_username", ""), key="status_username"
        )
        cek = st.form_submit_button("Cek status", type="primary", width="stretch")

    if cek:
        try:
            row = auth.check_registration_status(username)
        except Exception:
            st.error("Gagal memeriksa status karena masalah koneksi database.")
            return
        if row is None:
            st.warning("Username tersebut belum terdaftar. Periksa ejaannya kembali.")
            return
        status = str(row.get("status_akun") or "")
        label = auth.role_label(row.get("role"))
        if status == auth.STATUS_MENUNGGU:
            st.info(
                f"Akun **{row['username']}** ({label}) sedang **Menunggu Verifikasi**. "
                "Owner atau Admin akan memeriksa dan mencocokkan data Anda. "
                "Anda belum dapat masuk ke dashboard."
            )
        elif status == auth.STATUS_AKTIF:
            st.success(
                f"Akun **{row['username']}** ({label}) sudah **Aktif**. "
                "Silakan masuk di tab 🔑 Masuk."
            )
            st.session_state["_prefill_username"] = row["username"]
        elif status == auth.STATUS_DITOLAK:
            st.error(
                f"Pendaftaran akun **{row['username']}** **ditolak**. "
                "Hubungi pengelola kos untuk informasi lebih lanjut."
            )
        else:
            st.warning(
                f"Akun **{row['username']}** berstatus **{status}**. "
                "Hubungi Owner atau Admin kos."
            )


# ---------------------------------------------------------------------------
# Wajib ganti password (setelah login pertama / password sementara)
# ---------------------------------------------------------------------------
def render_ganti_wajib() -> None:
    user = auth.current_user() or {}
    _, tengah, _ = st.columns([1, 1.15, 1])
    with tengah:
        st.markdown(
            f"""
            <div class="ks-login-brand">
              <img src="data:image/png;base64,{_logo_b64()}" alt="KOSPACE" />
            </div>
            <div class="ks-login-title">Ganti password</div>
            <div class="ks-login-sub">
              Halo {ui.esc(user.get('nama'))} · {ui.esc(auth.role_label(user.get('role')))}
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.warning(
            "Untuk keamanan, Anda **wajib mengganti password awal** sebelum masuk "
            "ke dashboard. Password baru minimal "
            f"{auth.MIN_PASSWORD} karakter dan berbeda dari password awal."
        )
        with st.form("form_ganti_wajib", clear_on_submit=True):
            baru = st.text_input(
                "Password baru", type="password",
                help=f"Minimal {auth.MIN_PASSWORD} karakter.",
            )
            ulang = st.text_input("Ulangi password baru", type="password")
            simpan = st.form_submit_button("Simpan & lanjutkan", type="primary", width="stretch")

        if simpan:
            try:
                auth.change_password(None, baru, ulang, wajib=True)
            except auth.AuthError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Gagal mengganti password. Coba lagi.")
            else:
                ui.flash("success", "Password berhasil diganti. Selamat datang di KOSPACE.")
                st.rerun()

        if st.button("Keluar", key="btn_keluar_wajib", width="stretch"):
            auth.logout()
            st.rerun()


# ---------------------------------------------------------------------------
# Halaman utama
# ---------------------------------------------------------------------------
def render() -> None:
    _, tengah, _ = st.columns([1, 1.15, 1])

    with tengah:
        st.markdown(
            f"""
            <div class="ks-login-brand">
              <img src="data:image/png;base64,{_logo_b64()}" alt="KOSPACE" />
            </div>
            <div class="ks-login-title">Masuk ke KOSPACE</div>
            <div class="ks-login-sub">Administrasi Kos · Owner, Admin, dan Penghuni</div>
            """,
            unsafe_allow_html=True,
        )

        error = auth.config_error()
        if error:
            st.error(error)
            st.caption(
                "Isi DATABASE_URL dengan connection string Session Pooler Supabase, "
                "lalu muat ulang halaman."
            )
            return

        try:
            jumlah = auth.user_count()
        except Exception:
            st.error("Tidak bisa terhubung ke database pengguna.")
            st.caption("Periksa DATABASE_URL di Secrets, lalu muat ulang halaman.")
            return

        if jumlah == 0:
            st.info(
                "Akun awal Owner & Admin dibuat otomatis saat aplikasi pertama kali "
                "dijalankan. Muat ulang halaman bila belum tersedia."
            )

        ui.show_flash()
        tabs = dict(zip(_LABELS, ui.tabbed("Masuk", _LABELS)))
        with tabs[_MASUK]:
            _render_masuk()
        with tabs[_DAFTAR]:
            _render_daftar()
        with tabs[_STATUS]:
            _render_status()

        st.markdown(
            '<div class="ks-login-footer">KOSPACE v1.2 · Tiga peran: Owner, Admin, Penghuni</div>',
            unsafe_allow_html=True,
        )
