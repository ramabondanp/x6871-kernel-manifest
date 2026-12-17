# Panduan Build X6871

Panduan ini menjelaskan cara membangun modul kernel dan GKI X6871 untuk **Linux 6.18**:

| Profil | Peran | Rujukan status uji |
|---|---|---|
| **`6.18-lts`** (KMI 6, build GKI lokal) | **Pengembangan aktif & profil harian** (jalur utama Single `boot.img`) | Status uji terkini dan MD5 build rujukan di [STATUS.md](../6.18/STATUS.md) |
| **`6.18` default (`r13`, KMI 5)** | Pembanding (tag GKI resmi Google) | Status pembanding di [STATUS.md](../6.18/STATUS.md) |

> **Arsip 6.12 (frozen):** branch `x6871-android16-6.12` sudah dibekukan tanpa pemeliharaan lanjutan. Panduan build dan flash `6.12` dipindahkan ke [docs/archive/6.12/BUILD-AND-FLASH.md](../archive/6.12/BUILD-AND-FLASH.md).

Setelah build selesai, lanjut ke [panduan flash dan uji](FLASH-AND-TEST.md). Status terbaru 6.18 ada di [STATUS.md](../6.18/STATUS.md).

## Sebelum mulai

Yang perlu disiapkan:

- Linux x86-64
- Git dan [Repo](https://gerrit.googlesource.com/git-repo/)
- Ruang disk untuk source kernel GKI dan modul (tidak perlu source Android penuh)

Aturan yang wajib diikuti:

1. **Jangan pakai `/tmp`.** Gunakan `~/tmp` atau `$TMPDIR`.
2. **Pisahkan `OUT_DIR` antar generasi KMI.** Profil `6.18` default (KMI 5) dan `6.18-lts` (KMI 6) boleh memakai workspace `6.18` yang sama, tetapi jalankan `repo sync` sesuai manifest aktif dan gunakan `OUT_DIR` terpisah.
3. **Jangan ubah tree GKI (`common`).** Penyesuaian dilakukan di modul X6871 atau di manifest (pengecualian sementara hanya satu patch SHA-gated `6.18-lts` via `setup.sh`).
4. **`dtb` dan `dtbo.img` selalu dari stock.** Build ini tidak menghasilkan DTB atau DTBO perangkat.
5. **Jangan mencampur image dari KMI atau set build berbeda.** Lihat [aturan flash](FLASH-AND-TEST.md#3-flash-dan-rollback).

Lokasi workspace yang dipakai di panduan ini:

| Workspace | Lokasi |
|---|---|
| 6.18 | `~/x6871-6.18/ws` |
| Manifest | `~/x6871-kernel-manifest` |

Jika `../vendor/mediatek` sudah dipakai workspace lain, buat checkout baru di folder induk yang berbeda (misalnya `~/x6871-build/kernel`). `setup.sh` tidak akan menimpa link workspace lain. Atur `KERNEL_ROOT` saat repack.

## Unduhan referensi

File berikut dipakai untuk porting, pembanding, dan membuat image. Jangan commit file ini ke repo.

| Sumber | Untuk apa | Catatan |
|---|---|---|
| [Repo modul OPPO Reno12 (MT6896)](https://github.com/oppo-source/android_kernel_modules_oppo_mt6896/tree/oppo/mt6896_b_16.0_reno12), branch `oppo/mt6896_b_16.0_reno12` | Donor driver dan media | Modul donor sudah ada di repo modul vendor. Tidak perlu clone terpisah untuk build. |
| [Kernel OnePlus Ace (MT6895, 5.10)](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895/tree/oneplus/mt6895_v_15.0.0_ace), branch `oneplus/mt6895_v_15.0.0_ace` | Donor driver Pixelworks Iris5 (`iris_*.c/.h`) & referensi hook DRM v1 | 34 file `iris_*.c/.h` sudah di-vendor di `mediatek_v2/v1/` (commit `2b880e61`); hanya referensi porting (CMD-mode), bukan acuan perilaku stock X6871. |
| [Tarball MT6897 Infinix](https://d1wd32b69guoqm.cloudfront.net/opensource/android15_kernel_modules_and_devicetree_mt6897.tar.gz) dari [Infinix Open Source Center](https://opensource.dev.infinixmobility.com/) | Donor driver Transsion 6.1 | Hanya referensi porting, bukan dasar build. |
| [Dump OPPO PMX110](https://gitlab.com/rama-firmware-dumps/oppo/PMX110) | Pembanding biner modul MediaTek 6.18 | Lihat [analisis modul PMX110](../archive/6.18/PMX110-REFERENCE.md). |
| [Dump firmware stock X6871](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871), branch `X6871-16.3.0.155SP20(OP008PF001AZ)` | Image bawaan, modul `.ko` stock, DTB/DTBO stock | Untuk rollback, pakai firmware bawaan yang sesuai dengan perangkat dan versi yang dipakai sebelumnya. |
| [OrangeFox X6871 k6.18](https://github.com/transsion-custom-recovery-6-12/twrp-device_infinix_Infinix-X6871/releases/download/fox-16.0-k6.18-20261128/OrangeFox-X6871-k6.18-xos16.3.0.155.img) | Base `vendor_boot` untuk 6.18 (jalur 5-image legacy) | Rilis `fox-16.0-k6.18-20261128`, 64 MiB. SHA-256 `3d194830507f4d350caf99f2181aaf4a303dff13271c0082cda67670e6edaa8c`, MD5 `6503f225505f24bb18cd9453ae1abca4`. Sudah berisi `permissive kernel;` untuk TWRP; Android tetap membutuhkan [patch SELinux](SELINUX-6.18.md). |

## Build

Default `KVER` pada `setup.sh` dan `build.sh` adalah **`6.18`**.

### Build 6.18 (profil default `r13`)

Profil default memakai tag GKI resmi `android17-6.18-2026-09_r13` (`6.18.32`, KMI 5):

```bash
git clone https://github.com/ramabondanp/x6871-kernel-manifest ~/x6871-kernel-manifest

mkdir -p ~/x6871-6.18/ws && cd ~/x6871-6.18/ws
repo init -u https://android.googlesource.com/kernel/manifest \
  -b common-android17-6.18-2026-09 --depth=1
mkdir -p .repo/local_manifests
cp ~/x6871-kernel-manifest/local_manifest-6.18.xml .repo/local_manifests/x6871-6.18.xml
repo sync -j16

~/x6871-kernel-manifest/setup.sh
~/x6871-kernel-manifest/build.sh user
```

Profil ini hanya sebagai pembanding. Untuk uji harian, pakai profil `6.18-lts` di bawah.

Untuk build 6.18 default dengan output terpisah:

```bash
cd "$HOME/x6871-6.18/ws"
OUT_DIR="$PWD/out_bazel_6.18" \
  "$HOME/x6871-kernel-manifest/build.sh" user
```

Cek hasil build 6.18 dengan perintah di [STATUS.md](../6.18/STATUS.md#perintah-kerja).

### Profil uji `6.18-lts` (`android17-6.18-lts`, `6.18.67`, KMI 6, build GKI lokal)

Profil ini dipakai maintainer untuk uji harian. Ada dua manifest untuk 6.18:

| Manifest | Kernel | KMI | Peran |
|---|---|---|---|
| `local_manifest-6.18-lts.xml` | `6.18.67` | 6 | **Profil uji** (build GKI lokal terbaru) |
| `local_manifest-6.18.xml` | `6.18.32` | 5 | Pembanding (tag `android17-6.18-2026-09_r13`) |

Profil `6.18-lts` mem-pin `kernel/common` ke `3a182c7628ca5d85d08438b5772e0033a5a6b35a` (`android17-6.18-lts`). Ini adalah GKI yang di-build sendiri, bukan GKI resmi Google.

Lanjutkan dari workspace 6.18 default di atas. Overlay LTS membutuhkan
`local_manifest-6.18.xml`; menyalin overlay ini ke workspace kosong tidak cukup.
Setiap kali berganti profil 6.18, jalankan `repo sync` dan jangan memakai output
build dari KMI lain. Untuk kembali ke profil default, hapus atau rename
`zz-x6871-6.18-lts.xml` sebelum `repo sync`.

Langkah build:

```bash
cd "$HOME/x6871-6.18/ws"
manifest="$HOME/x6871-kernel-manifest"
cp "$manifest/local_manifest-6.18-lts.xml" .repo/local_manifests/zz-x6871-6.18-lts.xml
repo sync -j16
"$manifest/setup.sh"

# Build staging modul perangkat dan vendor
OUT_DIR="$PWD/out_bazel_6.18_lts" "$manifest/build.sh" user
# Build GKI lokal
OUT_DIR="$PWD/out_bazel_6.18_lts" "$manifest/build.sh" gki

# Jalur utama: kemas single boot.img (64 MiB) & verifikasi 8/8 mandiri
"$manifest/tools/build-single-boot.sh" --ws "$PWD" \
  --out-dir "$PWD/out_bazel_6.18_lts" --verify \
  --out "$HOME/x6871-out/boot-single-6.18-lts-rama982.img"
```

Hal yang wajib diperhatikan:

- **Jalur utama adalah Single `boot.img`.** `tools/build-single-boot.sh` mengemas kernel dan modul beserta dependensi yang diperlukan oleh daftar muat boot, recovery, dan DLKM ke satu berkas `boot-single-6.18-lts-rama982.img` (`64 MiB`) dan diverifikasi mandiri lewat `verify-kmi-abi.py --single-boot-dir` (**8/8 PASS**), tanpa perlu `Android_boot_image_editor` maupun repack DLKM. Detail arsitektur ada di [SINGLE-BOOT-PLAN.md](../6.18/SINGLE-BOOT-PLAN.md).
- **Repack Single Boot hanya memakai hasil build yang sama.** Gunakan
  `--repack-only` untuk mengemas ulang hasil relink yang sudah tercatat di
  direktori kerja yang sama, misalnya untuk mengganti ramdisk KernelSU.
  Skrip menolak cache lama tanpa metadata, checkout sumber yang berubah, atau
  artefak yang tidak cocok. Setelah pull perubahan sumber, jalankan lagi
  `build.sh user` dan `build.sh gki`, lalu kemas tanpa `--repack-only`.
- **Jalur 5-image (legacy/fallback).** Jika tetap ingin memakai 5 image terpisah, `boot-lz4.img` dan `system_dlkm.flatten.erofs.img` dari `./build.sh gki` memakai kunci signing sementara dan harus berasal dari satu set build yang sama; jangan dicampur dengan KMI 5. Lihat [Repack 5-image (legacy)](#repack-image-5-image-legacy--fallback) dan [FLASH-AND-TEST §2](FLASH-AND-TEST.md#2-membuat-image-vendor_boot--dlkm).
- **Patch sementara.** `setup.sh` menerapkan satu patch SHA-gated hanya pada pin `3a182c7628ca`:
  - `patches/common-6.18-selinux-firmware-load-compat.patch`: melewati pemeriksaan SELinux `firmware_load` untuk pembacaan firmware kernel, sehingga policy Android 16/17 yang menolak akses kernel tidak memblokir firmware. Detail dan catatan keamanan ada di [SELINUX-6.18.md](SELINUX-6.18.md). *(Fix `blk_finish_plug()` sudah masuk upstream `6.18.66` melalui `b459d8fc7a59e`, sehingga patch `blk_plug_invalidate_ts` lama tidak lagi diperlukan.)*
- **Status uji & MD5 build rujukan.** Status uji terkini `6.18-lts` (termasuk status fix panel, tindak lanjut stabilitas di [TRACKER §5.10](../6.18/TRACKER.md#510-stabilitas-hang-senyap-29-november-2026), dan MD5 build terbaru) dirawat terpusat di [STATUS.md](../6.18/STATUS.md).
- **Opsional:** `patches/kleaf-localversion-suffix.patch` menambah env `LOCALVERSION_SUFFIX`. Tanpa env ini, tidak ada efek.

## Repack image (5-image, legacy / fallback)

> **Catatan:** untuk pemakaian harian `6.18-lts`, gunakan jalur utama **Single `boot.img`** (`tools/build-single-boot.sh` di atas) yang tidak membutuhkan `Android_boot_image_editor` maupun repack DLKM. Bagian repack 5-image di bawah dipertahankan sebagai **legacy/fallback** untuk GKI resmi Google dan bringup awal kernel major berikutnya (`android18-7.3`).

Repack menghasilkan tiga image partisi (`vendor_boot`, `vendor_dlkm`, `odm_dlkm`) untuk alur 5-image. Langkah lengkapnya ada di [FLASH-AND-TEST §2](FLASH-AND-TEST.md#2-membuat-image-vendor_boot--dlkm). Bagian ini menjelaskan apa yang dilakukan skrip.

### Repack vendor_boot (WAJIB dari build terbaru)

Gunakan `tools/repack-vendor-boot-latest.sh`. Skrip ini:

1. Menjalankan build Bazel di [Perintah build](#perintah-build).
2. Mengambil staging dari hasil build tersebut.
3. Menyalin 221 modul dari `devices/x6871/recovery-modules.txt`.
4. Menghapus debug info dan meregenerasi `modules.dep`, `modules.alias`, dan `modules.softdep`.
5. Mengemas image dengan `Android_boot_image_editor`.
6. Membongkar hasilnya dan **gagal** jika ada `.ko` yang berbeda dari staging.

Modul tidak pernah disalin dari image lama. Info commit dan MD5 ditulis ke `<out>.buildinfo`.

Jika build memakai `OUT_DIR` khusus, skrip tidak menemukan staging otomatis. Jalankan dengan `--skip-build --staging <direktori-staging>`; contoh lengkap ada di [FLASH-AND-TEST §2](FLASH-AND-TEST.md#2-membuat-image-vendor_boot--dlkm).

Untuk menambah atau mengurangi modul recovery, ubah sekaligus `devices/<device>/recovery-modules.txt`, `devices/<device>/modules.load`, dan `devices/<device>/modules.load.recovery`.

#### Setup patch zstd untuk Android_boot_image_editor

Recovery OrangeFox/TWRP memakai ramdisk **zstd**, bukan lz4. Versi `cfig/Android_boot_image_editor` (commit `f692aff`) belum mendukungnya dan gagal dengan pesan `ramdisk is in unknown format`.

Terapkan patch dari repo ini:

```bash
git apply "$HOME/x6871-kernel-manifest/patches/abie-zstd-ramdisk.patch"
```

Patch ini menambah:

- Deteksi dan kompresi zstd di `ZipHelper.kt`.
- Cabang zstd di `Common.kt` untuk unpack dan pack ramdisk.
- Perbaikan ramdisk kosong di `AndroidCpio.kt` (ramdisk `emptyrecovery` 60 byte).

Gradle membutuhkan **JDK penuh** (memiliki `javac`). Jika Java default sistem hanya JRE (mis. `java-21-openjdk-amd64` tanpa `javac`), arahkan `gradle.properties` di folder packer ke JDK yang terpasang, misalnya `org.gradle.java.home=/usr/lib/jvm/java-17-openjdk-amd64`, agar `./gradlew unpack` dan `./gradlew pack --offline` berjalan tanpa `JAVA_HOME` manual.

### Repack DLKM dan verifikasi KMI/ABI

Untuk `vendor_dlkm` dan `odm_dlkm`, skrip memverifikasi AVB hashtree. Skrip DLKM menaruh hasil di `${OUT_DIR:-$(dirname "$KERNEL_ROOT")/out}`. Verifier mencari `out/*-work` di direktori induk workspace secara otomatis; jika `--work-dir` berada di tempat lain, berikan `--vd-dir` dan `--od-dir` eksplisit ke hasil repack.

Secara default, verifier memeriksa generasi KMI, page size, dan flag `vermagic`. Ini sesuai dengan kompatibilitas runtime GKI. Gunakan `--strict-vermagic` jika ingin string `vermagic` harus persis sama.

#### Checklist upgrade GKI

Ikuti langkah ini setiap kali GKI dinaikkan:

1. Cocokkan tag atau SHA `kernel/common` dengan `manifest_<build-id>.xml` dan banner `boot-lz4.img` CI. Periksa `CLANG_VERSION`, `RUSTC_VERSION`, dan `KMI_GENERATION` di `build.config.constants` (atau `bazel/constants.scl`).
2. Checkout GKI murni di `ws/common`. Audit `bazel/modules.bzl`, header yang dipakai DDK, dan `gki/aarch64/abi.stg.allowed_breaks`. Jika rule Kleaf belum mendukung target GKI, perbaiki rule di `build/kernel` atau patch `bazel_mgk_rules`, bukan di GKI.
3. Build target `mgk_64_k618_customer_modules_install.user` dengan lima fragment X6871 sesuai urutan di `devices/x6871/device.env`. Pakai `OUT_DIR` terpisah dari KMI sebelumnya.
4. Untuk jalur utama Single `boot.img`, jalankan `./build.sh gki` lalu `tools/build-single-boot.sh` dan `tools/verify-kmi-abi.py --strict-vermagic --single-boot-dir ...` (**8/8 PASS**). Untuk jalur 5-image legacy, repack dengan `./tools/repack-vendor-boot-latest.sh --skip-build --staging <staging-modul>` dan `./tools/repack-dlkm-latest.sh --staging <staging-modul>`, lalu jalankan `verify-kmi-abi.py` pada `--vb-dir`/`--vd-dir`/`--od-dir`.
5. Pastikan CRC ekspor cocok dengan `vmlinux.symvers`, `Module.symvers`, `system_dlkm`, dan `abi.stg` GKI (**8/8 PASS**).
6. Setelah lulus, pin tag atau SHA yang sama di manifest profil (`local_manifest-6.18.xml` atau `local_manifest-6.18-lts.xml`). Untuk `6.18-lts` 5-image, gunakan `boot-lz4.img` dan `system_dlkm.flatten.erofs.img` dari build GKI lokal yang sama; untuk `r13`, pasangkan dengan artefak CI Google yang sama.

## Konfigurasi

### Konfigurasi X6871

Konfigurasi 6.18 memakai lima fragment berlapis (didefinisikan di `devices/x6871/device.env`):

1. `entry_level_legacy.config` untuk modul legacy MT6895.
2. `mtk_6.18_oot.config` untuk mematikan salinan in-tree MTK yang disediakan OOT.
3. `transsion_common.config` untuk opsi umum lintas perangkat Transsion.
4. `soc/mt6895.config` untuk opsi & guard ABI bersama keluarga Transsion MT6895 (`X6871`, `CL8`, `CL9`).
5. `devices/x6871.config` untuk fitur papan spesifik X6871.

Opsi baru dideklarasikan di `kernel/configs/Kconfig.transsion` (umum), `kernel/configs/soc/Kconfig.<soc>` (keluarga SoC), atau `kernel/configs/devices/Kconfig.<device>` (papan) dan dibaca lewat `Kconfig.ext`. Tree GKI tidak diubah.

Ringkasan override dari audit 106 commit modul perangkat:

| Area | Hasil di build X6871 |
|---|---|
| Pengisian dan USB | `TC_CLASS_SUPPORT=m`, `TC_CHARGER=m` |
| Audio | `SND_SOC_FS1599=m`, `USB_SWITCH_ET7480=y` |
| Touch dan sidik jari | `TOUCHSCREEN_GOODIX_BRL_SPI`, `TRAN_FP_DRV_MODE_SPI`, `TRAN_HBM_NOTIFY_FINGERPRINT` aktif. Cabang SPI lama dihapus. |
| Display | `PXLW_IRIS` memilih source Iris. `TRANSSION_DOZE_BRIGHTNESS_SUPPORT` mengaktifkan doze brightness. |
| Senter | `TRAN_FLASHLIGHT_TELE_SUPPORT=y`. Dua opsi `MTK_FLASHLIGHT_PT*` dimatikan agar sama dengan stock. |
| LED | `CONFIG_TC_LEDS_CLASS` dihapus karena tidak dipakai source. |

Untuk port berikutnya:

- Deklarasikan opsi baru di Kconfig modul (`Kconfig.transsion` atau `devices/Kconfig.<device>`), lalu atur nilainya di `transsion_common.config` atau `devices/<device>.config`.
- Jangan pakai `-DCONFIG_*` di Bazel atau `#define`/`#undef` di C.
- Pakai `=m` untuk implementasi modular dan `IS_ENABLED()` jika kode harus aktif untuk `y` maupun `m`.
- Setelah pindah versi, cek `.config` akhir. Kconfig bisa membuang opsi jika dependensinya tidak terpenuhi.

Jumlah modul staging penuh dan jumlah modul yang dikemas per profil ada di [komposisi build](../6.18/STATUS.md#komposisi-build--verifikasi-8-gerbang).

### Cek kontrak lintas repo sebelum build

- Dari root `alps-kernel_device_modules`, jalankan
  `python3 kernel/kleaf/devices/test_runtime_allowlist.py`. Pada X6871,
  pemeriksaan host ini mencocokkan **413 label OOT lengkap** (paket dan
  target, bukan hanya basename) untuk ketiga varian. Pada build perangkat,
  Kleaf menolak label runtime wajib yang hilang dari kandidat hasil
  pemilihan overlay dan platform. Tes host menjalankan logika pemilihan
  tanpa Bazel.
- Dari root `alps-vendor_mediatek_kernel_modules`, jalankan
  `python3 tests/test_imgsensor_profiles.py` (perlu `cpp`). Guard
  `CONFIG_TRAN_CAM_CAL_X6871` mencakup registrasi EEPROM X6871 (GC32E1
  dan S5KHM6SX), pemanggil, dan isi helper kalibrasi. Daftar subdriver
  sensor untuk `TARGET_DEVICE` merupakan kontrak terpisah: daftarkan sensor
  wajib di `mtkcam/imgsensor/src-v4l2/sensor_profiles.bzl`.
  Jangan mewariskan daftar X6871 secara diam-diam
  saat target lain belum mempunyai pemetaan. Target X6871 tetap membutuhkan
  subdriver utama `s5khm6sx_mipi_raw`, `gc32e1_mipi_raw`,
  `gc02m3_mipi_raw`, dan `gc02m3macro_mipi_raw`; daftar empat ini bukan
  keseluruhan daftar subdriver.
- Cek urutan input packaging berikut. Ketiga cek source ini tidak membuktikan
  bahwa build kernel, boot, atau kamera di perangkat berhasil.

### Uji urutan daftar modul X6871

Dari root repo manifest, jalankan `python3 tests/test_module_order.py`. Tes
tanpa build ini memakai parser yang sama dengan repack dan staging, lalu
mencocokkan jumlah dan SHA-256 sembilan daftar **setelah ekspansi**, termasuk
urutan, duplikat, dan path. Setiap entri diakhiri LF sebelum di-hash; komentar
dan pembagian antara file SoC/papan tidak turut di-hash. Anchor
`@before`/`@after` yang hilang adalah kesalahan, bukan instruksi untuk
menambahkan modul di akhir.

Patokan input adalah urutan yang dikemas pada revisi manifest `709f4ec`.
Dibandingkan daftar datar sebelum ekstraksi (`a167577^`), kesembilan daftar
memiliki anggota dan jumlah kemunculan yang sama, tetapi hanya
`modules.load` first-stage dan `ondemand-modules.txt` yang urutannya identik.
Patokan ini tidak membuktikan urutan lama/saat ini setara di perangkat.
Daftar input juga bukan urutan akhir semua modul: staging single-boot
menyusun sebagian modul menurut dependensi.

Jika urutan memang harus berubah, bandingkan keluaran
`read_module_list(path, basename_only=False)` pada revisi lama dan baru,
tinjau modul yang pindah dan alasannya, lalu perbarui hanya sidik daftar
terkait di `tests/test_module_order.py`. Jumlah yang sama saja tidak cukup.
Verifikasi staging/image dan uji jalur boot/recovery yang terdampak secara
terpisah sebelum menyatakan tidak ada regresi runtime.

### Build baseline MTK generik (tidak lagi didukung)

Repo ini hanya membangun target perangkat yang terdaftar pada registry allowlist
`kernel_device_modules-6.18/kernel/kleaf/devices/registry.bzl` (saat ini **X6871**
melalui `devices/x6871_modules.bzl`). Baseline MTK
generik (`mtk-base-latest`, `OVERLAYS=""`, atau `PLATFORM` untuk SoC lain)
**tidak lagi dibangun, diuji, maupun didukung**; hasilnya bukan bagian rilis
dan tidak boleh dipakai untuk menilai regresi X6871. Langkah baseline lama
sengaja tidak lagi didokumentasikan di sini.

Source resmi X6871 tidak dipublikasikan. Port ini memakai tree modul Motorola `W1VO36.88-36-7` sebagai basis, mengadaptasi driver dari donor, dan merekonstruksi bagian yang belum ada lewat reverse engineering modul `.ko` stock. Tidak ada `.ko` stock yang disalin ke image hasil build.

## Lampiran: perintah build

### Perintah build

Perintah Bazel lengkap untuk `6.18` yang dipanggil `build.sh`. Pakai ini jika ingin menjalankan Bazel langsung:

```bash
cd ~/x6871-6.18/ws
TMPDIR=~/tmp BAZEL_DO_NOT_DETECT_CPP_TOOLCHAIN=1 \
./tools/bazel --output_user_root="$PWD/out_bazel_6.18_lts" build --config=stamp \
  --repo_manifest="$PWD/kernel_device_modules-6.18/fake_manifest.xml" \
  --experimental_writable_outputs --allow_ddk_unsafe_headers=1 \
  --user_ddk_unsafe_headers=//kernel_device_modules-6.18:mtk_use_gki_unsafe_headers \
  --repo_env=KERNEL_VERSION=kernel-6.18 --repo_env=KERNEL_BUILD_VARIANT=user \
  --repo_env=DEFCONFIG_OVERLAYS="entry_level_legacy.config mtk_6.18_oot.config transsion_common.config soc/mt6895.config devices/x6871.config" \
  --repo_env=SUPPORT_PLATFORM=mt6895 --repo_env=TARGET_DEVICE=x6871 --repo_env=SOURCE_DATE_EPOCH=0 \
  --//build/bazel_mgk_rules:kernel_version=6.18 \
  "//kernel_device_modules-6.18:mgk_64_k618_customer_modules_install.user"
```

## Lampiran: jebakan build

- `--user_ddk_unsafe_headers=...mtk_use_gki_unsafe_headers` **wajib**. Tanpa itu, puluhan header hilang.
- Target ABI `user_customer_abi` tidak bisa lulus (328 simbol duplikat dari driver multi-varian). Referensi MTK dan Samsung juga tidak menjalankannya.
- Label `//kernel_device_modules-{}` **wajib** diikuti `.format(kernel_version)`.
- Komentar Bazel memakai `#`, bukan `/* */`.
- `ko_deps` harus memuat **setiap** penyedia simbol yang diimpor. Jika tidak, `modpost` gagal dengan `"<sym>" undefined!`.
- Ekstraksi `tar` gzip satu inti bisa macet lebih dari 3 menit. Gunakan `pigz -dc file.tar.gz | tar -x -C dir`.
- **Jangan salin `.ko` dari image lama** sebagai baseline repack. Ini pernah membuat `usb-replug` memuat driver panel versi lama. Selalu pakai `tools/repack-vendor-boot-latest.sh`.

## Lampiran: resep verifikasi modul

Bandingkan modul hasil build dengan modul stock:

```bash
B="/path/ke/dir-modul-staging"
F="/path/ke/dir-modul-stock"
M="nama_modul"
# ekspor
diff <(readelf -sW "$B/$M.ko" | awk '$4=="FUNC"&&$7!="UND"&&$5=="GLOBAL"&&$8!=""{print $8}' | sort -u) \
     <(readelf -sW "$F/$M.ko" | awk '$4=="FUNC"&&$7!="UND"&&$5=="GLOBAL"&&$8!=""{print $8}' | sort -u)
# impor
diff <(readelf -sW "$B/$M.ko" | awk '$7=="UND"{print $8}' | sort -u) \
     <(readelf -sW "$F/$M.ko" | awk '$7=="UND"{print $8}' | sort -u)
# alias DT
diff <(strings -a "$B/$M.ko" | grep '^alias=' | sort) \
     <(strings -a "$F/$M.ko" | grep '^alias=' | sort)
```

Catatan saat membandingkan:

- Nama file tidak cukup. Cocokkan lewat simbol dan isi `.ko`.
- "Tidak ada `<nama>.c`" tidak berarti tidak ada source. Modul gabungan terdaftar di `Makefile` sebagai `<module>-objs`.
- `LOCAL FUNC` hanya menunjukkan inlining.
- Layout struct diukur dari `.ko`, bukan dari header saja. Tambahkan `_Static_assert` agar build gagal jika offset bergeser.
- Build hijau belum tentu berarti isi benar. Perbedaan simbol dan relokasi perlu dicek.
