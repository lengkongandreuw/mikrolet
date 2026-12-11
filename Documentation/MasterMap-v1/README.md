# Master map v1 — perakitan Blender

Increment ini menjalankan permintaan pengguna untuk membangun map dari MAP-01
dengan model 3D yang sudah tersedia. Masterplan dinormalisasi ke meter pada area
400 × 400 m. Posisi relatif 10 kompleks dipertahankan; gambar wireframe merupakan
acuan desain, bukan gambar CAD, sehingga bentuk belokan dan akses diterjemahkan
menjadi geometri jalan yang dapat diukur.

## Hasil

- Sumber editable: `SourceAssets/World/Prepared/MasterMap-v1/MIKROLET_MasterMap_400m.blend`.
- Ekspor statis seluruh map: `MIKROLET_MasterMap_400m.fbx` di folder yang sama.
- Tekstur kendaraan yang menyertai ekspor: `VEH01_Map_BaseColor.png`, maksimum 1024 px.
- `layout.json`: koordinat jalan, lebar, bay, akses distrik, penempatan bangunan,
  vegetasi dan anchor. Koordinat Blender: X timur, Y utara, Z atas; satu unit = 1 m.
- `map-topdown.png`: posisi distrik dan nomor 13 bay untuk review.
- `map-diorama.png`: hasil render model map dari sudut diorama.
- `workshop-detail.png`: area bengkel dan model VEH-01 yang sudah ada.
- `fbx-validation.json`: hasil impor ulang ekspor map di scene Blender kosong.

Semua modul bangunan dan tanaman menggunakan mesh dari Environment Sprint 1,
dibagi lewat linked mesh agar bentuk tetap konsisten. Rumah, kios, kelas,
bangunan kantor, pertokoan dan hotel dirakit dari kit tersebut. Market, school,
civic, shopping dan hotel masih rakitan pengganti sementara untuk kit khusus;
ini dicatat pada setiap root distrik dan `layout.json`, bukan klaim art final.
VEH-01 asli dipasang pada spawn terminal dan pad preview bengkel pada skala asli.

## Susunan dan fungsi yang disiapkan

| ID | Kompleks | Posisi | Anchor / akses |
|---|---|---|---|
| 01 | Central Terminal | Tengah-barat | Bay 01/02, spawn, recovery, loop antre |
| 02 | Market District | Barat daya | Bay 03, kios, yard loading, loop kendaraan |
| 03 | School Complex | Barat laut | Bay 04, kelas, administrasi, lapangan |
| 04 | Residential Neighborhood | Utara-tengah | Bay 05/06, rumah, jalan lokal |
| 05 | Office & Civic | Timur laut | Bay 07, akses dan parkir |
| 06 | Shopping | Timur-tengah | Bay 08, frontage toko, parkir |
| 07 | Hotel & Waterfront | Tenggara | Bay 09/10, hotel, guesthouse, promenade |
| 08 | Workshop & Parts | Selatan-tengah | Bay 11, repair/paint bays, parts shop, preview/upgrade |
| 09 | Player Home & Private Garage | Barat-tengah | Bay 12, rumah, garasi, driveway dan pad pribadi |
| 10 | Community & Recreation | Tengah | Bay 13, hall, taman, lapangan dan warung |

Fuel/service berada pada sisi barat daya ring road. Ini fasilitas pendukung,
bukan kompleks ke-11. Jalan utama 10–12 m; jalan lokal/akses 6–9 m. Trotoar
dibentuk di luar permukaan aspal. Persimpangan aspal digabung dengan boolean
union agar tidak memiliki permukaan jalan saling bertumpuk pada elevasi sama.
Bay biru menyambung ke sisi jalan, dengan anchor terpisah dari mesh dekorasinya.

Area putar garasi pribadi berupa courtyard 16 × 16 m; ramp menghubungkan
driveway ke lantai garasi. Taman pusat mempunyai dua jalur jalan kaki bersilang
dan basin air sederhana. Sekolah mempunyai gerbang dari komponen kit yang sama.
Tanaman yang terlalu dekat dengan jalan disaring berdasarkan radius seluruh
tajuk/mesh secara konservatif, bukan hanya titik batangnya. Kandidat yang
ditolak dan jumlah instance akhir dicatat pada hasil pemeriksaan layout.

## Cara membuka dan melanjutkan

Buka file `.blend` di Blender 4.2. Numpad 0 menampilkan kamera review. Koleksi
bernomor 01–10 adalah distrik; 00 berisi ground/jalan/air, 11 vegetasi, 12 anchor,
13 fuel/promenade, dan 14 kendaraan. `99_SOURCE_LIBRARY` disembunyikan karena
berisi modul sumber di origin lokal. `REVIEW_ONLY` berisi kamera, lampu dan label
untuk review; semua dikecualikan dari FBX.

Bangunan tetap dipecah menjadi modul dengan shared mesh. Mengedit mesh suatu
modul akan memengaruhi semua pemakaiannya. Buat single-user mesh jika membuat
varian khusus. Jangan meratakan seluruh map sebelum strategi prefab/instancing
dan collider diputuskan pada integrasi Unity.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 6 --python Tools/Build-Master-Map.py
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 2 --python Tools/Verify-Master-Map.py
```

## Batas validasi increment

Builder memeriksa satu graf jalan tersambung, semua 13 bay terjangkau dari
terminal, akses seluruh distrik berada pada jalan, clearance bangunan terhadap
koridor jalan, dan manifold permukaan aspal. Verifier terpisah memeriksa FBX,
root distrik, anchor, ukuran map 400 m dan panjang mikrolet 3,6 m.

Uji tersebut belum membuktikan radius belok/swept path kendaraan, navigasi NPC,
traffic kiri, collider, performa browser, trigger stop, ekonomi, upgrade maupun
save. Koleksi Blender adalah map statis yang siap ditinjau dan diteruskan ke
integrasi; scene gameplay Unity sebelumnya tidak diubah oleh proses ini.
Marka jalan adalah acuan visual awal, belum rambu lalu lintas produksi.


Hasil impor ulang final: 4.421 mesh objects dan 1.205.478 triangles untuk seluruh
instance terpasang; angka ini bukan jumlah geometri unik. Source mempertahankan
shared mesh. Ini belum anggaran release Web: batching/instancing, collider, LOD,
culling serta profiling frame/memory masih harus dikerjakan saat integrasi Unity.
Tekstur VEH-01 berhasil dipulihkan dari FBX pada 1024 x 1024 px.
