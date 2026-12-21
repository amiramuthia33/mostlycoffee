

import sys
import os
import json
import re
import sqlite3
import urllib.parse
from datetime import datetime, date
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from typing import Dict, Any, List

# Direktori dasar tempat index.html berada
BASE_DIR = Path(__file__).resolve().parent
DB_FILE = BASE_DIR / "reservations.db"
OLD_JSON_FILE = BASE_DIR / "reservations.json"  # hanya untuk migrasi sekali jalan


# ============================================================================
# KELAS LOGIKA RESERVASI (TERPADU DI SATU FILE)
# ============================================================================
class ReservationManager:
    
    def __init__(self, db_path: Path = DB_FILE, json_path: Path = OLD_JSON_FILE):
        self.db_path = db_path
        self._create_tables()
        self._migrate_from_json(json_path)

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
        for item in record["menu_items"]:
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
                    "payment_method": r.get("payment_method", "QRIS"),
                    "deposit_amount": int(r.get("deposit_amount", 50000)),
                    "late_note": r.get("late_note", "keterlambatan maksimal 10-15 menit"),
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

    def validate_reservation(self, data: Dict[str, Any]) -> List[str]:
        """
        Validasi data pemesanan:
        - Nama (min. 2 huruf)
        - WhatsApp (min. 9 digit angka)
        - Tanggal (tidak boleh tanggal masa lalu)
        - Jam kedatangan (wajib dipilih)
        - Jumlah pax (1 - 20 orang)
        """
        errors = []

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

        # 3. Tanggal (Pencegahan tanggal lampau)
        date_str = str(data.get("date", "")).strip()
        if not date_str:
            errors.append("Tanggal reservasi wajib diisi.")
        else:
            try:
                res_date = datetime.strptime(date_str, "%Y-%m-%d").date()
                if res_date < date.today():
                    errors.append("Tanggal reservasi tidak boleh di masa lalu.")
            except ValueError:
                errors.append("Format tanggal tidak valid (YYYY-MM-DD).")

        # 4. Jam Kedatangan
        time_str = str(data.get("time", "")).strip()
        if not time_str:
            errors.append("Jam kedatangan wajib dipilih.")

        # 5. Jumlah Pax
        try:
            pax = int(data.get("pax", 0))
            if pax < 1 or pax > 20:
                errors.append("Jumlah pax harus antara 1 sampai 20 orang.")
        except (ValueError, TypeError):
            errors.append("Jumlah pax harus berupa angka valid.")

        return errors

    def create_reservation(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Menyimpan data reservasi baru yang valid."""
        record = {
            "name": str(data.get("name", "")).strip(),
            "whatsapp": str(data.get("whatsapp", "")).strip(),
            "date": data.get("date"),
            "time": data.get("time"),
            "pax": int(data.get("pax", 1)),
            "notes": str(data.get("notes", "")).strip(),
            "menu_items": data.get("menu_items", []),
            "payment_method": "QRIS",
            "deposit_amount": 50000,
            "late_note": "keterlambatan maksimal 10-15 menit",
            "created_at": datetime.now().isoformat()
        }

        with self._connect() as conn:
            self._insert(conn, record)
        return record


# Inisialisasi pengelola reservasi
res_manager = ReservationManager()


# ============================================================================
# REQUEST HANDLER HTTP & REST API (TERPADU DI SATU FILE)
# ============================================================================
class MostlyCoffeeRequestHandler(SimpleHTTPRequestHandler):
    """Handler kustom untuk melayani berkas HTML dan endpoint API JSON."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def _send_json(self, status_code: int, data: dict):
        response_bytes = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response_bytes)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(response_bytes)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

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

        if path == "/api/reservations":
            self._send_json(200, {
                "success": True,
                "reservations": res_manager._load_all()
            })
            return

        super().do_GET()

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        content_length = int(self.headers.get("Content-Length", 0))
        body_data = {}
        if content_length > 0:
            try:
                body_bytes = self.rfile.read(content_length)
                body_data = json.loads(body_bytes.decode("utf-8"))
            except Exception as e:
                self._send_json(400, {"success": False, "error": f"Format JSON tidak valid: {str(e)}"})
                return

        if path == "/api/reserve":
            errors = res_manager.validate_reservation(body_data)
            if errors:
                self._send_json(400, {"success": False, "errors": errors})
                return

            saved = res_manager.create_reservation(body_data)
            self._send_json(201, {"success": True, "reservation": saved})
            return

        self._send_json(404, {"success": False, "error": "Endpoint tidak ditemukan"})


def run_server(port: int = 8000):
    """Menjalankan server web lokal."""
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
