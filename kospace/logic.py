"""KOSPACE - Aturan bisnis, validasi, status otomatis, dan laporan.

Seluruh aturan pada dokumen KOSPACE diterapkan di lapisan ini agar halaman
Streamlit hanya berfokus pada tampilan.
"""

from __future__ import annotations

import calendar
import re
import sqlite3
from datetime import date, datetime, timedelta

from . import db

# ---------------------------------------------------------------------------
# Konstanta
# ---------------------------------------------------------------------------
BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]
BULAN_SINGKAT = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun",
                 "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]

ROOM_TYPES = ["Tipe A", "Tipe B", "Tipe C"]
ROOM_DEFAULTS = {
    "Tipe A": {"harga": 1_300_000, "fasilitas": "AC, Wi-Fi, kamar mandi dalam"},
    "Tipe B": {"harga": 950_000, "fasilitas": "AC, Wi-Fi, kamar mandi luar"},
    "Tipe C": {"harga": 700_000, "fasilitas": "Kipas angin, Wi-Fi, kamar mandi luar"},
}

STATUS_SEWA = ["Aktif", "Selesai"]
STATUS_PEMBAYARAN = ["Lunas", "Belum Dibayar", "Terlambat"]


class BusinessError(Exception):
    """Kesalahan yang ramah dibaca pengguna."""


def _aktor() -> str:
    """Username pelaku saat ini (untuk kolom jejak audit), atau 'sistem'."""
    nama = db.current_actor()
    if nama:
        return nama
    try:
        from . import auth

        user = auth.current_user() or {}
        return str(user.get("username") or "sistem")
    except Exception:
        return "sistem"


def _waktu_sekarang() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _wajib_operasional(aksi: str) -> None:
    """Tolak tindakan tulis di lapisan logika, bukan hanya di tampilan.

    Sejak revisi UAS, HANYA Admin yang boleh menulis data operasional
    (kamar, penghuni, sewa, pembayaran, pembatalan). Owner bersifat
    baca-saja. Tanpa sesi (bootstrap/skrip pemeliharaan) pemeriksaan
    dilewati agar inisialisasi database pertama tetap berjalan.
    """
    try:
        from . import auth

        pengguna = auth.current_user()
    except Exception:
        return
    if pengguna is None:
        return
    peran = auth.normalize_role(pengguna.get("role"))
    if peran != auth.ROLE_ADMIN:
        raise BusinessError(
            f"{aksi} hanya dapat dilakukan oleh Admin. "
            "Owner bersifat baca-saja (read-only)."
        )


def _wajib_admin(aksi: str) -> None:
    """Alias lama; tindakan tulis operasional kini HANYA milik Admin."""
    _wajib_operasional(aksi)


def _wajib_penghuni_sendiri(id_penghuni, aksi: str) -> None:
    """Penghuni hanya boleh menulis data miliknya; Admin bebas.

    Selain memeriksa kepemilikan, fungsi ini menolak Owner secara tegas.
    Alasannya: jalur `oleh_penghuni=True` pada `create_pembayaran()` sengaja
    MELEWATI `_wajib_operasional()`, sehingga bila Owner bisa masuk lewat
    jalur itu ia akan mendapat hak tulis yang bertentangan dengan perannya
    (baca-saja). Penolakan di sini menutup celah tersebut walau pemanggil
    salah menaruh argumen pada posisi `oleh_penghuni`.
    """
    try:
        from . import auth

        pengguna = auth.current_user()
    except Exception:
        return
    if pengguna is None:
        return
    peran = auth.normalize_role(pengguna.get("role"))
    if peran == auth.ROLE_OWNER:
        raise BusinessError(
            f"{aksi} hanya dapat dilakukan oleh Admin atau Penghuni yang "
            "bersangkutan. Owner bersifat baca-saja (read-only)."
        )
    if peran == auth.ROLE_PENGHUNI:
        if str(pengguna.get("penghuni_id") or "") != str(id_penghuni or ""):
            raise BusinessError(f"{aksi} hanya dapat dilakukan untuk data Anda sendiri.")


# ---------------------------------------------------------------------------
# Utilitas tanggal
# ---------------------------------------------------------------------------
def parse_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        raise BusinessError("Format tanggal tidak valid.")


def add_months(d: date, months: int) -> date:
    """Tambahkan bulan dengan kliping akhir bulan (31 Jan + 1 bln = 28 Feb)."""
    total = d.month - 1 + months
    tahun = d.year + total // 12
    bulan = total % 12 + 1
    hari = min(d.day, calendar.monthrange(tahun, bulan)[1])
    return date(tahun, bulan, hari)


def rental_end_date(start: date, durasi: int) -> date:
    """Tanggal selesai = awal bulan ke-N dikurangi satu hari (inklusif)."""
    return add_months(start, durasi) - timedelta(days=1)


def duration_months(start: date, end: date) -> int:
    """Perkiraan jumlah bulan inklusif antara dua tanggal."""
    if end < start:
        return 0
    bulan = (end.year - start.year) * 12 + (end.month - start.month)
    if end.day >= start.day:
        bulan += 1
    return max(1, bulan)


def month_range(start: date, end: date) -> list[tuple[int, int]]:
    """Daftar (tahun, bulan) dari bulan mulai sampai bulan selesai."""
    if end < start:
        return []
    hasil = []
    tahun, bulan = start.year, start.month
    while (tahun, bulan) <= (end.year, end.month):
        hasil.append((tahun, bulan))
        bulan += 1
        if bulan > 12:
            bulan = 1
            tahun += 1
    return hasil


def due_date_for_period(start: date, tahun: int, bulan: int) -> date:
    """Jatuh tempo tanggal 10. Periode pertama tidak mendahului tanggal masuk."""
    jatuh_tempo = date(tahun, bulan, 10)
    if (tahun, bulan) == (start.year, start.month) and start > jatuh_tempo:
        return start
    return jatuh_tempo


def _rp(value) -> str:
    return "Rp" + f"{int(value):,}".replace(",", ".")


def today_iso() -> str:
    return date.today().isoformat()


def today_label() -> str:
    d = date.today()
    return f"{HARI[d.weekday()]}, {d.day} {BULAN[d.month - 1]} {d.year}"


def month_label(bulan: int) -> str:
    return BULAN[bulan - 1]


def period_label(bulan: int, tahun: int) -> str:
    return f"{BULAN[bulan - 1]} {tahun}"


# ---------------------------------------------------------------------------
# Validasi umum
# ---------------------------------------------------------------------------
def _teks_wajib(value, label: str, maks: int = 120) -> str:
    hasil = (str(value) if value is not None else "").strip()
    if not hasil:
        raise BusinessError(f"{label} wajib diisi.")
    if len(hasil) > maks:
        raise BusinessError(f"{label} maksimal {maks} karakter.")
    return hasil


def _angka_positif(value, label: str) -> int:
    try:
        angka = int(value)
    except (TypeError, ValueError):
        raise BusinessError(f"{label} harus berupa angka bulat.")
    if angka <= 0:
        raise BusinessError(f"{label} harus lebih dari 0 (B08).")
    return angka


def _validasi_telepon(value, label: str, wajib: bool = True) -> str:
    teks = (str(value) if value is not None else "").strip()
    if not teks:
        if wajib:
            raise BusinessError(f"{label} wajib diisi.")
        return ""
    bersih = re.sub(r"[\s\-]", "", teks)
    if not re.fullmatch(r"\+?\d{8,18}", bersih):
        raise BusinessError(
            f"{label} tidak valid. Gunakan 8-18 digit angka (boleh diawali +)."
        )
    return teks


def _normalisasi_nomor(value) -> str:
    return str(value or "").strip().upper().replace(" ", "")


def _validasi_nomor_kamar(nomor: str) -> str:
    if not nomor:
        raise BusinessError("Nomor kamar wajib diisi (B01).")
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9\-]{0,9}", nomor):
        raise BusinessError(
            "Nomor kamar hanya boleh huruf/angka/tanda hubung, maksimal 10 karakter."
        )
    return nomor


def _pastikan_unik_nomor(conn: sqlite3.Connection, nomor: str, kecuali: str | None = None) -> None:
    if kecuali:
        row = conn.execute(
            "SELECT id_kamar FROM kamar WHERE nomor_kamar = ? AND id_kamar <> ?",
            (nomor, kecuali),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT id_kamar FROM kamar WHERE nomor_kamar = ?", (nomor,)
        ).fetchone()
    if row:
        raise BusinessError(
            f"Nomor kamar {nomor} sudah dipakai kamar lain. Nomor kamar harus unik (B01)."
        )


def _pastikan_ada(conn: sqlite3.Connection, table: str, pk: str, value: str, label: str) -> dict:
    row = conn.execute(f"SELECT * FROM {table} WHERE {pk} = ?", (value,)).fetchone()
    if not row:
        raise BusinessError(f"{label} tidak ditemukan.")
    return dict(row)


def _konversi_integrity_error(exc: sqlite3.IntegrityError) -> BusinessError:
    pesan = str(exc)
    if "kamar.nomor_kamar" in pesan:
        return BusinessError("Nomor kamar sudah dipakai. Nomor kamar harus unik (B01).")
    if "pembayaran.id_sewa" in pesan or "UNIQUE constraint failed: pembayaran" in pesan:
        return BusinessError(
            "Sewa ini sudah memiliki pembayaran untuk periode tersebut (B14)."
        )
    if "FOREIGN KEY" in pesan:
        return BusinessError(
            "Data masih terhubung dengan data lain sehingga tidak bisa diproses (FK RESTRICT)."
        )
    return BusinessError(f"Data bertentangan dengan aturan database: {pesan}")


# ---------------------------------------------------------------------------
# Status otomatis
# ---------------------------------------------------------------------------
def refresh_statuses() -> None:
    """Selesaikan sewa yang sudah lewat dan sinkronkan status kamar.

    Sewa yang dibatalkan (soft-cancel) tidak dihitung sebagai penghuni kamar,
    sehingga kamar otomatis kembali berstatus 'Tersedia' tanpa menghapus baris.
    """
    hari_ini = today_iso()
    with db.connection() as conn:
        conn.execute(
            "UPDATE sewa SET status_sewa = 'Selesai' "
            "WHERE status_sewa = 'Aktif' AND dibatalkan = 0 AND tanggal_selesai < ?",
            (hari_ini,),
        )
        conn.execute(
            """
            UPDATE kamar
               SET status = CASE WHEN EXISTS (
                     SELECT 1 FROM sewa s
                      WHERE s.id_kamar = kamar.id_kamar
                        AND s.status_sewa = 'Aktif'
                        AND s.dibatalkan = 0
                        AND s.tanggal_mulai <= ? AND s.tanggal_selesai >= ?
                   ) THEN 'Ditempati' ELSE 'Tersedia' END
            """,
            (hari_ini, hari_ini),
        )


def bootstrap() -> None:
    """Siapkan database: skema, seed kamar, lalu seed simulasi bila kosong."""
    db.init_db()
    if db.get_meta("initialized") is None:
        seed_demo()
        db.set_meta("initialized", "1")
    else:
        # Streamlit Community Cloud menghapus penyimpanan lokal saat restart,
        # jadi pastikan data simulasi selalu tersedia agar aplikasi tidak kosong.
        pastikan_data_simulasi()
    refresh_statuses()


# ---------------------------------------------------------------------------
# Kamar
# ---------------------------------------------------------------------------
def create_kamar(nomor_kamar, tipe, harga_bulanan, fasilitas) -> str:
    _wajib_operasional("Menambah kamar")
    nomor = _validasi_nomor_kamar(_normalisasi_nomor(nomor_kamar))
    tipe = (tipe or "").strip()
    if tipe not in ROOM_TYPES:
        raise BusinessError("Tipe kamar tidak dikenal.")
    harga = _angka_positif(harga_bulanan, "Harga bulanan")
    fas = _teks_wajib(fasilitas, "Fasilitas", 250)
    try:
        with db.connection() as conn:
            _pastikan_unik_nomor(conn, nomor)
            new_id = db.next_id(conn, "kamar", "id_kamar", "K")
            conn.execute(
                "INSERT INTO kamar (id_kamar, nomor_kamar, tipe, harga_bulanan, fasilitas, status) "
                "VALUES (?, ?, ?, ?, ?, 'Tersedia')",
                (new_id, nomor, tipe, harga, fas),
            )
            db.log(conn, "Tambah", "Kamar", f"{new_id} · {nomor} ({tipe})")
    except sqlite3.IntegrityError as exc:
        raise _konversi_integrity_error(exc)
    refresh_statuses()
    return new_id


def update_kamar(id_kamar, nomor_kamar, tipe, harga_bulanan, fasilitas) -> None:
    _wajib_operasional("Mengubah kamar")
    nomor = _validasi_nomor_kamar(_normalisasi_nomor(nomor_kamar))
    tipe = (tipe or "").strip()
    if tipe not in ROOM_TYPES:
        raise BusinessError("Tipe kamar tidak dikenal.")
    harga = _angka_positif(harga_bulanan, "Harga bulanan")
    fas = _teks_wajib(fasilitas, "Fasilitas", 250)
    try:
        with db.connection() as conn:
            lama = _pastikan_ada(conn, "kamar", "id_kamar", id_kamar, "Kamar")
            _pastikan_unik_nomor(conn, nomor, kecuali=id_kamar)
            conn.execute(
                "UPDATE kamar SET nomor_kamar = ?, tipe = ?, harga_bulanan = ?, fasilitas = ? "
                "WHERE id_kamar = ?",
                (nomor, tipe, harga, fas, id_kamar),
            )
            db.log(conn, "Ubah", "Kamar", f"{id_kamar} · {lama['nomor_kamar']} → {nomor}")
    except sqlite3.IntegrityError as exc:
        raise _konversi_integrity_error(exc)
    refresh_statuses()


def delete_kamar(id_kamar) -> None:
    _wajib_operasional("Menghapus kamar")
    with db.connection() as conn:
        kamar = _pastikan_ada(conn, "kamar", "id_kamar", id_kamar, "Kamar")
        jumlah = conn.execute(
            "SELECT COUNT(*) FROM sewa WHERE id_kamar = ?", (id_kamar,)
        ).fetchone()[0]
        if jumlah:
            raise BusinessError(
                f"Kamar {kamar['nomor_kamar']} tidak bisa dihapus karena sudah memiliki "
                f"{jumlah} riwayat sewa. Hanya kamar tanpa riwayat sewa yang boleh dihapus (B10)."
            )
        conn.execute("DELETE FROM kamar WHERE id_kamar = ?", (id_kamar,))
        db.log(conn, "Hapus", "Kamar", f"{id_kamar} · {kamar['nomor_kamar']}")
    refresh_statuses()


# ---------------------------------------------------------------------------
# Penghuni
# ---------------------------------------------------------------------------
def create_penghuni(nama, telepon, telepon_ortu, alamat) -> str:
    _wajib_operasional("Menambah penghuni")
    nama = _teks_wajib(nama, "Nama penghuni", 80)
    telepon = _validasi_telepon(telepon, "Nomor telepon")
    telepon_ortu = _validasi_telepon(telepon_ortu, "Nomor telepon orang tua", wajib=False)
    alamat = (str(alamat) if alamat is not None else "").strip()
    if len(alamat) > 250:
        raise BusinessError("Alamat maksimal 250 karakter.")
    with db.connection() as conn:
        new_id = db.next_id(conn, "penghuni", "id_penghuni", "P")
        conn.execute(
            "INSERT INTO penghuni (id_penghuni, nama, telepon, telepon_ortu, alamat) "
            "VALUES (?, ?, ?, ?, ?)",
            (new_id, nama, telepon, telepon_ortu or None, alamat or None),
        )
        db.log(conn, "Tambah", "Penghuni", f"{new_id} · {nama}")
    return new_id


def update_penghuni(id_penghuni, nama, telepon, telepon_ortu, alamat) -> None:
    _wajib_operasional("Mengubah penghuni")
    nama = _teks_wajib(nama, "Nama penghuni", 80)
    telepon = _validasi_telepon(telepon, "Nomor telepon")
    telepon_ortu = _validasi_telepon(telepon_ortu, "Nomor telepon orang tua", wajib=False)
    alamat = (str(alamat) if alamat is not None else "").strip()
    if len(alamat) > 250:
        raise BusinessError("Alamat maksimal 250 karakter.")
    with db.connection() as conn:
        lama = _pastikan_ada(conn, "penghuni", "id_penghuni", id_penghuni, "Penghuni")
        conn.execute(
            "UPDATE penghuni SET nama = ?, telepon = ?, telepon_ortu = ?, alamat = ? "
            "WHERE id_penghuni = ?",
            (nama, telepon, telepon_ortu or None, alamat or None, id_penghuni),
        )
        db.log(conn, "Ubah", "Penghuni", f"{id_penghuni} · {lama['nama']} → {nama}")


def delete_penghuni(id_penghuni) -> None:
    _wajib_operasional("Menghapus penghuni")
    with db.connection() as conn:
        orang = _pastikan_ada(conn, "penghuni", "id_penghuni", id_penghuni, "Penghuni")
        jumlah = conn.execute(
            "SELECT COUNT(*) FROM sewa WHERE id_penghuni = ?", (id_penghuni,)
        ).fetchone()[0]
        if jumlah:
            raise BusinessError(
                f"Penghuni {orang['nama']} tidak bisa dihapus karena sudah memiliki "
                f"{jumlah} catatan sewa. Riwayatnya tetap dapat ditelusuri lewat filter (B10)."
            )
        conn.execute("DELETE FROM penghuni WHERE id_penghuni = ?", (id_penghuni,))
        db.log(conn, "Hapus", "Penghuni", f"{id_penghuni} · {orang['nama']}")


def delete_penghuni_aman(id_penghuni) -> None:
    """Hapus penghuni **hanya bila** tidak tertaut ke akun pengguna.

    Tabel `users` dapat berada di database terpisah (Postgres) sehingga tidak
    ada foreign key yang menjaga `users.penghuni_id`. Tanpa pemeriksaan ini,
    menghapus penghuni yang masih punya akun portal akan menyisakan
    `users.penghuni_id` yang menunjuk baris yang sudah tidak ada.
    """
    from . import users as _users

    _wajib_operasional("Menghapus penghuni")
    akun = _users.find_by_penghuni(id_penghuni)
    if akun is not None:
        raise BusinessError(
            f"Penghuni ini masih terhubung dengan akun {akun['username']}. "
            "Putuskan atau nonaktifkan akun tersebut lebih dulu."
        )
    delete_penghuni(id_penghuni)


# ---------------------------------------------------------------------------
# Sewa & jadwal
# ---------------------------------------------------------------------------
def check_room_conflict(id_kamar: str, tanggal_mulai, tanggal_selesai,
                        exclude_sewa: str | None = None) -> list[dict]:
    """Bentrok jika mulai_baru <= selesai_lama DAN selesai_baru >= mulai_lama."""
    start = parse_date(tanggal_mulai).isoformat()
    end = parse_date(tanggal_selesai).isoformat()
    return db.fetch_all(
        """
        SELECT s.*, p.nama
          FROM sewa s
          JOIN penghuni p ON p.id_penghuni = s.id_penghuni
         WHERE s.id_kamar = ?
           AND (? IS NULL OR s.id_sewa <> ?)
           AND ? <= s.tanggal_selesai
           AND ? >= s.tanggal_mulai
         ORDER BY s.tanggal_mulai
        """,
        (id_kamar, exclude_sewa, exclude_sewa, start, end),
    )


def create_sewa(id_penghuni, id_kamar, tanggal_mulai, tanggal_selesai, harga_bulanan,
                durasi: int | None = None) -> str:
    _wajib_operasional("Membuat sewa")
    start = parse_date(tanggal_mulai)
    end = parse_date(tanggal_selesai)
    if end <= start:
        raise BusinessError(
            "Tanggal selesai harus setelah tanggal mulai. Sewa ditolak (B06)."
        )
    harga = _angka_positif(harga_bulanan, "Harga sewa bulanan")
    durasi_final = int(durasi) if durasi else duration_months(start, end)
    if durasi_final <= 0:
        raise BusinessError("Durasi sewa harus lebih dari 0.")
    try:
        with db.connection() as conn:
            orang = _pastikan_ada(conn, "penghuni", "id_penghuni", id_penghuni, "Penghuni")
            kamar = _pastikan_ada(conn, "kamar", "id_kamar", id_kamar, "Kamar")

            bentrok = conn.execute(
                """
                SELECT s.id_sewa, s.tanggal_mulai, s.tanggal_selesai, p.nama
                  FROM sewa s JOIN penghuni p ON p.id_penghuni = s.id_penghuni
                 WHERE s.id_kamar = ?
                   AND ? <= s.tanggal_selesai
                   AND ? >= s.tanggal_mulai
                 ORDER BY s.tanggal_mulai
                """,
                (id_kamar, start.isoformat(), end.isoformat()),
            ).fetchall()
            if bentrok:
                detail = "; ".join(
                    f"{r['id_sewa']} ({r['nama']}, {r['tanggal_mulai']} s.d. {r['tanggal_selesai']})"
                    for r in bentrok
                )
                raise BusinessError(
                    f"Jadwal bertabrakan dengan sewa lain di kamar {kamar['nomor_kamar']}: "
                    f"{detail}. Pilih tanggal setelah {bentrok[-1]['tanggal_selesai']}."
                )

            new_id = db.next_id(conn, "sewa", "id_sewa", "S")
            status = "Aktif" if end >= date.today() else "Selesai"
            conn.execute(
                "INSERT INTO sewa (id_sewa, id_penghuni, id_kamar, tanggal_mulai, "
                "tanggal_selesai, durasi, harga_bulanan, status_sewa, "
                "dibuat_oleh, dibuat_pada) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (new_id, id_penghuni, id_kamar, start.isoformat(), end.isoformat(),
                 durasi_final, harga, status, _aktor(), _waktu_sekarang()),
            )
            db.log(
                conn, "Tambah", "Sewa",
                f"{new_id} · {orang['nama']} → {kamar['nomor_kamar']} "
                f"({start.isoformat()} s.d. {end.isoformat()})",
            )
    except sqlite3.IntegrityError as exc:
        raise _konversi_integrity_error(exc)
    refresh_statuses()
    return new_id


def update_sewa(id_sewa, tanggal_mulai, tanggal_selesai, harga_bulanan,
                durasi: int | None = None) -> None:
    _wajib_operasional("Mengubah sewa")
    start = parse_date(tanggal_mulai)
    end = parse_date(tanggal_selesai)
    if end <= start:
        raise BusinessError(
            "Tanggal selesai harus setelah tanggal mulai. Perubahan ditolak (B06)."
        )
    harga = _angka_positif(harga_bulanan, "Harga sewa bulanan")
    durasi_final = int(durasi) if durasi else duration_months(start, end)
    with db.connection() as conn:
        sewa = _pastikan_ada(conn, "sewa", "id_sewa", id_sewa, "Sewa")
        kamar = _pastikan_ada(conn, "kamar", "id_kamar", sewa["id_kamar"], "Kamar")

        jumlah_bayar = conn.execute(
            "SELECT COUNT(*) FROM pembayaran WHERE id_sewa = ?", (id_sewa,)
        ).fetchone()[0]
        if jumlah_bayar:
            if start.isoformat() != sewa["tanggal_mulai"]:
                raise BusinessError(
                    "Tanggal mulai tidak dapat diubah karena sewa sudah memiliki pembayaran."
                )
            if harga != sewa["harga_bulanan"]:
                raise BusinessError(
                    "Harga sewa tidak dapat diubah karena sudah ada pembayaran. "
                    "Harga tersalin saat sewa dibuat agar riwayat tidak berubah."
                )
            terakhir = conn.execute(
                "SELECT MAX(periode_tahun * 100 + periode_bulan) AS kode "
                "FROM pembayaran WHERE id_sewa = ?", (id_sewa,)
            ).fetchone()[0]
            if terakhir:
                tahun, bulan = divmod(int(terakhir), 100)
                akhir_bulan = date(tahun, bulan, calendar.monthrange(tahun, bulan)[1])
                if end < akhir_bulan:
                    raise BusinessError(
                        f"Tanggal selesai tidak boleh lebih awal dari periode yang sudah dibayar "
                        f"({period_label(bulan, tahun)})."
                    )

        bentrok = conn.execute(
            """
            SELECT s.id_sewa, s.tanggal_mulai, s.tanggal_selesai, p.nama
              FROM sewa s JOIN penghuni p ON p.id_penghuni = s.id_penghuni
             WHERE s.id_kamar = ? AND s.id_sewa <> ?
               AND ? <= s.tanggal_selesai
               AND ? >= s.tanggal_mulai
             ORDER BY s.tanggal_mulai
            """,
            (sewa["id_kamar"], id_sewa, start.isoformat(), end.isoformat()),
        ).fetchall()
        if bentrok:
            detail = "; ".join(
                f"{r['id_sewa']} ({r['nama']}, {r['tanggal_mulai']} s.d. {r['tanggal_selesai']})"
                for r in bentrok
            )
            raise BusinessError(
                f"Jadwal bertabrakan dengan sewa lain di kamar {kamar['nomor_kamar']}: {detail}."
            )

        status = "Aktif" if end >= date.today() else "Selesai"
        conn.execute(
            "UPDATE sewa SET tanggal_mulai = ?, tanggal_selesai = ?, durasi = ?, "
            "harga_bulanan = ?, status_sewa = ? WHERE id_sewa = ?",
            (start.isoformat(), end.isoformat(), durasi_final, harga, status, id_sewa),
        )
        db.log(
            conn, "Ubah", "Sewa",
            f"{id_sewa} · {start.isoformat()} s.d. {end.isoformat()} @ {_rp(harga)}",
        )
    refresh_statuses()


def end_sewa(id_sewa, tanggal_selesai=None) -> None:
    _wajib_operasional("Mengakhiri sewa")
    akhir = parse_date(tanggal_selesai) if tanggal_selesai else date.today()
    with db.connection() as conn:
        sewa = _pastikan_ada(conn, "sewa", "id_sewa", id_sewa, "Sewa")
        start = parse_date(sewa["tanggal_mulai"])
        if akhir < start:
            raise BusinessError("Tanggal berhenti sewa tidak boleh sebelum tanggal mulai.")
        if sewa["status_sewa"] == "Selesai":
            raise BusinessError("Sewa ini sudah berstatus Selesai.")
        terakhir = conn.execute(
            "SELECT MAX(periode_tahun * 100 + periode_bulan) AS kode "
            "FROM pembayaran WHERE id_sewa = ?", (id_sewa,)
        ).fetchone()[0]
        if terakhir:
            tahun, bulan = divmod(int(terakhir), 100)
            if (akhir.year, akhir.month) < (tahun, bulan):
                raise BusinessError(
                    f"Sewa sudah dibayar sampai {period_label(bulan, tahun)}. "
                    "Tanggal berhenti tidak boleh sebelum periode tersebut."
                )
        durasi = duration_months(start, akhir)
        conn.execute(
            "UPDATE sewa SET tanggal_selesai = ?, durasi = ?, status_sewa = 'Selesai' "
            "WHERE id_sewa = ?",
            (akhir.isoformat(), durasi, id_sewa),
        )
        db.log(
            conn, "Selesai", "Sewa",
            f"{id_sewa} diakhiri pada {akhir.isoformat()} (durasi {durasi} bulan)",
        )
    refresh_statuses()


def delete_sewa(id_sewa) -> None:
    _wajib_operasional("Menghapus sewa")
    with db.connection() as conn:
        sewa = _pastikan_ada(conn, "sewa", "id_sewa", id_sewa, "Sewa")
        jumlah = conn.execute(
            "SELECT COUNT(*) FROM pembayaran WHERE id_sewa = ?", (id_sewa,)
        ).fetchone()[0]
        if jumlah:
            raise BusinessError(
                f"Sewa {id_sewa} tidak bisa dihapus karena sudah memiliki {jumlah} "
                "pembayaran. Gunakan pembatalan transaksi (soft-cancel) agar jejak "
                "audit tetap tersimpan."
            )
        conn.execute("DELETE FROM sewa WHERE id_sewa = ?", (id_sewa,))
        db.log(conn, "Hapus", "Sewa", f"{id_sewa} · {sewa['tanggal_mulai']} s.d. {sewa['tanggal_selesai']}")
    refresh_statuses()


def cancel_sewa(id_sewa, alasan) -> dict:
    """Batalkan sewa TANPA menghapus barisnya (soft-cancel, U02 & U06).

    Yang disimpan saat pembatalan:
      - siapa yang membatalkan (`dibatalkan_oleh`)
      - kapan dibatalkan     (`dibatalkan_pada`)
      - mengapa dibatalkan   (`alasan_batal`, wajib diisi)

    Baris sewa tetap ada sehingga riwayat dan angka laporan dapat ditelusuri.
    Kamar otomatis kembali berstatus 'Tersedia' karena `refresh_statuses()`
    mengabaikan sewa yang `dibatalkan = 1`.
    """
    _wajib_operasional("Membatalkan sewa")
    alasan_teks = _teks_wajib(alasan, "Alasan pembatalan", 200)
    with db.connection() as conn:
        sewa = _pastikan_ada(conn, "sewa", "id_sewa", id_sewa, "Sewa")
        if sewa["dibatalkan"]:
            raise BusinessError(f"Sewa {id_sewa} sudah dibatalkan sebelumnya.")
        aktif_bayar = conn.execute(
            "SELECT COUNT(*) FROM pembayaran WHERE id_sewa = ? AND dibatalkan = 0",
            (id_sewa,),
        ).fetchone()[0]
        if aktif_bayar:
            raise BusinessError(
                f"Sewa {id_sewa} masih memiliki {aktif_bayar} pembayaran aktif. "
                "Batalkan pembayarannya lebih dulu agar jejak keuangannya konsisten."
            )
        conn.execute(
            "UPDATE sewa SET dibatalkan = 1, alasan_batal = ?, "
            "dibatalkan_oleh = ?, dibatalkan_pada = ? WHERE id_sewa = ?",
            (alasan_teks, _aktor(), _waktu_sekarang(), id_sewa),
        )
        db.log(
            conn, "Batal", "Sewa",
            f"{id_sewa} dibatalkan: {alasan_teks}",
        )
    refresh_statuses()
    kamar = db.fetch_one(
        """
        SELECT k.nomor_kamar, k.status FROM sewa s
          JOIN kamar k ON k.id_kamar = s.id_kamar WHERE s.id_sewa = ?
        """,
        (id_sewa,),
    ) or {}
    return {
        "id_sewa": id_sewa,
        "alasan": alasan_teks,
        "dibatalkan_oleh": _aktor(),
        "kamar": kamar.get("nomor_kamar"),
        "status_kamar": kamar.get("status"),
    }


# ---------------------------------------------------------------------------
# Pembayaran
# ---------------------------------------------------------------------------
def create_pembayaran(id_sewa, periode_bulan, periode_tahun, tanggal_bayar, nominal,
                      oleh_penghuni: bool = False) -> str:
    """Catat pembayaran sewa.

    `oleh_penghuni=True` dipakai portal Penghuni: hanya boleh untuk sewa
    miliknya sendiri. Admin boleh mencatat untuk sewa mana pun.
    """
    if oleh_penghuni:
        sewa_cek = db.get_sewa(id_sewa) or {}
        _wajib_penghuni_sendiri(sewa_cek.get("id_penghuni"), "Mencatat pembayaran")
    else:
        _wajib_operasional("Mencatat pembayaran")
    try:
        bulan = int(periode_bulan)
        tahun = int(periode_tahun)
    except (TypeError, ValueError):
        raise BusinessError("Periode pembayaran tidak valid.")
    if not 1 <= bulan <= 12:
        raise BusinessError("Bulan periode harus antara 1 sampai 12.")
    if not 2000 <= tahun <= 2100:
        raise BusinessError("Tahun periode tidak valid.")
    nominal_int = _angka_positif(nominal, "Nominal pembayaran")
    tanggal = parse_date(tanggal_bayar)
    hari_ini = date.today()
    if tanggal > hari_ini:
        raise BusinessError(
            f"Tanggal pembayaran ({tanggal.strftime('%d-%m-%Y')}) tidak boleh melebihi "
            f"tanggal input transaksi ({hari_ini.strftime('%d-%m-%Y')})."
        )

    try:
        with db.connection() as conn:
            sewa = _pastikan_ada(conn, "sewa", "id_sewa", id_sewa, "Sewa")
            if sewa["dibatalkan"]:
                raise BusinessError(
                    f"Sewa {id_sewa} sudah dibatalkan sehingga tidak dapat dibayar."
                )
            start = parse_date(sewa["tanggal_mulai"])
            end = parse_date(sewa["tanggal_selesai"])
            if not ((start.year, start.month) <= (tahun, bulan) <= (end.year, end.month)):
                raise BusinessError(
                    f"Periode {period_label(bulan, tahun)} berada di luar masa sewa "
                    f"({start.isoformat()} s.d. {end.isoformat()})."
                )
            if nominal_int != int(sewa["harga_bulanan"]):
                raise BusinessError(
                    f"Nominal pembayaran harus sama dengan harga sewa bulanan "
                    f"({_rp(sewa['harga_bulanan'])}). Nominal {_rp(nominal_int)} ditolak (B08)."
                )
            sudah = conn.execute(
                "SELECT id_pembayaran FROM pembayaran "
                "WHERE id_sewa = ? AND periode_bulan = ? AND periode_tahun = ? "
                "AND dibatalkan = 0",
                (id_sewa, bulan, tahun),
            ).fetchone()
            if sudah:
                raise BusinessError(
                    f"Sewa {id_sewa} sudah memiliki pembayaran untuk periode "
                    f"{period_label(bulan, tahun)} (B14). Satu periode hanya boleh dibayar sekali."
                )
            new_id = db.next_id(conn, "pembayaran", "id_pembayaran", "BY")
            conn.execute(
                "INSERT INTO pembayaran (id_pembayaran, id_sewa, periode_bulan, "
                "periode_tahun, tanggal_bayar, nominal, status_pembayaran, "
                "dibuat_oleh, dibuat_pada) "
                "VALUES (?, ?, ?, ?, ?, ?, 'Lunas', ?, ?)",
                (new_id, id_sewa, bulan, tahun, tanggal.isoformat(), nominal_int,
                 _aktor(), _waktu_sekarang()),
            )
            db.log(
                conn, "Bayar", "Pembayaran",
                f"{new_id} · {id_sewa} periode {month_label(bulan)} {tahun} "
                f"{_rp(nominal_int)}",
            )
    except sqlite3.IntegrityError as exc:
        raise _konversi_integrity_error(exc)
    return new_id


def cancel_pembayaran(id_pembayaran, alasan) -> dict:
    """Batalkan pembayaran TANPA menghapus barisnya (soft-cancel, U02 & U06).

    Menyimpan: pembuat transaksi asli (`dibuat_oleh`), pembatal
    (`dibatalkan_oleh`), waktu pembatalan (`dibatalkan_pada`), dan alasan
    wajib (`alasan_batal`). Nominal pembayaran yang dibatalkan otomatis
    dikeluarkan dari seluruh perhitungan pendapatan.
    """
    _wajib_operasional("Membatalkan pembayaran")
    alasan_teks = _teks_wajib(alasan, "Alasan pembatalan", 200)
    with db.connection() as conn:
        bayar = _pastikan_ada(conn, "pembayaran", "id_pembayaran", id_pembayaran, "Pembayaran")
        if bayar["dibatalkan"]:
            raise BusinessError(f"Pembayaran {id_pembayaran} sudah dibatalkan sebelumnya.")
        pembatal = _aktor()
        conn.execute(
            "UPDATE pembayaran SET dibatalkan = 1, alasan_batal = ?, "
            "dibatalkan_oleh = ?, dibatalkan_pada = ? WHERE id_pembayaran = ?",
            (alasan_teks, pembatal, _waktu_sekarang(), id_pembayaran),
        )
        db.log(
            conn, "Batal", "Pembayaran",
            f"{id_pembayaran} · {bayar['id_sewa']} periode "
            f"{month_label(bayar['periode_bulan'])} {bayar['periode_tahun']} "
            f"dibatalkan: {alasan_teks}",
        )
    return {
        "id_pembayaran": id_pembayaran,
        "alasan": alasan_teks,
        "dibuat_oleh": bayar.get("dibuat_oleh"),
        "dibatalkan_oleh": pembatal,
    }


# ---------------------------------------------------------------------------
# Tagihan, status pembayaran, dan ringkasan
# ---------------------------------------------------------------------------
def build_bills() -> list[dict]:
    """Bangun seluruh periode sewa beserta status pembayarannya.

    Sewa yang dibatalkan (soft-cancel) tidak menghasilkan tagihan apa pun,
    sehingga tidak muncul sebagai tunggakan palsu pada laporan.
    """
    hari_ini = date.today()
    pay_map = db.payments_map()
    hasil: list[dict] = []
    for sewa in db.list_sewa():
        if sewa.get("dibatalkan"):
            continue
        start = parse_date(sewa["tanggal_mulai"])
        end = parse_date(sewa["tanggal_selesai"])
        for tahun, bulan in month_range(start, end):
            jatuh_tempo = due_date_for_period(start, tahun, bulan)
            bayar = pay_map.get((sewa["id_sewa"], tahun, bulan))
            if bayar:
                status = "Lunas"
                hari_telat = 0
            elif hari_ini > jatuh_tempo:
                status = "Terlambat"
                hari_telat = (hari_ini - jatuh_tempo).days
            else:
                status = "Belum Dibayar"
                hari_telat = 0
            hasil.append(
                {
                    "id_sewa": sewa["id_sewa"],
                    "id_penghuni": sewa["id_penghuni"],
                    "id_kamar": sewa["id_kamar"],
                    "nama": sewa["nama"],
                    "telepon": sewa["telepon"],
                    "nomor_kamar": sewa["nomor_kamar"],
                    "tipe": sewa["tipe"],
                    "status_sewa": sewa["status_sewa"],
                    "bulan": bulan,
                    "tahun": tahun,
                    "periode": period_label(bulan, tahun),
                    "tanggal_mulai_sewa": sewa["tanggal_mulai"],
                    "tanggal_selesai_sewa": sewa["tanggal_selesai"],
                    "jatuh_tempo": jatuh_tempo.isoformat(),
                    "nominal": int(sewa["harga_bulanan"]),
                    "status": status,
                    "hari_telat": hari_telat,
                    "id_pembayaran": bayar["id_pembayaran"] if bayar else None,
                    "tanggal_bayar": bayar["tanggal_bayar"] if bayar else None,
                }
            )
    hasil.sort(key=lambda b: (b["tahun"], b["bulan"], b["id_sewa"]))
    return hasil


def unpaid_periods(id_sewa: str) -> list[dict]:
    return [
        b for b in build_bills()
        if b["id_sewa"] == id_sewa and b["status"] != "Lunas"
    ]


def bills_for_sewa(id_sewa: str) -> list[dict]:
    return [b for b in build_bills() if b["id_sewa"] == id_sewa]


def payment_progress(id_sewa: str) -> dict:
    bills = bills_for_sewa(id_sewa)
    total = len(bills)
    lunas = sum(1 for b in bills if b["status"] == "Lunas")
    return {
        "total": total,
        "lunas": lunas,
        "belum": total - lunas,
        "persen": (lunas / total * 100) if total else 0,
    }


def revenue_series(
    bulan_terakhir: int = 6, akhir_bulan: int | None = None, akhir_tahun: int | None = None
) -> list[dict]:
    hari_ini = date.today()
    tahun = akhir_tahun or hari_ini.year
    bulan = akhir_bulan or hari_ini.month
    kunci = []
    for _ in range(bulan_terakhir):
        kunci.append((tahun, bulan))
        bulan -= 1
        if bulan == 0:
            bulan = 12
            tahun -= 1
    kunci.reverse()

    pembayaran = db.list_pembayaran()
    peta: dict[tuple[int, int], int] = {}
    for p in pembayaran:
        if p["dibatalkan"]:
            continue
        tgl = parse_date(p["tanggal_bayar"])
        peta[(tgl.year, tgl.month)] = peta.get((tgl.year, tgl.month), 0) + int(p["nominal"])

    return [
        {
            "Bulan": f"{BULAN_SINGKAT[b - 1]} {str(t)[2:]}",
            "Pendapatan": peta.get((t, b), 0),
            "kunci": f"{t}-{b:02d}",
        }
        for t, b in kunci
    ]


def room_type_breakdown() -> list[dict]:
    kamar = db.list_kamar()
    hasil = []
    for tipe in ROOM_TYPES:
        subset = [k for k in kamar if k["tipe"] == tipe]
        hasil.append(
            {
                "Tipe": tipe,
                "Tersedia": sum(1 for k in subset if k["status"] == "Tersedia"),
                "Ditempati": sum(1 for k in subset if k["status"] == "Ditempati"),
                "Total": len(subset),
            }
        )
    return hasil


def _periode_sebelumnya(bulan: int, tahun: int) -> tuple[int, int]:
    """Periode pembanding SETARA: bulan penuh tepat sebelum periode terpilih.

    Aturan (U09): periode terpilih selalu dibandingkan dengan bulan penuh
    sebelumnya, mis. Desember 2026 vs November 2026, Januari 2027 vs
    Desember 2026. Karena periode terpilih juga dihitung sebagai bulan penuh,
    panjang kedua rentang selalu sama sehingga persentasenya adil.
    """
    if bulan == 1:
        return 12, tahun - 1
    return bulan - 1, tahun


def _rentang_bulan(bulan: int, tahun: int) -> tuple[date, date]:
    """Tanggal pertama dan terakhir pada sebuah periode bulan."""
    awal = date(tahun, bulan, 1)
    akhir = date(tahun, bulan, calendar.monthrange(tahun, bulan)[1])
    return awal, akhir


def _persen(naik: int | float, dasar: int | float) -> float | None:
    """Pertumbuhan relatif, aman dari pembagian nol.

    Mengembalikan None bila pembanding kosong/nol agar UI menampilkan
    "Belum ada data pembanding" alih-alih persentase yang mengarang.
    """
    if not dasar:
        return None
    return (naik - dasar) / dasar * 100


def rekap_bisnis(bulan: int | None = None, tahun: int | None = None) -> dict:
    """SATU sumber angka untuk dashboard DAN ekspor CSV (U11).

    Semua angka pada kartu KPI, grafik, tabel rincian, dan berkas CSV
    dihitung dari fungsi ini saja, sehingga nilainya dijamin identik.
    Transaksi yang dibatalkan (`dibatalkan = 1`) selalu dikecualikan dari
    pendapatan dan hitungan transaksi aktif.

    Istilah periode:
      - KPI PERIODE     : berubah mengikuti filter bulan/tahun.
      - KPI KONDISI KINI: menggambarkan keadaan hari ini, tidak terpengaruh
                          filter periode (okupansi & tagihan menunggak).
    """
    hari_ini = date.today()
    p_bulan = int(bulan or hari_ini.month)
    p_tahun = int(tahun or hari_ini.year)
    awal, akhir = _rentang_bulan(p_bulan, p_tahun)
    b_bulan, b_tahun = _periode_sebelumnya(p_bulan, p_tahun)
    b_awal, b_akhir = _rentang_bulan(b_bulan, b_tahun)

    kamar = db.list_kamar()
    penghuni = db.list_penghuni()
    sewa_semua = db.list_sewa()
    bayar_semua = db.list_pembayaran()

    # --- Populasi dasar -----------------------------------------------------
    sewa_aktif = [s for s in sewa_semua if s["status_sewa"] == "Aktif" and not s["dibatalkan"]]
    sewa_batal = [s for s in sewa_semua if s["dibatalkan"]]
    bayar_aktif = [p for p in bayar_semua if not p["dibatalkan"]]
    bayar_batal = [p for p in bayar_semua if p["dibatalkan"]]

    def _tanggal_bayar(p: dict) -> date:
        return parse_date(p["tanggal_bayar"])

    # --- KPI PERIODE (mengikuti filter) -------------------------------------
    pada_periode = [p for p in bayar_aktif if awal <= _tanggal_bayar(p) <= akhir]
    pada_pembanding = [p for p in bayar_aktif if b_awal <= _tanggal_bayar(p) <= b_akhir]
    pendapatan_periode = sum(int(p["nominal"]) for p in pada_periode)
    pendapatan_pembanding = sum(int(p["nominal"]) for p in pada_pembanding)

    sewa_baru_periode = [
        s for s in sewa_semua
        if not s["dibatalkan"] and awal <= parse_date(s["tanggal_mulai"]) <= akhir
    ]
    sewa_baru_pembanding = [
        s for s in sewa_semua
        if not s["dibatalkan"] and b_awal <= parse_date(s["tanggal_mulai"]) <= b_akhir
    ]

    # --- KPI KONDISI KINI (tidak terpengaruh filter) ------------------------
    total_kamar = len(kamar)
    ditempati = sum(1 for k in kamar if k["status"] == "Ditempati")
    tersedia = total_kamar - ditempati
    okupansi = (ditempati / total_kamar * 100) if total_kamar else 0.0

    bills = build_bills()
    tagihan_terlambat = [b for b in bills if b["status"] == "Terlambat"]
    tagihan_belum = [b for b in bills if b["status"] != "Lunas"]
    menunggu_verifikasi = 0
    try:
        from . import users as _users

        menunggu_verifikasi = _users.count_pending()
    except Exception:
        menunggu_verifikasi = 0

    # --- Daftar prioritas tindak lanjut (U10) -------------------------------
    prioritas: list[dict] = []
    for b in tagihan_terlambat:
        prioritas.append(
            {
                "Prioritas": "1 · Segera",
                "Jenis": "Tagihan terlambat",
                "Objek": f"{b['nomor_kamar']} · {b['nama']}",
                "Keterangan": f"Periode {b['periode']} · {b['hari_telat']} hari terlambat",
                "Nilai": int(b["nominal"]),
                "Urut": b["hari_telat"],
            }
        )
    for k in kamar:
        if k["status"] == "Tersedia":
            kosong_sejak = k.get("tanggal_kosong_sejak")
            hari = 0
            if kosong_sejak:
                try:
                    hari = (hari_ini - parse_date(kosong_sejak)).days
                except BusinessError:
                    hari = 0
            prioritas.append(
                {
                    "Prioritas": "2 · Perlu tindakan",
                    "Jenis": "Kamar kosong",
                    "Objek": f"{k['nomor_kamar']} · {k['tipe']}",
                    "Keterangan": (
                        f"Kosong {hari} hari" if hari else "Belum ada penyewa aktif"
                    ),
                    "Nilai": int(k["harga_bulanan"]),
                    "Urut": hari,
                }
            )
    prioritas.sort(key=lambda r: (r["Prioritas"], -r["Urut"], -r["Nilai"]))

    # --- Rincian per kamar (dipakai tabel & CSV) ----------------------------
    rincian_kamar: list[dict] = []
    for k in sorted(kamar, key=lambda r: r["nomor_kamar"]):
        pendapatan_kamar = sum(
            int(p["nominal"])
            for p in pada_periode
            if p["id_kamar"] == k["id_kamar"]
        )
        rincian_kamar.append(
            {
                "Kamar": k["nomor_kamar"],
                "Tipe": k["tipe"],
                "Status": k["status"],
                "Penghuni": k.get("penghuni_aktif") or "-",
                "Harga Bulanan": int(k["harga_bulanan"]),
                "Pendapatan Periode": pendapatan_kamar,
            }
        )

    # --- Deret 6 bulan untuk grafik 2D --------------------------------------
    deret = revenue_series(6, p_bulan, p_tahun)

    return {
        # periode
        "periode_bulan": p_bulan,
        "periode_tahun": p_tahun,
        "periode_label": period_label(p_bulan, p_tahun),
        "periode_awal": awal.isoformat(),
        "periode_akhir": akhir.isoformat(),
        "pembanding_bulan": b_bulan,
        "pembanding_tahun": b_tahun,
        "pembanding_label": period_label(b_bulan, b_tahun),
        "pembanding_awal": b_awal.isoformat(),
        "pembanding_akhir": b_akhir.isoformat(),
        # KPI periode
        "pendapatan_periode": pendapatan_periode,
        "pendapatan_pembanding": pendapatan_pembanding,
        "pertumbuhan_pendapatan": _persen(pendapatan_periode, pendapatan_pembanding),
        "transaksi_periode": len(pada_periode),
        "transaksi_pembanding": len(pada_pembanding),
        "sewa_baru_periode": len(sewa_baru_periode),
        "sewa_baru_pembanding": len(sewa_baru_pembanding),
        "pertumbuhan_sewa": _persen(len(sewa_baru_periode), len(sewa_baru_pembanding)),
        # KPI kondisi kini
        "total_kamar": total_kamar,
        "ditempati": ditempati,
        "tersedia": tersedia,
        "okupansi": okupansi,
        "tagihan_terlambat": len(tagihan_terlambat),
        "nominal_terlambat": sum(int(b["nominal"]) for b in tagihan_terlambat),
        "tagihan_belum": len(tagihan_belum),
        "nominal_belum": sum(int(b["nominal"]) for b in tagihan_belum),
        "menunggu_verifikasi": menunggu_verifikasi,
        # total
        "total_diterima": sum(int(p["nominal"]) for p in bayar_aktif),
        "sewa_aktif": len(sewa_aktif),
        "sewa_selesai": sum(1 for s in sewa_semua if s["status_sewa"] == "Selesai" and not s["dibatalkan"]),
        "total_penghuni": len(penghuni),
        "penghuni_aktif": sum(1 for p in penghuni if p["kamar_aktif"]),
        # pembatalan (jejak audit)
        "jumlah_batal_bayar": len(bayar_batal),
        "nominal_batal_bayar": sum(int(p["nominal"]) for p in bayar_batal),
        "jumlah_batal_sewa": len(sewa_batal),
        # daftar
        "prioritas": prioritas,
        "rincian_kamar": rincian_kamar,
        "revenue": deret,
        "breakdown": room_type_breakdown(),
        "jatuh_tempo": sorted(
            tagihan_belum,
            key=lambda b: (b["status"] != "Terlambat", b["jatuh_tempo"], b["id_sewa"]),
        ),
        "recent_payments": bayar_aktif[:6],
        "active_rentals": sewa_aktif,
        "logs": db.list_log(8),
        "is_demo": db.get_meta("demo_data") == "1",
        "dihitung_pada": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def rekap_csv_rows(rekap: dict) -> list[dict]:
    """Baris CSV yang dibangun DARI `rekap_bisnis()` yang sama (U11).

    Karena bersumber dari objek rekap yang sama dengan dashboard, angka pada
    berkas unduhan dijamin 100% sama dengan yang tampil di layar.
    """
    baris: list[dict] = [
        {"Bagian": "Periode", "Keterangan": "Periode analisis", "Nilai": rekap["periode_label"]},
        {"Bagian": "Periode", "Keterangan": "Periode pembanding", "Nilai": rekap["pembanding_label"]},
        {"Bagian": "KPI Periode", "Keterangan": "Pendapatan diterima (Rp)",
         "Nilai": rekap["pendapatan_periode"]},
        {"Bagian": "KPI Periode", "Keterangan": "Jumlah transaksi pembayaran",
         "Nilai": rekap["transaksi_periode"]},
        {"Bagian": "KPI Periode", "Keterangan": "Sewa baru aktif",
         "Nilai": rekap["sewa_baru_periode"]},
        {"Bagian": "Pembanding", "Keterangan": f"Pendapatan {rekap['pembanding_label']} (Rp)",
         "Nilai": rekap["pendapatan_pembanding"]},
        {"Bagian": "Pembanding", "Keterangan": f"Transaksi {rekap['pembanding_label']}",
         "Nilai": rekap["transaksi_pembanding"]},
        {"Bagian": "Pembanding", "Keterangan": f"Sewa baru {rekap['pembanding_label']}",
         "Nilai": rekap["sewa_baru_pembanding"]},
        {"Bagian": "KPI Kondisi Kini", "Keterangan": "Okupansi (%)",
         "Nilai": round(rekap["okupansi"], 2)},
        {"Bagian": "KPI Kondisi Kini", "Keterangan": "Kamar ditempati",
         "Nilai": rekap["ditempati"]},
        {"Bagian": "KPI Kondisi Kini", "Keterangan": "Kamar tersedia",
         "Nilai": rekap["tersedia"]},
        {"Bagian": "KPI Kondisi Kini", "Keterangan": "Tagihan terlambat (jumlah)",
         "Nilai": rekap["tagihan_terlambat"]},
        {"Bagian": "KPI Kondisi Kini", "Keterangan": "Tagihan terlambat (Rp)",
         "Nilai": rekap["nominal_terlambat"]},
        {"Bagian": "KPI Kondisi Kini", "Keterangan": "Akun menunggu verifikasi",
         "Nilai": rekap["menunggu_verifikasi"]},
        {"Bagian": "Pembatalan", "Keterangan": "Pembayaran dibatalkan (jumlah)",
         "Nilai": rekap["jumlah_batal_bayar"]},
        {"Bagian": "Pembatalan", "Keterangan": "Pembayaran dibatalkan (Rp)",
         "Nilai": rekap["nominal_batal_bayar"]},
        {"Bagian": "Pembatalan", "Keterangan": "Sewa dibatalkan (jumlah)",
         "Nilai": rekap["jumlah_batal_sewa"]},
    ]
    for r in rekap["rincian_kamar"]:
        baris.append(
            {
                "Bagian": "Rincian Kamar",
                "Keterangan": f"{r['Kamar']} · {r['Tipe']} · {r['Status']} · {r['Penghuni']}",
                "Nilai": r["Pendapatan Periode"],
            }
        )
    return baris


def dashboard_metrics(bulan: int | None = None, tahun: int | None = None) -> dict:
    """Kompatibilitas: seluruh angka kini berasal dari `rekap_bisnis()`."""
    rekap = rekap_bisnis(bulan, tahun)
    rekap.update(
        {
            "pending_registrations": [],
            "pending_akun": rekap["menunggu_verifikasi"],
            "tunggakan_count": rekap["tagihan_terlambat"],
            "tunggakan_nominal": rekap["nominal_terlambat"],
            "belum_bayar_count": rekap["tagihan_belum"],
            "belum_bayar_nominal": rekap["nominal_belum"],
            "nilai_kontrak": sum(
                int(s["harga_bulanan"]) * int(s["durasi"])
                for s in db.list_sewa()
                if not s["dibatalkan"]
            ),
            "progress": {
                s["id_sewa"]: payment_progress(s["id_sewa"]) for s in rekap["active_rentals"]
            },
        }
    )
    return rekap


def tenant_financials(id_penghuni: str) -> dict:
    sewa = [s for s in db.list_sewa() if s["id_penghuni"] == id_penghuni]
    pembayaran = [p for p in db.list_pembayaran() if p["id_penghuni"] == id_penghuni]
    aktif = [p for p in pembayaran if not p["dibatalkan"]]
    bills = [b for b in build_bills() if b["id_penghuni"] == id_penghuni]
    return {
        "jumlah_sewa": len(sewa),
        "total_kontrak": sum(int(s["harga_bulanan"]) * int(s["durasi"]) for s in sewa),
        "total_bayar": sum(int(p["nominal"]) for p in aktif),
        "tunggakan": sum(int(b["nominal"]) for b in bills if b["status"] == "Terlambat"),
        "belum_bayar": sum(int(b["nominal"]) for b in bills if b["status"] != "Lunas"),
        "sewa": sewa,
        "pembayaran": pembayaran,
        "tagihan": bills,
    }


def room_financials(id_kamar: str) -> dict:
    sewa = [s for s in db.list_sewa() if s["id_kamar"] == id_kamar]
    pembayaran = [p for p in db.list_pembayaran() if p["id_kamar"] == id_kamar]
    aktif = [p for p in pembayaran if not p["dibatalkan"]]
    bills = [b for b in build_bills() if b["id_kamar"] == id_kamar]
    return {
        "jumlah_sewa": len(sewa),
        "total_pendapatan": sum(int(p["nominal"]) for p in aktif),
        "tunggakan": sum(int(b["nominal"]) for b in bills if b["status"] == "Terlambat"),
        "sewa": sewa,
        "pembayaran": pembayaran,
        "tagihan": bills,
    }


def timeline_events() -> list[dict]:
    events: list[dict] = []
    for s in db.list_sewa():
        if s.get("dibatalkan"):
            # Pembatalan sewa tetap muncul sebagai peristiwa agar jejak audit
            # lengkap: siapa membatalkan, kapan, dan mengapa.
            events.append(
                {
                    "tanggal": (s.get("dibatalkan_pada") or s["tanggal_mulai"])[:10],
                    "jenis": "Sewa dibatalkan",
                    "keterangan": (
                        f"{s['id_sewa']} · {s['nama']} · kamar {s['nomor_kamar']} · "
                        f"oleh {s.get('dibatalkan_oleh') or 'sistem'}: {s.get('alasan_batal') or '-'}"
                    ),
                    "nominal": 0,
                    "id": s["id_sewa"],
                }
            )
            continue
        events.append(
            {
                "tanggal": s["tanggal_mulai"],
                "jenis": "Sewa mulai",
                "keterangan": f"{s['id_sewa']} · {s['nama']} menempati {s['nomor_kamar']}",
                "nominal": int(s["harga_bulanan"]),
                "id": s["id_sewa"],
            }
        )
        if s["status_sewa"] == "Selesai":
            events.append(
                {
                    "tanggal": s["tanggal_selesai"],
                    "jenis": "Sewa selesai",
                    "keterangan": f"{s['id_sewa']} · {s['nama']} · kamar {s['nomor_kamar']}",
                    "nominal": 0,
                    "id": s["id_sewa"],
                }
            )
    for p in db.list_pembayaran():
        if p["dibatalkan"]:
            events.append(
                {
                    "tanggal": (p.get("dibatalkan_pada") or p["tanggal_bayar"])[:10],
                    "jenis": "Pembayaran dibatalkan",
                    "keterangan": (
                        f"{p['id_pembayaran']} · {p['nama']} · {p['nomor_kamar']} · "
                        f"periode {month_label(p['periode_bulan'])} {p['periode_tahun']} · "
                        f"oleh {p.get('dibatalkan_oleh') or 'sistem'}: {p.get('alasan_batal') or '-'}"
                    ),
                    "nominal": 0,
                    "id": p["id_pembayaran"],
                }
            )
            continue
        events.append(
            {
                "tanggal": p["tanggal_bayar"],
                "jenis": "Pembayaran",
                "keterangan": (
                    f"{p['id_pembayaran']} · {p['nama']} · {p['nomor_kamar']} · "
                    f"periode {month_label(p['periode_bulan'])} {p['periode_tahun']}"
                ),
                "nominal": int(p["nominal"]),
                "id": p["id_pembayaran"],
            }
        )
    events.sort(key=lambda e: (e["tanggal"], e["id"]), reverse=True)
    return events


# ---------------------------------------------------------------------------
# Data contoh & reset
# ---------------------------------------------------------------------------
def _first_of_month(offset: int) -> date:
    hari_ini = date.today()
    return add_months(date(hari_ini.year, hari_ini.month, 1), offset)


def _pastikan_kamar_standar(conn: sqlite3.Connection) -> None:
    """Pastikan 25 kamar standar tersedia sebelum memuat data contoh."""
    ada = {row["nomor_kamar"] for row in conn.execute("SELECT nomor_kamar FROM kamar").fetchall()}
    standar = [
        ("Tipe A", "A", 5, 1_300_000, "AC, Wi-Fi, kamar mandi dalam"),
        ("Tipe B", "B", 10, 950_000, "AC, Wi-Fi, kamar mandi luar"),
        ("Tipe C", "C", 10, 700_000, "Kipas angin, Wi-Fi, kamar mandi luar"),
    ]
    for tipe, prefix, jumlah, harga, fasilitas in standar:
        for nomor_urut in range(1, jumlah + 1):
            nomor = f"{prefix}{nomor_urut:02d}"
            if nomor in ada:
                continue
            new_id = db.next_id(conn, "kamar", "id_kamar", "K")
            conn.execute(
                "INSERT INTO kamar (id_kamar, nomor_kamar, tipe, harga_bulanan, fasilitas, status) "
                "VALUES (?, ?, ?, ?, ?, 'Tersedia')",
                (new_id, nomor, tipe, harga, fasilitas),
            )


def seed_demo() -> None:
    """Muat simulasi data 100% fiktif untuk 3 periode (Okt-Des 2026).

    Dirancang agar dashboard Owner punya bahan uji yang lengkap:
      - kamar terisi & kamar kosong,
      - sewa aktif dan sewa selesai,
      - pembayaran aktif pada 3 periode (Okt, Nov, Des 2026),
      - 2 transaksi DIBATALKAN lengkap dengan alasan + jejak pembatalan,
      - tagihan terlambat & belum dibayar (prioritas tindak lanjut),
      - 1 akun penghuni menunggu verifikasi.

    Semua nama, nomor telepon, dan alamat adalah fiktif (bukan data pribadi).
    """
    _wajib_admin("Memuat data simulasi")
    hari_ini = date.today()

    # Simulasi dijangkar ke Okt-Des 2026 sesuai spesifikasi UAS.
    thn, bln_akhir = 2026, 12
    periode = [(thn, 10), (thn, 11), (thn, 12)]
    awal_sim = date(thn, 10, 1)

    with db.connection() as conn:
        conn.execute("DELETE FROM pembayaran")
        conn.execute("DELETE FROM sewa")
        conn.execute("DELETE FROM penghuni")
        conn.execute("DELETE FROM log_aktivitas")
        _pastikan_kamar_standar(conn)

        kamar_rows = conn.execute("SELECT * FROM kamar").fetchall()
        kamar = {row["nomor_kamar"]: dict(row) for row in kamar_rows}

        penghuni = [
            ("Salsabila Putri", "081200000001", "081300000001", "Jl. Melati No. 12, Bandung"),
            ("Nadia Rahma", "081200000002", "081300000002", "Jl. Kenanga No. 8, Bandung"),
            ("Intan Permata", "081200000003", "081300000003", "Jl. Anggrek No. 21, Cimahi"),
            ("Rani Anggraini", "081200000004", "081300000004", "Jl. Dahlia No. 5, Bandung"),
            ("Zahra Aulia", "081200000005", "081300000005", "Jl. Mawar No. 17, Bandung Barat"),
            ("Melati Ayu", "081200000006", "081300000006", "Jl. Cempaka No. 3, Bandung"),
            ("Kirana Dewi", "081200000007", "081300000007", "Jl. Flamboyan No. 9, Bandung"),
            ("Anindya Sari", "081200000008", "081300000008", "Jl. Teratai No. 2, Cimahi"),
        ]
        ids_penghuni = []
        for index, (nama, telepon, ortu, alamat) in enumerate(penghuni, start=1):
            pid = f"P{index:03d}"
            conn.execute(
                "INSERT INTO penghuni (id_penghuni, nama, telepon, telepon_ortu, alamat) "
                "VALUES (?, ?, ?, ?, ?)",
                (pid, nama, telepon, ortu, alamat),
            )
            ids_penghuni.append(pid)

        # (penghuni, kamar, mulai, durasi_bulan, periode_dibayar, periode_dilewati)
        # `periode_dibayar` berisi indeks 0..2 untuk Okt/Nov/Des 2026.
        # Sengaja dirancang menanjak agar tren Desember > November > Oktober
        # sehingga dashboard punya cerita bisnis yang jelas.
        rencana = [
            # Sewa jangka panjang, lunas penuh 3 periode.
            (ids_penghuni[0], "A01", date(2026, 8, 1), 12, {0, 1, 2}, set()),
            (ids_penghuni[1], "A02", date(2026, 7, 1), 12, {0, 1, 2}, set()),
            (ids_penghuni[2], "B01", date(2026, 9, 1), 12, {0, 1, 2}, set()),
            (ids_penghuni[3], "B03", date(2026, 10, 1), 12, {0, 1, 2}, set()),
            # Masuk November, lunas Nov & Des -> sewa baru November.
            (ids_penghuni[4], "C01", date(2026, 11, 1), 12, {1, 2}, set()),
            # Menunggak: Oktober sengaja dilewati -> tagihan TERLAMBAT.
            (ids_penghuni[5], "C02", date(2026, 8, 1), 12, {1, 2}, {0}),
            # Masuk Desember, lunas Des -> sewa baru Desember (KPI periode naik).
            (ids_penghuni[6], "B05", date(2026, 12, 1), 12, {2}, set()),
            # Masuk November (Tipe A), lunas Nov & Des.
            (ids_penghuni[7], "A03", date(2026, 11, 1), 12, {1, 2}, set()),
            # Sewa pendek yang sudah selesai sebelum periode analisis.
            (ids_penghuni[3], "C05", date(2026, 4, 1), 3, set(), set()),
        ]

        counter_bayar = 0
        for index, (pid, nomor, start, durasi, dibayar, dilewati) in enumerate(rencana, start=1):
            end = rental_end_date(start, durasi)
            status = "Aktif" if end >= hari_ini else "Selesai"
            sid = f"S{index:03d}"
            kamar_ini = kamar[nomor]
            conn.execute(
                "INSERT INTO sewa (id_sewa, id_penghuni, id_kamar, tanggal_mulai, "
                "tanggal_selesai, durasi, harga_bulanan, status_sewa, "
                "dibuat_oleh, dibuat_pada) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (sid, pid, kamar_ini["id_kamar"], start.isoformat(), end.isoformat(),
                 durasi, int(kamar_ini["harga_bulanan"]), status,
                 "admin.aurel", f"{start.isoformat()} 09:15:00"),
            )
            for idx, (tahun, bulan) in enumerate(periode):
                if idx in dilewati or idx not in dibayar:
                    continue
                counter_bayar += 1
                byid = f"BY{counter_bayar:03d}"
                # Dibayar pada tanggal 5 setiap periode (sebelum jatuh tempo 10).
                conn.execute(
                    "INSERT INTO pembayaran (id_pembayaran, id_sewa, periode_bulan, "
                    "periode_tahun, tanggal_bayar, nominal, status_pembayaran, "
                    "dibuat_oleh, dibuat_pada) "
                    "VALUES (?, ?, ?, ?, ?, ?, 'Lunas', ?, ?)",
                    (byid, sid, bulan, tahun, date(tahun, bulan, 5).isoformat(),
                     int(kamar_ini["harga_bulanan"]), "admin.aurel",
                     f"{date(tahun, bulan, 5).isoformat()} 10:30:00"),
                )

        # --- Dua transaksi DIBATALKAN (soft-cancel) dengan jejak lengkap -----
        # 1) Pembayaran salah input nominal untuk sewa S003 periode Des 2026.
        conn.execute(
            "INSERT INTO pembayaran (id_pembayaran, id_sewa, periode_bulan, "
            "periode_tahun, tanggal_bayar, nominal, status_pembayaran, "
            "dibuat_oleh, dibuat_pada, dibatalkan, alasan_batal, "
            "dibatalkan_oleh, dibatalkan_pada) "
            "VALUES ('BY900', 'S003', 12, 2026, '2026-12-03', ?, 'Lunas', "
            "'admin.alya', '2026-12-03 11:20:00', 1, "
            "'Salah input nominal: tertulis harga Tipe A untuk kamar Tipe B. "
            "Dibatalkan lalu dicatat ulang.', 'admin.aurel', '2026-12-03 13:05:00')",
            (int(kamar["B01"]["harga_bulanan"]),),
        )
        # 2) Sewa baru yang dibatalkan karena penyewa membatalkan sepihak
        #    sebelum menempati kamar B07 -> kamar otomatis kembali Tersedia.
        conn.execute(
            "INSERT INTO sewa (id_sewa, id_penghuni, id_kamar, tanggal_mulai, "
            "tanggal_selesai, durasi, harga_bulanan, status_sewa, "
            "dibuat_oleh, dibuat_pada, dibatalkan, alasan_batal, "
            "dibatalkan_oleh, dibatalkan_pada) "
            "VALUES ('S900', ?, ?, '2026-11-01', '2027-10-31', 12, ?, 'Aktif', "
            "'admin.aurel', '2026-10-20 14:00:00', 1, "
            "'Calon penyewa membatalkan kontrak sebelum menempati kamar. "
            "Kamar dikembalikan ke status Tersedia.', 'admin.alya', '2026-10-25 08:40:00')",
            (ids_penghuni[7], kamar["B07"]["id_kamar"], int(kamar["B07"]["harga_bulanan"])),
        )

        db.log(
            conn, "Sistem", "Data simulasi",
            f"Simulasi {period_label(10, thn)} - {period_label(bln_akhir, thn)} dimuat "
            f"({len(rencana)} sewa, {counter_bayar} pembayaran aktif, 2 pembatalan)",
        )

    # --- Akun penghuni menunggu verifikasi (bahan uji Admin) -----------------
    # WAJIB di luar blok `db.connection()`: modul `users` membuka koneksi
    # sendiri ke berkas SQLite yang sama, sehingga menulis di dalam transaksi
    # yang belum commit akan memicu "database is locked".
    try:
        from . import auth as _auth

        if _auth.users.find_by_username("calon.penghuni") is None:
            _sandi_calon = _auth._kunci_password("CALON_PENGHUNI")
            if _sandi_calon:
                _auth.users.insert_user(
                    "calon.penghuni",
                    _auth.hash_password(_sandi_calon),
                    _auth.ROLE_PENGHUNI,
                    penghuni_id=None,
                    nama="Calon Penghuni Baru",
                    telepon="081200000099",
                    status_akun=_auth.STATUS_MENUNGGU,
                )
    except Exception as exc:  # tabel users bisa berada di DB terpisah
        # Catatan: `db.log()` butuh koneksi, dan pada titik ini koneksi utama
        # sudah ditutup. Kegagalan akun pelengkap tidak boleh menggagalkan seed,
        # jadi cukup dicatat ke stderr tanpa menyentuh database.
        print(f"[seed_demo] Akun calon penghuni dilewati: {type(exc).__name__}: {exc}")

    refresh_statuses()
    db.set_meta("demo_data", "1")
    db.set_meta("simulasi_periode", f"{awal_sim.isoformat()}..{date(thn, 12, 31).isoformat()}")
    try:
        from . import auth

        auth.seed_demo_users()
    except Exception:
        # Akun demo bersifat pelengkap; kegagalan seed tidak boleh membatalkan data.
        pass


def pastikan_data_simulasi() -> bool:
    """Seed otomatis saat database kosong (mis. Streamlit Cloud ephemeral).

    Streamlit Community Cloud menghapus penyimpanan lokal setiap aplikasi
    di-restart. Agar aplikasi tidak pernah tampil kosong, data simulasi
    dimuat otomatis bila tabel inti belum berisi data.

    Return True bila seed dijalankan.
    """
    try:
        if db.get_meta("simulasi_otomatis") == "1":
            return False
        if not db.data_kosong():
            db.set_meta("simulasi_otomatis", "1")
            return False
        seed_demo()
        db.set_meta("simulasi_otomatis", "1")
        return True
    except Exception:
        return False


def reset_transactions() -> None:
    """Hapus sewa & pembayaran, pertahankan kamar dan penghuni."""
    _wajib_admin("Menghapus seluruh transaksi")
    with db.connection() as conn:
        conn.execute("DELETE FROM pembayaran")
        conn.execute("DELETE FROM sewa")
        db.log(conn, "Sistem", "Reset", "Seluruh data sewa dan pembayaran dihapus")
    refresh_statuses()
    db.set_meta("demo_data", "0")


def reset_all() -> None:
    """Kosongkan semua data lalu buat ulang 25 kamar."""
    _wajib_admin("Reset total database")
    with db.connection() as conn:
        conn.execute("DELETE FROM pembayaran")
        conn.execute("DELETE FROM sewa")
        conn.execute("DELETE FROM penghuni")
        conn.execute("DELETE FROM kamar")
        conn.execute("DELETE FROM log_aktivitas")
        db._seed_rooms(conn)
        db.log(conn, "Sistem", "Reset", "Database direset ke 25 kamar kosong")
    refresh_statuses()
    db.set_meta("demo_data", "0")


def clear_tenants() -> None:
    """Hapus penghuni yang belum punya riwayat sewa (dipakai untuk bersih-bersih)."""
    _wajib_admin("Membersihkan penghuni tanpa riwayat")
    with db.connection() as conn:
        conn.execute(
            "DELETE FROM penghuni WHERE id_penghuni NOT IN (SELECT id_penghuni FROM sewa)"
        )
        db.log(conn, "Sistem", "Reset", "Penghuni tanpa riwayat sewa dibersihkan")
