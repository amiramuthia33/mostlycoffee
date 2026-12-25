

import sys
import os
import tempfile
from pathlib import Path
from datetime import datetime

# Import ReservationManager langsung dari berkas app.py terpadu
sys.path.insert(0, os.path.dirname(__file__))
from app import ReservationManager


def run_tests():
    print("=" * 60)
    print(" 🧪 MEMULAI PENGUJIAN UNIT: MOSTLY COFFEE AND KITCHEN")
    print("=" * 60)

    # Database sementara supaya tes tidak mengotori data asli
    tmp_dir = tempfile.mkdtemp()
    manager = ReservationManager(Path(tmp_dir) / "test.db", Path(tmp_dir) / "none.json")
    today_str = datetime.now().strftime("%Y-%m-%d")

    # 1. Form kosong
    print("\n>>> 1. Menguji Penanganan Form Kosong...")
    errors_empty = manager.validate_reservation({})
    assert len(errors_empty) > 0, "Form kosong harus memicu error validasi"
    print(f"   [PASS] Form kosong dicegat ({len(errors_empty)} pesan error).")

    # 2. Tanggal masa lalu
    print("\n>>> 2. Menguji Pencegahan Tanggal Masa Lalu...")
    errors_past = manager.validate_reservation({
        "name": "Budi",
        "whatsapp": "0895371558151",
        "date": "2020-01-01",
        "time": "19:00",
        "pax": 2
    })
    assert any("masa lalu" in e for e in errors_past), "Tanggal masa lalu harus dicegat"
    print("   [PASS] Tanggal masa lalu ('2020-01-01') berhasil dicegat.")

    # 3. Reservasi valid
    print("\n>>> 3. Menguji Pembuatan Reservasi Baru...")
    res_data = {
        "name": "Rian Pratama",
        "whatsapp": "0895371558151",
        "date": today_str,
        "time": "19:00",
        "pax": 3,
        "notes": "Request dekat jendela",
        "menu_items": ["Kopi Susu Gula Aren (2x)", "French Fries (1x)"]
    }
    
    errors_valid = manager.validate_reservation(res_data)
    assert len(errors_valid) == 0, f"Data valid tidak boleh error: {errors_valid}"

    created = manager.create_reservation(res_data)
    assert created["name"] == "Rian Pratama"
    assert created["payment_method"] == "QRIS"
    assert created["deposit_amount"] == 50000
    assert created["late_note"] == "keterlambatan maksimal 10-15 menit"
    
    print(f"   [PASS] Reservasi baru tersimpan: {created['name']} | Uang Muka: Rp {created['deposit_amount']:,}")

    # 4. Nama mengandung angka/simbol
    print("\n>>> 4. Menguji Penolakan Nama Tidak Valid...")
    errors_bad_name = manager.validate_reservation({
        "name": "Budi123",
        "whatsapp": "0895371558151",
        "date": today_str,
        "time": "19:00",
        "pax": 2
    })
    assert any("huruf" in e for e in errors_bad_name), f"Nama dengan angka harus dicegat: {errors_bad_name}"
    print("   [PASS] Nama berisi angka ('Budi123') berhasil dicegat.")

    # 5. Nomor HP tidak valid (mengandung huruf / awalan salah / terlalu pendek)
    print("\n>>> 5. Menguji Penolakan Nomor HP Tidak Valid...")
    errors_bad_wa_chars = manager.validate_reservation({
        "name": "Budi Santoso",
        "whatsapp": "0812345abc",
        "date": today_str,
        "time": "19:00",
        "pax": 2
    })
    assert len(errors_bad_wa_chars) > 0, "Nomor HP berisi huruf harus dicegat"

    errors_bad_wa_prefix = manager.validate_reservation({
        "name": "Budi Santoso",
        "whatsapp": "1234567890",
        "date": today_str,
        "time": "19:00",
        "pax": 2
    })
    assert any("08 atau 628" in e for e in errors_bad_wa_prefix), f"Awalan salah harus dicegat: {errors_bad_wa_prefix}"

    errors_short_wa = manager.validate_reservation({
        "name": "Budi Santoso",
        "whatsapp": "0812345",
        "date": today_str,
        "time": "19:00",
        "pax": 2
    })
    assert any("10 hingga 15" in e for e in errors_short_wa), f"Nomor terlalu pendek harus dicegat: {errors_short_wa}"
    print("   [PASS] Nomor HP tidak valid berhasil dicegat.")

    print("\n" + "=" * 60)
    print(" 🎉 SEMUA PENGUJIAN UNIT BERHASIL (100% PASS)!")
    print("=" * 60)


if __name__ == "__main__":
    run_tests()
