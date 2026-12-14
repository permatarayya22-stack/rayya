# 01 · ERD dan Kamus Data

Dokumen ini menjelaskan struktur basis data KOSPACE sebagaimana **benar-benar
diimplementasikan** di `kospace/db.py` dan `kospace/users.py`. Seluruh tipe data
mengikuti dialek SQLite (tipe deklaratif); skema versi saat ini adalah **1.3**.

---

## 1. Entity Relationship Diagram

### 1.1 Gambar ERD (ABT-3D)

![ERD KOSPACE](tampilan/erd-kospace.jpg)

*Diagram ERD KOSPACE — Skema basis data SQLite dengan pembedaan relasi fisik
(FK, `ON DELETE RESTRICT`) dan relasi logis (garis putus-putus).*

### 1.2 Notasi Mermaid (versi sumber, dapat digenerate ulang)

> **Cara membaca notasi ini:** garis **tebal** (`||--o{`) = **relasi fisik**
> dengan foreign key + `ON DELETE RESTRICT` yang ditegakkan mesin database.
> Garis **putus-putus** (`||..o{`) = **relasi logis** — hanya ikatan
> aplikasi di atas kertas, tanpa foreign key fisik, sehingga data tetap utuh
> walaupun akunnya dihapus. `PENGHUNI ||--o| USERS` berarti satu penghuni
> boleh banyak memiliki **maksimal satu** akun aktif.

```mermaid
erDiagram
    KAMAR ||--o{ SEWA : "ditempati oleh"
    PENGHUNI ||--o{ SEWA : "menyewa"
    SEWA ||--o{ PEMBAYARAN : "dibayar melalui"
    PENGHUNI ||--o| USERS : "akun portal"
    USERS ||..o{ LOG_AKTIVITAS : "pelaku (username)"

    KAMAR {
        TEXT id_kamar PK
        TEXT nomor_kamar UK
        TEXT tipe
        INTEGER harga_bulanan
        TEXT fasilitas
        TEXT status
    }

    PENGHUNI {
        TEXT id_penghuni PK
        TEXT nama
        TEXT telepon
        TEXT telepon_ortu
        TEXT alamat
    }

    SEWA {
        TEXT id_sewa PK
        TEXT id_penghuni FK
        TEXT id_kamar FK
        TEXT tanggal_mulai
        TEXT tanggal_selesai
        INTEGER durasi
        INTEGER harga_bulanan
        TEXT status_sewa
        TEXT dibuat_oleh
        TEXT dibuat_pada
        INTEGER dibatalkan
        TEXT alasan_batal
        TEXT dibatalkan_oleh
        TEXT dibatalkan_pada
    }

    PEMBAYARAN {
        TEXT id_pembayaran PK
        TEXT id_sewa FK
        INTEGER periode_bulan
        INTEGER periode_tahun
        TEXT tanggal_bayar
        INTEGER nominal
        TEXT status_pembayaran
        TEXT dibuat_oleh
        TEXT dibuat_pada
        INTEGER dibatalkan
        TEXT alasan_batal
        TEXT dibatalkan_oleh
        TEXT dibatalkan_pada
    }

    USERS {
        INTEGER id PK
        TEXT nama
        TEXT username UK
        TEXT telepon
        TEXT password_hash
        TEXT role
        TEXT penghuni_id "logis, bukan FK"
        TEXT status_akun
        INTEGER harus_ganti_password
        INTEGER is_active
        INTEGER failed_attempts
        TEXT locked_until
        TEXT created_at
        TEXT updated_at
        TEXT last_login_at
    }

    LOG_AKTIVITAS {
        INTEGER id PK
        TEXT waktu
        TEXT aksi
        TEXT entitas
        TEXT keterangan
        TEXT pengguna "username pelaku"
    }

    META {
        TEXT kunci PK
        TEXT nilai
    }
```

### Relasi dan aturan integritas

| Relasi | Kardinalitas | Aturan `ON DELETE` | Keterangan |
|---|---|---|---|
| `kamar` → `sewa` | 1 : N | `RESTRICT` | Kamar yang punya riwayat sewa tidak dapat dihapus (B10) |
| `penghuni` → `sewa` | 1 : N | `RESTRICT` | Penghuni berjejak transaksi tidak dapat dihapus (B10) |
| `sewa` → `pembayaran` | 1 : N | `RESTRICT` | Pembayaran selalu terikat pada satu kontrak |
| `users.penghuni_id` → `penghuni` | **logis**, bukan FK fisik | — | `NULL` untuk Owner/Admin dan akun yang belum diverifikasi. Aturan "satu penghuni ≤ satu akun aktif" dijaga `auth.approve_registration()`, bukan oleh mesin DB |
| `users` → `log_aktivitas` | **logis**, bukan FK fisik | — | `log_aktivitas.pengguna` menyimpan **username** (teks), bukan `id_user` |

> **Aturan `ON DELETE RESTRICT` berlaku untuk SEMUA foreign key fisik.**
> Ketiga FK fisik yang ada (`sewa.id_kamar`, `sewa.id_penghuni`,
> `pembayaran.id_sewa`) dideklarasikan dengan `ON DELETE RESTRICT ON UPDATE
> RESTRICT` di `kospace/db.py`, dan `PRAGMA foreign_keys = ON` diaktifkan pada
> setiap koneksi. Konsekuensinya:
>
> - Baris `kamar`/`penghuni` yang sudah dipakai kontrak **tidak dapat dihapus**
>   oleh mesin DB — operasi ditolak dengan `FOREIGN KEY constraint failed`.
> - Baris `sewa` yang sudah punya pembayaran **tidak dapat dihapus** —
>   dilindungi dua lapis: `RESTRICT` di DB **dan** `logic.delete_sewa()` yang
>   memeriksa riwayat secara eksplisit.
> - `log_aktivitas` **tidak** punya FK sama sekali ke `users`, sehingga log
>   tetap utuh walaupun akunnya dihapus atau dinonaktifkan.

> **Catatan kardinalitas `penghuni` ↔ `users`:** satu baris `penghuni` boleh
> **tidak** punya akun, dan satu baris `penghuni` boleh punya **maksimal satu**
> akun aktif — bukan boleh banyak. Aturan ini ditegakkan di lapisan logika
> (`auth.approve_registration()` menolak bila penghuni sudah tertaut ke akun
> aktif lain), **bukan** oleh foreign key database.
>
> **Mengapa `users` tidak memakai FK?** Tabel `users` dapat berada di database
> yang berbeda dari tabel bisnis: di produksi, `users` berada di Supabase
> Postgres sementara `kamar`/`sewa`/`pembayaran` berada di SQLite. Karena itu
> `db.py` tidak pernah mendeklarasikan FK dari `users`, dan `PRAGMA
> foreign_key_list(users)` mengembalikan kosong. Konsekuensinya, `users`
> **tidak memiliki `ON DELETE RESTRICT`** — penghapusan penghuni tidak
> otomatis ditolak oleh mesin DB, melainkan dicek di
> `logic.delete_penghuni_aman()`, yang menolak penghuni yang masih tertaut ke
> sebuah akun (dengan menyebut username akunnya) sebelum memeriksa riwayat
> sewa (aturan B10). Nama fungsi lama `delete_penghuni()` dipertahankan untuk
> kompatibilitas, namun **antarmuka pengguna memakai varian `_aman`**.
>
> **Relasi `users` → `log_aktivitas` juga logis.** `log_aktivitas.pengguna`
> menyimpan **username** sebagai teks, bukan `id_user`. Dengan begitu log
> tetap terbaca dan utuh walaupun akunnya dihapus atau dinonaktifkan
> — inilah alasan jejak audit tidak memakai FK.

> `PRAGMA foreign_keys = ON` diaktifkan pada setiap koneksi (`kospace/db.py`),
> sehingga aturan di atas benar-benar ditegakkan oleh mesin basis data, bukan
> hanya oleh kode aplikasi.

---

## 2. Indeks dan Batasan Unik

| Nama indeks | Tabel | Definisi | Tujuan |
|---|---|---|---|
| `idx_sewa_kamar` | `sewa` | `(id_kamar)` | Mempercepat pencarian sewa per kamar |
| `idx_sewa_penghuni` | `sewa` | `(id_penghuni)` | Portal penghuni & laporan per orang |
| `idx_sewa_status` | `sewa` | `(status_sewa)` | Filter sewa aktif/selesai |
| `idx_kamar_status` | `kamar` | `(status)` | Menghitung okupansi |
| `idx_bayar_sewa` | `pembayaran` | `(id_sewa)` | Riwayat pembayaran per kontrak |
| `idx_bayar_periode` | `pembayaran` | `(periode_tahun, periode_bulan)` | Rekap per periode |
| `uq_bayar_aktif` | `pembayaran` | **UNIQUE** `(id_sewa, periode_bulan, periode_tahun)` `WHERE dibatalkan = 0` | Satu periode hanya boleh punya satu pembayaran aktif (B14) |
| `idx_sewa_aktif` | `sewa` | `(id_kamar)` `WHERE dibatalkan = 0` | Subquery "sewa aktif" pada daftar kamar |
| `users_username_lower_idx` | `users` | **UNIQUE** `lower(username)` | Username unik tanpa memandang huruf besar/kecil |

**Catatan penting tentang `uq_bayar_aktif`:** indeks unik ini bersifat
*parsial* (`WHERE dibatalkan = 0`). Artinya satu periode tetap tidak boleh
dibayar dua kali, **tetapi** setelah sebuah pembayaran dibatalkan, periode yang
sama boleh dicatat ulang. Inilah yang membuat koreksi angka bisa dilakukan
tanpa menghapus riwayat (U02 & U06).

```sql
-- Dideklarasikan di kospace/db.py
CREATE UNIQUE INDEX IF NOT EXISTS uq_bayar_aktif
    ON pembayaran(id_sewa, periode_bulan, periode_tahun)
    WHERE dibatalkan = 0;
```

Perhatikan bahwa **tidak ada** `UNIQUE` penuh pada
`(id_sewa, periode_bulan, periode_tahun)` — jika ada, baris yang sudah
dibatalkan akan tetap menghalangi pencatatan ulang periode yang sama. Karena
itu penyaringan `WHERE dibatalkan = 0` adalah bagian wajib dari definisi
indeks, bukan sekadar filter tampilan.
---

## 3. Kamus Data

### 3.1 `kamar` — data induk kamar

| Kolom | Tipe | Null | Default | Deskripsi |
|---|---|---|---|---|
| `id_kamar` | TEXT | PK | — | Kunci utama, format `K` + 3 digit (mis. `K001`) |
| `nomor_kamar` | TEXT | NOT NULL | — | Nomor kamar yang dilihat pengguna, **UNIK** (B01) |
| `tipe` | TEXT | NOT NULL | — | Salah satu dari `Tipe A`, `Tipe B`, `Tipe C` |
| `harga_bulanan` | INTEGER | NOT NULL | — | Harga sewa per bulan dalam Rupiah, `CHECK (harga_bulanan > 0)` |
| `fasilitas` | TEXT | NOT NULL | — | Daftar fasilitas dipisah koma |
| `status` | TEXT | NOT NULL | `'Tersedia'` | `CHECK IN ('Tersedia', 'Ditempati')`; disinkronkan otomatis oleh `logic.refresh_statuses()` |

### 3.2 `penghuni` — data induk penyewa

| Kolom | Tipe | Null | Default | Deskripsi |
|---|---|---|---|---|
| `id_penghuni` | TEXT | PK | — | Kunci utama, format `P` + 3 digit |
| `nama` | TEXT | NOT NULL | — | Nama lengkap penghuni |
| `telepon` | TEXT | NOT NULL | — | Nomor telepon penghuni (divalidasi 8–15 digit) |
| `telepon_ortu` | TEXT | NULL | — | Nomor kontak orang tua/wali (opsional) |
| `alamat` | TEXT | NULL | — | Alamat asal (opsional) |

### 3.3 `sewa` — kontrak sewa (transaksi)

| Kolom | Tipe | Null | Default | Deskripsi |
|---|---|---|---|---|
| `id_sewa` | TEXT | PK | — | Kunci utama, format `S` + 3 digit |
| `id_penghuni` | TEXT | NOT NULL | — | FK → `penghuni.id_penghuni` (`ON DELETE RESTRICT`) |
| `id_kamar` | TEXT | NOT NULL | — | FK → `kamar.id_kamar` (`ON DELETE RESTRICT`) |
| `tanggal_mulai` | TEXT | NOT NULL | — | Tanggal mulai, ISO `YYYY-MM-DD` |
| `tanggal_selesai` | TEXT | NOT NULL | — | Tanggal selesai, `CHECK (tanggal_selesai > tanggal_mulai)` (B06) |
| `durasi` | INTEGER | NOT NULL | — | Jumlah bulan, `CHECK (durasi > 0)` |
| `harga_bulanan` | INTEGER | NOT NULL | — | Harga yang disepakati saat kontrak dibuat, `CHECK (harga_bulanan > 0)` |
| `status_sewa` | TEXT | NOT NULL | `'Aktif'` | `CHECK IN ('Aktif', 'Selesai')` |
| **`dibuat_oleh`** | TEXT | NULL | — | **Username pembuat transaksi** (jejak audit) |
| **`dibuat_pada`** | TEXT | NULL | — | **Waktu pencatatan** `YYYY-MM-DD HH:MM:SS` |
| **`dibatalkan`** | INTEGER | NOT NULL | `0` | **Penanda soft-cancel:** `0` = aktif, `1` = dibatalkan |
| **`alasan_batal`** | TEXT | NULL | — | **Alasan pembatalan (wajib diisi saat membatalkan)** |
| **`dibatalkan_oleh`** | TEXT | NULL | — | **Username yang membatalkan** |
| **`dibatalkan_pada`** | TEXT | NULL | — | **Waktu pembatalan** `YYYY-MM-DD HH:MM:SS` |

### 3.4 `pembayaran` — pembayaran sewa (transaksi)

| Kolom | Tipe | Null | Default | Deskripsi |
|---|---|---|---|---|
| `id_pembayaran` | TEXT | PK | — | Kunci utama, format `BY` + 3 digit |
| `id_sewa` | TEXT | NOT NULL | — | FK → `sewa.id_sewa` (`ON DELETE RESTRICT`) |
| `periode_bulan` | INTEGER | NOT NULL | — | Bulan yang dibayar (1–12) |
| `periode_tahun` | INTEGER | NOT NULL | — | Tahun yang dibayar |
| `tanggal_bayar` | TEXT | NOT NULL | — | Tanggal pembayaran diterima, ISO `YYYY-MM-DD` |
| `nominal` | INTEGER | NOT NULL | — | Nominal Rupiah; harus **sama** dengan `sewa.harga_bulanan` (B08) |
| `status_pembayaran` | TEXT | NOT NULL | `'Lunas'` | Status pembayaran |
| **`dibuat_oleh`** | TEXT | NULL | — | **Username pencatat pembayaran** (Admin atau Penghuni pemilik sewa) |
| **`dibuat_pada`** | TEXT | NULL | — | **Waktu pencatatan** |
| **`dibatalkan`** | INTEGER | NOT NULL | `0` | **Penanda soft-cancel** |
| **`alasan_batal`** | TEXT | NULL | — | **Alasan pembatalan (wajib)** |
| **`dibatalkan_oleh`** | TEXT | NULL | — | **Username Admin yang membatalkan** |
| **`dibatalkan_pada`** | TEXT | NULL | — | **Waktu pembatalan** |

### 3.5 `users` — akun pengguna aplikasi

| Kolom | Tipe | Null | Default | Deskripsi |
|---|---|---|---|---|
| `id` | INTEGER | PK | autoincrement | Kunci utama |
| `nama` | TEXT | NOT NULL | `''` | Nama tampilan |
| `username` | TEXT | NOT NULL | — | Unik (indeks `lower(username)`) |
| `telepon` | TEXT | NULL | — | Nomor telepon akun |
| `password_hash` | TEXT | NOT NULL | — | **Hash Argon2id**, bukan teks biasa. Tidak pernah ditampilkan |
| `role` | TEXT | NOT NULL | `'penghuni'` | `owner` \| `admin` \| `penghuni` |
| `penghuni_id` | TEXT | NULL | — | **Relasi logis** → `penghuni.id_penghuni` (bukan FK fisik); wajib untuk akun Penghuni, `NULL` untuk Owner/Admin |
| `status_akun` | TEXT | NOT NULL | `'Menunggu Verifikasi'` | `Aktif` \| `Menunggu Verifikasi` \| `Ditolak` \| `Nonaktif` |
| `harus_ganti_password` | INTEGER | NOT NULL | `0` | `1` = paksa ganti password saat login berikutnya |
| `is_active` | INTEGER | NOT NULL | `1` | Kolom warisan (dipertahankan untuk kompatibilitas migrasi) |
| `failed_attempts` | INTEGER | NOT NULL | `0` | Jumlah percobaan login gagal berturut-turut |
| `locked_until` | TEXT | NULL | — | Akun terkunci sampai waktu ini (5 gagal → 15 menit) |
| `created_at` | TEXT | NOT NULL | `CURRENT_TIMESTAMP` | Waktu pembuatan akun |
| `updated_at` | TEXT | NOT NULL | `CURRENT_TIMESTAMP` | Waktu perubahan terakhir |
| `last_login_at` | TEXT | NULL | — | Waktu login berhasil terakhir |

### 3.6 `log_aktivitas` — jejak aktivitas sistem

| Kolom | Tipe | Null | Default | Deskripsi |
|---|---|---|---|---|
| `id` | INTEGER | PK | autoincrement | Kunci utama |
| `waktu` | TEXT | NOT NULL | — | `YYYY-MM-DD HH:MM:SS` |
| `aksi` | TEXT | NOT NULL | — | Jenis aksi: `Tambah`, `Ubah`, `Hapus`, `Bayar`, `Batal`, `Verifikasi`, `Login`, `Sistem`, … |
| `entitas` | TEXT | NOT NULL | — | Objek yang disentuh: `Kamar`, `Penghuni`, `Sewa`, `Pembayaran`, `Akun`, … |
| `keterangan` | TEXT | NULL | — | Uraian bebas, memuat ID dan nilai penting |
| `pengguna` | TEXT | NULL | — | Username pelaku (dari `db.set_actor()`); `sistem` bila otomatis |

### 3.7 `meta` — metadata aplikasi

| Kolom | Tipe | Null | Default | Deskripsi |
|---|---|---|---|---|
| `kunci` | TEXT | PK | — | Nama kunci |
| `nilai` | TEXT | NULL | — | Nilai |

Kunci yang dipakai aplikasi:

| Kunci | Nilai contoh | Fungsi |
|---|---|---|
| `versi` | `1.3` | Versi skema basis data |
| `initialized` | `1` | Menandai bootstrap pertama sudah dijalankan |
| `rooms_seeded` | `1` | Kamar standar sudah dibuat |
| `akun_awal_v3` | `1` | Akun Owner/Admin awal sudah dibuat (sekali saja) |
| `demo_data` | `1` | Database berisi data simulasi |
| `simulasi_periode` | `2026-10-01..2026-12-31` | Rentang periode data simulasi |
| `simulasi_otomatis` | `1` | Seed otomatis sudah dipertimbangkan (mencegah seed berulang) |

---

## 4. Kolom Jejak Audit (Creator · Canceller · Time · Reason)

Permintaan UAS mewajibkan setiap transaksi menyimpan **siapa pembuat, siapa
pembatal, kapan dibatalkan, dan mengapa**. Implementasinya tersebar pada dua
tabel transaksi dengan pola yang identik:

| Peran jejak | Kolom `sewa` | Kolom `pembayaran` | Diisi oleh |
|---|---|---|---|
| Pembuat transaksi | `dibuat_oleh` | `dibuat_oleh` | `logic._aktor()` saat `create_sewa()` / `create_pembayaran()` |
| Waktu pembuatan | `dibuat_pada` | `dibuat_pada` | `logic._waktu_sekarang()` |
| Penanda pembatalan | `dibatalkan` | `dibatalkan` | `logic.cancel_sewa()` / `logic.cancel_pembayaran()` |
| Alasan pembatalan | `alasan_batal` | `alasan_batal` | Argumen `alasan` (divalidasi wajib oleh `_teks_wajib`) |
| Pembatal | `dibatalkan_oleh` | `dibatalkan_oleh` | `logic._aktor()` saat pembatalan |
| Waktu pembatalan | `dibatalkan_pada` | `dibatalkan_pada` | `logic._waktu_sekarang()` |

`logic._aktor()` mengambil username dari `db.current_actor()`, yang diisi oleh
`app.py` melalui `db.set_actor(user["username"])` setiap kali halaman dirender.
Bila tidak ada sesi (bootstrap/skrip), nilainya menjadi `sistem`.

### Migrasi tanpa kehilangan data

Database lama (versi < 1.3) tidak memiliki kolom-kolom di atas. `init_db()`
menjalankan `_migrate_sewa()` dan `_migrate_pembayaran()` yang menambahkan kolom
yang belum ada lewat `_tambah_kolom()` (`ALTER TABLE ... ADD COLUMN`), sehingga
baris lama tetap utuh dengan nilai `NULL` pada kolom jejak — bukan dihapus dan
dibuat ulang.

---

## 5. Aturan Bisnis yang Ditegakkan Basis Data

| Kode | Aturan | Ditegakkan di |
|---|---|---|
| B01 | Nomor kamar unik | `UNIQUE(nomor_kamar)` + `logic._pastikan_unik_nomor()` |
| B06 | Tanggal selesai harus setelah tanggal mulai | `CHECK (tanggal_selesai > tanggal_mulai)` |
| B08 | Nominal pembayaran = harga sewa bulanan | `logic.create_pembayaran()` |
| B10 | Data dengan riwayat tidak boleh dihapus fisik | `ON DELETE RESTRICT` + `logic.delete_sewa()` |
| B14 | Satu periode hanya satu pembayaran aktif | Indeks parsial `uq_bayar_aktif` |
| B15 | Jadwal sewa tidak boleh bertabrakan di kamar yang sama | `logic.check_room_conflict()` |

**Catatan penomoran.** Hanya **enam** aturan bernomor di atas yang benar-benar ada
di dalam kode. Nomor B02–B05, B07, B09, dan B11–B13 **tidak pernah dipakai**
sebagai kode aturan — rangkaian huruf-angka seperti `B03` yang muncul di aplikasi
adalah **nomor kamar**, bukan kode aturan. Hal-hal berikut bersifat aturan
perilaku pendukung sehingga sengaja **tidak** diberi nomor:

- **Pembatalan transaksi (soft-cancel)** — baris tidak dihapus; disimpan pembuat,
  pembatal, waktu, dan alasan (wajib). Baris batal tidak dihitung di pendapatan,
  tagihan, maupun KPI, tetap tampil di Riwayat, dan hanya boleh dilakukan Admin.
  Sewa dengan pembayaran aktif tidak dapat dibatalkan lebih dulu.
- **Status kamar otomatis** — `Ditempati` bila ada sewa `Aktif` yang mencakup hari
  ini, selain itu `Tersedia`.
- **Jatuh tempo** pembayaran = **tanggal 10** setiap bulan; untuk periode pertama
  tidak boleh mendahului tanggal masuk sewa.
- **Format ID otomatis** — `K001` (kamar), `P001` (penghuni), `S001` (sewa),
  `BY001` (pembayaran).
- **Data kamar standar** — 25 kamar: Tipe A (A01–A05, Rp1.300.000), Tipe B
  (B01–B10, Rp950.000), Tipe C (C01–C10, Rp700.000), dibuat otomatis saat
  database masih kosong.
- **Normalisasi** — 1NF/2NF/3NF; `sewa.harga_bulanan` sengaja diduplikasi sebagai
  *snapshot harga kontrak* agar riwayat tidak berubah saat tarif kamar berubah.
- **Larangan hapus penghuni yang masih tertaut akun** — ditegakkan
  `logic.delete_penghuni_aman()`, karena `users` tidak punya FK fisik ke
  `penghuni` (tabel `users` dapat berada di basis data terpisah).
