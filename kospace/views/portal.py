"""Portal / Dashboard Penghuni - hanya data milik akun yang sedang masuk.

Peran **Penghuni** adalah pengguna operasional/layanan: ia boleh mendaftar,
masuk/keluar, mengganti password sendiri, melihat portal sewa & tagihan
miliknya, **mencatat pengajuan pembayaran untuk sewanya sendiri**, dan
mencetak kuitansinya sendiri. Ia TIDAK boleh mengelola data induk (kamar,
penghuni), memverifikasi akun, membatalkan transaksi, melihat data penghuni
lain, atau mengunduh ekspor CSV bisnis.
"""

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
    aktif = [
        s for s in fin["sewa"]
        if s["status_sewa"] == "Aktif" and not s.get("dibatalkan")
    ]
    if aktif:
        return sorted(aktif, key=lambda s: s["tanggal_mulai"], reverse=True)[0]
    return None


def _tanggal_lokal(value) -> str:
    if value in (None, ""):
        return "-"
    teks = ui.fmt_date(value)
    return teks


def _periode_belum_bayar(fin: dict, kontrak: dict | None) -> list[dict]:
    """Periode dalam masa sewa yang belum punya pembayaran aktif."""
    if not kontrak:
        return []
    belum = [b for b in fin["tagihan"] if b["status"] != "Lunas"]
    urut = sorted(belum, key=lambda b: (b["tahun"], b["bulan"]))
    return urut


def render() -> None:
    user = auth.current_user() or {}
    id_penghuni = user.get("penghuni_id")
    nama_akun = ui.esc(user.get("nama") or user.get("username"))

    if not id_penghuni:
        ui.page_header("🏡", "Dashboard Penghuni", "Akun belum terhubung ke data penghuni")
        st.warning(
            "Akun Anda sudah aktif, tetapi belum dihubungkan ke data penghuni oleh "
            "Admin. Hubungi pengelola kos untuk mencocokkan data Anda."
        )
        _profil_saya(user)
        return

    orang = db.get_penghuni(id_penghuni)
    if orang is None:
        ui.page_header("🏡", "Dashboard Penghuni", "Data penghuni tidak ditemukan")
        st.error("Data penghuni untuk akun ini tidak ditemukan. Hubungi Admin.")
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
            "Anda dapat mencatat sendiri pembayaran yang sudah Anda transfer melalui "
            "formulir di bawah. Admin kos akan memverifikasi kelengkapannya."
        )

    st.write("")
    _form_pembayaran(kontrak, fin, nama_akun)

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
                        "Dicatat oleh": p.get("dibuat_oleh") or "—",
                        "Status": "⚪ Dibatalkan" if p["dibatalkan"] else "🟢 Lunas",
                    }
                    for p in fin["pembayaran"]
                ],
                hide_index=True, width="stretch",
            )
        else:
            ui.empty_state("💳", "Belum ada pembayaran", "Catat pembayaran pertama Anda di atas.")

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
                        "Status": (
                            "⚪ Dibatalkan" if s.get("dibatalkan")
                            else ("🟢 Aktif" if s["status_sewa"] == "Aktif" else "⚪ Selesai")
                        ),
                    }
                    for s in fin["sewa"]
                ],
                hide_index=True, width="stretch",
            )
        else:
            ui.empty_state("🏠", "Belum ada kontrak", "Hubungi pengelola kos Anda.")

    st.write("")
    _jejak_saya(fin, nama_akun)
    st.write("")
    _cetak_kuitansi(fin, nama_akun)

    st.write("")
    _profil_saya(user)

    st.caption(
        "Halaman ini hanya menampilkan data milik akun Anda. Data penghuni lain, "
        "data kamar, dan data sewa tidak dapat diubah dari portal ini. "
        "Pembatalan transaksi hanya dapat dilakukan oleh Admin."
    )


# ---------------------------------------------------------------------------
# Pengajuan pembayaran milik sendiri (Penghuni)
# ---------------------------------------------------------------------------
def _form_pembayaran(kontrak: dict | None, fin: dict, nama_akun: str) -> None:
    """Formulir Penghuni mencatat pengajuan pembayaran untuk sewanya sendiri.

    Server-side: `logic.create_pembayaran(..., oleh_penghuni=True)` memeriksa
    bahwa `id_penghuni` sewa sama dengan `penghuni_id` akun yang sedang masuk.
    """
    ui.section("Catat pembayaran saya", "Ajukan pembayaran untuk sewa Anda sendiri")
    if not kontrak:
        st.info(
            "Belum ada kontrak sewa aktif. Formulir pembayaran akan muncul setelah "
            "Admin membuatkan kontrak sewa untuk Anda."
        )
        return

    periode_belum = _periode_belum_bayar(fin, kontrak)
    if not periode_belum:
        st.success("Semua periode pada kontrak Anda sudah lunas. Tidak ada yang perlu dibayar.")
        return

    label_opsi = [
        f"{b['periode']} · {ui.rupiah(b['nominal'])} · {b['status']}"
        for b in periode_belum
    ]
    with st.expander("➕ Catat pembayaran (periode belum lunas)", expanded=False):
        with st.form("form_bayar_penghuni", clear_on_submit=False):
            pilih = st.selectbox("Periode yang dibayar", label_opsi, index=0)
            nominal = st.number_input(
                "Nominal transfer (Rp)",
                min_value=0,
                value=int(kontrak["harga_bulanan"]),
                step=50_000,
                help="Nominal harus sama dengan harga sewa bulanan pada kontrak (B08).",
            )
            tanggal = st.date_input(
                "Tanggal pembayaran",
                value=date.today(),
                max_value=date.today(),
                help="Tidak boleh melebihi tanggal hari ini.",
            )
            st.caption(
                f"Pembayaran dicatat atas nama **{nama_akun}** untuk sewa "
                f"`{kontrak['id_sewa']}`. Setelah disimpan, Admin dapat memverifikasi "
                f"dan Anda dapat mencetak kuitansinya."
            )
            kirim = st.form_submit_button("Simpan pembayaran", width="stretch")

        if kirim:
            baris = periode_belum[label_opsi.index(pilih)]
            try:
                baru = logic.create_pembayaran(
                    kontrak["id_sewa"],
                    baris["bulan"],
                    baris["tahun"],
                    tanggal,
                    nominal,
                    oleh_penghuni=True,
                )
            except auth.AuthorizationError as exc:
                st.error(f"Ditolak oleh server: {exc}")
            except logic.BusinessError as exc:
                st.error(str(exc))
            except Exception:
                st.error("Gagal mencatat pembayaran. Coba lagi atau hubungi Admin.")
            else:
                ui.flash("success", f"Pembayaran {baru} untuk {baris['periode']} berhasil dicatat.")
                st.rerun()


# ---------------------------------------------------------------------------
# Jejak audit transaksi milik sendiri
# ---------------------------------------------------------------------------
def _jejak_saya(fin: dict, nama_akun: str) -> None:
    """Tampilkan pembuat, pembatal, waktu, dan alasan pembatalan transaksi sendiri."""
    dibatalkan_bayar = [p for p in fin["pembayaran"] if p.get("dibatalkan")]
    dibatalkan_sewa = [s for s in fin["sewa"] if s.get("dibatalkan")]
    if not dibatalkan_bayar and not dibatalkan_sewa:
        return

    with st.expander("⚪ Jejak pembatalan transaksi saya (audit)"):
        st.caption(
            "Transaksi tidak pernah dihapus. Bila Admin membatalkan sebuah transaksi, "
            "baris aslinya tetap tersimpan beserta pembuat, pembatal, waktu, dan alasannya."
        )
        baris = []
        for p in dibatalkan_bayar:
            baris.append(
                {
                    "Jenis": "Pembayaran",
                    "ID": p["id_pembayaran"],
                    "Periode": logic.period_label(p["periode_bulan"], p["periode_tahun"]),
                    "Nominal": ui.rupiah(p["nominal"]),
                    "Dibuat oleh": p.get("dibuat_oleh") or "—",
                    "Dibatalkan oleh": p.get("dibatalkan_oleh") or "—",
                    "Waktu pembatalan": ui.fmt_datetime(p.get("dibatalkan_pada")),
                    "Alasan": p.get("alasan_batal") or "—",
                }
            )
        for s in dibatalkan_sewa:
            baris.append(
                {
                    "Jenis": "Sewa",
                    "ID": s["id_sewa"],
                    "Periode": f"{ui.fmt_date(s['tanggal_mulai'])} – {ui.fmt_date(s['tanggal_selesai'])}",
                    "Nominal": ui.rupiah(int(s["harga_bulanan"]) * int(s["durasi"])),
                    "Dibuat oleh": s.get("dibuat_oleh") or "—",
                    "Dibatalkan oleh": s.get("dibatalkan_oleh") or "—",
                    "Waktu pembatalan": ui.fmt_datetime(s.get("dibatalkan_pada")),
                    "Alasan": s.get("alasan_batal") or "—",
                }
            )
        st.dataframe(baris, hide_index=True, width="stretch")


# ---------------------------------------------------------------------------
# Cetak kuitansi sendiri
# ---------------------------------------------------------------------------
def _cetak_kuitansi(fin: dict, nama_akun: str) -> None:
    aktif = [p for p in fin["pembayaran"] if not p.get("dibatalkan")]
    if not aktif:
        return
    with st.expander("🧾 Cetak kuitansi pembayaran saya"):
        opsi = {
            f"{p['id_pembayaran']} · {logic.period_label(p['periode_bulan'], p['periode_tahun'])} · "
            f"{ui.rupiah(p['nominal'])}": p
            for p in sorted(aktif, key=lambda x: x["tanggal_bayar"], reverse=True)
        }
        pilih = st.selectbox("Pilih pembayaran", list(opsi.keys()), key="kuitansi_pilih_penghuni")
        if pilih:
            ui.kuitansi(opsi[pilih], dicetak_oleh=nama_akun, key=f"ph-{opsi[pilih]['id_pembayaran']}")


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
