<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Profil Single Boot X6871 untuk Linux 7.3

**7.3 adalah profil utama untuk [setup baru dan pengembangan](../../docs/7.3/build/ci.md#server-sementara).**

Profil 7.3 mengunci [fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3)
cabang `x6871-android18-7.3` di [full.lock](full.lock). Build memakai Kbuild
langsung dengan LLVM dan Rust dari [toolchain.lock](toolchain.lock). Profil lama yang dibekukan,
[`6.18-lts`](../../docs/archive/6.18/BUILD.md), memakai AOSP.

## Mulai dari sini

Ikuti [rencana migrasi 165SP09](../../docs/7.3/firmware/165SP09/MIGRATION.md).
Targetnya firmware lengkap 165SP09. [Firmware 155](../../docs/7.3/firmware/165SP09/README.md#uji-boot-pada-firmware-155)
hanya untuk uji boot.
Hasil build lokal tidak memverifikasi firmware ponsel.

Dari direktori `ws`, jalankan [build-kernelsu.sh](build-kernelsu.sh)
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
Gunakan [alur Single Boot KernelSU](../../docs/7.3/build/README.md#iterasi-single-boot-kernelsu-73)
untuk build, iterasi modul dan audit lokal. [Tahap build](../../docs/7.3/build/README.md#tahap-build)
dapat dijalankan satu per satu untuk diagnosis. Buka [panduan developer](../../docs/7.3/README.md)
untuk melanjutkan investigasi, memeriksa ABI dan memilih uji.

## Susunan direktori

| Berkas / Direktori | Fungsi |
|---|---|
| [`full.lock`](full.lock), [`MODULES.md`](MODULES.md) | Commit dan tree fork kernel serta repo modul device dan vendor. |
| [`toolchain.lock`](toolchain.lock) | URL dan SHA-256 LLVM, Rust, bindgen, pahole dan alat image. |
| [`profile.env`](profile.env) | Pengaturan profil 7.3: nama repo, tingkat kompresi dan nama rilis kernel. |
| [`firmware.env`](firmware.env) | Target firmware 165SP09: perangkat, produk, model, build, OP, incremental, patch keamanan dan incremental partisi untuk metadata paket serta pra-instalasi. |
| [`sync.sh`](sync.sh), [`build-kernelsu.sh`](build-kernelsu.sh) | Skrip utama untuk menyiapkan workspace dan membangun kedua image. |
| [`tools/build/`](tools/build/) | [Tahap build](../../docs/7.3/build/README.md#tahap-build), [generator Kbuild](tools/build/module_rules.py) dan pemasangan toolchain. |
| [`tools/image/`](tools/image/) | Cache, staging, relink, pengemasan dan ekspor kedua image. |
| [`tools/verify/`](tools/verify/) | [Audit ABI](tools/verify/audit.sh), verifier GKI, modul dan Single Boot, layout `rq`, [UAPI](../../docs/7.3/build/audit.md#audit-fitur-dan-uapi) serta [pemeriksaan pra-instalasi](../../docs/7.3/firmware/165SP09/README.md#pemeriksaan-pra-instalasi). |
| [`ramdisk/`](ramdisk/) | Ramdisk LZ4 KernelSU 7.3 (`kernelsu-ramdisk-7.3.lz4`) dan `SHA256SUMS` untuk varian `boot-single-7.3-experimental-rama982-kernelsu.img`. |
| [`patches/`](patches/) | Patch [NoMount](patches/nomount/nomount.patch) dan [seri `single-boot`](patches/single-boot/README.md) (3 patch). |
| [`abi/x6871/`](abi/x6871/) | Allowlist impor `vmlinux` non-KMI X6871 yang ditinjau (`x6871.raw`, `consumers.tsv`, checksum di Git). |
| [`devices/x6871/dlkm/`](devices/x6871/dlkm/) | Selisih daftar modul 7.3 terhadap `devices/x6871/` di akar repo. |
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
| Pin dan profil | `full.lock` mengunci sumber dan `toolchain.lock` mengunci alat. `profile.env` berisi pengaturan, [`tools/common.sh`](tools/common.sh) fungsi bersama, dan [`tools/build/env.sh`](tools/build/env.sh) lingkungan kompilasi. |
| Build dan patch | Checkout di `ws` hanya dibaca. [Patch Single Boot](../../docs/7.3/build/single-boot.md#relink) dipasang di salinan `lab/common`. |
| Perangkat | Warisi [profil X6871](../../devices/x6871/device.env) dan daftar modul berlapis; simpan hanya selisih 7.3 di `devices/x6871/` dalam direktori ini. |
| Packer dan verifier | Bedakan verifikasi lokal 8/8 dan ABI resmi AOSP (pembanding, bukan [syarat rilis](../../docs/7.3/ABI.md#syarat-rilis-publik)). |
| Alat bersama | Gunakan [`module_list.py`](../../tools/module_list.py), [`check-private-structs.py`](../../tools/check-private-structs.py), dan [`scan_cfi_tracepoints.py`](../../tools/scan_cfi_tracepoints.py) dari root, serta jalankan regresi lewat `tests/`. |

## Ruang kerja terpisah

Tempatkan ruang kerja 7.3 di luar checkout manifest dan terpisah penuh dari
workspace versi lain (toolchain, staging dan artefak image):

```text
x6871-7.3/
├── ws/
│   ├── common/
│   ├── kernel_device_modules-7.3/
│   ├── vendor/mediatek/kernel_modules/
│   └── toolchain/
└── out-7.3/
    ├── lab/
    ├── work/M4-experimental/
    └── audit/
```

Paket M4 berisi varian standar dan KernelSU. Ikuti [ekspor image boot](../../docs/7.3/build/ci.md#ekspor-image-boot)
sebelum iterasi berikutnya. Cocokkan varian dan SHA-256 dengan
[status kandidat](../../docs/7.3/STATUS.md) sebelum uji perangkat.
Uji perangkat memerlukan audit statis dan **8/8 lokal**.
Rilis publik mengikuti [syarat rilis](../../docs/7.3/ABI.md#syarat-rilis-publik).
