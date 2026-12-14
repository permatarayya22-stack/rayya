# 04 · Panduan Pengguna

Panduan langkah-demi-langkah untuk tiga peran pengguna KOSPACE: **Owner**,
**Admin**, dan **Penghuni**. Setiap bagian disertai tangkapan layar dari
folder `docs/tampilan/`.

---

## 0. Sebelum Mulai

### 0.1 Alamat aplikasi

| Lingkungan | Alamat |
|---|---|
| Live (Streamlit Community Cloud) | https://kospace.streamlit.app/ |
| Lokal | `http://localhost:8501` setelah `streamlit run app.py` |

### 0.2 Akun demo

Password akun demo **tidak ditulis di kode aplikasi**. Nilainya berasal dari
`scripts/akun_demo.py` (tidak ikut di-commit) atau Secrets/ENV
`KOSPACE_SEED_PASSWORD_*`. Hubungi pengelola repositori untuk memperoleh
password, lalu ganti segera setelah login pertama.

| Peran | Username | Sumber password |
|---|---|---|
| Owner | `owner.rayya` | `KOSPACE_SEED_PASSWORD_OWNER_RAYA` |
| Admin | `admin.aurel` | `KOSPACE_SEED_PASSWORD_ADMIN_AUREL` |
| Admin | `admin.alya` | `KOSPACE_SEED_PASSWORD_ADMIN_ALYA` |
| Admin | `admin.shintia` | `KOSPACE_SEED_PASSWORD_ADMIN_SHINTIA` |
| Penghuni | `penghuni.intan` | Dibuat oleh `logic.seed_demo()` |
| Penghuni | `penghuni.salsa` | Dibuat oleh `logic.seed_demo()` |

### 0.3 Halaman login

![Formulir login KOSPACE](tampilan/login-gagal-password-salah.png)

Masukkan **username** dan **password**, lalu tekan **Masuk**.

- Setelah **5 kali** password salah, akun terkunci **15 menit**.
- Akun berstatus *Menunggu Verifikasi* belum bisa masuk; Admin harus
  memverifikasinya lebih dulu.
- Bila ini login pertama dengan password dari Admin, aplikasi meminta Anda
  **mengganti password** sebelum masuk ke dasbor.

Bila login ditolak, aplikasi menampilkan pesan yang membedakan dua penyebab
utama — jangan mengira keduanya sama:

| Tampilan | Arti | Tindakan |
|---|---|---|
| ![Login gagal karena password salah](tampilan/login-gagal-password-salah.png) | Username dikenali, tetapi password salah | Periksa Caps Lock; sisa percobaan berkurang setiap kali gagal |
| ![Login gagal karena akun belum diverifikasi](tampilan/login-gagal-akun-belum-verifikasi.png) | Password benar, tetapi `status_akun = Menunggu Verifikasi` | Hubungi Admin untuk memverifikasi akun |

---

## 1. Panduan Owner (Baca-Saja)

Owner adalah **pengambil keputusan**. Seluruh halaman Owner bersifat
**baca-saja**: tidak ada tombol tambah, ubah, atau hapus.

### 1.1 Masuk dan mengenali mode baca-saja

1. Login dengan `owner.rayya`.
2. Perhatikan sidebar: hanya ada **Dasbor Owner**, **Riwayat**, dan
   **Pengaturan**.
3. Di bawah nama akun terdapat label **👁️ Mode baca-saja (read-only)**.

### 1.2 Membaca Dasbor Keputusan Bisnis

![Dasbor Owner dengan KPI periode dan kondisi kini](tampilan/dashboard-periode.png)

Dasbor tersusun dari atas ke bawah:

**a. Filter periode**

Pilih **Bulan** dan **Tahun** di bagian atas. Filter ini **hanya** mengubah
KPI Periode — KPI Kondisi Kini tidak terpengaruh (lihat kotak keterangan di
bawah filter).

**b. KPI Periode** (berubah mengikuti filter)

| Kartu | Arti |
|---|---|
| Pendapatan diterima | Total Rupiah yang benar-benar masuk pada periode itu |
| Transaksi pembayaran | Berapa kali pembayaran dicatat pada periode itu |
| Sewa baru aktif | Berapa kontrak baru dimulai pada periode itu |

Di bawah setiap kartu ada persentase pertumbuhan dibanding **bulan penuh
sebelumnya**. Bila bulan pembanding belum punya data, muncul teks
**"Belum ada data pembanding"** — bukan 0%.

**c. KPI Kondisi Kini** (tidak berubah oleh filter)

| Kartu | Arti |
|---|---|
| Okupansi | Persentase kamar terisi hari ini |
| Kamar tersedia | Jumlah kamar yang masih bisa disewakan |
| Tagihan terlambat | Jumlah tagihan yang sudah lewat jatuh tempo |
| Belum lunas | Jumlah tagihan yang belum dibayar (termasuk yang belum jatuh tempo) |

**d. Grafik pendapatan 6 bulan**

Grafik batang dengan sumbu mulai dari nol. Batang bulan yang sedang dianalisis
berwarna berbeda agar konteksnya langsung terlihat.

**e. Prioritas tindak lanjut**

Tabel peringkat berisi hal yang paling perlu ditindaklanjuti:

- **1 · Segera** — tagihan terlambat (diurutkan dari yang paling lama)
- **2 · Perlu tindakan** — kamar kosong (diurutkan dari yang paling lama kosong)

![Daftar prioritas tindak lanjut pada dasbor Owner](tampilan/dashboard-owner-prioritas-tindak-lanjut.png)

Cara membacanya: setiap baris menyebut **objek** (kamar atau penghuni),
**keterangan** (berapa hari terlambat / kosong), dan **nilai Rupiah** yang
dipertaruhkan. Mulailah dari baris paling atas — di situlah dampak terbesar
dengan biaya penanganan terkecil.

**f. Rincian pendapatan per kamar**

Berapa Rupiah yang disumbangkan setiap kamar pada periode terpilih. Berguna
untuk mengetahui kamar mana yang produktif dan mana yang perlu promosi.

**g. Jejak pembatalan transaksi**

Buka panel **⚪ Jejak pembatalan transaksi (audit)** untuk melihat transaksi
yang dibatalkan beserta pembuat, pembatal, waktu, dan alasannya. Angka pada
transaksi yang dibatalkan **tidak** dihitung dalam pendapatan.

### 1.3 Mengunduh rekap CSV

Tekan **⬇️ Unduh rekap CSV** di bagian atas dasbor.

![Tombol unduh rekap CSV pada dasbor Owner](tampilan/dashboard-owner-tombol-csv.png)

Berkas CSV memuat baris dengan kolom `Bagian`, `Keterangan`, dan `Nilai`.
Angkanya **identik** dengan yang tampil di layar karena keduanya dihasilkan
dari fungsi rekap yang sama.

### 1.3.1 Bila periode yang dipilih belum punya data

Pilih bulan/tahun yang belum ada transaksinya (misalnya Januari 2020). Dasbor
**tetap tampil rapi**: kartu KPI bernilai Rp0, pertumbuhan berbunyi
**"Belum ada data pembanding"**, dan tidak muncul galat apa pun.

![Dasbor Owner pada periode kosong](tampilan/dashboard-owner-periode-kosong.png)

Ini disengaja: periode kosong adalah informasi yang sah ("bulan itu memang
tidak ada pemasukan"), bukan kesalahan sistem. Aplikasi tidak pernah membagi
dengan nol.

### 1.4 Membaca riwayat transaksi

Buka menu **Riwayat**. Tersedia tiga tab:

- **Linimasa** — kronologi kejadian (sewa dibuat, pembayaran dicatat,
  pembatalan, verifikasi akun)
- **Per penghuni** — riwayat sewa & pembayaran tiap orang
- **Per kamar** — riwayat tiap kamar beserta total pendapatannya

Pada setiap tabel, kolom **Dibuat oleh**, **Dibatalkan oleh**, **Waktu batal**,
dan **Alasan batal** menunjukkan jejak audit lengkap.

### 1.5 Mengganti password sendiri

Menu **Pengaturan** → panel **👤 Profil & keamanan akun** → tab
**Ganti password**.

![Formulir ganti password](tampilan/ganti-sandi.png)

Isi password lama, password baru (minimal 12 karakter), lalu ulangi. Setelah
berhasil muncul konfirmasi:

![Konfirmasi ganti password berhasil](tampilan/ganti-sandi-berhasil.png)

### 1.6 Yang TIDAK bisa dilakukan Owner

Owner **tidak dapat**:

- menambah, mengubah, atau menghapus kamar dan penghuni
- membuat atau membatalkan kontrak sewa
- mencatat atau membatalkan pembayaran
- memverifikasi pendaftaran akun
- membuat atau mengelola akun pengguna lain
- mereset atau memelihara basis data

Bila memerlukan salah satu tindakan di atas, mintalah **Admin** melakukannya
agar selalu ada jejak audit pihak kedua.

---

## 2. Panduan Admin (Operasional)

Admin menjalankan seluruh operasional harian. Semua aksi tulis tersedia di
sidebar Admin.

### 2.1 Masuk dan mengenali menu

Login dengan `admin.aurel` (atau Admin lain). Sidebar menampilkan:

| Menu | Fungsi |
|---|---|
| Dashboard Admin | Ringkasan kerja harian & prioritas |
| Kamar | Data induk kamar |
| Penghuni | Data induk penyewa |
| Sewa | Kontrak sewa |
| Pembayaran | Pencatatan pembayaran |
| Verifikasi Penghuni | Menyetujui pendaftar baru |
| Akun Pengguna | Membuat & mengelola akun |
| Riwayat | Linimasa & riwayat transaksi |
| Pengaturan | Profil, password, pemeliharaan basis data |

### 2.2 Mengelola kamar

1. Buka menu **Kamar**.
2. Tekan **➕ Tambah kamar**.
3. Isi **nomor kamar** (harus unik — sistem menolak nomor ganda), **tipe**
   (`Tipe A`/`Tipe B`/`Tipe C`), **harga bulanan**, dan **fasilitas**.
4. Tekan **Simpan**.

Status kamar (`Tersedia` / `Ditempati`) **tidak diisi manual** — sistem
memperbaruinya otomatis dari keberadaan sewa aktif.

### 2.3 Mengelola penghuni

1. Buka menu **Penghuni** → **➕ Tambah penghuni**.
2. Isi nama, nomor telepon (wajib), telepon orang tua, dan alamat.
3. Tekan **Simpan**.

> Penghuni yang sudah memiliki riwayat sewa **tidak dapat dihapus** (aturan
> B10). Data historis harus tetap utuh untuk keperluan audit.

### 2.4 Membuat kontrak sewa

1. Buka menu **Sewa** → **➕ Buat sewa**.
2. Pilih penghuni dan kamar, lalu isi tanggal mulai, durasi (bulan), dan harga.
3. Sistem memeriksa **tabrakan jadwal** — bila kamar sudah terisi pada rentang
   tersebut, penyimpanan ditolak dan pesan menyebutkan sampai tanggal berapa
   kamar masih dipakai.
4. Tekan **Simpan**. Kamar otomatis berubah menjadi **Ditempati**.

### 2.5 Mencatat pembayaran

1. Buka menu **Pembayaran** → **➕ Catat pembayaran**.
2. Pilih kontrak, lalu pilih **periode** yang dibayar.
3. Nominal **harus sama** dengan harga sewa bulanan pada kontrak (aturan B08).
4. Tekan **Simpan**.

Aturan yang ditegakkan sistem:

- Satu periode hanya boleh punya **satu pembayaran aktif** (B14)
- Periode harus berada **di dalam** masa sewa
- Tanggal pembayaran tidak boleh melebihi hari ini

### 2.6 Membatalkan pembayaran (soft-cancel)

![Riwayat pembayaran yang dibatalkan beserta alasannya](tampilan/pembayaran-dibatalkan.png)

1. Buka menu **Riwayat** → tab **Per penghuni** atau **Per kamar**.
2. Temukan pembayaran yang ingin dikoreksi.
3. Buka panel **⚪ Batalkan pembayaran**.
4. Isi **alasan pembatalan** (wajib, tidak boleh kosong).
5. Centang konfirmasi, lalu tekan tombol batalkan.

Bila alasan dibiarkan kosong, tombol **Batalkan pembayaran** tetap **nonaktif**
— pembatalan tanpa alasan tidak akan pernah tercatat:

![Pembatalan ditolak karena alasan kosong](tampilan/pembatalan-ditolak-tanpa-alasan.png)

**Yang terjadi:**

- Baris pembayaran **tetap ada** dan berstatus **⚪ Dibatalkan**
- Tersimpan: pembuat asli, pembatal, waktu pembatalan, dan alasan
- Nominal tersebut **keluar** dari seluruh perhitungan pendapatan
- Periode yang sama **boleh dicatat ulang** (indeks unik bersifat parsial)

> **Transaksi tidak pernah dihapus.** Inilah cara yang benar untuk mengoreksi
> angka: batalkan dengan alasan, lalu catat ulang nilai yang benar.

### 2.7 Membatalkan sewa

1. Buka menu **Sewa**.
2. Temukan kontrak yang ingin dibatalkan → panel
   **⚪ Batalkan sewa (soft-cancel, tanpa menghapus)**.
3. Isi alasan, centang konfirmasi, tekan tombol.

Syarat: sewa **tidak boleh** memiliki pembayaran aktif. Bila ada, batalkan
pembayarannya lebih dulu agar jejak keuangannya konsisten.

Setelah dibatalkan, **kamar otomatis kembali berstatus Tersedia** sehingga bisa
langsung disewakan kepada orang lain.

### 2.8 Memverifikasi pendaftaran penghuni

1. Buka menu **Verifikasi Penghuni**.
2. Panel menampilkan daftar akun berstatus *Menunggu Verifikasi*.
3. Untuk menyetujui: pilih **data penghuni yang sudah ada** agar akun terhubung,
   lalu tekan **Setujui**.
4. Untuk menolak: isi alasan lalu tekan **Tolak**.

> Jangan membuat data penghuni baru bila orangnya sudah terdaftar — cukup
> hubungkan ke data yang ada agar riwayat sewanya tidak terpecah.

### 2.9 Mengelola akun pengguna

![Halaman Akun Pengguna](tampilan/pengaturan-pengguna.png)

1. Buka menu **Akun Pengguna**.
2. **Buat akun Admin baru**: isi nama, username, dan password awal. Pengguna
   wajib mengganti password saat login pertama.
3. **Reset password**: pilih akun lalu isi password baru. Admin dapat mereset
   akun Admin dan Penghuni, tetapi **tidak** akun Owner.
4. **Aktifkan / nonaktifkan akun**: berguna saat penghuni pindah. Akun Owner
   tidak dapat dinonaktifkan siapa pun.

Tampilan lengkap halaman ini:

![Halaman Akun Pengguna tampilan penuh](tampilan/pengaturan-pengguna-full.png)

### 2.10 Mencetak kuitansi

![Contoh kuitansi pembayaran](tampilan/kuitansi.png)

1. Buka menu **Pembayaran** atau **Riwayat**.
2. Temukan pembayaran yang berstatus **Lunas**.
3. Tekan **🧾 Cetak kuitansi**.
4. Pratinjau kuitansi A5 tampil; tekan **⬇️ Unduh kuitansi (HTML)** untuk
   menyimpan berkas yang siap dicetak.

### 2.11 Melihat log aktivitas

Buka menu **Riwayat** → tab **Linimasa**, atau menu **Pengaturan** → panel log.
Setiap baris mencatat **waktu**, **aksi**, **entitas**, **keterangan**, dan
**pelaku**.

![Log aktivitas dengan kolom pelaku](tampilan/riwayat-log-pelaku.png)

### 2.12 Memelihara basis data

Menu **Pengaturan** menyediakan:

| Tombol | Akibat |
|---|---|
| Hapus seluruh transaksi | Menghapus semua sewa & pembayaran, kamar dan penghuni tetap |
| Reset total database | Mengosongkan semua data lalu membuat ulang 25 kamar standar |
| Muat ulang data simulasi | Mengisi kembali data simulasi Oktober–Desember 2026 |

Dari terminal, padanannya:

```bash
python scripts/seed_simulasi.py --status   # lihat isi database
python scripts/seed_simulasi.py --reset    # kosongkan
python scripts/seed_simulasi.py --isi      # isi data simulasi
```

---

## 3. Panduan Penghuni

Penghuni hanya melihat dan mengelola **datanya sendiri**.

### 3.1 Mendaftar akun

1. Di halaman login, tekan **Daftar sebagai penghuni**.
2. Isi nama lengkap, nomor telepon, username, dan password.
3. Setelah mendaftar, akun berstatus **Menunggu Verifikasi**.
4. Hubungi Admin agar akun Anda diverifikasi dan dihubungkan ke data penghuni.

### 3.2 Masuk ke portal

![Portal penghuni](tampilan/portal-penghuni.png)

Setelah login, Anda melihat:

| Bagian | Isi |
|---|---|
| Kartu ringkasan | Nomor kamar, tipe, harga/bulan, status sewa, periode lunas |
| Informasi sewa | Tanggal mulai & selesai, durasi, fasilitas kamar |
| Status pembayaran | Total belum dibayar & tagihan terdekat |
| **Catat pembayaran saya** | Formulir mengajukan pembayaran |
| Tagihan Anda | Rincian tiap bulan beserta status |
| Riwayat pembayaran | Pembayaran yang sudah tercatat, termasuk yang dibatalkan |
| Kontrak sewa | Seluruh riwayat masa huni Anda |
| Jejak pembatalan | Transaksi Anda yang dibatalkan beserta alasannya |
| Cetak kuitansi | Unduh bukti bayar |

Tampilan lengkap:

![Portal penghuni tampilan penuh](tampilan/portal-penghuni-full.png)

### 3.3 Mencatat pembayaran sendiri

1. Buka panel **➕ Catat pembayaran (periode belum lunas)**.
2. Pilih **periode** yang Anda bayar (hanya periode belum lunas yang muncul).
3. Isi **nominal** — harus sama dengan harga sewa bulanan Anda.
4. Pilih **tanggal pembayaran** (tidak boleh melebihi hari ini).
5. Tekan **Simpan pembayaran**.

Pembayaran tersimpan dengan nama Anda sebagai pencatat, dan langsung muncul di
**Riwayat pembayaran**. Admin dapat memverifikasi kelengkapannya.

> Anda **hanya** dapat mencatat pembayaran untuk sewa Anda sendiri. Sistem
> menolak di sisi server bila Anda mencoba mencatat untuk sewa orang lain.

### 3.4 Melihat dan mencetak kuitansi

1. Buka panel **🧾 Cetak kuitansi pembayaran saya**.
2. Pilih pembayaran dari daftar (hanya yang berstatus Lunas).
3. Pratinjau kuitansi tampil; tekan **⬇️ Unduh kuitansi (HTML)**.

### 3.5 Mengganti password

Buka panel **👤 Profil & keamanan akun** → tab **Ganti password**. Isi password
lama, password baru (minimal 12 karakter), lalu ulangi.

Pada tab yang sama Anda dapat memperbarui **nama tampilan** dan **nomor
telepon**. Username tidak dapat diubah sendiri — hubungi Admin bila perlu.

### 3.6 Yang TIDAK bisa dilakukan Penghuni

Penghuni **tidak dapat**:

- melihat data penghuni lain
- melihat atau mengubah data kamar
- membuat atau membatalkan kontrak sewa
- membatalkan pembayaran (hanya Admin)
- memverifikasi akun
- mengunduh ekspor CSV bisnis

Semua batasan ini ditegakkan di **sisi server**, bukan hanya dengan
menyembunyikan tombol.

---

## 4. Pemecahan Masalah

| Gejala | Penyebab | Solusi |
|---|---|---|
| "Akun masih menunggu verifikasi Admin" | Akun baru belum diverifikasi | Minta Admin memverifikasi di menu **Verifikasi Penghuni** |
| "Username atau password salah" | Salah ketik, atau password sudah diganti | Periksa ejaan; minta Admin mereset password |
| "Akun terkunci sementara. Coba lagi dalam N menit" | 5 kali login gagal berturut-turut | Tunggu 15 menit, lalu coba lagi |
| "Nominal pembayaran harus sama dengan harga sewa bulanan" | Nominal tidak sesuai kontrak | Isi nominal persis seperti harga sewa (aturan B08) |
| "sudah memiliki pembayaran untuk periode ..." | Periode itu sudah dibayar | Pilih periode lain, atau minta Admin membatalkan yang lama |
| "Jadwal bertabrakan dengan sewa lain" | Kamar masih terpakai pada rentang itu | Pilih tanggal setelah sewa sebelumnya berakhir |
| "Sewa ... masih memiliki N pembayaran aktif" | Mencoba membatalkan sewa yang sudah dibayar | Batalkan pembayarannya lebih dulu, lalu batalkan sewanya |
| "hanya dapat dilakukan oleh Admin. Owner bersifat baca-saja" | Owner mencoba aksi tulis | Minta Admin melakukannya |
| Dasbor menampilkan "Belum ada data pembanding" | Bulan pembanding belum punya data | Normal; pilih periode lain yang punya data |
| Aplikasi tampil kosong setelah restart | Penyimpanan Streamlit Cloud bersifat sementara | Data simulasi dimuat otomatis; atau jalankan `python scripts/seed_simulasi.py --isi` |
