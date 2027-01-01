# Kernel Infinix GT 20 Pro (X6871)

Port Linux tidak resmi buat **Infinix GT 20 Pro (X6871, MediaTek MT6895)**.
Repo ini cuma manifest dan skrip. Pakai buat build kernel dan modul.
Tanpa download seluruh sumber Android. Bukan ROM Android.

**Pengembangan utama dan setup baru memakai Linux 7.3** (profil `full`).
Mulai dari [Build 7.3](#build-73). Belum ada rilis biner publik karena [uji di perangkat](docs/7.3/ABI.md#syarat-rilis-publik) belum lengkap.

## Profil kernel

| Profil | Peran | Jalur build | Dokumentasi |
|---|---|---|---|
| **`7.3`** | Pengembangan utama | Hanya Single Boot | [Panduan build](docs/7.3/build/README.md) · [Status uji](docs/7.3/STATUS.md) |
| `mainline` | Eksperimen Linux 7.4 | Hanya Single Boot | [Panduan dan status](docs/mainline/README.md) |
| `6.18-lts` | Arsip. Dibekukan 27 Desember 2026 | Hanya dari [commit `257808676f48`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/257808676f48c0ecb1ee1e7bd3e106faeb567581) | [Status terakhir](docs/archive/6.18/STATUS.md) |
| `6.12` | Arsip. Tidak dirawat | — | [Panduan lama](docs/archive/6.12/BUILD-AND-FLASH.md) |

Single Boot satukan kernel + modul wajib dalam satu `boot.img`.
Cek hasil uji varian yang dipakai: standar atau KernelSU.

## Kompatibilitas perangkat

Hanya X6871 didukung. Pertahankan DTB dan `dtbo.img` bawaan.

| Profil | Firmware target | Firmware lain |
|---|---|---|
| `7.3` | `X6871-16.3.0.165SP09` | `16.3.0.155` boleh buat [uji boot](docs/7.3/firmware/165SP09/README.md#uji-boot-pada-firmware-155). Baru varian KernelSU yang pernah boot. Fungsinya belum diuji. |
| `6.18-lts` | `X6871-16.3.0.155SP20` (Android 16 / XOS 16.3.0) | Jangan pasang di Android/XOS lebih lama. |

## Build 7.3

Siapkan Linux x86-64 dan sekitar **25 GiB** ruang kosong.
Contoh waktu: sekitar 30 menit di mesin 4 vCPU dan RAM 14 GiB, belum termasuk sinkronisasi.
Di Ubuntu 24.04, pasang paket ini dulu:

```bash
sudo apt-get install bc bison build-essential cmake cpio curl flex git kmod \
    libdw-dev libelf-dev libssl-dev lz4 openssl python3 rsync tzdata xz-utils \
    zlib1g-dev zstd
```

Ambil sumber dan toolchain ke workspace baru. Kalau cuma mau build, clone dangkal cukup.

```bash
git clone --depth=1 https://github.com/ramabondanp/x6871-kernel-manifest.git
cd x6871-kernel-manifest
export MANIFEST_ROOT="$PWD"
./profiles/7.3/sync.sh ../x6871-7.3
```

Build dari workspace itu. Ulangi perintah terakhir tiap ada perubahan.

```bash
cd ../x6871-7.3/ws
"$MANIFEST_ROOT/profiles/7.3/build.sh"
```

Satu build hasilkan image standar + KernelSU di `../out-7.3`, sekalian audit ABI lokal. Build berikut ganti hasil sebelumnya.
Audit lulus? Ekspor salinan yang mau dipasang atau disimpan.

```bash
python3 "$MANIFEST_ROOT/profiles/7.3/tools/image/export_boot.py" ../out-7.3/work ../out-7.3/audit ../unduhan
```

Profil ini pakai [fork kernel X6871](https://github.com/ramabondanp/android_kernel_common-7.3). Pin [kernel dan modul](profiles/7.3/full.lock)
serta [toolchain](profiles/7.3/toolchain.lock) dikunci di manifest. Server kecil atau masalah saat build? Buka [panduan server](docs/7.3/build/ci.md#server-sementara)
dan [panduan build](docs/7.3/build/README.md).

## Flash dan pemulihan

- Bootloader harus terbuka. Image build tidak ditandatangani.
- Backup data. Siapkan `boot` bawaan dari versi firmware yang terpasang buat pemulihan.
- **Flash cuma salinan hasil ekspor.** Jangan pakai image mentah di `../out-7.3/work`.
- Audit statis + verifikasi ABI lokal **8/8** harus lulus dulu.
- Jangan campur image beda generasi KMI atau beda set build.

Single Boot cuma ubah partisi `boot`. Ikuti langkah profil yang dipakai:

- **7.3:** [pemeriksaan awal](docs/7.3/validation/boot.md#sebelum-boot), lalu [flash dan rollback](docs/7.3/validation/boot.md#flash-dan-rollback).
- **6.18-lts:** [flash dan rollback](docs/archive/6.18/FLASH-AND-TEST.md#3-flash-dan-rollback).

Rilis publik 7.3 wajib lulus [audit lokal dan uji di perangkat](docs/7.3/ABI.md#syarat-rilis-publik). Belum ada image yang memenuhi semua syaratnya.
Kernel dan modul dibuat dari satu build. Modul pihak ketiga untuk GKI resmi bisa ditolak.

## Profil 6.18-lts

Profil ini sudah dibekukan. Skrip dan patchnya tidak ada lagi di `main`.
Ambil dari commit terakhirnya bila perlu membangunnya:

```bash
git fetch origin main
git worktree add ../x6871-manifest-6.18 257808676f48
```

Ikuti [panduan build 6.18](docs/archive/6.18/BUILD.md#sebelum-mulai) dari direktori itu.
`setup.sh` di sana pasang patch **lewati cek SELinux `firmware_load`** saat kernel baca firmware. Termasuk saat policy SELinux menolak.
Baca [dampak keamanan dan alternatifnya](docs/archive/6.18/SELINUX.md).

## Dokumentasi dan sumber

- [Indeks dokumentasi](docs/README.md): panduan, pemetaan perangkat, isu, arsip.
- Transsion MediaTek lain? Mulai dari [panduan porting](docs/hardware/PORT.md). Alat 7.3 masih khusus X6871.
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
