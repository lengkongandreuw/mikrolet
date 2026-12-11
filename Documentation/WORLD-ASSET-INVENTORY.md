# Inventaris dan rencana aset World

## Penerimaan sumber

Sumber pengguna: `C:\Users\lenovo\Documents\mikrolet\World`.

Salinan proyek: `SourceAssets/World/UserDrop-2026-12-10/`.

**16 file, 27.867.720 byte**: 14 gambar referensi JPEG, 1 FBX karakter, dan 1 tekstur JPG karakter. Seluruh file disalin dan diverifikasi SHA-256; nama dan struktur folder dipertahankan. File asal tetap utuh. Rincian checksum ada di `world-source-manifest.json`.

Seluruh gambar referensi sudah ditinjau. Isi mesh, rigging, material dan modularitas FBX karakter belum diperiksa. Gambar menunjukkan arah desain dan kebutuhan model; penerimaan ini tidak berarti model-model bangunan, kendaraan umum, tanaman atau part sudah tersedia dalam 3D.

## Daftar aset dan fase

Semua path pada tabel relatif terhadap folder salinan sumber.

| ID | File / folder | Isi yang terlihat atau tipe sumber | Fase penggunaan |
|---|---|---|---|
| MAP-01 | `map keseluruhan mikrolet versi 1.jpeg` | Masterplan top-down bertajuk 400 × 400 m, 10 kompleks, ring road, jalan penghubung, 13 titik penumpang, bengkel, rumah/garasi, fuel, start dan recovery | Fase 3: acuan akses fasilitas; Fase 4: greybox lalu pembangunan dunia lengkap |
| MOD-01 | `Akssessoris/model 1 modificatiion standard.jpeg` | Kit velg, bumper depan/belakang, side skirt dan aksesori atap untuk mikrolet kompak pada referensi | Fase 2: proof part modular; Fase 3: garasi; Fase 4: perluasan konten |
| MOD-02 | `Akssessoris/Gemini_Generated_Image_y5n9j9y5n9j9y5n9.jpeg` | Kit modifikasi dengan referensi mikrolet retro | Fase 2–4, setelah kecocokan dengan kendaraan dasar diperiksa |
| MOD-03 | `Akssessoris/Gemini_Generated_Image_nznqclnznqclnznq.jpeg` | Kit modifikasi dengan referensi minivan berhidung menonjol | Fase 2–4, setelah kecocokan dengan kendaraan dasar diperiksa |
| MOD-04 | `Akssessoris/Gemini_Generated_Image_gkp3gxgkp3gxgkp3.jpeg` | Kit modifikasi dengan referensi minivan modern | Fase 2–4, setelah kecocokan dengan kendaraan dasar diperiksa |
| PROP-01 | `aset lain/Gemini_Generated_Image_b73yhab73yhab73y.jpeg` | Trotoar lurus/sudut/ramp, drainase lurus/sudut, pembatas lurus/sudut, lampu jalan, tiang utilitas, rambu, bangku, tempat sampah, cone, tumpukan ban, kabinet alat dan dispenser bahan bakar | Fase 3: props bengkel minimal; Fase 4: jalan dan lingkungan |
| BLD-01 | `bangunan/modul bangunan biasa.jpeg` | Rumah, warung, ruko, garasi; panel dinding, bukaan, kolom, lantai, atap, kanopi, railing dan pintu rolling | Fase 3: rumah/garasi dan bengkel sederhana; Fase 4: permukiman dan kompleks |
| BLD-02 | `bangunan/modul bangunan biasa 2.jpeg` | Variasi warung/ruko dan bangunan sudut dengan komponen modular | Fase 4: variasi lingkungan |
| BLD-03 | `bangunan/modul bangunan pasar tradisional.jpeg` | Kios, los pasar, kanopi, rangka atap, counter, rak dan meja | Fase 4: Market District dan warung pendukung |
| BLD-04 | `bangunan/modul bangunan perbelanjaan modern.jpeg` | Fasad komersial, kaca, pintu, balkon, kanopi, pergola, planter dan detail bangunan modern | Fase 4: Shopping Complex; modul dapat diadaptasi untuk kantor/hotel |
| BLD-05 | `bangunan/moduul bangunan sekolahh.jpeg` | Sekolah sederhana, gerbang, kelas, koridor, atap, pagar, papan informasi dan tiang bendera | Fase 4: School Complex |
| BLD-06 | `bangunan/modul bangunan sekolah elit.jpeg` | Alternatif sekolah modern, gedung bertingkat, gerbang dan modul fasad | Fase 4: variasi sekolah atau landmark; pilih sesuai budget |
| CHAR-01 | `karakter/karakter_dasar.fbx` | Model karakter yang disediakan pengguna; belum divalidasi | Fase 4: basis penumpang; pemeriksaan modular kepala/badan/kaki sebelum produksi varian |
| TEX-CHAR-01 | `karakter/karakter_dasar.fbm/karakter_dasar_basecolor.jpg` | Tekstur pendamping karakter | Fase 4: validasi UV/material dan optimasi tekstur |
| TRAFFIC-01 | `kendaraan umum/Gemini_Generated_Image_r8jxmnr8jxmnr8jx.jpeg` | Referensi empat kendaraan: bus, truk boks, hatchback dan SUV | Fase 4: kandidat kendaraan traffic; produksi bertahap |
| VEG-01 | `tanaman/tanamanan.jpeg` | Referensi 12 variasi: semak, hedge lurus/sudut, semak berbunga, pohon berkanopi, pohon ramping, kelapa pendek/tinggi dan pisang | Fase 4: vegetasi modular kota tropis |

Empat sheet aksesori memuat keluarga desain berbeda. Pasangan pastinya terhadap FBX pada inventaris kendaraan sebelumnya belum diverifikasi. Semua part alternatif harus mengikuti ukuran dan anchor kendaraan yang dipilih; jangan langsung mencampur kit antar-wheelbase.

## Pemetaan masterplan ke kompleks

Nomor dan posisi berikut dibaca dari gambar masterplan pengguna. Dimensi, radius belok, arus lalu lintas, akses dan posisi zona tetap harus diuji melalui greybox. Judul ukuran dan skala pada gambar bukan hasil pengukuran geometri.

| Kompleks | Posisi relatif | Referensi yang dapat digunakan | Kebutuhan pemodelan / fungsi |
|---|---|---|---|
| 01 Central Terminal | Tengah-barat | BLD-01/02 dan PROP-01 | Gedung dispatch, peron, jalur antre, loop masuk/keluar, dua bay; marker start dan recovery |
| 02 Market District | Barat daya | BLD-03, BLD-01/02, PROP-01 | Los dan kios modular, loading yard terpisah dari bay penumpang |
| 03 School Complex | Barat laut | BLD-05 atau BLD-06 | Kelas, gerbang, halaman, lapangan dan akses pejalan kaki; bay di luar gerbang |
| 04 Residential Neighborhood | Utara-tengah | BLD-01/02, VEG-01, PROP-01 | Rumah, jalan lokal dan dua titik penumpang permukiman |
| 05 Office & Civic Complex | Timur laut | BLD-04 dapat diadaptasi | Gedung kantor, civic hall, courtyard dan parkir; landmark civic hall perlu desain khusus bila modul tidak mencukupi |
| 06 Shopping Complex | Timur-tengah | BLD-04, PROP-01 | Massa bangunan pusat belanja, toko, area parkir, pintu akses dan bay |
| 07 Hotel & Waterfront District | Tenggara | BLD-04 dan BLD-01/02 dapat diadaptasi | Hotel sebagai landmark, guesthouse, promenade, tepi air dan dua bay; hotel/waterfront belum memiliki sheet khusus |
| 08 Workshop & Parts Complex | Selatan-tengah | BLD-01, MOD-01–04, PROP-01 | Bengkel upgrade, parts shop, repair bay, paint bay, preview kendaraan dan antrean; kontrak part diuji pada Fase 2, fungsi garasi pada Fase 3, kompleks lengkap pada Fase 4 |
| 09 Player Home & Private Garage | Barat-tengah | BLD-01/02 dan PROP-01 | Rumah, pintu garasi, driveway, parkir dan area putar; peran garasi pribadi mengikuti pengembangan Fase 3–4 |
| 10 Community & Recreation Complex | Tengah | BLD-01/02, VEG-01, PROP-01 | Balai warga, taman, lapangan, warung dan titik penumpang pusat kota |

Fuel & Service Station terlihat di ring road barat daya. Start dan recovery berada di terminal. Jalan utama yang diberi label meliputi Outer Ring Road, Merdeka Boulevard, Central Boulevard, Northern Bypass, Terminal Link Road dan Waterfront Road/Promenade.

## Titik penumpang dari masterplan

| ID bay pada gambar | Nama / konteks |
|---|---|
| 01 | Terminal Bay A |
| 02 | Terminal Bay B |
| 03 | Market Passenger Bay |
| 04 | School Drop-off Bay |
| 05 | North Residential Stop |
| 06 | Kampung Community Stop |
| 07 | Civic & Office Passenger Bay |
| 08 | Shopping Center Drop-off |
| 09 | Hotel Entrance Stop |
| 10 | Waterfront Passenger Bay |
| 11 | Workshop Roadside Bay |
| 12 | Neighborhood Stop — Player Home |
| 13 | Town Center / Alun-alun Stop |

Masterplan ini memperluas referensi PRD awal yang menyebut 8 zona dan map 300 × 300 m. Catat sebagai rencana dunia baru **10 kompleks / 13 bay / usulan 400 × 400 m**, bukan sebagai perubahan otomatis pada prototipe Fase 1 atau jumlah NPC aktif. Implementasi dan budget final masih mengikuti gate fase.

## Rencana pembuatan model Blender

1. **Fase 2 — komponen kendaraan:** gunakan sheet MOD sebagai panduan dua varian velg dan dua bumper proof. Tetapkan diameter roda, pivot, wheelbase, anchor dan material sesuai kendaraan dasar yang dipilih.
2. **Fase 3 — fasilitas inti:** buat model minimal bengkel, titik preview dan rumah/garasi yang diperlukan alur customize. Fungsi pembelian, equip dan save menjadi fokus; seluruh kota belum perlu dibuat.
3. **Fase 4 — greybox jaringan:** turunkan MAP-01 menjadi jalan dan footprint 10 kompleks. Uji konektivitas, lalu lintas kiri, lebar jalan, area putar, jarak perjalanan, 13 bay dan recovery sebelum produksi detail.
4. **Fase 4 — kit lingkungan:** bangun modul dasar dinding/kolom/bukaan/atap/lantai, lalu turunkan variasi permukiman, pasar, sekolah dan komersial. Tambah landmark khusus sesuai daftar gap di atas.
5. **Fase 4 — pendukung:** modelkan PROP-01 dan VEG-01 secara bertahap. Rapikan CHAR-01 serta hasilkan variasi karakter dengan sambungan kepala/badan/kaki, skeleton dan skinning yang konsisten. Pilih kendaraan traffic dari TRAFFIC-01 sesuai budget.
6. **Fase 5–6 — polish dan optimasi:** periksa keterbacaan dari kamera, material, tekstur, collider, batching/instancing dan performa browser. Material serta jumlah detail harus mengikuti arah diorama miniatur yang sudah dipilih.

Kontrak kerja model: ukuran meter; orientasi akhir Unity +Z depan/+Y atas; transform diterapkan; pivot konsisten pada grid atau ground level; material hemat; collider sederhana terpisah; file `.blend` sumber disimpan; ekspor kerja FBX/GLB dipisahkan dari referensi asli. Panel straight/corner, atap dan hedge harus diuji sambungannya. Tidak ada model baru yang dibuat pada penerimaan aset ini.

## Status dan hubungan dengan proyek

Semua sumber disimpan di luar `Assets` dan dicatat melalui Git LFS. Setelah pemodelan/validasi, hanya hasil yang digunakan game disalin ke `Assets/_Mikrolet/Art/Environment`, `Art/Characters`, `Art/Vehicles` atau folder part yang sesuai. Prototipe Fase 1 tetap memakai placeholder.

Nama file asli termasuk ejaan `Akssessoris`, `modificatiion`, `moduul`, `sekolahh` dan `tanamanan` sengaja dipertahankan agar asal-usul aset mudah ditelusuri.

## Pembaruan produksi 2026-12-11

Kit dasar BLD-01/VEG-01 sudah dibuat pada Environment Sprint 1. Lima sheet
bangunan berikutnya, BLD-02–06, kini diturunkan menjadi 43 modul baru pada
`SourceAssets/World/Prepared/District-Buildings/`; rincian provenance, UV,
bounds dan triangle count ada di `Documentation/District-Buildings/`.

Map aktif untuk review Blender adalah `MasterMap-v2`: 47 bangunan sementara
diganti dan dua bangunan ditambahkan, total 52 bangunan. Jalan, 13 bay dan
anchor sama dengan v1. Hotel/civic memakai adaptasi kit yang sudah ada karena
tidak mempunyai sheet khusus. Ini hasil pemodelan/perakitan, bukan klaim bahwa
integrasi Unity, gameplay fasilitas, interior atau optimasi Web sudah selesai.
