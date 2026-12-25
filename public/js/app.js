// Logika utama web Mostly Coffee and Kitchen.
// Pendekatan terstruktur: urutan, percabangan (if), dan perulangan (for),
// dengan setiap function hanya mengerjakan satu tugas.

// ---------------------------------------------------------------
// DATA GLOBAL (state aplikasi)
// ---------------------------------------------------------------
var cart = {}; // contoh: { m1: 2, m6: 1 }
var currentReservation = null; // data reservasi yang sedang diproses
var todayStr = ""; // tanggal hari ini (YYYY-MM-DD)

// Elemen halaman (diisi oleh ambilElemen)
var menuListContainer,
  menuOrderSummaryBox,
  selectedMenuListText,
  totalMenuPriceText;
var form, nameInput, waInput, dateInput, timeSelect, paxSelect, notesInput;
var errName, errWhatsapp, errDate, errTime, formWarningBanner;
var singleModal, closeModalBtn, stepPaymentView, stepSuccessView;
var confirmPaymentBtn, btnSendWhatsapp, btnFinishModal, qrisImage;
var stepErrorView, errorListServer, btnBackToForm;
// ---------------------------------------------------------------
// FUNGSI BANTU
// ---------------------------------------------------------------
function ambilElemen() {
  menuListContainer = document.getElementById("menuListContainer");
  menuOrderSummaryBox = document.getElementById("menuOrderSummaryBox");
  selectedMenuListText = document.getElementById("selectedMenuListText");
  totalMenuPriceText = document.getElementById("totalMenuPriceText");

  form = document.getElementById("simpleReservationForm");
  nameInput = document.getElementById("resName");
  waInput = document.getElementById("resWhatsapp");
  dateInput = document.getElementById("resDate");
  timeSelect = document.getElementById("resTime");
  paxSelect = document.getElementById("resPax");
  notesInput = document.getElementById("resNotes");

  errName = document.getElementById("errName");
  errWhatsapp = document.getElementById("errWhatsapp");
  errDate = document.getElementById("errDate");
  errTime = document.getElementById("errTime");
  formWarningBanner = document.getElementById("formWarningBanner");

  singleModal = document.getElementById("singleModal");
  closeModalBtn = document.getElementById("closeModalBtn");
  stepPaymentView = document.getElementById("stepPaymentView");
  stepSuccessView = document.getElementById("stepSuccessView");
  confirmPaymentBtn = document.getElementById("confirmPaymentBtn");
  btnSendWhatsapp = document.getElementById("btnSendWhatsapp");
  btnFinishModal = document.getElementById("btnFinishModal");
  qrisImage = document.getElementById("qrisImage");
  stepErrorView = document.getElementById("stepErrorView");
  errorListServer = document.getElementById("errorListServer");
  btnBackToForm = document.getElementById("btnBackToForm");
}

function formatRupiah(num) {
  return "Rp " + num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ".");
}

function ambilTanggalHariIni() {
  var sekarang = new Date();
  var tahun = sekarang.getFullYear();
  var bulan = String(sekarang.getMonth() + 1).padStart(2, "0");
  var hari = String(sekarang.getDate()).padStart(2, "0");
  return tahun + "-" + bulan + "-" + hari;
}

function aturTanggalAwal() {
  todayStr = ambilTanggalHariIni();
  dateInput.setAttribute("min", todayStr);
  dateInput.value = todayStr;
}

function cariMenuById(id) {
  for (var i = 0; i < MENU_DATA.length; i++) {
    if (MENU_DATA[i].id === id) {
      return MENU_DATA[i];
    }
  }
  return null;
}

// ---------------------------------------------------------------
// BAGIAN MENU
// ---------------------------------------------------------------
function buatHtmlSatuItem(item) {
  var qty = cart[item.id] || 0;
  return (
    "" +
    '<div class="menu-item-row" data-id="' +
    item.id +
    '">' +
    '<div class="menu-item-info">' +
    '<div class="menu-item-name"><span class="cafe-name-bold">' +
    item.name +
    "</span></div>" +
    '<div class="menu-item-desc">' +
    item.description +
    "</div>" +
    '<div class="menu-item-price">' +
    formatRupiah(item.price) +
    "</div>" +
    "</div>" +
    '<div class="qty-control">' +
    '<button type="button" class="btn-qty btn-minus" data-id="' +
    item.id +
    '" aria-label="Kurangi kuantitas ' +
    item.name +
    '">-</button>' +
    '<span class="qty-display" id="qty-' +
    item.id +
    '">' +
    qty +
    "</span>" +
    '<button type="button" class="btn-qty btn-plus" data-id="' +
    item.id +
    '" aria-label="Tambah kuantitas ' +
    item.name +
    '">+</button>' +
    "</div>" +
    "</div>"
  );
}

function buatHtmlKategori(kategori) {
  var html = "";
  var adaItem = false;
  var isiList = "";

  for (var i = 0; i < MENU_DATA.length; i++) {
    if (MENU_DATA[i].category === kategori) {
      isiList += buatHtmlSatuItem(MENU_DATA[i]);
      adaItem = true;
    }
  }

  if (adaItem) {
    html +=
      '<div class="menu-category-title"><span class="cafe-name-bold">' +
      kategori +
      "</span></div>";
    html += '<div class="menu-list">' + isiList + "</div>";
  }
  return html;
}

function tambahItem(id) {
  cart[id] = (cart[id] || 0) + 1;
  updateCartDisplay(id);
}

function kurangItem(id) {
  if (cart[id] && cart[id] > 0) {
    cart[id] = cart[id] - 1;
    if (cart[id] === 0) {
      delete cart[id];
    }
  }
  updateCartDisplay(id);
}

function klikTombolPlus() {
  tambahItem(this.getAttribute("data-id"));
}

function klikTombolMinus() {
  kurangItem(this.getAttribute("data-id"));
}

function pasangTombolQty() {
  var tombolPlus = menuListContainer.querySelectorAll(".btn-plus");
  for (var i = 0; i < tombolPlus.length; i++) {
    tombolPlus[i].addEventListener("click", klikTombolPlus);
  }

  var tombolMinus = menuListContainer.querySelectorAll(".btn-minus");
  for (var j = 0; j < tombolMinus.length; j++) {
    tombolMinus[j].addEventListener("click", klikTombolMinus);
  }
}

function renderMenu() {
  if (!menuListContainer) return;

  var kategori = ["Minuman", "Makanan", "Cemilan"];
  var html = "";
  for (var i = 0; i < kategori.length; i++) {
    html += buatHtmlKategori(kategori[i]);
  }

  menuListContainer.innerHTML = html;
  pasangTombolQty();
}

// Mengembalikan teks "Nama (2x)" untuk setiap item di keranjang
function buatDaftarMenuTeks() {
  var hasil = [];
  for (var i = 0; i < MENU_DATA.length; i++) {
    var jumlah = cart[MENU_DATA[i].id];
    if (jumlah > 0) {
      hasil.push(MENU_DATA[i].name + " (" + jumlah + "x)");
    }
  }
  return hasil;
}

function hitungTotalMenu() {
  var total = 0;
  for (var i = 0; i < MENU_DATA.length; i++) {
    var jumlah = cart[MENU_DATA[i].id];
    if (jumlah > 0) {
      total += MENU_DATA[i].price * jumlah;
    }
  }
  return total;
}

function updateCartDisplay(id) {
  var qtySpan = document.getElementById("qty-" + id);
  if (qtySpan) {
    qtySpan.textContent = cart[id] || 0;
  }

  var daftar = buatDaftarMenuTeks();
  if (daftar.length > 0) {
    menuOrderSummaryBox.style.display = "block";
    selectedMenuListText.textContent = daftar.join(", ");
    totalMenuPriceText.textContent = formatRupiah(hitungTotalMenu());
  } else {
    menuOrderSummaryBox.style.display = "none";
    selectedMenuListText.textContent = "";
    totalMenuPriceText.textContent = "Rp 0";
  }
}

// ---------------------------------------------------------------
// BAGIAN FORM RESERVASI
// ---------------------------------------------------------------
function tampilkanError(elemenInput, elemenError, pesan) {
  if (pesan) {
    elemenError.textContent = pesan;
    elemenError.classList.add("show");
    if (elemenInput) {
      elemenInput.classList.add("input-error");
    }
  } else {
    elemenError.classList.remove("show");
    if (elemenInput) {
      elemenInput.classList.remove("input-error");
    }
  }
}

function cekErrorNama() {
  var nilai = nameInput.value.trim();
  if (nilai.length === 0) {
    return "Nama pemesan wajib diisi.";
  }
  if (!/^[a-zA-Z\u00C0-\u024F\s'.,-]+$/.test(nilai)) {
    return "Nama hanya boleh berisi huruf (tidak boleh angka atau simbol).";
  }
  var jumlahHuruf = (nilai.match(/[a-zA-Z\u00C0-\u024F]/g) || []).length;
  if (jumlahHuruf < 2) {
    return "Nama pemesan minimal harus terdiri dari 2 huruf.";
  }
  return "";
}

function cekErrorWhatsapp() {
  var nilai = waInput.value.trim();
  if (nilai.length === 0) {
    return "Nomor WhatsApp / HP wajib diisi.";
  }
  var bersih = nilai.replace(/[\s-]/g, "");
  if (!/^\+?\d+$/.test(bersih)) {
    return "Nomor HP hanya boleh berisi angka (boleh diawali +62 atau 08).";
  }
  var angka = bersih.replace(/^\+/, "");
  if (!/^(08|628)/.test(angka)) {
    return "Format nomor HP tidak valid. Gunakan awalan 08 atau 628 (contoh: 081234567890).";
  }
  if (angka.length < 10 || angka.length > 15) {
    return "Nomor HP harus terdiri dari 10 hingga 15 digit angka.";
  }
  return "";
}

function tanggalValid() {
  var nilai = dateInput.value;
  return nilai !== "" && nilai >= todayStr;
}

function jamValid() {
  return timeSelect.value !== "";
}

// Mengecek semua isian, menampilkan error, dan mengembalikan true jika semua valid
function validasiForm() {
  var valid = true;
  var elemenPertamaSalah = null;

  var pesanNama = cekErrorNama();
  tampilkanError(nameInput, errName, pesanNama);
  if (pesanNama) {
    valid = false;
    elemenPertamaSalah = elemenPertamaSalah || nameInput;
  }

  var pesanWa = cekErrorWhatsapp();
  tampilkanError(waInput, errWhatsapp, pesanWa);
  if (pesanWa) {
    valid = false;
    elemenPertamaSalah = elemenPertamaSalah || waInput;
  }

  if (tanggalValid()) {
    tampilkanError(dateInput, errDate, "");
  } else {
    tampilkanError(
      dateInput,
      errDate,
      "Tanggal reservasi tidak boleh di masa lalu.",
    );
    valid = false;
    elemenPertamaSalah = elemenPertamaSalah || dateInput;
  }

  if (jamValid()) {
    tampilkanError(timeSelect, errTime, "");
  } else {
    tampilkanError(timeSelect, errTime, "Jam kedatangan wajib dipilih.");
    valid = false;
    elemenPertamaSalah = elemenPertamaSalah || timeSelect;
  }

  if (formWarningBanner) {
    if (valid) {
      formWarningBanner.classList.remove("show");
    } else {
      formWarningBanner.classList.add("show");
    }
  }

  if (elemenPertamaSalah) {
    elemenPertamaSalah.focus();
  }

  return valid;
}

function buatDataReservasi() {
  return {
    name: nameInput.value.trim(),
    whatsapp: waInput.value.trim(),
    date: dateInput.value,
    time: timeSelect.value,
    pax: paxSelect.value,
    notes: notesInput.value.trim(),
    menuItems: buatDaftarMenuTeks(),
    deposit: CONFIG.reservation.depositAmount,
  };
}

function prosesSubmit(event) {
  event.preventDefault();

  if (!validasiForm()) {
    return;
  }

  currentReservation = buatDataReservasi();
  bukaPopup(currentReservation);
}

// ---------------------------------------------------------------
// BAGIAN POP-UP PEMBAYARAN
// ---------------------------------------------------------------
function tampilkanBaris(idBaris, idIsi, teks) {
  var baris = document.getElementById(idBaris);
  if (teks.length > 0) {
    baris.style.display = "table-row";
    document.getElementById(idIsi).textContent = teks;
  } else {
    baris.style.display = "none";
  }
}

function isiPopup(data) {
  document.getElementById("popName").textContent = data.name;
  document.getElementById("popWhatsapp").textContent = data.whatsapp;
  document.getElementById("popDateTime").textContent =
    data.date + " | Pukul " + data.time + " WIB";
  document.getElementById("popPax").textContent = data.pax + " Orang";

  var teksCatatan = "";
  if (data.notes.length > 0) {
    teksCatatan = '"' + data.notes + '"';
  }
  tampilkanBaris("popNotesRow", "popNotes", teksCatatan);
  tampilkanBaris("popMenuRow", "popMenu", data.menuItems.join(", "));
}

function bukaPopup(data) {
  stepPaymentView.style.display = "block";
  stepSuccessView.style.display = "none";
  stepErrorView.style.display = "none";
  aturTombolBayar(false);

  isiPopup(data);

  var teksQris =
    "00020101021226580016ID.CO.MOSTLY.WWW01189360091800000000000215" +
    CONFIG.qris.nmid +
    "520458125303360540500005802ID5919MOSTLY COFFEE6005DEPOK6304";
  qrisImage.src = buatQrDataUrl(teksQris, 180);

  singleModal.classList.add("active");
}

function tutupPopup() {
  singleModal.classList.remove("active");
}

// ---------------------------------------------------------------
// BAGIAN PEMBAYARAN SUKSES DAN WHATSAPP
// ---------------------------------------------------------------
function buatPesanWhatsapp(data) {
  var pesan =
    "Halo " + CONFIG.cafe.name + ", saya ingin konfirmasi reservasi meja:\n\n";
  pesan += "* Nama Pemesan: " + data.name + "\n";
  pesan += "* No. HP / WhatsApp: " + data.whatsapp + "\n";
  pesan += "* Tanggal Reservasi: " + data.date + "\n";
  pesan +=
    "* Jam Kedatangan: " +
    data.time +
    " WIB (" +
    CONFIG.reservation.lateNote +
    ")\n";
  pesan += "* Jumlah Tamu: " + data.pax + " Orang\n";

  if (data.notes) {
    pesan += "* Catatan: " + data.notes + "\n";
  }
  if (data.menuItems.length > 0) {
    pesan += "* Pesanan Menu: " + data.menuItems.join(", ") + "\n";
  }

  pesan +=
    "* Status Pembayaran: SUDAH DIBAYAR VIA QRIS (Uang Muka " +
    formatRupiah(data.deposit) +
    ")\n\n";
  pesan += "Mohon dicatat dan dikonfirmasi, terima kasih!";
  return pesan;
}

// Memastikan nomor diawali 62
function rapikanNomorWhatsapp(nomor) {
  var angka = String(nomor).replace(/\D/g, "");
  if (angka.indexOf("0") === 0) {
    angka = "62" + angka.slice(1);
  } else if (angka.indexOf("62") !== 0) {
    angka = "62" + angka;
  }
  return angka;
}

function buatLinkWhatsapp(pesan) {
  var nomor = rapikanNomorWhatsapp(CONFIG.cafe.whatsappNumber);
  return "https://wa.me/" + nomor + "?text=" + encodeURIComponent(pesan);
}

function tampilkanSukses() {
  stepPaymentView.style.display = "none";
  stepSuccessView.style.display = "block";

  document.getElementById("sucName").textContent = currentReservation.name;
  document.getElementById("sucDateTime").textContent =
    currentReservation.date + " | Pukul " + currentReservation.time + " WIB";
  document.getElementById("sucPax").textContent =
    currentReservation.pax + " Orang";
}

// Mengirim data reservasi ke server Python (app.py) agar masuk reservations.json.
// Kalau server tidak jalan (misalnya index.html dibuka langsung), reservasi
// tetap lanjut ke WhatsApp supaya pelanggan tidak terhambat.
function aturTombolBayar(sedangProses) {
  confirmPaymentBtn.disabled = sedangProses;
  if (sedangProses) {
    confirmPaymentBtn.textContent = "Memproses...";
  } else {
    confirmPaymentBtn.textContent = "Saya Sudah Bayar QRIS";
  }
}

function reservasiBerhasil() {
  aturTombolBayar(false);
  tampilkanSukses();
  btnSendWhatsapp.href = buatLinkWhatsapp(
    buatPesanWhatsapp(currentReservation),
  );
}

function ambilPesanError(hasil) {
  if (hasil.errors && hasil.errors.length > 0) {
    return hasil.errors;
  }
  if (hasil.error) {
    return [hasil.error];
  }
  return ["Server tidak bisa memproses reservasi. Coba lagi."];
}

function tampilkanGagal(daftarPesan) {
  aturTombolBayar(false);
  errorListServer.innerHTML = "";
  for (var i = 0; i < daftarPesan.length; i++) {
    var item = document.createElement("li");
    item.textContent = daftarPesan[i];
    errorListServer.appendChild(item);
  }
  stepPaymentView.style.display = "none";
  stepSuccessView.style.display = "none";
  stepErrorView.style.display = "block";
}

function kembaliKeForm() {
  tutupPopup();
}

function simpanKeServer(data) {
  var paket = {
    name: data.name,
    whatsapp: data.whatsapp,
    date: data.date,
    time: data.time,
    pax: data.pax,
    notes: data.notes,
    menu_items: data.menuItems,
  };

  fetch("/api/reserve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(paket),
  })
    .then(function (respon) {
      return respon.json();
    })
    .then(function (hasil) {
      if (hasil.success) {
        reservasiBerhasil();
      } else {
        tampilkanGagal(ambilPesanError(hasil));
      }
    })
    .catch(function () {
      tampilkanGagal([
        "Server tidak terhubung. Pastikan server berjalan, lalu coba lagi.",
      ]);
    });
}

function prosesBayar() {
  if (!currentReservation) return;

  aturTombolBayar(true);
  simpanKeServer(currentReservation);
}
// ---------------------------------------------------------------
// BAGIAN SELESAI (RESET)
// ---------------------------------------------------------------
function kosongkanKeranjang() {
  for (var id in cart) {
    delete cart[id];
  }
}

function selesaiPesan() {
  tutupPopup();
  form.reset();
  dateInput.value = todayStr;

  tampilkanError(nameInput, errName, "");
  tampilkanError(waInput, errWhatsapp, "");
  tampilkanError(dateInput, errDate, "");
  tampilkanError(timeSelect, errTime, "");
  if (formWarningBanner) {
    formWarningBanner.classList.remove("show");
  }

  kosongkanKeranjang();
  renderMenu();
  menuOrderSummaryBox.style.display = "none";
}

function validasiNamaLangsung() {
  tampilkanError(nameInput, errName, cekErrorNama());
}

function validasiWaLangsung() {
  tampilkanError(waInput, errWhatsapp, cekErrorWhatsapp());
}

// ---------------------------------------------------------------
// PROGRAM UTAMA
// ---------------------------------------------------------------
function pasangEvent() {
  form.addEventListener("submit", prosesSubmit);
  nameInput.addEventListener("input", validasiNamaLangsung);
  nameInput.addEventListener("blur", validasiNamaLangsung);
  waInput.addEventListener("input", validasiWaLangsung);
  waInput.addEventListener("blur", validasiWaLangsung);
  confirmPaymentBtn.addEventListener("click", prosesBayar);
  closeModalBtn.addEventListener("click", tutupPopup);
  btnFinishModal.addEventListener("click", selesaiPesan);
  btnBackToForm.addEventListener("click", kembaliKeForm);
}

function mulaiAplikasi() {
  ambilElemen();
  aturTanggalAwal();
  renderMenu();
  pasangEvent();
}

document.addEventListener("DOMContentLoaded", mulaiAplikasi);
