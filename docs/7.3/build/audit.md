<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Audit dan pemeriksaan build 7.3

[Jalur utama](README.md) · [CI dan server sementara](ci.md) · [Build manual](manual.md)

## Verifikasi lokal M5.4

`build-kernelsu.sh` menjalankan tahap ini otomatis. Untuk build manual atau
diagnostik tambahan, gunakan direktori laporan baru dan pasangan
lab/work dari build yang sama, mis. variabel di
[alur utama](README.md#iterasi-single-boot-kernelsu-73) atau
[lingkungan uji host](../validation/README.md#lingkungan-uji-host).
Di sini `lab` pada M5.4 adalah lab alur utama (`$out/lab`), bukan lab manual
`../full-73` di [build manual](manual.md#integrasi-m35).

```bash
"$profil/tools/audit/audit-m5.sh" --local "$lab" "$work" ../audit-manual
```

Simpan `report.json`, `local-crcs.tsv`, `private.txt` dan `cfi.txt`.
Dalam mode lokal, laporan memuat `method=elf-crc`. Kolom
`reference_sha256` mengikat `Module.symvers` dan `local_sha256` mengikat
tabel simbol, CRC heksadesimal dan penyedia dalam cakupan lokal.
Periksa [delapan pemeriksaan](../ABI.md#abi-lokal-x6871) dan
`package_sha256` sebelum ekspor. Build normal tidak memerlukan tool STG.

### Diagnostik STG

Untuk meninjau perubahan tipe saat pin fork, konfigurasi atau seri M4
berubah, simpan dump acuan di luar output sebelum mengganti build.
Jalankan dari workspace Repo. Gunakan direktori laporan baru setiap kali.

```bash
# Pada build acuan
"$profil/tools/audit/audit-m5.sh" --local --with-stg "$lab" "$work" ../audit-lama
# Pada build baru
"$profil/tools/audit/audit-m5.sh" --local --with-stg "$lab" "$work" ../audit-baru ../audit-lama/candidate.stg
```

Mode ini menjalankan audit ELF, membuat `full.stg` dan `candidate.stg`
serta memeriksa kesamaan CRC kedua dump dengan ELF. Jika ada dump
acuan, tinjau `short.txt` dan `diagnostic` di laporan. Argumen acuan
tanpa `--with-stg` tetap mengaktifkan mode ini.
[audit-m5.sh](../../../profiles/7.3/tools/audit/audit-m5.sh) menyiapkan
tool melalui `build-minimal.sh stg` bila diperlukan. `STG` dan `STGDIFF` dapat
menunjuk biner lokal.

## Audit fitur dan UAPI

Kedua pemeriksaan berikut bersifat manual dan tidak dipanggil workflow
bawaan. Jalankan dari `ws` 7.3 dengan `MANIFEST_ROOT` menunjuk checkout
manifest.

**Kesetaraan fitur.** Baseline adalah inventaris minimum M1/M2 pada pin
yang sama dengan lab `full`; jangan membuat baseline dari kandidat atau
memakai baseline pin lama. Hash `Module.symvers` M1 di baseline harus
cocok dengan workspace. `build-minimal.sh` memakai jalur minimum/GKI, bukan
`build-full.sh`.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/profiles/7.3"
lab=../full-73
export TMPDIR="$(dirname "$PWD")/tmp"
mkdir -p "$TMPDIR"
"$profil/tools/build/build-minimal.sh" gki
"$profil/tools/build/build-minimal.sh" objects
python3 -B "$profil/tools/audit/verify-feature-parity.py" \
    > ../inventory-m3.json
python3 -B "$profil/tools/audit/verify-feature-parity.py" \
    --baseline ../inventory-m3.json --full "$lab" > ../parity-m36.json
```

Mode baseline membaca `out_bazel_7.3/m2/obj`, `out_bazel_7.3/m2/common/.config`
dan `bazel-bin/common/kernel_aarch64/Module.symvers`. Mode `--full` membaca
salinan `full` atau arsip datar yang memuat `abi.json`, `modules.sha256`,
`runtime.txt`, `objects.txt`, `load-order.txt`, `device.symvers`,
`gki/Module.symvers` dan `mgk-final.config`. Periksa `errors`, `added`,
`excluded` serta perubahan konfigurasi. Pemeriksaan ini tidak menjalankan
modul; `not_checked` mencantumkan runtime, ioctl dan registrasi.

**UAPI.** Pemeriksaan header memerlukan root workspace 6.18 (`WS_618`)
dari [commit `257808676f48`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/257808676f48c0ecb1ee1e7bd3e106faeb567581)
yang memuat `common`, `kernel_device_modules-6.18` dan `vendor`, serta
Clang di `ws/prebuilts` sesuai `CLANG_VERSION` pada `common/bazel/constants.scl`
dan header host `/usr/include/asm-generic`. `--full` menunjuk salinan
`prepare-full.sh` (sumber dengan patch). Perintah dijalankan dari `ws` 7.3,
bukan dari dalam lab.

```bash
WS_618=/path/ke/ws-6.18
python3 -B "$profil/tools/audit/compare-uapi.py" "$WS_618" --full "$lab" \
    > ../uapi-m36.json
```

Perbandingan mencakup kode ioctl, layout arm64 dan flag Binder untuk
header Binder, Mali, VideoGo dan Hiber; dengan `--full` flag Binder wajib
cocok termasuk `TF_DEFER_COMPLETE=0x80`. Tanpa `--full`, selisih flag
hanya dilaporkan. Pemeriksaan ini tidak menjalankan driver dan tidak
membuktikan ioctl atau payload runtime; hasil runtime tetap belum diuji.

## Pemeriksaan khusus

Gunakan [matriks validasi](../validation/README.md) untuk memilih uji dan menyiapkan variabel. Judul berikut mempertahankan rujukan lama.

### Simulasi Transsion UX

Lihat [Scheduler dan DVFS](../subsystems/scheduler.md#simulasi-transsion-ux).

### Uji host tabel swap

Lihat [Memori, swap dan SLUB](../subsystems/memory.md#uji-host-tabel-swap).

### Uji host VINTF

Lihat [pemeriksaan boot dan recovery](../validation/boot.md#uji-host-vintf).

### Pemeriksaan scheduler dan DVFS

Lihat [Scheduler dan DVFS](../subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs).

### Uji host MT6375 dan suhu kamera

Lihat [uji gabungan](../validation/regression.md#uji-host-mt6375-dan-suhu-kamera).

### Uji present fence DRM v1

Lihat [Display, DRM dan panel](../subsystems/display.md#uji-present-fence-drm-v1).

### Uji host penantian daya DRM v1

Lihat [Display, DRM dan panel](../subsystems/display.md#uji-host-penantian-daya-drm-v1).

### Uji host teardown JPEG

Lihat [Kamera, JPEG dan flash](../subsystems/camera.md#uji-host-teardown-jpeg).

### Uji host NoMount

Lihat [integrasi NoMount](../subsystems/nomount.md#uji-host-nomount).

### Uji host panel RM69220

Lihat [Display, DRM dan panel](../subsystems/display.md#uji-host-panel-rm69220).

### Pemeriksaan firmware M6.1

Lihat [pemeriksaan boot dan recovery](../validation/boot.md#pemeriksaan-firmware-m61).

### Laporan ABI M3

Lihat [kontrak ABI](../ABI.md#laporan-abi-m3).
