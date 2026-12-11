# Kit bangunan distrik dari referensi pengguna

Increment ini menindaklanjuti permintaan untuk melanjutkan bangunan berdasarkan
sheet yang telah diberikan dan langsung menempatkannya pada map besar.
Sumber asli tetap utuh. Seluruh geometri dibuat di Blender 4.2, menggunakan
grid bay 2 m dan tinggi dinding 3 m yang sama dengan kit dasar.

## Isi kit

43 mesh modul baru, UV tersedia, origin lokal dan skala meter, satu FBX per
modul. Masing-masing mempunyai ID referensi dan deskripsi di custom properties
serta `module-inventory.json`. Contoh rakitan di `.blend` memakai linked mesh.

| Referensi | Bentuk yang diturunkan | Pemakaian nyata pada map v2 |
|---|---|---|
| BLD-02 — bangunan biasa 2 | Fasad ochre/teal, shutter kayu, pintu toko lipat, balkon, corner 45°, cornice dan slab segitiga | Rumah, ruko, toko sudut, warung, parts shop dan guesthouse |
| BLD-03 — pasar tradisional | Rangka kayu/truss, atap seng bergelombang dengan panel warna tambalan, meja hasil bumi, counter ubin, rak, kanopi biru dan bangku | Dua los kering, dua los basah, toko dan bangunan sudut pasar |
| BLD-04 — perbelanjaan modern | Curtain glazing, pintu kaca, louvre, timber screen, balkon, portal, pergola, planter, HVAC, parapet dan cafe set | Shopping, cafe, kantor, dispatch terminal dan adaptasi hotel |
| BLD-05 — sekolah sederhana | Bay jendela/pintu kelas, koridor beratap, gerbang lengkung, pagar, papan informasi dan tiang bendera | Dua sayap kelas dan pintu masuk sekolah utama |
| BLD-06 — sekolah elit | Bay akademik, koridor bertingkat, portal modern, atap logam, tangga luar, solar panel dan menara jam | Administrasi, sayap akademik baru serta adaptasi civic hall |

Kaca memakai material opaque bergaya miniatur. Detail komponen, corrugation,
grille, barang dagangan dan dial jam adalah geometri asli. Warna tambalan seng
merupakan variasi material, bukan tekstur weathering foto. Papan nama/crest belum
diberi logo; artwork GPT Images dapat ditambahkan pada tahap grafis berikutnya.
Tidak ada gambar AI baru yang diperlukan untuk increment geometri ini.

## Berkas

- `SourceAssets/World/Prepared/District-Buildings/MIKROLET_District_Buildings.blend`
- `SourceAssets/World/Prepared/District-Buildings/FBX/`: 43 modul, tanpa studio
- `module-inventory.json`: asal referensi, triangle count, bounds, anchor, UV
- `fbx-validation.json`: hasil pemeriksaan ekspor/impor ulang
- `district-buildings-review.png`: delapan contoh rakitan dari model asli

Di Blender, koleksi `DK_SOURCE_MODULES` disembunyikan karena modul berada pada
origin lokal yang saling bertumpuk. Tampilkan satu modul untuk edit. Koleksi
`ASSEMBLIES` memuat contoh pasar, corner shop/ruko, sekolah, retail dan cafe.
Numpad 0 menampilkan kamera review. Modul dasar lantai/kolom/gable infill masih
dipakai ulang dari Environment Sprint 1.

```powershell
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 6 --python Tools/Build-District-Buildings.py
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 6 --python Tools/Upgrade-Master-Map-Buildings.py
& 'C:\Program Files\Blender Foundation\Blender 4.2\blender.exe' --background --threads 2 --python Tools/Verify-District-Buildings.py
```

Perubahan `assemble()` dipakai oleh contoh kit dan upgrader map. Builder kit
harus dijalankan dahulu sebelum upgrader agar source geometry terbaru tersedia.
Modul wall dapat ditukar per bay; corner facade/floor/parapet dipakai bersama
untuk menggantikan dua bay dinding pada sudut, bukan ditempel di depan dinding
persegi yang masih utuh. Los pasar memakai struktur terbuka, bukan booth rumah.

Status: arsitektur iterasi pertama berdasarkan referensi, telah ditempatkan.
Interior lengkap, pintu interaktif, texture polish, shader Unity, collider dan
optimasi browser belum menjadi hasil increment ini.
