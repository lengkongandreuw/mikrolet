# Integrasi gameplay penumpang — Fase 4D

Branch kerja: `fase-4-penumpang`, berasal dari branch aset yang berisi empat
karakter. **Selesai untuk review: 146 assertion Editor dan 28/28 pemeriksaan
browser lulus**, tiga perjalanan dengan 10 pembayaran unik dan 0 error runtime.
FPS p10 **59,9**, median **60,0** pada 1280×720; waktu muat sekitar 4,7 detik.
Resize 1024×768 juga lulus. Unity tetap membuka MasterMap.

Build Web baru berhasil: **0 error**, 365 warning, sekitar 136,1 MB, durasi
692 detik. Warning build belum dibereskan sebagai bagian integrasi ini;
baseline sebelumnya memiliki 361 warning. Lihat [laporan build](build-result.json)
dan [hasil browser](main-map-browser-test.json).

![Pickup di browser](boarding.png)

## Perilaku

- 21 kapsul di MasterMap diganti prefab warga santai, pelajar, pekerja kantor
  dan ibu ke pasar. Ukuran root tetap 1; penempatan memakai telapak, bukan
  titik tengah kapsul. Antrean diproyeksikan ke permukaan map.
- Waiting memakai Idle. Boarding/Exiting memakai Walk pada jalur lokal yang
  menghindari kendaraan dan obstacle, diselingi antrean pintu. Onboard memakai
  Sit pada delapan anchor kabin baru; karakter mengikuti kendaraan.
- Kecepatan jalan 0,8 m/detik; playback Walk 4× sesuai kalibrasi klip 0,2 m/detik,
  agar perpindahan karakter sesuai langkah. Tidak memakai root motion.
- Mobil berhenti selama proses naik-turun. Pause dan layar karier membekukan
  timer serta animasi. Collider penumpang aktif saat menunggu/berjalan, nonaktif
  di kabin dan selama transisi ambang pintu.
- Pintu menggunakan perpindahan tersembunyi singkat 0,18 detik antara posisi
  luar dan kursi. Belum ada animasi buka pintu atau naik tangga; karakter tidak
  dianimasikan berjalan menembus panel bodi.
- Bila jalur terhalang, pickup/drop-off ditolak dengan pesan agar pemain
  memberi ruang. Transaksi tidak dijalankan untuk drop-off yang ditolak.
- Model dan controller animasi bersama yang disetujui tetap digunakan.

## Status dan uang

`PassengerSession` menerima callback durasi berjalan; default .45 detik
dipertahankan untuk scene prototipe lama. Reservasi kursi tetap dimulai pada
Boarding. Penumpang baru menunggu semua Exiting selesai sebelum boarding.
Pembayaran tetap melalui `EconomyLedger.CreditOnce`; state berubah menjadi
Exiting sebelum kredit. Tidak ada perubahan rumus tarif atau format save.

Anchor baru berada pada x ±0,34, lantai kabin y 0,76, empat baris z
0,42 / -0,13 / -0,68 / -1,23 relatif terhadap mobil. Anchor kursi lama dan
sumber Blender kendaraan pengguna tidak diubah. Layer 10 `Passengers`
ditambahkan hanya pada mask obstacle kendaraan MainMap; default scene lama
tetap layer 8.

## Pemeriksaan dan pengulangan

- `editor-checks.json`: 146 assertion, termasuk batas state/uang, jalur
  mengitari bodi, route terblokir, 21 karakter/4 arketipe dan **32 pose kabin**
  (empat model × delapan kursi), menggunakan vertex skin sebenarnya.
- Setup dijalankan dua kali; jumlah actor tetap 21 dan isi scene identik.
- `baseline-browser.json`: 21 regresi lulus pada build kapsul yang tersedia,
  sebelum kode integrasi diubah. Baseline memakai 1440×1000; FPS p10 sekitar
  27,1 pada komputer ini. `baseline-build.json` adalah laporan build sebelumnya,
  bukan klaim build baru pada langkah baseline.
- `main-map-browser-test.json` pada folder ini: hasil pengujian karakter baru,
  seluruh assertion lama ditambah animasi, pause saat berjalan, mobil menunggu,
  delapan posisi Sit, pembayaran berulang saat Exiting, dan target FPS p10 30
  pada 1280×720. Resize 1024×768 turut diperiksa. Telemetry hanya dibaca;
  mobil dikemudikan memakai keyboard, tanpa teleport atau perubahan saldo.
- Screenshot `boarding.png`, `onboard.png`, `dropoff-*.png` dan
  `main-map-browser.png` berasal dari build browser saat pengujian.

Menu: **MIKROLET > Passengers > Integrate Characters** lalu
**Run Integration Checks**. Setup juga dipanggil oleh pembuatan ulang map dan
`MasterMapBuild.BuildWeb`, sehingga rebuild tidak mengembalikan kapsul.

Build lewat menu utama Unity, atau ketika Editor tertutup:

```powershell
powershell -ExecutionPolicy Bypass -File Tools/Build-Web.ps1 -Phase Main
node Tools/Serve-Web.cjs
node Tools/Passengers-Browser-Test.cjs
```

Preview memakai **http://127.0.0.1:3300**. Hasil Web berada di folder saudara
`MIKROLET-Web-Main`, tidak di-commit.

## Perbaikan utilitas preview

Build awal memicu crash native saat Unity membuat scene baru. Pemeriksaan
preview sebelumnya mengembalikan hasil `GetTargetSceneForNewGameObjects()`
sebagai override global, padahal nilai bawaan itu adalah scene aktif. Saat
scene tersebut diganti, override menjadi tidak valid. Pemeriksaan kabin kini
memakai parameter scene eksplisit pada `InstantiatePrefab` dan membersihkan
override, bukan memasang kembali scene aktif. Build juga membersihkan target
sebelum memulai. Lima script pembantu preview/import di `Tools/` diperbaiki
dengan cleanup yang sama.

## Batas

Belum menambahkan lalu lintas, BBM, minimap, UI final, suara, IK kaki untuk
medan miring, animasi naik tangga, atau pintu yang dapat dibuka. Jalur lokal
bukan simulasi kerumunan penuh. Uji kabin memakai envelope interior; peninjauan
visual lanjutan tetap berguna karena mobil sumber tidak memiliki interior
kursi produksi lengkap. Scene lama tetap memakai jalur presentasi kapsul.

Perubahan Blender `SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend`
yang sudah ada sebelum pekerjaan ini dipertahankan dan dikecualikan dari commit.
Penyerahan berupa commit lokal; tidak ada push tanpa permintaan pengguna.
