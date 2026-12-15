# 🏡 KOSPACE — Sistem Administrasi Pengelolaan Kos

> **Aplikasi live:** **https://kospace.streamlit.app/**

> **Repositori:** **https://github.com/permatarayya22-stack/rayya.git**

> **Dokumentasi lengkap (PDF):** [dokumentasi-uas-kospace.pdf](dokumentasi-uas-kospace.pdf)

Aplikasi administrasi kos berbasis web dengan **tiga peran terpisah** (**Owner**, **Admin**, **Penghuni**), jejak audit pembatalan transaksi, dan **Dashboard Keputusan Bisnis** yang angkanya dijamin **100% konsisten** dengan ekspor CSV. Dibangun dengan **Python + Streamlit + SQLite**, diuji otomatis dengan **pytest**.

---

## 🎯 Masalah bisnis yang diselesaikan

Pemilik kos rumahan (10–30 kamar) umumnya mencatat sewa dan pembayaran di buku tulis, spreadsheet lepas, atau grup WhatsApp. Akibatnya muncul empat masalah berulang:

1. **Tidak ada satu sumber angka yang dipercaya.** Pendapatan bulan ini dihitung ulang dengan cara berbeda di setiap laporan, sehingga pemilik tidak tahu angka mana yang benar.
2. **Tidak ada pemisahan tugas.** Satu orang mencatat transaksi *sekaligus* menghapusnya bila salah, sehingga tidak ada jejak siapa mengubah apa. Uang bisa "hilang" tanpa bukti.
3. **Pemilik tidak punya dasar keputusan.** Yang tersedia hanya daftar transaksi mentah — bukan jawaban atas pertanyaan "bulan ini lebih baik atau lebih buruk dari bulan lalu?" dan "kamar mana yang harus saya turunkan harganya?".
4. **Penghuni menagih status pembayarannya sendiri.** Tanpa portal mandiri, setiap pertanyaan "saya sudah bayar belum?" menjadi beban administratif.

**KOSPACE menjawab keempatnya:**

| Masalah | Jawaban di KOSPACE |
|---|---|
| Angka tidak konsisten | Satu fungsi rekap (`logic.rekap_bisnis()`) menjadi sumber tunggal untuk KPI, grafik, tabel, **dan** CSV |
| Tidak ada jejak audit | Pembatalan bersifat **soft-cancel** — baris transaksi tidak pernah dihapus; tercatat **pembuat, pembatal, waktu, dan alasan** |
| Tidak ada dasar keputusan | **Dashboard Keputusan Bisnis** khusus Owner: KPI periode vs kondisi kini, pembanding bulan penuh sebelumnya, grafik 2D, dan daftar prioritas tindak lanjut |
| Beban tanya-jawab | **Portal Penghuni** baca-saja + pencatatan pembayaran mandiri dengan kuitansi |

**Pemisahan tugas yang ditegakkan:** Owner **baca-saja** (read-only) sebagai pengambil keputusan, Admin sebagai pelaksana operasional (satu-satunya peran yang boleh menulis dan membatalkan transaksi), Penghuni hanya menyentuh datanya sendiri. Pembatasan ini diperiksa **di lapisan backend**, bukan sekadar dengan menyembunyikan tombol.

---

## 👩‍💻 Tim penyusun

**Kelompok 4** — Pemrograman Bisnis & Perancangan Sistem Administrasi

| Nama | NIM | Peran dalam proyek |
|---|---|---|
| Permata Rayya A. A. | 4.52.24.3.21 | Ketua kelompok · desain basis data & aturan bisnis (`db.py`, `logic.py`) |
| Alya Nafisah | 4.52.24.3.02 | Modul autentikasi & otorisasi tiga peran (`auth.py`, `users.py`) |
| Marensya Aurellya | 4.52.24.3.15 | Antarmuka & dashboard keputusan bisnis (`ui.py`, `views/dashboard.py`) |
| Shintia Nova P. A. | 4.52.24.3.25 | Pengujian otomatis, dokumentasi, dan ekspor laporan (`test_*.py` di root, `docs/`) |

Dosen pengampu: **Dwi Budi Santoso, S.Kom., M.Kom.**

---

## 🔑 Tiga peran & akun demo siap pakai

Silakan pakai akun berikut untuk menguji aplikasi. **Semua akun wajib mengganti password pada login pertama** (kebijakan `harus_ganti_password`), jadi password di bawah hanya berlaku sekali — setelah itu gunakan password baru yang Anda tentukan sendiri.

| Peran | Username | Password awal | Nama |
|---|---|---|---|
| **Owner** (baca-saja) | `owner.rayya` | `ownerkospace2026` | Rayya |
| **Admin** (operasional penuh) | `admin.aurel` | `admin1aurel#kospace` | Aurel |
| **Admin** | `admin.alya` | `admin1alya#kospace` | Alya |
| **Admin** | `admin.shintia` | `admin1shintia#kospace` | Shintia |
| **Penghuni** | `penghuni.intan` | `penghuni1intan#kospace` | Intan Permata |
| **Penghuni** | `penghuni.salsa` | `penghuni1salsa#kospace` | Salsabila Putri |
| **Calon Penghuni** | `calon.penghuni` | `calon1penghuni#kospace` | status *Menunggu Verifikasi* — bahan uji menu Verifikasi |

> **Catatan keamanan.** Password di atas **tidak ditulis di dalam kode aplikasi**. Sumbernya adalah `scripts/akun_demo.py` (sudah masuk `.gitignore`) atau variabel environment `KOSPACE_SEED_PASSWORD_<KUNCI>`. Untuk instalasi baru, salin `scripts/akun_demo.example.py` menjadi `scripts/akun_demo.py`, atau isi Secrets di Streamlit Cloud. Jika tidak ada nilai sama sekali, aplikasi **tetap berjalan** (memakai `kospace.db` lokal, data simulasi tetap terisi) dan hanya melewati pembuatan akun — halaman login lalu menampilkan *"Username atau password salah."* sampai Anda mengisi password. Perilaku ini diuji oleh `test_database_url_jatuh_ke_sqlite_lokal` dan `test_seed_demo_tidak_gagal_tanpa_akun_terkonfigurasi`.

### Ringkasan hak akses

| Kemampuan | Owner | Admin | Penghuni |
|---|:---:|:---:|:---:|
| Login / logout / ganti password sendiri | ✅ | ✅ | ✅ |
| Lihat Dashboard Keputusan Bisnis | ✅ | — | — |
| Lihat Dashboard Operasional | — | ✅ | — |
| Lihat daftar kamar & transaksi operasional (sewa / tagihan) | ✅ *(baca)* | ✅ | ❌ |
| Mencatat / mengajukan transaksi sewa & pembayaran | ❌ | ✅ | ✅ *(miliknya sendiri)* |
| Mencetak & mengunduh kuitansi pembayaran | ✅ *(baca)* | ✅ | ✅ *(miliknya sendiri)* |
| Mengelola data kamar & batalkan transaksi (soft-cancel + alasan) | ❌ | ✅ | ❌ |
| Memverifikasi pendaftaran & mengelola akun pengguna lain | ❌ | ✅ | ❌ |
| Membuka Dasbor Keputusan Bisnis & unduh laporan CSV | ✅ | ✅ | ❌ |
| Melihat Riwayat Log Audit & aktivitas sistem (baca-saja) | ✅ *(baca)* | ✅ | ❌ |
| Membuka Pengaturan Akun (ganti sandi sendiri) & login / logout | ✅ | ✅ | ✅ |

**Alasan pembagian ini:** Owner memutuskan, Admin melaksanakan, Penghuni melaporkan. Karena Owner tidak boleh menulis, angka yang ia baca tidak bisa "dirapikan" oleh orang yang berkepentingan atas angka itu — inilah inti *segregation of duties*.

> **Menu Owner hanya tiga:** 📊 Dashboard Owner · 🕘 Riwayat · ⚙️ Pengaturan,
> disertai penanda **👁️ Mode baca-saja (read-only)**. Menu 🚪 Kamar, 👤
> Penghuni, 📄 Sewa, 💳 Pembayaran, 🛡️ Verifikasi Penghuni, dan 👥 Akun
> Pengguna **tidak pernah** muncul untuk Owner — dan pemanggilannya langsung
> pun ditolak `auth.require_admin()` di sisi server.
>
> Rincian lengkap 23 baris matriks akses ada di
> [`docs/02_rancangan_akses_dan_dasbor.md`](docs/02_rancangan_akses_dan_dasbor.md).


---

## 🧱 Teknologi & versi

| Komponen | Versi minimum | Versi teruji |
|---|---|---|
| Python | 3.10+ | **3.13.14** |
| Streamlit | 1.50+ | **1.68.0** |
| pandas | 2.0+ | 3.1.2 |
| Altair | 5.0+ | 6.4.0 |
| argon2-cffi (Argon2id) | 23.1+ | 25.1.0 |
| pytest | 8.0+ | 9.2.0 |
| psycopg | 3.2+ | opsional — hanya untuk backend Postgres |
| SQLite | bawaan Python | 3.x |

---

## 🚀 Cara menjalankan (lokal)

### 1. Masuk ke folder proyek

```bash
cd "C:\Users\LENOVO\WorkBuddy AI\2026-12-14-15-36-40"
```

### 2. Buat virtual environment

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

**Windows (Git Bash) / macOS / Linux:**

```bash
python -m venv .venv
source .venv/Scripts/activate      # Git Bash
# source .venv/bin/activate        # macOS / Linux
```

Bila PowerShell menolak aktivasi, jalankan sekali: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### 3. Pasang dependensi

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
# untuk menjalankan pengujian + tangkapan layar (menambahkan pytest & playwright):
python -m pip install -r requirements-uji.txt
```

### 4. Siapkan password akun demo (sekali saja)

```bash
cp scripts/akun_demo.example.py scripts/akun_demo.py
```

Buka `scripts/akun_demo.py` dan isi password yang Anda inginkan. Berkas ini **tidak akan** ikut ter-commit.

### 5. Jalankan aplikasi

```bash
streamlit run app.py
# atau
python -m streamlit run app.py
```

Browser terbuka otomatis di **http://localhost:8501**. Hentikan dengan `Ctrl + C`.

> **Auto-seed.** Saat pertama dijalankan dari folder tanpa `kospace.db`, aplikasi otomatis membuat skema database, 25 kamar standar, akun awal, **dan** data simulasi tiga periode (Oktober–Desember 2026) — termasuk kamar terisi & kosong, transaksi aktif, transaksi yang dibatalkan beserta alasannya, serta tagihan terlambat. Tidak ada langkah manual yang diperlukan. Berkas `kospace.db` di-ignore oleh `.gitignore` sehingga repositori tetap bersih; data contoh dibangun ulang otomatis saat deploy.

---

## 🧪 Menjalankan pengujian otomatis

Dari **folder root proyek** (yang berisi `app.py`):

```bash
pytest
```

Keluaran yang diharapkan:

```text
====================== 114 passed in 123.97s (0:02:03) =======================
```

Rincian 114 tes:

| Berkas | Jumlah | Cakupan |
|---|---:|---|
| `test_data_awal.py` | 11 | Database kosong (tanpa `.db`) otomatis dibuatkan skema lengkap + indeks unik parsial `uq_bayar_aktif ... WHERE dibatalkan = 0`; 25 kamar standar; simulasi multi-periode Okt–Des 2026 (transaksi aktif, transaksi batal + jejak audit, tagihan terlambat); idempoten; lapisan root `data_awal.py`/`seed_transaksi.py` |
| `test_hak_akses.py` | 35 | Login valid/salah, akun menunggu verifikasi, verifikasi hash Argon2, ganti password, penolakan server-side untuk Owner & Penghuni (data DB terbukti tidak berubah), Admin boleh menulis, **regresi teks hak akses Owner** |
| `test_keamanan.py` | 25 | Password disimpan sebagai hash Argon2id (bukan teks biasa), login terkunci setelah percobaan gagal beruntun, reset password paksa oleh Admin mengharuskan ganti password, penolakan peran tidak mengubah data & log, **regresi celah jalur `oleh_penghuni=True`** |
| `test_laporan.py` | 17 | KPI per periode, pemisahan periode vs kondisi kini, pembanding bulan penuh sebelumnya, periode kosong tanpa `ZeroDivisionError`, eksklusi transaksi batal, **kesetaraan 100% dashboard ↔ CSV** |
| `test_owner.py` | 12 | Sudut pandang Owner: kartu KPI, hak lihat & ekspor (tolak Penghuni), **paritas kartu KPI ↔ CSV 100%**, prioritas tindak lanjut, nama berkas CSV |
| `test_transaksi.py` | 14 | Stempel pembuat, soft-cancel menyimpan 4 kolom audit, penolakan tanpa alasan, kamar kembali `Tersedia` setelah sewa dibatalkan, pembatalan muncul di linimasa, penghuni tertaut akun tidak boleh dihapus, **bayar ulang periode sama setelah dibatalkan** (indeks unik parsial) |

Untuk berkas tertentu saja:

```bash
pytest test_hak_akses.py -v
```

> Tes memakai database sementara di `tmp_path` (fixture `app_env`), jadi **tidak menyentuh** `kospace.db` milik Anda.

---

## 💾 Memulai dari database kosong / mengisi data simulasi

Tersedia CLI kecil untuk mengatur isi database secara eksplisit.

```bash
# Lihat isi database saat ini
python scripts/seed_simulasi.py --status

# Kosongkan seluruh transaksi & data (kamar tetap dibuat ulang)
python scripts/seed_simulasi.py --reset

# Isi ulang data simulasi tiga periode (Okt–Des 2026)
python scripts/seed_simulasi.py --isi
```

Contoh keluaran `--isi`:

```text
Kamar 25 | Penghuni 8 | Sewa 10 | Pembayaran 20 | Akun pengguna 7
Data simulasi: ya | Periode simulasi: 2026-10-01..2026-12-31
  Oktober 2026   pendapatan Rp   4.500.000 | transaksi  4 | sewa baru  1
  November 2026  pendapatan Rp   7.200.000 | transaksi  7 | sewa baru  2
  Desember 2026  pendapatan Rp   8.150.000 | transaksi  8 | sewa baru  1
```

**Mulai benar-benar dari nol:** hentikan aplikasi, hapus `kospace.db`, lalu jalankan `streamlit run app.py` kembali. Skema, 25 kamar, akun awal, dan data simulasi akan dibuat ulang otomatis.

**Mulai dari database kosong tanpa data simulasi:** jalankan `python scripts/seed_simulasi.py --reset` lalu masuk sebagai Admin dan tambahkan data lewat antarmuka.

> Seluruh data simulasi **100% fiktif**. Nama penghuni, nomor telepon, dan nominal tidak merujuk pada orang atau transaksi nyata.

---

## 📊 Dashboard Keputusan Bisnis

Halaman ini hanya terbuka untuk **Owner** dan bersifat **baca-saja**. Isinya menjawab empat pertanyaan uji dashboard:

1. **Siapa pembacanya & keputusan apa yang diambil?** — Pemilik kos; memutuskan harga sewa, prioritas penagihan, dan apakah perlu menambah/mengurangi kamar.
2. **Apa rumus tiap KPI & dari tabel mana?** — Setiap kartu KPI mencantumkan rumus dan tabel sumbernya secara eksplisit (mis. `pendapatan_periode = SUM(pembayaran.nominal) WHERE dibatalkan = 0 AND periode = terpilih`).
3. **Periode apa yang dianalisis, mana KPI periode vs kondisi kini, dan apa pembandingnya?** — Periode dipilih lewat filter bulan/tahun. **KPI Periode** berubah mengikuti filter; **KPI Kondisi Kini** (okupansi, kamar tersedia, tunggakan) selalu mencerminkan keadaan hari ini. Pembanding = **bulan penuh sebelumnya** (Oktober vs September, dan seterusnya).
4. **Lalu apa tindak lanjutnya & bagaimana memverifikasi hasilnya?** — Tersedia **daftar prioritas tindak lanjut** (tagihan terlambat peringkat 1, kamar kosong peringkat 2) dan tombol unduh CSV yang angkanya identik dengan dashboard.

**Elemen wajib yang tersedia:**

- ✅ **≥ 3 kartu KPI** yang memisahkan periode vs kondisi kini
- ✅ **Grafik 2D** batang dengan sumbu dimulai dari nol (`"scale": {"zero": true}`), satuan Rupiah
- ✅ **Tabel prioritas tindak lanjut** + rincian pendapatan per kamar
- ✅ **Perbandingan setara** bulan penuh vs bulan penuh sebelumnya, dengan teks informatif *"Belum ada data pembanding"* bila dasar nol (tanpa `ZeroDivisionError`)
- ✅ **Konsistensi 100%** dashboard ↔ CSV karena keduanya memanggil `logic.rekap_bisnis()` yang sama

---

## 🔍 Jejak audit pembatalan (soft-cancel)

Transaksi **tidak pernah** dihapus. Saat Admin membatalkan sewa atau pembayaran, sistem menyimpan:

| Kolom | Isi |
|---|---|
| `dibuat_oleh` / `dibuat_pada` | siapa & kapan transaksi dicatat |
| `dibatalkan` | `0` = aktif, `1` = dibatalkan |
| `alasan_batal` | alasan pembatalan (**wajib diisi**) |
| `dibatalkan_oleh` / `dibatalkan_pada` | siapa & kapan dibatalkan |

Baris yang dibatalkan tetap tampil di halaman **Riwayat** (dengan label ⚪ Dibatalkan), **tidak** dihitung dalam pendapatan, tagihan, maupun KPI, dan **periode yang dibatalkan boleh dibayar ulang** (dijaga indeks unik parsial `uq_bayar_aktif ... WHERE dibatalkan = 0`). Membatalkan sewa otomatis mengembalikan status kamar menjadi **Tersedia**.

---

## 📐 Aturan bisnis yang diterapkan

| Kode | Aturan | Penegakan |
|---|---|---|
| **B01** | Nomor kamar unik | `UNIQUE` pada `kamar.nomor_kamar` |
| **B06** | Tanggal selesai harus setelah tanggal mulai | Validasi `logic` |
| **B08** | Nominal pembayaran = harga bulanan sewa | Validasi `logic` |
| **B10** | Data dengan riwayat tidak boleh dihapus | `ON DELETE RESTRICT` + validasi |
| **B14** | Satu periode = satu pembayaran **aktif** | Indeks unik parsial `uq_bayar_aktif` |
| **B15** | Jadwal sewa tidak boleh bertabrakan di kamar yang sama | Validasi `logic` |

**Catatan penomoran.** Hanya **enam** aturan bernomor di atas yang benar-benar ada di kode. Nomor **B02–B05, B07, B09, dan B11–B13 tidak dipakai** sebagai kode aturan — rangkaian seperti `B03` yang terlihat di aplikasi adalah **nomor kamar**, bukan kode aturan.

### Aturan perilaku pendukung (tidak bernomor)

| Aturan | Perilaku |
|---|---|
| **Pembatalan (soft-cancel)** | Baris tidak dihapus. Disimpan pembuat, pembatal, waktu, dan **alasan (wajib)**. Baris batal tidak dihitung di pendapatan/tagihan/KPI, tetap tampil di Riwayat dengan label ⚪, dan hanya boleh dilakukan Admin. Sewa yang masih punya pembayaran aktif tidak dapat dibatalkan — batalkan pembayarannya lebih dulu |
| **Status kamar otomatis** | `Ditempati` bila ada sewa `Aktif` yang mencakup hari ini, selain itu `Tersedia` |
| **Status sewa** | `Aktif` (tanggal selesai belum lewat), `Selesai` (sudah lewat / diakhiri lebih awal), `⚪ Dibatalkan` |
| **Status pembayaran** | `Lunas`, `Belum Dibayar`, `Terlambat`, `⚪ Dibatalkan` |
| **Jatuh tempo** | Tanggal **10** setiap bulan; untuk periode pertama tidak boleh mendahului tanggal masuk sewa |
| **Format ID otomatis** | `K001` kamar · `P001` penghuni · `S001` sewa · `BY001` pembayaran |
| **Hapus penghuni** | Ditolak bila punya riwayat sewa **atau masih tertaut akun pengguna** (`logic.delete_penghuni_aman()`) |
| **Normalisasi** | 1NF/2NF/3NF; `sewa.harga_bulanan` sengaja disalin sebagai *snapshot harga kontrak* agar riwayat tidak berubah saat tarif berubah |

Jatuh tempo pembayaran adalah **tanggal 10** setiap bulan. Tipe kamar: **Tipe A** (A01–A05, Rp1.300.000), **Tipe B** (B01–B10, Rp950.000), **Tipe C** (C01–C10, Rp700.000) — total **25 kamar**, dibuat otomatis saat database masih kosong.

> Sumber kebenaran tampilan: menu **Pengaturan → 📖 Aturan bisnis** di aplikasi memuat isi yang sama dengan tabel di atas.

---

## 📁 Struktur folder

```text
kospace/
├── app.py                        # Entry point Streamlit: sidebar & navigasi per peran
├── database.py                   # Root: skema SQLite, koneksi, transaksi (lapisan tipis → kospace.db & kospace.logic)
├── keamanan.py                   # Root: Argon2id, login, ganti sandi paksa, kelola akun (→ kospace.auth & kospace.users)
├── laporan.py                    # Root: rekap periode, KPI, pembanding setara, ekspor CSV (→ kospace.logic)
├── laporan_owner.py              # Root: kartu KPI, prioritas tindak lanjut, CSV Owner
├── data_awal.py                  # Root: inisialisasi DB kosong + 25 kamar + simulasi multi-periode
├── seed_transaksi.py             # Root: muat ulang / reset lalu muat simulasi transaksi
├── requirements.txt              # Dependensi aplikasi
├── requirements-uji.txt          # Dependensi pengujian: -r requirements.txt + pytest + playwright
├── conftest.py                   # Fixture pytest: app_env & login (database sementara)
├── test_data_awal.py             # Tes auto-init DB kosong & simulasi multi-periode
├── test_hak_akses.py             # Tes otorisasi & autentikasi per peran
├── test_keamanan.py              # Tes keamanan password, lockout, reset paksa
├── test_laporan.py               # Tes rekap, KPI periode vs kondisi kini, konsistensi CSV
├── test_owner.py                 # Tes sudut pandang Owner: kartu KPI, prioritas, CSV
├── test_transaksi.py             # Tes transaksi, soft-cancel, bayar ulang periode sama
├── dokumentasi-uas-kospace.pdf   # Gabungan README + docs/01–04 dalam satu PDF
├── README.md                     # Dokumen ini
├── .gitignore
├── .streamlit/
│   ├── config.toml               # Tema & konfigurasi server
│   └── secrets.toml.example      # Contoh secrets (jangan commit secrets.toml)
├── assets/                       # Logo & mark KOSPACE
├── scripts/
│   ├── akun_demo.example.py      # Template password akun demo (aman di-commit)
│   ├── akun_demo.py              # Password lokal (gitignored)
│   ├── cek_database.py           # Diagnosa koneksi DATABASE_URL
│   ├── isi_secrets.py            # Pembantu pengisian secrets.toml
│   └── seed_simulasi.py          # CLI: --status / --reset / --isi
├── kospace/
│   ├── __init__.py
│   ├── db.py                     # Skema, koneksi, migrasi, query baca, seed kamar
│   ├── logic.py                  # Aturan bisnis, rekap_bisnis(), seed simulasi
│   ├── auth.py                   # Sesi, PERMISSIONS, require(), login/logout
│   ├── users.py                  # Tabel users (SQLite/Postgres) + migrasi
│   ├── ui.py                     # CSS, komponen tampilan, format Rupiah, kuitansi
│   ├── components.py             # Form pembayaran yang dipakai ulang
│   └── views/
│       ├── login.py              # Masuk · Daftar · Cek Status
│       ├── dashboard.py          # Dashboard Owner (read-only) & Admin
│       ├── kamar.py              # Data master kamar
│       ├── penghuni.py           # Data master penghuni
│       ├── sewa.py               # Kontrak sewa + soft-cancel
│       ├── pembayaran.py         # Tagihan, pembayaran, kuitansi, soft-cancel
│       ├── riwayat.py            # Riwayat, linimasa, log aktivitas
│       ├── verifikasi.py         # Verifikasi pendaftaran akun Penghuni
│       ├── pengaturan.py         # Akun pengguna, ekspor CSV/ZIP, pemeliharaan
│       └── portal.py             # Portal mandiri Penghuni
└── docs/
    ├── 01_erd_dan_kamus_data.md
    ├── 02_rancangan_akses_dan_dasbor.md
    ├── 03_hasil_pengujian.md
    ├── 04_panduan_pengguna.md
    └── tampilan/                 # Tangkapan layar untuk dokumentasi (semua gambar .png/.jpg)
```

> **Catatan penamaan root.** Berkas `.py` di root (`database.py`, `keamanan.py`,
> `laporan.py`, `laporan_owner.py`, `data_awal.py`, `seed_transaksi.py`) adalah
> **lapisan tipis** yang meneruskan simbol dari paket `kospace/` — tidak ada logika
> bisnis yang digandakan, sehingga `app.py`, skrip, dan tes tetap memakai satu sumber
> kebenaran. Penamaan ini mengikuti pola repositori acuan dosen (`uasp-main`).

---

## 🖼️ Tampilan aplikasi

**Entity Relationship Diagram (ERD)** — 7 tabel, relasi fisik vs relasi logis:

![ERD KOSPACE](docs/tampilan/erd-kospace.jpg)

| Dashboard dengan pemilih periode | Pembayaran yang dibatalkan |
|---|---|
| ![Dashboard](docs/tampilan/dashboard-periode.png) | ![Pembayaran dibatalkan](docs/tampilan/pembayaran-dibatalkan.png) |

| Login berhasil (Owner) | Login gagal (password salah) |
|---|---|
| ![Login berhasil](docs/tampilan/login-berhasil-dashboard-owner.png) | ![Login gagal password](docs/tampilan/login-gagal-password-salah.png) |

| Login gagal (akun belum verifikasi) | Pembatalan ditolak tanpa alasan |
|---|---|
| ![Login gagal verifikasi](docs/tampilan/login-gagal-akun-belum-verifikasi.png) | ![Pembatalan tanpa alasan](docs/tampilan/pembatalan-ditolak-tanpa-alasan.png) |

| Dashboard Owner periode kosong | Prioritas tindak lanjut & tombol CSV |
|---|---|
| ![Periode kosong](docs/tampilan/dashboard-owner-periode-kosong.png) | ![Prioritas & CSV](docs/tampilan/dashboard-owner-prioritas-tindak-lanjut.png) |

| Tombol unduh rekap CSV | Log aktivitas dengan pelaku |
|---|---|
| ![Tombol CSV](docs/tampilan/dashboard-owner-tombol-csv.png) | ![Log aktivitas](docs/tampilan/riwayat-log-pelaku.png) |

| Kuitansi siap cetak (A5) | Portal Penghuni |
|---|---|
| ![Kuitansi](docs/tampilan/kuitansi.png) | ![Portal penghuni](docs/tampilan/portal-penghuni.png) |

| Kelola pengguna (Admin) |
|---|
| ![Kelola pengguna](docs/tampilan/pengaturan-pengguna.png) |

Seluruh tangkapan layar lain ada di [`docs/tampilan`](docs/tampilan).

---

## 📚 Dokumentasi lengkap

| Dokumen | Isi |
|---|---|
| [`docs/01_erd_dan_kamus_data.md`](docs/01_erd_dan_kamus_data.md) | ERD (Mermaid), relasi & kardinalitas, indeks, **kamus data 7 tabel**, tabel kolom jejak audit, aturan bisnis |
| [`docs/02_rancangan_akses_dan_dasbor.md`](docs/02_rancangan_akses_dan_dasbor.md) | Matriks akses 23 baris + alasan bisnis, matriks `PERMISSIONS` di kode, 6 skenario penolakan server-side, jawaban lengkap 4 pertanyaan uji dashboard |
| [`docs/03_hasil_pengujian.md`](docs/03_hasil_pengujian.md) | **23 skenario black-box** UAS, keluaran `pytest` lengkap, pemetaan kriteria U01–U15 → tes, catatan desain tes |
| [`docs/04_panduan_pengguna.md`](docs/04_panduan_pengguna.md) | Panduan langkah-demi-langkah untuk Owner, Admin, dan Penghuni + tangkapan layar + troubleshooting |

---

## ☁️ Deploy ke Streamlit Cloud

1. Push repositori ini ke GitHub (`main`).
2. Buka [share.streamlit.io](https://share.streamlit.io) → **New app** → pilih repo, branch `main`, main file `app.py`.
3. **Settings → Secrets**, isi:

   ```toml
   # Opsional: kosongkan untuk memakai SQLite bawaan (kospace.db)
   # DATABASE_URL = "postgresql://..."

   # Password akun demo (wajib bila ingin akun awal dibuat otomatis)
   KOSPACE_SEED_PASSWORD_OWNER_RAYA    = "ownerkospace2026"
   KOSPACE_SEED_PASSWORD_ADMIN_AUREL   = "admin1aurel#kospace"
   KOSPACE_SEED_PASSWORD_ADMIN_ALYA    = "admin1alya#kospace"
   KOSPACE_SEED_PASSWORD_ADMIN_SHINTIA = "admin1shintia#kospace"
   # Opsional — akun demo Penghuni (dilewati bila kosong)
   KOSPACE_SEED_PASSWORD_PENGHUNI_INTAN = "penghuni1intan#kospace"
   KOSPACE_SEED_PASSWORD_PENGHUNI_SALSA = "penghuni1salsa#kospace"
   KOSPACE_SEED_PASSWORD_CALON_PENGHUNI = "calon1penghuni#kospace"
   ```

4. Simpan. Streamlit Cloud akan melakukan **redeploy otomatis** setiap kali ada commit baru ke `main`.

> Pada Streamlit Cloud, sistem berkas bersifat *ephemeral* — data yang ditulis ke `kospace.db` dapat hilang saat aplikasi reboot. Untuk data yang persisten, arahkan `DATABASE_URL` ke Supabase Postgres (khusus tabel `users`) atau gunakan volume persisten.

---

## 🛠️ Pemecahan masalah

| Masalah | Solusi |
|---|---|
| `streamlit: command not found` | Aktifkan `.venv`, atau jalankan `python -m streamlit run app.py` |
| Port 8501 sudah dipakai | `python -m streamlit run app.py --server.port 8502` |
| `pytest` tidak menemukan tes | Jalankan dari folder root (yang berisi `app.py`) |
| Akun awal tidak terbentuk | Pastikan `scripts/akun_demo.py` ada & terisi, atau isi `KOSPACE_SEED_PASSWORD_*` |
| Password lupa | **Admin**: 👥 Akun Pengguna → reset password penghuni. **Owner**: akun Owner tidak dapat mengelola akun pengguna (read-only) — minta Admin yang me-reset password. Bila Owner sendiri terkunci, hapus `kospace.db` dan jalankan ulang |
| Database terkunci (`database is locked`) | Pastikan hanya satu proses Streamlit berjalan |
| Data ingin direset | `python scripts/seed_simulasi.py --reset` lalu `--isi` |
| Perubahan kode tidak muncul | Muat ulang browser, atau hentikan & jalankan ulang Streamlit |

---

## 📖 Sumber dan Alat Bantu

Kami mencantumkan sumber rujukan dan penggunaan bantuan AI secara jujur dan terbuka.

### Referensi pustaka & dokumentasi resmi

- **Streamlit** — dokumentasi API & panduan multipage: <https://docs.streamlit.io>
- **pandas** — dokumentasi DataFrame & `to_csv`: <https://pandas.pydata.org/docs/>
- **Altair / Vega-Lite** — skema grafik & `scale.zero`: <https://altair-viz.github.io>
- **argon2-cffi** — Argon2id password hashing: <https://argon2-cffi.readthedocs.io>
- **Python `sqlite3`** — dokumentasi modul, `PRAGMA foreign_keys`, indeks parsial: <https://docs.python.org/3/library/sqlite3.html>
- **SQLite** — sintaks `CREATE INDEX ... WHERE` (partial index): <https://www.sqlite.org/partialindex.html>
- **pytest** — fixture, `monkeypatch`, `tmp_path`, `parametrize`: <https://docs.pytest.org>
- **psycopg 3** — penggunaan `dict_row` & connection pool: <https://www.psycopg.org/psycopg3/docs/>
- **OWASP Password Storage Cheat Sheet** — rekomendasi hashing & timing equalization: <https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html>
- **Supabase** — panduan koneksi Postgres & Session Pooler: <https://supabase.com/docs>

### Materi perkuliahan

- Modul Pemrograman Bisnis & Perancangan Sistem Administrasi — aturan bisnis B01–B15, normalisasi 1NF/2NF/3NF, dan kriteria UAS U01–U15.
- Catatan revisi UTS kelompok (diarsipkan terpisah; ringkasannya sudah dipindahkan ke dokumen-dokumen di `docs/`).

### Penggunaan bantuan AI

Sebagian kode, tes, dan dokumentasi dalam proyek ini disusun **dengan bantuan asisten AI** (Gemini dan WorkBuddy AI), khususnya untuk:

- penyusunan kerangka matriks izin terpusat (`PERMISSIONS`) dan fungsi `require()`;
- penulisan **114 tes** `pytest` beserta fixture database sementara; berkas root `database.py`, `keamanan.py`, `laporan.py`, `laporan_owner.py`, `data_awal.py`, `seed_transaksi.py`;
- perancangan ulang data simulasi tiga periode;
- penyuntingan awal dokumen di folder `docs/`.

**Semua keluaran AI telah kami tinjau, uji, dan sesuaikan sendiri.** Keputusan desain — pembagian tugas tiga peran, aturan bisnis, skema basis data, dan pemilihan KPI dashboard — merupakan hasil diskusi kelompok dan bukan keluaran mentah dari AI. Setiap baris kode yang berjalan telah diverifikasi lewat `pytest` (**114 tes lulus**) dan pengujian black-box manual (23 skenario, lihat `docs/03_hasil_pengujian.md`). Bila terdapat kekeliruan, sepenuhnya menjadi tanggung jawab kelompok.

---

## 🔒 Batasan versi ini

- Owner bersifat **baca-saja** secara sengaja — tidak dapat menulis data apa pun, termasuk membatalkan transaksi.
- Belum ada pembayaran online; pembayaran dicatat manual oleh Admin atau diajukan sendiri oleh Penghuni lalu tercatat langsung (tanpa gerbang verifikasi pembayaran).
- Nominal pembayaran harus penuh sesuai harga sewa (belum ada pembayaran sebagian).
- Peran akun tidak dapat diubah dari antarmuka; buat akun baru bila peran perlu berbeda.
- Kuitansi berupa dokumen HTML siap cetak; PDF dihasilkan melalui dialog cetak browser (*Save as PDF*).
- Belum ada deposit, token listrik, atau pengingat WhatsApp.

---

© 2026 KOSPACE · Sistem Administrasi Pengelolaan Kos · Kelompok 4
