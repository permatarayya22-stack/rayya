# 🏡 KOSPACE — Sistem Administrasi Pengelolaan Kos

Aplikasi administrasi kos dengan **login multi-peran tiga tingkat**. Data operasional disimpan di **SQLite**, sedangkan akun pengguna disimpan di **Supabase Postgres** dengan password ter-hash **Argon2id**. Dibangun dengan **Python** dan **Streamlit**.

Seluruh antarmuka menggunakan **Bahasa Indonesia**. Ada tiga peran: **Owner** (akses tertinggi, termasuk kelola akun Admin dan laporan keuangan), **Admin** (operasional harian + verifikasi pendaftaran penghuni), dan **Penghuni** (hanya data miliknya sendiri).

> **Model tiga peran (v1.2)** — peran lama `admin` / `pengelola` / `penghuni` dilebur menjadi **Owner / Admin / Penghuni**. Akun `pengelola` lama otomatis dipetakan menjadi Admin, dan data Kamar, Penghuni, Sewa, serta Pembayaran tetap utuh.

---

## ✨ Fitur utama

| Halaman | Isi |
|---|---|
| 🏠 **Dashboard** | **Owner**: ringkasan kamar, okupansi, penerimaan periode, tunggakan, ringkasan keuangan (nilai kontrak, jumlah akun menunggu), grafik pendapatan, dan akses cepat ke kelola Admin. **Admin**: ringkasan operasional, data sewa, status pembayaran, dan daftar pendaftaran yang menunggu verifikasi. **Penghuni**: kamar, tipe, harga, masa sewa, status sewa & pembayaran, serta riwayat pembayaran sendiri. |
| 🚪 **Kamar** | Daftar dan filter 25 kamar, rekap per tipe, tambah kamar, detail kamar, ubah, dan hapus dengan pengaman B10. |
| 👤 **Penghuni** | Daftar dan pencarian penghuni, tambah, detail profil, riwayat sewa/pembayaran, ubah, dan hapus dengan pengaman B10. |
| 📄 **Sewa** | Daftar kontrak, pembuatan sewa dengan deteksi bentrok, detail tagihan per periode, catat pembayaran, akhiri sewa, ubah tanggal/harga, dan hapus dengan pengaman B10. |
| 💳 **Pembayaran** | Daftar tagihan per periode dengan status otomatis, pencatatan pembayaran, riwayat transaksi, detail pembayaran, **kuitansi siap cetak (A5)**, dan **pembatalan pembayaran beralasan** (bukan hapus permanen, sehingga jejak audit tetap ada dan periode dapat dibayar ulang). |
| 🕘 **Riwayat** | Riwayat per penghuni, riwayat per kamar, linimasa transaksi, dan log aktivitas sistem **beserta pelaku (username)** setiap tindakan. |
| ⚙️ **Pengaturan** | Informasi database, ekspor CSV/ZIP, dokumentasi aturan bisnis, daftar pengguna (sesuai peran), dan profil sendiri. Tindakan pemeliharaan (muat ulang data contoh, hapus transaksi, bersihkan penghuni, reset total) **hanya Owner**. |
| 👥 **Akun Admin** | **Khusus Owner.** Buat, ubah, aktifkan/nonaktifkan, dan reset password akun Admin. Owner tidak dapat menghapus atau mengambil alih akun Owner. |
| 🛡️ **Verifikasi Penghuni** | **Owner & Admin.** Menyetujui atau menolak pendaftaran akun Penghuni, dan **menghubungkannya ke data penghuni yang sudah ada** (tidak membuat data penghuni duplikat). |
| 🔐 **Masuk, Daftar & Cek Status** | Satu halaman masuk untuk tiga peran. Tab **Daftar** khusus calon Penghuni (tanpa pilihan peran). Tab **Cek Status** menampilkan status pendaftaran. Ganti password mandiri tersedia di sidebar; akun dengan password sementara **wajib** mengganti sebelum masuk dashboard. |

Fitur pendukung:

- Status **kamar**, **sewa**, dan **pembayaran** diperbarui otomatis.
- Pencegahan **jadwal sewa bertabrakan** pada kamar yang sama.
- **Harga sewa disalin** saat kontrak dibuat agar riwayat tidak berubah ketika harga kamar berubah.
- **Log aktivitas** untuk tambah, ubah, hapus, pembayaran, pembatalan, dan reset — mencatat **pelaku** (username) yang menjalankannya.
- **Pembatalan pembayaran beralasan**: baris pembayaran tidak dihapus permanen, tetap tersimpan sebagai jejak audit, dan periode yang dibatalkan boleh dibayar ulang.
- **Kuitansi pembayaran siap cetak** dari detail pembayaran (ukuran A5): pratinjau, tombol cetak/Simpan PDF, dan unduhan HTML mandiri. Hanya tersedia untuk pembayaran aktif; nominal disertai terbilang dan cap **LUNAS**.
- **Ganti sandi mandiri** untuk semua peran; tindakan khusus admin (kelola akun, reset password, pemeliharaan database) ditolak di lapisan logika, bukan hanya dengan menonaktifkan tombol.
- Ekspor data ke **CSV** dan **ZIP berisi 5 CSV**.
- Pesan kesalahan yang ramah untuk pelanggaran aturan bisnis.
- Tombol aksi pada Dashboard langsung membuka tab yang dituju (mis. **Catat pembayaran** membuka tab pencatatan).
- Tampilan responsif dengan sidebar, kartu statistik, badge status, dan grafik.

---

## 🖼️ Tampilan aplikasi

Dashboard dengan pemilih periode:

![Dashboard dengan filter bulan/tahun](docs/tampilan/dashboard-periode.png)

Pembayaran yang dibatalkan tetap tersimpan sebagai jejak audit:

![Detail pembayaran dibatalkan](docs/tampilan/pembayaran-dibatalkan.png)

Log aktivitas menampilkan pelaku:

![Log aktivitas dengan kolom pelaku](docs/tampilan/riwayat-log-pelaku.png)

Ganti sandi mandiri dari sidebar:

![Form ganti sandi](docs/tampilan/ganti-sandi.png)

Kuitansi pembayaran siap cetak (A5):

![Kuitansi pembayaran](docs/tampilan/kuitansi.png)

Screenshot lain (portal penghuni, kelola pengguna, pembayaran ulang setelah pembatalan) ada di folder [`docs/tampilan`](docs/tampilan).

---

## 🧱 Teknologi

- **Python 3.10+** (diuji pada Python 3.14)
- **Streamlit** 1.50+ (diuji pada 1.63)
- **SQLite** (modul bawaan Python)
- **Supabase Postgres** + **psycopg** 3.2+ (tabel pengguna)
- **Argon2id** + **argon2-cffi** (hashing password)
- **pandas** 2.0+ (tabel dan ekspor CSV)
- **Altair** 5.0+ (grafik bawaan Streamlit)

---

## 🚀 Cara menjalankan

### 1. Buka folder proyek di VS Code

Buka terminal VS Code, lalu masuk ke folder proyek:

```powershell
cd "C:\Users\LENOVO\Downloads\KOSPACE FINAL"
```

### 2. (Disarankan) Buat virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Jika PowerShell menolak aktivasi, jalankan sekali:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 3. Pasang dependensi

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### 4. Jalankan aplikasi

```powershell
streamlit run app.py
```

Atau:

```powershell
python -m streamlit run app.py
```

Browser akan terbuka otomatis di `http://localhost:8501`.

### 5. Menghentikan aplikasi

Tekan `Ctrl + C` di terminal.

---

## 🔐 Login & akun pengguna

1. Buat project di [Supabase](https://supabase.com), lalu salin connection string **Session Pooler** (IPv4) dari Dashboard > Connect.
2. Salin `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml`, lalu isi `DATABASE_URL`. Di Streamlit Community Cloud, isi nilai yang sama di **Settings > Secrets**. Alternatif: jalankan `python scripts/isi_secrets.py` lalu tempel connection string (password DB akan di-URL-encode otomatis).
3. Saat aplikasi dijalankan pertama kali, tabel `users` dibuat dan **akun awal Owner & Admin dibuat satu kali** dari daftar di bawah. Penanda `akun_awal_v2` di tabel `meta` mencegah akun dibuat ulang setiap start.
4. Lima percobaan login gagal berturut-turut membuat akun terkunci selama 15 menit.
5. Password disimpan sebagai hash Argon2id (parameter `t=3, m=64 MiB, p=4`); password asli tidak pernah disimpan maupun ditampilkan.

### Akun awal (dibuat sekali, wajib ganti password)

| Nama | Username | Password awal | Peran |
|---|---|---|---|
| Rayya | `owner.rayya` | `ownerkospace2026` | Owner |
| Aurel | `admin.aurel` | `admin1aurel#kospace` | Admin |
| Alya | `admin.alya` | `admin1alya#kospace` | Admin |
| Shintia | `admin.shintia` | `admin1shintia#kospace` | Admin |

Keempat akun dibuat dengan status **Aktif** dan penanda `harus_ganti_password`. Saat login pertama, pengguna **diwajibkan** mengganti password sebelum dashboard dapat diakses — jadi password di atas hanya berlaku sekali. Bila perlu mengembalikan akun awal ke kondisi semula, Owner dapat memakai **👥 Akun Admin → 🔁 Akun awal Owner & Admin** (hanya terlihat oleh Owner).

### Peran pengguna

| Peran | Navigasi | Hak & batasan |
|---|---|---|
| **Owner** | Dashboard Owner, Kamar, Penghuni, Sewa, Pembayaran, Riwayat, Pengaturan, **Akun Admin**, Verifikasi Penghuni | Akses tertinggi: seluruh dashboard, verifikasi & reset password semua akun, laporan/rekapitulasi keuangan, membuat & menonaktifkan Admin, tindakan pemeliharaan database. |
| **Admin** | Dashboard Admin, Kamar, Penghuni, Sewa, Pembayaran, Riwayat, Pengaturan, Verifikasi Penghuni | Operasional harian + verifikasi pendaftaran + reset password **Penghuni**. **Tidak dapat** membuat/mengubah Owner atau Admin lain, mengubah peran, mereset password Owner/Admin lain, atau menjalankan pemeliharaan database. |
| **Penghuni** | Dashboard Penghuni | Hanya data sendiri: kamar, tipe & harga, masa sewa, status sewa, status pembayaran, riwayat pembayaran sendiri. Dapat mengubah profil terbatas dan password sendiri. Tidak dapat melihat data penghuni lain, mengubah kamar/sewa/pembayaran, atau membuka dashboard Owner/Admin. |

Pembatasan ditegakkan **di lapisan backend**, bukan hanya dengan menyembunyikan menu: setiap halaman memanggil `auth.require_owner()` / `require_operational()` / `require_accounts()`, dan setiap fungsi tulis di `logic.py` memeriksa peran lewat `_wajib_operasional()` sebelum menyentuh database. Penghuni yang mencoba menembak fungsi tulis akan mendapat `BusinessError`.

### Ganti sandi mandiri

Setiap pengguna yang sudah masuk dapat membuka **🔑 Ganti sandi** di sidebar, lalu mengisi password lama, password baru (minimal 12 karakter), dan ulangi password baru. Password lama diverifikasi dengan hash tersimpan, password baru tidak boleh sama dengan yang lama, dan perubahan dicatat di log aktivitas. Owner dapat mereset password Admin **dan** Penghuni; Admin hanya dapat mereset password Penghuni. Password hasil reset otomatis bertanda `harus_ganti_password` sehingga wajib diganti saat login berikutnya.

### Pendaftaran mandiri (tab Daftar)

- Tab **📝 Daftar** terbuka untuk umum dan **hanya membuat akun berperan Penghuni** — tidak ada pemilih peran di formulir (peran dipaksa `penghuni` di backend).
- Isian: nama lengkap, nomor telepon, username, password, konfirmasi password. Password minimal 12 karakter dan konfirmasi harus sama.
- Username harus unik (dicek case-insensitive lewat indeks `users_username_lower_idx`) dan boleh memakai titik, mis. `sari.dewi`. Karakter yang diizinkan: huruf kecil, angka, titik, garis bawah, strip (3–50 karakter).
- Akun baru berstatus **Menunggu Verifikasi** dan **tidak dapat masuk** sebelum disetujui.
- Owner atau Admin membuka **🛡️ Verifikasi Penghuni**, memilih pendaftar, lalu menghubungkannya ke **data penghuni yang sudah ada**. Sistem menolak bila data penghuni tersebut sudah tertaut ke akun aktif lain.
- **Pendaftaran tidak membuat data penghuni baru** dan tidak melakukan pemesanan kamar otomatis. Bila orang tersebut belum ada di data penghuni, tambahkan dulu lewat **👤 Penghuni → ➕ Tambah penghuni**.
- Pendaftar dapat memeriksa statusnya di tab **🔎 Cek Status**.

### Mode demo lokal (SQLite)

- Untuk demo tanpa Supabase, isi `DATABASE_URL = "sqlite:///kospace.db"` di secrets (atau lewat environment variable `DATABASE_URL`, yang diprioritaskan).
- Akun awal Owner & Admin tetap dibuat otomatis dengan aturan yang sama, termasuk kewajiban ganti password.
- Tidak ada kartu kredensial demo di halaman login: password awal hanya ditampilkan di README ini dan wajib diganti pada login pertama.
- Untuk mengembalikan akun awal ke password di tabel atas, buka **👥 Akun Admin → 🔁 Akun awal Owner & Admin** sebagai Owner.

> File `.streamlit/secrets.toml` sudah masuk `.gitignore`. Jangan commit kredensial asli.

### Pengujian peran

Tiga skrip uji otomatis tersedia dan **selalu berjalan pada salinan database** (`backup/kospace-before-3role.db`), sehingga data asli tidak tersentuh:

```powershell
python scripts/uji_peran.py        # 83 pemeriksaan: migrasi, akun awal, login, RBAC, isolasi data
python scripts/uji_apptest.py      # 47 pemeriksaan: UI login form + semua halaman per peran
python scripts/uji_alur_daftar.py  # 17 pemeriksaan: daftar -> verifikasi -> login lewat form UI
```

---

## 💾 Database

- Lokasi SQLite: `kospace.db` di folder proyek yang sama dengan `app.py`.
- Tabel `users` berada di Supabase Postgres agar akun tetap ada saat Streamlit Cloud reboot/redeploy. Kolom: `id`, `nama`, `username` (unik, case-insensitive), `telepon`, `password_hash`, `role` (`owner`/`admin`/`penghuni`), `penghuni_id` (FK opsional ke data penghuni; kosong untuk Owner/Admin), `status_akun` (`Aktif`/`Menunggu Verifikasi`/`Ditolak`/`Nonaktif`), `harus_ganti_password`, `is_active`, `failed_attempts`, `locked_until`, `created_at`, `updated_at`, `last_login_at`.
- Migrasi otomatis: kolom lama `is_admin` dikonversi ke `role` lalu dihapus; `pemilik` → `owner`; nilai peran lain → `penghuni`. Penghuni lama tanpa `penghuni_id` dinonaktifkan **hanya sekali saat migrasi** agar tidak melihat data kosong. Akun pendaftar baru tidak terpengaruh.
- Format tanggal di database: **YYYY-MM-DD**.
- Format tanggal di tampilan: **DD-MM-YYYY**.
- Foreign key SQLite selalu diaktifkan (`PRAGMA foreign_keys = ON`).
- Database, 25 kamar, dan data contoh dibuat otomatis pada saat aplikasi pertama kali dijalankan.

### Skema utama

| Tabel | Primary Key | Atribut |
|---|---|---|
| `kamar` | `id_kamar` | `nomor_kamar` (unik), `tipe`, `harga_bulanan`, `fasilitas`, `status` |
| `penghuni` | `id_penghuni` | `nama`, `telepon`, `telepon_ortu`, `alamat` |
| `sewa` | `id_sewa` | `id_penghuni` (FK), `id_kamar` (FK), `tanggal_mulai`, `tanggal_selesai`, `durasi`, `harga_bulanan`, `status_sewa` |
| `pembayaran` | `id_pembayaran` | `id_sewa` (FK), `periode_bulan`, `periode_tahun`, `tanggal_bayar`, `nominal`, `status_pembayaran`, `dibatalkan`, `alasan_batal`, `dibatalkan_pada` |

Tabel tambahan:

- `log_aktivitas` — jejak aktivitas sistem, termasuk kolom `pengguna` (pelaku; `NULL`/`sistem` untuk tindakan CLI atau seed).
- `meta` — penanda inisialisasi dan status data contoh.

Skema `kospace.db` lama dimigrasi otomatis saat aplikasi dijalankan: kolom `pengguna` ditambahkan ke `log_aktivitas`, kolom pembatalan ditambahkan ke `pembayaran`, dan constraint `UNIQUE` lama diganti indeks unik parsial `uq_bayar_aktif` yang hanya berlaku untuk pembayaran aktif (`dibatalkan = 0`).

### Format ID otomatis

| Entitas | Format | Contoh |
|---|---|---|
| Kamar | `K` + 3 digit | `K001` |
| Penghuni | `P` + 3 digit | `P001` |
| Sewa | `S` + 3 digit | `S001` |
| Pembayaran | `BY` + 3 digit | `BY001` |

Nomor kamar (A01, B01, C01) adalah kode bisnis yang dikenal pemilik dan **harus unik**.

---

## 📐 Data kamar standar

| Tipe | Nomor | Jumlah | Harga/bulan | Fasilitas |
|---|---|---|---|---|
| Tipe A | A01–A05 | 5 | Rp1.300.000 | AC, Wi-Fi, kamar mandi dalam |
| Tipe B | B01–B10 | 10 | Rp950.000 | AC, Wi-Fi, kamar mandi luar |
| Tipe C | C01–C10 | 10 | Rp700.000 | Kipas angin, Wi-Fi, kamar mandi luar |

Total: **25 kamar**.

---

## 📋 Aturan bisnis yang diterapkan

### B01 — Nomor kamar unik
Nomor kamar tidak boleh sama dengan kamar lain. Sistem menolak penambahan atau perubahan nomor yang sudah dipakai.

### B06 — Tanggal selesai setelah tanggal mulai
Sewa ditolak jika `tanggal_selesai <= tanggal_mulai`. Untuk mode durasi otomatis, tanggal selesai dihitung inklusif:
`selesai = tanggal_mulai + durasi bulan − 1 hari`.

### B08 — Nominal pembayaran
Nominal harus **lebih dari 0** dan **sama dengan `harga_bulanan` pada sewa**. Pembayaran sebagian belum didukung. Nominal berbeda ditolak dengan pesan yang menjelaskan harga yang benar.

### B10 — Larangan hapus data yang memiliki riwayat
- Kamar tidak bisa dihapus jika memiliki riwayat sewa.
- Penghuni tidak bisa dihapus jika memiliki catatan sewa.
- Sewa tidak bisa dihapus jika sudah memiliki pembayaran.
- **Pembayaran tidak dihapus permanen.** Salah catat dikoreksi dengan **Batalkan** disertai alasan; baris tetap tersimpan sebagai jejak audit dan tidak dihitung dalam rekap, tagihan, maupun penerimaan.

### B14 — Satu periode hanya sekali (untuk pembayaran aktif)
Satu sewa hanya boleh memiliki **satu pembayaran aktif** untuk kombinasi bulan dan tahun yang sama. Upaya pembayaran ganda ditolak. Database menegakkannya dengan indeks unik parsial `uq_bayar_aktif` pada `(id_sewa, periode_bulan, periode_tahun) WHERE dibatalkan = 0`. Setelah pembayaran dibatalkan, periode tersebut sah untuk dibayar ulang (baris lama tetap tersimpan dengan `dibatalkan = 1`).

### Deteksi jadwal bertabrakan
Dua sewa pada kamar yang sama dianggap bentrok jika:

```
mulai_baru <= selesai_lama  DAN  selesai_baru >= mulai_lama
```

Sistem menampilkan detail sewa yang bentrok dan menyarankan tanggal mulai setelah sewa terakhir berakhir. Pemeriksaan dilakukan saat membuat dan mengubah sewa.

### Status otomatis

**Status kamar**
- `Ditempati` — ada sewa `Aktif` yang mencakup tanggal hari ini.
- `Tersedia` — tidak ada sewa seperti itu.

**Status sewa**
- `Aktif` — tanggal selesai belum terlewati.
- `Selesai` — tanggal selesai sudah terlewati, atau sewa diakhiri lebih awal.

**Status pembayaran per periode**
- `Lunas` — ada pembayaran aktif untuk periode tersebut.
- `Dibatalkan` — pembayaran pernah dicatat lalu dibatalkan beserta alasannya; baris tetap tampil di riwayat tetapi tidak dihitung sebagai penerimaan.
- `Belum Dibayar` — belum dibayar dan belum melewati jatuh tempo.
- `Terlambat` — belum dibayar dan sudah melewati jatuh tempo.

Jatuh tempo adalah **tanggal 10** setiap bulan. Untuk periode pertama, jatuh tempo tidak boleh mendahului tanggal masuk sewa.

### Normalisasi basis data
- **1NF** — setiap kolom berisi satu nilai dan setiap tabel memiliki primary key.
- **2NF** — primary key satu kolom, sehingga tidak ada ketergantungan parsial.
- **3NF** — data penghuni dan kamar tidak diduplikasi di sewa/pembayaran, kecuali `harga_bulanan` yang sengaja disalin sebagai snapshot harga kontrak.

---

## 🧪 Data contoh

Pada run pertama, aplikasi otomatis mengisi:

- 25 kamar standar.
- 6 penghuni contoh.
- 6 kontrak sewa dengan tanggal relatif terhadap hari ini.
- 16 pembayaran, termasuk satu periode yang sengaja terlambat untuk menguji status `Terlambat`.
- Akun awal Owner & Admin (`owner.rayya`, `admin.aurel`, `admin.alya`, `admin.shintia`) dibuat otomatis satu kali.

Data contoh dapat dimuat ulang atau dihapus melalui **Pengaturan → Database**.

> **Penting:** menu **Muat ulang data contoh** menghapus seluruh sewa, pembayaran, dan penghuni, lalu mengisi ulang data contoh. Gunakan dengan hati-hati.

### Reset

- **Hapus semua sewa & pembayaran** — mempertahankan kamar dan penghuni.
- **Bersihkan penghuni tanpa riwayat** — hanya menghapus penghuni yang belum pernah memiliki sewa.
- **Reset total** — menghapus semua data dan membuat ulang 25 kamar kosong. Konfirmasi dengan mengetik `RESET`.

Untuk memulai dari nol sepenuhnya, hentikan aplikasi, hapus `kospace.db`, lalu jalankan ulang. Database baru akan dibuat beserta data contoh.

---

## 📤 Ekspor data

Di **Pengaturan → Ekspor data** tersedia:

- ZIP berisi `kamar.csv`, `penghuni.csv`, `sewa.csv`, `pembayaran.csv`, dan `tagihan.csv`.
- Unduhan CSV terpisah untuk setiap entitas.
- CSV `pembayaran` / `tagihan` memuat kolom `dibatalkan`, `alasan_batal`, dan `dibatalkan_pada` agar pembatalan tetap terlihat; CSV log memuat kolom `pelaku`.
- CSV menggunakan encoding UTF-8 dan tanggal format database `YYYY-MM-DD` agar mudah diolah di Excel.

Daftar tagihan dan riwayat pembayaran juga dapat diunduh langsung dari halaman **Pembayaran**, sedangkan linimasa dan log dapat diunduh dari halaman **Riwayat**.

---

## 📁 Struktur proyek

```text
KOSPACE FINAL/
├── app.py                     # Entry point Streamlit, sidebar, navigasi per peran
├── requirements.txt           # Dependensi Python
├── README.md
├── kospace.db                 # Database SQLite (dibuat otomatis)
├── .streamlit/
│   └── config.toml            # Tema dan konfigurasi server
├── scripts/
│   └── cek_database.py        # Diagnosa koneksi DATABASE_URL (Supabase/SQLite)
└── kospace/
    ├── __init__.py
    ├── db.py                  # Skema, koneksi, query baca, seed kamar
    ├── logic.py               # Aturan bisnis, validasi, status, laporan
    ├── auth.py                # Sesi, validasi peran, create_user, login
    ├── users.py               # Tabel users + migrasi skema (SQLite/Postgres)
    ├── ui.py                  # CSS, komponen tampilan, format, navigasi
    ├── components.py          # Form pembayaran yang dipakai ulang
    └── views/
        ├── dashboard.py
        ├── kamar.py
        ├── penghuni.py
        ├── sewa.py
        ├── pembayaran.py
        ├── riwayat.py
        ├── pengaturan.py
        └── portal.py          # Portal baca-saja untuk peran Penghuni
```

---

## 🛠️ Pemecahan masalah

| Masalah | Solusi |
|---|---|
| `streamlit: command not found` | Jalankan `python -m streamlit run app.py` atau pastikan virtual environment aktif. |
| Port 8501 sudah dipakai | Jalankan `python -m streamlit run app.py --server.port 8502`. |
| Perubahan kode tidak muncul | Muat ulang browser atau hentikan lalu jalankan ulang Streamlit. |
| Data ingin dikembalikan ke contoh | **Pengaturan → Database → Muat ulang data contoh**. |
| Aplikasi ingin benar-benar kosong | **Pengaturan → Database → Reset total** atau hapus `kospace.db` saat aplikasi berhenti. |
| Database terkunci | Pastikan hanya satu proses Streamlit yang berjalan dan tutup koneksi lain ke `kospace.db`. |

---

## 🔒 Batasan versi ini

- Portal penghuni tidak dapat mengubah data sewa/pembayaran; belum ada pembayaran mandiri dari portal (Penghuni dapat memperbarui profil terbatas dan password sendiri).
- Akun baru melalui pendaftaran mandiri selalu berperan **Penghuni** dan wajib diverifikasi Owner/Admin sebelum bisa masuk.
- Peran akun tidak dapat diubah dari UI; buat akun baru bila peran perlu berbeda (khusus Admin, dibuat oleh Owner).
- Belum ada pembayaran online.
- Belum ada deposit, token listrik, atau pengingat WhatsApp.
- Kuitansi berupa dokumen HTML siap cetak; PDF dihasilkan melalui dialog cetak browser (**Save as PDF**), belum ada PDF yang dibuat di server. Kuitansi diunduh dari halaman **Pembayaran**, belum tersedia di portal penghuni.
- Nominal pembayaran harus penuh sesuai harga sewa (tidak ada pembayaran sebagian).

---

## 👩‍💻 Tim penyusun

**Kelompok 4** — Pemrograman Bisnis & Perancangan Sistem Administrasi

| Nama | NIM |
|---|---|
| Alya Nafisah | 4.52.24.3.02 |
| Marensya Aurellya | 4.52.24.3.15 |
| Permata Rayya A. A. | 4.52.24.3.21 |
| Shintia Nova P. A. | 4.52.24.3.25 |

Dosen pengampu: **Dwi Budi Santoso, S.Kom., M.Kom.**

---

© 2026 KOSPACE · Sistem Administrasi Pengelolaan Kos
