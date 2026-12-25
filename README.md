# Mostly Coffee and Kitchen - Website Reservasi Cafe

Website reservasi sederhana untuk **Mostly Coffee and Kitchen** di Beji Timur, Depok. Dibuat dengan tampilan antarmuka yang bersih, simpel (gaya pemula yang mudah dipahami), dan menggunakan satu font standar di seluruh halaman.

---

## ☕ Perubahan & Fitur Sederhana

### 1. Beranda
- **Nama Cafe**: **Mostly Coffee and Kitchen** (hanya nama cafe yang dipertebal).
- **Lokasi Cafe Saja**: `Jl. Tauqfiqurrahman No.57A, Beji Timur, Kecamatan Beji, Kota Depok, Jawa Barat 16422`.
- **Jam Operasional**: 08:00 - 22:00 WIB.
- **Suasana Cafe di Beranda**: Bagian suasana terpisah telah dihapus dan disatukan di beranda dengan 3 poin:
  1. **Wifi ngebut & colokan**: bebas wfc dan kerja kelompok seharian tanpa takut baterai habis
  2. **suasana asri & nyaman**: area indoor & outdoor dengan taman dan kolam mini yang bikin rileks.
  3. **menu lengkap**: dari makanan sampai minuman enak dengan harga ramah
- **Teks yang Dihilangkan**:
  - *Cozy space and artisan taste* (Dihapus)
  - *A warm corner for good food...* (Dihapus)
  - *Freshly baked & brewed* (Dihapus)
  - Tautan Google Maps (Dihapus)

---

### 2. Menu Singkat (Simpel & Praktis)
- **Tanpa Foto**: Tampilan menu bersih berupa daftar teks dengan nama, deskripsi singkat, dan harga.
- **Tanpa Label**: Label seperti *bestseller, signature, popular, chef's pick* telah dihilangkan.
- **Tombol Tambah (+) dan Kurang (-)**: Pelanggan dapat mengatur jumlah pesanan makanan & minuman secara langsung.
- Terdapat ringkasan menu yang dipilih secara otomatis di bawah daftar menu.

---

### 3. Form Reservasi
Field yang disediakan:
1. **Nama Pemesan** (Wajib)
2. **Nomor WhatsApp / HP** (Wajib, menggantikan email agar detail pemesanan bisa langsung dikirim ke WhatsApp)
3. **Tanggal Reservasi** (Wajib, dibatasi minimal hari ini / tidak boleh tanggal di masa lalu)
4. **Jam Kedatangan** (Wajib, dengan catatan jelas: *"keterlambatan maksimal 10-15 menit"*)
5. **Jumlah Pax (Orang)** (Wajib)
6. **Catatan Opsional** (Contoh: request tempat dekat jendela, ulang tahun, kursi bayi)

*Catatan: Pilihan nomor meja telah dihilangkan.*

---

### 4. Pembayaran & Pop-up Tunggal (Hanya 1 Pop-up)
- **Metode Pembayaran**: **HANYA QRIS** (Transfer bank, e-wallet manual, dan kartu debit dihilangkan).
- **Satu Pop-up Saja**:
  - **Langkah 1**: Menampilkan ringkasan reservasi, daftar menu yang dipesan (jika ada), biaya deposit (Rp 50.000), gambar QRIS, dan tombol *"Saya Sudah Bayar QRIS"*.
  - **Langkah 2 (Di pop-up yang sama)**: Begitu tombol diklik, tampilan di dalam pop-up yang sama langsung berubah menjadi:
    - Tulisan besar: **"Pembayaran Anda sukses!"**
    - Tombol hijau: **"📲 Kirim Detail Pesanan ke WhatsApp"** (otomatis membuka pesan WhatsApp yang sudah terisi lengkap dengan rincian reservasi dan menu pesanan).
    - Tombol Tutup.
- **Item yang Dihilangkan Sesuai Instruksi**:
  - Bukti pratinjau email (Dihapus)
  - Tombol cetak / download tiket (Dihapus)
  - Pindai QR di meja barista (Dihapus)
  - Kode booking (Dihapus)

---

### 5. Font & Desain GUI
- **Font**: Menggunakan 1 jenis font standar tanpa serif (`Arial, Helvetica, sans-serif`), tidak menggunakan Times New Roman atau font serif lainnya.
- **Penegasan Font**: Hanya nama **Mostly Coffee and Kitchen** yang dipertebal (`font-weight: bold`).
- **GUI Sederhana**: Tata letak simpel, boxy, tanpa efek rumit, mudah digunakan oleh siapa saja.

---

## 🚀 Cara Menjalankan

### Opsi 1: Menjalankan Server Python
```bash
python app.py
```
Atau klik ganda file `run_server.bat`, lalu buka di browser:
```
http://127.0.0.1:8000
```

### Opsi 2: Buka Langsung File HTML
Klik ganda file `index.html` di browser Anda (Chrome, Edge, Firefox).

---

## Struktur Kode (Terstruktur)

```
index.html              -> struktur halaman
css/style.css           -> tampilan
js/config.js            -> konfigurasi cafe dan WhatsApp
js/data/menuData.js     -> master data menu
js/services/qrcode.js   -> pembuat gambar QRIS
js/app.js               -> logika menu, form, pembayaran, WhatsApp
app.py                  -> server Python, API, dan ReservationManager (SQLite)
test_app.py             -> pengujian unit Python
reservations.db         -> database SQLite (dibuat otomatis saat app.py jalan)
reservations.json       -> data lama; diimpor otomatis ke database sekali saja
```

JavaScript memakai function biasa dengan perulangan `for` dan percabangan `if`
(tanpa map/filter/reduce/arrow function). Setiap function mengerjakan satu tugas.
