<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana Porting X6871 ke Linux 7.3

[Status fase dan hasil uji](STATUS.md#ringkasan-fase-m0m8) ·
[Migrasi 165SP09](sp09/PLAN.md) · [Panduan build](BUILD.md)

Target eksperimen adalah **Single `boot.img` pada X6871 165SP09**.
Pengguna wajib [memperbarui firmware lengkap](sp09/README.md#sebelum-memasang)
sebelum memasang kandidat seri ini.
Jalur lima image 7.3 ditunda. Profil [6.18-lts](../6.18/STATUS.md)
tetap terpisah.

## Keputusan repositori dan cabang

**Disepakati 12 Desember 2026.** Manifest tetap di `main` dengan profil 7.3
terisolasi di [`experiment/7.3/`](../../experiment/7.3/README.md) dan ruang
kerja kernel terpisah dari 6.18.

| Repositori | Jalur stabil (`6.18-lts`) | Jalur eksperimen (`7.3`) |
|---|---|---|
| `x6871-kernel-manifest` | `main`, skrip di root | `main`, profil di `experiment/7.3/` |
| `alps-kernel_device_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `a1c44ef086a3`) |
| `alps-vendor_mediatek_kernel_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `277ebdd3672a`) |
| `common` | AOSP `android17-6.18-lts` | [Fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3) pada `x6871-android18-7.3`, berbasis AOSP `android18-7.3-lts` |

Manifest dasar tetap `common-android18-7.3`. Pertahankan checkout utama
dan salinan M3 bersih pada [pin fork](../../experiment/7.3/local_manifest-7.3.xml).
Fork sudah memuat [integrasi awal](../../experiment/7.3/patches/common-7.3/series).
Terapkan [patch pengemasan](../../experiment/7.3/patches/single-boot/series)
di M4 pada alur biasa. [Uji relink](BUILD.md#uji-relink-dari-objek-m3)
memasang seri lebih awal di lab M3 terisolasi. Pertahankan pin fork
sampai satu build penuh Kleaf membuktikan penggunaan ulang objek, hasil
audit dan anggaran sumber daya. DTB dan DTBO stock tetap utuh.
[Alur modul](../../experiment/7.3/MODULES.md) mengatur commit dan tree
di [full.lock](../../experiment/7.3/full.lock).

## Integrasi dan pengemasan

[Bringup awal M0–M6.2](../archive/7.3/BRINGUP-PLAN.md) selesai.
Untuk seri 165SP09, gunakan [kontrol SP09.2](sp09/PLAN.md#sp092--bangun-kontrol-dan-periksa-boot-awal)
dan periksa kembali setiap kandidat dengan sumber yang dikemas.

- **M3.** Pertahankan Rust Binder dan kesetaraan fitur X6871 dengan
  6.18-lts, termasuk modul opsional dan konsumennya. Catat fitur yang
  belum pulih di `full`. Gunakan `minimal` untuk membandingkan modul
  pada pin fork yang sama. Pastikan `modpost` bersih dan audit fitur lulus saat
  [integrasi modul](BUILD.md#integrasi-m35).
- **M4.** Kemas [Single Boot 64 MiB](BUILD.md#single-boot-eksperimen-m4)
  dengan modul dari satu set build. Isolasi image M4 untuk pemeriksaan
  lokal. Jangan flash atau merilisnya.
- **M5.** Periksa ABI lokal. Ikuti syarat uji lokal atau kandidat final di bawah.

## ABI lokal X6871

Gunakan ABI build `full` arm64 4 KiB `notrim` dari pin dan seri patch
yang sedang diuji. Bandingkan `Module.symvers`, `vmlinux.symvers`,
`abi_symbollist.raw` dan STG dari build tersebut. Dump STG lama hanya
digunakan untuk diagnostik.

[Daftar izin lokal](../../experiment/7.3/abi/x6871/x6871.raw) berisi
1.077 simbol impor `vmlinux` di luar KMI, termasuk tiga tracepoint
`android_vh_freq_qos_*` untuk `cpudvfs.ko` sejak D5. Tambahan untuk
`trans_sched.ko` hanya `__tracepoint_android_vh_rust_binder_oneway`.
`drm_atomic_helper_unprepare_planes` untuk `mediatek_drm_v1.ko` dipakai
saat abort commit dan pelepasan prepared planes.
Task Turbo dan VIP Engine memakai `inherit_priority` dan `release_priority`
untuk status per transaksi. Kedua hook standar AOSP tidak dipakai modul
tersebut. Rust menginisialisasi status tanpa hook `transaction_init`.

CRC hook Binder di kolom `crc_m4` sudah dicocokkan dengan objek ARM64
lokal. Periksa lagi pada build penuh yang diaudit. Tinjau perubahan
bersama [daftar konsumen](../../experiment/7.3/abi/x6871/consumers.tsv)
dan [checksum](../../experiment/7.3/abi/x6871/SHA256SUMS) dalam commit
terpisah. Jangan membangkitkan daftar izin dari kandidat saat audit.

Audit statis dan [ABI lokal 8/8](BUILD.md#verifikasi-lokal-m54) wajib
sebelum uji perangkat. Untuk setiap perubahan dan kandidat final M6,
ikuti [uji lokal dengan satu build](BUILD.md#uji-lokal-dengan-satu-build).
Kriteria berikut berlaku untuk paket dari build aktif.

1. Sumber dan pin cocok.
2. KMI dan `vermagic` konsisten.
3. Ekspor terproteksi dan tanda tangan modul GKI valid.
4. Dependensi boot awal dan recovery lengkap.
5. Penyedia dan CRC semua impor cocok dengan build.
6. STG cocok dengan ekspor aktual, symvers dan cakupan KMI build.
7. Seluruh impor `vmlinux` tercakup KMI build atau daftar izin lokal.
8. Daftar muat, Build ID dan DWARF `struct rq` konsisten untuk pemakai `runqueues`.

Tinjau dan catat selisih `stgdiff` saat pin fork, konfigurasi atau seri M4
berubah. Selisih ini dan pembanding Gerrit 4468023 PS6 bersifat diagnostik.
Rilis publik memerlukan **8/8 ABI resmi AOSP** terhadap `gki/aarch64/abi.stg`
pada cabang, KMI, arsitektur dan ukuran halaman yang sesuai.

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

### Promosi setelah M8

Setelah M7–M8 lulus, **8/8 ABI resmi AOSP** tercapai pada pin KMI 1+, dan
maintainer menyetujui promosi:
1. Integrasikan tooling 7.3 dari `experiment/7.3/` ke struktur utama root
   (`tools/`, `patches/`, `local_manifest-*.xml`).
2. Perbarui panduan pengguna (`README.md`, `docs/guides/`) dan profil default.
3. Putuskan pemeliharaan atau pengarsipan `6.18-lts` secara terpisah.

### Backport ke 6.18-lts

Setelah [evaluasi D1–D8](../archive/7.3/MTK-COMMON-D4-D8.md#kriteria-selesai-dan-keputusan-backport),
audit kandidat dan uji regresi gabungan, nilai kebutuhan, dependensi
dan risiko tiap commit. Bila disetujui, sesuaikan dengan API 6.18 lalu
jalankan build, audit ABI dan uji perangkat 6.18 secara terpisah.
