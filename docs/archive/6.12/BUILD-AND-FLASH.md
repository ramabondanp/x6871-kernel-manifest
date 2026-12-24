# Arsip Panduan Build, Repack, dan Flash X6871 — Linux 6.12 (Frozen)

> **Status arsip (dibekukan 2026-12-10):** pengembangan aktif kernel X6871
> hanya berjalan pada **Linux 6.18** (`x6871-android17-6.18`). Branch
> `x6871-android16-6.12` pada `alps-kernel_device_modules` (`701c96fc8584`)
> dan `alps-vendor_mediatek_kernel_modules` (`422b53f`) dibekukan tanpa
> pemeliharaan atau backport lanjutan. Dokumen ini menyimpan panduan
> operasional `6.12` apa adanya sebagai referensi arsip.

Untuk pengembangan dan panduan aktif **6.18**, lihat [README utama](../../../README.md), [BUILD.md](../../6.18/guides/BUILD.md), [FLASH-AND-TEST.md](../../6.18/guides/FLASH-AND-TEST.md), dan [STATUS.md](../../6.18/STATUS.md).

## Status Terakhir 6.12 Saat Dibekukan

| Item | Nilai |
|---|---|
| GKI | AOSP murni `android16-6.12-2026-09_r16` (`6.12.92`, **KMI 6**, tanpa patch) |
| Manifest | [`local_manifest.xml`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/2caefd92056a0bd79e6ad65e682dded72be99b5a/local_manifest.xml) (di root repo manifest, dipertahankan untuk arsip) |
| Branch modul | `x6871-android16-6.12` (`alps-kernel_device_modules` @ `701c96fc8584`, `alps-vendor_mediatek_kernel_modules` @ `422b53f`) |
| `.ko` flat customer install | `420` (`414` target OOT X6871 terdaftar di `kernel/kleaf/x6871_modules.bzl`) |
| `.ko` di staging | `554` file / `553` nama unik |
| Modul recovery `vendor_boot` | `222` (`tools/recovery-modules.txt`, `165` `modules.load`, `216` `modules.load.recovery`) |
| Modul DLKM | `266` pada build uji `v19-kmi6` (`209` `vendor_dlkm` + `57` `odm_dlkm`); daftar `tools/dlkm/` saat dibekukan `267` (`210` + `57`, ditambah `elliptic-ultrasound.ko`) |
| Target build | `//kernel_device_modules-6.12:mgk_64_k612_customer_modules_install.user` |
| Compile test terakhir | **PASS** (2026-12-09, `user`, pasca-penyamaan commit dengan 6.18 dan fix assert `leds-aw22xxx` `701c96fc8584`) |
| Uji perangkat terakhir | **Lulus boot pada build `v19-kmi6`** (sebelum penyamaan commit dengan 6.18; commit terakhir `701c96fc8584` / `422b53f` **belum diuji ulang di perangkat**) |

Fitur yang tercatat lulus uji perangkat pada build `v19-kmi6` (sebelum penyamaan commit): layar hingga 144 Hz dan AOD, GPU, Wi-Fi, audio speaker dan earpiece, kamera foto/video, senter, getar, ketuk dua kali (*double-tap*), sidik jari di layar (FOD), dan pengisian daya cepat. Detail lengkap riwayat rilis dan pengujian ada di [HANDOFF-HISTORY.md](HANDOFF-HISTORY.md) dan [REPACK-HISTORY.md](REPACK-HISTORY.md).

## 1. Build 6.12

> **Catatan `KVER`:** default skrip di repo manifest kini adalah `6.18`.
> Selalu sertakan `KVER=6.12` (dan `--kver 6.12` pada `verify-kmi-abi.py`)
> saat membangun atau memverifikasi arsip `6.12`.

Gunakan workspace terpisah dari `6.18` (misalnya `~/x6871-kernel`) dan jangan gunakan `/tmp`:

```bash
git clone https://github.com/ramabondanp/x6871-kernel-manifest ~/x6871-kernel-manifest

mkdir -p ~/x6871-kernel
cd ~/x6871-kernel
repo init -u https://android.googlesource.com/kernel/manifest \
  -b common-android16-6.12-2026-09
mkdir -p .repo/local_manifests
cp ~/x6871-kernel-manifest/local_manifest.xml .repo/local_manifests/x6871.xml
repo sync

KVER=6.12 ~/x6871-kernel-manifest/setup.sh
KVER=6.12 ~/x6871-kernel-manifest/build.sh user
```

Hasil modul berada di bawah workspace `~/x6871-kernel`:

```text
out_bazel/*/execroot/_main/bazel-out/k8-fastbuild/bin/kernel_device_modules-6.12/mgk_64_k612_customer_modules_install.user/
```

### Perintah Bazel lengkap (6.12)

Perintah Bazel yang dijalankan `build.sh` saat `KVER=6.12`:

```bash
cd ~/x6871-kernel
TMPDIR=~/tmp BAZEL_DO_NOT_DETECT_CPP_TOOLCHAIN=1 \
./tools/bazel --output_user_root="$PWD/out_bazel" build --config=stamp \
  --repo_manifest="$PWD/kernel_device_modules-6.12/fake_manifest.xml" \
  --experimental_writable_outputs --allow_ddk_unsafe_headers=1 \
  --user_ddk_unsafe_headers=//kernel_device_modules-6.12:mtk_use_gki_unsafe_headers \
  --repo_env=KERNEL_VERSION=kernel-6.12 --repo_env=KERNEL_BUILD_VARIANT=user \
  --repo_env=DEFCONFIG_OVERLAYS="entry_level_legacy.config X6871.config" \
  --repo_env=SUPPORT_PLATFORM=mt6895 --repo_env=SOURCE_DATE_EPOCH=0 \
  --//build/bazel_mgk_rules:kernel_version=6.12 \
  "//kernel_device_modules-6.12:mgk_64_k612_customer_modules_install.user"
```

## 2. Komposisi Artefak & Repack 5-Image (6.12)

Pasangkan tiga image modul X6871 dengan dua image GKI resmi Google:

| Artefak | Sumber | Catatan |
|---|---|---|
| `boot-lz4.img` dan `system_dlkm.erofs.img` | [Artefak GKI Google `android16-6.12-2026-09_r16`](https://ci.android.com/builds/submitted/16901051/kernel_aarch64/latest) | Wajib KMI 6 (`6.12.92-android16-6`). Flash ke `boot` dan `system_dlkm`. |
| `vendor_boot.img` | `KVER=6.12 ./tools/repack-vendor-boot-latest.sh` | Base recovery: rilis `k6.12` (`fox-16.0-20261128`) dari repo OrangeFox X6871. Referensi build uji `v19-kmi6`: `67.108.864` byte, MD5 `91eb249ff001d250fad855c40476f1b5`, `222` modul KMI 6. |
| `vendor_dlkm.img` | `KVER=6.12 ./tools/repack-dlkm-latest.sh` (EROFS + AVB) | Referensi `v19-kmi6`: `209` modul, MD5 `5f7b6cecb1c44a1ffc3280dd481fbfcf`. |
| `odm_dlkm.img` | `KVER=6.12 ./tools/repack-dlkm-latest.sh` (EROFS + AVB) | Referensi `v19-kmi6`: `57` modul, MD5 `6ee3cadceb5c4750dbbfe3d0056b6ea8`. |
| `dtbo.img` | Stock | Tidak diubah. |

Prasyarat packer `cfig/Android_boot_image_editor` (termasuk patch zstd) sama dengan jalur 5-image legacy di [BUILD.md](../../6.18/guides/BUILD.md#setup-patch-zstd-untuk-android_boot_image_editor).

Perintah repack dan verifikasi 8 gerbang untuk `6.12`:

```bash
cd ~/x6871-kernel-manifest
export KERNEL_ROOT="$HOME/x6871-kernel"
export PACKER="<dir-packer>"
out="$HOME/x6871-out"
work="$out/dlkm-latest-work-6.12"

KVER=6.12 ./tools/repack-vendor-boot-latest.sh --out "$out/vendor_boot-6.12.img" &&
  KVER=6.12 ./tools/repack-dlkm-latest.sh --out-dir "$out" --work-dir "$work" &&
  ./tools/verify-kmi-abi.py --kver 6.12 \
    --ws "$KERNEL_ROOT" \
    --vb-dir "$PACKER/build/unzip_boot/root.1/lib/modules" \
    --vd-dir "$work/vendor_dlkm/lib/modules" \
    --od-dir "$work/odm_dlkm/lib/modules"
```

## 3. Flash dan Rollback (6.12)

Jangan mencampur image `6.12` dengan image `6.18`. `dtbo.img` tetap memakai bawaan stock.

```bash
# 1. Dari bootloader fastboot
fastboot flash boot boot-lz4.img
fastboot flash vendor_boot vendor_boot-6.12.img

# 2. Masuk fastbootd untuk partisi logis
fastboot reboot fastboot
fastboot getvar is-userspace  # harus yes
fastboot flash system_dlkm system_dlkm.erofs.img
fastboot flash vendor_dlkm vendor_dlkm.img
fastboot flash odm_dlkm odm_dlkm.img

# 3. Boot Android
fastboot reboot
```

Untuk rollback ke stock, ulangi urutan di atas menggunakan lima image bawaan firmware stock (`boot`, `vendor_boot`, `system_dlkm`, `vendor_dlkm`, `odm_dlkm`) tanpa mengubah `dtbo`.

## Arsip 6.12 Terkait

- [HANDOFF-HISTORY.md](HANDOFF-HISTORY.md) — riwayat rilis `v1`–`v19-kmi6`, audit gap 20 modul, detail 4 modul fitur, Storage/UFS Opsi A, dan catatan teknis awal.
- [REPACK-HISTORY.md](REPACK-HISTORY.md) — arsip percobaan repack manual awal (`cfig`/zstd) dan ringkasan histori DLKM `v1`–`v19-kmi6`.
- [PLAN.md](PLAN.md) — arsip rencana porting awal 6.12 dan catatan kalibrasi kamera/fuel gauge/AW22XXX.
- [PRETEST.md](PRETEST.md) — log kronologis analisis statis, RE biner, dan investigasi boot 6.12.
