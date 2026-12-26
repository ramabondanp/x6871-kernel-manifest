<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Eksperimen Single Boot X6871 untuk Linux 7.3

**7.3 adalah profil utama untuk [setup baru dan pengembangan](../../docs/7.3/build/ci.md#server-sementara).**

Profil 7.3 mengunci [fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3)
cabang `x6871-android18-7.3` di [manifest](local_manifest-7.3.xml).
Basis manifest tetap `common-android18-7.3`. Jalur stabil
[`6.18-lts`](../../docs/6.18/guides/BUILD.md) tetap memakai AOSP.

## Mulai dari sini

Ikuti [rencana migrasi 165SP09](../../docs/7.3/firmware/165SP09/MIGRATION.md).
Targetnya firmware lengkap 165SP09. [Firmware 155](../../docs/7.3/firmware/165SP09/README.md#uji-boot-pada-firmware-155)
hanya untuk uji boot.
Hasil build lokal tidak memverifikasi firmware ponsel.

Dari root workspace Repo 7.3, jalankan [build-kernelsu.sh](build-kernelsu.sh)
tanpa argumen untuk membuat dua image Single Boot dan mengaudit paket.
Setiap iterasi memakai `../out-7.3` yang sama. Sebelum memakai
[`--prepare-only` untuk uji host](../../docs/7.3/validation/README.md#menyiapkan-sumber-untuk-simulasi)
atau `--clean` untuk membangun dari nol, simpan image dan laporan yang
diperlukan di luar output. Kedua opsi dapat menghapus hasil sebelumnya.

- [Scheduler dan DVFS D9](../../docs/archive/7.3/SCHED-DVFS-D9.md) mencatat keputusan teknis dan hasil integrasi D9.6.
- [Status](../../docs/7.3/STATUS.md) membedakan pin sumber dengan image yang diuji.
- [Sumber modul](MODULES.md) menjelaskan pembaruan `full.lock`.

Untuk server sementara, gunakan [sync.sh](sync.sh) dan
[pengaturan 2–4 core](../../docs/7.3/build/ci.md#server-sementara).
Untuk diagnosis manual, ikuti [sinkronisasi pertama](../../docs/7.3/build/manual.md#sinkronisasi-pertama).
Gunakan [alur Single Boot KernelSU](../../docs/7.3/build/README.md#iterasi-single-boot-kernelsu-73)
untuk build, iterasi modul dan audit lokal. [Tahap manual](../../docs/7.3/build/manual.md#integrasi-m35)
tersedia untuk diagnosis. Buka [panduan developer](../../docs/7.3/README.md)
untuk melanjutkan investigasi, memeriksa ABI dan memilih uji.

## Susunan direktori

| Berkas / Direktori | Fungsi |
|---|---|
| [`local_manifest-7.3.xml`](local_manifest-7.3.xml), [`sparse-clang.xml`](sparse-clang.xml) | Kunci 52 proyek AOSP/OOT dan checkout Clang hemat ruang melalui [sync.sh](sync.sh). |
| [`full.lock`](full.lock), [`MODULES.md`](MODULES.md) | Pin SHA commit & tree repo modul device/vendor untuk profil `full`. |
| [`profile.env`](profile.env) | Variabel profil 7.3 (target, overlay, output, dan helper validasi modul). |
| [`firmware.env`](firmware.env) | Target firmware 165SP09: perangkat, produk, model, build, OP, incremental, patch keamanan dan incremental partisi untuk metadata paket serta pra-instalasi. |
| [`sync.sh`](sync.sh), [`setup.sh`](setup.sh), [`build-kernelsu.sh`](build-kernelsu.sh) | Skrip utama untuk sinkronisasi, pemeriksaan workspace beserta salinan aturan MGK, dan build kedua image. |
| [`tools/build/`](tools/build/) | Langkah yang dipanggil skrip utama. [`prepare-full.sh`](tools/build/prepare-full.sh) menyiapkan salinan terisolasi dan [`build-full.sh`](tools/build/build-full.sh) membangun GKI + MGK + OOT. [`trial-pins.sh`](tools/build/trial-pins.sh) menjalankan `--pin` dari [salinan manifest](../../docs/7.3/build/README.md#uji-commit-tanpa-mengubah-pin). [`build-minimal.sh`](tools/build/build-minimal.sh) membangun GKI fork, modul pembanding M2 serta biner `stg`/`stgdiff`. |
| [`tools/single-boot/`](tools/single-boot/) | Cache M4, staging, relink, pengemasan dan verifikasi kedua image. Termasuk [pemeriksaan pra-instalasi](../../docs/7.3/firmware/165SP09/README.md#pemeriksaan-pra-instalasi). |
| [`tools/audit/`](tools/audit/) | [Audit ABI M5](tools/audit/audit-m5.sh), pemeriksaan layout `rq`, [UAPI dan paritas fitur](../../docs/7.3/build/audit.md#audit-fitur-dan-uapi). |
| [`ramdisk/`](ramdisk/) | Ramdisk LZ4 KernelSU 7.3 (`kernelsu-ramdisk-7.3.lz4`) dan `SHA256SUMS` untuk varian `boot-single-7.3-experimental-rama982-kernelsu.img`. |
| [`patches/`](patches/) | Patch aturan MGK, patch [NoMount](patches/nomount/nomount.patch) dan [seri `single-boot`](patches/single-boot/README.md) (4 patch). |
| [`abi/x6871/`](abi/x6871/) | Allowlist impor `vmlinux` non-KMI X6871 yang ditinjau (`x6871.raw`, `consumers.tsv`, checksum di Git). |
| [`devices/x6871/dlkm/`](devices/x6871/dlkm/) | Overlay daftar modul X6871. `full/` dipakai build utama dan `minimal/` hanya untuk pembanding. |
| [`tests/`](tests/) | [Indeks simulasi host](tests/README.md) dan pemeriksaan yang membutuhkan salinan build `full`: [binder](tests/binder/), [boot](tests/boot/), [camera](tests/camera/), [charging](tests/charging/), [display](tests/display/), [integration](tests/integration/), [memory](tests/memory/), [scheduler](tests/scheduler/) dan [vfs](tests/vfs/). Unit test Python lintas profil ada di [`tests/`](../../tests/) root repo. |

[Seri lama](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) mendokumentasikan isi fork awal.
Build memakai commit fork langsung. Uji host swap masih memakai satu patch sebagai pembanding.
Catatan port ada di dokumen subsistem:
[scheduler, PELT dan Task Turbo](../../docs/7.3/subsystems/scheduler.md#scheduler-x6871-pada-profil-full-73),
[Binder](../../docs/7.3/subsystems/binder.md#rust-binder-m34), [firmware](../../docs/7.3/subsystems/firmware.md),
[Kbuild](../../docs/7.3/subsystems/kbuild.md) dan [NoMount](../../docs/7.3/subsystems/nomount.md).

## Pembagian tanggung jawab

| Komponen | Pembagian tanggung jawab |
|---|---|
| Manifest dan profil | XML mengunci revisi proyek. `profile.env` dan `full.lock` menyatukan target, label Kleaf, dan pin modul profil `full`. |
| Setup, build, dan patch | Jaga checkout utama `common` tetap bersih. Alur lama memasang seri Single Boot di M4. [Relink bawaan](../../docs/7.3/build/manual.md#uji-relink-dari-objek-m3) memasangnya di salinan M3 terisolasi. |
| Perangkat | Warisi [profil X6871](../../devices/x6871/device.env) dan daftar modul berlapis; simpan hanya selisih 7.3 di `devices/x6871/` dalam direktori ini. |
| Packer dan verifier | Pisahkan jalur 7.3 dari 6.18. Bedakan verifikasi lokal 8/8 (`--local`), pembanding diagnostik Gerrit PS6, dan ABI resmi AOSP (pembanding, bukan [syarat rilis](../../docs/7.3/ABI.md#syarat-rilis-publik)). |
| Alat bersama | Gunakan [`module_list.py`](../../tools/module_list.py), [`check-private-structs.py`](../../tools/check-private-structs.py), dan [`scan-cfi-tracepoints.py`](../../tools/scan-cfi-tracepoints.py) dari root, serta jalankan regresi 6.18 + 7.3 lewat `tests/`. |

## Ruang kerja terpisah

Tempatkan ruang kerja 7.3 di luar checkout manifest dan terpisah penuh dari
6.18 (prebuilt, cache Bazel, staging, `--work-dir`, dan artefak image):

```text
x6871-6.18/ws/
└── out_bazel_6.18_lts/
x6871-7.3/
├── ws/
│   ├── common/
│   ├── kernel_device_modules-7.3/
│   ├── vendor/mediatek/kernel_modules/
│   ├── build/
│   ├── prebuilts/
│   └── out_bazel_7.3/
└── out-7.3/
    ├── lab/
    ├── work/M4-experimental/
    └── audit/
```

Paket M4 berisi varian standar dan KernelSU. Ikuti [ekspor image boot](../../docs/7.3/build/ci.md#ekspor-image-boot)
sebelum iterasi berikutnya. Cocokkan varian dan SHA-256 dengan
[status kandidat](../../docs/7.3/STATUS.md) sebelum uji perangkat.
Uji perangkat eksperimental memerlukan audit statis dan **8/8 lokal**.
Rilis publik mengikuti [syarat rilis](../../docs/7.3/ABI.md#syarat-rilis-publik).
