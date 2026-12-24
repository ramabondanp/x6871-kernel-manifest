# Kernel Infinix GT 20 Pro (X6871)

Port Linux tidak resmi buat **Infinix GT 20 Pro (X6871, MediaTek MT6895)**.
Repo ini cuma manifest dan skrip. Pakai buat build kernel dan modul.
Tanpa download seluruh sumber Android. Bukan ROM Android.

**Pengembangan utama dan setup baru memakai Linux 7.3** (profil `full`).
Mulai dari [setup 7.3](docs/7.3/build/ci.md#server-sementara).
Status rilis masih eksperimental. Belum ada rilis biner publik.

## Profil kernel

| Profil | Peran | Jalur build | Dokumentasi |
|---|---|---|---|
| **`7.3`** | Pengembangan utama | Hanya Single Boot | [Panduan build](docs/7.3/build/README.md) · [Status uji](docs/7.3/STATUS.md) |
| **`6.18-lts`** | Stabil lama. Pengembangan tidak aktif | Single Boot | [Panduan build](docs/6.18/guides/BUILD.md#build) · [Status uji](docs/6.18/STATUS.md) |
| `6.12` | Arsip. Tidak dirawat | — | [Panduan lama](docs/archive/6.12/BUILD-AND-FLASH.md) |

Single Boot satukan kernel + modul wajib dalam satu `boot.img`.
Cek hasil uji varian yang dipakai: standar atau KernelSU.

## Kompatibilitas perangkat

- Hanya X6871 didukung. Firmware acuan profil stabil: **Android 16 / XOS 16.3.0** (`X6871-16.3.0.155SP20`). Jangan pasang di Android/XOS lebih lama.
- **Target 7.3 adalah firmware lengkap `X6871-16.3.0.165SP09`.** Firmware `16.3.0.155` boleh dipakai untuk uji boot. Varian KernelSU pernah berhasil boot di sana, tapi fungsinya belum diuji. Lakukan [pemeriksaan firmware dan pemulihan](docs/7.3/firmware/165SP09/README.md#sebelum-memasang).
- Pertahankan DTB dan `dtbo.img` bawaan.
- Di stabil, `setup.sh` pasang patch **lewati cek SELinux `firmware_load`** saat kernel baca firmware. Termasuk saat policy SELinux menolak. Baca [dampak keamanan dan alternatifnya](docs/6.18/guides/SELINUX.md).

## Build

Siapkan Linux x86-64, Git, [Repo](https://gerrit.googlesource.com/git-repo/), Python 3,
`zstd`, `lz4`, `cpio`, dan disk cukup buat sumber + hasil build. Ikuti panduan profil di tabel atas.

### 7.3 untuk pengembangan dan setup baru

Mulai dari [sinkronisasi 7.3](docs/7.3/build/ci.md#server-sementara) di workspace terpisah.
Profil `full` pakai [fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3). Manifest kunci [kernel](experiment/7.3/local_manifest-7.3.xml)
dan [modul](experiment/7.3/full.lock). Dari `ws`, jalankan
`"$MANIFEST_ROOT/experiment/7.3/build-kernelsu.sh"` tiap ada perubahan.
Satu build hasilkan standar + KernelSU di `../out-7.3`, sekalian audit ABI lokal. Build berikut ganti hasil sebelumnya.

**Jangan flash. Jangan rilis image tahap pengemasan.** Pakai salinan ekspor
setelah [verifikasi kandidat](docs/7.3/build/README.md#uji-lokal-dengan-satu-build).
Rilis publik wajib **8/8 ABI resmi AOSP**.

### 6.18-lts untuk profil lama

Skrip `setup.sh` dan `build.sh` di akar repo khusus 6.18.

Pasang [manifest dasar](local_manifest-6.18.xml) + [overlay LTS](local_manifest-6.18-lts.xml).
Keduanya build GKI lokal dari `android17-6.18-lts`. Tanpa overlay, manifest dasar pakai GKI pembanding (`r13` di panduan build).

Sudah build modul + GKI? Jalankan [skrip Single Boot](tools/build-single-boot.sh) pakai `--verify`.
Cek modul dulu. Baru kemas image standar. Mau sekalian KernelSU? Arahkan `KERNELSU_RAMDISK` ke ramdisk cocok. Tambah `--with-kernelsu`.

## Sebelum flash

Single Boot stabil: cuma partisi `boot` diubah.
Ikuti [prosedur flash dan rollback](docs/6.18/guides/FLASH-AND-TEST.md#3-flash-dan-rollback).

- Bootloader harus terbuka. Image build tidak ditandatangani.
- Backup data. Siapkan image bawaan dari firmware cocok buat pemulihan.
- Audit statis + verifikasi KMI/ABI **8/8** harus lulus dulu. Baru flash.
- Jangan campur image beda generasi KMI atau beda set build.

## Dokumentasi dan sumber

- [Indeks dokumentasi](docs/README.md): panduan, pemetaan perangkat, isu, arsip.
- Transsion MediaTek lain? Mulai dari [panduan porting](docs/6.18/guides/PORT.md).
- Untuk [modul perangkat](https://github.com/ramabondanp/alps-kernel_device_modules) dan
  [modul vendor](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules), pakai
  [cabang yang sesuai dengan profil](docs/7.3/PLAN.md#keputusan-repositori-dan-cabang).

## Kredit dan lisensi

Sebagian driver tidak dipublikasi. Direkonstruksi dari modul `.ko` bawaan X6871.

- GKI: [AOSP](https://android.googlesource.com/kernel/common)
- Basis MediaTek: [Motorola](https://github.com/MotorolaMobilityLLC/kernel-kernel_device_modules-6.12)
- Modul tambahan: [OPPO Reno12 (MT6896)](https://github.com/oppo-source/android_kernel_modules_oppo_mt6896/tree/oppo/mt6896_b_16.0_reno12)
- Driver Pixelworks Iris5: [OnePlus MT6895 (5.10)](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895/tree/oneplus/mt6895_v_15.0.0_ace)
- Driver Transsion: [Infinix Open Source Center](https://opensource.dev.infinixmobility.com/)

Repo ini lisensi [GPL-2.0](LICENSE).
