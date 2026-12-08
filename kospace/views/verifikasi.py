"""Verifikasi pendaftaran akun Penghuni (Owner & Admin)."""

from __future__ import annotations

import streamlit as st

from .. import auth, db, logic, ui


def _label_penghuni(rows: list[dict]) -> dict[str, str]:
    """Map label -> id_penghuni, memakai data penghuni yang SUDAH ada."""
    hasil: dict[str, str] = {}
    for p in rows:
        kamar = p.get("kamar_aktif") or "tanpa kamar aktif"
        hasil[f"{p['nama']} · {kamar} · {p['id_penghuni']}"] = p["id_penghuni"]
    return hasil


def _sudah_tertaut() -> set[str]:
    """ID penghuni yang sudah punya akun aktif (tidak boleh dipakai dua kali)."""
    try:
        rows = auth.users.list_users()
    except Exception:
        return set()
    return {
        str(r["penghuni_id"])
        for r in rows
        if r.get("penghuni_id") and str(r.get("status_akun")) == auth.STATUS_AKTIF
    }


def render() -> None:
    auth.require_accounts("Halaman verifikasi")
    ui.page_header(
        "🛡️",
        "Verifikasi Penghuni",
        "Setujui pendaftaran akun dan cocokkan dengan data penghuni yang sudah ada",
    )
    ui.show_flash()

    st.info(
        "Pendaftaran akun **tidak otomatis** menjadikan seseorang penghuni aktif. "
        "Cocokkan pendaftar dengan data **Penghuni** yang sudah tersimpan, lalu hubungkan. "
        "Jangan membuat data penghuni baru bila orang tersebut sudah terdaftar."
    )

    try:
        pending = auth.pending_registrations()
    except Exception:
        st.error("Tidak bisa memuat daftar pendaftaran. Periksa koneksi database.")
        return

    if not pending:
        ui.empty_state(
            "🛡️", "Tidak ada pendaftaran baru",
            "Pendaftaran dari halaman Daftar akan muncul di sini.",
        )
        return

    st.caption(f"{len(pending)} pendaftaran menunggu verifikasi.")
    st.dataframe(
        [
            {
                "Nama": r.get("nama") or "—",
                "Username": r["username"],
                "Telepon": r.get("telepon") or "—",
                "Didaftarkan": ui.fmt_datetime(r.get("created_at")),
                "Status": "🟡 Menunggu Verifikasi",
            }
            for r in pending
        ],
        hide_index=True,
        width="stretch",
    )

    st.write("")
    ui.section("Proses pendaftaran", "Setujui atau tolak satu per satu")

    daftar_penghuni = db.list_penghuni()
    peta = _label_penghuni(daftar_penghuni)
    terpakai = _sudah_tertaut()
    label_akun = {
        f"{r.get('nama') or r['username']} · @{r['username']}": r for r in pending
    }
    pilihan = st.selectbox("Pilih pendaftar", list(label_akun), key="verif_target")
    akun = label_akun[pilihan]

    kiri, kanan = st.columns(2)
    with kiri:
        with st.container(border=True):
            st.markdown("**✅ Setujui & hubungkan**")
            st.caption(
                f"Pendaftar: **{akun.get('nama') or '—'}** · `{akun['username']}` · "
                f"{akun.get('telepon') or 'tanpa telepon'}"
            )
            if not peta:
                st.warning(
                    "Belum ada data penghuni. Tambahkan dulu lewat menu **Penghuni**, "
                    "lalu kembali ke halaman ini."
                )
            else:
                opsi = list(peta)
                # Prioritaskan data penghuni yang namanya mirip pendaftar.
                nama_daftar = (akun.get("nama") or "").lower().strip()
                cocok = [k for k in opsi if nama_daftar and nama_daftar in k.lower()]
                if cocok:
                    opsi = cocok + [k for k in opsi if k not in cocok]
                label_pen = st.selectbox("Hubungkan ke data penghuni", opsi, key="verif_penghuni")
                id_pen = peta[label_pen]
                if id_pen in terpakai:
                    st.warning(
                        "Data penghuni ini sudah terhubung ke akun lain yang aktif. "
                        "Pilih data lain atau tolak pendaftaran ini."
                    )
                if st.button(
                    "Setujui pendaftaran", type="primary",
                    disabled=id_pen in terpakai, key="btn_setujui",
                ):
                    try:
                        auth.approve_registration(akun["id"], id_pen)
                    except auth.AuthError as exc:
                        st.error(str(exc))
                    except Exception:
                        st.error("Gagal menyetujui pendaftaran. Coba lagi.")
                    else:
                        ui.flash(
                            "success",
                            f"Pendaftaran {akun['username']} disetujui dan terhubung ke "
                            f"{label_pen.split(' · ')[0]}.",
                        )
                        st.rerun()

    with kanan:
        with st.container(border=True):
            st.markdown("**⛔ Tolak pendaftaran**")
            st.caption("Gunakan bila pendaftar tidak sesuai dengan data kos.")
            alasan = st.text_input("Alasan penolakan (opsional)", key="verif_alasan")
            if st.button("Tolak pendaftaran", key="btn_tolak"):
                try:
                    auth.reject_registration(akun["id"], alasan)
                except auth.AuthError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("Gagal menolak pendaftaran. Coba lagi.")
                else:
                    ui.flash("success", f"Pendaftaran {akun['username']} ditolak.")
                    st.rerun()

    st.write("")
    with st.expander("➕ Data penghuni belum ada? Tambahkan dulu"):
        st.caption(
            "Bila orang tersebut memang belum terdaftar sebagai penghuni, tambahkan lewat "
            "menu **👤 Penghuni → ➕ Tambah penghuni** (Owner/Admin). Setelah tersimpan, "
            "kembali ke halaman ini untuk menghubungkan akun."
        )
        if st.button("Buka menu Penghuni", key="btn_ke_penghuni"):
            ui.goto("Penghuni", tab="➕ Tambah penghuni")
