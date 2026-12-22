<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana Porting X6871 ke Linux 7.3

[Roadmap](ROADMAP.md) · [Kontrak ABI](ABI.md) · [Status fase dan hasil uji](STATUS.md#ringkasan-fase-m0m8) ·
[Migrasi 165SP09](firmware/165SP09/MIGRATION.md) · [Panduan build](BUILD.md)

Target eksperimen adalah **Single `boot.img` pada X6871 165SP09**.
Pengguna wajib [memperbarui firmware lengkap](firmware/165SP09/README.md#sebelum-memasang)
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
bersih pada [pin fork](../../experiment/7.3/local_manifest-7.3.xml).
Fork sudah memuat [integrasi awal](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series).
Terapkan [patch pengemasan](../../experiment/7.3/patches/single-boot/series)
di M4 pada alur lama. [Relink bawaan](BUILD.md#uji-relink-dari-objek-m3)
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
  [audit fitur dan UAPI](BUILD.md#audit-fitur-dan-uapi) lulus saat
  [integrasi modul](BUILD.md#integrasi-m35).
- **M4.** Kemas [Single Boot 64 MiB](BUILD.md#single-boot-eksperimen-m4)
  dengan modul dari satu set build. Isolasi image M4 untuk pemeriksaan
  lokal. Jangan flash atau merilisnya.
- **M5.** Periksa ABI lokal. Ikuti [syarat kandidat](BUILD.md#uji-lokal-dengan-satu-build).

## ABI lokal X6871

Lihat [kontrak ABI](ABI.md#abi-lokal-x6871).

## M6–M8 — Uji perangkat dan stabilisasi

Lihat [roadmap dan syarat kelulusan](ROADMAP.md#m6m8--uji-perangkat-dan-stabilisasi).

### Promosi setelah M8

Lihat [roadmap dan syarat kelulusan](ROADMAP.md#promosi-setelah-m8).

### Backport ke 6.18-lts

Lihat [roadmap dan syarat kelulusan](ROADMAP.md#backport-ke-618-lts).
