# Paket 4 — tiga variasi penumpang

12 Desember 2026. Pelajar, pekerja kantor dan ibu ke pasar selesai sebagai
aset Blender/Unity. Bersama warga santai yang telah disetujui, tersedia empat
arketipe penumpang. Belum dipasang ke gameplay.

## Model dan pembeda

| Aset | Segitiga total | Rambut / pakaian / aksesori |
|---|---:|---|
| `CHR_Student_01` | **2.874** | Rambut pendek berponi, seragam putih-merah dengan lengan pendek, ransel hijau dan dasi kecil |
| `CHR_Office_01` | **2.828** | Belah samping dengan quiff, kemeja biru dan rompi gelap, dasi serta tas kerja yang mengikuti tangan |
| `CHR_Market_01` | **2.965** | Rambut disanggul dan helai samping, tunik terracotta dengan celemek sage, keranjang berisi sayuran yang mengikuti tangan |

Setiap varian sekitar **1,3 m**, mempunyai **18 tulang**, dua mesh skinned,
satu material URP matte dan satu atlas **512 × 512**. Hitungan termasuk rambut,
pakaian tambahan dan seluruh aksesori. Wajah dan proporsi berasal dari model
pengguna. UV wajah serta telapak dipertahankan dari karakter pertama yang
sudah diretopologi; bagian baru memakai strip warna atlas.

## Rangka dan animasi bersama

- Blender: empat rig memakai **satu datablock armature** dan action `Idle`,
  `Walk`, `Sit` yang sama. Nama, parent dan matriks bind 18 tulang diperiksa
  terhadap karakter yang disetujui; signature seluruh varian identik.
- Unity: ketiga prefab mengacu ke **`CHR_Casual_01Avatar` yang sama**, serta
  **`Passenger_Review.controller` yang sama**. Klip sumber tetap berada di
  FBX karakter pertama, tidak disalin ke setiap FBX varian.
- Hierarki ekspor mempertahankan nama internal `CHR_Casual_01` agar jalur
  animasi cocok. Ini nama teknis rig bersama; nama prefab dan mesh tetap
  Student/Office/Market. Jangan mengubah nama/parent tulang saat integrasi.
- Masing-masing klip 2 detik, 30 fps. Idle dan Walk berulang. Sit adalah pose
  duduk dengan napas lembut, belum mencakup transisi berdiri/duduk.
- Walk berjalan di tempat: perpindahan dunia yang sesuai adalah
  **0,20 m/detik** pada kecepatan animasi 1×; `applyRootMotion=false`.
- Bounds prefab dihitung dari seluruh frame ketiga klip, termasuk aksesori,
  agar penggunaan klip eksternal tidak bergantung pada bounds FBX statis.

## Bukti visual

- [Ketiga karakter dari depan](variants-front.png).
- [Empat karakter dan mikrolet pemain di Unity](lineup-unity.png).
  Urutan di gambar Unity: ibu ke pasar, pekerja kantor, pelajar, warga santai.
- [Lineup Blender Idle](lineup-idle.png), [Walk](lineup-walk.png), [Sit](lineup-sit.png).
  Urutan Blender: warga santai, pelajar, pekerja kantor, ibu ke pasar.

| Karakter | Tiga arah | Close-up kaki 3 arah × 3 klip | Unity bersama pemain |
|---|---|---|---|
| Pelajar | [Turnaround](CHR_Student_01/character-turnaround.png) | [Kaki](CHR_Student_01/feet-review.png) | [Unity](CHR_Student_01/character-unity-comparison.png) |
| Pekerja kantor | [Turnaround](CHR_Office_01/character-turnaround.png) | [Kaki](CHR_Office_01/feet-review.png) | [Unity](CHR_Office_01/character-unity-comparison.png) |
| Ibu ke pasar | [Turnaround](CHR_Market_01/character-turnaround.png) | [Kaki](CHR_Market_01/feet-review.png) | [Unity](CHR_Market_01/character-unity-comparison.png) |

## Validasi

[Inventaris](inventory.json) dan [ringkasan Blender](blender-validation.json)
mencatat ketiga model. Setiap subfolder karakter menyimpan CSV Blender,
JSON Unity per frame dan hasil validasinya.

- Ketiga karakter lulus batas 3.000 segitiga, 25 tulang, tekstur 512 px dan
  satu material; Avatar valid dan referensi controller/Avatar benar-benar sama.
- Diuji **366 sampel telapak per karakter per aplikasi**: kedua kaki, 61 frame,
  tiga klip. Total tiga varian: 1.098 sampel di Blender dan 1.098 di Unity.
- Deviasi telapak saat menapak di Unity **kurang dari 1 mm**, dibanding batas
  10 mm. Ayunan Walk sekitar **7 cm**, sehingga uji juga memastikan klip
  benar-benar menggerakkan mesh pada skala yang tepat.
- Blender: kaki tidak berputar dari orientasi datar, lutut menekuk ke depan,
  jarak minimum antar bagian kaki di bawah pangkal paha sekitar 10 mm.
- Arah normal tali, rompi dan celemek diperbaiki agar tampil dengan culling
  material Unity. Tidak memerlukan material dua sisi.
- Scene `MasterMap.unity` tetap aktif dan tidak dirty setelah preview sementara.
  Console Unity diperiksa terpisah untuk error; peringatan paket Sentis lama
  tidak ditangani dalam pekerjaan aset ini.

Pengukuran skin Unity kini memakai `BakeMesh(mesh, true)` sebelum transformasi
ke koordinat dunia. Ini menghindari menghitung skala FBX 100× dua kali.
Utilitas dan bukti karakter pertama juga diperbarui; mesh/rig/animasi karakter
pertama tidak diubah. Angka deviasi lama sekitar 0,094 mm merupakan hasil
pengukuran dengan skala ganda; hasil koreksi tetap jauh di bawah batas 10 mm.

## Lokasi dan batas penyerahan

- Blender: `SourceAssets/Characters/Prepared/CHR_Passenger_Variants.blend`;
  scene aset terpisah untuk tiap varian, ditambah referensi warga santai.
  Tekstur packed. File karakter pertama tidak ditimpa.
- Unity: `Assets/_Mikrolet/Art/Characters/CHR_{Student,Office,Market}_01.*`
  beserta PNG dan `.meta`. Dependensi bersama tetap di folder yang sama.
- Pembuatan lewat Blender MCP: `Tools/Build-Passenger-Variants.py`.
  Ekspor/validasi memakai Blender background `--export-validate`.
- Script Unity di `Tools/Import-Passenger-Variants.cs`,
  `Verify-Passenger-Variants.cs`, `Preview-Passenger-Lineup.cs` adalah badan
  metode untuk MCP `execute_code`, bukan script Editor yang dipasang ke proyek.
  Ganti placeholder `__ASSET__` pada verifier dengan nama karakter.
- Belum ada integrasi navigasi, pickup/drop-off, transisi duduk, penyesuaian
  kursi mikrolet, IK tanah miring atau pengujian WebGL baru untuk paket ini.
- Tidak mengubah Scripts, Editor, Scenes, Resources, prefab pemain atau UserDrop.
  Perubahan lokal lama pada Blender VEH-01 dipertahankan dan tidak di-commit.
- Disimpan sebagai commit lokal; belum ada push baru. Paket 5 belum dikerjakan.
