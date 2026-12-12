# Paket 3 — TRF_Hatchback untuk review

Status: **hatchback disetujui untuk kelanjutan Paket 3**. SUV, truk dan bus
kini tersedia pada [review armada traffic](FLEET-REVIEW.md).
Model dibuat dengan Blender 4.2 melalui Blender MCP; FBX dan render dihasilkan
oleh proses Blender background terpisah. Tidak memakai Tripo.

## Spesifikasi terukur

| Item | Hasil |
|---|---|
| Geometri per kendaraan | **2.288 segitiga**, batas 2.500 |
| Ukuran panjang × lebar × tinggi | **3,400 × 1,635 × 1,399 m** termasuk roda/spion |
| Perbandingan | Mobil pemain VEH-01 panjang 3,6 m |
| Mesh produksi | Satu bodi dan empat roda terpisah |
| Material Unity | Satu `Traffic_Palette`, URP Lit opaque, dipakai bersama ketiga warna |
| Tekstur | Satu `Traffic_Palette_512.png`, **512 × 512 px** |
| Varian | Mint, Sand, Coral; perubahan UV swatch bodi, bukan tambahan material |
| Origin | Root di tengah kendaraan pada tinggi tanah; unit scale |
| Pivot roda | Tepat di poros; radius 0,27 m; putar pada local X |
| Kaca | Opaque gelap; tidak ada interior |
| RHD | Anchor driver/steering di kanan (+X Unity), wiper parkir pada sisi driver |

RHD diwakili anchor dan arah wiper. Tidak ada mesh setir/interior tersembunyi,
sesuai batas tanpa interior. Bentuk sengaja disederhanakan dengan panel lebar,
bevel, lampu, bumper, garis pintu, wheel arch nyata dan roda terpisah. Belum ada
logo/emblem atau merek pada hatchback. Warna biru pemain tidak digunakan.

Referensi bentuk: hatchback kiri bawah pada
`SourceAssets/World/UserDrop-2026-12-10/kendaraan umum/Gemini_Generated_Image_r8jxmnr8jxmnr8jx.jpeg`.
Referensi asli tidak diubah.

## File untuk review dan produksi

- Blender: `SourceAssets/Vehicles/Prepared/Traffic/TRF_Hatchback.blend`.
- Scene Blender `TRF_Hatchback_Asset`: tiga root varian di origin yang sama;
  hanya Mint terlihat secara default. Aktifkan satu root varian untuk editing.
- Scene Blender `TRF_Hatchback_Review`: tiga warna hatchback dan salinan visual
  VEH-01 berjajar dengan skala meter yang sama. Scene ini ditinggalkan terbuka
  pada sesi Blender MCP, dengan material preview.
- Unity: `Assets/_Mikrolet/Art/Vehicles/Traffic/` berisi tiga FBX, palet, material,
  dan subfolder `Prefabs/` dengan `TRF_Hatchback_Mint/Sand/Coral.prefab`.
- Semua file impor Unity mempertahankan `.meta` / GUID. Prefab ini visual saja;
  belum berisi Rigidbody, collider, pengendali traffic atau skrip animasi roda.

Urutan mesh tidak boleh dipakai untuk mengidentifikasi roda. Cari nama yang
memuat `Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR`; suffix numerik FBX dapat
berbeda antarvarian. FL/FR berada di depan (+Z), L/R mengikuti -X/+X Unity.

Blender source menghadap **-Y**, atas +Z; pipeline FBX proyek ini memetakan
Blender (x,y,z) ke Unity (-x,z,-y). Karena itu sisi kanan driver di Blender
adalah -X, lalu menjadi +X di Unity. Jangan menambahkan rotasi 180° pada prefab.
`TRF_FrontReference`, `TRF_RearReference`, `TRF_Driver_RHD` dan
`TRF_Steering_RHD` disediakan untuk pemeriksaan/pengembangan berikutnya.

Palet mengalokasikan swatch cadangan untuk SUV, truk dan bus kelak; belum ada
model ketiganya. Mapping RGB/UV tercatat dalam `hatchback-model.json`.
Tekstur memakai Point, Clamp, tanpa mipmap dan Uncompressed untuk menghindari
bleeding antar-swatch. Warna varian berada pada UV tengah sel palet.

## Bukti visual

- [Perbandingan Blender: Mint, Sand, Coral, lalu pemain biru](hatchback-player-comparison.png).
- [Perbandingan Unity: prefab pemain biru di kiri, hatchback Mint di kanan](hatchback-unity-comparison.png).
- [Depan](hatchback-front.png), [samping](hatchback-side.png), [belakang](hatchback-rear.png).

Render Blender memakai salinan stok visual dari sumber editable VEH-01.
Gambar Unity memakai **prefab pemain aktual**, termasuk material/branding yang
tersimpan di prefab. Preview Unity dibuat pada preview scene sementara lalu
dibersihkan; scene gameplay tidak dipasangi kendaraan baru dan tidak disimpan.

## Pemeriksaan

- `hatchback-blender-validation.json`: passed untuk ketiga warna, termasuk
  lima mesh, satu material bersama, UV, vertex finite, luas face positif,
  unit scale, ukuran, roda bundar, pivot simetris, kontak tanah, normal kaca
  menghadap keluar dan round-trip ketiga FBX.
- `hatchback-unity-validation.json`: passed, 2.288 segitiga per warna,
  satu bodi/empat roda, shared material, UV, sisi roda, ground height, +Z
  forward dan anchor driver kanan. `MasterMap.unity` tetap aktif dan tidak dirty.
- Console Unity diperiksa: **0 error**.
- Belum diuji sebagai lalu lintas bergerak atau dalam build browser baru.
  Steering roda, collision/physics, spawn/pooling dan pengendali NPC milik
  programmer, bukan bagian increment aset ini.

## Reproduksi

Modeling lewat Blender MCP: jalankan isi `Tools/Build-Traffic-Hatchback.py`
dengan `__file__` menunjuk file tersebut. Builder bisa membangun ulang data
sendiri jika file aktif sudah `TRF_Hatchback.blend`. Gunakan sesi kerja terpisah
agar file Blender pengguna tidak tertimpa.

Ekspor/render dan pemeriksaan harus melalui proses background terpisah:

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 4 --python-exit-code 1 --python Tools/Build-Traffic-Hatchback.py -- --export-render
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 2 --python-exit-code 1 --python Tools/Verify-Traffic-Hatchback.py
```

`--export-only` tersedia untuk memperbarui FBX tanpa render. Impor Unity
menggunakan MCP: remap material FBX `Traffic_Palette` ke satu URP material
bersama, lalu simpan prefab wrapper identity di folder asetnya sendiri.

Perubahan lokal yang terdeteksi pada
`SourceAssets/Vehicles/Prepared/VEH-01/Mikrolet_VEH01.blend` dipertahankan dan
tidak disertakan dalam commit hatchback. Tidak melakukan reset terhadap file itu.
Prefab pemain, Scripts, Editor, Scenes, Resources dan sumber UserDrop/References
tidak diubah oleh increment hatchback.

Pengguna sudah mengizinkan SUV, truk boks dan bus setelah hatchback. Hasil
armada lengkap menunggu review pada `FLEET-REVIEW.md`; karakter belum dimulai.
Commit increment disimpan lokal di `fase-4-aset`; push menunggu izin.
