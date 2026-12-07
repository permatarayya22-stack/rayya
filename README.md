# 🏡 KOSPACE — Sistem Administrasi Pengelolaan Kos

Aplikasi administrasi kos dengan **login multi-peran** (akun dibuat admin atau daftar mandiri dengan kode undangan). Data operasional disimpan di **SQLite**, sedangkan akun pengguna disimpan di **Supabase Postgres** dengan password ter-hash **Argon2id**. Dibangun dengan **Python** dan **Streamlit**.

Seluruh antarmuka menggunakan **Bahasa Indonesia**. Ada tiga peran: **Admin** (akses penuh + kelola akun), **Pengelola** (halaman operasional tanpa kelola akun dan tanpa tindakan pemeliharaan database), dan **Penghuni** (portal baca-saja untuk kamar, kontrak, dan tagihannya sendiri).

---

## ✨ Fitur utama

| Halaman | Isi |
|---|---|
| 🏠 **Dashboard** | Ringkasan kamar, okupansi, penerimaan periode (bisa dipilih bulan/tahun), tunggakan, grafik pendapatan 6 bulan yang mengikuti periode terpilih, pembayaran terbaru, sewa aktif, dan aktivitas terakhir. |
| 🚪 **Kamar** | Daftar dan filter 25 kamar, rekap per tipe, tambah kamar, detail kamar, ubah, dan hapus dengan pengaman B10. |
| 👤 **Penghuni** | Daftar dan pencarian penghuni, tambah, detail profil, riwayat sewa/pembayaran, ubah, dan hapus dengan pengaman B10. |
| 📄 **Sewa** | Daftar kontrak, pembuatan sewa dengan deteksi bentrok, detail tagihan per periode, catat pembayaran, akhiri sewa, ubah tanggal/harga, dan hapus dengan pengaman B10. |
| 💳 **Pembayaran** | Daftar tagihan per periode dengan status otomatis, pencatatan pembayaran, riwayat transaksi, detail pembayaran, **kuitansi siap cetak (A5)**, dan **pembatalan pembayaran beralasan** (bukan hapus permanen, sehingga jejak audit tetap ada dan periode dapat dibayar ulang). |
| 🕘 **Riwayat** | Riwayat per penghuni, riwayat per kamar, linimasa transaksi, dan log aktivitas sistem **beserta pelaku (username)** setiap tindakan. |
| ⚙️ **Pengaturan** | Informasi database, ekspor CSV/ZIP, dokumentasi aturan bisnis, kelola akun pengguna (khusus admin), dan profil tim. Tindakan pemeliharaan (muat ulang data contoh, hapus transaksi, bersihkan penghuni, reset total) hanya dapat dijalankan **admin**. |
| 🔐 **Masuk & Daftar** | Tab **Masuk** dengan username/password dan tab **Daftar** dengan kode undangan (akun baru otomatis Pengelola). Setiap pengguna yang sudah masuk dapat **mengganti sandinya sendiri** melalui sidebar. Sesi disimpan di `st.session_state` dan tombol keluar ada di sidebar. |
| 🏡 **Portal Saya** | Hanya untuk akun berperan Penghuni: kamar yang dihuni, kontrak sewa, seluruh tagihan per periode beserta status, dan riwayat pembayaran milik akun tersebut (baca-saja). |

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
2. Salin `.streamlit/secrets.toml.example` menjadi `.streamlit/secrets.toml`, lalu isi `DATABASE_URL`, `ADMIN_USERNAME`, dan `ADMIN_PASSWORD`. Di Streamlit Community Cloud, isi nilai yang sama di **Settings > Secrets**. Alternatif: jalankan `.venv\Scripts\python scripts\isi_secrets.py` lalu tempel connection string dan ikuti prompt (password DB akan di-URL-encode otomatis).
3. Saat aplikasi dijalankan dan tabel `users` masih kosong, akun admin pertama dibuat otomatis dari `ADMIN_USERNAME` / `ADMIN_PASSWORD` (password minimal 12 karakter).
4. Setelah masuk, admin dapat menambah akun, mereset password, dan menonaktifkan akun di **Pengaturan > Pengguna**.
5. Lima percobaan login gagal berturut-turut membuat akun terkunci selama 15 menit.
6. Password disimpan sebagai hash Argon2id (parameter `t=3, m=64 MiB, p=4`); password asli tidak pernah disimpan.

### Ganti sandi mandiri

Setiap pengguna yang sudah masuk — **Admin**, **Pengelola**, maupun **Penghuni** — dapat membuka **🔑 Ganti sandi** di sidebar, lalu mengisi password lama, password baru (minimal 12 karakter), dan ulangi password baru. Password lama diverifikasi dengan hash yang tersimpan, password baru tidak boleh sama dengan yang lama, dan perubahan dicatat di log aktivitas sebagai `username mengganti password sendiri`. Fitur ini tidak bergantung pada admin; admin tetap dapat mereset password akun lain di **Pengaturan > Pengguna**.

### Peran pengguna

| Peran | Navigasi | Catatan |
|---|---|---|
| **Admin** | Dashboard, Kamar, Penghuni, Sewa, Pembayaran, Riwayat, Pengaturan | Akses penuh, termasuk tab **👥 Pengguna** dan seluruh tindakan pemeliharaan database. |
| **Pengelola** | Dashboard, Kamar, Penghuni, Sewa, Pembayaran, Riwayat, Pengaturan | Operasional harian. Tidak melihat tab **👥 Pengguna** dan tombol pemeliharaan database dinonaktifkan. |
| **Penghuni** | Portal Saya | Hanya melihat data miliknya. Akun penghuni wajib dihubungkan ke satu baris tabel `penghuni` saat dibuat. |

Saat admin membuat akun berperan **Penghuni** di **Pengaturan → Pengguna**, admin memilih data penghuni yang akan ditautkan. Akun tanpa tautan ditolak agar portal tidak menampilkan data orang lain. Peran dapat diubah dengan membuat ulang akun (belum ada editor peran di UI).

#### Contoh pengisian akun

Admin membuka **⚙️ Pengaturan → 👥 Pengguna → Tambah pengguna baru**, lalu mengisi:

| Peran | Data penghuni | Username | Password awal | Hasil login |
|---|---|---|---|---|
| `Pengelola` | — (tidak muncul) | `pengelola.kos` | `KelolaKos2026!` | Menu operasional penuh, tanpa tab Pengguna |
| `Penghuni` | `Salsabila Putri · A01 · P001` | `penghuni.salsa` | `SalsaKos2026!` | Hanya **🏡 Portal Saya** milik Salsabila |
| `Penghuni` | `Nadia Rahma · A02 · P002` | `penghuni.nadia` | `NadiaKos2026!` | Hanya **🏡 Portal Saya** milik Nadia |

Aturan pengisian: **username** huruf kecil/angka/titik/garis bawah, 3–50 karakter; **password** minimal 12 karakter. Label pada pilihan *Data penghuni* mengikuti format `Nama · Kamar · ID` — pastikan nama dan kamarnya cocok dengan orang yang akan diberi akun. Nilai di atas hanya contoh; ganti password sebelum dipakai sungguhan.

> Contoh label di atas mengacu pada **data contoh bawaan**. Jika database sudah direset atau data penghuni dihapus, pilihan *Data penghuni* akan kosong dan menampilkan arahan untuk menambah penghuni dulu lewat menu **👤 Penghuni** (atau memuat ulang data contoh di **Pengaturan → Database**).

Setelah akun dibuat, penghuni login sendiri di tab **🔑 Masuk** dengan username dan password tersebut — tidak perlu didampingi admin lagi.

### Pendaftaran mandiri (tab Daftar)

- Isi `SIGNUP_CODE` di secrets untuk mengaktifkan tab **Daftar** pada halaman login. Tanpa `SIGNUP_CODE`, tab tetap tampil tetapi menampilkan pesan bahwa pendaftaran dinonaktifkan.
- Pengelola baru mendaftar dengan username, password (minimal 12 karakter), dan kode undangan. Kode dibandingkan secara aman (`hmac.compare_digest`).
- Akun hasil pendaftaran selalu berperan **Pengelola** (non-admin). Admin tetap dapat menonaktifkan atau mereset password akun tersebut di **Pengaturan > Pengguna**.
- Setelah berhasil daftar, pengguna diarahkan kembali ke tab Masuk dengan username terisi.

### Mode demo lokal (SQLite)

- Untuk demo tanpa Supabase, isi `DATABASE_URL = "sqlite:///kospace_auth.db"` di secrets.
- Halaman login menampilkan kartu **Akun demo** berisi username dan password dari `ADMIN_USERNAME` / `ADMIN_PASSWORD`.
- Kartu itu hanya muncul jika password di secrets masih cocok dengan hash di database. Bila password diganti lewat **Pengaturan > Pengguna**, kartu disembunyikan agar tidak menampilkan kredensial yang salah.
- Kartu demo tidak pernah muncul saat memakai Supabase, sehingga aman untuk produksi.
- Tab **Daftar** ikut menampilkan kartu **Kode undangan demo** berisi nilai `SIGNUP_CODE`, juga hanya pada mode SQLite.
- Saat data contoh dimuat (run pertama atau tombol **Muat ulang data contoh**), aplikasi otomatis membuat/menyegarkan akun demo berikut:

  | Username | Password | Peran | Data penghuni |
  |---|---|---|---|
  | `aysalova` | `KelolaKos2026!` | Pengelola | — |
  | `penghuni.intan` | `IntanKos2026!` | Penghuni | Intan Permata |
  | `penghuni.salsa` | `SalsaKos2026!` | Penghuni | Salsabila Putri |

  Akun demo diaktifkan kembali dan password-nya dikembalikan ke nilai di atas setiap data contoh dimuat ulang. Pada mode SQLite akun dibuat otomatis. Pada mode Supabase (aplikasi online), buka **Pengaturan → Pengguna → Akun demo → Buat / segarkan akun demo** satu kali; tombol ini juga memakai password yang sama.

> File `.streamlit/secrets.toml` sudah masuk `.gitignore`. Jangan commit kredensial asli.

---

## 💾 Database

- Lokasi SQLite: `kospace.db` di folder proyek yang sama dengan `app.py`.
- Tabel `users` berada di Supabase Postgres agar akun tetap ada saat Streamlit Cloud reboot/redeploy. Kolom: `id`, `username`, `password_hash`, `role` (`admin`/`pengelola`/`penghuni`), `penghuni_id` (tautan opsional ke data penghuni), `is_active`, `created_at`, `last_login_at`, serta kolom penguncian percobaan login. Skema lama dengan `is_admin` dimigrasi otomatis.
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
- Pada mode SQLite, tiga akun demo (`aysalova`, `penghuni.intan`, `penghuni.salsa`) dibuat/disegarkan otomatis.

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

- Portal penghuni bersifat baca-saja; belum ada pembayaran mandiri dari portal.
- Akun baru melalui pendaftaran mandiri selalu berperan **Pengelola**; akun Penghuni hanya dibuat admin dengan tautan data penghuni.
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
