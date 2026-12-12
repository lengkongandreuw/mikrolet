# Handover aset Fase 4 MIKROLET

Tanggal: 12 Desember 2026. Branch penyerahan: **`fase-4-aset`**.
Pengguna memilih UI **B — Angkot Window Decals** dan mengizinkan push branch.
Dokumen ini menyerahkan hasil aset kepada programmer gameplay.

Pembaruan 13 Desember 2026: seluruh 12 prefab traffic telah ditempatkan sebagai
kendaraan parkir statis. Modul lingkungan yang tersisa juga sudah dipakai;
lihat [hasil penempatan dan pengujian terbaru](../RemainingAssets/README.md).
Traffic AI belum ditambahkan. Status di bawah adalah riwayat penyerahan aset.

Integrasi penumpang berikutnya dikerjakan atas permintaan pengguna pada branch
`fase-4-penumpang`. Lihat [laporan integrasi 4D](../Passengers-Gameplay/README.md)
untuk 21 karakter, pickup/drop-off, delapan anchor kabin dan pengujian browser.
Status serta batas pekerjaan aset di bawah menjelaskan penyerahan aset sebelum
integrasi tersebut.

## Status penyerahan

| Paket | Status |
|---|---|
| 0 — Pom bensin FUEL-01 | 21 modul dan 3 rakitan tersedia; divalidasi ulang dan di-commit tanpa membuat ulang model |
| 1 — Pilihan gaya UI | Dua mockup GPT Images tersedia; pengguna memilih B |
| 2 — UI final B | 22 PNG RGBA selesai, diimpor ke Unity sebagai Sprite, beserta `.meta`, manifest dan bukti review |
| 3 — Kendaraan lalu lintas | Hatchback dan armada SUV/truk/bus tersedia; pengguna meminta lanjut ke Paket 4. Lihat `Traffic/FLEET-REVIEW.md` |
| 4 — Penumpang | Empat arketipe tersedia. Warga santai disetujui; pelajar (2.874 tri), pekerja kantor (2.828 tri) dan ibu ke pasar (2.965 tri) siap review. Semua berbagi 18 tulang, Avatar dan Idle/Walk/Sit. Lihat `Characters/Variants/VARIANTS-REVIEW.md` |
| 5 — Lampu lalu lintas / zebra cross | Belum dimulai; menunggu paket sebelumnya disetujui |

Commit aset utama:

- `8bea541` — kit pom bensin yang sudah divalidasi.
- `49d1072` — dua mockup UI dan prompt Paket 1.
- `242b8ed` — Sprite final B, 9-slice dan validasi Unity Paket 2.
- Commit setelahnya memuat catatan handover ini.

Branch bertumpu pada `master` lokal yang sudah berisi pekerjaan Fase 2–3 dan
pemisahan tanggung jawab kode/aset. Branch juga membawa commit dasar yang
belum ada di `origin/master` ketika penyerahan disiapkan. Tinjau seluruh diff
sebelum merge; jangan menganggap branch hanya berisi tiga commit aset di atas.
Tidak dilakukan merge atau push langsung ke `master` pada penyerahan ini.

## Mengambil hasil

Jalankan dari checkout proyek yang sesuai, setelah menyimpan pekerjaan lokal:

```powershell
git fetch origin
git switch fase-4-aset
git pull --ff-only
git lfs pull
```

Unity: **6000.6.3f1**, proyek `gamedev/mikrolet`.
Scene utama tetap `Assets/_Mikrolet/Scenes/MasterMap.unity`.
Jangan membuka proyek Unity lama di folder `bant`.
PNG, FBX dan `.blend` memakai Git LFS. Jika file yang diterima hanya berisi
pointer teks, selesaikan `git lfs pull` sebelum mengimpor/membuka aset.

## Lokasi file

| Kebutuhan | Lokasi dari root repo |
|---|---|
| UI final untuk Unity | `Assets/_Mikrolet/Art/UI/Phase4/` |
| Resolusi, border, checksum dan validasi PNG | `SourceAssets/UI/Phase4/ui-manifest.json` |
| Seluruh prompt GPT Images | `SourceAssets/UI/Phase4/prompts.json` |
| Sumber PNG AI sebelum persiapan teknis | `SourceAssets/UI/Phase4/Generated-B/` |
| Mockup gaya B yang dipilih | `SourceAssets/UI/Phase4/style-b-window-decals.png` |
| Blender pom bensin | `SourceAssets/World/Prepared/Fuel-Stations/MIKROLET_Fuel_Stations.blend` |
| FBX 21 modul pom bensin | `SourceAssets/World/Prepared/Fuel-Stations/FBX/` |
| FBX 3 rakitan pom bensin | `SourceAssets/World/Prepared/Fuel-Stations/Assemblies/` |
| Spesifikasi pembagian kerja | `Documentation/PROMPT-CODEX-ASET-FASE-4.md` |
| Prompt pekerjaan programmer | `Documentation/PROMPT-FASE-4.md` |

## Kontrak aset UI untuk programmer

| File | Resolusi | Cara pakai |
|---|---|---|
| `ui_panel` | 512 × 512 | Image Sliced |
| `ui_card` | 512 × 256 | Image Sliced; kartu katalog garasi |
| `ui_button_normal`, `ui_button_selected`, `ui_button_disabled` | 512 × 160 | Image Sliced; terutama ubah lebar, pertahankan tinggi referensi |
| `ui_keycap` | 128 × 128 | Alas kosong; label tombol berasal dari Unity |
| `ui_gauge_frame` | 512 × 96 | Frame Sliced |
| `ui_gauge_fill` | 512 × 96 | Image Filled / Horizontal / origin Left; inset sekitar 12 px dalam frame |
| `ui_minimap_frame` | 1024 × 1024 | Image Simple, aspect 1:1; programmer menyediakan mask lingkaran isi map |
| `ui_bigmap_frame` | 2048 × 1152 | Image Sliced; pusat transparan |
| 12 `icon_*` | 128 × 128 | Player, stop, destination, garage, workshop, fuel, recovery, money, passenger, fuel_level, condition, warning |

Semua aset tanpa teks/angka. Tanda seru pada warning adalah simbol.
HUD menggunakan bahasa Inggris; teks, angka dan label keyboard dikelola Unity.
Warna dasar: navy `#21304A`, blue `#2F7FC1`, cream `#F5E9C8`, yellow `#E8B04A`,
mint `#7FD1B2`, red `#D9534A`. Ikon HUD navy ditujukan untuk panel krem.

Import sudah disimpan di `.meta`: Sprite Single, Full Rect, 100 pixels per unit,
alpha dari input, alphaIsTransparency, sRGB, Bilinear, Clamp, tanpa mipmap,
NPOT None; WebGL RGBA32 uncompressed. Jangan menghapus `.meta` atau membuat
ulang GUID saat menghubungkan Sprite ke komponen gameplay.

Manifest menamai border **left/right/top/bottom** dalam piksel. Unity
`spriteBorder` memakai urutan **left/bottom/right/top**. Baca nilai manifest,
jangan menebak border dari nama file. Ukuran Sliced harus cukup untuk jumlah
border kedua sisi. Pertahankan tinggi sumber tombol/gauge saat diperlebar.
Tekstur halus pada area tengah dapat terlihat memanjang jika di-stretch ekstrem.

Panah `icon_player` mengarah ke atas dalam gambar. Rotasi mengikuti heading
kendaraan. Halte tujuan kuning harus tetap berbeda dari halte biasa krem.
Jalan minimap/bigmap harus digambar dari data world yang sebenarnya; tidak ada
gambar peta produksi dalam paket ini.

## Kit pom bensin

Tersedia grade eceran, kios kecil dan SPBU besar. Library unik: **16.172
segitiga**, maksimum **3.320 per modul**, UV tersedia, material matte bersama,
maksimum 8 slot material per modul, tanpa tekstur bitmap baru.

Asal Blender memakai meter, +Z atas dan -Y sisi pelayanan. FBX diekspor
-Z forward / +Y up. Periksa orientasi/scale sesuai importer Unity proyek.
Rakitan memiliki kanopi modular, dispenser terpisah, toko, perlengkapan
keselamatan dan fasilitas air/angin. Papan merek masih generik; branding final
memerlukan artwork GPT Images sesuai arahan proyek.

**Kit pom bensin masih source Blender/FBX.** Belum dibuat prefab Unity,
collider, titik interaksi, logika pengisian BBM atau penempatannya di map oleh
pekerjaan aset ini. Lihat [rincian kit](../Fuel-Stations/README.md).

## Bukti pemeriksaan

| Pemeriksaan | Hasil / bukti |
|---|---|
| Pom bensin | `Documentation/Fuel-Stations/validation.json`: passed, 21 modul, UV/origin/geometri dan impor ulang tiga FBX rakitan |
| Resolusi / alpha / checksum UI | `SourceAssets/UI/Phase4/ui-manifest.json`: 22/22 sesuai; pusat kedua frame map transparan |
| Ikon 24 px | [Perbandingan aktual di latar terang/gelap](icons-24px-comparison.png), sudah direview visual |
| Semua komponen | [Review UI](ui-components-review.png) |
| 9-slice | [Review peregangan](ui-9slice-review.png) |
| Impor Unity | `ui-unity-validation.json`: passed, 22 Sprite, dimensi, border, GUID dan WebGL sesuai |
| Console Unity | 0 error saat pemeriksaan Paket 2 |

Artwork sepenuhnya dibuat memakai **built-in GPT Images**. Script raster hanya
crop, resize, pembersihan fringe alpha dan penyusunan gambar bukti; tidak
menggambar desain UI. Sumber AI dipertahankan.

## Pekerjaan integrasi yang tersisa

1. Hubungkan Sprite ke HUD, katalog garasi dan state tombol dari kode milik
   programmer. Pisahkan teks dinamis dari artwork.
2. Hubungkan saldo, kursi, BBM dan kondisi ke state game; sediakan warning BBM.
3. Implementasikan minimap/bigmap dari data jalan aktual, mask bundar minimap,
   transform marker, heading pemain serta ikon tujuan yang aktif.
4. Uji layout responsif, kontras, keyboard focus, pause dan interaksi browser.
   Belum dilakukan uji WebGL gameplay baru untuk pemasangan UI ini.
5. Jika memakai kit pom bensin, impor model secara terpisah, buat prefab dan
   collider yang mempertahankan jalur masuk, lalu tempatkan lewat pekerjaan
   scene/gameplay yang memang diizinkan untuk programmer.
6. Review tiga variasi pada `Characters/Variants/VARIANTS-REVIEW.md`. Empat
   arketipe sekarang tersedia. Semua prefab mengacu ke Avatar dan controller
   karakter pertama di `Assets/_Mikrolet/Art/Characters/`; jangan memindahkan
   atau menghapus dependensi bersama ini. Belum terhubung ke pickup/drop-off.
   Walk berjalan di tempat: cocokkan perpindahan 0,20 m/detik pada animasi 1×.
   Sit belum memiliki transisi berdiri/duduk atau penyesuaian terhadap kursi
   mobil pemain. Sumber Blender menyertakan tekstur packed.

Paket 3 dan seluruh empat karakter Paket 4 disimpan sebagai commit lokal setelah
push penyerahan sebelumnya (`76c825d`). Belum dilakukan push baru untuk hasil
lanjutan ini. Perubahan lokal yang sudah ada pada
`SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend` dipertahankan dan
tidak dimasukkan ke commit pekerjaan aset lalu lintas/karakter.

Pekerjaan aset ini tidak mengubah `Scripts/`, `Editor/`, `Scenes/`, `Resources/`,
prefab mobil pemain, UserDrop atau isi referensi pengguna. Console bebas error
dan pemeriksaan aset bukan bukti seluruh integrasi gameplay/performa sudah selesai.
