"""Halaman Dashboard KOSPACE (Owner, Admin, dan Penghuni)."""

from datetime import date

import pandas as pd
import streamlit as st

from .. import auth, db, logic, ui

_STATUS_EMOJI = {
    "Lunas": "🟢 Lunas",
    "Belum Dibayar": "🟡 Belum Dibayar",
    "Terlambat": "🔴 Terlambat",
}


def _open(page: str, **state):
    ui.goto(page, **state)


def _periode_filter(key_prefix: str) -> tuple[int, int]:
    hari_ini = date.today()
    tahun_tersedia = sorted(
        {hari_ini.year} | {int(p["periode_tahun"]) for p in db.list_pembayaran()},
        reverse=True,
    )
    f1, f2, f3 = st.columns([1.1, 1, 2.9])
    with f1:
        pilih_bulan = st.selectbox(
            "Bulan periode", list(range(1, 13)),
            index=hari_ini.month - 1, format_func=logic.month_label,
            key=f"{key_prefix}_periode_bulan",
        )
    with f2:
        pilih_tahun = st.selectbox(
            "Tahun periode", tahun_tersedia, key=f"{key_prefix}_periode_tahun"
        )
    with f3:
        st.caption(
            "Indikator penerimaan dan grafik pendapatan mengikuti periode yang dipilih. "
            "Jumlah kamar, sewa, dan tunggakan selalu menampilkan kondisi terkini."
        )
    return pilih_bulan, pilih_tahun


# ---------------------------------------------------------------------------
# Dashboard Owner
# ---------------------------------------------------------------------------
def render_owner() -> None:
    user = auth.current_user() or {}
    ui.page_header("🏠", "Dashboard Owner", "Kendali penuh atas data kos dan akun pengguna")
    ui.show_flash()

    pilih_bulan, pilih_tahun = _periode_filter("owner")
    m = logic.dashboard_metrics(pilih_bulan, pilih_tahun)

    if m["is_demo"]:
        st.info(
            "ℹ️ Aplikasi saat ini berisi **data contoh** agar dashboard langsung terisi. "
            "Kelola atau hapus data contoh di menu **Pengaturan → Database**."
        )

    okupansi = m["okupansi"]
    st.markdown(
        f"""
        <div class="ks-hero">
          <div class="ks-hero-grid">
            <div>
              <div class="ks-hero-eyebrow">Selamat datang, {ui.esc(user.get('nama') or 'Owner')}</div>
              <div class="ks-hero-title">KOSPACE 🏡</div>
              <div class="ks-hero-sub">
                {m['total_kamar']} kamar · {m['sewa_aktif']} sewa aktif ·
                {m['tersedia']} kamar siap dihuni. Anda memiliki akses penuh: data kos,
                laporan keuangan, dan pengelolaan akun Admin.
              </div>
            </div>
            <div class="ks-hero-ring">
              <div class="ks-hero-pct">{okupansi:.0f}<span>%</span></div>
              <div class="ks-hero-ring-label">Tingkat hunian</div>
              <div class="ks-hero-bar"><div style="width:{max(2, okupansi):.1f}%"></div></div>
              <div style="font-size:11px;color:#a7f3d0;margin-top:6px;">{m['ditempati']} dari {m['total_kamar']} kamar</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    aksi = st.columns(4)
    with aksi[0]:
        if st.button("👥 Kelola Admin", width="stretch"):
            _open("Akun Admin")
    with aksi[1]:
        if st.button("🛡️ Verifikasi Penghuni", width="stretch"):
            _open("Verifikasi Penghuni")
    with aksi[2]:
        if st.button("💳 Catat pembayaran", width="stretch"):
            _open("Pembayaran", tab="➕ Catat pembayaran")
    with aksi[3]:
        if st.button("📊 Riwayat & laporan", width="stretch"):
            _open("Riwayat", tab="🧭 Linimasa")

    st.write("")

    k1, k2, k3 = st.columns(3)
    with k1:
        ui.stat_card("Total kamar", str(m["total_kamar"]), "3 tipe kamar · 25 unit", "🚪", "teal")
    with k2:
        ui.stat_card("Kamar terisi", str(m["ditempati"]), f"{m['okupansi']:.0f}% okupansi", "👥", "indigo")
    with k3:
        ui.stat_card("Kamar tersedia", str(m["tersedia"]), f"{m['sewa_aktif']} sewa aktif", "✅", "green")

    k4, k5, k6 = st.columns(3)
    with k4:
        ui.stat_card(
            "Total penghuni", str(m["total_penghuni"]),
            f"{m['penghuni_aktif']} sedang menempati kamar", "🧾", "amber",
        )
    with k5:
        ui.stat_card(
            f"Penerimaan {logic.month_label(pilih_bulan)} {pilih_tahun}",
            ui.rupiah(m["penerimaan_periode"]),
            f"{m['transaksi_periode']} transaksi tercatat", "💰", "teal",
        )
    with k6:
        ui.stat_card(
            "Tunggakan", ui.rupiah(m["tunggakan_nominal"]),
            f"{m['tunggakan_count']} tagihan terlambat", "⏰", "rose",
        )

    st.write("")
    ui.section("Ringkasan laporan keuangan", "Penerimaan, piutang, dan progres pembayaran")
    lk1, lk2, lk3, lk4 = st.columns(4)
    with lk1:
        ui.stat_card("Sudah diterima", ui.rupiah(m["total_diterima"]), "Seluruh pembayaran aktif", "✅", "green")
    with lk2:
        ui.stat_card("Belum lunas", ui.rupiah(m["belum_bayar_nominal"]), f"{m['belum_bayar_count']} periode belum lunas", "🧮", "amber")
    with lk3:
        ui.stat_card("Nilai kontrak", ui.rupiah(m["nilai_kontrak"]), "Total nilai seluruh sewa", "📄", "indigo")
    with lk4:
        ui.stat_card(
            "Menunggu verifikasi", str(m["pending_akun"]),
            "Pendaftaran akun Penghuni", "🛡️", "slate",
        )

    st.write("")
    c1, c2 = st.columns([1.15, 1])
    with c1:
        ui.section("Okupansi per tipe kamar", "Perbandingan kamar tersedia dan ditempati")
        st.bar_chart(
            pd.DataFrame(m["breakdown"]),
            x="Tipe", y=["Tersedia", "Ditempati"], stack=True, height=255,
            color=["#2dd4bf", "#0e7490"],
        )
    with c2:
        ui.section(
            "Pendapatan 6 bulan terakhir",
            f"Berdasarkan tanggal pembayaran, s.d. {logic.month_label(pilih_bulan)} {pilih_tahun}",
        )
        st.bar_chart(
            pd.DataFrame(m["revenue"]), x="Bulan", y="Pendapatan", height=255, color="#0e7490",
        )

    st.write("")
    left, right = st.columns([1.25, 1])
    with left:
        ui.section("Jatuh tempo & tunggakan", "Prioritas penagihan: terlambat lebih dahulu")
        if m["jatuh_tempo"]:
            st.dataframe(
                [
                    {
                        "Periode": b["periode"],
                        "Penghuni": b["nama"],
                        "Kamar": b["nomor_kamar"],
                        "Jatuh tempo": ui.fmt_date(b["jatuh_tempo"]),
                        "Nominal": ui.rupiah(b["nominal"]),
                        "Status": _STATUS_EMOJI.get(b["status"], b["status"]),
                    }
                    for b in m["jatuh_tempo"][:8]
                ],
                hide_index=True, width="stretch", height=330,
            )
        else:
            ui.empty_state("🎉", "Tidak ada tunggakan", "Semua tagihan sudah lunas.")

    with right:
        ui.section("Pembayaran terbaru", "Enam transaksi terakhir yang tercatat")
        if m["recent_payments"]:
            st.dataframe(
                [
                    {
                        "Tanggal": ui.fmt_date(p["tanggal_bayar"]),
                        "Penghuni": p["nama"],
                        "Kamar": p["nomor_kamar"],
                        "Periode": f"{logic.month_label(p['periode_bulan'])[:3]} {p['periode_tahun']}",
                        "Nominal": ui.rupiah(p["nominal"]),
                    }
                    for p in m["recent_payments"]
                ],
                hide_index=True, width="stretch", height=330,
            )
        else:
            ui.empty_state("💳", "Belum ada pembayaran", "Catat pembayaran pertama Anda.")

    st.write("")
    ui.section("Aktivitas terbaru", "Jejak perubahan data terakhir di sistem")
    _timeline(m["logs"])


# ---------------------------------------------------------------------------
# Dashboard Admin
# ---------------------------------------------------------------------------
def render_admin() -> None:
    user = auth.current_user() or {}
    ui.page_header("🏠", "Dashboard Admin", "Operasional kos harian")
    ui.show_flash()

    pilih_bulan, pilih_tahun = _periode_filter("admin")
    m = logic.dashboard_metrics(pilih_bulan, pilih_tahun)
    pending = m["pending_registrations"]

    if m["is_demo"]:
        st.info(
            "ℹ️ Aplikasi saat ini berisi **data contoh** agar dashboard langsung terisi."
        )

    st.markdown(
        f"""
        <div class="ks-hero">
          <div class="ks-hero-grid">
            <div>
              <div class="ks-hero-eyebrow">Selamat bertugas, {ui.esc(user.get('nama') or 'Admin')}</div>
              <div class="ks-hero-title">Operasional KOSPACE 🏡</div>
              <div class="ks-hero-sub">
                {m['total_kamar']} kamar · {m['ditempati']} terisi · {m['tersedia']} tersedia ·
                {m['sewa_aktif']} sewa aktif · {len(pending)} pendaftaran menunggu verifikasi.
              </div>
            </div>
            <div class="ks-hero-ring">
              <div class="ks-hero-pct">{m['okupansi']:.0f}<span>%</span></div>
              <div class="ks-hero-ring-label">Tingkat hunian</div>
              <div class="ks-hero-bar"><div style="width:{max(2, m['okupansi']):.1f}%"></div></div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    aksi = st.columns(4)
    with aksi[0]:
        if st.button("＋ Tambah penghuni", width="stretch"):
            _open("Penghuni", tab="➕ Tambah penghuni")
    with aksi[1]:
        if st.button("＋ Buat sewa", width="stretch"):
            _open("Sewa", tab="➕ Buat sewa")
    with aksi[2]:
        if st.button("💳 Catat pembayaran", width="stretch"):
            _open("Pembayaran", tab="➕ Catat pembayaran")
    with aksi[3]:
        if st.button("🛡️ Verifikasi akun", width="stretch"):
            _open("Verifikasi Penghuni")

    st.write("")
    k1, k2, k3 = st.columns(3)
    with k1:
        ui.stat_card("Total kamar", str(m["total_kamar"]), "3 tipe kamar · 25 unit", "🚪", "teal")
    with k2:
        ui.stat_card("Kamar terisi", str(m["ditempati"]), f"{m['okupansi']:.0f}% okupansi", "👥", "indigo")
    with k3:
        ui.stat_card("Kamar tersedia", str(m["tersedia"]), f"{m['sewa_aktif']} sewa aktif", "✅", "green")

    k4, k5, k6 = st.columns(3)
    with k4:
        ui.stat_card("Data penghuni", str(m["total_penghuni"]), f"{m['penghuni_aktif']} menempati kamar", "🧾", "amber")
    with k5:
        ui.stat_card("Data sewa", str(m["sewa_aktif"] + m["sewa_selesai"]), f"{m['sewa_aktif']} aktif · {m['sewa_selesai']} selesai", "📄", "indigo")
    with k6:
        ui.stat_card(
            "Status pembayaran", ui.rupiah(m["belum_bayar_nominal"]),
            f"{m['belum_bayar_count']} periode belum lunas", "💳", "rose",
        )

    st.write("")
    ui.section("Pendaftaran akun menunggu verifikasi", "Cocokkan dengan data penghuni sebelum menyetujui")
    if pending:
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
            hide_index=True, width="stretch",
        )
        if st.button("Buka halaman verifikasi", type="primary"):
            _open("Verifikasi Penghuni")
    else:
        ui.empty_state("🛡️", "Tidak ada pendaftaran baru", "Semua pendaftaran sudah diproses.")

    st.write("")
    left, right = st.columns([1.25, 1])
    with left:
        ui.section("Jatuh tempo & tunggakan", "Prioritas penagihan: terlambat lebih dahulu")
        if m["jatuh_tempo"]:
            st.dataframe(
                [
                    {
                        "Periode": b["periode"],
                        "Penghuni": b["nama"],
                        "Kamar": b["nomor_kamar"],
                        "Jatuh tempo": ui.fmt_date(b["jatuh_tempo"]),
                        "Nominal": ui.rupiah(b["nominal"]),
                        "Status": _STATUS_EMOJI.get(b["status"], b["status"]),
                    }
                    for b in m["jatuh_tempo"][:8]
                ],
                hide_index=True, width="stretch", height=320,
            )
        else:
            ui.empty_state("🎉", "Tidak ada tunggakan", "Semua tagihan sudah lunas.")

    with right:
        ui.section("Pembayaran terbaru", "Enam transaksi terakhir")
        if m["recent_payments"]:
            st.dataframe(
                [
                    {
                        "Tanggal": ui.fmt_date(p["tanggal_bayar"]),
                        "Penghuni": p["nama"],
                        "Kamar": p["nomor_kamar"],
                        "Nominal": ui.rupiah(p["nominal"]),
                    }
                    for p in m["recent_payments"]
                ],
                hide_index=True, width="stretch", height=320,
            )
        else:
            ui.empty_state("💳", "Belum ada pembayaran", "Catat pembayaran pertama.")

    st.write("")
    ui.section("Sewa aktif", "Progres pembayaran tiap sewa yang sedang berjalan")
    if m["active_rentals"]:
        st.dataframe(
            [
                {
                    "ID": s["id_sewa"],
                    "Penghuni": s["nama"],
                    "Kamar": s["nomor_kamar"],
                    "Mulai": ui.fmt_date(s["tanggal_mulai"]),
                    "Selesai": ui.fmt_date(s["tanggal_selesai"]),
                    "Harga/bln": ui.rupiah(s["harga_bulanan"]),
                    "Pembayaran": (
                        f"{m['progress'].get(s['id_sewa'], {}).get('lunas', 0)}"
                        f"/{m['progress'].get(s['id_sewa'], {}).get('total', 0)} periode"
                    ),
                    "Status": "🟢 Aktif",
                }
                for s in m["active_rentals"]
            ],
            hide_index=True, width="stretch",
        )
    else:
        ui.empty_state("🏠", "Belum ada sewa aktif", "Buat sewa dari menu Sewa.")

    st.write("")
    ui.section("Aktivitas terbaru", "Jejak perubahan data terakhir")
    _timeline(m["logs"])


def _timeline(logs: list[dict]) -> None:
    icons = {
        "Tambah": "➕", "Ubah": "✏️", "Hapus": "🗑️", "Batal": "⚪", "Bayar": "💳",
        "Selesai": "✅", "Sistem": "⚙️", "Verifikasi": "🛡️", "Ubah sandi": "🔑",
    }
    items = []
    for log in logs:
        oleh = f" · oleh {log['pengguna']}" if log.get("pengguna") else ""
        items.append(
            {
                "icon": icons.get(log["aksi"], "•"),
                "title": f"{log['aksi']} {log['entitas']}",
                "subtitle": (log["keterangan"] or "") + oleh,
                "time": ui.fmt_datetime(log["waktu"]),
            }
        )
    ui.timeline(items)


# Nama lama agar impor tetap kompatibel.
def render() -> None:
    if auth.is_owner():
        render_owner()
    else:
        render_admin()
