"""Portal mandiri untuk akun berperan penghuni."""

from __future__ import annotations

import streamlit as st

from .. import auth, db, logic, ui

_STATUS = {
    "Lunas": "🟢 Lunas",
    "Belum Dibayar": "🟡 Belum Dibayar",
    "Terlambat": "🔴 Terlambat",
}


def render() -> None:
    user = auth.current_user() or {}
    id_penghuni = user.get("penghuni_id")

    if not id_penghuni:
        ui.page_header("🏡", "Portal Penghuni", "Akun belum terhubung ke data penghuni")
        st.error("Akun ini belum dihubungkan ke data penghuni. Hubungi admin kos.")
        return

    orang = db.get_penghuni(id_penghuni)
    if orang is None:
        ui.page_header("🏡", "Portal Penghuni", "Data penghuni tidak ditemukan")
        st.error("Data penghuni untuk akun ini tidak ditemukan. Hubungi admin kos.")
        return

    fin = logic.tenant_financials(id_penghuni)
    tagihan = sorted(fin["tagihan"], key=lambda b: (b["tahun"], b["bulan"]))
    lunas = sum(1 for b in tagihan if b["status"] == "Lunas")
    sewa_aktif = [s for s in fin["sewa"] if s["status_sewa"] == "Aktif"]

    ui.page_header(
        "🏡",
        f"Halo, {orang['nama']}",
        "Kamar, kontrak sewa, dan tagihan Anda",
    )
    ui.show_flash()

    kamar = orang.get("kamar_aktif") or "—"
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        ui.stat_card("Kamar Anda", kamar, "Kamar yang sedang dihuni", "🚪", "teal")
    with c2:
        ui.stat_card("Sewa aktif", str(len(sewa_aktif)), "Kontrak yang sedang berjalan", "📄", "indigo")
    with c3:
        ui.stat_card(
            "Periode lunas",
            f"{lunas}/{len(tagihan)}",
            "Dibanding seluruh periode kontrak",
            "✅",
            "green",
        )
    with c4:
        ui.stat_card(
            "Belum dibayar",
            ui.rupiah(fin["belum_bayar"]),
            "Total tagihan yang belum lunas",
            "💳",
            "rose",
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
            hide_index=True,
            width="stretch",
        )
    else:
        ui.empty_state("📄", "Belum ada tagihan", "Tagihan muncul setelah kontrak sewa dibuat.")

    st.write("")
    left, right = st.columns(2)
    with left:
        ui.section("Riwayat pembayaran", "Pembayaran yang sudah tercatat")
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
                hide_index=True,
                width="stretch",
            )
        else:
            ui.empty_state("💳", "Belum ada pembayaran", "Pembayaran dicatat oleh pengelola.")

    with right:
        ui.section("Kontrak sewa", "Masa huni dan harga yang disepakati")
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
                hide_index=True,
                width="stretch",
            )
        else:
            ui.empty_state("🏠", "Belum ada kontrak", "Hubungi pengelola kos Anda.")

    st.caption(
        "Halaman ini hanya-menampilkan data milik akun Anda. Perubahan data dilakukan oleh "
        "pengelola atau admin kos."
    )
