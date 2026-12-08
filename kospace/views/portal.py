"""Portal / Dashboard Penghuni - hanya data milik akun yang sedang masuk."""

from __future__ import annotations

from datetime import date

import streamlit as st

from .. import auth, db, logic, ui

_STATUS = {
    "Lunas": "🟢 Lunas",
    "Belum Dibayar": "🟡 Belum Dibayar",
    "Terlambat": "🔴 Terlambat",
}


def _sewa_aktif(fin: dict) -> dict | None:
    aktif = [s for s in fin["sewa"] if s["status_sewa"] == "Aktif"]
    if aktif:
        return sorted(aktif, key=lambda s: s["tanggal_mulai"], reverse=True)[0]
    if fin["sewa"]:
        return sorted(fin["sewa"], key=lambda s: s["tanggal_mulai"], reverse=True)[0]
    return None


def _tanggal_lokal(value) -> str:
    if value in (None, ""):
        return "-"
    teks = ui.fmt_date(value)
    return teks


def render() -> None:
    user = auth.current_user() or {}
    id_penghuni = user.get("penghuni_id")
    nama_akun = ui.esc(user.get("nama") or user.get("username"))

    if not id_penghuni:
        ui.page_header("🏡", "Dashboard Penghuni", "Akun belum terhubung ke data penghuni")
        st.warning(
            "Akun Anda sudah aktif, tetapi belum dihubungkan ke data penghuni oleh "
            "Owner atau Admin. Hubungi pengelola kos untuk mencocokkan data Anda."
        )
        _profil_saya(user)
        return

    orang = db.get_penghuni(id_penghuni)
    if orang is None:
        ui.page_header("🏡", "Dashboard Penghuni", "Data penghuni tidak ditemukan")
        st.error("Data penghuni untuk akun ini tidak ditemukan. Hubungi Owner atau Admin.")
        return

    fin = logic.tenant_financials(id_penghuni)
    tagihan = sorted(fin["tagihan"], key=lambda b: (b["tahun"], b["bulan"]))
    lunas = sum(1 for b in tagihan if b["status"] == "Lunas")
    kontrak = _sewa_aktif(fin)
    kamar_info = db.get_kamar(kontrak["id_kamar"]) if kontrak else None

    ui.page_header(
        "🏡",
        f"Halo, {orang['nama']}",
        "Kamar, masa sewa, dan pembayaran Anda",
    )
    ui.show_flash()

    # --- Kartu ringkasan -------------------------------------------------
    harga = kontrak["harga_bulanan"] if kontrak else (kamar_info["harga_bulanan"] if kamar_info else 0)
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.stat_card("Nomor kamar", kamar_info["nomor_kamar"] if kamar_info else "—", "Kamar yang Anda tempati", "🚪", "teal")
    with c2:
        ui.stat_card("Tipe kamar", kamar_info["tipe"] if kamar_info else "—", ui.rupiah(harga) + " / bulan", "🏷️", "indigo")
    with c3:
        ui.stat_card(
            "Status sewa",
            kontrak["status_sewa"] if kontrak else "—",
            "Sampai " + ui.fmt_date(kontrak["tanggal_selesai"]) if kontrak else "Belum ada kontrak",
            "📄", "amber",
        )
    with c4:
        ui.stat_card(
            "Periode lunas", f"{lunas}/{len(tagihan)}",
            "Dibanding seluruh periode kontrak", "✅", "green",
        )

    st.write("")
    kiri, kanan = st.columns([1.1, 1])
    with kiri:
        ui.section("Informasi sewa", "Masa huni dan harga yang disepakati")
        if kontrak:
            ui.kv_grid(
                [
                    ("Nama penghuni", ui.esc(orang["nama"])),
                    ("Nomor kamar", ui.esc(kamar_info["nomor_kamar"] if kamar_info else "—")),
                    ("Tipe kamar", ui.esc(kamar_info["tipe"] if kamar_info else "—")),
                    ("Harga sewa bulanan", ui.rupiah(kontrak["harga_bulanan"])),
                    ("Tanggal mulai sewa", ui.fmt_date(kontrak["tanggal_mulai"])),
                    ("Tanggal selesai sewa", ui.fmt_date(kontrak["tanggal_selesai"])),
                    ("Durasi", f"{kontrak['durasi']} bulan"),
                    ("Status sewa", "🟢 Aktif" if kontrak["status_sewa"] == "Aktif" else "⚪ Selesai"),
                ],
                cols=2,
            )
            fasilitas = (kamar_info or {}).get("fasilitas")
            if fasilitas:
                st.caption(f"Fasilitas kamar: {fasilitas}")
        else:
            ui.empty_state("🏠", "Belum ada kontrak sewa", "Hubungi pengelola kos Anda.")

    with kanan:
        ui.section("Status pembayaran", "Tagihan yang belum lunas")
        belum = [b for b in tagihan if b["status"] != "Lunas"]
        terdekat = sorted(belum, key=lambda b: (b["tahun"], b["bulan"]))[:1]
        ui.stat_card(
            "Total belum dibayar", ui.rupiah(fin["belum_bayar"]),
            f"{len(belum)} periode belum lunas", "💳", "rose",
        )
        st.write("")
        if terdekat:
            b = terdekat[0]
            ui.stat_card(
                "Tagihan terdekat", ui.rupiah(b["nominal"]),
                f"{b['periode']} · jatuh tempo {ui.fmt_date(b['jatuh_tempo'])} · {b['status']}",
                "⏰", "amber",
            )
        else:
            ui.stat_card("Tagihan terdekat", "—", "Semua periode sudah lunas 🎉", "🎉", "green")
        st.caption(
            "Pembayaran dicatat oleh Owner atau Admin kos. Hubungi pengelola bila "
            "ada pembayaran yang belum tercatat."
        )

    st.write("")
    ui.section("Tagihan Anda", "Satu baris untuk setiap bulan masa sewa")
    if tagihan:
        st.dataframe(
            [
                {
                    "Periode": b["periode"],
                    "Jatuh tempo": ui.fmt_date(b["jatuh_tempo"]),
                    "Nominal": ui.rupiah(b["nominal"]),
                    "Status": _STATUS.get(b["status"], b["status"]),
                    "Dibayar pada": ui.fmt_date(b["tanggal_bayar"]) if b["tanggal_bayar"] else "—",
                }
                for b in tagihan
            ],
            hide_index=True, width="stretch",
        )
    else:
        ui.empty_state("📄", "Belum ada tagihan", "Tagihan muncul setelah kontrak sewa dibuat.")

    st.write("")
    left, right = st.columns(2)
    with left:
        ui.section("Riwayat pembayaran", "Pembayaran pribadi yang sudah tercatat")
        if fin["pembayaran"]:
            st.dataframe(
                [
                    {
                        "Tanggal": ui.fmt_date(p["tanggal_bayar"]),
                        "Periode": logic.period_label(p["periode_bulan"], p["periode_tahun"]),
                        "Nominal": ui.rupiah(p["nominal"]),
                        "Status": "⚪ Dibatalkan" if p["dibatalkan"] else "🟢 Lunas",
                    }
                    for p in fin["pembayaran"]
                ],
                hide_index=True, width="stretch",
            )
        else:
            ui.empty_state("💳", "Belum ada pembayaran", "Pembayaran dicatat oleh pengelola.")

    with right:
        ui.section("Kontrak sewa", "Seluruh riwayat masa huni Anda")
        if fin["sewa"]:
            st.dataframe(
                [
                    {
                        "Kamar": s["nomor_kamar"],
                        "Mulai": ui.fmt_date(s["tanggal_mulai"]),
                        "Selesai": ui.fmt_date(s["tanggal_selesai"]),
                        "Durasi": f"{s['durasi']} bln",
                        "Harga/bln": ui.rupiah(s["harga_bulanan"]),
                        "Status": "🟢 Aktif" if s["status_sewa"] == "Aktif" else "⚪ Selesai",
                    }
                    for s in fin["sewa"]
                ],
                hide_index=True, width="stretch",
            )
        else:
            ui.empty_state("🏠", "Belum ada kontrak", "Hubungi pengelola kos Anda.")

    st.write("")
    _profil_saya(user)

    st.caption(
        "Halaman ini hanya menampilkan data milik akun Anda. Data penghuni lain, "
        "data kamar, sewa, dan pembayaran tidak dapat diubah dari portal ini."
    )


def _profil_saya(user: dict) -> None:
    """Profil & password milik sendiri (semua peran boleh, isinya terbatas)."""
    with st.expander("👤 Profil & keamanan akun"):
        dengan_tab = st.columns(2)
        with dengan_tab[0]:
            st.markdown("**Informasi profil**")
            with st.form("form_profil_penghuni"):
                nama = st.text_input("Nama tampilan", value=user.get("nama") or "")
                telepon = st.text_input(
                    "Nomor telepon",
                    value=(auth.users.get_user(user.get("id")) or {}).get("telepon") or "",
                )
                st.caption(f"Username: `{user.get('username')}` (tidak dapat diubah sendiri)")
                simpan = st.form_submit_button("Simpan profil", width="stretch")
            if simpan:
                try:
                    auth.update_own_profile(nama, telepon)
                except auth.AuthError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("Gagal menyimpan profil. Coba lagi.")
                else:
                    ui.flash("success", "Profil diperbarui.")
                    st.rerun()

        with dengan_tab[1]:
            st.markdown("**Ganti password**")
            with st.form("form_sandi_penghuni", clear_on_submit=True):
                lama = st.text_input("Password lama", type="password")
                baru = st.text_input(
                    "Password baru", type="password",
                    help=f"Minimal {auth.MIN_PASSWORD} karakter.",
                )
                ulang = st.text_input("Ulangi password baru", type="password")
                ganti = st.form_submit_button("Ganti password", width="stretch")
            if ganti:
                try:
                    auth.change_password(lama, baru, ulang)
                except auth.AuthError as exc:
                    st.error(str(exc))
                except Exception:
                    st.error("Gagal mengganti password. Coba lagi.")
                else:
                    ui.flash("success", "Password berhasil diganti.")
                    st.rerun()
