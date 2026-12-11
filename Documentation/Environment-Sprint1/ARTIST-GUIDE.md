# Sprint 1 — panduan memakai kit

Buka `SourceAssets/World/Prepared/Environment-Sprint1/MIKROLET_Environment_Sprint1.blend`
dengan Blender 4.2. Numpad 0 menampilkan kamera review. Render di folder dokumentasi
berasal dari model Blender ini, bukan concept art atau gambar AI.

Di Outliner tersedia tiga koleksi:

1. `01_MODULE_LIBRARY`: modul di origin lokal. Nonaktifkan hide viewport koleksi
   lalu tampilkan satu subkoleksi saja untuk mengedit; modul lain bertumpuk di origin
   karena seluruhnya mempertahankan pivot ekspor. Jangan memindahkan source mesh.
2. `02_ASSEMBLIES`: contoh rakitan rumah, warung, garasi, ruko serta display tanaman
   dan modul. Rakitan memakai linked mesh agar revisi source ikut terlihat.
3. `03_REVIEW_STUDIO`: kamera, pencahayaan dan alas; tidak ikut ekspor FBX.

Duplikasi instance dari rakitan atau library dengan Alt+D untuk berbagi mesh.
Pakai Shift+D dan buat mesh single-user jika sengaja membuat varian geometri.
Grid utama 2 m, subdivision penempatan dapat dipakai untuk dekorasi.

| Keluarga | Modul |
|---|---|
| Dinding 2 m | Solid, Window dengan shutter, Doorway, ShopOpening dengan counter |
| Struktur | Column 3 m, Floor 2×2 m, GableEnd 4 m |
| Atap | RoofGable 4×2 m, RoofFlat 2×2 m, Parapet 2 m |
| Pelengkap | DoorTimber, Awning, Railing, Step, SignBlank |
| Garasi | GarageOpening 4 m, ShutterClosed, ShutterRaised |
| Semak | Round, Cluster, Upright, Flowering |
| Pagar tanaman | HedgeStraight 2 m, HedgeCorner 2 m |
| Pohon | TreeBroad, TreeRound, TreeSlender |
| Tropis | PalmShort, PalmTall, BananaClump |

Pintu kayu adalah insert untuk bay Doorway, bukan wall tersendiri. Shutter closed
dan raised adalah pilihan visual terpisah untuk GarageOpening. Atap gable 4×2 m
diulang menurut kedalaman; GableEnd dipasang hanya pada kedua ujung luar.
Ruko dua lantai merupakan proof pemakaian ulang modul, tanpa interior/tangga.

FBX diekspor per modul, tanpa offset display atau studio. Uji roundtrip memeriksa
30 file, satu mesh per file, pivot, bounding box, triangulasi, material dan UV.
Hasilnya ada di `fbx-validation.json`; kontrak anchor di `module-inventory.json`.
Collider, prefab URP, LOD dan profil browser dikerjakan pada sprint integrasi.

Material saat ini berupa palette matte. Papan nama masih polos untuk artwork
GPT Images pada increment berikutnya bila dibutuhkan. Warna bisa ditinjau pada
render; belum ada tekstur weathering atau klaim art final.
