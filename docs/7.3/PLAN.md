<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana Porting X6871 ke Linux 7.3

[Urutan kerja](#urutan-kerja) · [Kontrak ABI](ABI.md) · [Status fase dan hasil uji](STATUS.md#ringkasan-fase-m0m8) ·
[Migrasi 165SP09](firmware/165SP09/MIGRATION.md) · [Panduan build](build/README.md)

Target profil ini adalah **Single `boot.img` pada X6871 165SP09**.
[Firmware 155 boleh dipakai untuk uji boot](firmware/165SP09/README.md#uji-boot-pada-firmware-155),
tetapi kelulusan M7 dan M8 tetap memerlukan firmware lengkap 165SP09.
Jalur lima image 7.3 ditunda. Profil [6.18-lts](../archive/6.18/STATUS.md)
sudah dibekukan.

## Keputusan repositori dan cabang

Manifest tetap di `main` dengan profil 7.3 di [`profiles/7.3/`](../../profiles/7.3/README.md)
dan ruang kerja kernel terpisah dari versi lain. Profil ini
[menjadi profil utama](#menjadikan-73-profil-utama) pada 27 Desember 2026.

| Repositori | Dibekukan (`6.18-lts`) | Profil utama (`7.3`) |
|---|---|---|
| `x6871-kernel-manifest` | [Commit `257808676f48`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/257808676f48c0ecb1ee1e7bd3e106faeb567581) | `main`, profil di `profiles/7.3/` |
| `alps-kernel_device_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `a1c44ef086a3`) |
| `alps-vendor_mediatek_kernel_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `277ebdd3672a`) |
| `common` | AOSP `android17-6.18-lts` | [Fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3) pada `x6871-android18-7.3`, di atas AOSP `android18-7.3-lts` dan [merge stable](LTS-MERGE.md) |

Manifest dasar tetap `common-android18-7.3`. Pertahankan checkout utama
bersih pada [pin fork](../../profiles/7.3/local_manifest-7.3.xml).
Fork sudah memuat [integrasi awal](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series).
Terapkan [patch pengemasan](../../profiles/7.3/patches/single-boot/series)
di M4 pada alur lama. [Relink bawaan](build/manual.md#uji-relink-dari-objek-m3)
memasang seri lebih awal di lab M3 terisolasi. Periksa [bukti per pin](STATUS.md#fork-common)
sebelum mengubah pin fork. DTB dan DTBO stock tetap utuh.
[Alur modul](../../profiles/7.3/MODULES.md) mengatur commit dan tree
di [full.lock](../../profiles/7.3/full.lock).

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

Dijalankan 27 Desember 2026 atas permintaan maintainer.

| Tahap | Hasil |
|---|---|
| 1. Pindahkan profil | Selesai. `experiment/7.3/` menjadi `profiles/7.3/`. Kedalaman direktori sama, sehingga jalur relatif di dalam profil tetap berlaku. |
| 2. Lepas label eksperimental | Selesai. Maintainer melepas label sebelum uji di perangkat lengkap. [Syarat rilis publik](ABI.md#syarat-rilis-publik) tidak berubah dan belum terpenuhi. |
| 3. Bekukan `6.18-lts` | Selesai. Skrip, patch, alat dan tes khusus 6.18 hanya ada di commit `257808676f48`. [Dokumennya diarsipkan](../archive/6.18/STATUS.md). `devices/x6871/` dan alat yang masih dipakai 7.3 tetap di akar repo. |

Kernel, modul, pin, nama cabang, workspace, direktori `M4-experimental`
dan nama image tidak berubah. Perintah lama di `experiment/7.3/` berhenti
berfungsi. Permalink yang memuat SHA commit tetap menunjuk lokasi lama.

Satu build dari lokasi baru lulus ABI lokal 8/8 dan pemeriksaan struktur
privat. KCFI memeriksa 89 pasangan M5 tanpa selisih. Symvers dan keempat
daftar muat sama dengan [build VFP 40 Hz](validation/history/builds.md#build-7311-dengan-batas-vfp-40-hz).
Dari 504 modul, hanya `ccci_dpmaif.ko` yang isinya berubah karena
[pin modem](STATUS.md#build-7311-dengan-bandwidth-modem). Tiga modul lain hanya
berbeda pada ID build. Paket build ini tidak diuji boot (**NOT RUN**).

Akar repo tidak diberi `setup.sh` dan `build.sh` baru. Jalankan skrip dari
`profiles/7.3/`. [Panduan porting](../hardware/PORT.md) tetap aktif, tetapi
langkah 6.18 di dalamnya memerlukan checkout commit tersebut.
