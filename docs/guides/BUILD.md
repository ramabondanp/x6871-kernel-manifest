# Build kernel X6871 untuk Linux 6.18

**Untuk setup baru, ikuti [pengembangan utama 7.3](../7.3/build/ci.md#server-sementara).**
Panduan ini khusus profil lama 6.18-lts. Lihat [build Single Boot](#build)
atau [r13](#pembanding-r13) untuk pembanding.

## Sebelum mulai

- Butuh Linux x86-64. Pasang Bash, Git, [Repo](https://gerrit.googlesource.com/git-repo/),
  Python 3, `make`, `zstd`, `lz4`, `cpio`, `depmod` dan `llvm-strip`.
  Verifier butuh `llvm-objcopy`, `readelf`, `modinfo` di `PATH`.
- Siapkan ruang untuk sumber dan hasil build. Pakai `~/tmp` atau `$TMPDIR`. Jangan pakai `/tmp`.
   Buat induk workspace terpisah. `setup.sh` bikin tautan `../vendor/mediatek`.
- Jangan ubah DTB dan DTBO bawaan. Ikuti pin `common` di [overlay LTS](../../local_manifest-6.18-lts.xml).
   Di pin ini, [setup.sh](../../setup.sh) pasang [patch SELinux](SELINUX-6.18.md).
   yang **melewati pemeriksaan `firmware_load` meski policy menolak akses**.
   Patch Single Boot hanya di worktree terisolasi.
- Contoh ini pakai [X6871](../../devices/x6871/device.env) dari `kernel/kleaf/devices/registry.bzl`.
   Pakai target terdaftar saja. Jalankan di satu sesi Bash. Berhenti saat ada kegagalan.

## Build

### Sinkronisasi pertama

Pasang [manifest dasar](../../local_manifest-6.18.xml) dan overlay LTS. Baru jalan `repo sync`.
Awalan `zz-` bikin `android17-6.18-lts` terpilih setelah manifest dasar dibaca.
Checkout manifest sudah ada? Lewati `git clone`.

```bash
manifest="$HOME/x6871-kernel-manifest"
ws="$HOME/x6871-6.18/ws"
export TMPDIR="$HOME/tmp"
git clone https://github.com/ramabondanp/x6871-kernel-manifest "$manifest"
mkdir -p "$ws" "$TMPDIR"
cd "$ws"
repo init -u https://android.googlesource.com/kernel/manifest \
  -b common-android17-6.18-2026-09 --depth=1
mkdir -p .repo/local_manifests
cp "$manifest/local_manifest-6.18.xml" .repo/local_manifests/x6871-6.18.xml
cp "$manifest/local_manifest-6.18-lts.xml" .repo/local_manifests/zz-x6871-6.18-lts.xml
repo sync -j16
"$manifest/setup.sh"
```

Pin atau profil berubah? Salin ulang XML yang berlaku. Jalan `repo sync` dan `setup.sh`. Bangun ulang.
Pisahkan hasil per perangkat dan KMI.

### Perintah build

Pakai satu `OUT_DIR` untuk modul dan GKI. Sebelum repack final, commit perubahan modul.
Pastikan kedua repo modul bersih.

```bash
manifest="$HOME/x6871-kernel-manifest"
ws="$HOME/x6871-6.18/ws"
cd "$ws"
bazel_out="$ws/out_bazel_6.18_lts"
work="${TMPDIR:-$HOME/tmp}/single-boot-work"
image="$HOME/x6871-out/boot-single-6.18-lts-rama982.img"
OUT_DIR="$bazel_out" "$manifest/build.sh" user
OUT_DIR="$bazel_out" "$manifest/build.sh" gki
```

### Build Single Boot

Pilih **satu** perintah kemas. Pertama saja untuk image standar.

```bash
"$manifest/tools/build-single-boot.sh" --ws "$ws" --out-dir "$bazel_out" \
  --work-dir "$work" --verify --out "$image"
```

Dua varian sekaligus? Arahkan `KERNELSU_RAMDISK` ke ramdisk KernelSU 6.18 yang cocok.

```bash
KERNELSU_RAMDISK="$HOME/x6871-ref/kernelsu-ramdisk-6.18.lz4" \
  "$manifest/tools/build-single-boot.sh" --ws "$ws" --out-dir "$bazel_out" \
  --work-dir "$work" --verify --out "$image" --with-kernelsu
```

Ganti ramdisk saja? Tambah `--repack-only`. Pakai `--work-dir` yang sama.
Skrip cek sumber, metadata relink, dan artefak. Sumber berubah? Ulangi [build](#perintah-build).
Kemas tanpa `--repack-only`. Worktree lama ditolak? Pakai direktori kerja baru.

### Verifikasi sebelum flash

`--verify` jalan [verifier KMI/ABI](../../tools/verify-kmi-abi.py) dengan `--strict-vermagic` pada modul kemasan.
Pastikan **8/8 lulus**. `vmlinux.symvers` dan sertifikat wajib cocok dengan Kleaf.
AVB, header, ukuran image wajib lolos pemeriksaan [Single Boot](../6.18/SINGLE-BOOT.md).

Audit kernel dan modul dari direktori kerja yang sama. Cek `.buildinfo` dan hash varian terpilih.
Aktifkan baris KernelSU bila perlu.

```bash
python3 "$manifest/tools/check-private-structs.py" --ws "$ws"
python3 "$manifest/tools/scan-cfi-tracepoints.py" \
  --vmlinux "$work/out_single/vmlinux" --modules "$work/stage/rd/lib/modules" --verbose
candidate="$image"
# candidate="${image%.img}-kernelsu.img"
cat "$candidate.buildinfo"
md5sum "$candidate"
```

- Audit struktur wajib lulus 3/3. Pemindaian KCFI gagal bila ada `SKIP`, mismatch, atau tidak ada pasangan terperiksa.
  Tinjau `UNSCANNED` dan `UNPAIRED` manual.
- Cocokkan `boot_image_md5`, `kernel_release`, `common_commit`, `kernel_commit`, dan `vendor_modules_commit`.
  `kernel_dirty_files=0` dan `vendor_modules_dirty_files=0` wajib.
- Cek [status uji varian](../6.18/STATUS.md) dulu. Baru [flash](FLASH-AND-TEST.md#3-flash-dan-rollback).

## Pembanding r13

Ikut [sinkronisasi pertama](#sinkronisasi-pertama). Pakai **manifest dasar saja**.
Workspace dipakai ulang? Pindah overlay keluar `.repo/local_manifests/`.
Ulang `repo sync` dan `setup.sh`. Pakai keluaran terpisah.

```bash
cd "$ws"
bazel_out="$ws/out_bazel"
OUT_DIR="$bazel_out" "$manifest/build.sh" user
```

Ambil `boot-lz4.img` dan `system_dlkm` dari satu build CI Google. Ikuti tag manifest.
Balik ke LTS: pasang overlay, sync, jalan `setup.sh`, lalu [bangun ulang](#perintah-build).

## Repack 5-image

Single Boot? Lewati bagian ini. Pakai `ws`, `manifest`, `bazel_out` dari profil aktif.
LTS: ambil `boot-lz4.img` dan `system_dlkm.flatten.erofs.img` dari satu `build.sh gki`.
Keduanya pakai kunci sementara yang sama.

### Setup patch zstd untuk Android_boot_image_editor

Siapkan [Android Boot Image Editor](https://github.com/cfig/Android_boot_image_editor) revisi `f692aff`.
Pasang JDK lengkap dengan `javac`. Siapkan juga [OrangeFox X6871](#unduhan-referensi).
Cek SHA-256 unduhan. Salin sebagai `vendor_boot.img` ke direktori packer.
Tentukan path absolut `PACKER`. Terapkan patch ramdisk zstd dan ramdisk kosong sekali saja.

```bash
export PACKER="$HOME/Android_boot_image_editor"
cd "$PACKER"
git apply "$manifest/patches/abie-zstd-ramdisk.patch"
./gradlew unpack
test -d build/unzip_boot/root.1
```

Siapkan dependensi Gradle untuk `pack --offline`. Perlu? Arahkan `org.gradle.java.home` ke JDK.

### Kemas dan verifikasi modul

Kedua skrip repack butuh staging `6.18.*` dari build `user` yang sama.
Pakai path direktori rilis setelah symlink diikuti. Ada beberapa direktori?
Ganti pola `candidates` dengan satu path yang sudah dicek.

```bash
cd "$manifest" && export KERNEL_ROOT="$ws" &&
out=$(mktemp -d "$HOME/x6871-images.XXXXXXXX") && dlkm="$out/dlkm-work" &&
candidates=("$bazel_out"/*/execroot/_main/bazel-out/*/bin/kernel_device_modules-6.18/mgk_64_k618_customer_modules_install.user/staging/lib/modules/6.18.*) &&
[[ ${#candidates[@]} == 1 && -d "${candidates[0]}" ]] &&
staging="${candidates[0]}" &&
./tools/repack/repack-vendor-boot-latest.sh --skip-build --staging "$staging" \
  --out "$out/vendor_boot.img" &&
./tools/repack/repack-dlkm-latest.sh --staging "$staging" --out-dir "$out" --work-dir "$dlkm" &&
./tools/verify-kmi-abi.py --ws "$ws" --out-dir "$bazel_out" \
  --vb-dir "$PACKER/build/unzip_boot/root.1/lib/modules" \
  --vd-dir "$dlkm/vendor_dlkm/lib/modules" --od-dir "$dlkm/odm_dlkm/lib/modules" &&
printf 'Hasil repack di %s\n' "$out" || { echo 'Repack gagal. Periksa staging dan log.' >&2; false; }
```

- `--out-dir` DLKM tunjuk folder image. Verifier tunjuk root Bazel.
  Pakai direktori kerja DLKM baru. Hasil lama tetap tersimpan.
- `strip` atau `depmod` gagal? Staging recovery lama tetap utuh. Repack bandingkan semua isi `lib/modules` di image dengan staging.
  Termasuk daftar muat dan dependensi. DTB, bootconfig, `vendor_ramdisk01` wajib identik dengan basis recovery.
  Cek AVB kedua DLKM. Jangan salin modul dari image lama. Jangan masukkan modul GKI terproteksi.
- **8/8** wajib lulus. Cakup KMI, ukuran halaman, flag `vermagic`, simbol, CRC.
  Ulang [audit statis](#verifikasi-sebelum-flash) pakai `vmlinux` dan `$staging` dari build `user`.
  Cek `vendor_boot.img.buildinfo` sebelum [flash](FLASH-AND-TEST.md#lima-image).

## Cek kontrak lintas repo sebelum build

Ubah target, driver, atau urutan modul? Jalan ini dari root tiap repo.

| Repo | Perintah | Yang diperiksa |
|---|---|---|
| Modul perangkat | `python3 kernel/kleaf/devices/test_runtime_allowlist.py` | Label lengkap paket dan target OOT tiap varian |
| Modul vendor | `python3 tests/test_imgsensor_profiles.py` (perlu `cpp`) | Profil sensor, registrasi dan guard kalibrasi kamera |
| Manifest | `python3 tests/boot/test_module_order.py` | Urutan daftar modul sesudah ekspansi |

### Uji urutan daftar modul X6871

[Tes](../../tests/boot/test_module_order.py) cek jumlah dan SHA-256 sesudah ekspansi. Termasuk path dan duplikat.
Bandingkan `read_module_list(path, basename_only=False)` sebelum dan sesudah ubah. Ubah hanya hash daftar yang memang sengaja diubah.
Cek `recovery-modules.txt`, `modules.load`, `modules.load.recovery` bersama. Staging urut modul ikut dependensi. Uji boot dan recovery lagi.

## Konfigurasi dan perubahan GKI

- [build.sh](../../build.sh) baca urutan fragment dari `device.env`. Mau lihat perintah Bazel?
  Jalan `OUT_DIR="$bazel_out" bash -x "$manifest/build.sh" user` di workspace.
  Pertahankan `--allow_ddk_unsafe_headers` dan `--user_ddk_unsafe_headers`.
  Kconfig, `ko_deps`, banding modul ada di [porting](PORT.md).
- Ganti GKI? Cocokkan revisi, Clang/Rust, KMI, `modules.bzl`, `abi.stg.allowed_breaks`.
  GKI resmi: cek manifest dan banner CI. Sesuaikan Kleaf di luar `common`. Bangun ulang di output terpisah.
- Dari workspace 6.18, jalan [audit header](../../tools/kleaf/audit-6.18-ack-headers.py) dengan Python 3.
  Tinjau label hilang dulu. Baru pakai `--apply`.
  Jalan [generator daftar GKI](../../tools/kleaf/gen-6.18-gki-modules.py) pakai `--out "$TMPDIR/gki_modules_6.18.bzl"`.
  Banding hasil dengan `kernel_device_modules-6.18/kernel/kleaf/gki_modules_6.18.bzl`.
- Cocokkan ekspor dan CRC dengan `vmlinux.symvers`, `Module.symvers`, `abi.stg` target.
  Tinjau selisih STG pakai `stgdiff`. Ulang verifikasi sebelum ganti pin.

## Unduhan referensi

Donor dan dump simpan di luar repo. Cek perilaku bawaan pakai DTB, DTBO, modul stock.

| Sumber | Untuk apa | Catatan |
|---|---|---|
| [Repo modul OPPO Reno12 (MT6896)](https://github.com/oppo-source/android_kernel_modules_oppo_mt6896/tree/oppo/mt6896_b_16.0_reno12), branch `oppo/mt6896_b_16.0_reno12` | Donor driver dan media | Modul donor sudah di repo modul vendor. Build tidak butuh clone terpisah. |
| [Kernel OnePlus Ace (MT6895, 5.10)](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895/tree/oneplus/mt6895_v_15.0.0_ace), branch `oneplus/mt6895_v_15.0.0_ace` | Donor driver Pixelworks Iris5 (`iris_*.c/.h`). Referensi hook DRM v1 | Acuan porting CMD-mode. Kode terkait di `mediatek_v2/v1/`. |
| [Tarball MT6897 Infinix](https://d1wd32b69guoqm.cloudfront.net/opensource/android15_kernel_modules_and_devicetree_mt6897.tar.gz) dari [Infinix Open Source Center](https://opensource.dev.infinixmobility.com/) | Donor driver Transsion 6.1 | Referensi porting saja. Bukan dasar build. |
| [Dump OPPO PMX110](https://gitlab.com/rama-firmware-dumps/oppo/PMX110) | Pembanding biner modul MediaTek 6.18 | Lihat [analisis modul PMX110](../archive/6.18/PMX110-REFERENCE.md). |
| [Dump firmware stock X6871](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1), branch `X6871-16.3.0.155SP20(OP008PF001AZ)` | Image bawaan, modul `.ko` stock, DTB/DTBO stock | Rollback: pakai firmware bawaan cocok perangkat dan versi sebelumnya. |
| [OrangeFox X6871 k6.18](https://github.com/transsion-custom-recovery-6-12/twrp-device_infinix_Infinix-X6871/releases/download/fox-16.0-k6.18-20261128/OrangeFox-X6871-k6.18-xos16.3.0.155.img) | Base `vendor_boot` 6.18 (jalur 5-image legacy) | Rilis `fox-16.0-k6.18-20261128`, 64 MiB. SHA-256 `3d194830507f4d350caf99f2181aaf4a303dff13271c0082cda67670e6edaa8c`, MD5 `6503f225505f24bb18cd9453ae1abca4`. Policy TWRP beda dari [SELinux Android](SELINUX-6.18.md). |
