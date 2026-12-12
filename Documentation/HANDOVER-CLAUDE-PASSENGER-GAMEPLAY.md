# Handover ke Claude — MIKROLET: integrasi gameplay penumpang

Tanggal: 12 Desember 2026. Dokumen ini adalah konteks serah terima; pekerjaan
berikutnya tetap mengikuti permintaan terbaru pengguna.

Pembaruan sesudah snapshot ini: map utama telah dilengkapi menjadi v3.
Baca [handover lingkungan dan hasil validasi](MasterMap-v3/README.md) untuk
108 bangunan/fasilitas, 1.083 tanaman, dan pembaruan data minimap.

## 1. Posisi proyek

- Repository: `C:\Users\lenovo\Documents\gamedev\mikrolet`.
- Branch: `fase-4-penumpang`.
- Commit implementasi terakhir: `9ff5f0c` — `Integrate four passenger archetypes with walking and seated gameplay`.
- Commit tersebut sudah lokal, belum dipush. Dokumen handover ini dibuat sesudahnya.
- Unity: `6000.6.3f1`; scene utama: `Assets/_Mikrolet/Scenes/MasterMap.unity`.
- Pemeriksaan terakhir melalui Unity MCP: MasterMap aktif, scene tidak dirty,
  21 actor dan 21 collider penumpang, mask kendaraan 1280, deteksi pedestrian lulus.
- Status Git sebelum dokumen ini dibuat hanya memuat perubahan lama pengguna:
  `SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend`.
  **Jangan reset, overwrite, atau ikut stage file tersebut tanpa instruksi pengguna.**

## 2. Konteks produk dan preferensi pengguna

- Game MIKROLET memakai gaya diorama miniatur Indonesia.
- Empat karakter yang telah dibuat dan disetujui: warga santai, pelajar,
  pekerja kantor, ibu ke pasar. Gunakan rig/controller bersama yang sudah ada.
- Pengguna mengutamakan Unity MCP dan Blender untuk pekerjaan terkait;
  periksa koneksi MCP sebelum mengambil alih UI aplikasi.
- UI final direncanakan minimalis, bahasa Inggris, bernuansa mekanik/bengkel,
  dengan komponen gambar dari GPT Images. Ini belum dikerjakan pada integrasi ini.
- Merek kendaraan/suku cadang direncanakan fiktif dengan plesetan dan logo orisinal.
- Map besar telah menjadi map utama. Jangan kembali ke scene prototipe lama.

## 3. Yang sudah selesai

- 21 kapsul penumpang MasterMap diganti empat varian prefab karakter.
- Alur `Waiting → Boarding → Onboard → Exiting` memakai Idle, Walk, dan Sit.
- Jalur A* lokal menghindari kendaraan/obstacle; antrean melewati pintu satu per satu.
- Mobil ditahan selama proses naik/turun. Pause membekukan gerak dan animasi.
- Delapan anchor kabin baru mempertahankan skala root 1 dan mengikuti kendaraan.
- Collider aktif di luar kendaraan, nonaktif saat duduk/transisi ambang pintu.
- Jalur terblokir menolak interaksi; drop-off yang ditolak tidak membayar.
- Pembayaran tetap memakai `EconomyLedger.CreditOnce`; tarif dan format save tidak diubah.
- Scene lama tetap memiliki fallback kapsul dan durasi transfer default 0,45 detik.
- Setup idempotent: dijalankan dua kali tetap 21 actor dan isi scene identik.

## 4. File utama dan tanggung jawab

| File | Peran |
| --- | --- |
| `Assets/_Mikrolet/Scripts/Passengers/PassengerActor.cs` | Presentasi actor, Animator, collider, visibilitas |
| `Assets/_Mikrolet/Scripts/Passengers/PassengerPath.cs` | A* lokal dan smoothing jalur |
| `Assets/_Mikrolet/Scripts/Passengers/PassengerPresentation.cs` | Antrean pintu, rute, durasi transfer, ground placement, Sit |
| `Assets/_Mikrolet/Scripts/Passengers/PassengerSession.cs` | State, reservasi kursi, validasi durasi, proteksi payout |
| `Assets/_Mikrolet/Scripts/Core/PrototypeGame.cs` | Penghubung gameplay, pause, input, telemetry baca saja |
| `Assets/_Mikrolet/Scripts/Driving/ArcadeVehicle.cs` | Mask obstacle dan berhenti selama transfer |
| `Assets/_Mikrolet/Editor/PassengerGameplaySetup.cs` | Integrasi prefab/anchor/layer ke MasterMap |
| `Assets/_Mikrolet/Editor/PhaseFourPassengerChecks.cs` | 146 assertion Editor |
| `Assets/_Mikrolet/Editor/MasterMapBuild.cs` | Memastikan setup dan checks ikut rebuild utama |
| `Tools/Passengers-Browser-Test.cjs` | Menjalankan regresi lama + pemeriksaan karakter |
| `Tools/Main-Map-Browser-Test.cjs` | Implementasi tes browser dengan keyboard dan telemetry baca saja |

Konfigurasi penting: layer 8 obstacle, layer 9 ground, layer 10 Passengers.
Mask kendaraan MasterMap `(1<<8)|(1<<10)` = 1280; default prefab lama 256.
Kecepatan berjalan 0,8 m/s, playback Walk 4× untuk klip 0,2 m/s.
Pintu relatif mobil `(-1.48, 0, -0.35)`, dwell 0,18 s, jeda antrean 0,75 s.
Anchor duduk x ±0,34; y 0,76; z 0,42 / -0,13 / -0,68 / -1,23.

## 5. Bukti pengujian yang sudah selesai

- **146 assertion Editor lulus**, termasuk 32 pose skinned mesh kabin
  (4 karakter × 8 kursi), jalur terhalang, state dan pembayaran.
- **28/28 pemeriksaan browser lulus**, 3 perjalanan, 10 pembayaran unik,
  tanpa error runtime yang tercatat.
- Browser: Chrome headless; input keyboard nyata, tanpa teleport atau mutasi saldo.
- Kapasitas 8, Walk/Sit, pause, mobil menunggu, pembayaran berulang,
  save/reload, backup save rusak, recovery, dan pembelian bengkel diuji.
- Pada 1280×720: FPS p10 59,9, median 60,0; load sekitar 4,7 detik.
  Resize ke 1024×768 juga lulus.
- Web build berhasil: 0 error, **365 warning**, sekitar 136,1 MB, 692 detik.
  Warning belum dituntaskan; baseline sebelumnya 361 warning.
- Baseline browser lama memakai 1440×1000 sehingga FPS-nya tidak dapat
  dibandingkan langsung untuk mengklaim peningkatan performa.

Laporan, screenshot, dan penjelasan rinci:

- [Dokumentasi integrasi](Passengers-Gameplay/README.md)
- [Laporan browser](Passengers-Gameplay/main-map-browser-test.json)
- [Laporan Editor](Passengers-Gameplay/editor-checks.json)
- [Laporan build](Passengers-Gameplay/build-result.json)
- [Boarding](Passengers-Gameplay/boarding.png), [Onboard](Passengers-Gameplay/onboard.png)

## 6. Cara melanjutkan dan menguji

1. Periksa branch, status Git, scene aktif, serta koneksi Unity MCP terlebih dahulu.
2. Review hasil visual di MasterMap atau build browser sebelum mengubah aset lain.
3. Menu Unity: `MIKROLET > Passengers > Integrate Characters`, kemudian
   `MIKROLET > Passengers > Run Integration Checks`.
4. Build melalui alur `MasterMapBuild.BuildWeb` yang sudah ada. Untuk batch CLI,
   tutup Editor proyek yang sama terlebih dahulu.

```powershell
Set-Location C:\Users\lenovo\Documents\gamedev\mikrolet
# Jalankan build batch hanya saat Editor proyek ini tertutup.
powershell -ExecutionPolicy Bypass -File Tools/Build-Web.ps1 -Phase Main
# Server terminal terpisah; periksa port sebelum membuka server kedua.
node Tools/Serve-Web.cjs
# Saat server siap:
node Tools/Passengers-Browser-Test.cjs
```

Output build berada di folder saudara `C:\Users\lenovo\Documents\gamedev\MIKROLET-Web-Main`.
Preview dikonfigurasi pada `http://127.0.0.1:3300`; pastikan server masih aktif,
jangan menganggap proses dari sesi sebelumnya tetap berjalan.

## 7. Perbaikan crash yang perlu dipertahankan

Build sempat crash native karena utilitas preview memasang ulang scene aktif
sebagai global target pembuatan GameObject. Target itu menjadi tidak valid ketika
BuildPlayer mengganti scene. Solusi yang sudah berhasil:

- Preview kabin memakai `InstantiatePrefab(asset, previewScene)` secara eksplisit.
- Cleanup membersihkan target global dengan `ClearTargetSceneForNewGameObjects`;
  jangan memasang kembali hasil getter sebagai override global.
- `MasterMapBuild.BuildWeb` membersihkan target sebelum mulai.
- Lima utilitas import/verify/preview karakter di `Tools/` memakai cleanup yang sama.

## 8. Batas saat ini dan langkah berikutnya

- Transisi ambang pintu masih disembunyikan singkat; belum ada animasi pintu,
  naik tangga, IK kaki medan miring, atau interior kursi produksi lengkap.
- Routing lokal belum merupakan simulasi kerumunan penuh.
- Integrasi ini belum menambahkan lalu lintas, sistem BBM, minimap, UI final,
  atau suara. Jangan menyatakan seluruh Fase 4 selesai.
- Langkah terdekat yang disarankan: review visual pickup/drop-off dan posisi
  duduk bersama pengguna; kemudian kerjakan paket berikutnya sesuai prioritasnya.
- Tidak ada push atau merge otomatis. Pertahankan pekerjaan Blender pengguna
  dan pisahkan perubahan baru dari file sumber yang sudah dirty.
