# Aset mikrolet dari pengguna

Sumber: `C:\Users\lenovo\Documents\mikrolet\mikrolet`.

Salinan proyek: `SourceAssets/Vehicles/UserDrop-2026-12-10/`. Nama dan struktur folder sumber dipertahankan. Seluruh 17 file diverifikasi dengan SHA-256; rincian tersedia pada `vehicle-source-manifest.json`.

## Daftar paket model

| ID inventaris | Paket | FBX | Tekstur terkait | Rencana fase |
|---|---|---|---|---|
| VEH-01 | `microlet 1.zip` | `microlet_1.fbx` | `microlet_1.fbm/microlet_1_basecolor.jpg` | Fase 2: kandidat kendaraan dasar |
| VEH-02 | `mikrolet 2.zip` | `tripo_convert_c77dacec-d2ad-4716-bb8d-a9b2aa58f4fd.fbx` | Folder `.fbm` dengan nama dasar sama | Fase 2: kandidat alternatif; konten tambahan dapat masuk Fase 4 |
| VEH-03 | `microlet 3.zip` | `tripo_convert_4bb4de9a-8cd4-4d24-a68d-f0588492acab.fbx` | Folder `.fbm` dengan nama dasar sama | Fase 2: kandidat alternatif; konten tambahan dapat masuk Fase 4 |
| VEH-04 | `mikrolet4.zip` | `tripo_convert_df8cb370-de0c-4da8-83ed-e8bc55049da1.fbx` | Folder `.fbm` dengan nama dasar sama | Fase 2: kandidat alternatif; konten tambahan dapat masuk Fase 4 |
| VEH-EXTRA-01 | Tidak ada ZIP khusus | `microlet 1.fbx` | Belum dipastikan | Fase 2: periksa sebagai versi tambahan |

Setiap ZIP berisi satu FBX dan satu tekstur. Seluruh isi ZIP cocok byte-per-byte dengan file terpisah pada folder sumber. Arsip tetap disimpan sebagai backup; pasangan FBX dan `.fbm` dipertahankan agar relasi teksturnya bisa diperiksa.

**`microlet 1.fbx` dan `microlet_1.fbx` adalah dua file berbeda**, masing-masing 241.472 dan 379.904 byte. Keduanya dipertahankan dan belum dinyatakan sebagai model yang sama.

## Referensi visual

Empat gambar sudah dilihat dan disimpan:

| File | Ciri visual referensi |
|---|---|
| `m1.jpeg` | Minivan kompak, hidung pendek, biru dengan garis krem, bumper gelap |
| `m2.jpeg` | Minivan retro, gril persegi, bumper dan spion berwarna metal |
| `m3.jpeg` | Minivan lebih panjang, hidung menonjol, atap tinggi, pintu geser |
| `m4.jpeg` | Minivan modern, lampu ramping, garis depan bersih, pintu geser |

Keempat gambar memiliki bentuk membulat dengan bodi biru dan garis krem. Kecocokan setiap gambar terhadap FBX tertentu belum diverifikasi lewat preview model; nomor gambar tidak otomatis menjadi bukti pasangan model.

## Penggunaan sesuai fase

- **Fase 2:** pilih kendaraan dasar, periksa geometri dan tekstur, rapikan skala serta orientasi, pisahkan roda/bumper bila diperlukan, tetapkan pivot dan anchor. Setelah validasi, buat salinan kerja di `Assets/_Mikrolet/Art/Vehicles/` dan prefab terpisah dari collider/controller.
- **Fase 3:** pakai bagian modular yang sudah lolos validasi sebagai dasar preview garasi, pemasangan part dan penyimpanan konfigurasi.
- **Fase 4:** kandidat kendaraan lain dapat dipertimbangkan sebagai variasi konten setelah kendaraan pertama berfungsi dan budget browser diperiksa. Ini rencana penggunaan, bukan persetujuan menambah semua kendaraan ke MVP.
- **Fase 6:** ukur jumlah material, ukuran tekstur, ukuran transfer dan performa build dari aset yang benar-benar dipakai.

## Status penerimaan

**Sudah dilakukan:** salin sumber, verifikasi 17 checksum, baca daftar isi ZIP, cocokkan checksum isi ZIP terhadap file terpisah, lihat empat gambar referensi, catat rencana fase, simpan sumber dengan Git LFS.

**Pembaruan Fase 2:** kelima FBX sudah diperiksa di Blender. VEH-01 (`microlet_1.fbx`) dipilih dan disiapkan untuk impor karena mempunyai 10.057 triangle, UV, satu atlas dengan tekstur ditemukan, empat komponen roda terpisah, serta bentuk mikrolet kompak. Sumber `.blend`, FBX kerja dan prefab disimpan terpisah dari arsip asli. Lihat `phase2-model-inspection.json`, `phase2-preparation.json` dan `phase2-unity-validation.json` untuk angka dan hasil validasi. Kendaraan lain tetap menjadi sumber alternatif, belum diintegrasikan.

**Masih perlu diselesaikan untuk gate modular penuh:** bumper depan masih menyatu dengan bodi; dua varian roda/bumper dan pembuktian swap belum diproduksi. Kaca sumber memakai tampilan pada atlas opaque, bukan material kaca transparan terpisah.

File disimpan di luar folder `Assets` agar tersedia sebagai sumber asli di proyek. Penerimaan aset ini tidak mengganti kendaraan placeholder atau mengubah gameplay Fase 1.
