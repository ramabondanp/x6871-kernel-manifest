<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana Porting X6871 ke Linux 7.3

[Urutan kerja](#urutan-kerja) · [Kontrak ABI](ABI.md) · [Status fase dan hasil uji](STATUS.md#ringkasan-fase-m0m8) ·
[Migrasi 165SP09](firmware/165SP09/MIGRATION.md) · [Panduan build](build/README.md)

Target eksperimen adalah **Single `boot.img` pada X6871 165SP09**.
[Firmware 155 boleh dipakai untuk uji boot](firmware/165SP09/README.md#uji-boot-pada-firmware-155),
tetapi kelulusan M7 dan M8 tetap memerlukan firmware lengkap 165SP09.
Jalur lima image 7.3 ditunda. Profil [6.18-lts](../6.18/STATUS.md)
tetap terpisah.

## Keputusan repositori dan cabang

**Disepakati 12 Desember 2026.** Manifest tetap di `main` dengan profil 7.3
terisolasi di [`experiment/7.3/`](../../experiment/7.3/README.md) dan ruang
kerja kernel terpisah dari 6.18. Lokasi ini berlaku sampai
[tahap 1 promosi](#menjadikan-73-profil-utama) dijalankan.

| Repositori | Jalur stabil (`6.18-lts`) | Jalur eksperimen (`7.3`) |
|---|---|---|
| `x6871-kernel-manifest` | `main`, skrip di root | `main`, profil di `experiment/7.3/` |
| `alps-kernel_device_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `a1c44ef086a3`) |
| `alps-vendor_mediatek_kernel_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `277ebdd3672a`) |
| `common` | AOSP `android17-6.18-lts` | [Fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3) pada `x6871-android18-7.3`, di atas AOSP `android18-7.3-lts` dan [merge stable](LTS-MERGE.md) |

Manifest dasar tetap `common-android18-7.3`. Pertahankan checkout utama
bersih pada [pin fork](../../experiment/7.3/local_manifest-7.3.xml).
Fork sudah memuat [integrasi awal](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series).
Terapkan [patch pengemasan](../../experiment/7.3/patches/single-boot/series)
di M4 pada alur lama. [Relink bawaan](build/manual.md#uji-relink-dari-objek-m3)
memasang seri lebih awal di lab M3 terisolasi. Periksa [bukti per pin](STATUS.md#fork-common)
sebelum mengubah pin fork. DTB dan DTBO stock tetap utuh.
[Alur modul](../../experiment/7.3/MODULES.md) mengatur commit dan tree
di [full.lock](../../experiment/7.3/full.lock).

## Integrasi dan pengemasan

[Bringup awal M0–M6.2](../archive/7.3/BRINGUP-PLAN.md) selesai.
Untuk seri 165SP09, gunakan [kontrol SP09.2](firmware/165SP09/MIGRATION.md#sp092--bangun-kontrol-dan-periksa-boot-awal)
dan periksa kembali setiap kandidat dengan sumber yang dikemas.

- **M3.** Pertahankan Rust Binder dan kesetaraan fitur X6871 dengan
  6.18-lts, termasuk modul opsional dan konsumennya. Catat fitur yang
  belum pulih di `full`. Gunakan `minimal` untuk membandingkan modul
  pada pin fork yang sama. Pastikan `modpost` bersih dan
  [audit fitur dan UAPI](build/audit.md#audit-fitur-dan-uapi) lulus saat
  [integrasi modul](build/manual.md#integrasi-m35).
- **M4.** Kemas [Single Boot 64 MiB](build/manual.md#single-boot-eksperimen-m4)
  dengan modul dari satu set build. Isolasi image M4 untuk pemeriksaan
  lokal. Jangan flash atau merilisnya.
- **M5.** Periksa ABI lokal. Ikuti [syarat kandidat](build/README.md#uji-lokal-dengan-satu-build).

## ABI lokal X6871

Lihat [kontrak ABI](ABI.md#abi-lokal-x6871).

## Urutan kerja

Nomor **M** menandai tahap integrasi kernel, **D** menandai seri
perubahan driver dan **SP09** menandai pekerjaan khusus firmware.
Lihat [bringup M0–M6.2](../archive/7.3/BRINGUP-PLAN.md),
[evaluasi D1–D8](../archive/7.3/MTK-COMMON-D4-D8.md) dan
[modernisasi D9](../archive/7.3/SCHED-DVFS-D9.md).
Keberhasilan bringup sebelumnya tidak menggantikan kontrol firmware baru.

| Urutan | Pekerjaan | Syarat melanjutkan |
|---|---|---|
| 1 · SP09.0–2 | Konfirmasi firmware, slot dan kontrol. Cocokkan [pin dan paket](STATUS.md#pin-aktif-dan-bukti-per-varian). | Bukti stock lengkap, kontrol [lolos audit dan boot](firmware/165SP09/MIGRATION.md#sp092--bangun-kontrol-dan-periksa-boot-awal). Simpan hash per varian. |
| 2 · SP09.3–4 | Isolasi [suspend TCPC](subsystems/charging.md#chg-001) dan [PM DRM](subsystems/display.md#disp-002). | Jalur galat dan pemulihan teruji. Tahan kandidat bila boot, keselamatan pengisian atau fungsi inti terganggu. |
| 3 · SP09.5–7 | Periksa [JPEG](subsystems/camera.md#cam-002), [GPUEB](subsystems/gpu.md#gpu-001), [thermal](subsystems/thermal.md#therm-001), [D9](subsystems/scheduler.md#sched-002) dan [daftar muat](firmware/165SP09/MODULES.md#keputusan-integrasi-sp097). | Kaitkan tiap keputusan dengan bukti. Uji regresi fungsional saat ada gejala. |
| 4 · SP09.8 | Ulangi [audit paket final](firmware/165SP09/MIGRATION.md#syarat-uji-perangkat) dan [boot](validation/boot.md). | Catat status tiap varian. Tinjau regresi dan patch sementara sebelum promosi. |

Jika pin berpindah, unduh acuan yang sama dan ulangi pemeriksaan
terdampak. Gunakan [kontrol historis](validation/history/builds.md#kontrol-sp092)
untuk mengisolasi perubahan. Pertahankan perbedaan antara hasil host,
boot dan fungsi.

## M6–M8 — Uji perangkat dan stabilisasi

Berdasarkan keputusan 16 Desember 2026, gunakan pengujian fungsional
sebagai panduan saat ada gejala. Bedakan hasil build, boot dan fungsi
perangkat.

- **M6.** Verifikasi boot pada firmware 165SP09, sentuhan recovery dan
  deteksi perangkat inti.
- **M7.** Bandingkan fungsi inti dengan stock 165SP09 dan build
  kontrol 7.3 pada firmware yang sama. Periksa [regresi yang diketahui](TRACKER.md) dan
  [cakupan runtime](../archive/7.3/TRACKER-HISTORY.md#4-known-limitation--cakupan-uji-m7m8)
  termasuk scheduler, PELT, VIP, Rust Binder, Hiber dan IncFS.
- **M8.** Uji reboot, suspend/resume, deep sleep dan beban GPU/Binder.
  Bandingkan suhu serta konsumsi daya. Tinjau syarat pelepasan patch
  sementara dan periksa hasil audit seri final.

### Menjadikan 7.3 profil utama

Rencana final 26 Desember 2026. **Belum ada tahap yang dijalankan.**
Profil pindah dari `experiment/7.3/` ke `profiles/7.3/`. Pemindahan ini
tidak mengubah kernel, modul atau image, jadi tidak menunggu uji di
perangkat atau pembekuan KMI.

| Tahap | Isi | Syarat mulai |
|---|---|---|
| 1. Pindahkan profil | Lokasi, tautan dan aturan kerja | Persetujuan maintainer |
| 2. Lepas label eksperimental | Status di README, AGENTS dan dokumen 7.3 | M7–M8 dan [syarat rilis publik](ABI.md#syarat-rilis-publik) terpenuhi, lalu disetujui maintainer |
| 3. Bekukan `6.18-lts` | Tag, arsip dan pembersihan akar repo | Tahap 2 selesai dan disetujui maintainer |

Akar repo belum dipakai untuk 7.3 karena `setup.sh` dan `build.sh` di sana
masih khusus 6.18. `profiles/7.3/` berada di kedalaman yang sama dengan
lokasi lama, sehingga jalur relatif di dalam profil tetap berlaku.

**Tahap 1. Pindahkan profil**

Kerjakan dalam tiga commit dan push sekaligus. Tautan arsip rusak di
antara commit pertama dan kedua.

1. Pindahkan 113 berkas dengan `git mv`. Perbarui sekitar 150 rujukan di
   skrip, tes, workflow dan dokumen. Biarkan permalink yang memuat SHA
   commit karena berkasnya memang masih di lokasi lama pada commit itu.
2. Perbaiki tujuan 41 tautan di 9 berkas arsip tanpa mengubah teksnya.
3. Perbarui aturan di `AGENTS.md`, `README.md`, indeks dokumentasi dan
   tabel cabang di dokumen ini. Sebut 7.3 profil utama dan 6.18 profil
   lama. Status rilis tetap eksperimental.

Uji coba di salinan terpisah lulus pemeriksaan tautan dan 215 tes
(1 dilewati). Build dari lokasi baru belum dijalankan. Sebelum push:

- Jalankan pemeriksaan tautan, seluruh tes dan checkpatch.
- Bangun sekali dari lokasi baru dengan pin yang sama. ABI lokal harus
  8/8. Bandingkan modul dengan build sebelumnya dan jelaskan selisihnya.
- Gabungkan dulu perubahan dari sesi lain di `experiment/7.3/`.

Perintah lama di `experiment/7.3/` berhenti berfungsi dan tidak diberi
symlink. Nama cabang, pin, workspace, direktori `M4-experimental` dan nama
image tidak berubah. Jika bermasalah, balikkan ketiga commit.

**Tahap 2. Lepas label eksperimental**

Catat hash image yang lulus di [STATUS](STATUS.md), lalu ubah status di
README, AGENTS, README profil dan dokumen 7.3 dalam satu commit.

**Tahap 3. Bekukan 6.18-lts**

1. Beri tag manifest terakhir yang dapat membangun 6.18 dan catat commit
   ketiga sumbernya di [status 6.18](../6.18/STATUS.md).
2. Pindahkan dokumen 6.18 ke arsip. Pertahankan [panduan porting](../6.18/guides/PORT.md)
   sebagai dokumen aktif karena alat 7.3 masih khusus X6871. Arahkan
   langkah 6.18 di panduan itu ke tag.
3. Hapus skrip, manifest, patch, alat dan tes khusus 6.18 dari akar repo.
   Pertahankan `devices/x6871/` dan alat yang masih dipakai 7.3.
4. Putuskan apakah akar repo perlu `setup.sh` dan `build.sh` untuk 7.3.

### Backport ke 6.18-lts

Setelah [evaluasi D1–D8](../archive/7.3/MTK-COMMON-D4-D8.md#kriteria-selesai-dan-keputusan-backport),
audit kandidat dan uji regresi gabungan, nilai kebutuhan, dependensi
dan risiko tiap commit. Bila disetujui, sesuaikan dengan API 6.18 lalu
jalankan build, audit ABI dan uji perangkat 6.18 secara terpisah.
