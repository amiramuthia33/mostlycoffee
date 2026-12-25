import sys
import os
import hmac
import json
import re
import sqlite3
import urllib.parse
from datetime import datetime, date, timedelta, timezone, time as waktu
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from typing import Dict, Any, List

# Direktori dasar tempat server.py berada
BASE_DIR = Path(__file__).resolve().parent
# Folder khusus file web (index.html dll). Hanya folder ini yang disajikan ke browser,
# jadi reservations.db, reservations.json, dan file .py tidak bisa didownload lewat URL
PUBLIC_DIR = BASE_DIR / "public"
DB_FILE = BASE_DIR / "reservations.db"
OLD_JSON_FILE = BASE_DIR / "reservations.json"  # hanya untuk migrasi sekali jalan

# PENGATURAN 
# WIB itu UTC+7 dan tidak ada daylight saving, jadi tidak perlu library tambahan
ZONA_WIB = timezone(timedelta(hours=7))
JAM_BUKA = waktu(8, 0)
JAM_TUTUP = waktu(22, 0)

MAKS_PAX = 20               # maksimal orang per satu reservasi
KAPASITAS_PER_SLOT = 40     # total orang maksimal di tanggal + jam yang sama
MAKS_PANJANG_NOTES = 300
MAKS_ITEM_MENU = 30
MAKS_PANJANG_ITEM = 100
MAKS_UKURAN_BODY = 100_000  # 100 KB

METODE_BAYAR = "QRIS"
UANG_MUKA = 50000
CATATAN_TELAT = "keterlambatan maksimal 10-15 menit"

# Token admin diambil dari environment variable, contoh menjalankan:
# ADMIN_TOKEN=rahasia123 python server.py
# Kalau tidak diatur, endpoint /api/reservations dinonaktifkan
ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "")


def normalisasi_wa(nomor: str) -> str:
    """Menyamakan format nomor (08xxx, +628xxx, 628xxx) supaya cek dobel akurat."""
    digit = re.sub(r"[\s+-]", "", str(nomor))
    if digit.startswith("08"):
        digit = "62" + digit[1:]
    return digit


# Database RESERVASI 
class ReservationManager:
    
    def __init__(self, db_path: Path = DB_FILE, json_path: Path = OLD_JSON_FILE):
        self.db_path = db_path
        self._create_tables()
        self._migrate_from_json(json_path)
        self._create_unique_index()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _create_tables(self) -> None:
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS reservations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    whatsapp TEXT NOT NULL,
                    date TEXT NOT NULL,
                    time TEXT NOT NULL,
                    pax INTEGER NOT NULL,
                    notes TEXT NOT NULL DEFAULT '',
                    payment_method TEXT NOT NULL,
                    deposit_amount INTEGER NOT NULL,
                    late_note TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS reservation_items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    reservation_id INTEGER NOT NULL
                        REFERENCES reservations(id) ON DELETE CASCADE,
                    item_text TEXT NOT NULL
                )
            """)

    def _create_unique_index(self) -> None:
        # Pakai CREATE UNIQUE INDEX (bukan UNIQUE di CREATE TABLE) karena CREATE TABLE IF NOT EXISTS
        # tidak mengubah tabel yang sudah ada, jadi database lama tetap kena aturan ini.
        # Dibuat setelah migrasi JSON supaya data lama tidak bikin error saat dimasukkan
        try:
            with self._connect() as conn:
                conn.execute(
                    "CREATE UNIQUE INDEX IF NOT EXISTS idx_reservasi_unik "
                    "ON reservations (whatsapp, date, time)"
                )
        except sqlite3.IntegrityError:
            print("Peringatan: di database ada reservasi dobel (WA + tanggal + jam sama), "
                  "UNIQUE index belum bisa dibuat. Rapikan datanya dulu.")

    def _insert(self, conn: sqlite3.Connection, record: Dict[str, Any]) -> None:
        cur = conn.execute(
            """INSERT INTO reservations
               (name, whatsapp, date, time, pax, notes, payment_method,
                deposit_amount, late_note, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (record["name"], record["whatsapp"], record["date"], record["time"],
             record["pax"], record["notes"], record["payment_method"],
             record["deposit_amount"], record["late_note"], record["created_at"]),
        )
        # menu_items dari request sudah divalidasi jadi list di validate_reservation,
        # pengecekan di sini buat jaga-jaga untuk data lama dari JSON
        items = record["menu_items"] if isinstance(record["menu_items"], list) else []
        for item in items:
            conn.execute(
                "INSERT INTO reservation_items (reservation_id, item_text) VALUES (?, ?)",
                (cur.lastrowid, str(item)),
            )

    def _migrate_from_json(self, json_path: Path) -> None:
        """Memindahkan data lama dari reservations.json, hanya jika tabel masih kosong."""
        if not json_path.exists():
            return
        with self._connect() as conn:
            total = conn.execute("SELECT COUNT(*) FROM reservations").fetchone()[0]
            if total > 0:
                return
            try:
                with open(json_path, "r", encoding="utf-8") as f:
                    old_data = json.load(f)
            except Exception:
                return
            for r in old_data:
                self._insert(conn, {
                    "name": r.get("name", ""),
                    "whatsapp": r.get("whatsapp", ""),
                    "date": r.get("date", ""),
                    "time": r.get("time", ""),
                    "pax": int(r.get("pax", 1)),
                    "notes": r.get("notes", ""),
                    "payment_method": r.get("payment_method", METODE_BAYAR),
                    "deposit_amount": int(r.get("deposit_amount", UANG_MUKA)),
                    "late_note": r.get("late_note", CATATAN_TELAT),
                    "created_at": r.get("created_at", datetime.now().isoformat()),
                    "menu_items": r.get("menu_items", []),
                })

    def _load_all(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM reservations ORDER BY id").fetchall()
            result = []
            for row in rows:
                record = dict(row)
                items = conn.execute(
                    "SELECT item_text FROM reservation_items WHERE reservation_id = ? ORDER BY id",
                    (row["id"],),
                ).fetchall()
                record["menu_items"] = [i["item_text"] for i in items]
                result.append(record)
            return result

    def _ambil_slot(self, tanggal: str, jam: str) -> List[sqlite3.Row]:
        """Mengambil semua reservasi (WA dan pax) di tanggal + jam yang sama."""
        with self._connect() as conn:
            return conn.execute(
                "SELECT whatsapp, pax FROM reservations WHERE date = ? AND time = ?",
                (tanggal, jam),
            ).fetchall()

    def validate_reservation(self, data: Dict[str, Any]) -> List[str]:
        """
        Validasi data pemesanan:
        - Nama (min. 2 huruf)
        - WhatsApp (10 - 15 digit angka, awalan 08 atau 628)
        - Tanggal (tidak boleh tanggal masa lalu, zona waktu WIB)
        - Jam kedatangan (format HH:MM, 08:00 - 22:00, tidak boleh jam yang sudah lewat)
        - Jumlah pax (1 - 20 orang)
        - Catatan dan daftar menu (tipe dan panjang dibatasi)
        - Kuota per slot dan reservasi dobel
        """
        errors = []
        sekarang = datetime.now(ZONA_WIB)

        # 1. Nama Pemesan
        name = str(data.get("name", "")).strip()
        if not name:
            errors.append("Nama pemesan wajib diisi.")
        elif not re.match(r"^[a-zA-Z\u00C0-\u024F\s'.,-]+$", name):
            errors.append("Nama hanya boleh berisi huruf (tidak boleh angka atau simbol).")
        elif len(re.findall(r"[a-zA-Z\u00C0-\u024F]", name)) < 2:
            errors.append("Nama pemesan minimal harus terdiri dari 2 huruf.")

        # 2. WhatsApp
        whatsapp = str(data.get("whatsapp", "")).strip()
        clean_input = re.sub(r"[\s-]", "", whatsapp)
        wa_valid = False
        if not clean_input:
            errors.append("Nomor WhatsApp / HP wajib diisi.")
        elif not re.match(r"^\+?\d+$", clean_input):
            errors.append("Nomor HP hanya boleh berisi angka (boleh diawali +62 atau 08).")
        else:
            digits = clean_input.lstrip("+")
            if not re.match(r"^(08|628)", digits):
                errors.append("Format nomor HP tidak valid. Gunakan awalan 08 atau 628.")
            elif len(digits) < 10 or len(digits) > 15:
                errors.append("Nomor HP harus terdiri dari 10 hingga 15 digit angka.")
            else:
                wa_valid = True

        # 3. Tanggal (Pencegahan tanggal lampau)
        # "Hari ini" dihitung pakai zona waktu WIB, bukan zona waktu server
        date_str = str(data.get("date", "")).strip()
        tanggal = None
        if not date_str:
            errors.append("Tanggal reservasi wajib diisi.")
        else:
            try:
                res_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                if res_date < sekarang.date():
                    errors.append("Tanggal reservasi tidak boleh di masa lalu.")
                else:
                    tanggal = res_date
            except ValueError:
                errors.append("Format tanggal tidak valid (YYYY-MM-DD).")

        # 4. Jam Kedatangan
        # Cek format HH:MM, harus di dalam jam buka, dan kalau tanggalnya hari ini
        # jamnya tidak boleh yang sudah lewat
        time_str = str(data.get("time", "")).strip()
        jam = None
        if not time_str:
            errors.append("Jam kedatangan wajib dipilih.")
        elif not re.match(r"^([01]\d|2[0-3]):[0-5]\d$", time_str):
            errors.append("Format jam tidak valid (HH:MM).")
        else:
            jam_dipilih = datetime.strptime(time_str, "%H:%M").time()
            if not (JAM_BUKA <= jam_dipilih <= JAM_TUTUP):
                errors.append("Jam kedatangan harus di antara 08:00 sampai 22:00 WIB.")
            elif tanggal == sekarang.date() and jam_dipilih <= sekarang.time():
                errors.append("Jam kedatangan sudah lewat, pilih jam yang masih ke depan.")
            else:
                jam = time_str

        # 5. Jumlah Pax
        pax = None
        try:
            pax_input = int(data.get("pax", 0))
            if pax_input < 1 or pax_input > MAKS_PAX:
                errors.append(f"Jumlah pax harus antara 1 sampai {MAKS_PAX} orang.")
            else:
                pax = pax_input
        except (ValueError, TypeError):
            errors.append("Jumlah pax harus berupa angka valid.")

        # 6. Catatan (notes)
        notes = data.get("notes", "")
        if notes is None:
            notes = ""
        if len(str(notes).strip()) > MAKS_PANJANG_NOTES:
            errors.append(f"Catatan maksimal {MAKS_PANJANG_NOTES} karakter.")

        # 7. Daftar menu (menu_items): harus list berisi string, jumlah dan panjangnya dibatasi
        menu_items = data.get("menu_items", [])
        if menu_items is None:
            menu_items = []
        if not isinstance(menu_items, list):
            errors.append("Daftar menu harus berupa list.")
        elif len(menu_items) > MAKS_ITEM_MENU:
            errors.append(f"Menu yang dipesan maksimal {MAKS_ITEM_MENU} item.")
        elif any(not isinstance(i, str) or len(i) > MAKS_PANJANG_ITEM for i in menu_items):
            errors.append(f"Setiap item menu harus berupa teks maksimal {MAKS_PANJANG_ITEM} karakter.")

        # 8. Cek reservasi dobel dan kuota slot (tanggal + jam yang sama)
        # Cek ini baru jalan kalau tanggal, jam, dan pax sudah valid
        if tanggal and jam and pax:
            reservasi_slot = self._ambil_slot(tanggal.isoformat(), jam)
            dobel = wa_valid and any(
                normalisasi_wa(r["whatsapp"]) == normalisasi_wa(whatsapp)
                for r in reservasi_slot
            )
            if dobel:
                errors.append("Reservasi dengan nomor ini di tanggal dan jam yang sama sudah ada.")
            else:
                terpakai = sum(r["pax"] for r in reservasi_slot)
                if terpakai + pax > KAPASITAS_PER_SLOT:
                    sisa = max(KAPASITAS_PER_SLOT - terpakai, 0)
                    errors.append(
                        f"Kuota jam {jam} pada {tanggal.isoformat()} tidak cukup, sisa {sisa} orang."
                    )

        return errors

    def create_reservation(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Menyimpan data reservasi baru yang valid."""
        # Tanggal disimpan dalam format baku YYYY-MM-DD supaya cek dobel dan kuota konsisten
        tanggal = datetime.strptime(str(data.get("date")).strip(), "%Y-%m-%d").date().isoformat()
        record = {
            "name": str(data.get("name", "")).strip(),
            "whatsapp": str(data.get("whatsapp", "")).strip(),
            "date": tanggal,
            "time": str(data.get("time")).strip(),
            "pax": int(data.get("pax", 1)),
            "notes": str(data.get("notes") or "").strip(),
            "menu_items": data.get("menu_items") or [],
            "payment_method": METODE_BAYAR,
            "deposit_amount": UANG_MUKA,  # uang muka
            "late_note": CATATAN_TELAT,
            "created_at": datetime.now().isoformat()
        }

        # Kalau tetap ada dobel yang lolos (misal dua request masuk bersamaan),
        # UNIQUE index akan melempar sqlite3.IntegrityError, ditangani di do_POST
        with self._connect() as conn:
            self._insert(conn, record)
        return record


# Inisialisasi pengelola reservasi
res_manager = ReservationManager()


# REQUEST HANDLER HTTP & REST API 
class MostlyCoffeeRequestHandler(SimpleHTTPRequestHandler):
    """Handler kustom untuk melayani berkas HTML dan endpoint API JSON."""

    def __init__(self, *args, **kwargs):
        # Hanya folder public/ yang disajikan, file database dan kode tidak ikut
        super().__init__(*args, directory=str(PUBLIC_DIR), **kwargs)

    def _send_json(self, status_code: int, data: dict):
        response_bytes = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response_bytes)))
        # Header CORS (Allow-Origin "*") dihapus. Website dan API ada di satu server,
        # jadi tidak perlu, dan situs lain tidak bisa baca response API ini lewat browser
        self.end_headers()
        self.wfile.write(response_bytes)

    def _cek_admin(self) -> bool:
        """Mengecek token admin di header Authorization: Bearer <token>."""
        if not ADMIN_TOKEN:
            self._send_json(403, {
                "success": False,
                "error": "Endpoint ini dinonaktifkan karena ADMIN_TOKEN belum diatur."
            })
            return False

        auth = self.headers.get("Authorization", "")
        token = auth[7:] if auth.startswith("Bearer ") else ""
        # compare_digest dipakai supaya perbandingan token aman dari timing attack
        if not hmac.compare_digest(token.encode("utf-8"), ADMIN_TOKEN.encode("utf-8")):
            self._send_json(401, {"success": False, "error": "Token admin salah atau tidak ada."})
            return False
        return True

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/status":
            self._send_json(200, {
                "cafe": "Mostly Coffee and Kitchen",
                "address": "Jl. Tauqfiqurrahman No.57A, Beji Timur, Kecamatan Beji, Kota Depok, Jawa Barat 16422",
                "hours": "08:00 - 22:00 WIB",
                "status": "online"
            })
            return

        # Data nama dan nomor WA pelanggan, hanya bisa dilihat kalau token admin benar
        if path == "/api/reservations":
            if not self._cek_admin():
                return
            self._send_json(200, {
                "success": True,
                "reservations": res_manager._load_all()
            })
            return

        super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        # Content-Length dicek dulu: harus angka, tidak negatif, dan tidak melebihi batas ukuran
        try:
            content_length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            self._send_json(400, {"success": False, "error": "Content-Length harus berupa angka."})
            return
        if content_length < 0:
            self._send_json(400, {"success": False, "error": "Content-Length tidak valid."})
            return
        if content_length > MAKS_UKURAN_BODY:
            self._send_json(413, {"success": False, "error": "Ukuran data terlalu besar."})
            return

        body_data = {}
        if content_length > 0:
            try:
                body_bytes = self.rfile.read(content_length)
                body_data = json.loads(body_bytes.decode("utf-8"))
            except Exception as e:
                self._send_json(400, {"success": False, "error": f"Format JSON tidak valid: {str(e)}"})
                return

        # JSON yang valid tapi bukan object (misal list atau angka) tidak bisa diproses
        if not isinstance(body_data, dict):
            self._send_json(400, {"success": False, "error": "Data harus berupa object JSON."})
            return

        if path == "/api/reserve":
            # validate_reservation sudah mengecek reservasi dobel dan kuota slot,
            # jadi klik submit dua kali atau retry jaringan tidak bikin data masuk dua kali
            errors = res_manager.validate_reservation(body_data)
            if errors:
                self._send_json(400, {"success": False, "errors": errors})
                return

            try:
                saved = res_manager.create_reservation(body_data)
            except sqlite3.IntegrityError:
                self._send_json(409, {
                    "success": False,
                    "errors": ["Reservasi dengan nomor ini di tanggal dan jam yang sama sudah ada."]
                })
                return
            self._send_json(201, {"success": True, "reservation": saved})
            return

        self._send_json(404, {"success": False, "error": "Endpoint tidak ditemukan"})


def run_server(port: int = 8000):
    """Menjalankan server web lokal."""
    PUBLIC_DIR.mkdir(exist_ok=True)

    server_address = ("", port)
    try:
        httpd = HTTPServer(server_address, MostlyCoffeeRequestHandler)
    except OSError:
        port = 8080
        server_address = ("", port)
        httpd = HTTPServer(server_address, MostlyCoffeeRequestHandler)

    print("=" * 65)
    print(" ☕  MOSTLY COFFEE AND KITCHEN - SERVER TUNGGAL")
    print("=" * 65)
    print(" Alamat Cafe       : Jl. Tauqfiqurrahman No.57A, Beji Timur, Depok")
    print(f" Akses Website di  : http://127.0.0.1:{port}")
    if not (PUBLIC_DIR / "index.html").exists():
        print(" Peringatan        : index.html belum ada di folder public/, pindahkan ke sana.")
    if not ADMIN_TOKEN:
        print(" Peringatan        : ADMIN_TOKEN belum diatur, /api/reservations dinonaktifkan.")
    print(" Tekan Ctrl+C untuk menghentikan server.")
    print("=" * 65)

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer dihentikan.")
        httpd.server_close()


if __name__ == "__main__":
    port_arg = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 8000
    run_server(port_arg)
