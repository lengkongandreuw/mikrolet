# Aset Fase 4 — Paket 0 dan pilihan gaya UI

Branch kerja: `fase-4-aset`. Pengguna telah mengizinkan push untuk penyerahan.
Panduan penerima: [Handover aset Fase 4](HANDOVER-FASE-4-ASET.md).

## Paket 0 — selesai

- Menjalankan ulang `Tools/Verify-Fuel-Station-Kit.py` dengan Blender 4.2 background.
- Hasil: passed; 21 modul, 16.172 segitiga library unik, maksimum 3.320 per modul.
- UV, unit scale/origin, luas face, vertex finite, file ekspor dan impor ulang tiga
  FBX rakitan diperiksa. Tidak membuat ulang atau mengubah model FUEL-01.
- Warna memakai material matte bersama, tanpa tekstur bitmap baru; maksimum
  delapan slot material dalam satu modul. Statistik setiap modul tercatat di
  `../Fuel-Stations/module-inventory.json`.
- Semua file kit yang sebelumnya belum dilacak, termasuk salinan referensi yang
  sudah ada, disimpan dalam commit lokal `8bea541`. Isi referensi tidak diubah.
- Bukti render tersedia di `../Fuel-Stations/`. Impor aset pom bensin ke Unity,
  collider dan penempatan scene bukan bagian langkah perapian Paket 0 ini;
  tidak ada perbandingan Unity baru dengan mobil pemain pada langkah ini.

## Paket 1 — B disetujui pengguna

Dua gambar layar bermain dibuat dengan **built-in GPT Images**, tanpa CLI
fallback, SVG, UI kode atau render Blender. Ini mockup persetujuan gaya, bukan
screenshot game atau sprite UI final. Teks/angka contoh menyatu dalam gambar
khusus mockup; sprite final Paket 2 kelak harus tanpa teks dan angka.

| Pilihan | Bentuk utama | Ciri pembeda |
|---|---|---|
| A — Painted Instrument Plate | Panel enamel biru tua terpadu | Bar indikator lurus, minimap persegi, keycap krem, baut kecil |
| B — Angkot Window Decals | Label krem terpisah | Meter busur, minimap bulat, aksen stiker kaca angkot, keycap biru |

Kedua gambar memakai HUD uang/penumpang/BBM/kondisi di kiri atas, minimap kanan
atas, kontrol tengah bawah, serta mikrolet dari belakang pada jalan kota tropis
dengan lalu lintas kiri. Review visual memeriksa posisi elemen, angka terbaca,
bahasa Inggris dan perbedaan struktur antara A/B.

- [Mockup A](../../SourceAssets/UI/Phase4/style-a-instrument-plate.png)
- [Mockup B](../../SourceAssets/UI/Phase4/style-b-window-decals.png)
- [Prompt lengkap keduanya](../../SourceAssets/UI/Phase4/prompts.json)

Keduanya beresolusi native 1672 × 941, rasio mendekati 16:9. Keduanya merupakan
mockup Paket 1; sprite final, transparansi dan bukti 24 px kini tersedia pada
Paket 2. Integrasi terhadap data minimap aktual tetap tugas programmer.
Tidak ada mesh/material 3D pada deliverable Paket 1; setiap pilihan satu PNG.

## Pemeriksaan Unity

Pembacaan Console Unity melalui MCP setelah penyimpanan mockup: **0 error**.
Tidak mengubah Scripts, Editor, Scenes, Resources, prefab pemain, UserDrop atau
isi sumber References. Mockup belum diimpor sebagai Sprite; tujuannya hanya
persetujuan gaya. Validasi Sprite hasil Paket 2 dicatat terpisah pada
`ui-unity-validation.json`.

Pengguna sudah memilih B. Paket 2 disiapkan berdasarkan pilihan tersebut:
lihat [laporan UI final](PACKAGE-2-UI.md), [perbandingan ikon 24 px](icons-24px-comparison.png),
dan [review komponen](ui-components-review.png). Paket 2 telah diserahkan melalui push atas izin pengguna.
Paket 3 kini berisi hatchback yang sudah disetujui serta [SUV, truk dan bus](Traffic/FLEET-REVIEW.md),
masing-masing tiga warna, prefab dan bukti validasi/perbandingan. Pengguna
meminta lanjut ke Paket 4: [karakter pertama](Characters/CHARACTER-01-REVIEW.md)
telah disetujui. [Pelajar, pekerja kantor dan ibu ke pasar](Characters/Variants/VARIANTS-REVIEW.md)
kini tersedia dengan rangka, Avatar dan tiga animasi bersama, prefab serta
pengukuran kaki. Paket 5 belum dikerjakan.
