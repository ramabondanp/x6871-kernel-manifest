<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Status X6871 di Linux 7.3

**12 Desember 2026 — M1 lulus.** Kleaf menghasilkan GKI arm64
`7.3.1-android18-0-gf737500ce56a-4k`. Analisis target perangkat
X6871 lulus dengan `--nobuild`. [M2](PLAN.md#m1m2--bangun-gki-lalu-kompilasi-modul-minimum)
dimulai dari kompilasi driver minimum MT6895.

**Belum ada image Single Boot X6871 yang siap diuji.** Kompilasi OOT,
`modpost` OOT, pemindaian CFI biner OOT, pengemasan dan uji perangkat
belum dilakukan. ABI resmi **NOT RUN** karena `gki/aarch64/abi.stg`
belum tersedia. Tetap wajib **8/8 PASS** sebelum uji perangkat.

## Revisi yang diuji

[Manifest 7.3](../../experiment/7.3/local_manifest-7.3.xml) dan HEAD
52 proyek cocok setelah sinkronisasi. Cabang default kedua repo modul
tetap 6.18. [Panduan build](BUILD.md#build-gki-dan-analisis-mgk)
menjelaskan cara memperbarui workspace M0.

| Komponen | Revisi |
|---|---|
| AOSP | Manifest `738ede0f697c`, common `f737500ce56a` tanpa patch, Kleaf `f52b9bdfe10e` |
| Aturan Motorola | `bazel_common_rules` `945be1eb455a`, `bazel_mgk_rules` `1c28234db362` dengan [patch pada salinan](../../experiment/7.3/patches/) |
| Device | [Header APU dan scheduler](https://github.com/ramabondanp/alps-kernel_device_modules/commit/96c5896730bf4f0f0da71f6c2eb8ff9a96bbb1f4), lalu [target dan modul 7.3](https://github.com/ramabondanp/alps-kernel_device_modules/commit/e0161c185154a493feafd8241511d1485cd4aa7d) |
| Vendor | [Mali A16W](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/commit/dd8e99dde2bc64efd5fe7f697c9c802156e2e433) |
| Toolchain | Bazel 9.2.0, Clang `r596125`, Rust `1.98.1.p1` dari `linux-musl-x86` |

## Hasil M1

| Pemeriksaan | Hasil |
|---|---|
| Build GKI | Tiga target lulus, 1.217 aksi dalam 26 menit 59 detik dengan empat pekerjaan paralel. Ulang dengan pin final memakai 1.214 hasil cache dan selesai dalam 33 detik. |
| Konfigurasi | Arm64 4 KiB, KMI 0, Rust, CFI, `MODVERSIONS` dan `MODULE_SIG_ALL` aktif. Build lokal `notrim` dengan `CONFIG_LTO_NONE=y`. |
| Modul | 90 modul produksi sesuai daftar MGK dan `system_dlkm.modules.load`. 40 modul KUnit terpisah. Seluruh 90 tanda tangan produksi diverifikasi dengan OpenSSL CMS dan sertifikat publik dari build yang sama. |
| MGK | Analisis `mgk_64_k73_customer_modules_install.user` lulus. `bazel cquery` mengonfirmasi `//common:pahole`, daftar `base`, header scheduler dan devfreq, lima sumber APU serta satu sumber Mali A16W. |
| Header | `check-private-structs.py` lulus untuk `vb2_dc_buf`, tujuh struct yang dipantau dan 109 header privat. Uji kompilasi terpisah untuk `linux/devfreq-governor.h` menghasilkan objek AArch64. |
| Regresi | 19 tes manifest dan lima tes allowlist perangkat lulus. Jalur 6.18 diuji melalui tes host tanpa membangun ulang kernel 6.18. |
| Ruang | Sekitar 4,6 GiB untuk direktori output GKI dan analisis MGK setelah build. Angka ini belum mencakup puncak pemakaian saat kompilasi OOT atau staging. |

### SHA-256 acuan M3

Checksum berikut sama pada build pertama dan pengulangan dengan cache.
Kunci tanda tangan dibuat saat build. Ukur kembali setiap set build baru.

| Berkas | SHA-256 |
|---|---|
| `Image` | `23e3c80bfa0ffd1bc54f4e81b09df916aeddaf92d9cbebc430a26039c5c05265` |
| `vmlinux` | `30330723543aaee6333a6f4e4f31885078bc33c3ff8f9f626510b2b4271d05c2` |
| `Module.symvers` | `80e8dd7add205c9e06c038c58990fea6ce23f1ffaaa756af7d5522f90cdbdb6a` |
| `system_dlkm.modules.load` | `e548d337fed74034224fa4f78b6d87f778294e2dae0058d5e26237698f657b02` |

### Temuan untuk M2 dan M3

`Module.symvers` berisi 17.949 ekspor, termasuk `__dynamic_pr_debug`
dan dua tracepoint `rwsem` yang kembali di cabang utama. Seluruh 15
[hook historis yang hilang](PORTING-ANALYSIS.md) tetap tidak ditemukan,
demikian pula `__sched_proxy_exec` dan `__scx_switched_all`. Angka 15
berasal dari pembandingan dengan impor historis 6.18. Hitung ulang
setelah modul 7.3 berhasil dibangun. Ekspor pada build lokal `notrim`
tidak menjamin sebuah simbol masuk daftar ABI resmi.

Pertahankan `cfg80211`, `mac80211`, `zram`, `zsmalloc` dan `incrementalfs`
dari GKI saat menyusun staging. Periksa konsumen dan urutan muat
sebelum memangkas daftar OOT.
