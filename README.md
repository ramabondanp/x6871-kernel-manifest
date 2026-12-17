# Kernel Infinix GT 20 Pro (X6871) — Port Linux 6.18 (Stabil) dan 7.3 (Eksperimen)

Repo ini berisi manifest dan skrip untuk membangun kernel Linux untuk Infinix GT 20 Pro (X6871, MediaTek MT6895). Ada dua profil yang dirawat:

- **`6.18-lts`** — profil stabil dan default, dipakai harian lewat jalur utama Single `boot.img`.
- **`7.3`** — eksperimen aktif, belum untuk rilis; target saat ini hanya Single `boot.img`.

Repo ini **bukan** untuk membangun ROM Android (`system.img`, `vendor.img`, dan sejenisnya).

Profil stabil dipasang di atas firmware bawaan X6871 (**Android 16 / XOS 16.3.0**, referensi `X6871-16.3.0.155SP20`). `dtb` dan `dtbo.img` tetap memakai bawaan perangkat.

Ini port tidak resmi. Driver diadaptasi dari source donor, dan sebagian bagian yang tidak dipublikasikan direkonstruksi dari modul `.ko` bawaan X6871. Profil stabil memakai GKI AOSP `android17-6.18`; eksperimen 7.3 memakai `kernel/common` `android18-7.3-lts` dengan manifest dasar `common-android18-7.3`, pin, dan batasan yang dirawat di [status 7.3](docs/7.3/STATUS.md).

## Profil & Status

| Profil | Manifest | Kernel | KMI | Peran |
|---|---|---|---|---|
| **`6.18-lts` (Single `boot.img`)** | [`local_manifest-6.18-lts.xml`](local_manifest-6.18-lts.xml) | `6.18.67` | 6 | **Jalur utama** (1 file `boot-single-6.18-lts-rama982.img`) |
| `6.18-lts` (5-image) | [`local_manifest-6.18-lts.xml`](local_manifest-6.18-lts.xml) | `6.18.67` | 6 | Legacy / fallback |
| Default (`r13`) | [`local_manifest-6.18.xml`](local_manifest-6.18.xml) | `6.18.32` | 5 | Pembanding (tag GKI resmi Google) |
| **`7.3` (eksperimen)** | [`experiment/7.3/local_manifest-7.3.xml`](experiment/7.3/local_manifest-7.3.xml) | `7.3.5` (LTS) | 0 | **Eksperimen aktif**; hanya Single `boot.img`; belum rilis |

**Kebijakan verifikasi fungsional (16 Desember 2026):** verifikasi fitur dan
perangkat dilonggarkan/ditunda sampai muncul bug yang benar-benar terasa.
Boot, build, audit statis, dan verifikasi ABI lokal tetap wajib; status detail
dan checklist regresi ada di dokumen status tiap profil.

**6.18-lts** sudah boot ke Android dan TWRP pada build sebelumnya serta dipakai sebagai perangkat harian oleh maintainer. Build terbaru `6.18.67` varian KernelSU sudah lulus boot Android dan uji akses root. Rincian uji setiap varian ada di [status 6.18](docs/6.18/STATUS.md). Fitur yang pernah teruji pada profil ini:

- TWRP (sentuh dan getar), Wi-Fi, Bluetooth, audio
- Layar 144 Hz, AOD, dan Pixelworks Iris5 (boot preload I2C bebas glitch)
- Kamera foto dan rekam video 1080p, baca OTP/OIS kamera, senter
- Pemutaran video H.264, VP8, VP9, dan AV1
- Sensor suhu, layar sentuh, sidik jari di layar, SensorHub (kompensasi ALS OLED dan Elliptic Proximity)

## Eksperimen Linux 7.3 (belum untuk rilis)

Profil 7.3 dikembangkan terpisah dari 6.18-lts dan belum memiliki rilis biner publik. Detail teknis, status uji perangkat, hash image rujukan, dan *known limitation* hanya dicatat di dokumen berikut:

- [Status 7.3](docs/7.3/STATUS.md) — status uji terkini, hash image, matriks subsistem, dan item terbuka.
- [Panduan build 7.3](docs/7.3/BUILD.md) — sinkronisasi workspace, build `full`, Single Boot, verifikasi lokal 8/8, dan build independen.
- [Rencana 7.3](docs/7.3/PLAN.md) dan [tracker 7.3](docs/7.3/TRACKER.md) — fase M0–M8, kebijakan ABI lokal, isu aktif, dan *known limitation*.
- [Analisis OVL underflow 7.3](docs/7.3/OVL-UNDERFLOW.md) — bukti log, perbandingan stock 6.12/donor, dan peta root fix video YouTube.
- [Profil eksperimen 7.3](experiment/7.3/README.md) — inventaris direktori, perintah cepat, dan seri patch.

Jangan memakai image 7.3 sebagai rilis publik: rilis tetap memerlukan verifikasi ABI resmi 8/8 setelah KMI 1 tersedia. Perlakukan hasil eksperimen sebagai pemeriksaan lokal.

## Yang perlu diketahui sebelum memakai 6.18-lts

- **Target firmware stock:** diuji pada firmware bawaan Android 16 (`XOS 16.3.0`, `X6871-16.3.0.155SP20`); jangan dipasang pada versi Android/XOS yang lebih lama.
- **Belum ada rilis biner publik:** saat ini pengguna perlu membangun image sendiri dari source menggunakan panduan di bawah.
- **SELinux `firmware_load`:** profil `6.18-lts` memasang patch kompatibilitas kernel lewat `setup.sh`, jadi system Android 16 tidak perlu diubah. Catatan keamanan dan patch policy ada di [panduan SELinux](docs/guides/SELINUX-6.18.md).
- **Status uji terkini & keterbatasan:** daftar fitur teruji, item yang masih memerlukan verifikasi lanjutan, serta MD5 build rujukan dirawat di [status 6.18](docs/6.18/STATUS.md).

## Persiapan build

Anda memerlukan:

- Linux x86-64
- Git, [Repo](https://gerrit.googlesource.com/git-repo/), dan utilitas standar (`python3`, `zstd`, `lz4`, `cpio`) — prasyarat lengkap ada di [panduan build](docs/guides/BUILD.md)
- Ruang disk yang cukup untuk source kernel GKI dan modul kernel (tidak perlu source Android penuh)

Saat ini hanya target perangkat **Infinix GT 20 Pro (X6871)** yang dibangun dan didukung secara aktif.

## Build 6.18

Default `KVER` pada `setup.sh` dan `build.sh` adalah **`6.18`**.

### Jalur utama: `6.18-lts` (Single `boot.img`)

```bash
git clone https://github.com/ramabondanp/x6871-kernel-manifest ~/x6871-kernel-manifest

mkdir -p ~/x6871-6.18/ws && cd ~/x6871-6.18/ws
repo init -u https://android.googlesource.com/kernel/manifest \
  -b common-android17-6.18-2026-09 --depth=1
mkdir -p .repo/local_manifests
cp ~/x6871-kernel-manifest/local_manifest-6.18.xml .repo/local_manifests/x6871-6.18.xml
cp ~/x6871-kernel-manifest/local_manifest-6.18-lts.xml .repo/local_manifests/zz-x6871-6.18-lts.xml
repo sync -j16

~/x6871-kernel-manifest/setup.sh
OUT_DIR="$PWD/out_bazel_6.18_lts" ~/x6871-kernel-manifest/build.sh user
OUT_DIR="$PWD/out_bazel_6.18_lts" ~/x6871-kernel-manifest/build.sh gki
~/x6871-kernel-manifest/tools/build-single-boot.sh \
  --verify --out "$HOME/x6871-out/boot-single-6.18-lts-rama982.img"
```

Opsi `--verify` menjalankan pemeriksaan wajib `verify-kmi-abi.py` pada staging sebelum image dikemas. Detail konfigurasi overlay berlapis dan opsi lanjutan ada di [panduan build](docs/guides/BUILD.md) dan [SINGLE-BOOT-PLAN.md](docs/6.18/SINGLE-BOOT-PLAN.md).

Untuk profil pembanding default (`r13`, KMI 5), salin hanya `local_manifest-6.18.xml` tanpa `zz-x6871-6.18-lts.xml`, lalu jalankan `setup.sh` dan `build.sh user`.

## Sebelum flash (6.18-lts)

- **Jalur utama `6.18-lts` (Single `boot.img`):** cukup flash satu file `boot-single-6.18-lts-rama982.img` ke partisi `boot` (`fastboot flash boot ...`) tanpa mengubah `vendor_boot`, `system_dlkm`, `vendor_dlkm`, maupun `odm_dlkm`. Rollback cukup 1 perintah ke `boot.img` stock.
- **Jalur 5-image (legacy / fallback):** mengemas `vendor_boot`, `vendor_dlkm`, dan `odm_dlkm` lewat [panduan membuat image](docs/guides/FLASH-AND-TEST.md#2-membuat-image-vendor_boot--dlkm).

**Aturan penting:**

- **Jangan campur set build atau KMI.** Jangan mencampur image KMI 5 (`r13`) dengan KMI 6 (`6.18-lts`), atau mencampur `boot-lz4.img` dan `system_dlkm` dari build lokal berbeda pada jalur 5-image.
- **`dtb` dan `dtbo.img`:** tetap pakai bawaan perangkat, jangan diganti.
- **Cadangkan data** dan siapkan image bawaan untuk rollback sebelum flash. Lihat [komposisi image dan prosedur flash](docs/guides/FLASH-AND-TEST.md).

## Porting ke perangkat Transsion lain

Struktur konfigurasi, allowlist modul, dan skrip di repo ini sudah dipisahkan menjadi 4 lapis (`MTK Base` / `MTK SoC` / `Transsion Common` / `Device`) sebagai **baseline** untuk memudahkan developer lain memport perangkat Transsion MediaTek (Infinix, TECNO, itel) ber-kernel bawaan **`6.12`** ke **`6.18`** tanpa membuat branch atau repo terpisah. Mulai dari [panduan bringup & porting](docs/guides/PORT.md) dan [rancangan arsitektur multi-device](docs/6.18/MULTI-DEVICE-PLAN.md).

## Dokumentasi lanjutan

- **Build dan repack:** [panduan build](docs/guides/BUILD.md) dan [unduhan referensi](docs/guides/BUILD.md#unduhan-referensi).
- **Porting perangkat baru:** [panduan bringup & porting Transsion `6.12` → `6.18`](docs/guides/PORT.md) dan [arsitektur multi-device](docs/6.18/MULTI-DEVICE-PLAN.md).
- **Flash dan uji boot:** [prosedur flash, rollback, dan checklist](docs/guides/FLASH-AND-TEST.md).
- **Hardware dan DTBO:** [pemetaan hardware](docs/hardware/DEVICES.md) dan [overlay X6871](docs/hardware/DEVICES-OVERLAY.md).
- **Status 6.18:** [status](docs/6.18/STATUS.md), [single `boot.img`](docs/6.18/SINGLE-BOOT-PLAN.md), [tracker isu](docs/6.18/TRACKER.md), dan [patch SELinux](docs/guides/SELINUX-6.18.md).
- **Eksperimen 7.3:** [status](docs/7.3/STATUS.md), [panduan build](docs/7.3/BUILD.md), [rencana](docs/7.3/PLAN.md), [tracker isu](docs/7.3/TRACKER.md), [analisis OVL underflow](docs/7.3/OVL-UNDERFLOW.md), dan [profil build](experiment/7.3/README.md).
- **Peta seluruh dokumentasi (aktif dan arsip):** [docs/README.md](docs/README.md).
- **Arsip Linux 6.12 (frozen / tidak lagi dirawat):** [panduan build & flash arsip 6.12](docs/archive/6.12/BUILD-AND-FLASH.md).

## Kredit dan lisensi

Port ini memakai:

- GKI dari [AOSP](https://android.googlesource.com/kernel/common)
- Basis MediaTek dari [Motorola](https://github.com/MotorolaMobilityLLC/kernel-kernel_device_modules-6.12)
- Modul tambahan dari [OPPO Reno12 (MT6896)](https://github.com/oppo-source/android_kernel_modules_oppo_mt6896/tree/oppo/mt6896_b_16.0_reno12)
- Driver Pixelworks Iris5 dari [OnePlus MT6895 (5.10)](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895/tree/oneplus/mt6895_v_15.0.0_ace)
- Driver Transsion dari [Infinix Open Source Center](https://opensource.dev.infinixmobility.com/)

Kode port stabil ada di branch `x6871-android17-6.18`, sedangkan eksperimen 7.3 ada di branch `x6871-android18-7.3`, pada repo [modul perangkat](https://github.com/ramabondanp/alps-kernel_device_modules) dan [modul vendor](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules).

Repo ini berlisensi [GPL-2.0](LICENSE).
