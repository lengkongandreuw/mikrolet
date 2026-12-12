# Penempatan aset yang sebelumnya belum digunakan

13 Desember 2026. Scene utama tetap `Assets/_Mikrolet/Scenes/MasterMap.unity`,
map ID `MasterMap-v3`. Seluruh aset dalam daftar audit terakhir telah dipasang.
Kendaraan umum berfungsi sebagai kendaraan parkir statis, dengan collider;
sistem lalu lintas bergerak tidak ditambahkan pada pekerjaan penempatan ini.

## Kendaraan

| Kawasan | Prefab yang terpasang |
| --- | --- |
| Terminal, lapangan parkir/antre | `TRF_Bus_Mint`, `TRF_Bus_Cream`, `TRF_Bus_Rose` |
| Pasar, area bongkar muat | `TRF_BoxTruck_Mint`, `TRF_BoxTruck_Sand`, `TRF_BoxTruck_Coral` |
| Civic/kantor, parkir pengunjung | `TRF_SUV_Mint`, `TRF_SUV_Sand`, `TRF_SUV_Rose` |
| Pertokoan, sisi area parkir | `TRF_Hatchback_Mint`, `TRF_Hatchback_Sand`, `TRF_Hatchback_Coral` |

Semua 12 prefab warna dipakai. Mesh, UV, ukuran dan material bersama kendaraan
dipertahankan. Collider sederhana dipasang pada wrapper scene di layer 8;
tidak menambahkan Rigidbody atau mengubah prefab sumber. Batas render mencakup
spion dan roda. Jarak batas visual kendaraan dari tepi jalan paling kecil
sekitar 3,68 m; penempatan tidak berada di lajur kendaraan.

Geometri statis tambahan digabung per kawasan/material: **93 renderer sumber
menjadi 14 renderer aktif**, dengan jumlah tetap **34.772 segitiga**. Renderer
prefab sumber disembunyikan pada instance scene; model, collider individual,
UV dan shared material dipertahankan. Pembacaan mesh untuk bake memakai API
Editor, sehingga flag Read/Write pada FBX kendaraan tidak perlu diubah.
Mesh hasil bake disimpan sebagai aset biner melalui Git LFS pada `RemainingAssets/Generated`.

## Modul bangunan dan SPBU

Sepuluh modul dasar dirakit menjadi kios persediaan/penyimpanan 4 × 4 m di
kawasan bengkel, memakai mesh yang sudah tersedia:

- `BLD_WallDoorway_2m`, `BLD_WallShopOpening_2m`, `BLD_DoorTimber_1m`.
- `BLD_RoofFlat_2x2m`, `BLD_Parapet_2m`, `BLD_Railing_2m`.
- `BLD_Awning_2m`, `BLD_ShutterClosed_4m`, `BLD_Step_2m`, `BLD_SignBlank_2m`.

Kios memakai lantai/kolom/dinding tambahan dari kit yang sama. Lokasi pusatnya
di Unity sekitar `(-8, 134)` pada bidang XZ, terpisah dari interaksi bengkel dan
jalur menuju bay servis. Papan nama masih kosong untuk branding berikutnya.

`FUEL_CurbCorner_90deg` dipasang sebagai pembatas sudut di halaman SPBU besar
terminal, sekitar `(71,3, -23,8)` XZ. Posisi akhirnya masuk ke halaman, menjauhi
tepi jalan. Tidak ada tanaman atau bangunan lama yang dipindah/dihapus.

Total bangunan/fasilitas sekarang **109**: 108 sebelumnya + 1 kios pendukung.
Tanaman tetap **1.083**. Minimap/peta kota telah diperbarui menjadi 109 footprint.

## Pemeriksaan

- `placements.json`: koordinat, ukuran, bounds dan jarak tepi jalan untuk
  seluruh 14 penempatan (12 kendaraan, 1 kios, 1 curb).
- `access-checks.json`: **8.235 sampel koridor kendaraan**, tengah dan kedua
  sisi jalan, tanpa pelanggaran. Memeriksa jalur penumpang, pendekatan garasi,
  12 prefab unik, collider statis, seluruh 11 modul yang diminta dan 21 actor.
- `blender-placement-validation.json`: 14 penempatan pada Blender dicocokkan
  terhadap bounds Unity; deviasi maksimum kurang dari **0,03 mm**.
- `module-coverage.json`: setelah map lengkap dibuka di Blender, tidak ada
  modul tersisa yang belum digunakan dari Environment Sprint 1 (30 jenis),
  District Buildings (43 jenis), maupun Fuel Stations (21 jenis).
- `passenger-checks.json`: 146 assertion penumpang lulus.
- `hud-checks.json`: 50 assertion HUD/minimap lulus.
- Setup diulang dan tetap menghasilkan satu root tambahan; scene tersimpan
  tidak dirty setelah selesai.

Pemeriksaan akses garasi menguji collider tambahan. Mobil pajangan statis
bengkel yang sudah ada memang berada di pusat pad preview dan dipertahankan.
Pengujian browser/build terbaru disimpan pada folder `Browser/` dan
`build-result.json` setelah selesai.
Build final berhasil: **0 error**, 354 warning, 227.365.002 byte (sekitar
227 MB), durasi 95,8 detik. Warning bukan klaim sudah dituntaskan.

**32/32 pengujian browser final lulus**, tiga perjalanan dan 10 pembayaran unik,
tanpa error runtime atau tabrakan pada rute tes. Setelah penggabungan renderer,
FPS p10 **59,96** dan median **60,00** pada 1280×720 (1.275 sampel). Load sekitar
8,9 detik; resize 1024×768, bengkel, recovery dan save/reload juga lulus.
Angka ini berasal dari mesin pengujian lokal, bukan jaminan semua perangkat.

- [Hasil browser final](Browser/main-map-browser-test.json).
- [Pickup dan bus pada build browser](Browser/boarding.png).
- [Laporan build](build-result.json).

Skrip tes rute juga diperbaiki: pembulatan parameter split sebelumnya bisa
melepaskan titik proyeksi dari graph pada batas setengah milimeter. Anchor kini
dilekatkan ke node graph dalam toleransi 2 mm; 25 variasi submilimeter diuji
pada `route-test-regression.json`. Pengemudian tetap memakai keyboard nyata,
tanpa teleport atau mutasi saldo untuk menyelesaikan perjalanan.
Hasil sebelum penggabungan renderer disimpan terpisah pada
`browser-before-static-batching.json`; nama file ini merupakan riwayat
pemeriksaan awal. Optimasi final memakai penggabungan mesh eksplisit, bukan
mengaktifkan static batching global proyek.

## Pemakaian dan source

- Root Unity: `MasterMap / Previously Unused Assets`.
- Menu setup: **MIKROLET > Main Map > Place Remaining Assets**.
- Menu verifikasi: **MIKROLET > Main Map > Check Remaining Asset Access**.
- Setup dan pemeriksaan akses ikut alur build Web utama; rerun tidak
  menggandakan kendaraan. Import ulang model hanya dilakukan jika diperlukan.
- Posisi bersumber dari daftar kandidat pada `RemainingAssetPlacement.cs`.
  Untuk revisi, ubah kandidat lalu jalankan setup, ekspor minimap dan mirror
  Blender. Pemindahan transform sumber memerlukan bake ulang. Traffic bergerak
  berikutnya sebaiknya memakai prefab asli; kelompok hasil bake ini tetap parkir.
- Source rakitan modul: `SourceAssets/World/Prepared/RemainingAssets/MIKROLET_Remaining_Modules.blend`.
- Source map lengkap: `SourceAssets/World/Prepared/MasterMap-v3/MIKROLET_MasterMap_AllAssets.blend`.
- Model pertukaran untuk Unity: `Assets/_Mikrolet/Art/Environment/RemainingAssets/`.
- `Tools/Prepare-Unused-Asset-Assemblies.py` merakit modul sumber yang ada.
- `Tools/Mirror-Remaining-Assets-Blender.py` mencerminkan koordinat penempatan
  Unity ke source map baru dan membuat render review.
- `node Tools/Export-Map-Data.cjs` memperbarui footprint minimap setelah setup.
- `node Tools/Remaining-Assets-Browser-Test.cjs` menjalankan regresi browser.

Map v3 sebelumnya, kit sumber dan perubahan lokal Blender kendaraan pengguna
dipertahankan. Tidak ada push atau merge yang dilakukan oleh pekerjaan ini.

![Bus pada parkir terminal](terminal-parking.png)

Lihat pula `market-loading.png`, `civic-parking.png`, `shopping-parking.png`,
`workshop-kiosk.png`, serta `map-diorama.png`. Gambar ini adalah render model
Blender yang posisinya telah dicocokkan dengan Unity.
