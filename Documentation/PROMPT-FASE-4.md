# Prompt serah terima: MIKROLET Fase 4

**Untuk programmer:** siapkan komputer sesuai bagian 1, buka folder repo di AI coding agent Anda, lalu berikan instruksi ini:

> Baca `Documentation/PROMPT-FASE-4.md` sampai selesai dan ikuti isinya. Mulai dari bagian 2, lalu kerjakan sprint 4A saja. Berhenti dan laporkan hasilnya sebelum lanjut ke sprint berikutnya.

---

## 1. Persiapan (oleh programmer)

| Kebutuhan | Keterangan |
|---|---|
| Unity **6000.6.3f1** + Web Build Support | Pakai versi ini persis |
| Git + **Git LFS** | Tanpa LFS, map dan model hanya berupa file pointer kecil |
| Node.js versi 22 ke atas | Untuk server preview dan tes browser |
| Google Chrome | Tes memakai Chrome headless |
| Blender 4.2 | Opsional, untuk memeriksa aset yang datang |
| Python 3 | Untuk script pembantu |

```powershell
git lfs install
git clone https://github.com/lengkongandreuw/mikrolet.git
cd mikrolet
git lfs pull
git checkout -b fase-4
```

- Repo ini publik. Untuk push branch, minta akses kolaborator ke pemilik repo, atau pakai fork.
- Commit Fase 3 (`Phase 3: config fares, garage...`) harus terlihat di `git log`. Kalau tidak ada, berhenti dan hubungi pemilik repo.
- Opsional: paket MCP for Unity v10.3.0 sudah ada di `Packages/manifest.json`, supaya agent bisa mengendalikan Unity Editor. Jangan hapus paket ini.
- Hasil build web tidak ada di repo. Build sendiri dulu (bagian 5).

---

## 2. Tugas Anda (mulai dari sini untuk AI agent)

Anda melanjutkan **MIKROLET**, game browser Unity tentang sopir mikrolet di kota tropis kecil. Pemain mengangkut penumpang, mendapat uang, lalu memodifikasi mobilnya. Kerjakan **sisa Fase 4: kota dan konten**.

Sebelum mengubah apa pun:

1. Baca `README.md`, `Documentation/PHASE-3-REPORT.md`, `Documentation/MAIN-MAP-UNITY.md`, dan `Documentation/WORLD-ASSET-INVENTORY.md`.
2. Baca semua script di `Assets/_Mikrolet/Scripts/`. Jumlahnya sedikit.
3. Buat build, lalu jalankan tes browser (bagian 5). **Pastikan tes lulus sebelum Anda mengubah kode**, supaya ada titik awal yang jelas.

### Kondisi sekarang

**Sudah jadi:** map 400 × 400 m (10 kompleks, 52 bangunan), 13 halte, mengemudi, naik-turun penumpang, tarif, 2 garasi, beli dan pasang part, save di browser, dan pemulihan save rusak.

**Belum ada:** peta mini, konsumsi BBM, servis, lalu lintas, dan karakter penumpang (masih kapsul).

### File penting

| File | Fungsi |
|---|---|
| `Assets/_Mikrolet/Scenes/MasterMap.unity` | Scene utama |
| `Scripts/Core/PrototypeGame.cs` | Loop utama, HUD, kamera, telemetry untuk tes |
| `Scripts/Driving/ArcadeVehicle.cs` | Mengemudi dan tabrakan |
| `Scripts/Passengers/PassengerSession.cs` | Status penumpang dan `EconomyLedger` |
| `Scripts/Customization/CareerController.cs` | Garasi, save, `Condition`, `Fuel` |
| `Scripts/Economy/EconomyConfig.cs` | Membaca konfigurasi |
| `Scripts/Save/SaveService.cs` | Save berversi, checksum, backup |
| `Assets/_Mikrolet/Resources/MikroletEconomy.json` | **Semua** angka ekonomi |
| `Editor/PhaseThreeSetup.cs`, `PhaseThreeChecks.cs` | Contoh pola setup dan tes logika |
| `Editor/MasterMapBuild.cs` | Membuat scene dan build web |
| `Documentation/MasterMap-v2/layout.json` | Data jalan, halte, dan titik penting |
| `Tools/Main-Map-Browser-Test.cjs` | Tes browser |

### Sistem koordinat

`layout.json` memakai sumbu Blender (X timur, Y utara, Z atas, dalam meter). Ubah ke Unity dengan:

```
unity = (-x, z, -y)
```

| Titik | Posisi Unity (x, z) |
|---|---|
| Spawn terminal | 103, 10 |
| Recovery terminal | 58, 10 |
| Garasi Player Home | 136, 21 |
| Upgrade Workshop | -47, 135 |
| SPBU (`INTERACT_Fuel`) | 164, 122 |

---

## 3. Pekerjaan

Kerjakan **satu sprint sampai lulus**, laporkan, lalu tunggu persetujuan sebelum melanjutkan.

### 4A: Peta mini dan penunjuk arah

- Peta mini di sudut layar: jalan, posisi dan arah mobil, 13 halte, 2 garasi, dan SPBU.
- Halte tujuan penumpang di dalam mobil ditandai jelas.
- Tombol **M** membuka peta besar dan menutupnya lagi. Saat peta besar terbuka, mobil berhenti.
- Gambar jalan dari data `roads` di `layout.json`. Jangan memakai kamera kedua yang merender seluruh map, karena berat di browser.

**Lulus jika:** posisi ikon cocok dengan posisi dunia, tujuan tampil benar, dan peta tetap terbaca pada ukuran 1280×720 dan 1024×768.

### 4B: BBM dan servis

- BBM berkurang menurut jarak tempuh. Kondisi turun saat menabrak. HUD menampilkan keduanya.
- **SPBU:** berhenti di titik SPBU untuk mengisi BBM, **Rp80 per 1%**.
- **Servis:** tersedia di Upgrade Workshop, **Rp100 per 1%** kondisi.
- Kalau uang tidak cukup untuk mengisi penuh, isi sebanyak yang terjangkau.
- BBM habis: mobil tidak bisa digas.
- **Pemain tidak boleh buntu.** Kalau BBM habis, pemain bisa kembali gratis ke terminal dengan BBM 10%.
- Semua angka masuk ke `MikroletEconomy.json`. Nilai awal yang disarankan, dan perlu diuji: 1% BBM per 60 m, kondisi turun 2% per tabrakan.

**Lulus jika:** saldo tidak pernah minus, biaya dipotong tepat sekali, BBM dan kondisi tetap tersimpan setelah reload, dan kondisi yang turun menurunkan tarif penumpang berikutnya.

### 4C: Lalu lintas

- 6–10 kendaraan aktif yang dipakai ulang (pooling), **berjalan di lajur kiri**.
- Menjaga jarak, berhenti di belakang mobil pemain, dan bergantian di persimpangan.
- Kendaraan tidak muncul atau hilang di depan mata pemain.
- Kendaraan tidak menutup halte, garasi, SPBU, titik spawn, atau titik recovery.
- Model datang dari Codex (lihat "Pembagian kerja aset"). Acuan: bus, truk boks, hatchback, dan SUV di `SourceAssets/World/UserDrop-2026-12-10/kendaraan umum/`. Target maksimal 3.000 triangle per kendaraan.

**Lulus jika:** simulasi berjalan 10 menit tanpa kemacetan permanen, mobil pemain tidak terjebak di dalam kendaraan lain, dan FPS p10 minimal 30.

### 4D: Karakter penumpang

- Ganti kapsul dengan orang bergaya diorama. Buat minimal 4 variasi warna atau pakaian.
- Animasi: diam, berjalan, dan duduk.
- Sumber: `SourceAssets/World/UserDrop-2026-12-10/karakter/karakter_dasar.fbx`.
- Model itu sudah diperiksa: satu mesh, **19.122 triangle, tanpa rig, tanpa animasi**, tekstur 2048 px. Codex membuat versi ringan (maksimal 3.000 triangle) dengan rig dan animasi. Jangan ubah file sumber.
- Periksa kaki setiap karakter lewat render: telapak menapak tanah, menghadap ke depan, dan tidak terpelintir.

**Lulus jika:** 21 penumpang tampil tanpa menembus lantai atau bodi mobil, dan FPS p10 minimal 30.

---

### Pembagian kerja aset

Model 3D dan gambar UI dibuat terpisah oleh Codex milik pemilik proyek, sesuai `Documentation/PROMPT-CODEX-ASET-FASE-4.md`. Anda mengerjakan kode dan scene.

- **Jangan membuat model kendaraan, karakter, atau gambar UI final.** Pakai kotak, kapsul, dan UI kode sebagai pengganti sampai asetnya datang.
- Buat referensi aset mudah diganti, misalnya lewat field prefab.
- Aset masuk lewat branch `fase-4-aset`, ke `Assets/_Mikrolet/Art/Vehicles/Traffic/`, `Art/Characters/`, dan `Art/UI/Phase4/`.
- Kit pom bensin dikerjakan di `SourceAssets/World/Prepared/Fuel-Stations/`. Pemasangannya ke map adalah tugas Anda, bagian dari 4B.
- Spesifikasi model di 4C dan 4D dipakai untuk memeriksa aset yang datang.

---

## 4. Jebakan yang sudah diketahui

1. **`traffic` di `layout.json` hanya catatan teks**, bukan data jalur. Bangun graf jalan dari `roads`. Fungsi `route()` di tes browser sudah menghitung persimpangan dan bisa dijadikan acuan.
2. **`ArcadeVehicle` hanya mendeteksi tabrakan di layer 8.** Layer 9 adalah permukaan jalan. Untuk lalu lintas, pakai layer baru dan tambahkan ke mask pemeriksaan.
3. **`CollisionStops` bertambah terus selama mobil menempel di dinding.** Jangan potong kondisi langsung dari angka ini. Beri jeda waktu dan batas kecepatan minimum.
4. **`EconomyLedger.TrySpend` hanya menerima setiap ID satu kali.** Pengisian BBM dan servis butuh ID unik per transaksi.
5. **Tes browser menghitung tarif dengan kondisi 80%.** Setelah 4B, tes harus memakai kondisi saat penumpang naik. Sesuaikan perhitungannya, jangan hapus pemeriksaannya.
6. **`PrototypeGame.UpdateVisuals` menimpa posisi dan skala penumpang setiap frame.** Bagian ini perlu diubah sebelum karakter dipasang.
7. **Save lama harus tetap terbuka.** `fuel` dan `condition` sudah ada di `SaveData`. Kalau format save berubah, sediakan migrasi.
8. **Layar baru harus memblokir tombol game.** Ikuti pola `CareerController.BlocksInput`, supaya Esc yang menutup layar tidak sekaligus mem-pause game.
9. **Membuat ulang scene menghapus tambahan manual.** Pasang semua tambahan lewat script setup yang aman dijalankan berulang, seperti `PhaseThreeSetup`, dan panggil dari `MasterMapBuild.BuildWeb`.
10. **Menu build bisa berhenti di status `queued`** saat Unity berada di latar belakang. Klik jendela Unity, atau panggil `MasterMapBuild.BuildWeb()` langsung.
11. **Map sudah berat:** sekitar 1,6 juta triangle dan 691 renderer. Hemat draw call dan material.
12. Scene Fase 0–2 masih dipakai sebagai pembanding. Nilai bawaan komponen harus menjaga perilakunya tetap sama.

---

## 5. Build dan tes

**Build** dengan proyek tertutup di Unity:

```powershell
powershell -ExecutionPolicy Bypass -File Tools/Build-Web.ps1
```

Kalau proyek sedang terbuka, pakai menu **MIKROLET > Main Map > Build Main Web**. Hasilnya masuk ke folder `MIKROLET-Web-Main` di sebelah folder repo.

**Jalankan game**, lalu buka http://127.0.0.1:3300. Port ini tetap dan jangan diganti.

```powershell
node Tools/Serve-Web.cjs
```

**Tes browser**, di terminal lain selagi server menyala:

```powershell
node Tools/Main-Map-Browser-Test.cjs
```

Hasil terakhir: **21 dari 21 lulus**, FPS p10 59,9, waktu muat 5,7 detik. Lokasi Chrome dan Unity di script mengikuti instalasi Windows standar. Sesuaikan kalau berbeda.

Untuk setiap sprint:

- Tambahkan tes logika di `Editor/PhaseFourChecks.cs`, dan panggil dari `BuildWeb`.
- Tambahkan pemeriksaan ke tes browser. Pakai keyboard sungguhan dan telemetry yang hanya dibaca. Jangan membuat jalan pintas untuk mengubah uang atau memindahkan mobil.
- Jangan melonggarkan atau menghapus tes lama supaya lulus.

---

## 6. Aturan proyek

- **Gaya visual:** diorama miniatur, bentuk membulat seperti mainan, warna pastel tropis, material matte.
- **Bahasa di dalam game:** Inggris. Laporan ke pemilik proyek: bahasa Indonesia, singkat.
- **UI sementara boleh dibuat lewat kode.** Gambar UI final dibuat dengan GPT Images setelah contohnya disetujui pemilik.
- **Merek harus fiktif.** Yang sudah ada: SUZOOKI (mobil), ENKAY (velg), MUGENG (bumper). Jangan memakai nama atau logo asli.
- **Jangan menyalin** karakter, map, atau aset dari game lain.
- **Jangan mengubah** isi `SourceAssets/**/UserDrop-*`.
- **Jangan menyimpan** kunci API atau password di repo. Repo ini publik.
- File besar (FBX, PNG, JPG) harus lewat Git LFS. Pemakaiannya sudah ratusan MB, sedangkan kuota gratis terbatas.
- Kerjakan di branch `fase-4`, dengan commit kecil per bagian. Serahkan lewat pull request ke `master`, jangan push langsung.
- Jangan mengerjakan Fase 5 (suara, UI final) atau Fase 6 (optimasi, rilis).

---

## 7. Format laporan

Di akhir setiap sprint, laporkan:

1. Apa yang sekarang bisa dilakukan pemain.
2. Hasil tes: jumlah yang lulus, FPS p10, dan jumlah error.
3. Screenshot dari build web.
4. File yang berubah dan angka konfigurasi yang baru.
5. Apa yang belum selesai atau belum diuji. Tulis apa adanya.

Setelah keempat sprint selesai, tulis `Documentation/PHASE-4-REPORT.md` dengan susunan seperti `PHASE-3-REPORT.md`, lalu minta persetujuan pemilik proyek.
