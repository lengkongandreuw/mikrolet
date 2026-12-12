# Paket 2 — UI final gaya B

Pengguna memilih B (Angkot Window Decals). Artwork dibuat dengan built-in
GPT Images, bukan UI yang digambar dengan kode, SVG atau Blender. Ini aset UI
terpisah untuk programmer; belum dipasang ke HUD atau scene gameplay.

## Hasil

**22 PNG RGBA** di `Assets/_Mikrolet/Art/UI/Phase4/`:

| Aset | Resolusi |
|---|---|
| Panel | 512 × 512 |
| Kartu garasi | 512 × 256 |
| Tombol normal / selected / disabled | 512 × 160 masing-masing |
| Keycap kosong | 128 × 128 |
| Gauge frame / fill | 512 × 96 masing-masing |
| Bingkai minimap bundar | 1024 × 1024 |
| Bingkai peta besar | 2048 × 1152 |
| 12 ikon player, stop, destination, garage, workshop, fuel, recovery, money, passenger, fuel level, condition, warning | 128 × 128 masing-masing |

Tidak ada teks/angka dalam aset final. Tanda seru ikon warning adalah simbol
peringatan. Bingkai peta memiliki pusat transparan; gambar jalan tidak dibuat.
Minimap di contoh Paket 1 hanya referensi gaya, bukan data map produksi.

Sumber asli GPT Images disimpan di `SourceAssets/UI/Phase4/Generated-B/`.
Prompt persis setiap aset, perbaikan panel yang awalnya transparan, dan
pengulangan ikon penumpang dicatat di `SourceAssets/UI/Phase4/prompts.json`.
Paket 1 dan kedua contoh gaya tetap disimpan.

## Persiapan raster dan validasi

`Tools/Prepare-Phase4-UI.ps1` dan `Phase4-Ui-Raster.cs` hanya menyiapkan bitmap
yang sudah dihasilkan: memangkas padding, membersihkan fringe putih/neon yang
menempel pada alpha dan speckle kecil, serta menyesuaikan resolusi. Kode tidak
membuat panel, ikon, stiker, dekorasi atau bentuk UI baru. Sumber AI tidak ditimpa.
Gambar perbandingan merupakan penyusunan ulang aset jadi untuk pemeriksaan.

- 22/22 dimensi cocok dengan tabel; ada piksel transparan dan piksel opaque.
- Sudut luar transparan; pusat minimap dan bigmap alpha 0.
- Pusat panel, kartu, tombol dan meter alpha minimal 250/255, tanpa lubang.
- Pemeriksaan fringe netral/neon pada tepi alpha menghasilkan 0 piksel terdeteksi
  per aset setelah persiapan; review visual juga dilakukan pada latar gelap.
- `icons-24px-comparison.png` menampilkan 12 ikon dan salinan **24 × 24 piksel
  aktual** pada latar terang/gelap. Ikon peta dibedakan lewat siluet dan warna;
  halte tujuan berwarna kuning. Ikon HUD navy ditujukan untuk panel krem.
- `ui-components-review.png` menampilkan semua komponen dasar.
- `ui-9slice-review.png` memeriksa sudut/dekorasi saat lebar panel ditambah.
  Tombol dan gauge mempertahankan tinggi sumber saat diperlebar; tekstur
  halus dapat terlihat memanjang pada bagian tengah yang di-stretch.

## Pengaturan Unity

Semua PNG telah diimpor melalui Unity MCP sebagai Sprite Single, Full Rect,
100 pixels per unit, sRGB, alpha dari input, alphaIsTransparency aktif,
Bilinear, Clamp, tanpa mipmap, NPOT scale None. WebGL memakai RGBA32
uncompressed agar ikon kecil tidak rusak oleh kompresi. Total file PNG sekitar
1,45 MiB; ini berbeda dari alokasi tekstur RGBA32 saat runtime.

`SourceAssets/UI/Phase4/ui-manifest.json` mencatat nama, lokasi, resolusi,
SHA256, hasil pemeriksaan dan batas **left/right/top/bottom dalam piksel**.
Urutan `TextureImporter.spriteBorder` Unity ialah **left, bottom, right, top**.
Semua `.meta` ikut disimpan. `ui-unity-validation.json` membuktikan dimensi,
Sprite, border, GUID dan pengaturan WebGL dari aset yang benar-benar diimpor.
Console diperiksa melalui MCP: **0 error**.

## Catatan untuk programmer

- Pakai Image Type Sliced untuk panel, kartu, tombol dan keycap. Pertahankan
  tinggi tombol 160 px pada skala referensi; ubah terutama lebarnya. Hindari
  ukuran di bawah jumlah border kiri+kanan atau atas+bawah.
- `ui_gauge_frame` memakai Sliced. Untuk `ui_gauge_fill`, pakai Image Type
  Filled, Horizontal, origin Left; border cadangan boleh diabaikan pada mode ini.
  Tempatkan fill dalam track dengan inset kira-kira 12 px horizontal dan
  12 px vertikal pada skala sumber. Persentase dan warna kondisi dikelola kode.
- `ui_minimap_frame` memakai Simple dan aspect ratio 1:1. Mask lingkaran untuk
  konten map perlu disediakan programmer; PNG rim bukan mask isi minimap.
- `ui_bigmap_frame` bisa Sliced. Jalan dan posisi marker harus berasal dari data
  world. Panah player mengarah +Y gambar (ke atas), lalu diputar sesuai heading.
- Teks dinamis, angka, state tombol, ukuran layar/responsif, keyboard focus,
  masking dan integrasi runtime belum dikerjakan dalam paket aset ini.
- Tidak mengubah Scripts, Editor, Scenes, Resources, prefab pemain, UserDrop
  atau References. Tidak ada prefab 3D baru pada Paket 2.

Paket 2 telah diserahkan melalui push atas izin pengguna. Increment Paket 3
berikutnya tersedia pada [laporan hatchback](Traffic/README.md), menunggu review
sebelum kendaraan lain dibuat.
