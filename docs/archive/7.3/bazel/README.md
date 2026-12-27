<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Build Bazel 7.3

**Tidak dipakai lagi sejak 27 Desember 2026.** Gunakan
[panduan build aktif](../../../7.3/build/README.md).

Alur ini membangun kernel lewat Kleaf dan memerlukan 52 proyek AOSP,
termasuk Bazel, JDK dan beberapa versi Clang. Penggantinya memakai Kbuild
langsung dengan empat repo X6871 dan LLVM kernel.org.

Revisi terakhir yang berfungsi adalah
[commit `56c09e0a18aa`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/56c09e0a18aaf2e939ac8ee4a17e9ff363b637fb).
Pakai checkout itu untuk mengulang build lama. Berkas di direktori ini
hanya referensi dan tidak dapat dijalankan dari sini.

| Berkas | Fungsi asal |
|---|---|
| [local_manifest-7.3.xml](local_manifest-7.3.xml), [sparse-clang.xml](sparse-clang.xml) | Pin 52 proyek Repo dan checkout Clang parsial |
| [setup.sh](setup.sh) | Pemeriksaan workspace dan salinan aturan MGK |
| [patches/](patches/) | Patch aturan `bazel_common_rules` dan `bazel_mgk_rules` |
| [tools/](tools/) | Tahap GKI dan modul, build pembanding `minimal`, cache compiler, snapshot dan verifier manifest |
| [dlkm/](dlkm/) | Daftar modul untuk build `minimal` |
| [MANUAL.md](MANUAL.md) | Panduan tahap M1 sampai M5 dengan Bazel |
