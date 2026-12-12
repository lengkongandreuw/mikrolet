# Prompt Codex: model 3D dan gambar UI Fase 4

Anda mengerjakan **aset** untuk Fase 4 game MIKROLET. Kode gameplay dikerjakan programmer lain berdasarkan `Documentation/PROMPT-FASE-4.md`.

Folder kerja: `C:\Users\lenovo\Documents\gamedev\mikrolet`

## Batas pekerjaan

**Anda kerjakan:** model Blender, tekstur, animasi, gambar UI, dan impor aset ke Unity.

**Jangan ubah:**
- `Assets/_Mikrolet/Scripts/`, `Editor/`, `Scenes/`, dan `Resources/`
- prefab mobil pemain
- isi `SourceAssets/**/UserDrop-*` dan `SourceAssets/World/References/`

Kalau aset Anda membutuhkan perubahan kode atau scene, tulis di laporan. Jangan kerjakan sendiri.

## Aturan umum

- **Alat 3D:** Blender 4.2 dan Blender MCP. Jangan memakai Tripo.
- **Alat gambar UI:** GPT Images. Jangan menggambar UI final dengan kode, SVG, atau Blender.
- **Gaya:** diorama miniatur, opsi C di `Documentation/visual-directions-option-C-approved.png`. Bentuk membulat seperti mainan, material matte, warna pastel tropis.
- **Merek:** fiktif saja. Jangan meniru logo, emblem, atau nama merek asli.
- **Ukuran:** 1 unit = 1 meter.
- Ekspor FBX lewat Blender background, bukan lewat sesi MCP yang sedang terbuka.
- File besar lewat Git LFS. Jangan menyimpan kunci API di repo, karena repo ini publik.
- Sebelum mulai, jalankan `git status`. Kerjakan di branch `fase-4-aset`. **Jangan push** sebelum saya minta.

## Urutan kerja

Kerjakan satu paket, tunjukkan hasilnya, lalu **berhenti dan tunggu persetujuan saya** sebelum paket berikutnya.

---

### Paket 0: Rapikan kit pom bensin

Kit pom bensin FUEL-01 sudah selesai, tetapi belum di-commit. Jalankan ulang `Tools/Verify-Fuel-Station-Kit.py`, lalu commit semua filenya. Jangan membuat ulang modelnya.

Paket ini tidak perlu persetujuan. Langsung lanjut ke Paket 1.

---

### Paket 1: Contoh gaya UI

Buat **satu gambar contoh** layar bermain 16:9 dengan GPT Images. Gambar ini untuk menyetujui gaya, bukan aset final.

Isi gambar:
- peta mini di kanan atas
- uang, penumpang, BBM, dan kondisi mobil di kiri atas
- petunjuk tombol di tengah bawah
- di belakangnya, jalan kota tropis dengan mikrolet dilihat dari belakang

Arah gaya: **bengkel mikrolet yang minimal dan khas**. Pakai pelat logam bercat, baut kecil, dan stiker kaca angkot sebagai aksen. Bentuk sederhana, banyak ruang kosong, dan angka mudah dibaca.

| Warna | Kode |
|---|---|
| Biru tua | `#21304A` |
| Biru mikrolet | `#2F7FC1` |
| Krem | `#F5E9C8` |
| Kuning | `#E8B04A` |
| Hijau mint | `#7FD1B2` |
| Merah | `#D9534A` |

Buat **2 pilihan** yang benar-benar berbeda. Saya akan memilih satu.

---

### Paket 2: Gambar UI final

Mulai setelah contoh gaya disetujui. Semua memakai gaya yang sama.

**Teks dan angka tidak boleh ada di dalam gambar.** Unity yang menampilkannya.

| File | Isi | Ukuran |
|---|---|---|
| `ui_panel` | Panel dasar, bisa ditarik (9-slice) | 512×512 |
| `ui_card` | Kartu item garasi, 9-slice | 512×256 |
| `ui_button_normal`, `_selected`, `_disabled` | Tombol, 9-slice | 512×160 |
| `ui_keycap` | Alas tombol keyboard, kosong | 128×128 |
| `ui_gauge_frame`, `ui_gauge_fill` | Bingkai dan isi meter BBM/kondisi | 512×96 |
| `ui_minimap_frame` | Bingkai peta mini, tengahnya transparan | 1024×1024 |
| `ui_bigmap_frame` | Bingkai peta besar, tengahnya transparan | 2048×1152 |
| `icon_player` | Panah posisi mobil, mengarah ke atas | 128×128 |
| `icon_stop`, `icon_destination` | Halte, dan halte tujuan yang lebih mencolok | 128×128 |
| `icon_garage`, `icon_workshop`, `icon_fuel`, `icon_recovery` | Titik penting di peta | 128×128 |
| `icon_money`, `icon_passenger`, `icon_fuel_level`, `icon_condition` | Ikon HUD | 128×128 |
| `icon_warning` | Peringatan BBM hampir habis | 128×128 |

Syarat:
- PNG dengan latar transparan asli, tanpa sisa tepi putih.
- Ikon peta tetap terbaca saat diperkecil ke **24 piksel**. Buktikan dengan satu gambar perbandingan.
- Catat batas 9-slice setiap panel (kiri, kanan, atas, bawah dalam piksel) di `ui-manifest.json`.
- Simpan prompt yang dipakai di `SourceAssets/UI/Phase4/prompts.json`.

Jalan di peta mini digambar Unity dari data map. Jangan membuat gambar petanya.

---

### Paket 3: Kendaraan lalu lintas

Acuan bentuk: `SourceAssets/World/UserDrop-2026-12-10/kendaraan umum/`. Ubah ke gaya diorama, dengan sudut lebih membulat dan detail lebih sedikit.

Mobil pemain panjangnya 3,6 m. Sesuaikan ukuran kendaraan lain dengan itu:

| ID | Jenis | Panjang × lebar (perkiraan) | Segitiga maks. |
|---|---|---|---|
| `TRF_Hatchback` | Mobil kecil | 3,4 × 1,6 m | 2.500 |
| `TRF_SUV` | SUV | 3,8 × 1,7 m | 3.000 |
| `TRF_BoxTruck` | Truk boks | 4,8 × 1,8 m | 3.000 |
| `TRF_Bus` | Bus kecil | 5,8 × 2,0 m | 3.000 |

Syarat:
- Bodi satu mesh, dan 4 roda terpisah. Pivot tiap roda tepat di porosnya, supaya bisa berputar.
- Titik nol di tengah kendaraan, setinggi tanah. Di Unity, depan menghadap **+Z**.
- Kaca gelap tidak tembus pandang, dan tanpa interior. Ini supaya ringan di browser.
- Semua kendaraan berbagi **satu tekstur palet** 512 px dan satu material URP Lit.
- 3 warna pastel per jenis, tanpa menambah material. Jangan memakai biru Terminal Blue milik pemain.
- Setir di kanan, karena jalan di game memakai lajur kiri.

Kerjakan `TRF_Hatchback` dulu. Tunjukkan bersebelahan dengan mobil pemain, lalu tunggu persetujuan sebelum membuat tiga lainnya.

---

### Paket 4: Penumpang

Sumber: `SourceAssets/World/UserDrop-2026-12-10/karakter/karakter_dasar.fbx`.

Hasil pemeriksaan: satu mesh berpose T, tinggi 1 unit, menghadap -Y di Blender, 19.122 segitiga, **tanpa rangka dan tanpa animasi**. Wajah dan bajunya ada di tekstur 2048 px, dengan potongan UV yang sangat acak.

Buat:
1. **Versi ringan** maksimal 3.000 segitiga, dengan UV baru yang rapi dan tekstur 512 px. Pertahankan wajah, rambut, dan proporsinya.
2. **Rangka** sederhana, maksimal 25 tulang, tanpa tulang jari.
3. **Animasi:** `Idle` (berulang), `Walk` (berulang, berjalan di tempat), dan `Sit`.
4. **Minimal 4 penumpang:** pelajar, pekerja kantor, ibu ke pasar, dan warga santai. Bedakan rambut, pakaian, dan satu aksesori kecil, bukan hanya warna. Semua memakai rangka yang sama.

Tinggi karakter sekitar 1,3 m. Periksa di samping mobil pemain dan sesuaikan kalau terlihat janggal.

**Kaki wajib rapi. Ini syarat mutlak:**
- telapak menapak rata di tanah dan menghadap ke depan
- lutut menekuk ke arah yang benar
- kaki tidak terpelintir, tidak saling menembus, dan tidak meluncur saat berjalan
- ukur ketinggian telapak di setiap frame `Walk`: selisih maksimal 1 cm dari tanah saat menapak
- kirim render close-up kaki dari depan, samping, dan belakang untuk `Idle`, `Walk`, dan `Sit`

Kerjakan satu karakter sampai selesai dan disetujui, baru buat tiga lainnya.

---

### Paket 5 (tambahan): Lampu lalu lintas dan zebra cross

Keduanya ada di gambar acuan `SourceAssets/World/References/Fuel-Station/FUEL-01-user-reference.png`, tetapi belum masuk kit pom bensin.

Buat `ROAD_TrafficLight` dengan tiga lampu sebagai objek terpisah, supaya bisa dinyalakan bergantian, dan `ROAD_Zebra`. Kerjakan hanya setelah Paket 1–4 disetujui.

## Tempat menyimpan

| Isi | Lokasi |
|---|---|
| Blender kendaraan | `SourceAssets/Vehicles/Prepared/Traffic/` |
| Blender karakter | `SourceAssets/Characters/Prepared/` |
| Sumber gambar UI dan prompt | `SourceAssets/UI/Phase4/` |
| FBX dan tekstur kendaraan untuk Unity | `Assets/_Mikrolet/Art/Vehicles/Traffic/` |
| FBX dan tekstur karakter untuk Unity | `Assets/_Mikrolet/Art/Characters/` |
| PNG UI untuk Unity | `Assets/_Mikrolet/Art/UI/Phase4/` |
| Render bukti dan README | `Documentation/Phase4-Assets/` |

Setelah aset masuk Unity:
- Pastikan file `.meta` ikut di-commit.
- PNG UI diimpor sebagai Sprite dengan batas 9-slice yang benar.
- Buat prefab kendaraan dan karakter di folder asetnya sendiri. Jangan memasangnya ke scene.
- Periksa Console Unity: tidak boleh ada error.

## Laporan setiap paket

Tulis singkat dalam bahasa Indonesia:

1. Apa yang selesai.
2. Gambar hasil. Untuk model 3D: depan, samping, belakang, dan tampilan di Unity bersama mobil pemain.
3. Jumlah segitiga, ukuran tekstur, dan jumlah material.
4. Apa yang belum selesai atau belum diperiksa. Tulis apa adanya.

**Mulai sekarang dari Paket 0, lanjut ke Paket 1, lalu berhenti dan tunjukkan 2 pilihan gaya UI.**
