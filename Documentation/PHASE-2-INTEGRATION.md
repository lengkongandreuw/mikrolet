# Fase 2 — pemilihan dan integrasi model mikrolet

## Lingkup

Permintaan pengguna: periksa model yang telah diberikan, pilih kandidat paling siap, impor ke Unity, ganti kendaraan placeholder, dan pastikan gameplay Fase 1 tetap berfungsi. Pekerjaan ini mencakup integrasi model dan regresi tiga perjalanan. Gate Fase 2 penuh tetap membutuhkan varian part serta pembuktian swap yang dijelaskan pada bagian batas pekerjaan.

## Perbandingan kandidat

Kelima FBX dibaca menggunakan Blender 4.2. Geometri, UV, material, tekstur, dimensi dan komponen tersambung dicatat dalam `phase2-model-inspection.json`. Preview render tersimpan di `VehiclePreviews/`.

| Kandidat | Triangle | Mesh awal | Komponen geometri terpisah | Tekstur ditemukan | Keputusan |
|---|---:|---:|---:|---|---|
| `microlet 1.fbx` | 10.057 | 1 | 55 | Tidak ada referensi image material saat impor | Disimpan sebagai sumber tambahan |
| `microlet_1.fbx` — VEH-01 | 10.057 | 1 | 55 | Atlas 4096 × 4096 | **Dipilih** |
| `tripo_convert_c77dacec-...fbx` — VEH-02 | 9.799 | 1 | 109 | Atlas 2048 × 2048 | Alternatif retro, belum diintegrasikan |
| `tripo_convert_4bb4de9a-...fbx` — VEH-03 | 9.878 | 1 | 45 | Atlas 2048 × 2048 | Alternatif bentuk lebih panjang; preview memperlihatkan artefak bidang kaca/interior |
| `tripo_convert_df8cb370-...fbx` — VEH-04 | 10.628 | 1 | 36 | Atlas 2048 × 2048 | Alternatif modern; preview memperlihatkan bagian kaca/interior yang perlu perapian |

VEH-01 dipilih karena bentuk mikrolet kompaknya sesuai arah kendaraan awal, UV/tekstur dapat ditemukan, empat roda merupakan komponen geometri terpisah, dan jumlah triangle memenuhi target awal PRD 5–12k. Pemilihan ini bukan berarti seluruh geometri atau modularitasnya sudah menjadi aset final produksi.

## Persiapan Blender

Sumber asli dan arsip tetap utuh. `Tools/Prepare-Vehicle-VEH01.py` menghasilkan:

- Sumber editable dan tekstur packed: `SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend`.
- FBX kerja: `Assets/_Mikrolet/Art/Vehicles/VEH01/Mikrolet_VEH01.fbx`.
- Tujuh mesh: Body_Atlas, RearBumper_Stock, Roof_Stock dan empat roda.
- Pivot roda di pusat bounding box masing-masing roda.
- Anchor referensi depan/belakang, bumper, roof dan side skirt untuk pekerjaan berikutnya.
- Panjang acuan 3,6 meter, ground-level placement, canonical Blender -Y forward/+Z up; orientasi final Unity diperiksa lewat reference anchors.

Pemisahan memakai komponen loose yang sudah ada. Jumlah triangle sebelum dan sesudah sama, **10.057**, tanpa decimation atau pemotongan UV. Body menyimpan komponen lain yang belum perlu dipisahkan. Laporan persiapan ada di `phase2-preparation.json`.

## Integrasi Unity

Scene baru: `Assets/_Mikrolet/Scenes/CityVehicle.unity`.

Prefab terhubung: `Assets/_Mikrolet/Prefabs/Vehicles/Mikrolet_VEH01.prefab`.

Model mengganti mesh dan roda placeholder. Root memakai Rigidbody kinematic, collider sederhana, controller mengemudi, recovery dan delapan anchor kursi yang sama. Penumpang onboard ditempatkan di dalam volume kendaraan. Fase 0 dan Fase 1 tetap memiliki scene sumber masing-masing.

| Pemeriksaan impor | Hasil |
|---|---|
| Triangle mesh kendaraan | 10.057 |
| Mesh renderer | 7, berbagi satu material atlas |
| Roda terpisah | 4 |
| Panjang × lebar × tinggi | Sekitar 3,600 × 2,031 × 2,109 m, termasuk detail luar |
| Arah depan | +Z, dot dengan reference forward = 1,0 |
| Collider kendaraan | 1 BoxCollider; tidak ada mesh collider dinamis |
| Anchor kursi | 8 |
| Material | URP Lit, atlas opaque, smoothness ringan |
| Batas impor tekstur | 1024 px, mipmap aktif; JPG sumber 4096 px dipertahankan |

`ImportedWheelAnimator` memberi yaw steering pada dua roda depan dan rolling berdasarkan kecepatan/radius. Animasi ini terpisah dari logika gerakan kendaraan; handling Fase 1 tidak diganti. Sumber inspeksi tersedia pada `phase2-unity-validation.json`.

## Pemeriksaan gameplay

Sebelum build, 13 assertion transaksi/FSM Fase 1 dijalankan kembali. Tes browser memakai script perjalanan yang sama dengan `MIKROLET_TEST_PHASE=2`; tes tambahan memastikan telemetry melaporkan VEH-01 dan 10.057 triangle sehingga build yang diuji memakai model impor.

Rute regresi:

| Rute | Penumpang | Pendapatan yang diharapkan | Saldo yang diharapkan |
|---|---:|---:|---:|
| Terminal → School | 8 | Rp24.000 | Rp34.000 |
| School → Market | 1 | Rp4.000 | Rp38.000 |
| Market → Terminal | 1 | Rp5.000 | Rp43.000 |

**Hasil aktual: lulus.** Ketiga rute menghasilkan saldo sesuai tabel, 10 receipt ber-ID unik dan saldo akhir Rp43.000. Tes juga lulus untuk kemudi, pickup saat bergerak, kapasitas penuh dan kursi unik, tujuan salah, pause, recovery, input E berulang, resize serta reload sesi baru. Exception runtime, error console dan kegagalan request jaringan masing-masing 0.

Chrome 158.0.8127.108 headless memakai input keyboard nyata. Waktu player siap dari server lokal 5.567 ms. Sepuluh sampel setelah perjalanan: rata-rata 59,98 FPS, minimum 59,97 FPS. Hasil lengkap tersedia di `phase2-browser-test.json` dan screenshot `phase2-three-journeys.png`.

Build final berhasil dengan 0 error dan 0 warning, durasi sekitar 243,7 detik. Folder distribusi berisi 17 file, total 44.994.311 byte tanpa kompresi. `BuildReport.summary.totalSize` Unity mencatat angka berbeda sebesar 82.892.782 byte; ukuran folder aktual menjadi acuan distribusi. Hasil build ada di `phase2-build-result.json`; manifest ukuran ada di `phase2-web-output-size.json`.

## Batas pekerjaan dan gate modular

- **Belum ada dua varian velg dan dua bumper alternatif.** Part swap, clipping saat swap dan inventory/equip belum diuji. Bumper depan masih menyatu dengan body; hanya anchor yang disiapkan. Karena itu, gate Fase 2 modular-production penuh belum dinyatakan lulus oleh integrasi ini.
- Kaca sumber memakai tampilan pada atlas opaque. Belum ada material kaca transparan atau interior final terpisah.
- Belum ada LOD, traffic, kota final, garage UI atau save permanen. Reload tetap memulai sesi baru, sesuai prototipe Fase 1.
- Regresi browser memakai Chrome lokal dan input keyboard otomatis. Sampel FPS bukan uji rute 10 menit, lintas browser, atau jaminan performa game lengkap.
- Unity 6000.6.3f1 yang sudah terpasang tetap digunakan. Pemilihan LTS produksi masih mengikuti catatan sebelumnya.

## Reproduksi

1. Untuk membuat ulang FBX, jalankan Blender dengan `--background --factory-startup --python Tools/Prepare-Vehicle-VEH01.py` dari proyek.
2. Dengan proyek terbuka di Unity, gunakan `MIKROLET > Phase 2 > Import Vehicle and Create Scene` atau `Build Web`. Menu dijalankan pada editor yang sama agar proyek tetap terbuka untuk pengguna.
3. Untuk build CLI, tutup instance proyek terlebih dahulu, lalu jalankan `Tools/Build-Web.ps1 -Phase 2`.
4. Jalankan `node Tools/Serve-Web.cjs`; preview otomatis memilih build Fase 2 jika tersedia.
5. Dengan server aktif, set environment variable `MIKROLET_TEST_PHASE=2`, lalu jalankan `node Tools/Phase1-Browser-Test.cjs`.

Output Web berada pada folder saudara `MIKROLET-Web-Phase2`.

Referensi teknis: [Blender FBX import](https://docs.blender.org/api/main/bpy.ops.import_scene.html), [Unity material import mode](https://docs.unity3d.com/cn/6000.0/ScriptReference/ModelImporter-materialImportMode.html).
