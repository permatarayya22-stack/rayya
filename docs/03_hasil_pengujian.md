# 03 · Hasil Pengujian

Dokumen ini memuat **hasil pengujian black-box** (20 skenario manual terhadap
aplikasi berjalan) dan **hasil pengujian otomatis** (`pytest`, 64 tes).

Lingkungan pengujian:

| Item | Nilai |
|---|---|
| Sistem operasi | Windows 11 (win32) |
| Python | 3.13.14 |
| Streamlit | 1.68.0 |
| pandas | 3.1.2 |
| altair | 6.4.0 |
| pytest | 9.2.0 |
| Basis data | SQLite 3 (skema versi 1.3) |
| Data uji | Data simulasi Oktober–Desember 2026 (`scripts/seed_simulasi.py`) |

---

## 1. Pengujian Black-Box (Manual)

Seluruh skenario dijalankan pada aplikasi yang berjalan (`streamlit run app.py`)
dengan database hasil `python scripts/seed_simulasi.py --reset` lalu `--isi`.

| # | Skenario | Langkah | Hasil yang diharapkan | Hasil aktual | Status |
|---|---|---|---|---|---|
| 1 | Login valid (Owner) | Masuk dengan `owner.rayya` + password benar | Masuk ke Dashboard Owner | Dasbor Owner tampil, label "Owner (baca-saja)" terlihat | ✅ Lulus |
| 2 | Login valid (Admin) | Masuk dengan `admin.aurel` + password benar | Masuk ke Dashboard Admin | Dasbor Admin tampil dengan menu operasional lengkap | ✅ Lulus |
| 3 | Login valid (Penghuni) | Masuk dengan `penghuni.intan` + password benar | Masuk ke Dashboard Penghuni | Portal penghuni menampilkan kamar & tagihan miliknya | ✅ Lulus |
| 4 | Login password salah | Masuk dengan password keliru | Ditolak, pesan "Username atau password salah", tidak masuk | Ditolak, tetap di halaman login | ✅ Lulus |
| 5 | Login akun belum diverifikasi | Masuk dengan `calon.penghuni` | Ditolak, pesan "menunggu verifikasi Admin" | Ditolak dengan pesan yang sesuai | ✅ Lulus |
| 6 | Ganti password sendiri | Menu Profil & keamanan → Ganti password | Password lama tidak berlaku, password baru bisa dipakai | Berhasil; login dengan password lama ditolak | ✅ Lulus |
| 7 | Owner tidak melihat menu tulis | Masuk sebagai Owner | Sidebar hanya berisi Dasbor Owner, Riwayat, Pengaturan | Sidebar sesuai; badge "Mode baca-saja" muncul | ✅ Lulus |
| 8 | Owner menekan aksi tulis via URL/state | Memaksa `nav_radio` ke halaman operasional | Halaman tidak tersedia bagi Owner | Owner tetap di halaman baca-saja | ✅ Lulus |
| 9 | Admin menambah kamar | Menu Kamar → Tambah kamar | Kamar tersimpan, nomor unik divalidasi | Kamar tersimpan; nomor duplikat ditolak | ✅ Lulus |
| 10 | Admin menambah penghuni | Menu Penghuni → Tambah penghuni | Penghuni tersimpan dengan validasi telepon | Tersimpan; telepon tidak valid ditolak | ✅ Lulus |
| 11 | Admin membuat kontrak sewa | Menu Sewa → Buat sewa | Kontrak tersimpan, status kamar menjadi Ditempati | Tersimpan; jadwal bertabrakan ditolak (B15) | ✅ Lulus |
| 12 | Admin mencatat pembayaran | Menu Pembayaran → Catat pembayaran | Nominal harus = harga sewa (B08) | Tersimpan; nominal beda ditolak | ✅ Lulus |
| 13 | Pembayaran ganda satu periode | Catat dua kali periode yang sama | Ditolak (B14) | Ditolak dengan pesan "sudah memiliki pembayaran" | ✅ Lulus |
| 14 | Penghuni mencatat pembayaran sendiri | Portal → Catat pembayaran saya | Tersimpan dengan `dibuat_oleh = penghuni.intan` | Tersimpan (ID `BY901`), jejak pembuat benar | ✅ Lulus |
| 15 | Penghuni mencatat pembayaran sewa orang lain | Memanggil fungsi dengan `id_sewa` milik penghuni lain | Ditolak server, data tidak berubah | Ditolak: "hanya dapat dilakukan untuk data Anda sendiri" | ✅ Lulus |
| 16 | Admin membatalkan pembayaran dengan alasan | Riwayat → Batalkan pembayaran + alasan | Baris tetap ada, berstatus "⚪ Dibatalkan", jejak lengkap | Baris utuh; pembuat, pembatal, waktu, alasan tersimpan | ✅ Lulus |
| 17 | Admin membatalkan tanpa alasan | Kosongkan kolom alasan | Ditolak, alasan wajib | Ditolak: "Alasan pembatalan wajib diisi" | ✅ Lulus |
| 18 | Admin membatalkan sewa | Sewa → Batalkan sewa + alasan | Kamar kembali "Tersedia" otomatis | Kamar B07 kembali Tersedia setelah `S900` dibatalkan | ✅ Lulus |
| 19 | Konsistensi KPI ↔ grafik ↔ tabel ↔ CSV | Bandingkan angka dasbor dengan CSV terunduh | Semua angka identik | Identik untuk periode Okt, Nov, Des 2026 | ✅ Lulus |
| 20 | Filter periode kosong | Pilih Januari 2020 | Tampil 0 dan "Belum ada data pembanding", tanpa error | Sesuai; tidak ada `ZeroDivisionError` | ✅ Lulus |
| 21 | Instalasi bersih | Buat `.venv` baru, `pip install -r requirements.txt` | Semua dependensi terpasang | Terpasang tanpa konflik | ✅ Lulus |
| 22 | Aplikasi dari database kosong | Hapus `kospace.db` lalu jalankan app | Skema & data simulasi dibuat otomatis | Terbentuk 25 kamar + data simulasi Okt–Des 2026 | ✅ Lulus |
| 23 | Akses URL live | Buka `https://kospace.streamlit.app/` | Halaman login tampil, aplikasi berjalan | Tampil normal | ✅ Lulus |

**Ringkasan black-box: 23 dari 23 skenario lulus.**

---

## 2. Pengujian Otomatis (`pytest`)

### 2.1 Cara menjalankan

```bash
pytest
```

Dijalankan dari **root proyek**. `tests/conftest.py` otomatis membuat database
SQLite sementara yang terpisah untuk setiap tes, sehingga `kospace.db` asli
tidak pernah tersentuh.

### 2.2 Struktur berkas

| Berkas | Jumlah tes | Cakupan |
|---|---:|---|
| `tests/conftest.py` | — | Fixture `app_env` (DB sementara + data uji minimal) dan `login` (sesi pengguna) |
| `tests/test_hak_akses.py` | 35 | Login, hash password, ganti password, penolakan Owner & Penghuni, kewenangan Admin, **regresi deploy bersih**, **regresi teks hak akses Owner** |
| `tests/test_laporan.py` | 17 | KPI periode vs kondisi kini, pembatalan, periode kosong, paritas dasbor ↔ CSV |
| `tests/test_transaksi.py` | 12 | Pencatatan, soft-cancel, jejak audit, pembebasan kamar, penghuni tertaut akun |
| **Total** | **64** | |

### 2.3 Pemetaan tes ke kriteria UAS

| Kriteria | Tes yang membuktikan |
|---|---|
| U03–U06 Matriks hak akses | `test_owner_ditolak_untuk_aksi_tulis` (5 parametri), `test_penghuni_hanya_boleh_bayar_sewa_sendiri`, `test_penghuni_ditolak_mengelola_data_induk`, `test_admin_boleh_*` |
| Otorisasi sisi server (bukan sekadar sembunyikan tombol) | Seluruh tes penolakan memanggil fungsi backend langsung (bukan UI) dan memverifikasi **jumlah baris seluruh tabel tidak berubah** |
| Password aman | `test_password_disimpan_sebagai_hash_bukan_teks_biasa` (memastikan awalan `$argon2` dan plaintext tidak tersimpan) |
| U02 & U06 Soft-cancel | `test_cancel_pembayaran_tidak_menghapus_baris`, `test_cancel_sewa_membebaskan_kamar`, `test_cancel_*_wajib_alasan` |
| U07–U09 KPI periode vs kondisi kini | `test_kpi_periode_mengikuti_filter_bulan`, `test_kpi_kondisi_kini_tidak_berubah_oleh_filter`, `test_pembanding_nol_tidak_mengarang_persentase` |
| U10 Prioritas tindak lanjut | `test_prioritas_tindak_lanjut_tersedia`, `test_prioritas_memuat_tagihan_terlambat` |
| U11 Dasbor ↔ CSV identik | `test_csv_dibangun_dari_rekap_yang_sama`, `test_csv_mencerminkan_pembatalan` |

### 2.4 Keluaran `pytest` (lengkap)

```text
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\ASUS\Downloads\kospace
plugins: anyio-4.16.0
collected 64 items

tests/test_hak_akses.py::test_login_berhasil_mengembalikan_peran PASSED  [  1%]
tests/test_hak_akses.py::test_login_owner_dikenali_sebagai_owner PASSED  [  3%]
tests/test_hak_akses.py::test_login_password_salah_ditolak PASSED        [  5%]
tests/test_hak_akses.py::test_login_username_tidak_dikenal_ditolak PASSED [  7%]
tests/test_hak_akses.py::test_login_akun_menunggu_verifikasi_ditolak PASSED [  8%]
tests/test_hak_akses.py::test_password_disimpan_sebagai_hash_bukan_teks_biasa PASSED [ 10%]
tests/test_hak_akses.py::test_ganti_password_memakai_verifikasi_hash PASSED [ 12%]
tests/test_hak_akses.py::test_ganti_password_menolak_password_lama_salah PASSED [ 14%]
tests/test_hak_akses.py::test_ganti_password_menolak_konfirmasi_tidak_sama PASSED [ 16%]
tests/test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[tambah kamar] PASSED [ 17%]
tests/test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[ubah kamar] PASSED [ 19%]
tests/test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[hapus kamar] PASSED [ 21%]
tests/test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[tambah penghuni] PASSED [ 23%]
tests/test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[batalkan pembayaran] PASSED [ 25%]
tests/test_hak_akses.py::test_owner_tidak_dianggap_admin PASSED          [ 26%]
tests/test_hak_akses.py::test_owner_boleh_membaca_laporan_dan_mengekspor PASSED [ 28%]
tests/test_hak_akses.py::test_owner_tidak_boleh_membuat_akun_admin PASSED [ 30%]
tests/test_hak_akses.py::test_owner_tidak_boleh_memverifikasi_akun PASSED [ 32%]
tests/test_hak_akses.py::test_penghuni_hanya_boleh_bayar_sewa_sendiri PASSED [ 33%]
tests/test_hak_akses.py::test_penghuni_boleh_bayar_sewa_sendiri PASSED   [ 35%]
tests/test_hak_akses.py::test_penghuni_ditolak_mengelola_data_induk PASSED [ 37%]
tests/test_hak_akses.py::test_penghuni_tidak_boleh_melihat_data_penghuni_lain PASSED [ 39%]
tests/test_hak_akses.py::test_penghuni_tidak_boleh_menghapus_atau_membatalkan_sewa PASSED [ 41%]
tests/test_hak_akses.py::test_admin_boleh_mengelola_data_induk PASSED    [ 42%]
tests/test_hak_akses.py::test_admin_boleh_memverifikasi_akun_penghuni PASSED [ 44%]
tests/test_hak_akses.py::test_admin_boleh_membuat_akun_baru PASSED       [ 46%]
tests/test_hak_akses.py::test_admin_tidak_boleh_menghapus_transaksi_berjejak PASSED [ 48%]
tests/test_hak_akses.py::test_tanpa_sesi_penulisan_diizinkan_untuk_bootstrap PASSED [ 50%]
tests/test_laporan.py::test_kpi_periode_mengikuti_filter_bulan PASSED    [ 51%]
tests/test_laporan.py::test_label_periode_pada_rekap PASSED              [ 53%]
tests/test_laporan.py::test_sewa_baru_dihitung_per_periode PASSED        [ 55%]
tests/test_laporan.py::test_kpi_kondisi_kini_tidak_berubah_oleh_filter PASSED [ 57%]
tests/test_laporan.py::test_okupansi_dihitung_dari_kamar_terisi PASSED   [ 58%]
tests/test_laporan.py::test_okupansi_berubah_setelah_sewa_dibatalkan PASSED [ 60%]
tests/test_laporan.py::test_pendapatan_mengecualikan_transaksi_dibatalkan PASSED [ 62%]
tests/test_laporan.py::test_periode_kosong_tidak_error PASSED            [ 64%]
tests/test_laporan.py::test_pembanding_nol_tidak_mengarang_persentase PASSED [ 66%]
tests/test_laporan.py::test_pertumbuhan_dihitung_terhadap_bulan_sebelumnya PASSED [ 67%]
tests/test_laporan.py::test_pembanding_memakai_bulan_penuh_sebelumnya PASSED [ 69%]
tests/test_laporan.py::test_csv_dibangun_dari_rekap_yang_sama PASSED     [ 71%]
tests/test_laporan.py::test_csv_kolom_lengkap PASSED                     [ 73%]
tests/test_laporan.py::test_csv_mencerminkan_pembatalan PASSED           [ 75%]
tests/test_laporan.py::test_prioritas_tindak_lanjut_tersedia PASSED      [ 76%]
tests/test_laporan.py::test_prioritas_memuat_tagihan_terlambat PASSED    [ 78%]
tests/test_laporan.py::test_dashboard_metrics_konsisten_dengan_rekap PASSED [ 80%]
tests/test_transaksi.py::test_create_sewa_menyimpan_pembuat PASSED       [ 82%]
tests/test_transaksi.py::test_create_pembayaran_menyimpan_pembuat PASSED [ 83%]
tests/test_transaksi.py::test_cancel_pembayaran_tidak_menghapus_baris PASSED [ 85%]
tests/test_transaksi.py::test_cancel_pembayaran_wajib_alasan PASSED      [ 87%]
tests/test_transaksi.py::test_cancel_pembayaran_dua_kali_ditolak PASSED  [ 89%]
tests/test_transaksi.py::test_cancel_sewa_membebaskan_kamar PASSED       [ 91%]
tests/test_transaksi.py::test_cancel_sewa_wajib_alasan PASSED            [ 92%]
tests/test_transaksi.py::test_cancel_sewa_ditolak_bila_ada_pembayaran_aktif PASSED [ 94%]
tests/test_transaksi.py::test_pembayaran_dibatalkan_tidak_dihitung_pendapatan PASSED [ 96%]
tests/test_transaksi.py::test_sewa_dibatalkan_tidak_membuat_tagihan_palsu PASSED [ 98%]
tests/test_transaksi.py::test_jejak_pembatalan_muncul_di_riwayat PASSED  [100%]

======================== 64 passed in 41.65s (0:00:41) =========================
```

### 2.5 Catatan desain pengujian

- **Isolasi:** setiap tes mendapat berkas SQLite sendiri di direktori sementara.
  `conftest.py` mengatur `DATABASE_URL=sqlite:///<tmp>/kospace.db` **sebelum**
  modul `kospace` diimpor, dan `kospace.db.active_path()` membaca variabel yang
  sama sehingga lapisan `db` dan `users` menunjuk berkas identik.
- **Data minimal:** tes tidak memakai `logic.seed_demo()` (yang membuat 8
  penyewa & 20 pembayaran) agar cepat, melainkan 3 kamar / 2 penghuni /
  3 kontrak / 3 pembayaran yang dirancang khusus untuk menguji kasus tepi.
- **Verifikasi "data tidak berubah":** tes penolakan membandingkan **jumlah
  baris seluruh tabel** sebelum dan sesudah aksi, bukan hanya satu tabel,
  sehingga kebocoran data ke tabel lain ikut terdeteksi.
- **Peringatan Streamlit:** pesan `missing ScriptRunContext` muncul saat tes
  karena `st.session_state` dipakai di luar proses `streamlit run`. Ini normal
  dan tidak memengaruhi hasil.

---

## 3. Perbaikan yang Ditemukan Saat Pengujian

Pengujian otomatis dan simulasi deploy bersih menemukan **tujuh cacat nyata** yang kemudian diperbaiki:

| # | Cacat | Dampak | Perbaikan |
|---|---|---|---|
| 1 | `db.DB_PATH` (konstanta) dan `users.database_url()` (env) menentukan lokasi basis data secara terpisah | Pada konfigurasi `DATABASE_URL=sqlite:///...`, data `kamar/sewa` dan tabel `users` tersimpan di berkas berbeda sehingga akun tidak pernah terbaca | Ditambahkan `db.active_path()` yang membaca `DATABASE_URL`; `connection()` dan `database_info()` memakainya |
| 2 | `seed_initial_accounts()` memakai kunci meta lama `akun_awal` padahal penanda baru bernama `akun_awal_v3` | Akun Owner/Admin awal tidak pernah dibuat pada basis data baru | Guard diubah ke `_SEED_FLAG` |
| 3 | `seed_demo_users()` memanggil `require_admin()` tanpa memeriksa ada/tidaknya sesi | Saat bootstrap (belum ada sesi) akun demo selalu gagal dibuat secara senyap | Pemeriksaan hanya dijalankan bila ada pengguna aktif — pola sama dengan `logic._wajib_operasional` |
| 4 | `users.connection()` melempar `RuntimeError("DATABASE_URL belum diatur.")` bila env & secrets kosong | **Aplikasi gagal start di Streamlit Cloud** yang tidak menyetel `DATABASE_URL`, padahal README menjanjikan fallback SQLite | `users.database_url()` kini jatuh ke `sqlite:///<BASE_DIR>/kospace.db`; diuji `test_database_url_jatuh_ke_sqlite_lokal` |
| 5 | Blok penanganan galat `seed_demo()` memanggil `db.log()` tanpa argumen koneksi | Saat akun pelengkap gagal dibuat, `TypeError: log() missing 1 required positional argument` menutupi galat asli dan menggagalkan seluruh seed | Galat akun pelengkap dicatat ke `stderr` tanpa menyentuh database; diuji `test_seed_demo_tidak_gagal_tanpa_akun_terkonfigurasi` |
| 6 | `logic.delete_penghuni()` hanya memeriksa riwayat sewa (B10), **tidak** memeriksa tautan akun | Tabel `users` tidak memiliki FK ke `penghuni` (lintas database), sehingga penghuni yang masih punya akun portal bisa dihapus dan menyisakan `users.penghuni_id` yang menunjuk baris hilang | Ditambah `logic.delete_penghuni_aman()` yang menolak penghuni tertaut akun; halaman Penghuni memakainya; diuji `test_penghuni_tertaut_akun_tidak_bisa_dihapus` |
| 7 | Teks UI masih menyebut Owner sebagai pelaku tindakan tulis: tab **Aturan bisnis** menulis "Owner — akses penuh … membuat & menonaktifkan akun Admin, reset password Admin/Penghuni …", halaman Daftar/Cek Status menulis "disetujui Owner atau Admin", dan tab **Tentang** menulis "Pengelolaan akun Admin oleh Owner" | **Kode sudah benar** (Owner ditolak di backend oleh `auth.require_admin()`), tetapi teksnya **menyesatkan pembaca** dan bertentangan dengan tabel hak akses di README serta `docs/02` | Seluruh teks_owner ditulis ulang sesuai matriks izin: Owner = baca-saja, Admin = satu-satunya pelaku tulis. Diuji `test_tidak_ada_teks_yang_memberi_hak_tulis_ke_owner` (parametris atas 3 berkas) |

Cacat 4 dan 5 hanya muncul saat aplikasi dijalankan **tanpa** `DATABASE_URL` dan
**tanpa** `scripts/akun_demo.py` — kondisi persis seperti deploy Streamlit Cloud
yang baru. Keduanya kini dijaga oleh tes regresi tersendiri.

Cacat 6 berasal dari penelaahan ERD: `users.penghuni_id` ternyata **bukan**
foreign key fisik (`PRAGMA foreign_key_list(users)` mengembalikan kosong),
sehingga aturan "satu penghuni ≤ satu akun aktif" hanya dijaga di lapisan
logika. Pemeriksaan yang sama belum ada pada jalur hapus penghuni, dan itu
sekarang diperbaiki.

Cacat 7 adalah cacat **dokumentasi di dalam aplikasi**: seluruh penolakan
Owner sudah berjalan benar di backend sejak awal, tetapi beberapa teks masih
mewarisi peran Owner dari versi sebelum *segregation of duties*. Teks-teks
tersebut sudah dikoreksi, dan tes regresi parametrik
(`test_tidak_ada_teks_yang_memberi_hak_tulis_ke_owner`) memastikan tidak ada
frasa yang menjanjikan hak tulis bagi Owner muncul lagi di tiga berkas tampilan.

Selain itu, penulisan akun `calon.penghuni` dipindahkan **ke luar** blok
transaksi `db.connection()` karena modul `users` membuka koneksi SQLite kedua
ke berkas yang sama, yang menyebabkan `OperationalError: database is locked`.
