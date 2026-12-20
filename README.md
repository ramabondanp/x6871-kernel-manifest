# Kernel Infinix GT 20 Pro (X6871)

Port Linux tidak resmi untuk **Infinix GT 20 Pro (X6871, MediaTek MT6895)**.
Gunakan manifest dan skrip di sini untuk membangun kernel dan modulnya tanpa mengunduh seluruh sumber Android.
Proyek ini tidak menghasilkan ROM Android.

**Belum ada rilis biner publik.** Untuk pemakaian harian, pilih profil stabil dan bangun image sendiri.

## Profil kernel

| Profil | Peran | Jalur build | Dokumentasi |
|---|---|---|---|
| **`6.18-lts`** | Stabil, untuk pemakaian harian | Single Boot (utama) | [Panduan build](docs/guides/BUILD.md#build) · [Status uji](docs/6.18/STATUS.md) |
| **`7.3`** | Eksperimen aktif | Hanya Single Boot | [Panduan build](docs/7.3/BUILD.md) · [Status uji](docs/7.3/STATUS.md) |
| `6.12` | Arsip, tidak lagi dirawat | — | [Panduan lama](docs/archive/6.12/BUILD-AND-FLASH.md) |

Single Boot menyatukan kernel dan modul yang diperlukan dalam satu `boot.img`.
Periksa hasil uji untuk varian yang akan dipakai, standar atau KernelSU.

## Kompatibilitas perangkat

- Hanya X6871 yang didukung. Acuan firmware bawaan untuk profil stabil adalah
  **Android 16 / XOS 16.3.0** (`X6871-16.3.0.155SP20`). Jangan pasang pada Android atau XOS yang lebih lama.
- **Untuk kandidat 7.3 seri 165SP09, perbarui firmware lengkap ke
  `X6871-16.3.0.165SP09` sebelum memasang kernel.** 155SP20 tidak didukung
  pada seri ini. Ikuti [pemeriksaan firmware dan pemulihan](docs/7.3/sp09/README.md#sebelum-memasang).
- Pertahankan DTB dan `dtbo.img` bawaan perangkat.
- Pada profil stabil, `setup.sh` memasang patch yang **melewati pemeriksaan SELinux `firmware_load`**
  saat kernel membaca firmware, termasuk ketika kebijakan SELinux menolaknya.
  Baca [dampak keamanan dan alternatifnya](docs/guides/SELINUX-6.18.md).

## Build

Siapkan Linux x86-64, Git, [Repo](https://gerrit.googlesource.com/git-repo/), Python 3,
`zstd`, `lz4`, `cpio` dan ruang disk untuk sumber serta hasil build. Ikuti panduan profil di tabel.

### Stabil

Pasang [manifest dasar](local_manifest-6.18.xml) dan [overlay LTS](local_manifest-6.18-lts.xml)
untuk membangun GKI lokal dari `android17-6.18-lts`. Tanpa overlay, manifest dasar
memilih GKI pembanding (`r13` di panduan build).

Setelah membangun modul dan GKI, jalankan [skrip Single Boot](tools/build-single-boot.sh)
dengan `--verify` untuk memeriksa modul sebelum mengemas image standar.
Untuk membuat varian KernelSU sekaligus, arahkan `KERNELSU_RAMDISK` ke berkas
ramdisk yang sesuai dan tambahkan `--with-kernelsu`.

### Eksperimen

Mulai dari [sinkronisasi pertama](docs/7.3/BUILD.md#sinkronisasi-pertama) di ruang kerja terpisah.
Profil `full` memakai [manifest 7.3](experiment/7.3/local_manifest-7.3.xml) untuk mengunci revisi kernel
dan [full.lock](experiment/7.3/full.lock) untuk revisi modul perangkat dan vendor.
[build-kernelsu.sh](experiment/7.3/build-kernelsu.sh) membuat image standar dan KernelSU serta menjalankan audit ABI lokal.

**Jangan flash atau rilis image dari tahap pengemasan eksperimen.** Untuk
[uji lokal perubahan Single Boot](docs/7.3/BUILD.md#uji-lokal-dengan-satu-build)
gunakan salinan hasil ekspor setelah audit. Kandidat final memerlukan
[build independen](docs/7.3/BUILD.md#build-independen-m56).
Rilis publik memerlukan **8/8 ABI resmi AOSP**.

## Sebelum flash

Untuk Single Boot stabil, hanya partisi `boot` yang perlu diubah.
Ikuti [prosedur flash dan rollback](docs/guides/FLASH-AND-TEST.md#3-flash-dan-rollback).

- Pastikan bootloader sudah terbuka. Image hasil build tidak ditandatangani.
- Cadangkan data dan siapkan image bawaan dari firmware yang sesuai untuk pemulihan.
- Pastikan audit statis dan verifikasi KMI/ABI **8/8** lulus sebelum flash.
- Jangan mencampur image dari generasi KMI atau set build yang berbeda.

## Dokumentasi dan sumber

- [Indeks dokumentasi](docs/README.md) mencakup panduan, pemetaan perangkat keras, isu dan arsip.
- Untuk perangkat Transsion MediaTek lain, mulai dari [panduan porting](docs/guides/PORT.md).
- Untuk [modul perangkat](https://github.com/ramabondanp/alps-kernel_device_modules) dan
  [modul vendor](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules), gunakan
  [cabang yang sesuai dengan profil](docs/7.3/PLAN.md#keputusan-repositori-dan-cabang).

## Kredit dan lisensi

Sebagian kode driver yang tidak dipublikasikan direkonstruksi dari modul `.ko` bawaan X6871.

- GKI dari [AOSP](https://android.googlesource.com/kernel/common)
- Basis MediaTek dari [Motorola](https://github.com/MotorolaMobilityLLC/kernel-kernel_device_modules-6.12)
- Modul tambahan dari [OPPO Reno12 (MT6896)](https://github.com/oppo-source/android_kernel_modules_oppo_mt6896/tree/oppo/mt6896_b_16.0_reno12)
- Driver Pixelworks Iris5 dari [OnePlus MT6895 (5.10)](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895/tree/oneplus/mt6895_v_15.0.0_ace)
- Driver Transsion dari [Infinix Open Source Center](https://opensource.dev.infinixmobility.com/)

Repositori ini berlisensi [GPL-2.0](LICENSE).
