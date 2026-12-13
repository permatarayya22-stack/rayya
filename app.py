"""KOSPACE - Sistem Administrasi Pengelolaan Kos.

Jalankan dengan:  streamlit run app.py
"""

from __future__ import annotations

import base64
from pathlib import Path

import streamlit as st

_ASSETS = Path(__file__).resolve().parent / "assets"

st.set_page_config(
    page_title="KOSPACE · Administrasi Kos",
    page_icon=str(_ASSETS / "kospace-mark.png"),
    layout="wide",
    initial_sidebar_state="expanded",
)

_LOGO_B64 = base64.b64encode((_ASSETS / "kospace-logo.png").read_bytes()).decode("ascii")

from kospace import auth, db, logic, ui  # noqa: E402
from kospace.views import (  # noqa: E402
    dashboard,
    kamar,
    login,
    pembayaran,
    pengaturan,
    penghuni,
    portal,
    riwayat,
    sewa,
    verifikasi,
)

ICONS = {
    "Dashboard Owner": "📊",
    "Dashboard Admin": "🏠",
    "Dashboard Penghuni": "🏡",
    "Kamar": "🚪",
    "Penghuni": "👤",
    "Sewa": "📄",
    "Pembayaran": "💳",
    "Riwayat": "🕘",
    "Pengaturan": "⚙️",
    "Akun Pengguna": "👥",
    "Verifikasi Penghuni": "🛡️",
}

# ---------------------------------------------------------------------------
# Matriks navigasi per peran (lihat docs/02_rancangan_akses_dan_dasbor.md)
# ---------------------------------------------------------------------------
# Admin - pengelola operasional: SEMUA tindakan tulis ada di sini.
ADMIN_PAGES = {
    "Dashboard Admin": dashboard.render_admin,
    "Kamar": kamar.render,
    "Penghuni": penghuni.render,
    "Sewa": sewa.render,
    "Pembayaran": pembayaran.render,
    "Verifikasi Penghuni": verifikasi.render,
    "Akun Pengguna": pengaturan.render_akun_admin,
    "Riwayat": riwayat.render,
    "Pengaturan": pengaturan.render,
}

# Owner - MURNI BACA-SAJA: hanya dashboard keputusan bisnis + riwayat +
# pengaturan (ekspor CSV). Menu tulis sengaja tidak didaftarkan sama sekali,
# dan tetap ditolak ulang oleh pemeriksaan izin di sisi server.
OWNER_PAGES = {
    "Dashboard Owner": dashboard.render_owner,
    "Riwayat": riwayat.render,
    "Pengaturan": pengaturan.render,
}

# Penghuni - pengguna layanan: portal data dirinya sendiri.
PENGHUNI_PAGES = {"Dashboard Penghuni": portal.render}


def _pages_for(role: str | None) -> dict:
    role = auth.normalize_role(role)
    if role == auth.ROLE_OWNER:
        return dict(OWNER_PAGES)
    if role == auth.ROLE_ADMIN:
        return dict(ADMIN_PAGES)
    return dict(PENGHUNI_PAGES)


def _siapkan_navigasi(pages: dict) -> None:
    """Terapkan target navigasi sebelum widget radio dibuat."""
    target = st.session_state.pop("_nav_target", None)
    if target in pages:
        st.session_state["nav_radio"] = target
    if st.session_state.get("nav_radio") not in pages:
        st.session_state["nav_radio"] = next(iter(pages))


def _sidebar(pages: dict) -> str:
    with st.sidebar:
        st.markdown(
            f"""
            <div class="ks-brand">
              <div class="ks-brand-card">
                <img src="data:image/png;base64,{_LOGO_B64}" alt="KOSPACE" />
              </div>
              <div class="ks-brand-tag">Administrasi Kos</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        pilihan = st.radio(
            "Navigasi",
            list(pages),
            format_func=lambda p: f"{ICONS.get(p, '•')}   {p}",
            label_visibility="collapsed",
            key="nav_radio",
        )

        st.markdown("<hr style='margin:14px 0 12px;'>", unsafe_allow_html=True)

        if not auth.is_penghuni():
            tersedia = db.scalar(
                "SELECT COUNT(*) FROM kamar WHERE status = 'Tersedia'"
            ) or 0
            ditempati = db.scalar(
                "SELECT COUNT(*) FROM kamar WHERE status = 'Ditempati'"
            ) or 0
            sewa_aktif = db.scalar(
                "SELECT COUNT(*) FROM sewa WHERE status_sewa = 'Aktif' AND dibatalkan = 0"
            ) or 0
            pending = 0
            try:
                pending = auth.users.count_pending()
            except Exception:
                pending = 0
            baris_pending = (
                f'<div class="ks-side-row"><span>🛡️ Menunggu verifikasi</span><b>{pending}</b></div>'
                if pending
                else ""
            )
            # Owner diberi penanda tegas bahwa sesinya baca-saja.
            baris_mode = (
                '<div class="ks-side-mode">👁️ Mode baca-saja (read-only)</div>'
                if auth.is_owner()
                else ""
            )
            st.markdown(
                f"""
                <div class="ks-side-card">
                  <div class="ks-side-label">Ringkasan kos</div>
                  <div class="ks-side-row"><span>🟢 Tersedia</span><b>{tersedia}</b></div>
                  <div class="ks-side-row"><span>🔵 Ditempati</span><b>{ditempati}</b></div>
                  <div class="ks-side-row"><span>📄 Sewa aktif</span><b>{sewa_aktif}</b></div>
                  {baris_pending}
                  {baris_mode}
                </div>
                """,
                unsafe_allow_html=True,
            )

        user = auth.current_user() or {}
        peran = auth.role_label(user.get("role"))
        inisial = ui.esc((user.get("nama") or user.get("username") or "?")[:1].upper())
        st.markdown(
            f"""
            <div class="ks-owner">
              <div class="ks-owner-avatar">{inisial}</div>
              <div>
                <div class="ks-owner-name">{ui.esc(user.get('nama') or user.get('username', ''))}</div>
                <div class="ks-owner-role">{ui.esc(peran)} · {ui.esc(user.get('username', ''))}</div>
              </div>
            </div>
            <div style="font-size:10px;color:#5eead4;letter-spacing:.4px;padding:8px 2px 2px;">
              KOSPACE v1.2 · 3 peran · Streamlit
            </div>
            """,
            unsafe_allow_html=True,
        )

        with st.expander("🔑 Ganti sandi"):
            with st.form("form_ganti_sandi", clear_on_submit=True):
                lama = st.text_input("Password lama", type="password")
                baru = st.text_input(
                    "Password baru", type="password",
                    help=f"Minimal {auth.MIN_PASSWORD} karakter.",
                )
                ulang = st.text_input("Ulangi password baru", type="password")
                simpan = st.form_submit_button("Simpan password", width="stretch")
            if simpan:
                try:
                    auth.change_password(lama, baru, ulang)
                except auth.AuthError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("Gagal mengganti password. Silakan coba lagi.")
                else:
                    ui.flash("success", "Password berhasil diganti. Gunakan password baru saat masuk berikutnya.")
                    st.rerun()

        if st.button("Keluar", key="btn_logout", width="stretch"):
            auth.logout()
            st.rerun()

        st.markdown(
            f"<div style='font-size:10px;color:#6ee7b7;padding-top:10px;'>📅 {ui.esc(ui.today_label())}</div>",
            unsafe_allow_html=True,
        )
    return pilihan


def main() -> None:
    auth.bootstrap()
    logic.bootstrap()
    ui.inject_css()

    if not auth.is_logged_in():
        db.set_actor(None)
        login.render()
        return

    if auth.must_change_password():
        db.set_actor(None)
        login.render_ganti_wajib()
        return

    user = auth.current_user() or {}
    db.set_actor(user.get("username"))
    pages = _pages_for(user.get("role"))
    _siapkan_navigasi(pages)
    pilihan = _sidebar(pages)

    try:
        pages[pilihan]()
    except Exception as exc:  # tampilkan kesalahan dengan ramah
        st.error(
            "Terjadi kesalahan saat menampilkan halaman ini. "
            "Periksa pesan teknis di bawah, lalu muat ulang aplikasi."
        )
        with st.expander("Detail kesalahan", expanded=True):
            st.exception(exc)


if __name__ == "__main__":
    main()
else:
    # Streamlit menjalankan modul sebagai __main__, tetapi tetap aman bila diimpor.
    main()
