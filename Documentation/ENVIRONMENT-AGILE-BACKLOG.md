# Produksi lingkungan modular — backlog agile

Permintaan pengguna 2026-12-11 mengizinkan produksi kit bangunan dan tanaman
berdasarkan referensi yang sudah disimpan. Pekerjaan ini membuka jalur aset
lingkungan lebih awal; tidak mengubah status persetujuan gameplay Fase 3–4.
Produksi menggunakan Blender 4.2 dengan sumber editable dan ekspor FBX per modul.

## Cara kerja

Setiap sprint menghasilkan increment yang dapat ditinjau: model, contoh perakitan,
gambar hasil render model asli, hasil validasi, dan daftar pekerjaan berikutnya.
Umpan balik pada satu increment menjadi prioritas sprint selanjutnya. Sprint
merupakan paket hasil, bukan janji durasi kalender. Jangan menganggap seluruh
kota atau fitur garasi selesai hanya karena modelnya tersedia.

| Sprint | Hasil | Syarat selesai | Status |
|---|---|---|---|
| 1 — Dasar | BLD-01: 18 modul dasar rumah/warung/ruko/garasi; VEG-01: 12 variasi vegetasi; 4 contoh rakitan | Grid 2 m, pivot konsisten, UV, ekspor terpisah, validasi roundtrip, render ditinjau | Selesai; digunakan pada perakitan MasterMap v1 |
| 2 — Distrik | BLD-02 bangunan sudut, BLD-03 kios/los/counter, BLD-05 kelas/koridor/gerbang | Pakai ulang grid/material sprint 1; satu rakitan pasar dan sekolah; bukaan akses benar | Arsitektur iterasi awal dibuat dan dipasang di MasterMap v2 |
| 3 — Modern | BLD-04 pertokoan modern, BLD-06 sekolah elit; varian fasad/atap/warna | Kit kaca opaque/stylized hemat, contoh rakitan, batas kompleksitas terukur | Arsitektur iterasi awal dibuat dan dipasang di MasterMap v2 |
| 4 — Unity dan browser | Prefab terpisah, material URP bersama, collider sederhana, LOD sesuai ukuran layar, area uji | Sambungan dan skala di Unity, kamera game, uji build/browser dengan kendaraan, frame/memory profiling | Integrasi awal MasterMap utama selesai; LOD dan profiling produksi tersisa |

## Kontrak modul sprint 1

Prioritas berikutnya diubah oleh permintaan pengguna menjadi perakitan MAP-01
di Blender dengan model yang sudah tersedia. Increment map dicatat pada
`MasterMap-v1/README.md`: 10 kompleks, 13 bay, source Blender dan ekspor statis.
Permintaan lanjutan menghasilkan kit distrik BLD-02–06 dan penempatan pada
`MasterMap-v2/README.md`: 43 modul baru, 47 penggantian bangunan, serta dua
bangunan tambahan. Arsitektur awal sprint 2–3 tersedia; texture polish, interior
tetap pekerjaan berikutnya. Integrasi gameplay awal kini tersedia di `MasterMap.unity`; lihat `MAIN-MAP-UNITY.md`.

- Meter; Blender +Z atas dan -Y depan; ekspor FBX -Z forward/+Y up.
- Bay dinding 2 m, tinggi 3 m, tebal 0,18 m. Sudut origin berada di
  pangkal kiri garis tengah dinding. Jendela dan pintu memakai origin bay yang sama.
- Tile lantai 2 × 2 m, tebal 0,18 m; origin sudut bawah. Dinding rakitan berdiri
  pada z=0,18. Gable roof 4 m span × 2 m panjang; origin pada pangkal kiri
  bidang pemasangan, ditaruh pada z=3,18 untuk satu lantai.
- Panel sambungan lurus tidak diberi bevel pada ujung agar tidak berongga.
  Detail/trim memiliki bevel lembut. Tiang sudut menutup pertemuan dinding.
- Hedge lurus 2 m; ujung flush. Hedge sudut memiliki anchor start/end/return.
  Pohon dan semak memakai origin di pangkal tanah. Akar boleh sedikit tertanam.
- Library berada pada origin lokal masing-masing dan disembunyikan dari render.
  Rakitan menggunakan linked mesh, sehingga revisi geometri modul ikut diterapkan.
- Batas awal per modul: bangunan 6.000 triangles, vegetasi 4.500 triangles.
  Angka aktual dan anchor tercatat pada `Environment-Sprint1/module-inventory.json`.
  Batas ini bukan bukti budget seluruh dunia/browser sudah tercapai.
- Semua foliage adalah geometri opaque; tidak memakai kartu alpha. Jendela
  memakai material opaque bergaya miniatur. UV tersedia untuk pengembangan atlas.
- Material matte bersama memakai 14 warna. Sprint berikutnya perlu mengurangi
  jumlah material/draw call melalui atlas atau strategi vertex color saat integrasi.
- Bukaan garasi dibuat dari dua jamb dan lintel; shutter raised/closed terpisah.
  Jangan menggunakan satu box collider penuh yang menutup passage.

## Kebutuhan gambar dan GPT Images

Sprint 1 memakai warna material serta detail geometri, sehingga tidak memerlukan
tekstur gambar tambahan. GPT Images digunakan jika dibutuhkan untuk stiker/signage
fiktif, variasi plester/atap atau atlas dekorasi pada sprint berikutnya. Gambar hasil
AI harus dicatat prompt/provenance-nya, dibersihkan dari pencahayaan perspektif,
ditinjau tile/UV dan dibatasi resolusinya sebelum dipakai. Papan nama sprint 1
sengaja masih polos. Final UI dan logo tetap mengikuti aturan GPT Images proyek.

## Reproduksi dan review

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 6 --python Tools/Build-Environment-Sprint1.py
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --python Tools/Verify-Environment-Sprint1.py
```

Sumber: `SourceAssets/World/Prepared/Environment-Sprint1/MIKROLET_Environment_Sprint1.blend`.
Ekspor: subfolder `FBX/`, satu file per modul, tanpa studio/rakitan review.
Render dan laporan: `Documentation/Environment-Sprint1/`.

Review menilai siluet dari kamera diorama, proporsi mikrolet terhadap bangunan,
variasi tanaman dan keterbacaan detail. Detail weathering, interior lengkap,
animasi tanaman, prefab Unity dan produksi seluruh 10 kompleks masih backlog.
Referensi asli tidak diubah. `CityVehicle` disimpan sebagai scene lama; `MasterMap` kini menjadi scene utama.
