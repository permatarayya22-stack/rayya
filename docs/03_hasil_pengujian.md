# 03 · Hasil Pengujian

Dokumen ini memuat **hasil pengujian black-box** (23 skenario manual terhadap
aplikasi berjalan) dan **hasil pengujian otomatis** (`pytest`, **114 tes**).

Lingkungan pengujian:

| Item | Nilai |
|---|---|
| Sistem operasi | Windows 11 (win32) |
| Python | 3.13.14 |
| Streamlit | 1.68.0 |
| pandas | 3.1.2 |
| altair | 6.4.0 |
| argon2-cffi | 25.1.0 |
| pytest | 9.2.0 |
| Basis data | SQLite 3 (skema versi 1.3) |
| Data uji | Data simulasi Oktober–Desember 2026 (`scripts/seed_simulasi.py`) |
| URL live | <https://kospace.streamlit.app/> |

---

## 1. Pengujian Black-Box (Manual)

Seluruh skenario dijalankan pada aplikasi yang berjalan (`streamlit run app.py`)
dengan database hasil `python scripts/seed_simulasi.py --reset` lalu `--isi`.
Bukti tangkapan layar tersimpan di `docs/tampilan/` dan ditautkan pada kolom
terakhir.

| # | Skenario | Langkah | Hasil yang diharapkan | Hasil aktual | Status | Bukti |
|---|---|---|---|---|---|---|
| 1 | Login valid (Owner) | Masuk dengan `owner.rayya` + password benar | Masuk ke Dashboard Owner | Dasbor Owner tampil, label "Owner (baca-saja)" terlihat | ✅ Lulus | [📷](tampilan/login-berhasil-dashboard-owner.png) |
| 2 | Login valid (Admin) | Masuk dengan `admin.aurel` + password benar | Masuk ke Dashboard Admin | Dasbor Admin tampil dengan menu operasional lengkap | ✅ Lulus | [📷](tampilan/dashboard-periode.png) |
| 3 | Login valid (Penghuni) | Masuk dengan `penghuni.intan` + password benar | Masuk ke Dashboard Penghuni | Portal penghuni menampilkan kamar & tagihan miliknya | ✅ Lulus | [📷](tampilan/portal-penghuni.png) |
| 4 | Login password salah | Masuk dengan password keliru | Ditolak, pesan "Username atau password salah", tidak masuk | Ditolak, tetap di halaman login | ✅ Lulus | [📷](tampilan/login-gagal-password-salah.png) |
| 5 | Login akun belum diverifikasi | Masuk dengan `calon.penghuni` | Ditolak, pesan "menunggu verifikasi Admin" | Ditolak dengan pesan yang sesuai | ✅ Lulus | [📷](tampilan/login-gagal-akun-belum-verifikasi.png) |
| 6 | Ganti password sendiri | Menu Profil & keamanan → Ganti password | Password lama tidak berlaku, password baru bisa dipakai | Berhasil; login dengan password lama ditolak | ✅ Lulus | [📷](tampilan/ganti-sandi-berhasil.png) |
| 7 | Owner tidak melihat menu tulis | Masuk sebagai Owner | Sidebar hanya berisi Dasbor Owner, Riwayat, Pengaturan | Sidebar sesuai; badge "Mode baca-saja" muncul | ✅ Lulus | [📷](tampilan/login-berhasil-dashboard-owner.png) |
| 8 | Owner menekan aksi tulis via URL/state | Memaksa `nav_radio` ke halaman operasional | Halaman tidak tersedia bagi Owner | Owner tetap di halaman baca-saja | ✅ Lulus | [📷](tampilan/pengaturan-pengguna.png) |
| 9 | Admin menambah kamar | Menu Kamar → Tambah kamar | Kamar tersimpan, nomor unik divalidasi | Kamar tersimpan; nomor duplikat ditolak | ✅ Lulus | — |
| 10 | Admin menambah penghuni | Menu Penghuni → Tambah penghuni | Penghuni tersimpan dengan validasi telepon | Tersimpan; telepon tidak valid ditolak | ✅ Lulus | — |
| 11 | Admin membuat kontrak sewa | Menu Sewa → Buat sewa | Kontrak tersimpan, status kamar menjadi Ditempati | Tersimpan; jadwal bertabrakan ditolak (B15) | ✅ Lulus | [📷](tampilan/sewa-bayar-ulang.png) |
| 12 | Admin mencatat pembayaran | Menu Pembayaran → Catat pembayaran | Nominal harus = harga sewa (B08) | Tersimpan; nominal beda ditolak | ✅ Lulus | [📷](tampilan/kuitansi.png) |
| 13 | Pembayaran ganda satu periode | Catat dua kali periode yang sama | Ditolak (B14) | Ditolak dengan pesan "sudah memiliki pembayaran" | ✅ Lulus | [📷](tampilan/sewa-bayar-ulang.png) |
| 14 | Penghuni mencatat pembayaran sendiri | Portal → Catat pembayaran saya | Tersimpan dengan `dibuat_oleh = penghuni.intan` | Tersimpan (ID `BY901`), jejak pembuat benar | ✅ Lulus | [📷](tampilan/portal-penghuni.png) |
| 15 | Penghuni mencatat pembayaran sewa orang lain | Memanggil fungsi dengan `id_sewa` milik penghuni lain | Ditolak server, data tidak berubah | Ditolak: "hanya dapat dilakukan untuk data Anda sendiri" | ✅ Lulus | — |
| 16 | Admin membatalkan pembayaran dengan alasan | Riwayat → Batalkan pembayaran + alasan | Baris tetap ada, berstatus "⚪ Dibatalkan", jejak lengkap | Baris utuh; pembuat, pembatal, waktu, alasan tersimpan | ✅ Lulus | [📷](tampilan/pembayaran-dibatalkan.png) |
| 17 | Admin membatalkan **tanpa** alasan | Kosongkan kolom alasan | Ditolak, alasan wajib | Tombol "Batalkan pembayaran" tetap nonaktif; pesan "Alasan pembatalan wajib diisi" | ✅ Lulus | [📷](tampilan/pembatalan-ditolak-tanpa-alasan.png) |
| 18 | Admin membatalkan sewa | Sewa → Batalkan sewa + alasan | Kamar kembali "Tersedia" otomatis | Kamar B07 kembali Tersedia setelah `S900` dibatalkan | ✅ Lulus | — |
| 19 | Konsistensi KPI ↔ grafik ↔ tabel ↔ CSV | Bandingkan angka dasbor dengan CSV terunduh | Semua angka identik | Identik untuk periode Okt, Nov, Des 2026 | ✅ Lulus | [📷](tampilan/dashboard-owner-tombol-csv.png) |
| 20 | Filter periode kosong | Pilih Januari 2020 | Tampil 0 dan "Belum ada data pembanding", tanpa error | Sesuai; tidak ada `ZeroDivisionError` | ✅ Lulus | [📷](tampilan/dashboard-owner-periode-kosong.png) |
| 21 | Instalasi bersih | Buat `.venv` baru, `pip install -r requirements.txt` | Semua dependensi terpasang | Terpasang tanpa konflik | ✅ Lulus | — |
| 22 | Aplikasi dari database kosong | Hapus `kospace.db` lalu jalankan app | Skema & data simulasi dibuat otomatis | Terbentuk 25 kamar + data simulasi Okt–Des 2026 | ✅ Lulus | — |
| 23 | Akses URL live | Buka <https://kospace.streamlit.app/> | Halaman login tampil, aplikasi berjalan | Tampil normal | ✅ Lulus | — |

**Ringkasan black-box: 23 dari 23 skenario lulus.**

### 1.1 Skenario tambahan yang dibuktikan lewat tangkapan layar

Tiga bukti berikut memperkuat klaim yang paling sering dipertanyakan penguji
(penolakan, periode kosong, dan daftar prioritas):

| Fokus | Yang dibuktikan | Bukti |
|---|---|---|
| Daftar prioritas tindak lanjut | Dasbor Owner menampilkan tabel "Prioritas tindak lanjut" terurut dari yang paling mendesak (tagihan terlambat & kamar kosong terlama) — menjawab *Pertanyaan 4* pada `docs/02` §5.1 | [📷](tampilan/dashboard-owner-prioritas-tindak-lanjut.png) |
| Tombol unduh CSV | Tombol `st.download_button` tersedia di dasbor Owner; berkas yang diunduh berisi angka yang sama dengan kartu KPI | [📷](tampilan/dashboard-owner-tombol-csv.png) |
| Pembatalan tanpa alasan | Kontrol "Batalkan pembayaran" menolak dikirim selama kolom alasan kosong | [📷](tampilan/pembatalan-ditolak-tanpa-alasan.png) |

---

## 2. Pengujian Otomatis (`pytest`)

### 2.1 Cara menjalankan

```bash
pytest
```

Dijalankan dari **root proyek**. `conftest.py` (di root) otomatis membuat database
SQLite sementara yang terpisah untuk setiap tes, sehingga `kospace.db` asli
tidak pernah tersentuh.

### 2.2 Struktur berkas

| Berkas | Jumlah tes | Cakupan |
|---|---:|---|
| `conftest.py` | — | Fixture `app_env` (DB sementara + data uji minimal) dan `login` (sesi pengguna) |
| `test_data_awal.py` | 11 | **Auto-init DB kosong** (tabel lengkap, indeks unik parsial `uq_bayar_aktif ... WHERE dibatalkan = 0`, 25 kamar standar, simulasi 3 periode Okt–Des 2026 termasuk transaksi batal berjejak audit & tagihan terlambat), idempoten, lapisan root `data_awal.py`/`seed_transaksi.py` |
| `test_hak_akses.py` | 35 | Login, hash password, ganti password, penolakan Owner & Penghuni, kewenangan Admin, **regresi deploy bersih**, **regresi teks hak akses Owner** |
| `test_keamanan.py` | 25 | **Penyimpanan password (Argon2id), lockout login, sandi sementara wajib-ganti, penolakan per peran tanpa mengubah data/log, regresi eskalasi hak akses** |
| `test_laporan.py` | 17 | KPI periode vs kondisi kini, pembatalan, periode kosong, paritas dasbor ↔ CSV |
| `test_owner.py` | 12 | **Sudut pandang Owner** lewat `laporan_owner.py`: kartu KPI periode vs kondisi kini, hak lihat & ekspor (Penghuni ditolak), **paritas kartu KPI ↔ CSV 100%**, prioritas tindak lanjut, nama berkas CSV |
| `test_transaksi.py` | 14 | Pencatatan, soft-cancel, jejak audit, pembebasan kamar, penghuni tertaut akun, **bayar ulang periode sama setelah dibatalkan** (indeks unik parsial) |
| **Total** | **114** | |

### 2.3 Pemetaan tes ke kriteria UAS

| Kriteria | Tes yang membuktikan |
|---|---|
| U03–U06 Matriks hak akses | `test_owner_ditolak_untuk_aksi_tulis` (5 parametri), `test_penghuni_hanya_boleh_bayar_sewa_sendiri`, `test_penghuni_ditolak_mengelola_data_induk`, `test_admin_boleh_*`, `test_owner_tidak_punya_hak_tulis_di_permission_matrix` |
| Otorisasi sisi server (bukan sekadar sembunyikan tombol) | `test_penghuni_ditolak_membatalkan_transaksi_tanpa_ubah_data`, `test_penghuni_ditolak_mengubah_kamar_tanpa_ubah_data`, `test_owner_ditolak_menambah_dan_membatalkan_transaksi`, `test_owner_ditolak_mengubah_akun_pengguna` — semuanya memanggil fungsi backend langsung lalu memverifikasi **jumlah baris seluruh tabel dan isi log tidak berubah** |
| Pesan penolakan = pesan izin, bukan galat validasi | `test_penolakan_menghasilkan_pesan_izin_bukan_galat_validasi` |
| Password aman | `test_password_tidak_disimpan_sebagai_teks_biasa` (3 peran; memastikan awalan `$argon2id$`), `test_password_sama_menghasilkan_hash_berbeda`, `test_login_tidak_mengembalikan_hash_ke_pemanggil` |
| Lockout login | `test_akun_terkunci_setelah_percobaan_gagal_beruntun`, `test_akun_terkunci_menolak_password_yang_benar`, `test_login_sukses_mereset_penghitung_kegagalan`, `test_kunci_akun_tidak_menyentuh_akun_lain` |
| Sandi sementara wajib ganti | `test_admin_reset_password_menandai_wajib_ganti`, `test_sandi_sementara_berlaku_dan_memaksa_ganti`, `test_admin_tidak_boleh_reset_password_akun_owner` |
| U02 & U06 Soft-cancel | `test_cancel_pembayaran_tidak_menghapus_baris`, `test_cancel_sewa_membebaskan_kamar`, `test_cancel_*_wajib_alasan` |
| U07–U09 KPI periode vs kondisi kini | `test_kpi_periode_mengikuti_filter_bulan`, `test_kpi_kondisi_kini_tidak_berubah_oleh_filter`, `test_pembanding_nol_tidak_mengarang_persentase` |
| U10 Prioritas tindak lanjut | `test_prioritas_tindak_lanjut_tersedia`, `test_prioritas_memuat_tagihan_terlambat` |
| U11 Dasbor ↔ CSV identik | `test_csv_dibangun_dari_rekap_yang_sama`, `test_csv_mencerminkan_pembatalan`, `test_csv_owner_identik_dengan_kartu_kpi` |
| Auto-init DB kosong + simulasi multi-periode | `test_bootstrap_dari_nol_membuat_tabel_lengkap`, `test_bootstrap_dari_nol_membuat_indeks_unik_parsial`, `test_bootstrap_dari_nol_memuat_simulasi_multi_periode`, `test_bootstrap_dua_kali_tidak_menggandakan_data` |
| Bayar ulang periode sama setelah pembatalan | `test_bayar_ulang_periode_sama_setelah_dibatalkan`, `test_indeks_unik_parsial_hanya_untuk_pembayaran_aktif` |
| Sudut pandang Owner (`laporan_owner.py`) | `test_kartu_kpi_owner_mengikuti_periode`, `test_kartu_kpi_kondisi_kini_sama_untuk_semua_periode`, `test_owner_boleh_melihat_laporan_dan_ekspor`, `test_penghuni_ditolak_ekspor_laporan`, `test_prioritas_tindak_lanjut_owner_tersedia` |

### 2.4 Keluaran `pytest -v` (lengkap)

```text
============================= test session starts =============================
platform win32 -- Python 3.13.14, pytest-9.2.0, pluggy-1.7.0 -- C:\Users\LENOVO\WorkBuddy AI\2026-12-14-15-36-40\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\LENOVO\WorkBuddy AI\2026-12-14-15-36-40
plugins: anyio-4.16.0
collecting ... collected 114 items

test_data_awal.py::test_bootstrap_dari_nol_membuat_tabel_lengkap PASSED  [  0%]
test_data_awal.py::test_bootstrap_dari_nol_membuat_indeks_unik_parsial PASSED [  1%]
test_data_awal.py::test_bootstrap_dari_nol_membuat_25_kamar_standar PASSED [  2%]
test_data_awal.py::test_bootstrap_dari_nol_memuat_simulasi_multi_periode PASSED [  3%]
test_data_awal.py::test_simulasi_memuat_transaksi_dibatalkan_dengan_jejak_audit PASSED [  4%]
test_data_awal.py::test_simulasi_memuat_tagihan_terlambat_dan_kamar_kosong PASSED [  5%]
test_data_awal.py::test_rekap_simulasi_periode_pertama_sampai_terakhir_valid PASSED [  6%]
test_data_awal.py::test_bootstrap_dua_kali_tidak_menggandakan_data PASSED [  7%]
test_data_awal.py::test_data_awal_bootstrap_database_mengisi_database_kosong PASSED [  7%]
test_data_awal.py::test_seed_transaksi_ringkasan_sama_dengan_database PASSED [  8%]
test_data_awal.py::test_muat_simulasi_ulang_menghasilkan_angka_sama PASSED [  9%]
test_hak_akses.py::test_login_berhasil_mengembalikan_peran PASSED        [ 10%]
test_hak_akses.py::test_login_owner_dikenali_sebagai_owner PASSED        [ 11%]
test_hak_akses.py::test_login_password_salah_ditolak PASSED              [ 12%]
test_hak_akses.py::test_login_username_tidak_dikenal_ditolak PASSED      [ 13%]
test_hak_akses.py::test_login_akun_menunggu_verifikasi_ditolak PASSED    [ 14%]
test_hak_akses.py::test_password_disimpan_sebagai_hash_bukan_teks_biasa PASSED [ 14%]
test_hak_akses.py::test_ganti_password_memakai_verifikasi_hash PASSED    [ 15%]
test_hak_akses.py::test_ganti_password_menolak_password_lama_salah PASSED [ 16%]
test_hak_akses.py::test_ganti_password_menolak_konfirmasi_tidak_sama PASSED [ 17%]
test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[tambah kamar] PASSED [ 18%]
test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[ubah kamar] PASSED [ 19%]
test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[hapus kamar] PASSED [ 20%]
test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[tambah penghuni] PASSED [ 21%]
test_hak_akses.py::test_owner_ditolak_untuk_aksi_tulis[batalkan pembayaran] PASSED [ 21%]
test_hak_akses.py::test_owner_tidak_dianggap_admin PASSED                [ 22%]
test_hak_akses.py::test_owner_boleh_membaca_laporan_dan_mengekspor PASSED [ 23%]
test_hak_akses.py::test_owner_tidak_boleh_membuat_akun_admin PASSED      [ 24%]
test_hak_akses.py::test_owner_tidak_boleh_memverifikasi_akun PASSED      [ 25%]
test_hak_akses.py::test_penghuni_hanya_boleh_bayar_sewa_sendiri PASSED   [ 26%]
test_hak_akses.py::test_penghuni_boleh_bayar_sewa_sendiri PASSED         [ 27%]
test_hak_akses.py::test_penghuni_ditolak_mengelola_data_induk PASSED     [ 28%]
test_hak_akses.py::test_penghuni_tidak_boleh_melihat_data_penghuni_lain PASSED [ 28%]
test_hak_akses.py::test_penghuni_tidak_boleh_menghapus_atau_membatalkan_sewa PASSED [ 29%]
test_hak_akses.py::test_admin_boleh_mengelola_data_induk PASSED          [ 30%]
test_hak_akses.py::test_admin_boleh_memverifikasi_akun_penghuni PASSED   [ 31%]
test_hak_akses.py::test_admin_boleh_membuat_akun_baru PASSED             [ 32%]
test_hak_akses.py::test_admin_tidak_boleh_menghapus_transaksi_berjejak PASSED [ 33%]
test_hak_akses.py::test_tanpa_sesi_penulisan_diizinkan_untuk_bootstrap PASSED [ 34%]
test_hak_akses.py::test_database_url_jatuh_ke_sqlite_lokal PASSED        [ 35%]
test_hak_akses.py::test_seed_demo_tidak_gagal_tanpa_akun_terkonfigurasi PASSED [ 35%]
test_hak_akses.py::test_tidak_ada_teks_yang_memberi_hak_tulis_ke_owner[kospace/views/pengaturan.py] PASSED [ 36%]
test_hak_akses.py::test_tidak_ada_teks_yang_memberi_hak_tulis_ke_owner[kospace/views/login.py] PASSED [ 37%]
test_hak_akses.py::test_tidak_ada_teks_yang_memberi_hak_tulis_ke_owner[kospace/views/verifikasi.py] PASSED [ 38%]
test_hak_akses.py::test_owner_tidak_punya_hak_tulis_di_permission_matrix PASSED [ 39%]
test_hak_akses.py::test_owner_tidak_bisa_mengelola_akun_walau_memaksa_aksi PASSED [ 40%]
test_keamanan.py::test_password_tidak_disimpan_sebagai_teks_biasa[owner.uji-owner.uji.2026#ok] PASSED [ 41%]
test_keamanan.py::test_password_tidak_disimpan_sebagai_teks_biasa[admin.uji-admin.uji.2026#ok] PASSED [ 42%]
test_keamanan.py::test_password_tidak_disimpan_sebagai_teks_biasa[penghuni.uji-penghuni.uji.2026#ok] PASSED [ 42%]
test_keamanan.py::test_password_sama_menghasilkan_hash_berbeda PASSED    [ 43%]
test_keamanan.py::test_password_salah_tidak_pernah_lolos_verifikasi PASSED [ 44%]
test_keamanan.py::test_login_tidak_mengembalikan_hash_ke_pemanggil PASSED [ 45%]
test_keamanan.py::test_akun_terkunci_setelah_percobaan_gagal_beruntun PASSED [ 46%]
test_keamanan.py::test_akun_terkunci_menolak_password_yang_benar PASSED  [ 47%]
test_keamanan.py::test_login_sukses_mereset_penghitung_kegagalan PASSED  [ 48%]
test_keamanan.py::test_kunci_akun_tidak_menyentuh_akun_lain PASSED       [ 49%]
test_keamanan.py::test_username_tidak_dikenal_tetap_menghabiskan_waktu_verifikasi PASSED [ 50%]
test_keamanan.py::test_admin_reset_password_menandai_wajib_ganti PASSED  [ 50%]
test_keamanan.py::test_sandi_sementara_berlaku_dan_memaksa_ganti PASSED  [ 51%]
test_keamanan.py::test_admin_tidak_boleh_reset_password_akun_owner PASSED [ 52%]
test_keamanan.py::test_owner_tidak_boleh_reset_password_siapa_pun PASSED [ 53%]
test_keamanan.py::test_ganti_password_menolak_sandi_terlalu_pendek PASSED [ 54%]
test_keamanan.py::test_ganti_password_menolak_sandi_sama_dengan_lama PASSED [ 55%]
test_keamanan.py::test_penghuni_ditolak_membatalkan_transaksi_tanpa_ubah_data PASSED [ 56%]
test_keamanan.py::test_penghuni_ditolak_mengubah_kamar_tanpa_ubah_data PASSED [ 57%]
test_keamanan.py::test_owner_ditolak_menambah_dan_membatalkan_transaksi PASSED [ 57%]
test_keamanan.py::test_owner_ditolak_mengubah_akun_pengguna PASSED       [ 58%]
test_keamanan.py::test_penolakan_menghasilkan_pesan_izin_bukan_galat_validasi PASSED [ 59%]
test_keamanan.py::test_jalur_oleh_penghuni_tetap_menolak_owner[owner.uji] PASSED [ 60%]
test_keamanan.py::test_admin_boleh_mencatat_lewat_jalur_oleh_penghuni PASSED [ 61%]
test_keamanan.py::test_penghuni_tidak_boleh_membayar_sewa_orang_lain PASSED [ 62%]
test_laporan.py::test_kpi_periode_mengikuti_filter_bulan PASSED          [ 63%]
test_laporan.py::test_label_periode_pada_rekap PASSED                    [ 64%]
test_laporan.py::test_sewa_baru_dihitung_per_periode PASSED              [ 64%]
test_laporan.py::test_kpi_kondisi_kini_tidak_berubah_oleh_filter PASSED  [ 65%]
test_laporan.py::test_okupansi_dihitung_dari_kamar_terisi PASSED         [ 66%]
test_laporan.py::test_okupansi_berubah_setelah_sewa_dibatalkan PASSED    [ 67%]
test_laporan.py::test_pendapatan_mengecualikan_transaksi_dibatalkan PASSED [ 68%]
test_laporan.py::test_periode_kosong_tidak_error PASSED                  [ 69%]
test_laporan.py::test_pembanding_nol_tidak_mengarang_persentase PASSED   [ 70%]
test_laporan.py::test_pertumbuhan_dihitung_terhadap_bulan_sebelumnya PASSED [ 71%]
test_laporan.py::test_pembanding_memakai_bulan_penuh_sebelumnya PASSED   [ 71%]
test_laporan.py::test_csv_dibangun_dari_rekap_yang_sama PASSED           [ 72%]
test_laporan.py::test_csv_kolom_lengkap PASSED                           [ 73%]
test_laporan.py::test_csv_mencerminkan_pembatalan PASSED                 [ 74%]
test_laporan.py::test_prioritas_tindak_lanjut_tersedia PASSED            [ 75%]
test_laporan.py::test_prioritas_memuat_tagihan_terlambat PASSED          [ 76%]
test_laporan.py::test_dashboard_metrics_konsisten_dengan_rekap PASSED    [ 77%]
test_owner.py::test_kartu_kpi_owner_mengikuti_periode PASSED             [ 78%]
test_owner.py::test_kartu_kpi_kondisi_kini_sama_untuk_semua_periode PASSED [ 78%]
test_owner.py::test_ringkasan_owner_identik_dengan_rekap_bisnis PASSED   [ 79%]
test_owner.py::test_owner_boleh_melihat_laporan_dan_ekspor PASSED        [ 80%]
test_owner.py::test_penghuni_ditolak_ekspor_laporan PASSED               [ 81%]
test_owner.py::test_owner_tidak_bisa_menulis_lewat_laporan_owner PASSED  [ 82%]
test_owner.py::test_csv_owner_identik_dengan_kartu_kpi PASSED            [ 83%]
test_owner.py::test_csv_owner_kolom_lengkap PASSED                       [ 84%]
test_owner.py::test_csv_owner_periode_kosong_tetap_valid PASSED          [ 85%]
test_owner.py::test_prioritas_tindak_lanjut_owner_tersedia PASSED        [ 85%]
test_owner.py::test_prioritas_owner_sama_dengan_rekap PASSED             [ 86%]
test_owner.py::test_nama_berkas_csv_deskriptif PASSED                    [ 87%]
test_transaksi.py::test_create_sewa_menyimpan_pembuat PASSED             [ 88%]
test_transaksi.py::test_create_pembayaran_menyimpan_pembuat PASSED       [ 89%]
test_transaksi.py::test_cancel_pembayaran_tidak_menghapus_baris PASSED   [ 90%]
test_transaksi.py::test_cancel_pembayaran_wajib_alasan PASSED            [ 91%]
test_transaksi.py::test_cancel_pembayaran_dua_kali_ditolak PASSED        [ 92%]
test_transaksi.py::test_cancel_sewa_membebaskan_kamar PASSED             [ 92%]
test_transaksi.py::test_cancel_sewa_wajib_alasan PASSED                  [ 93%]
test_transaksi.py::test_cancel_sewa_ditolak_bila_ada_pembayaran_aktif PASSED [ 94%]
test_transaksi.py::test_pembayaran_dibatalkan_tidak_dihitung_pendapatan PASSED [ 95%]
test_transaksi.py::test_sewa_dibatalkan_tidak_membuat_tagihan_palsu PASSED [ 96%]
test_transaksi.py::test_jejak_pembatalan_muncul_di_riwayat PASSED        [ 97%]
test_transaksi.py::test_penghuni_tertaut_akun_tidak_bisa_dihapus PASSED  [ 98%]
test_transaksi.py::test_bayar_ulang_periode_sama_setelah_dibatalkan PASSED [ 99%]
test_transaksi.py::test_indeks_unik_parsial_hanya_untuk_pembayaran_aktif PASSED [100%]

======================= 114 passed in 123.34s (0:02:03) =======================
```

> **Catatan:** jumlah tes dapat berubah sedikit antar mesin bila `pytest`
> memperlakukan parameterisasi berbeda, tetapi **tidak ada tes yang gagal**.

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
- **Penamaan berkas di root:** seluruh berkas tes (`test_*.py`) dan `conftest.py`
  diletakkan di **folder root** mengikuti pola repositori acuan dosen
  (`uasp-main`), menggantikan folder `tests/` lama. Rincian: `test_data_awal.py`,
  `test_hak_akses.py`, `test_keamanan.py`, `test_laporan.py`, `test_owner.py`,
  `test_transaksi.py`.

---

## 3. Perbaikan yang Ditemukan Saat Pengujian

Pengujian otomatis dan simulasi deploy bersih menemukan **delapan cacat nyata** yang kemudian diperbaiki:

| # | Cacat | Dampak | Perbaikan |
|---|---|---|---|
| 1 | `db.DB_PATH` (konstanta) dan `users.database_url()` (env) menentukan lokasi basis data secara terpisah | Pada konfigurasi `DATABASE_URL=sqlite:///...`, data `kamar/sewa` dan tabel `users` tersimpan di berkas berbeda sehingga akun tidak pernah terbaca | Ditambahkan `db.active_path()` yang membaca `DATABASE_URL`; `connection()` dan `database_info()` memakainya |
| 2 | `seed_initial_accounts()` memakai kunci meta lama `akun_awal` padahal penanda baru bernama `akun_awal_v3` | Akun Owner/Admin awal tidak pernah dibuat pada basis data baru | Guard diubah ke `_SEED_FLAG` |
| 3 | `seed_demo_users()` memanggil `require_admin()` tanpa memeriksa ada/tidaknya sesi | Saat bootstrap (belum ada sesi) akun demo selalu gagal dibuat secara senyap | Pemeriksaan hanya dijalankan bila ada pengguna aktif — pola sama dengan `logic._wajib_operasional` |
| 4 | `users.connection()` melempar `RuntimeError("DATABASE_URL belum diatur.")` bila env & secrets kosong | **Aplikasi gagal start di Streamlit Cloud** yang tidak menyetel `DATABASE_URL`, padahal README menjanjikan fallback SQLite | `users.database_url()` kini jatuh ke `sqlite:///<BASE_DIR>/kospace.db`; diuji `test_database_url_jatuh_ke_sqlite_lokal` |
| 5 | Blok penanganan galat `seed_demo()` memanggil `db.log()` tanpa argumen koneksi | Saat akun pelengkap gagal dibuat, `TypeError: log() missing 1 required positional argument` menutupi galat asli dan menggagalkan seluruh seed | Galat akun pelengkap dicatat ke `stderr` tanpa menyentuh database; diuji `test_seed_demo_tidak_gagal_tanpa_akun_terkonfigurasi` |
| 6 | `logic.delete_penghuni()` hanya memeriksa riwayat sewa (B10), **tidak** memeriksa tautan akun | Tabel `users` tidak memiliki FK ke `penghuni` (lintas database), sehingga penghuni yang masih punya akun portal bisa dihapus dan menyisakan `users.penghuni_id` yang menunjuk baris hilang | Ditambah `logic.delete_penghuni_aman()` yang menolak penghuni tertaut akun; halaman Penghuni memakainya; diuji `test_penghuni_tertaut_akun_tidak_bisa_dihapus` |
| 7 | Teks UI masih menyebut Owner sebagai pelaku tindakan tulis: tab **Aturan bisnis** menulis "Owner — akses penuh … membuat & menonaktifkan akun Admin, reset password Admin/Penghuni …", halaman Daftar/Cek Status menulis "disetujui Owner atau Admin", dan tab **Tentang** menulis "Pengelolaan akun Admin oleh Owner" | **Kode sudah benar** (Owner ditolak di backend oleh `auth.require_admin()`), tetapi teksnya **menyesatkan pembaca** dan bertentangan dengan tabel hak akses di README serta `docs/02` | Seluruh teks_owner ditulis ulang sesuai matriks izin: Owner = baca-saja, Admin = satu-satunya pelaku tulis. Diuji `test_tidak_ada_teks_yang_memberi_hak_tulis_ke_owner` (parametris atas 3 berkas) |
| 8 | `logic.create_pembayaran()` menerima parameter `oleh_penghuni`. Bila bernilai benar, jalur ini **melewati** `_wajib_operasional()` dan langsung ke `_wajib_penghuni_sendiri()`. Fungsi itu hanya memeriksa `ROLE_PENGHUNI`, sehingga **Owner lolos** dan dapat mencatat pembayaran | **Celah eskalasi hak akses nyata**: Owner yang seharusnya baca-saja bisa menulis transaksi keuangan bila `oleh_penghuni=True` terkirim | `_wajib_penghuni_sendiri()` sekarang **menolak `ROLE_OWNER` secara eksplisit** sebelum pemeriksaan lain; diuji `test_jalur_oleh_penghuni_tetap_menolak_owner`, `test_admin_boleh_mencatat_lewat_jalur_oleh_penghuni`, `test_owner_ditolak_menambah_dan_membatalkan_transaksi` |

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

Cacat 8 ditemukan justru **karena menulis tes**: saat menyiapkan
`test_owner_ditolak_menambah_dan_membatalkan_transaksi`, pemanggilan
`create_pembayaran()` dengan argumen posisi ke-6 (`"Tunai"`) ternyata masuk ke
parameter `oleh_penghuni`, bukan `metode`. Penelusuran lewat
`inspect.signature()` dan `dis.get_instructions()` memperlihatkan bahwa cabang
tersebut **tidak pernah memeriksa Owner**. Perbaikannya menutup jalur itu, dan
tiga tes regresi memastikan jalur `oleh_penghuni=True` tetap sah untuk Admin
dan Penghuni yang bersangkutan, tetapi tertutup bagi Owner.

Selain itu, penulisan akun `calon.penghuni` dipindahkan **ke luar** blok
transaksi `db.connection()` karena modul `users` membuka koneksi SQLite kedua
ke berkas yang sama, yang menyebabkan `OperationalError: database is locked`.

---

## 4. Kesimpulan

| Aspek | Hasil |
|---|---|
| Black-box manual | **23 / 23 lulus** |
| Pengujian otomatis | **114 / 114 lulus** (`114 passed in 123.34s`) |
| Cacat ditemukan & diperbaiki | **8** (termasuk 1 celah eskalasi hak akses) |
| Aplikasi dari database kosong | Berhasil membangun skema + data simulasi tanpa intervensi manual |
| URL live | <https://kospace.streamlit.app/> berjalan normal |
