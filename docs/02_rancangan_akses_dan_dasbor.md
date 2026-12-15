# 02 · Rancangan Akses dan Dasbor

Dokumen ini menjelaskan **matriks hak akses tiga peran**, **mekanisme
penolakan di sisi server**, dan **rancangan Dasbor Keputusan Bisnis** beserta
jawaban lengkap atas empat pertanyaan uji dashboard.

---

## 1. Prinsip Perancangan

Aplikasi ini melayani tiga orang dengan kebutuhan yang berbeda tajam:

| Peran | Posisi dalam bisnis | Kebutuhan utama |
|---|---|---|
| **Owner** | Pemilik kos, pengambil keputusan | Melihat angka & tren untuk memutuskan harga, ekspansi, dan penagihan — **tanpa** menyentuh data operasional |
| **Admin** | Pengelola operasional harian | Mencatat kamar, penghuni, kontrak, pembayaran; mengoreksi kesalahan; memverifikasi pendaftar |
| **Penghuni** | Penyewa kamar | Melihat tagihannya sendiri, mencatat pembayaran yang sudah ia transfer, mencetak kuitansi |

**Keputusan desain kunci:** hak menulis yang dulu dipegang Owner
(`pengelola` pada versi UTS) **dipindahkan seluruhnya ke Admin**. Owner menjadi
**baca-saja (read-only)**. Alasannya: pemisahan tugas (*segregation of duties*) —
orang yang menilai kinerja bisnis tidak boleh sekaligus menjadi orang yang
mengubah angka yang dinilai. Bila Owner ingin mengoreksi angka, ia meminta
Admin melakukannya, sehingga selalu ada jejak audit pihak kedua.

### Ringkasan per peran (versi ringkas)

| Peran | Ringkasan hak akses |
|---|---|
| **Penghuni** | **Akses operasional mandiri.** Melihat daftar kamar, mengajukan sewa, mencatat pembayaran untuk sewanya sendiri, mengunduh kuitansi miliknya sendiri, dan mengganti sandi sendiri. Tidak menyentuh data penghuni lain. |
| **Admin** | **Akses penuh operasional.** Mengelola master kamar & penghuni, mencatat dan membatalkan transaksi (*soft-cancel* + alasan), memverifikasi pendaftaran, mengelola akun pengguna, serta pemeliharaan database. |
| **Owner** | **Murni baca-saja (*read-only*) untuk data bisnis.** Membuka Dasbor Keputusan Bisnis & mengunduh CSV, melihat Riwayat Log Audit secara baca-saja, dan membuka Pengaturan hanya untuk Ganti Sandi Sendiri. **Tidak mewarisi izin Admin apa pun.** |

---

## 2. Matriks Hak Akses Lengkap

Legenda: ✅ = diizinkan · ❌ = ditolak server · 👁️ = hanya baca

| # | Aksi | Owner | Admin | Penghuni | Alasan bisnis |
|---|---|:---:|:---:|:---:|---|
| 1 | Login / logout | ✅ | ✅ | ✅ | Semua peran butuh akses |
| 2 | Ganti password sendiri | ✅ | ✅ | ✅ | Keamanan akun pribadi |
| 3 | Ubah profil sendiri (nama, telepon) | ✅ | ✅ | ✅ | Data kontak pribadi |
| 4 | Lihat Dashboard Keputusan Bisnis | ✅ | — | — | Dasbor ini dirancang untuk pengambil keputusan |
| 5 | Lihat Dashboard Operasional | — | ✅ | — | Admin butuh ringkasan kerja harian |
| 6 | Lihat portal sewa & tagihan sendiri | — | — | ✅ | Penghuni hanya berhak atas datanya sendiri |
| 7 | **Catat pembayaran untuk sewa sendiri** | ❌ | ✅ | ✅ | Penghuni mencatat transfer yang ia lakukan; Admin mencatat semua |
| 8 | Lihat seluruh data kamar | 👁️ | ✅ | ❌ | Data induk bersifat internal |
| 9 | Tambah / ubah / hapus kamar | ❌ | ✅ | ❌ | Operasional murni |
| 10 | Lihat seluruh data penghuni | 👁️ | ✅ | ❌ | Privasi penghuni lain |
| 11 | Tambah / ubah / hapus penghuni | ❌ | ✅ | ❌ | Operasional murni |
| 12 | Lihat seluruh kontrak sewa | 👁️ | ✅ | ❌ | Hanya kontrak sendiri (baris 6) |
| 13 | Buat / ubah kontrak sewa | ❌ | ✅ | ❌ | Perlu kewenangan & tanggung jawab hukum |
| 14 | **Batalkan sewa (soft-cancel + alasan)** | ❌ | ✅ | ❌ | Koreksi berdampak keuangan; harus oleh Admin |
| 15 | Catat pembayaran untuk sewa mana pun | ❌ | ✅ | ❌ | Admin mencatat atas nama siapa pun |
| 16 | **Batalkan pembayaran (soft-cancel + alasan)** | ❌ | ✅ | ❌ | Hanya Admin; Owner cukup membaca jejaknya |
| 17 | Verifikasi / tolak pendaftaran akun | ❌ | ✅ | ❌ | Gerbang keamanan masuk aplikasi |
| 18 | Kelola akun pengguna (buat, reset password, aktif/nonaktif) | ❌ | ✅ | ❌ | Administrasi akun |
| 19 | Lihat riwayat transaksi & linimasa | 👁️ | ✅ | ❌ | Penghuni cukup riwayatnya sendiri (baris 6) |
| 20 | Lihat log aktivitas sistem | 👁️ | ✅ | ❌ | Transparansi untuk pemilik & pengawas |
| 21 | **Unduh ekspor CSV rekap bisnis** | ✅ | ✅ | ❌ | Data bisnis agregat; bukan untuk penyewa |
| 22 | Cetak kuitansi pembayaran sendiri | — | ✅ | ✅ | Bukti bayar milik penyewa |
| 23 | Reset / pemeliharaan basis data | ❌ | ✅ | ❌ | Berisiko tinggi; hanya Admin |

> **Catatan baris 22.** Izin `kuitansi.cetak` masih terdaftar untuk Owner di
> matriks `PERMISSIONS`, tetapi Owner **tidak pernah** sampai ke halaman yang
> menampilkannya: pratinjau kuitansi hanya dirender di **Pembayaran** (menu
> Admin) dan **Portal Penghuni** (menu Penghuni). Karena menu keduanya tidak
> ada di sidebar Owner, tanda pada baris 22 ditulis **—** (tidak berlaku)
> dan bukan ✅.

### Ringkasan per peran

| Peran | Boleh menulis | Tidak boleh |
|---|---|---|
| **Owner** | Hanya profil & password sendiri | Seluruh data operasional, verifikasi akun, pembatalan transaksi, kelola akun, reset database |
| **Admin** | Kamar, penghuni, sewa, pembayaran, pembatalan, verifikasi, akun, database | Mengubah angka historis tanpa jejak pembatalan |
| **Penghuni** | Profil & password sendiri, pembayaran untuk sewa sendiri | Data induk, data penghuni lain, verifikasi, pembatalan, ekspor CSV |

### Menu yang benar-benar terlihat per peran

Hak akses di atas ditegakkan **dua lapis**: (1) menu yang terdaftar di
`app.py` per peran, dan (2) pemeriksaan `auth.require*()` di sisi server.
Owner **tidak** mempunyai menu operasional sama sekali — tidak ada
"🚪 Kamar", "👤 Penghuni", "📄 Sewa", "💳 Pembayaran", "🛡️ Verifikasi
Penghuni", maupun "👥 Akun Pengguna".

| Peran | Menu yang terlihat di sidebar |
|---|---|
| **Owner** | 📊 Dashboard Owner · 🕘 Riwayat · ⚙️ Pengaturan — ditambah penanda **👁️ Mode baca-saja (read-only)** |
| **Admin** | 🏠 Dashboard Admin · 🚪 Kamar · 👤 Penghuni · 📄 Sewa · 💳 Pembayaran · 🛡️ Verifikasi Penghuni · 👥 Akun Pengguna · 🕘 Riwayat · ⚙️ Pengaturan |
| **Penghuni** | 🏡 Dashboard Penghuni (portal mandiri) |

> **Owner tetap membaca data operasional — lewat dashboard dan riwayat.**
> Matrix pada baris 8, 10, 12, 19, dan 20 bernilai 👁️ (baca) karena angka
> transaksi, sewa, dan pembayaran memang tersedia bagi Owner di
> **Dashboard Keputusan Bisnis** dan **Riwayat & Log Aktivitas**. Yang tidak
> ada adalah **menu master data** untuk mengelola (menambah, mengubah,
> membatalkan) data tersebut. Menembak URL atau memanggil fungsi secara
> langsung tetap ditolak oleh `auth.require()` di lapisan backend.

> **Menu "Pengaturan" untuk Owner hanya berisi Ganti Sandi Sendiri**
> (plus.exports laporan, yang bersifat baca). Menu **Akun Pengguna**
> (buat/reset password/nonaktifkan akun) tidak pernah terdaftar untuk Owner,
> dan `render_akun_admin()` dipagari `auth.require_admin()` sehingga
> dipanggil langsung pun tetap ditolak.

---

## 3. Penegakan Hak Akses di Sisi Server

### 3.1 Satu matriks, satu gerbang

Seluruh aturan di atas dideklarasikan **sekali** pada `kospace/auth.py`:

```python
PERMISSIONS: dict[str, frozenset[str]] = {
    "kamar.tulis":      frozenset({ROLE_ADMIN}),
    "penghuni.tulis":   frozenset({ROLE_ADMIN}),
    "sewa.tulis":       frozenset({ROLE_ADMIN}),
    "pembayaran.tulis": frozenset({ROLE_ADMIN}),
    "transaksi.batal":  frozenset({ROLE_ADMIN}),
    "verifikasi.kelola":frozenset({ROLE_ADMIN}),
    "akun.kelola":      frozenset({ROLE_ADMIN}),
    "database.kelola":  frozenset({ROLE_ADMIN}),
    "laporan.baca":     frozenset({ROLE_OWNER, ROLE_ADMIN}),
    "riwayat.baca":     frozenset({ROLE_OWNER, ROLE_ADMIN}),
    "log.baca":         frozenset({ROLE_OWNER, ROLE_ADMIN}),
    "ekspor.csv":       frozenset({ROLE_OWNER, ROLE_ADMIN}),
    "portal.baca":      frozenset({ROLE_PENGHUNI}),
    "portal.ajukan":    frozenset({ROLE_PENGHUNI}),
    "kuitansi.cetak":   frozenset({ROLE_OWNER, ROLE_ADMIN, ROLE_PENGHUNI}),
}
```

Dua fungsi menjadi gerbangnya:

```python
def allowed(aksi: str) -> bool:
    return current_role() in PERMISSIONS.get(aksi, frozenset())

def require(aksi: str, pesan: str | None = None) -> None:
    if not allowed(aksi):
        raise AuthorizationError(pesan or f"Aksi '{aksi}' tidak diizinkan untuk peran Anda.")
```

Karena tampilan (menyembunyikan tombol) dan logika (menolak pemanggilan)
membaca **matriks yang sama**, tidak mungkin terjadi tombol tersembunyi tetapi
fungsinya tetap bisa dipanggil.

### 3.2 Dua lapis penolakan

| Lapis | Lokasi | Contoh |
|---|---|---|
| Lapis 1 — otorisasi peran | `kospace/auth.py` (`require`, `require_admin`, `require_read`, `require_accounts`) | `require_admin("Menambah kamar")` |
| Lapis 2 — kepemilikan data | `kospace/logic.py` (`_wajib_operasional`, `_wajib_penghuni_sendiri`) | Penghuni mencatat pembayaran untuk sewa orang lain |

Lapis 2 penting karena Lapis 1 hanya memeriksa **peran**, bukan **objek**.
Seorang Penghuni memang berperan `penghuni` (sah), tetapi ia tidak boleh
menyentuh `id_sewa` milik orang lain.

---

## 4. Skenario Uji Penolakan Sisi Server

Kedua skenario di bawah dijalankan otomatis oleh `test_hak_akses.py` (root repositori).

### Skenario A — Owner mencoba menambah kamar

**Persiapan:** login sebagai `owner.rayya` (peran `owner`).

**Tindakan:** `logic.create_kamar("Z01", "Tipe B", 900000, "Kasur")`

**Hasil yang diharapkan:** `AuthorizationError` / `BusinessError` dengan pesan
mengandung "Admin" dan "read-only"; jumlah baris **seluruh tabel tidak berubah**.

**Hasil aktual:**

```
kospace.logic.BusinessError: Menambah kamar hanya dapat dilakukan oleh Admin.
Owner bersifat baca-saja (read-only).
jumlah baris tabel: identik sebelum dan sesudah (25 tabel diperiksa)
```

### Skenario B — Penghuni mencatat pembayaran untuk sewa orang lain

**Persiapan:** login sebagai `penghuni.intan` (peran `penghuni`,
`penghuni_id = P003`).

**Tindakan:**

```python
logic.create_pembayaran("S001", 12, 2026, "2026-12-01", 1500000, oleh_penghuni=True)
# S001 adalah sewa milik Salsabila Putri (P001)
```

**Hasil yang diharapkan:** `BusinessError` "hanya dapat dilakukan untuk data
Anda sendiri"; jumlah baris `pembayaran` tidak bertambah.

**Hasil aktual:**

```
kospace.logic.BusinessError: Mencatat pembayaran hanya dapat dilakukan untuk data Anda sendiri.
jumlah pembayaran: 20 -> 20 (tidak berubah)
```

### Skenario C — Penghuni mencoba membatalkan pembayaran

```
kospace.logic.BusinessError: Membatalkan pembayaran hanya dapat dilakukan oleh Admin.
Owner bersifat baca-saja (read-only).
```

### Skenario D — Owner mencoba membuat akun Admin

```
kospace.auth.AuthorizationError: Membuat akun Admin hanya dapat dilakukan oleh Admin.
Owner tidak mengelola akun pengguna.
users.find_by_username("admin.baru") -> None
```

### Skenario E — Owner mencoba menonaktifkan akun & me-reset password penghuni

Semua operasi akun dikunci pada peran Admin:

```
kospace.auth.AuthorizationError: Menonaktifkan akun hanya dapat dilakukan oleh Admin.
kospace.auth.AuthorizationError: Mengatur ulang password hanya dapat dilakukan oleh Admin.
```

Tabel `users` tidak berubah; `status_akun`, `password_hash`, dan
`harus_ganti_password` tetap sama sebelum dan sesudah percobaan.

### Skenario F — Owner tidak memiliki menu operasional

**Pemeriksaan:** sidebar Owner hanya berisi tiga entri —
📊 Dashboard Owner · 🕘 Riwayat · ⚙️ Pengaturan — disertai penanda
**👁️ Mode baca-saja (read-only)**. Entri 🚪 Kamar, 👤 Penghuni, 📄 Sewa,
💳 Pembayaran, 🛡️ Verifikasi Penghuni, dan 👥 Akun Pengguna **tidak ada**.

```
_pages_for("owner") -> {
    "Dashboard Owner": ..., "Riwayat": ..., "Pengaturan": ...
}
len(_pages_for("owner")) == 3
```

---

## 4.1 Ringkasan Bukti Otorisasi (Owner)

| Yang dicoba Owner | Ditujukan ke | Ditolak? | Bukti |
|---|---|:---:|---|
| Tambah / ubah kamar | Admin | ✅ ya | `logic.create_kamar()` → `BusinessError` |
| Tambah / ubah penghuni | Admin | ✅ ya | `logic.create_penghuni()` → `BusinessError` |
| Buat / ubah sewa | Admin | ✅ ya | `logic.create_sewa()` → `BusinessError` |
| Catat pembayaran | Admin | ✅ ya | `logic.create_pembayaran()` → `BusinessError` |
| Batalkan sewa / pembayaran | Admin | ✅ ya | `logic.cancel_*()` → `BusinessError` |
| Verifikasi pendaftaran | Admin | ✅ ya | `auth.approve_registration()` → `AuthorizationError` |
| Buat / nonaktifkan akun | Admin | ✅ ya | `auth.create_admin()` → `AuthorizationError` |
| Reset password penghuni | Admin | ✅ ya | `auth.reset_password()` → `AuthorizationError` |
| Reset / pemeliharaan database | Admin | ✅ ya | `logic.reset_all()` → `BusinessError` |
| Membuka Dasbor Keputusan Bisnis | Owner | ❌ boleh | `dashboard.render_owner()` |
| Membuka Riwayat & Log Audit | Owner | ❌ boleh | `riwayat.render()` |
| Mengunduh CSV rekap bisnis | Owner | ❌ boleh | `logic.rekap_csv_rows()` |
| Ganti password sendiri | Owner | ❌ boleh | `auth.change_password()` |

---

## 5. Dasbor Keputusan Bisnis (Owner)

### 5.1 Jawaban Empat Pertanyaan Uji Dashboard

#### Pertanyaan 1 — Siapa pembaca dasbor ini, dan keputusan bisnis apa yang diambil?

**Pembaca:** Owner kos (Rayya), pemilik usaha yang tidak terlibat operasional
harian.

**Keputusan yang diambil:**

| Keputusan | Dipicu oleh KPI | Contoh tindakan |
|---|---|---|
| Menyesuaikan harga sewa | Pendapatan periode & tren 6 bulan | Menaikkan harga Tipe B bila okupansi > 90% selama 3 bulan |
| Menagih atau mengeksekusi penghuni menunggak | Tagihan terlambat & prioritas tindak lanjut | Menyuruh Admin mengirim pengingat ke penghuni dengan tunggakan > 30 hari |
| Menambah atau merenovasi kamar | Okupansi & kamar kosong terlama | Merenovasi kamar yang kosong > 60 hari agar bisa dijual |
| Mengevaluasi kinerja Admin | Jumlah transaksi, log aktivitas, jejak pembatalan | Menanyakan alasan bila ada pembatalan bernilai besar |

#### Pertanyaan 2 — Apa rumus setiap KPI, dan dari tabel mana angkanya?

| KPI | Jenis | Rumus | Sumber data |
|---|---|---|---|
| Pendapatan diterima (periode) | Periode | `SUM(nominal)` pembayaran **aktif** dengan `tanggal_bayar` di dalam rentang periode | `pembayaran` (`dibatalkan = 0`) |
| Jumlah transaksi pembayaran | Periode | `COUNT(*)` pembayaran aktif pada periode | `pembayaran` |
| Sewa baru aktif | Periode | `COUNT(*)` sewa non-batal dengan `tanggal_mulai` di dalam periode | `sewa` (`dibatalkan = 0`) |
| Pertumbuhan pendapatan | Periode | `(periode − pembanding) / pembanding × 100%`; **kosong** bila pembanding = 0 | `pembayaran` |
| Okupansi kamar | **Kondisi kini** | `kamar berstatus 'Ditempati' / total kamar × 100%` | `kamar` |
| Kamar tersedia | **Kondisi kini** | `total kamar − kamar ditempati` | `kamar` |
| Tagihan terlambat | **Kondisi kini** | `COUNT(*)` tagihan dengan `jatuh_tempo < hari ini` dan belum lunas | `sewa` + `pembayaran` (dihitung `build_bills()`) |
| Nominal terlambat | **Kondisi kini** | `SUM(nominal)` dari tagihan terlambat | idem |
| Belum lunas | **Kondisi kini** | `COUNT(*)` tagihan yang belum lunas (termasuk yang belum jatuh tempo) | idem |
| Menunggu verifikasi | **Kondisi kini** | `COUNT(*)` akun `status_akun = 'Menunggu Verifikasi'` | `users` |
| Pembayaran dibatalkan | Audit | `COUNT(*)` dan `SUM(nominal)` baris dengan `dibatalkan = 1` | `pembayaran` |

> **Penting:** seluruh angka di atas dihasilkan oleh **satu fungsi**,
> `logic.rekap_bisnis()`. Kartu KPI, grafik, tabel rincian, daftar prioritas,
> dan berkas CSV semuanya membaca objek yang sama, sehingga konsistensinya
> 100% (U11).

#### Pertanyaan 3 — Periode apa yang dianalisis, KPI mana yang ikut filter, dan apa periode pembandingnya?

**Periode analisis:** dipilih pengguna lewat filter **Bulan** + **Tahun** di
bagian atas dasbor (bawaan: bulan & tahun berjalan).

**KPI yang IKUT berubah oleh filter (KPI Periode):**
Pendapatan diterima · Jumlah transaksi pembayaran · Sewa baru aktif ·
Pertumbuhan pendapatan · Rincian pendapatan per kamar.

**KPI yang TIDAK berubah oleh filter (KPI Kondisi Kini):**
Okupansi kamar · Kamar tersedia · Tagihan terlambat · Nominal terlambat ·
Belum lunas · Menunggu verifikasi.

Kedua kelompok ditampilkan pada bagian berjudul berbeda agar pembaca tidak
salah menafsirkan. Dasbor juga menuliskan keterangan eksplisit:

> *"KPI Periode berubah mengikuti filter bulan/tahun. KPI Kondisi Kini
> menggambarkan keadaan hari ini dan tidak terpengaruh filter."*

**Periode pembanding:** aturan yang dipakai adalah **bulan penuh vs bulan penuh
sebelumnya**. Bila pengguna memilih November 2026, pembandingnya adalah
**Oktober 2026 penuh** (1–31 Oktober), bukan "1–30 November". Aturan ini dipilih
karena data kos bersifat bulanan (satu tagihan = satu bulan penuh), sehingga
membandingkan bulan berjalan yang belum selesai dengan bulan penuh akan selalu
menghasilkan penurunan palsu.

Rumusnya ada di `logic._periode_sebelumnya()`:

```python
def _periode_sebelumnya(bulan: int, tahun: int) -> tuple[int, int]:
    return (12, tahun - 1) if bulan == 1 else (bulan - 1, tahun)
```

**Penanganan periode kosong / pembanding nol:** `logic._persen()` mengembalikan
`None` bila nilai dasar nol. Dasbor kemudian menampilkan teks
**"Belum ada data pembanding"**, bukan `0%`, bukan `∞`, dan tidak pernah
melempar `ZeroDivisionError`:

```python
def _persen(naik, dasar) -> float | None:
    if not dasar:
        return None
    return (naik - dasar) / dasar * 100
```

#### Pertanyaan 4 — Lalu apa? Tindak lanjut apa yang diambil, dan bagaimana hasilnya diverifikasi?

Dasbor menutup dengan tabel **"Prioritas tindak lanjut"** yang diurutkan dari
yang paling mendesak:

| Prioritas | Jenis | Objek | Keterangan | Nilai |
|---|---|---|---|---|
| 1 · Segera | Tagihan terlambat | B03 · Salsabila Putri | Periode Nov 2026 · 12 hari terlambat | Rp1.500.000 |
| 2 · Perlu tindakan | Kamar kosong | B09 · Tipe B | Kosong 74 hari | Rp950.000 |

**Tindak lanjut yang diharapkan:**

1. **Tagihan terlambat (Prioritas 1)** → Owner memerintahkan Admin mengirim
   pengingat; Admin mencatat pembayaran setelah dana masuk.
2. **Kamar kosong lama (Prioritas 2)** → Owner memutuskan menurunkan harga
   promosi atau merenovasi kamar tersebut.

**Cara memverifikasi hasilnya:**

| Tindakan | Indikator verifikasi |
|---|---|
| Menagih tunggakan | Jumlah & nominal "Tagihan terlambat" turun pada dasbor periode berikutnya |
| Mencatat pembayaran | "Pendapatan diterima" naik; angka pada CSV ikut naik dengan selisih yang sama |
| Menurunkan harga kamar kosong | Kamar berpindah dari daftar prioritas ke "Ditempati"; okupansi naik |
| Koreksi kesalahan input | Baris lama berstatus "⚪ Dibatalkan" di Riwayat dengan alasan; angka aktif berubah, riwayat tetap utuh |

### 5.2 Visualisasi 2D dan Daftar Prioritas (U10)

Dasbor memuat dua visualisasi yang mudah dibandingkan:

1. **Grafik batang pendapatan 6 bulan** (`st.vega_lite_chart`) — sumbu Y dimulai
   dari nol (`"scale": {"zero": True, "nice": True}`), berlabel Rupiah, dan
   batang bulan yang sedang dianalisis diberi warna berbeda agar langsung
   terlihat konteksnya.
2. **Grafik batang bertumpuk okupansi** — membandingkan kamar ditempati vs
   tersedia dalam satu batang.

Ditambah satu tabel peringkat: **"Prioritas tindak lanjut"** (tagihan
terlambat & kamar kosong terlama) dan **"Rincian pendapatan per kamar"**.

### 5.3 Jaminan Konsistensi Dasbor ↔ CSV (U11)

```
rekap_bisnis(bulan, tahun)  ──┬──> kartu KPI
                              ├──> grafik 2D
                              ├──> tabel rincian kamar
                              ├──> daftar prioritas
                              └──> rekap_csv_rows()  ──> tombol unduh CSV
```

Karena `rekap_csv_rows(rekap)` hanya **memformat ulang** objek yang sama (tidak
menghitung ulang apa pun), angka di layar dan di CSV tidak mungkin berbeda.
Hal ini diuji otomatis di `test_laporan.py::test_csv_dibangun_dari_rekap_yang_sama`
dan `test_owner.py::test_csv_owner_identik_dengan_kartu_kpi`.

---

## 6. Contoh Keputusan dari Data Simulasi

Data simulasi Oktober–Desember 2026 menghasilkan:

| Periode | Pendapatan | Transaksi | Sewa baru | Pertumbuhan |
|---|---:|---:|---:|---:|
| Oktober 2026 | Rp4.500.000 | 4 | 1 | — |
| November 2026 | Rp7.200.000 | 7 | 2 | **+60,0%** |
| Desember 2026 | Rp8.150.000 | 8 | 1 | **+13,2%** |

**Interpretasi Owner:**

- Tren pendapatan **naik konsisten** dua bulan berturut-turut, tetapi laju
  pertumbuhan **melambat** dari +60% ke +13%. Ini sinyal bahwa lonjakan
  November berasal dari penambahan penyewa baru (2 sewa), bukan dari kenaikan
  harga.
- Karena okupansi baru **32%** (8 dari 25 kamar), prioritas utama bukan
  menaikkan harga, melainkan **mengisi kamar kosong**. Menambah penyewa pada
  harga sekarang memberi kenaikan pendapatan yang jauh lebih besar daripada
  menaikkan harga 10%.
- Terdapat **12 tagihan terlambat** senilai **Rp11.650.000** — lebih besar dari
  pendapatan satu bulan penuh. Menagih tunggakan ini adalah tindakan
  berdampak tertinggi dan berbiaya nol.

**Keputusan konkret:** Owner meminta Admin (1) menagih 12 tagihan terlambat
dalam 7 hari, dan (2) menjalankan promosi kamar Tipe B untuk kamar yang kosong
> 60 hari. Pada dasbor bulan berikutnya, Owner memverifikasi keberhasilan
dengan melihat penurunan "Tagihan terlambat" dan kenaikan "Okupansi".
