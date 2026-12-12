# Paket 3 — SUV, truk boks dan bus kecil

Status: **ketiga jenis kendaraan selesai sebagai aset untuk review**.
Pengguna mengizinkan kelanjutan dari hatchback ke SUV dan kendaraan lainnya.
Paket karakter/animasi belum dimulai.

## Hasil terukur

| ID | Panjang × lebar × tinggi, meter | Segitiga per kendaraan | Warna |
|---|---|---|---|
| `TRF_SUV` | 3,800 × 1,700 × 1,852 | **2.228** | Mint, Sand, Rose |
| `TRF_BoxTruck` | 4,800 × 1,800 × 2,495 | **2.726** | Mint, Sand, Coral |
| `TRF_Bus` | 5,800 × 2,050 × 2,385 | **2.186** | Mint, Cream, Rose |

Lebar mencakup roda/spion; lebar bus 2,05 m termasuk spion. Seluruh model di
bawah batas 3.000 segitiga, dan setiap warna memiliki satu mesh bodi serta empat
mesh roda. Root di tengah panjang kendaraan, setinggi tanah; scale unit.

SUV memiliki kabin tinggi, roof rail, trim wheel arch dan ban cadangan statis
yang menyatu dengan mesh bodi. Truk memakai kabin pendek, boks krem, pintu
belakang ganda dan detail engsel. Bus memiliki deretan jendela opaque, panel rute
kosong, roof hatch dan pintu sisi penumpang (sisi kiri di Unity).
Tidak ada merek/emblem asli, interior atau kaca transparan.

Semua traffic, **termasuk hatchback yang sudah disetujui**, berbagi satu
`Traffic_Palette.mat` dengan shader URP Lit dan satu `Traffic_Palette_512.png`
512 × 512 px. Palet memakai swatch cadangan yang sudah tersedia; checksum palet
tetap `72f2c11eacaa15d9ae840db893ec76589760f8de58fab461d2ba855dcb1a755b`.
Warna bodi dibedakan melalui UV, tanpa menambah material. Unity menyelaraskan
alias `_MainTex` material ke tekstur `_BaseMap` yang sama saat validasi.

## Lokasi aset

- Blender: `SourceAssets/Vehicles/Prepared/Traffic/TRF_Traffic_Fleet.blend`.
- Scene aktif `TRF_Fleet_Review`: lineup hatchback, SUV, truk, bus, dan pemain.
- Scene `TRF_Fleet_Asset`: sembilan root produksi, semuanya di origin; default
  Mint terlihat, varian lain disembunyikan. Aktifkan satu varian saat editing.
- File juga mempertahankan snapshot scene hatchback yang dipakai sebagai
  referensi. File `TRF_Hatchback.blend` yang sudah disetujui tidak ditimpa.
- Unity FBX: `Assets/_Mikrolet/Art/Vehicles/Traffic/TRF_{jenis}_{warna}.fbx`.
- Unity prefab: `Assets/_Mikrolet/Art/Vehicles/Traffic/Prefabs/`.
  Sembilan prefab baru tersedia, dengan `.meta` dan GUID tersimpan.
- Metadata geometri dan varian: `fleet-models.json` pada folder laporan ini.

## Bukti visual

| Review | Gambar |
|---|---|
| Semua jenis, Blender | [Lineup Blender](fleet-blender-comparison.png) — kiri ke kanan: hatchback, SUV, truk, bus, pemain |
| Semua jenis, Unity | [Lineup prefab Unity](fleet-unity-comparison.png) — kiri ke kanan: pemain, bus, truk, SUV, hatchback |
| SUV tiga warna + pemain | [Perbandingan Unity](TRF_SUV-unity-comparison.png) |
| Truk tiga warna + pemain | [Perbandingan Unity](TRF_BoxTruck-unity-comparison.png) |
| Bus tiga warna + pemain | [Perbandingan Unity](TRF_Bus-unity-comparison.png) |
| Arah SUV | [Depan](TRF_SUV-front.png), [samping](TRF_SUV-side.png), [belakang](TRF_SUV-rear.png) |
| Arah truk | [Depan](TRF_BoxTruck-front.png), [samping](TRF_BoxTruck-side.png), [belakang](TRF_BoxTruck-rear.png) |
| Arah bus | [Depan](TRF_Bus-front.png), [samping](TRF_Bus-side.png), [belakang](TRF_Bus-rear.png) |

Perbandingan Unity menggunakan prefab pemain aktual, pada temporary preview
scene yang dibersihkan setelah render. Tidak menambah kendaraan ke map atau
menyimpan scene gameplay. Blender memakai salinan visual stok pemain dari
review hatchback. Skala panjang pemain tetap 3,6 meter.

## Validasi yang selesai

- `fleet-blender-validation.json`: **passed, 9 varian**, lima mesh per prefab,
  satu material bersama, budget segitiga, UV, vertex finite, face positif,
  unit scale, roda bundar, pivot poros, ground contact, panjang dan origin,
  normal kaca menghadap keluar, marker RHD, palet tidak berubah, serta impor
  ulang seluruh sembilan FBX.
- `fleet-unity-validation.json`: **passed, 9 varian**, jumlah mesh/segitiga,
  material shared dengan hatchback, UV, sisi roda, ground height, ukuran dan
  marker depan/driver. Unity forward **+Z**, driver di **+X**.
- Console Unity diperiksa setelah impor/preview: **0 error**.
- Scene utama tetap `MasterMap.unity`, tidak dirty setelah preview.

## Kontrak pemakaian untuk programmer

Prefab baru bersifat visual: belum berisi Rigidbody, collider, sistem traffic,
pooling, steering, lampu dinamis atau skrip animasi roda. Cari roda melalui nama
yang memuat `_Wheel_FL`, `_Wheel_FR`, `_Wheel_RL`, `_Wheel_RR`; suffix numerik
import FBX dapat berbeda antarwarna. Putar roda pada local X. Radius roda SUV
0,31 m, truk 0,32 m, bus 0,34 m. Ban cadangan SUV tidak ikut diputar.

Blender source: depan -Y, atas +Z. Importer proyek memetakan (x,y,z) ke Unity
(-x,z,-y), sehingga RHD memakai Blender -X dan Unity +X. Anchor driver dan
steering di kanan disediakan; tidak ada mesh setir/interior tersembunyi. Jangan
menambahkan koreksi rotasi 180° pada prefab yang sudah divalidasi.

Gunakan prefab warna yang tersedia atau ganti mesh/UV bodi sambil mempertahankan
shared material. Mengubah tint seluruh material akan ikut memengaruhi kaca,
roda dan semua jenis traffic. Bus berpintu kiri sesuai lajur kiri; pintu adalah
geometri statis dalam bodi, belum bagian animasi buka/tutup.

Belum dilakukan uji traffic bergerak atau build/browser baru. Integrasi ke jalan,
collider, spawn, routing dan profiling performa tetap pekerjaan programmer.
Tidak mengubah Scripts, Editor, Scenes, Resources, prefab pemain atau sumber
UserDrop/References. Perubahan lokal VEH-01 yang sudah ada tetap dibiarkan
di luar commit aset ini.

## Reproduksi

`Tools/Build-Traffic-Fleet.py` memakai primitive builder yang sudah diperbaiki
dari `Build-Traffic-Hatchback.py`. Modeling dijalankan melalui Blender MCP
dengan `__file__` mengarah ke script. Palet/material dimuat dari hatchback,
tidak dibuat ulang. File sumber pengguna dan hatchback asli tetap dipertahankan.

Ekspor dan render melalui proses Blender background:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 4 --python-exit-code 1 --python Tools/Build-Traffic-Fleet.py -- --export-render
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 2 --python-exit-code 1 --python Tools/Verify-Traffic-Fleet.py
```

`--export-only` tersedia jika hanya perlu memperbarui FBX. Impor Unity harus
meremap nama material FBX `Traffic_Palette` ke asset material bersama yang sudah
ada, lalu menyimpan prefab wrapper identity. Semua metadata impor disertakan.

Paket 3 menunggu review seluruh kendaraan sebelum lanjut ke karakter Paket 4.
Hasil disimpan sebagai commit lokal; push menunggu instruksi pengguna.
