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


def _tahun_tersedia() -> list[int]:
    """Tahun yang masuk akal untuk filter periode.

    Menggabungkan tahun berjalan, tahun transaksi yang ada, dan tahun
    simulasi sehingga pengguna tidak menemukan daftar kosong pada
    instalasi baru.
    """
    hari_ini = date.today()
    kandidat = {hari_ini.year, hari_ini.year - 1, 2026}
    try:
        kandidat |= {int(p["periode_tahun"]) for p in db.list_pembayaran()}
        kandidat |= {logic.parse_date(s["tanggal_mulai"]).year for s in db.list_sewa()}
    except Exception:
        pass
    return sorted(kandidat, reverse=True)


def _periode_filter(key_prefix: str, ringkas: bool = True) -> tuple[int, int]:
    hari_ini = date.today()
    f1, f2, f3 = st.columns([1.1, 1, 2.9])
    with f1:
        pilih_bulan = st.selectbox(
            "Bulan periode", list(range(1, 13)),
            index=hari_ini.month - 1, format_func=logic.month_label,
            key=f"{key_prefix}_periode_bulan",
        )
    with f2:
        pilih_tahun = st.selectbox(
            "Tahun periode", _tahun_tersedia(), key=f"{key_prefix}_periode_tahun"
        )
    with f3:
        if ringkas:
            st.caption(
                "**KPI periode** (pendapatan, transaksi, sewa baru) mengikuti filter ini. "
                "**KPI kondisi kini** (okupansi, tagihan menunggak) selalu menampilkan "
                "keadaan hari ini dan tidak berubah saat filter diganti."
            )
    return pilih_bulan, pilih_tahun


def _delta_teks(nilai: float | None, satuan: str = "%") -> str:
    """Teks perbandingan yang jujur: tanpa angka karangan bila pembanding nol."""
    if nilai is None:
        return "Belum ada data pembanding"
    tanda = "▲" if nilai >= 0 else "▼"
    return f"{tanda} {abs(nilai):.1f}{satuan} vs periode pembanding"


# ---------------------------------------------------------------------------
# Dashboard Owner - baca-saja, berorientasi keputusan bisnis
# ---------------------------------------------------------------------------
def render_owner() -> None:
    user = auth.current_user() or {}
    ui.page_header(
        "📊", "Dashboard Keputusan Bisnis",
        "Ringkasan baca-saja untuk pemilik kos · tidak ada tindakan yang mengubah data",
    )
    ui.show_flash()

    pilih_bulan, pilih_tahun = _periode_filter("owner")
    m = logic.rekap_bisnis(pilih_bulan, pilih_tahun)

    if m["is_demo"]:
        st.info(
            "ℹ️ Aplikasi berisi **data simulasi fiktif** (Oktober–Desember 2026) agar "
            "dashboard langsung dapat dinilai. Kelola di menu **Pengaturan → Database**."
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
                {m['tersedia']} kamar siap dihuni. Anda masuk sebagai
                <b>Owner (baca-saja)</b> — seluruh angka di halaman ini dapat Anda
                unduh sebagai CSV untuk rapat keputusan.
              </div>
            </div>
            <div class="ks-hero-ring">
              <div class="ks-hero-pct">{okupansi:.0f}<span>%</span></div>
              <div class="ks-hero-ring-label">Tingkat hunian (kini)</div>
              <div class="ks-hero-bar"><div style="width:{max(2, okupansi):.1f}%"></div></div>
              <div style="font-size:11px;color:#a7f3d0;margin-top:6px;">{m['ditempati']} dari {m['total_kamar']} kamar</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # --- Aksi yang diizinkan untuk Owner: hanya baca & unduh ----------------
    aksi = st.columns([1, 1, 2])
    with aksi[0]:
        if st.button("🕘 Riwayat transaksi", width="stretch"):
            _open("Riwayat", tab="🧭 Linimasa")
    with aksi[1]:
        csv = pd.DataFrame(logic.rekap_csv_rows(m)).to_csv(index=False).encode("utf-8")
        st.download_button(
            "⬇️ Unduh rekap CSV",
            data=csv,
            file_name=f"kospace_rekap_{m['periode_tahun']}_{m['periode_bulan']:02d}.csv",
            mime="text/csv",
            width="stretch",
            help="Angka pada CSV berasal dari fungsi rekap yang sama dengan kartu KPI di atas.",
        )
    with aksi[2]:
        st.caption(
            "Owner tidak memiliki tombol tulis: menambah/mengubah data, memverifikasi akun, "
            "dan membatalkan transaksi adalah tugas **Admin**."
        )

    # --- KPI PERIODE -------------------------------------------------------
    st.write("")
    ui.section(
        f"Kinerja periode {m['periode_label']}",
        f"Dibandingkan dengan {m['pembanding_label']} (bulan penuh sebelumnya)",
    )
    p1, p2, p3 = st.columns(3)
    with p1:
        ui.stat_card(
            "Pendapatan diterima",
            ui.rupiah(m["pendapatan_periode"]),
            _delta_teks(m["pertumbuhan_pendapatan"]),
            "💰", "teal",
        )
    with p2:
        ui.stat_card(
            "Transaksi pembayaran",
            f"{m['transaksi_periode']} transaksi",
            f"Pembanding: {m['transaksi_pembanding']} transaksi",
            "🧾", "indigo",
        )
    with p3:
        ui.stat_card(
            "Sewa baru aktif",
            f"{m['sewa_baru_periode']} kontrak",
            _delta_teks(m["pertumbuhan_sewa"]),
            "📄", "amber",
        )

    # --- KPI KONDISI KINI --------------------------------------------------
    st.write("")
    ui.section(
        "Kondisi kos hari ini",
        "Tidak terpengaruh filter periode — menggambarkan keadaan saat halaman dibuka",
    )
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        ui.stat_card(
            "Okupansi", f"{m['okupansi']:.0f}%",
            f"{m['ditempati']} dari {m['total_kamar']} kamar terisi", "🏠", "indigo",
        )
    with k2:
        ui.stat_card(
            "Kamar tersedia", str(m["tersedia"]),
            "Siap dipasarkan", "✅", "green",
        )
    with k3:
        ui.stat_card(
            "Tagihan terlambat", str(m["tagihan_terlambat"]),
            ui.rupiah(m["nominal_terlambat"]), "⏰", "rose",
        )
    with k4:
        ui.stat_card(
            "Belum lunas (semua)", ui.rupiah(m["nominal_belum"]),
            f"{m['tagihan_belum']} periode berjalan", "🧮", "slate",
        )

    if m["pertumbuhan_pendapatan"] is None:
        st.warning(
            f"⚠️ Belum ada data pembanding untuk {m['pembanding_label']}, sehingga "
            "persentase pertumbuhan tidak ditampilkan. Pilih periode lain yang memiliki "
            "transaksi sebelumnya agar perbandingan setara tersedia."
        )

    # --- Grafik 2D & rincian ----------------------------------------------
    st.write("")
    g1, g2 = st.columns([1.3, 1])
    with g1:
        ui.section(
            "Tren pendapatan 6 bulan",
            "Sumbu dimulai dari nol agar tinggi batang sebanding secara jujur",
        )
        df = pd.DataFrame(m["revenue"])
        st.vega_lite_chart(
            df,
            {
                "mark": {"type": "bar", "cornerRadiusTopLeft": 4, "cornerRadiusTopRight": 4},
                "encoding": {
                    "x": {"field": "Bulan", "type": "nominal", "title": "Bulan",
                          "axis": {"labelAngle": 0}},
                    "y": {"field": "Pendapatan", "type": "quantitative",
                          "title": "Pendapatan (Rp)",
                          "scale": {"zero": True, "nice": True},
                          "axis": {"format": "~s"}},
                    "color": {
                        "condition": {
                            "test": f"datum.kunci === '{m['periode_tahun']}-{m['periode_bulan']:02d}'",
                            "value": "#0e7490",
                        },
                        "value": "#99f6e4",
                    },
                    "tooltip": [
                        {"field": "Bulan", "type": "nominal", "title": "Bulan"},
                        {"field": "Pendapatan", "type": "quantitative",
                         "title": "Pendapatan (Rp)", "format": ",.0f"},
                    ],
                },
            },
            height=290,
            width="stretch",
        )
        st.caption(
            "Batang berwarna gelap menandai periode yang sedang dianalisis. "
            "Angka diambil dari pembayaran aktif (yang dibatalkan tidak dihitung)."
        )
    with g2:
        ui.section("Okupansi per tipe", "Perbandingan kamar terisi dan tersedia")
        st.bar_chart(
            pd.DataFrame(m["breakdown"]),
            x="Tipe", y=["Ditempati", "Tersedia"], stack=True, height=290,
            color=["#0e7490", "#99f6e4"],
        )

    # --- Daftar prioritas tindak lanjut ------------------------------------
    st.write("")
    ui.section(
        "Prioritas tindak lanjut",
        "Diurutkan dari yang paling mendesak: tagihan terlambat lalu kamar kosong terlama",
    )
    if m["prioritas"]:
        st.dataframe(
            [
                {
                    "Prioritas": r["Prioritas"],
                    "Jenis": r["Jenis"],
                    "Objek": r["Objek"],
                    "Keterangan": r["Keterangan"],
                    "Nilai": ui.rupiah(r["Nilai"]),
                }
                for r in m["prioritas"][:12]
            ],
            hide_index=True, width="stretch", height=330,
        )
    else:
        ui.empty_state("🎉", "Tidak ada prioritas mendesak", "Semua kamar terisi dan tagihan lunas.")

    # --- Rincian per kamar (sumber yang sama dengan CSV) -------------------
    st.write("")
    ui.section(
        f"Rincian pendapatan per kamar · {m['periode_label']}",
        "Tabel ini memakai sumber data yang sama persis dengan berkas CSV",
    )
    st.dataframe(
        [
            {
                "Kamar": r["Kamar"],
                "Tipe": r["Tipe"],
                "Status": r["Status"],
                "Penghuni": r["Penghuni"],
                "Harga/bln": ui.rupiah(r["Harga Bulanan"]),
                "Pendapatan periode": ui.rupiah(r["Pendapatan Periode"]),
            }
            for r in m["rincian_kamar"]
        ],
        hide_index=True, width="stretch", height=320,
    )

    # --- Jejak pembatalan --------------------------------------------------
    st.write("")
    with st.expander("⚪ Jejak pembatalan transaksi (audit)"):
        st.caption(
            "Transaksi yang dibatalkan tidak dihapus. Barisnya tetap tersimpan beserta "
            "pembuat, pembatal, waktu, dan alasannya, sehingga angka laporan dapat diaudit."
        )
        b1, b2, b3 = st.columns(3)
        with b1:
            ui.stat_card("Pembayaran dibatalkan", str(m["jumlah_batal_bayar"]),
                         ui.rupiah(m["nominal_batal_bayar"]), "⚪", "slate")
        with b2:
            ui.stat_card("Sewa dibatalkan", str(m["jumlah_batal_sewa"]),
                         "Baris tetap tersimpan", "🚫", "slate")
        with b3:
            ui.stat_card("Akun menunggu verifikasi", str(m["menunggu_verifikasi"]),
                         "Ditangani Admin", "🛡️", "slate")

    # --- Empat pertanyaan wajib dashboard (U07) ----------------------------
    st.write("")
    with st.expander("📋 Jawaban empat pertanyaan uji dashboard (U07)", expanded=False):
        st.markdown(
            f"""
**1. Siapa pembaca dashboard ini dan keputusan bisnis apa yang diambil?**

Pembacanya **Owner** (pemilik kos). Keputusan yang diambil: menetapkan harga
sewa dan promosi kamar kosong, memutuskan penagihan atau pemberian keringanan
kepada penghuni menunggak, serta menilai apakah pendapatan bulan ini layak
dipertahankan atau perlu strategi baru.

**2. Apa rumus tiap KPI dan dari tabel mana sumbernya?**

| KPI | Rumus | Sumber |
|---|---|---|
| Pendapatan diterima (periode) | Σ `pembayaran.nominal` yang `dibatalkan = 0` dan `tanggal_bayar` di dalam periode | `pembayaran` |
| Transaksi pembayaran (periode) | COUNT pembayaran aktif di dalam periode | `pembayaran` |
| Sewa baru aktif (periode) | COUNT `sewa` yang `dibatalkan = 0` dan `tanggal_mulai` di dalam periode | `sewa` |
| Okupansi (kini) | `kamar.status = 'Ditempati'` ÷ total `kamar` × 100 | `kamar`, `sewa` |
| Tagihan terlambat (kini) | COUNT periode sewa dengan jatuh tempo terlewat dan belum ada pembayaran aktif | `sewa` + `pembayaran` |

**3. Kapan periodenya, KPI mana yang ikut periode, dan apa pembandingnya?**

Periode analisis: **{m['periode_label']}** ({ui.fmt_date(m['periode_awal'])} –
{ui.fmt_date(m['periode_akhir'])}). Pembanding setara: **{m['pembanding_label']}**
(bulan penuh sebelumnya). KPI yang ikut filter periode: pendapatan, transaksi,
dan sewa baru. KPI yang **tidak** ikut filter (kondisi kini): okupansi, kamar
tersedia, dan tagihan terlambat.

**4. Lalu apa — tindak lanjut dan cara memverifikasi hasilnya?**

Tindak lanjut: (a) Admin menagih {m['tagihan_terlambat']} tagihan terlambat
senilai {ui.rupiah(m['nominal_terlambat'])}; (b) memasarkan {m['tersedia']} kamar
kosong yang terdaftar pada tabel prioritas; (c) meninjau kembali harga tipe kamar
dengan okupansi terendah. Verifikasi: bandingkan angka kartu KPI pada halaman ini
dengan berkas CSV yang diunduh (keduanya berasal dari `logic.rekap_bisnis()` yang
sama), lalu periksa kolom `dibatalkan` pada `pembayaran` untuk memastikan tidak ada
transaksi batal yang ikut terhitung.
"""
        )

    st.write("")
    ui.section("Aktivitas terbaru", "Jejak perubahan data terakhir di sistem")
    _timeline(m["logs"])


# ---------------------------------------------------------------------------
# Dashboard Admin
# ---------------------------------------------------------------------------
def render_admin() -> None:
    user = auth.current_user() or {}
    ui.page_header("🏠", "Dashboard Admin", "Operasional kos harian · Anda pengelola data")
    ui.show_flash()

    pilih_bulan, pilih_tahun = _periode_filter("admin")
    m = logic.rekap_bisnis(pilih_bulan, pilih_tahun)
    pending = []
    try:
        pending = auth.pending_registrations()
    except Exception:
        pending = []

    if m["is_demo"]:
        st.info(
            "ℹ️ Aplikasi saat ini berisi **data simulasi** agar dashboard langsung terisi."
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
        ui.stat_card(
            f"Penerimaan {m['periode_label']}", ui.rupiah(m["pendapatan_periode"]),
            f"{m['transaksi_periode']} transaksi · {_delta_teks(m['pertumbuhan_pendapatan'])}",
            "💰", "amber",
        )
    with k5:
        ui.stat_card("Data sewa", str(m["sewa_aktif"] + m["sewa_selesai"]),
                     f"{m['sewa_aktif']} aktif · {m['sewa_selesai']} selesai", "📄", "indigo")
    with k6:
        ui.stat_card(
            "Tagihan terlambat", ui.rupiah(m["nominal_terlambat"]),
            f"{m['tagihan_terlambat']} periode perlu ditagih", "⏰", "rose",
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
                        f"{logic.payment_progress(s['id_sewa'])['lunas']}"
                        f"/{logic.payment_progress(s['id_sewa'])['total']} periode"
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
    ui.section("Prioritas tindak lanjut", "Tagihan terlambat dan kamar kosong terlama")
    if m["prioritas"]:
        st.dataframe(
            [
                {
                    "Prioritas": r["Prioritas"],
                    "Jenis": r["Jenis"],
                    "Objek": r["Objek"],
                    "Keterangan": r["Keterangan"],
                    "Nilai": ui.rupiah(r["Nilai"]),
                }
                for r in m["prioritas"][:10]
            ],
            hide_index=True, width="stretch", height=300,
        )
    else:
        ui.empty_state("🎉", "Tidak ada prioritas mendesak", "Semua kamar terisi dan tagihan lunas.")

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
