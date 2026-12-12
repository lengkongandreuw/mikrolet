# MasterMap v3 — pelengkapan bangunan dan vegetasi

Pembaruan 13 Desember 2026: map aktif kini berisi 109 bangunan/fasilitas,
12 kendaraan parkir dan seluruh modul yang sebelumnya belum digunakan.
Lihat [laporan penempatan lanjutan](../RemainingAssets/README.md).
Angka 108 dan hasil pengujian di bawah mencatat snapshot v3 sebelum tambahan tersebut.

Peningkatan map utama berdasarkan masterplan pengguna: 10 kawasan tetap,
jalan 400 × 400 m, 13 halte, serta akses bengkel dan garasi dipertahankan.

## Hasil authoring

| Isi map | Sebelum | Sesudah |
| --- | ---: | ---: |
| Bangunan dan fasilitas rakitan | 52 | 108 |
| Tanaman | 123 | 1.083 |
| Varian vegetasi yang digunakan | 12 | 12, dengan pemakaian jauh lebih luas |
| Fasilitas BBM dari kit lengkap | 0 | 3 tingkat |

Tambahan terdiri dari 53 bangunan distrik dan 3 rakitan fasilitas BBM.
Perhitungan rakitan BBM adalah satu fasilitas per lokasi, bukan setiap dispenser
atau panel kanopi sebagai gedung tersendiri. Ada pula 54 penempatan furnitur
kota: bangku, lampu, dan tempat sampah.

- Terminal memperoleh bangunan layanan dan stasiun BBM besar dengan halaman,
  toko, kanopi, dispenser, bollard, dan utilitas; area antre/start tetap tersedia.
- Pasar memperoleh tambahan kios/ruko/los dan fasilitas BBM kecil.
- Sekolah memperoleh sayap bangunan tambahan dan taman tanpa mengisi lapangan.
- Permukiman memperoleh rumah/toko tambahan serta variasi vegetasi tropis.
- Civic, shopping, dan hotel memperoleh bangunan bertingkat, retail/cafe,
  variasi warna fasad/atap, serta ruang hijau.
- Bengkel memperoleh bangunan pendukung/parts; pintu bay, area preview dan
  staging tetap disisihkan dari penempatan baru.
- Rumah/garasi dan kawasan komunitas memperoleh pelengkap serta vegetasi;
  lapangan, fountain, jalan taman, dan driveway tetap dipertahankan.
- Pohon berkanopi, pohon ramping, kelapa pendek/tinggi, pisang, empat jenis
  semak, serta hedge lurus/sudut seluruhnya ditempatkan di map.

## Berkas dan integrasi

- Source lengkap yang dapat diedit di Blender:
  `SourceAssets/World/Prepared/MasterMap-v3/MIKROLET_MasterMap_400m_v3.blend`.
- Map v2 dan kit sumber tetap utuh; geometry tambahan saja diekspor ke
  `Assets/_Mikrolet/Art/Environment/WorldCompletion/WorldCompletion.fbx`.
- `WorldCompletion.json` menyimpan warna sRGB, collider, anchor kalibrasi,
  serta jumlah aset. Collider bangunan/trunk/lampu berada di layer 8.
- `WorldCompletionSetup.Apply()` memasang tambahan ke MasterMap yang sedang
  terbuka tanpa mengganti objek gameplay/HUD. Mesh digabung per material dan
  chunk 64 m. Ulangi setup melalui menu
  **MIKROLET > Main Map > Apply World Completion v3**.
- Builder map dan Web build memanggil setup ini; map ID runtime `MasterMap-v3`.
- `layout.json` mencatat penempatan baru terpisah dari baseline v2.
- Data minimap/peta kota diekspor ulang melalui `Tools/Export-Map-Data.cjs`:
  30 jalan, 10 distrik, 108 footprint bangunan dan map ID v3. Pemeriksaan HUD
  memakai jumlah bangunan dari manifest authoring, bukan konstanta v2.

## Validasi

Validasi Blender independen lulus 14 pemeriksaan. Integrasi Unity lulus:
565 render chunks tambahan, 2.060.512 segitiga tambahan, 644 collider tambahan,
spawn/13 halte tetap terbuka dan 21 actor penumpang tetap terpasang.
146 assertion penumpang dan 50 assertion HUD juga lulus. Pengulangan setup
mempertahankan tepat satu root tambahan dan scene tersimpan tidak dirty.
Fingerprint source memungkinkan rebuild memakai mesh gabungan yang sama.

Build Web berhasil: **0 error**, 354 warning, 225.686.200 byte (sekitar
226 MB), durasi 79,3 detik. Warning build belum dituntaskan pada pekerjaan ini.
**32/32 pemeriksaan browser lulus**, mencakup tiga perjalanan, 10 pembayaran
unik, pause/boarding, bengkel, recovery, save/reload, serta HUD/minimap/peta kota.
Tidak ada error runtime yang tercatat. Chrome headless pada 1280×720 mengukur
FPS p10 **59,9**, median **60,0**, 1.294 sampel; load sekitar **6,6 detik**.
Resize 1024×768 juga lulus. Pengujian memakai keyboard nyata dan telemetry baca
saja; tidak melakukan teleport atau mutasi uang untuk menyelesaikan perjalanan.

Lihat `independent-validation.json`, `unity-validation.json`,
`passenger-editor-checks.json`, dan hasil browser pada folder `Browser/`.
`validation.json` berisi jumlah aset dan pemeriksaan authoring.

- [Laporan browser](Browser/main-map-browser-test.json)
- [Laporan build](build-result.json)
- [Pickup pada browser](Browser/boarding.png)
- [Peta kota pada browser](Browser/HUD/city-map-1024x768.png)

Validasi independen membaca source Blender tersimpan, memeriksa kesesuaian
bounds bangunan, overlap, vertex tajuk tanaman terhadap bangunan/jalan/halte,
12 varian tanaman, UV/material, koordinat finite, dan ukuran rakitan BBM.
Jalan, stop dan anchor dibandingkan dengan data baseline v2.

Perbaikan selama authoring: rakitan library BBM harus menyalin `location`,
`rotation_euler`, dan `scale` secara eksplisit. `matrix_local` dari library
yang belum ditautkan ke scene belum dievaluasi dan sempat menumpuk komponennya.
Susunan diperbaiki serta halaman disediakan dengan menghapus empat tambahan
bangunan dan sebelas tanaman; kit BBM sumber tidak diubah. Tiga modul furnitur
baru dilengkapi UV box projection.

## Reproduksi

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 6 --python-exit-code 1 --python Tools/Complete-Master-Map.py
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 2 --python-exit-code 1 --python Tools/Verify-World-Completion.py
# Setelah build Unity dan preview server siap:
node Tools/World-Completion-Browser-Test.cjs
```

Builder kini menyalin TRS dengan benar sejak awal. Source hasil perbaikan saat
ini adalah snapshot yang tercatat pada `layout.json`; regenerasi dari baseline
dengan builder terkoreksi dapat menghasilkan susunan tambahan yang berbeda.
`Finalize-World-Completion.py` dan `Repair-World-Fuel-Placement.py` disimpan
sebagai utilitas migrasi snapshot awal, bukan langkah wajib setiap rebuild.

## Review dan batas

![Map lengkap](map-diorama.png)

Lihat pula `map-topdown.png`, `terminal-detail.png`, `residential-detail.png`,
`civic-detail.png`, dan `workshop-detail.png`.
Semua gambar tersebut berasal dari model Blender, bukan gambar konsep.

Model bergaya miniatur memakai material matte. Papan nama belum merupakan
branding final. Interior lengkap, fungsi transaksi BBM, traffic AI, dan UI final
tidak ditambahkan oleh pekerjaan lingkungan ini. Tidak ada klaim semua sistem
Fase 4 sudah selesai. Performa akhir berlaku pada mesin/resolusi pengujian,
bukan jaminan untuk seluruh perangkat.

Perubahan Blender kendaraan pengguna yang sudah dirty sebelum pekerjaan ini
tidak ditimpa atau disertakan ke commit lingkungan.
