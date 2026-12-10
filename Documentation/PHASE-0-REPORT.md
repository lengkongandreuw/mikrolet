# Fase 0 — hasil implementasi

Tanggal: 10 Desember 2026 (Asia/Shanghai).

## Status

Build Web berhasil dan pengujian browser lulus. Pengguna telah menyetujui gate Fase 0 dan mengizinkan pengerjaan Fase 1 dengan tiga perjalanan uji di browser. Catatan pemilihan LTS untuk produksi tetap berlaku.

## Pemeriksaan Unity dan Web Build Support

- Unity yang tersedia: **6000.6.3f1**, revision `45d8eee7de74`.
- Modul WebGL Support ditemukan dan berhasil digunakan untuk build.
- Proyek memakai template URP lokal dengan paket Universal RP **17.6.0**, Input System **1.19.0**, dan uGUI **2.6.0**. Versi hasil resolusi disimpan di `Packages/packages-lock.json`.
- Versi editor tercatat di `ProjectSettings/ProjectVersion.txt` untuk reproduksi. Ini menggunakan editor yang sudah terpasang; belum memenuhi keputusan final pemilihan Unity LTS dalam PRD. Tinjau pilihan LTS sebelum versi editor dikunci untuk produksi.
- Unity Personal berhasil memvalidasi entitlement melalui layanan lisensi lokal. Build perlu akses layanan lisensi/cache paket di luar sandbox.

## Hasil proyek dan scene

- Scene tersimpan: `Assets/_Mikrolet/Scenes/WebSpike.unity`.
- Arena silang sederhana, kubus biru, penanda arah, empat blok skala, kamera mengikuti dan directional light.
- WASD/panah untuk bergerak; R untuk reset; P/Esc untuk pause/resume.
- Posisi dibatasi pada arena, gerakan diagonal dinormalisasi, gerakan menggunakan delta time.
- Teks diagnostik dalam bahasa Inggris menampilkan FPS, posisi, jumlah frame input, dan reset.
- UI ini hanya teks diagnostik Fase 0. Kartu/panel/tombol bergaya bengkel dan aset diorama final belum diproduksi. Ketentuan GPT Images dan merek fiktif tersimpan dalam README.
- Menu editor dan skrip PowerShell tersedia untuk membuat ulang scene dan build Web.
- Plugin WebGL menyediakan telemetry pengujian melalui `window.mikroletSpike`.

## Pemeriksaan build

- Hasil Unity: **Succeeded**, **0 error**, **0 warning** pada build yang berhasil.
- Durasi langkah build: **648,6 detik**, tidak termasuk seluruh setup dan impor pertama.
- Direktori Web: `../MIKROLET-Web-Phase0`.
- Berkas utama: WebAssembly 33.759.832 byte; data 9.877.460 byte; framework JS 331.468 byte; loader JS 20.256 byte.
- Total folder Web sekitar **44 MB desimal** tanpa kompresi; rincian aktual tersedia di `web-output-size.json`.
- `build-result.json` menyimpan `summary.totalSize` Unity sebesar 81.506.013 byte. Angka laporan Unity ini berbeda dari jumlah berkas folder keluaran; gunakan manifest berkas untuk ukuran distribusi aktual.
- Kompresi sengaja dinonaktifkan untuk server HTTP lokal. Ukuran transfer terkompresi dan load HTTPS hosting publik belum diukur.

## Pemeriksaan browser

Pengujian otomatis memakai **Chrome 158.0.8127.108**, headless dengan profil pengujian terpisah, WebGL 2.0 dan renderer AMD Radeon via ANGLE/Direct3D11. Pengujian ini bukan playtest pengguna.

| Pemeriksaan | Hasil |
|---|---|
| Player dimuat melalui HTTP lokal | Lulus |
| W/A/S/D mengubah posisi sesuai arah | Lulus |
| Tombol panah untuk bergerak | Lulus, ArrowUp diuji otomatis |
| P dan Esc pause/resume | Lulus |
| Gerakan berhenti saat pause | Lulus |
| R mengembalikan posisi awal | Lulus |
| Resize viewport 1440×1000 → 1024×768 → 1440×1000 | Player tetap aktif |
| Reload halaman | Scene kembali ke kondisi awal |
| Exception JavaScript / error console | 0 / 0 |
| Kegagalan request jaringan saat pengujian | 0 |

Waktu player siap dari navigasi lokal: **4.435 ms**. Sepuluh sampel setelah pemanasan: rata-rata **59,99 FPS**, minimum **59,96 FPS**. Ini sampel singkat scene kecil, bukan hasil rute uji 10 menit atau jaminan performa game lengkap. Tidak ada pengukuran memory browser. Firefox/Edge dan hosting publik belum diuji pada Fase 0.

Perangkat: AMD Ryzen 7 7730U (16 logical processors), AMD Radeon Graphics, RAM tersedia terpasang sekitar 13,9 GiB. Rincian tersimpan di `baseline-device.json`.

Bukti: `chrome-smoke.json`, `chrome-phase0.png`, `build-result.json`, `web-output-size.json`.

## Menjalankan dan mengulang

1. Buka proyek ini di Unity Hub menggunakan versi tercatat dan Web Build Support.
2. Jalankan `Tools/Build-Web.ps1` untuk build ulang.
3. Jalankan `Tools/Start-Preview.ps1` atau `node Tools/Serve-Web.cjs` untuk melayani build di `http://127.0.0.1:8080`.
4. Klik area game untuk memfokuskan input keyboard.
5. Dengan server aktif, jalankan `node Tools/Browser-Smoke.cjs` untuk tes Chrome otomatis. Browser memerlukan akses desktop biasa; sandbox proses dapat mencegah peluncuran/koneksi lokal.

## Catatan perbaikan

Percobaan kompilasi awal menemukan tipe penghitung build berupa `int` pada versi Unity terpasang. Tipe pencatatan diperbaiki, lalu build ulang berhasil. Peluncuran editor dan server dari sandbox juga membutuhkan proses desktop biasa agar lisensi dan koneksi browser dapat diakses. Semua hasil di atas berasal dari percobaan terakhir yang berhasil.

## Tinjauan gate

Kriteria teknis scene terbuka di Chrome, menerima input, dan berjalan tanpa error fatal sudah diuji dan gate disetujui pengguna. Keputusan versi LTS untuk produksi tetap tercatat sebagai tindak lanjut. Persetujuan ini mengizinkan prototipe Fase 1; produksi aset final tetap mengikuti gate Fase 2.
