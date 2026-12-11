# Fase 1 — prototipe mengemudi dan penumpang

## Lingkup dan gate

Fase 0 disetujui pengguna. Pengguna meminta prototipe mengemudi, pickup/drop-off, pembayaran tanpa duplikasi, aset placeholder, dan **3 perjalanan browser**. Jumlah ini menggantikan target awal 10 perjalanan pada PRD untuk pekerjaan Fase 1 ini. Pengguna kemudian mengizinkan kelanjutan ke Fase 2 untuk memeriksa model, memilih kendaraan dan mengganti placeholder; prototipe Fase 1 menjadi dasar regresi integrasi tersebut.

## Implementasi

- Scene `Assets/_Mikrolet/Scenes/CityPrototype.unity`: greybox persimpangan, terminal dan dua tujuan, blok rintangan, mikrolet berbentuk kotak, empat roda silinder, NPC kapsul, delapan anchor kursi, directional light, dan kamera elevated yang mengikuti.
- W/S atau panah Atas/Bawah: gas, rem dan mundur. A/D atau panah Kiri/Kanan: belok. Space: handbrake. R: recovery ke terminal. P/Esc: pause. E: interaksi dalam radius 4,5 m pada zona dan kecepatan kurang dari 3 km/jam.
- Kendaraan memakai kinematic Rigidbody, swept box checks terhadap layer rintangan, batas arena, dan orientasi tegak yang tetap. Prototype ini belum memakai WheelCollider, suspensi, traffic, atau tabrakan kendaraan dinamis.
- FSM penumpang: Waiting → Boarding → Onboard → Exiting → Despawned. Satu NPC memiliki ID perjalanan unik, tujuan, tarif terkunci, dan indeks kursi.
- Reservasi kursi berlaku sejak boarding. Delapan penumpang dapat dilayani sekaligus; NPC kesembilan tetap menunggu. Drop-off memproses semua penumpang onboard yang tujuannya cocok.
- Drop-off mengubah status sebelum pembayaran. EconomyLedger juga menyimpan ID pembayaran yang sudah diterima dan menolak ID duplikat. Uang hanya diterima pada drop-off yang valid.
- Recovery kendaraan mempertahankan penumpang, saldo dan riwayat transaksi dalam sesi; tidak menghasilkan uang.
- HUD berbahasa Inggris menampilkan saldo, kapasitas, kecepatan, tujuan/jarak, jumlah penumpang selesai, dan petunjuk interaksi. Semua masih teks diagnostik. Aset diorama final, UI bengkel GPT Images, merek, garasi dan save/load tetap mengikuti fase berikutnya.

## Pemeriksaan logika

`PhaseOneChecks.Run` berjalan sebelum build dan lulus **13 assertion**: batas kecepatan pickup, nilai kecepatan invalid, kapasitas termasuk boarding, larangan bayar sebelum onboard, tujuan salah, drop-off saat bergerak, pembayaran batch, E berulang, pelepasan kursi, ID pembayaran duplikat, kredit negatif, ID penumpang duplikat, dan kondisi awal sesi baru.

Bukti: `phase1-domain-checks.json`.

## Tiga perjalanan browser

Tes memakai Chrome headless dengan profil terpisah, WebGL, dan event keyboard nyata. Posisi, penumpang dan saldo tidak diubah lewat hook tes. Telemetry `window.mikroletPhaseOne` hanya dibaca untuk mengukur hasil; cache telemetry dibersihkan saat menguji reload.

| Perjalanan | Rute | Penumpang | Tarif per penumpang | Pendapatan | Saldo setelah turun |
|---|---|---:|---:|---:|---:|
| 1 | Terminal → School | 8 | Rp3.000 | Rp24.000 | Rp34.000 |
| 2 | School → Market | 1 | Rp4.000 | Rp4.000 | Rp38.000 |
| 3 | Market → Terminal | 1 | Rp5.000 | Rp5.000 | Rp43.000 |

Saldo awal Rp10.000. Tiga perjalanan kendaraan mengantar total **10 penumpang**, menghasilkan **10 ID transaksi unik** senilai Rp33.000. Saldo akhir cocok dengan saldo awal ditambah semua receipt. Perjalanan School → Market ditempuh dengan kontrol mundur sepanjang jalan yang sama.

Tes pertama menekan E cepat berulang saat delapan penumpang keluar; tes perjalanan berikutnya menahan E dan mengirim event keyboard repeat. Saldo tidak bertambah ganda. Menekan E lagi setelah penumpang selesai keluar dapat memulai pickup NPC berikutnya yang memang menunggu; ini merupakan interaksi valid dan tidak dihitung sebagai pembayaran.

Pemeriksaan tambahan: pickup saat bergerak ditolak; belok mengubah heading dan posisi; kapasitas sembilan ditolak; delapan kursi unik; tidak ada pembayaran di tujuan yang salah; recovery mempertahankan perjalanan aktif; kendaraan berhenti saat pause; resize mempertahankan sesi; reload menciptakan sesi baru tanpa receipt lama.

Build final diuji pada **Chrome 158.0.8127.108**. Player siap dalam **3.504 ms** dari navigasi HTTP lokal. Sepuluh sampel FPS setelah perjalanan menghasilkan rata-rata **60,05 FPS**, minimum **59,97 FPS**. Exception runtime, error console, dan kegagalan request jaringan masing-masing **0**.

Bukti lengkap: `phase1-browser-test.json`. Screenshot hasil akhir: `phase1-three-journeys.png`. Pemeriksaan visual menemukan label zona terbalik pada build sebelumnya; orientasinya sudah diperbaiki dan tiga perjalanan pada build final diuji ulang.

## Build dan batas verifikasi

Unity **6000.6.3f1**, URP **17.6.0**, Input System **1.19.0**. Build final berhasil dengan **0 error dan 0 warning**. Rincian build di `phase1-build-result.json`; ukuran berkas distribusi aktual di `phase1-web-output-size.json` (sekitar 44 MB tanpa kompresi).

Tes dilakukan pada Chrome lokal. Tidak ada pengujian hosting publik, Edge/Firefox, rute 10 menit, memory browser, atau playtest pengguna. FPS yang dicatat adalah sampel singkat setelah perjalanan, bukan jaminan performa MVP. Spesifikasi perangkat tercatat di `baseline-device.json` dari Fase 0.

Saldo dan penumpang belum disimpan permanen. Reload memulai sesi baru dengan Rp10.000, 0 penumpang onboard dan 0 transaksi, sesuai lingkup prototipe. Keputusan Unity LTS untuk produksi tetap terbuka sebagaimana catatan Fase 0 yang sudah disetujui.

## File utama dan reproduksi

- `Scripts/Driving/ArcadeVehicle.cs`: gerakan, rem, mundur, steering, tabrakan sederhana dan recovery.
- `Scripts/Passengers/PassengerSession.cs`: FSM, kursi, interaksi zona, ledger dan receipt.
- `Scripts/Core/PrototypeGame.cs`: zona, NPC placeholder, HUD, kamera dan telemetry.
- `Editor/PhaseOneBuild.cs` dan `Editor/PhaseOneChecks.cs`: scene, build dan validasi transaksi.
- `Editor/PhaseZeroBuild.cs`: helper scene dipisahkan agar pembuatan Fase 1 mempertahankan scene Fase 0.
- `Plugins/WebGL/MikroletTelemetry.jslib`: ekspor telemetry browser.
- `Tools/Build-Web.ps1 -Phase 1`: membangun kembali proyek.
- `Tools/Start-Preview.ps1`: menjalankan HTTP server; otomatis memilih build Fase 1 jika tersedia.
- `node Tools/Phase1-Browser-Test.cjs`: mengulang tiga perjalanan dan menyimpan bukti.

Path skrip Unity di atas berada di bawah `Assets/_Mikrolet/`. Folder Web keluaran: `../MIKROLET-Web-Phase1`. Preview lokal: `http://127.0.0.1:8080/?phase=1`.
