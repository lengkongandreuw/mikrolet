# Fase 3: garasi, ekonomi, dan save

Tanggal: 12 Desember 2026. Status: **menunggu persetujuan pengguna.**

## Gate Fase 3 dan hasilnya

| Syarat (PRD bagian 10) | Hasil | Bukti |
|---|---|---|
| Tarif sesuai rumus PRD, dikunci saat penumpang naik | Dihitung dari konfigurasi, tidak berubah sampai turun | tes `faresFollowConfigFormula`, `faresLockedAtBoarding` |
| Angka ekonomi di konfigurasi, bukan di kode | `Assets/_Mikrolet/Resources/MikroletEconomy.json` | file konfigurasi |
| Garasi: preview tidak mengurangi saldo | Lulus | `garagePreviewIsFree` |
| Garasi: pembelian valid hanya sekali | Lulus; saldo tidak bisa minus | `garagePurchaseChargesOnce`, `garageRefusesUnaffordable` |
| Part terpasang tanpa clipping besar | Cat, velg dan bumper dicek lewat render | `phase3-garage.png`, `phase2-brand-decals.png` |
| Reload: saldo, inventaris, part, kondisi tersimpan | Lulus | `saveSurvivesReload` |
| Data save rusak: muncul opsi pemulihan, bukan crash | Pulihkan backup **atau** mulai game baru | `corruptSaveRestoresBackup`, `corruptSaveNewGameOption`, `phase3-recovery.png` |

## 3A: ekonomi

Rumus PRD: `tarif = bulatkan ke Rp100 (tarif dasar × faktor jarak × (0,75 + kondisi/400) × (1 + bonus kenyamanan))`.

- **Tarif dasar** mengikuti kategori halte tujuan: Sekolah Rp3.000, Pasar dan Terminal Rp4.000, Permukiman Rp5.000, Kantor Rp8.000, Pusat belanja Rp12.000, Hotel dan Waterfront Rp15.000.
- **Faktor jarak** (garis lurus antarhalte): sampai 100 m ×0,8; 100–220 m ×1,0; lebih dari 220 m ×1,5.
- **Kondisi** awal 80%. **Bonus kenyamanan** maksimal 30%; belum ada item kenyamanan, jadi saat ini 0.
- Contoh PRD (Rp5.000, jarak sedang, kondisi 80%, kenyamanan 20%) menghasilkan **Rp5.700**, sama dengan PRD.
- Tarif dihitung saat penumpang naik, tampil di pesan (`Fare Rp2,300`), dan tidak berubah sampai turun.
- **Penumpang muncul lagi:** 90 detik setelah diantar, penumpang baru muncul di halte yang sama dengan tujuan berbeda. Sebelumnya 21 penumpang habis lalu permainan berhenti.

Hasil tes tiga perjalanan: Terminal → Sekolah 8 penumpang **Rp18.400**, Sekolah → Pasar **Rp5.700** (jauh), Pasar → Terminal **Rp3.800**. Saldo naik dari Rp10.000 menjadi **Rp37.900**.

## 3B: garasi

- Dua garasi di peta, ditandai lingkaran kuning: **Player Home** dan **Upgrade Workshop**. Berhenti di lingkaran itu, lalu tekan **G**.
- Syarat masuk: kendaraan berhenti dan tidak ada penumpang di dalam.
- Layar garasi: kamera berputar mengelilingi mikrolet (A/D atau seret mouse), tab **Paint / Wheels / Bumper** (Q/E atau 1/2/3), daftar barang dengan merek dan harga, serta tombol **BUY & EQUIP** dan **BACK TO ROAD**. Semua tombol juga bisa diklik.
- Memilih barang langsung menampilkan preview gratis. Saat keluar, barang yang belum dibeli kembali ke part yang terpasang.
- Katalog dan harga (dari konfigurasi, mengikuti rentang PRD):

| Slot | Barang | Merek | Harga |
|---|---|---|---:|
| Cat | Terminal Blue (bawaan), Pandan Mint, Rica Red, Pisang Gold | SUZOOKI | 0 / 10.000 / 12.000 / 15.000 |
| Velg | Factory Steel (bawaan), Kilat 5, Klasik Whitewall | SUZOOKI / ENKAY | 0 / 35.000 / 45.000 |
| Bumper | Factory (bawaan), Chrome Bar, Street Lip | SUZOOKI / MUGENG | 0 / 75.000 / 90.000 |

- **Cat** dibuat dengan mewarnai ulang biru bodi pada tekstur atlas (`Tools/Make-Paint-Atlases.py`). Kaca, lampu, krom dan strip krem tidak berubah, dan bumper Street Lip ikut berwarna sama dengan bodi.
- Tombol 1/2 untuk tukar part gratis dimatikan di map utama. Part sekarang harus dibeli di garasi. Scene Fase 2 tetap memakai tombol itu.

## 3C: save

- Data tersimpan di browser (localStorage) dalam format JSON berversi, dengan checksum.
- Disimpan saat penumpang diantar, saat membeli, saat memasang part, dan saat keluar garasi.
- Isinya: saldo, kondisi, BBM, total penumpang selesai, barang yang dimiliki, serta cat/velg/bumper yang terpasang.
- Sebelum menulis save baru, save terakhir yang valid disalin ke slot backup.
- Jika save rusak atau diubah manual, muncul layar **SAVE DATA DAMAGED** dengan dua pilihan: **[B] pulihkan backup** atau **[N] mulai game baru**.
- Jika browser menolak penyimpanan, game tetap berjalan dan HUD menampilkan pemberitahuan.
- ID barang yang tidak dikenal di save lama kembali ke part bawaan.

## Pengujian

- **26 pemeriksaan logika** dijalankan sebelum setiap build (`PhaseThreeChecks`, `phase3-domain-checks.json`), ditambah 13 pemeriksaan Fase 1.
- **Tes browser 21 dari 21 lulus** (`Tools/Main-Map-Browser-Test.cjs`, Chrome headless dengan keyboard nyata). Tes ini menyetir sungguhan ke halte dan garasi, membeli cat, mencoba velg yang tidak terjangkau, me-reload halaman, lalu merusak save dua kali untuk menguji kedua pilihan pemulihan.
- 60 FPS (p10 59,9), waktu muat sekitar 5,4 detik, 0 error console.
- Build web: 0 error, total output sekitar 133 MB.

## Catatan

- UI garasi masih fungsional bergaya bengkel sederhana (dibuat lewat kode). Sesuai README, UI final dibuat dengan GPT Images. Itu langkah berikutnya: satu contoh desain garasi dibuat untuk Anda setujui dulu.
- BBM dan servis belum memengaruhi permainan (PRD: setelah core loop lolos, di Fase 4). Kondisi tetap 80%.
- Dalam tes, 3 perjalanan (10 penumpang) menghasilkan Rp27.900, jadi velg pertama (Rp35.000) terjangkau setelah sekitar 3 perjalanan. Angkanya bisa diubah di file konfigurasi setelah playtest.

## Keputusan yang diminta

Setujui Fase 3 untuk melanjutkan ke sisa **Fase 4: lalu lintas, BBM dan servis, karakter penumpang, peta mini**.
