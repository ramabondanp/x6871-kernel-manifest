# Build kernel X6871 untuk Linux 6.18

Untuk pemakaian harian, ikuti [build Single Boot](#build). Gunakan [r13](#pembanding-r13)
sebagai pembanding dan [panduan terpisah](../7.3/BUILD.md) untuk eksperimen 7.3.

## Sebelum mulai

- Gunakan Linux x86-64 dengan Bash, Git, [Repo](https://gerrit.googlesource.com/git-repo/),
  Python 3, `make`, `zstd`, `lz4`, `cpio`, `depmod` dan `llvm-strip`.
  Verifier memerlukan `llvm-objcopy`, `readelf` dan `modinfo` di `PATH`.
- Sediakan ruang untuk sumber dan keluaran build. Gunakan `~/tmp` atau `$TMPDIR` di luar `/tmp`.
  Pisahkan induk tiap workspace karena `setup.sh` menyiapkan tautan `../vendor/mediatek`.
- Pertahankan DTB dan DTBO bawaan. Ikuti pin `common` di [overlay LTS](../../local_manifest-6.18-lts.xml).
  Pada pin ini [setup.sh](../../setup.sh) menerapkan [patch SELinux](SELINUX-6.18.md)
  yang **melewati pemeriksaan `firmware_load` meski policy menolak akses**.
  Patch Single Boot hanya diterapkan di worktree terisolasi.
- Contoh ini memakai [X6871](../../devices/x6871/device.env) dari `kernel/kleaf/devices/registry.bzl`.
  Gunakan target terdaftar. Jalankan contoh di satu sesi Bash dan berhenti jika ada kegagalan.

## Build

### Sinkronisasi pertama

Pasang [manifest dasar](../../local_manifest-6.18.xml) dan overlay LTS sebelum `repo sync`.
Awalan `zz-` memilih `android17-6.18-lts` setelah manifest dasar dibaca.
Lewati `git clone` jika checkout manifest sudah tersedia.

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

Saat pin atau profil berubah, salin ulang XML yang berlaku, jalankan `repo sync`
dan `setup.sh`, lalu bangun ulang. Pisahkan keluaran setiap perangkat dan KMI.

### Perintah build

Gunakan satu `OUT_DIR` untuk modul dan GKI. Sebelum repack final, commit perubahan
modul dan pastikan kedua repo modul bersih.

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

Pilih **satu** perintah pengemasan. Gunakan yang pertama untuk image standar saja.

```bash
"$manifest/tools/build-single-boot.sh" --ws "$ws" --out-dir "$bazel_out" \
  --work-dir "$work" --verify --out "$image"
```

Untuk kedua varian sekaligus, arahkan `KERNELSU_RAMDISK` ke ramdisk KernelSU 6.18 yang sesuai.

```bash
KERNELSU_RAMDISK="$HOME/x6871-ref/kernelsu-ramdisk-6.18.lz4" \
  "$manifest/tools/build-single-boot.sh" --ws "$ws" --out-dir "$bazel_out" \
  --work-dir "$work" --verify --out "$image" --with-kernelsu
```

Untuk mengganti ramdisk saja, tambahkan `--repack-only` dengan `--work-dir` yang sama.
Skrip memeriksa sumber, metadata relink dan artefak. Jika sumber berubah, ulangi
[build](#perintah-build) dan kemas tanpa `--repack-only`. Gunakan direktori kerja
baru bila worktree lama ditolak.

### Verifikasi sebelum flash

`--verify` menjalankan [verifier KMI/ABI](../../tools/verify-kmi-abi.py) dengan
`--strict-vermagic` pada modul yang akan dikemas. Pastikan **8/8 lulus**,
`vmlinux.symvers` dan sertifikat cocok dengan Kleaf, serta AVB, header dan
ukuran image lolos pemeriksaan [Single Boot](../6.18/SINGLE-BOOT.md).

Audit kernel dan modul dari direktori kerja yang sama. Periksa `.buildinfo`
dan hash untuk varian yang dipilih. Aktifkan baris KernelSU bila diperlukan.

```bash
python3 "$manifest/tools/check-private-structs.py" --ws "$ws"
python3 "$manifest/tools/scan-cfi-tracepoints.py" \
  --vmlinux "$work/out_single/vmlinux" --modules "$work/stage/rd/lib/modules" --verbose
candidate="$image"
# candidate="${image%.img}-kernelsu.img"
cat "$candidate.buildinfo"
md5sum "$candidate"
```

- Pastikan audit struktur lulus 3/3. Pemindaian KCFI gagal jika ada
  `SKIP`, mismatch atau tidak ada pasangan yang diperiksa. Tinjau
  `UNSCANNED` dan `UNPAIRED` secara manual.
- Cocokkan `boot_image_md5`, `kernel_release`, `common_commit`, `kernel_commit`
  dan `vendor_modules_commit`. Pastikan `kernel_dirty_files=0` dan `vendor_modules_dirty_files=0`.
- Lihat [status uji varian](../6.18/STATUS.md) sebelum [flash](FLASH-AND-TEST.md#3-flash-dan-rollback).

## Pembanding r13

Ikuti [sinkronisasi pertama](#sinkronisasi-pertama) dengan **manifest dasar saja**.
Jika memakai ulang workspace, pindahkan overlay ke luar `.repo/local_manifests/`,
lalu ulangi `repo sync` dan `setup.sh`. Gunakan keluaran terpisah.

```bash
cd "$ws"
bazel_out="$ws/out_bazel"
OUT_DIR="$bazel_out" "$manifest/build.sh" user
```

Ambil `boot-lz4.img` dan `system_dlkm` dari satu build CI Google sesuai tag manifest.
Untuk kembali ke LTS, pasang overlay, sinkronkan, jalankan `setup.sh` dan [bangun ulang](#perintah-build).

## Repack 5-image

Lewati bagian ini untuk Single Boot. Gunakan `ws`, `manifest` dan `bazel_out` dari
profil aktif. Untuk LTS, ambil `boot-lz4.img` dan `system_dlkm.flatten.erofs.img`
dari satu `build.sh gki` karena keduanya berbagi kunci sementara.

### Setup patch zstd untuk Android_boot_image_editor

Siapkan [Android Boot Image Editor](https://github.com/cfig/Android_boot_image_editor)
pada revisi `f692aff`, JDK lengkap dengan `javac` dan [OrangeFox X6871](#unduhan-referensi).
Periksa SHA-256 unduhan, lalu salin sebagai `vendor_boot.img` ke direktori packer.
Tentukan path absolut `PACKER`. Terapkan patch ramdisk zstd dan ramdisk kosong sekali.

```bash
export PACKER="$HOME/Android_boot_image_editor"
cd "$PACKER"
git apply "$manifest/patches/abie-zstd-ramdisk.patch"
./gradlew unpack
test -d build/unzip_boot/root.1
```

Siapkan dependensi Gradle untuk `pack --offline`. Arahkan `org.gradle.java.home` ke JDK bila perlu.

### Kemas dan verifikasi modul

Kedua skrip repack memerlukan staging `6.18.*` dari build `user` yang sama.
Gunakan path direktori rilis setelah symlink diikuti. Jika ada beberapa direktori,
ganti pola `candidates` dengan satu path yang sudah diperiksa.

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

- `--out-dir` untuk DLKM menunjuk folder image, untuk verifier menunjuk root Bazel.
  Gunakan direktori kerja DLKM baru agar hasil sebelumnya tetap tersimpan.
- Staging recovery lama tetap utuh jika `strip` atau `depmod` gagal. Repack
  membandingkan seluruh isi `lib/modules` di image dengan staging, termasuk
  daftar muat dan dependensi. DTB, bootconfig dan `vendor_ramdisk01` harus
  identik dengan basis recovery. Periksa AVB kedua DLKM. Jangan menyalin
  modul dari image lama atau memasukkan modul GKI terproteksi.
- Pastikan **8/8 lulus**, termasuk KMI, ukuran halaman, flag `vermagic`, simbol dan CRC.
  Ulangi [audit statis](#verifikasi-sebelum-flash) dengan `vmlinux` dan `$staging`
  dari build `user`. Periksa `vendor_boot.img.buildinfo` sebelum [flash](FLASH-AND-TEST.md#lima-image).

## Cek kontrak lintas repo sebelum build

Jalankan dari root masing-masing repo setelah mengubah target, driver atau urutan modul.

| Repo | Perintah | Yang diperiksa |
|---|---|---|
| Modul perangkat | `python3 kernel/kleaf/devices/test_runtime_allowlist.py` | Label lengkap paket dan target OOT untuk setiap varian |
| Modul vendor | `python3 tests/test_imgsensor_profiles.py` (perlu `cpp`) | Profil sensor, registrasi dan guard kalibrasi kamera |
| Manifest | `python3 tests/boot/test_module_order.py` | Urutan daftar modul setelah ekspansi |

### Uji urutan daftar modul X6871

[Tes](../../tests/boot/test_module_order.py) memeriksa jumlah dan SHA-256 setelah ekspansi, termasuk
path dan duplikat. Bandingkan `read_module_list(path, basename_only=False)` sebelum
dan sesudah perubahan. Perbarui hanya hash daftar yang sengaja diubah. Periksa
`recovery-modules.txt`, `modules.load` dan `modules.load.recovery` bersama.
Staging mengurutkan modul menurut dependensi. Uji kembali boot dan recovery.

## Konfigurasi dan perubahan GKI

- [build.sh](../../build.sh) membaca urutan fragment dari `device.env`. Untuk melihat
  perintah Bazel, jalankan `OUT_DIR="$bazel_out" bash -x "$manifest/build.sh" user`
  di workspace. Pertahankan `--allow_ddk_unsafe_headers` dan `--user_ddk_unsafe_headers`.
  Lihat [porting](PORT.md) untuk Kconfig, `ko_deps` dan perbandingan modul.
- Saat mengganti GKI, cocokkan revisi, Clang/Rust, KMI, `modules.bzl` dan
  `abi.stg.allowed_breaks`. Untuk GKI resmi, periksa manifest serta banner CI.
  Sesuaikan Kleaf di luar `common` dan bangun ulang di output terpisah.
- Dari workspace 6.18, jalankan [audit header](../../tools/kleaf/audit-6.18-ack-headers.py)
  dengan Python 3. Tinjau label yang hilang sebelum memakai `--apply`.
  Jalankan [generator daftar GKI](../../tools/kleaf/gen-6.18-gki-modules.py) dengan
  `--out "$TMPDIR/gki_modules_6.18.bzl"` untuk membandingkan hasilnya dengan
  `kernel_device_modules-6.18/kernel/kleaf/gki_modules_6.18.bzl`.
- Cocokkan ekspor dan CRC dengan `vmlinux.symvers`, `Module.symvers` dan `abi.stg`
  target. Tinjau selisih STG dengan `stgdiff` dan ulangi verifikasi sebelum mengganti pin.

## Unduhan referensi

Simpan donor dan dump di luar repo. Periksa perilaku bawaan dengan DTB, DTBO dan modul stock.

| Sumber | Untuk apa | Catatan |
|---|---|---|
| [Repo modul OPPO Reno12 (MT6896)](https://github.com/oppo-source/android_kernel_modules_oppo_mt6896/tree/oppo/mt6896_b_16.0_reno12), branch `oppo/mt6896_b_16.0_reno12` | Donor driver dan media | Modul donor sudah ada di repo modul vendor. Tidak perlu clone terpisah untuk build. |
| [Kernel OnePlus Ace (MT6895, 5.10)](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895/tree/oneplus/mt6895_v_15.0.0_ace), branch `oneplus/mt6895_v_15.0.0_ace` | Donor driver Pixelworks Iris5 (`iris_*.c/.h`) & referensi hook DRM v1 | Referensi porting CMD-mode. Kode terkait ada di `mediatek_v2/v1/`. |
| [Tarball MT6897 Infinix](https://d1wd32b69guoqm.cloudfront.net/opensource/android15_kernel_modules_and_devicetree_mt6897.tar.gz) dari [Infinix Open Source Center](https://opensource.dev.infinixmobility.com/) | Donor driver Transsion 6.1 | Hanya referensi porting, bukan dasar build. |
| [Dump OPPO PMX110](https://gitlab.com/rama-firmware-dumps/oppo/PMX110) | Pembanding biner modul MediaTek 6.18 | Lihat [analisis modul PMX110](../archive/6.18/PMX110-REFERENCE.md). |
| [Dump firmware stock X6871](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1), branch `X6871-16.3.0.155SP20(OP008PF001AZ)` | Image bawaan, modul `.ko` stock, DTB/DTBO stock | Untuk rollback, pakai firmware bawaan yang sesuai dengan perangkat dan versi yang dipakai sebelumnya. |
| [OrangeFox X6871 k6.18](https://github.com/transsion-custom-recovery-6-12/twrp-device_infinix_Infinix-X6871/releases/download/fox-16.0-k6.18-20261128/OrangeFox-X6871-k6.18-xos16.3.0.155.img) | Base `vendor_boot` untuk 6.18 (jalur 5-image legacy) | Rilis `fox-16.0-k6.18-20261128`, 64 MiB. SHA-256 `3d194830507f4d350caf99f2181aaf4a303dff13271c0082cda67670e6edaa8c`, MD5 `6503f225505f24bb18cd9453ae1abca4`. Policy TWRP terpisah dari [SELinux Android](SELINUX-6.18.md). |
