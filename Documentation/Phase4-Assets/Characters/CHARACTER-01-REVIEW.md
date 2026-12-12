# Paket 4 — penumpang pertama untuk review

12 Desember 2026. **CHR_Casual_01**, warga santai dengan tas selempang kecil.
Satu karakter dikerjakan sampai siap review; tiga arketipe lain menunggu persetujuan.

## Hasil

| Komponen | Hasil |
|---|---|
| Sumber | `SourceAssets/World/UserDrop-2026-12-10/karakter/karakter_dasar.fbx`, dibaca tanpa diubah |
| Mesh | **2.968 segitiga** total termasuk tas; dua SkinnedMeshRenderer |
| Tinggi / arah | Sekitar **1,3 m**; Blender -Y depan, Unity +Z depan |
| Rangka | **18 tulang**, tanpa tulang jari; Generic Avatar valid di Unity |
| Tekstur | **512 × 512**, satu material matte bersama |
| UV | Unwrap baru dengan seam dan panel kepala, badan, lengan, tangan, kaki, sepatu/telapak; strip warna tas terpisah |
| Animasi | `Idle`, `Walk`, `Sit`; masing-masing 2 detik, 30 fps / 61 keyframe termasuk endpoint |
| Unity | FBX, PNG, material URP, prefab dan controller review; `.meta` disertakan |

Wajah, rambut dan proporsi memakai sumber pengguna. Tekstur asli dibake ke UV
baru tanpa pencahayaan. Celana dibangun ulang memakai ring poligon di pinggul
dan lutut agar pose duduk tidak menghasilkan lipatan segitiga tajam.

`Idle` memiliki napas lembut dan berulang. `Walk` berjalan di tempat dan berulang.
`Sit` berisi pose duduk dengan napas lembut, bukan gerakan transisi dari berdiri.
Tas dan tubuh menggunakan rangka serta material yang sama.

## Bukti visual

- [Depan, samping, belakang](character-turnaround.png).
- [Perbandingan aktual di Unity bersama prefab mobil pemain](character-unity-comparison.png).
- [Close-up kaki: 3 arah × Idle/Walk/Sit](feet-review.png); kisi tanah berjarak 10 cm.
- [Enam cuplikan siklus Walk](walk-review.png).
- [Pose duduk penuh](sit-full.png); bidang kursi hanya alat review, bukan aset ekspor.
- [Sumber sebelum pengolahan](source-inspection.png).

## Pemeriksaan kaki

Setiap frame ketiga klip diperiksa melalui skin Blender dan skin hasil impor
Unity. `Walk` menapak pada fase 0–0,6 per kaki; kaki kanan berselisih setengah siklus.

- [Blender](blender-validation.json): lulus; telapak saat menapak tetap di tanah,
  rotasi kaki terhadap posisi datar **0°**, lutut menekuk ke depan, jarak minimum
  antar bagian kaki di bawah pangkal paha sekitar **10 mm**.
- [CSV per frame Blender](foot-frames.csv): 366 sampel kaki untuk tiga klip.
- [Unity](unity-validation.json): lulus; deviasi vertikal maksimum telapak saat
  menapak **kurang dari 0,001 mm**, di bawah batas 10 mm. Mengukur vertex hasil BakeMesh,
  bukan hanya posisi tulang.
- [Sampel per frame Unity](unity-foot-frames.json): 366 sampel.
- Console Unity: **0 error** pada pemeriksaan akhir.

Pencegahan meluncur dinilai terhadap perpindahan dunia yang sesuai animasi.
Karena `Walk` berjalan di tempat, kaki bergerak mundur terhadap rangka selama
stance. Programmer perlu menggerakkan karakter maju **0,20 m/detik** pada
kecepatan animasi 1×. Sisa penyimpangan langkah di Blender kurang dari 0,001 mm
per frame. Kecocokan di permukaan miring atau kecepatan lain belum diuji.

## File dan pemakaian

- Blender: `SourceAssets/Characters/Prepared/CHR_Casual_01.blend`.
- Aset Unity: `Assets/_Mikrolet/Art/Characters/`.
- Prefab: `CHR_Casual_01.prefab`; anak `Visual` menyimpan Animator dan Generic Avatar.
- Controller `Passenger_Review.controller`: state Idle, Walk, Sit; default Idle,
  tanpa transisi gameplay. `applyRootMotion=false`.
- `Tools/Build-Passenger-01.py`: pembuatan awal melalui Blender MCP; bake dan
  ekspor memakai Blender background dengan `--bake-export`.
- `Tools/Render-Passenger-01.py`: render dari rig sebenarnya.
- `Tools/Import-Passenger-01.cs` dan `Verify-Passenger-01.cs`: badan metode untuk
  Unity MCP `execute_code`; tidak ditempatkan dalam folder Editor proyek.
- `Tools/Make-Passenger-ContactSheets.ps1`: menyusun gambar bukti yang dirender.

## Batas penyerahan

Belum membuat pelajar, pekerja kantor dan ibu ke pasar. Belum memasang penumpang
ke gameplay, membuat transisi duduk/berdiri, menyesuaikan duduk ke kursi mikrolet,
menguji navigasi/IK di medan miring, atau menguji WebGL untuk aset ini.
Scene utama `MasterMap.unity` tetap aktif dan tidak dirty setelah preview Unity.
Perbandingan memakai scene preview sementara; prefab pemain tidak diubah.

Karakter pertama telah disetujui. Tiga arketipe lainnya kini tersedia pada
[laporan variasi](Variants/VARIANTS-REVIEW.md), memakai Avatar dan controller
yang sama. Utilitas pengukuran Unity dikoreksi agar skala FBX tidak dihitung
dua kali; bukti JSON diperbarui tanpa mengubah mesh, rig atau klip karakter ini.
Commit lokal saja; belum ada push baru untuk paket ini.
