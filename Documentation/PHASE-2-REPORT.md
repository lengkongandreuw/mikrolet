# Fase 2: laporan penutupan (mikrolet diorama modular)

Tanggal: 12 Desember 2026. Status: **menunggu persetujuan pengguna.**

## Gate Fase 2 dan hasilnya

| Syarat gate | Hasil | Bukti |
|---|---|---|
| Model mikrolet terpasang menggantikan placeholder | VEH-01, 10.057 triangle, satu atlas | `PHASE-2-INTEGRATION.md` |
| 2 varian velg alternatif | Sport (5 palang) dan Retro (ban lis putih), dibuat di Blender | `Tools/Make-Parts-VEH01.py` |
| 2 varian bumper depan alternatif | Klasik (krom) dan Sport (warna bodi, lampu kabut); bumper asli dipisah dari bodi | sama |
| Bukti tukar part tanpa merusak kontrol | Tombol 1 (velg) dan 2 (bumper); collider dan handling tidak berubah | tes browser `partSwap` |
| Merek fiktif dengan logo GPT Images | SUZOOKI, ENKAY, MUGENG | `SourceAssets/Brands/`, `phase2-brand-logos.png` |
| Logo diterapkan konsisten di kendaraan dan part | 14 decal, ikut berganti saat part ditukar | `phase2-brand-decals.png` |
| Gameplay tetap jalan di browser | 11/11 tes lulus di map utama | `main-map-browser-test.json` |

## Merek fiktif

| Merek | Peran | Penempatan |
|---|---|---|
| **SUZOOKI** | Pembuat mikrolet pemain | Panel depan di atas gril, pintu belakang, kedua sisi |
| **ENKAY** | Velg aftermarket | Tutup hub setiap velg Sport dan Retro |
| **MUGENG** | Bumper dan body kit | Bumper Sport dan Klasik |

Logo dibuat dengan GPT Images melalui ChatGPT Plus pengguna, diunduh sebagai PNG transparan, lalu dirapikan ke 1024 px. Simbol, warna dan huruf orisinal; prompt melarang kemiripan dengan logo perusahaan nyata. Palet mengikuti arah visual diorama pastel tropis. `Tools/Generate-Brand-Logos.py` menyimpan prompt yang sama untuk OpenAI Images API, untuk dipakai bila kredit API tersedia.

## Penerapan logo

`Assets/_Mikrolet/Editor/BrandDecals.cs` (menu **MIKROLET/Phase 2/Apply Brand Decals**) menempelkan logo sebagai quad kecil alpha-clip pada prefab `Mikrolet_VEH01`:

- Posisi dicari dengan raycast ke mesh asli, lalu decal diangkat di atas titik tertinggi permukaan di bawahnya sehingga panel melengkung tidak memotong logo.
- Decal pada part menjadi anak part tersebut, sehingga ikut muncul dan hilang saat velg atau bumper ditukar.
- Tanpa collider dan tanpa bayangan; material URP Lit, tekstur maksimal 512 px.
- Menu dapat dijalankan ulang; decal lama dihapus terlebih dulu. Scene Fase 2 juga memanggilnya saat dibangun ulang.

## Build dan tes

- Build web map utama: **berhasil**, 0 error, total output 131,8 MB, di `MIKROLET-Web-Main`.
- Tes browser `Tools/Main-Map-Browser-Test.cjs` (Chrome headless, keyboard nyata): **11/11 lulus**, yaitu 13 halte, tukar part, mengemudi di seluruh map, penumpang ditolak saat bergerak, kapasitas 8, pause, interaksi berulang, 3 perjalanan tanpa bayaran dobel (saldo akhir Rp43.000), recovery, resize, dan reload.
- Waktu muat 5,1 detik; FPS p10 59,9, median 60,0.

## Catatan dan sisa pekerjaan

- Dari kamera permainan, logo kecil dan baru terlihat jelas saat diperbesar. Ini sesuai skala mainan; preview garasi Fase 3 akan menampilkannya dari dekat.
- Logo belum dipakai di papan nama garasi atau katalog. Keduanya dikerjakan bersama UI garasi pada Fase 3.
- Ukuran unduhan masih sekitar 130 MB; optimasi dijadwalkan pada Fase 6.

## Keputusan yang diminta

Setujui Fase 2 untuk melanjutkan ke **Fase 3: garasi, ekonomi, dan save**.
