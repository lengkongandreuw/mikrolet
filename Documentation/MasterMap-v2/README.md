# Master map v2 — bangunan referensi sudah ditempatkan

Map v2 memuat 47 penggantian bangunan yang sebelumnya memakai proxy kit dasar,
ditambah bangunan sudut pasar dan sayap akademik bertingkat. Total: 52 bangunan.
Tiga rakitan garasi dari kit sebelumnya dipertahankan karena sesuai kebutuhan.
Bangunan baru berasal dari 43 modul dalam `District-Buildings`, mencakup BLD-02,
BLD-03, BLD-04, BLD-05 dan BLD-06. Ini perakitan Blender aktual, bukan gambar konsep.

## Map yang dibuka berikutnya

`SourceAssets/World/Prepared/MasterMap-v2/MIKROLET_MasterMap_400m.blend`

Folder yang sama berisi `MIKROLET_MasterMap_400m.fbx` dan atlas VEH-01 1024 px
untuk ekspor statis. Map v1 masih disimpan sebagai versi sebelum penggantian.
Map ini sekarang menjadi scene utama Unity: `Assets/_Mikrolet/Scenes/MasterMap.unity`. Rincian integrasi dan bukti pengujian: `../MAIN-MAP-UNITY.md`.

## Pemasangan dan batas yang dijaga

- Jaringan jalan 400 × 400 m, 10 distrik, 13 bay dan seluruh anchor tetap sama
  dengan v1. Builder membandingkan hash data jalan, stop dan anchor.
- Pasar: dua los kering dan dua los basah terbuka, rak/counter/meja dagang,
  toko, serta corner provisions bertingkat. Yard loading tetap tersedia.
- Sekolah: dua sayap kelas dengan koridor, administrasi dengan menara jam,
  gerbang utama lengkung, pagar, noticeboard dan bendera. Sayap akademik baru
  memakai koridor bertingkat, atap logam dan tangga luar, plus portal kampus.
- Shopping/kantor: fasad kaca, kisi, balcony, portal dan perangkat atap. Cafe
  menghadap halaman dengan pergola serta meja/stool. Hotel memakai adaptasi
  kit modern karena sheet hotel khusus belum diberikan.
- Rumah/ruko/warung: fasad kayu/ochre, kanopi biru dan variasi corner shop.
- Bangunan diperiksa terhadap koridor jalan dan bay, serta terhadap bangunan
  lain. Tiga tanaman yang bersinggungan dengan arsitektur baru dihapus dari
  penempatan v2; sumber tanaman tetap utuh. Vegetasi akhir: 123 instance.
- Jalur masuk bengkel, garasi pribadi, terminal serta posisi kedua VEH-01 tidak
  dipindahkan. Roof/canopy/balcony ikut dihitung dalam bounds penempatan.

`layout.json` mencatat ID bangunan, style, referensi, root Blender, jumlah lantai,
ukuran dan clearance. `architecture_increment.replaced` memetakan nama lama ke
nama bangunan baru. Custom properties pada setiap root memuat provenance kit.

## Hasil review

- `map-diorama.png`: map lengkap dari kamera diorama
- `map-topdown.png`: seluruh distrik dan nomor bay
- `market-detail.png`, `school-detail.png`, `shopping-detail.png`: penempatan
  bangunan baru pada distrik sebenarnya, bukan template di luar map
- `fbx-validation.json`: pemeriksaan module placement di `.blend` serta impor
  ulang FBX map lengkap, skala 400 m, VEH-01 3,6 m, distrik dan anchor

Validasi Blender ini belum membuktikan jalur NPC/interior, radius belok kendaraan
atau performa browser. Map masih source statis yang mempertahankan shared mesh;
Integrasi awal Unity sudah menambahkan material URP, render chunks dan collider; LOD dan profiling produksi perlu
dikerjakan pada tahap integrasi. Papan nama masih polos, tanpa logo final.


Hasil ekspor mentah yang diukur: 4.863 mesh objects, 1.603.634 triangles
untuk seluruh instance terpasang, dan 2.375 pemakaian modul distrik. Angka ini
bukan jumlah geometri unik atau bukti budget browser telah tercapai.
