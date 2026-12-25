// bikin gambar QRIS simple, offline pake canvas
// tiap langkah dipisah jadi function biar gampang dibaca

var QR_MODULES = 25;

// grid kosong 25x25 isinya false semua
function buatGridKosong() {
  var grid = [];
  for (var r = 0; r < QR_MODULES; r++) {
    var baris = [];
    for (var c = 0; c < QR_MODULES; c++) {
      baris.push(false);
    }
    grid.push(baris);
  }
  return grid;
}

// hash dari teks, biar polanya sama kalau teksnya sama
function hitungHash(teks) {
  var hash = 0;
  for (var i = 0; i < teks.length; i++) {
    hash = ((hash << 5) - hash) + teks.charCodeAt(i);
    hash = hash | 0;
  }
  return hash;
}

// finder pattern 7x7 di sudut
function gambarFinder(grid, row, col) {
  for (var r = 0; r < 7; r++) {
    for (var c = 0; c < 7; c++) {
      var luar = (r === 0 || r === 6 || c === 0 || c === 6);
      var dalam = (r >= 2 && r <= 4 && c >= 2 && c <= 4);
      if (luar || dalam) grid[row + r][col + c] = true;
    }
  }
}

// garis timing selang-seling di baris/kolom 6
function gambarTiming(grid) {
  for (var i = 8; i < QR_MODULES - 8; i++) {
    if (i % 2 === 0) {
      grid[6][i] = true;
      grid[i][6] = true;
    }
  }
}

// isi modul data pake teks + hash
function isiModulData(grid, teks, hash) {
  var bitIndex = 0;
  for (var r = 0; r < QR_MODULES; r++) {
    for (var c = 0; c < QR_MODULES; c++) {
      var diAreaFinder = (r < 8 && c < 8) || (r < 8 && c >= QR_MODULES - 8) || (r >= QR_MODULES - 8 && c < 8);
      if (diAreaFinder) continue;
      if (r === 6 || c === 6) continue;

      var charVal = teks.charCodeAt(bitIndex % teks.length);
      grid[r][c] = ((hash ^ (r * 31 + c * 17 + charVal)) & 1) === 1;
      bitIndex++;
    }
  }
}

// gambar grid ke canvas
function gambarGridKeCanvas(ctx, grid, cellSize, offset) {
  ctx.fillStyle = "#1e1b18";
  for (var r = 0; r < QR_MODULES; r++) {
    for (var c = 0; c < QR_MODULES; c++) {
      if (grid[r][c]) {
        ctx.fillRect(offset + c * cellSize, offset + r * cellSize, cellSize, cellSize);
      }
    }
  }
}

// fungsi utama, balikin data URL PNG dari teks QRIS
function buatQrDataUrl(teks, size) {
  if (!size) size = 180;

  var canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  var ctx = canvas.getContext("2d");

  ctx.fillStyle = "#ffffff";
  ctx.fillRect(0, 0, size, size);

  var cellSize = Math.floor(size / (QR_MODULES + 4));
  var offset = Math.floor((size - (cellSize * QR_MODULES)) / 2);

  var grid = buatGridKosong();
  gambarFinder(grid, 0, 0);
  gambarFinder(grid, 0, QR_MODULES - 7);
  gambarFinder(grid, QR_MODULES - 7, 0);
  gambarTiming(grid);
  isiModulData(grid, teks, hitungHash(teks));
  gambarGridKeCanvas(ctx, grid, cellSize, offset);

  return canvas.toDataURL("image/png");
}