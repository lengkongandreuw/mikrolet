# FUEL-01 — kit pom bensin modular

Sumber editable: `SourceAssets/World/Prepared/Fuel-Stations/MIKROLET_Fuel_Stations.blend`.
Referensi pengguna disimpan tanpa perubahan pada
`SourceAssets/World/References/Fuel-Station/FUEL-01-user-reference.png`.

## Tiga tingkat fasilitas

| Rakitan | Isi |
|---|---|
| `ASM_Fuel_Retail` — eceran | Rak kayu 16 botol, shelter seng, ember pasir, APAR |
| `ASM_Fuel_Small` — kecil | Kios terbuka, dispenser mini dan standar, island, papan harga, penunjuk masuk |
| `ASM_Fuel_Large` — besar | Kanopi 12 × 8 m, dua dispenser ganda, toko 6 × 4 m, papan harga, air/angin, APAR, bollard, speed hump |

Rakitan berada dalam collection terpisah. Semua komponen memakai linked mesh
ke library modul, sehingga geometri sumber dapat diperbarui sekali. Collection
library disembunyikan dalam viewport/render; aktifkan melalui Outliner untuk
mengedit modul di origin lokal. Collection review dan lampu tidak diekspor.

## 21 modul

- Rak botol dan shelter penjual eceran.
- Dispenser mini, standar, dan ganda; selang/nozzle/screen merupakan geometri.
- Kolom kanopi 4,6 m, panel kanopi grid 4 m dengan lampu bawah, dan lis perimeter terpisah.
- Kios terbuka 3 × 2,5 m dan toko 6 × 4 m.
- Papan harga, penunjuk masuk, serta titik air/angin dengan gauge dan selang.
- Kabinet APAR, ember pasir, bollard.
- Curb lurus 2 m, curb sudut 90°, speed hump 4 m.
- Island dispenser 3,4 m dan tile forecourt 4 × 4 m.

Satuan meter, Blender +Z atas, sisi pelayanan menghadap -Y. Tiap modul memiliki
origin lokal, UV, unit scale dan metadata referensi. Anchor tambahan disimpan
pada custom property `anchors_blender_xyz`; panel kanopi ditempatkan pada
Z=4,6 m. FBX diekspor -Z forward / +Y up. Periksa orientasi saat pemasangan di
Unity dengan pipeline impor proyek yang sudah ada.

FBX per modul tersedia di `Prepared/Fuel-Stations/FBX`; ketiga rakitan lengkap
di `Prepared/Fuel-Stations/Assemblies`. Library unik berjumlah 16.172 segitiga;
modul terberat 3.320 segitiga. Jumlah segitiga rakitan bertambah sesuai instance.
Lihat `module-inventory.json` untuk bounds dan anchor, `validation.json` untuk
hasil pemeriksaan geometri dan round-trip FBX.

## Tampilan dan cakupan

Gaya miniatur menggunakan warna matte bersama, bevel ringan, botol dan kaca
opaque. Teks Inggris generik dibuat sebagai geometri agar dapat dibaca dalam
review. Logo pada referensi tidak disalin; bidang merek tersedia untuk artwork
GPT Images yang disetujui pada increment branding. Kit ini tidak memerlukan
tekstur bitmap baru. Tidak ada logika pembelian bahan bakar atau collider Unity
yang ditambahkan pada increment pemodelan ini.

Lampu lalu lintas dan penyeberangan pada sheet referensi masuk kategori kit
jalan; belum termasuk dalam 21 modul fasilitas pom bensin ini.

Pratinjau: `fuel-kit-overview.png`, `retail-detail.png`, `small-detail.png`,
`large-detail.png` dan `large-front-detail.png` (sudut rendah untuk melihat
dispenser dan toko di belakang kanopi).

## Reproduksi dengan Blender 4.2

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 4 --python-exit-code 1 --python Tools/Build-Fuel-Station-Kit.py
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 2 --python-exit-code 1 --python Tools/Verify-Fuel-Station-Kit.py
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 4 --python-exit-code 1 --python Tools/Render-Fuel-Front.py
```

Builder memakai helper mesh dari `Build-District-Buildings.py`, tanpa mengubah
kit distrik atau scene map utama yang sudah tersedia.
