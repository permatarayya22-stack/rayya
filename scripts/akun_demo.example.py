"""KOSPACE - Template sumber password akun awal (aman untuk di-commit).

Salin berkas ini menjadi `scripts/akun_demo.py` lalu isi nilainya:

    cp scripts/akun_demo.example.py scripts/akun_demo.py

Alternatif yang lebih aman untuk aplikasi live: simpan nilai yang sama pada
Secrets Streamlit Cloud (Settings > Secrets) atau variabel lingkungan:

    KOSPACE_SEED_PASSWORD_OWNER_RAYA   = "..."
    KOSPACE_SEED_PASSWORD_ADMIN_AUREL  = "..."
    KOSPACE_SEED_PASSWORD_ADMIN_ALYA   = "..."
    KOSPACE_SEED_PASSWORD_ADMIN_SHINTIA= "..."

Secrets/ENV selalu menang atas berkas `akun_demo.py`.
"""

from __future__ import annotations

# Isi dengan password awal masing-masing akun. Minimal 12 karakter.
PASSWORD_AWAL: dict[str, str] = {
    "OWNER_RAYA": "",
    "ADMIN_AUREL": "",
    "ADMIN_ALYA": "",
    "ADMIN_SHINTIA": "",
    # Akun demo Penghuni (opsional; bila kosong akun demo dilewati).
    "PENGHUNI_INTAN": "",
    "PENGHUNI_SALSA": "",
    # Akun calon penghuni berstatus "Menunggu Verifikasi" (bahan uji Admin).
    "CALON_PENGHUNI": "",
}
