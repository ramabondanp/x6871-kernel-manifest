<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Patch 6.18 untuk X6871

Pilih patch sesuai tahap di [panduan build](../docs/6.18/guides/BUILD.md).
Skrip menangani persiapan workspace dan Single Boot. Dua patch terakhir
memerlukan tindakan manual pada alat repack atau sumber policy Android.
Untuk 7.3, gunakan [seri eksperimen](../experiment/7.3/README.md).

## Persiapan workspace

Setelah sinkronisasi, [setup.sh](../setup.sh) memasang tiga patch
aturan build berikut pada profil stabil `6.18-lts` dan pembanding `r13`.
Revisi aturan berasal dari [manifest dasar](../local_manifest-6.18.xml).
Setelah patch pertama, skrip menyalin `mgk.MODULE.bazel` ke
`MODULE.bazel` di akar workspace.

| Urutan dan sasaran | Alasan | Syarat pelepasan |
|---|---|---|
| 1. [bazel_mgk_rules](bazel_mgk_rules-6.18.patch) di `build/bazel_mgk_rules` | Mengenali versi 6.18 dan menyelaraskan dependensi, toolchain serta aturan DDK dengan Kleaf. | Aturan MGK bawaan dapat membangun target modul X6871 dengan Kleaf dan toolchain dari manifest. |
| 2. [bazel_common_rules](bazel_common_rules-6.18.patch) di `build/bazel_common_rules` | Mengganti `native.py_binary` dengan `py_binary` dari `rules_python` untuk alat distribusi Bazel 8. | Aturan bawaan bisa membuat dan menjalankan target distribusi dengan Bazel yang dipakai. |
| 3. [Kleaf](kleaf-localversion-suffix.patch) di `build/kernel` | Mendahulukan `LOCALVERSION_SUFFIX` yang tidak kosong saat menentukan akhiran rilis kernel. | Kleaf bawaan menghormati akhiran yang diminta dan mempertahankan perilaku semula jika variabel kosong. |

### Pengecualian SELinux khusus LTS

Setelah memasang ketiga patch aturan build, `setup.sh` memakai `git am`
untuk memasang
[patch firmware](common-6.18-selinux-firmware-load-compat.patch) di
`common` hanya pada SHA yang diizinkan skrip untuk [overlay LTS](../local_manifest-6.18-lts.xml).
Saat pin berganti, tinjau ulang pengecualian ini. Pembanding r13 dilewati.

**Patch melewati pemeriksaan SELinux `firmware_load` meski policy menolak
akses.** Policy bawaan Android 16 X6871 belum mengenal izin ini. Lepas patch
setelah izin dan label yang sesuai memungkinkan kernel memuat firmware
grafis, konektivitas dan haptik dengan SELinux enforcing. Ikuti
[pemeriksaan setelah boot](../docs/6.18/guides/SELINUX.md#pemeriksaan-setelah-boot).

## Pengemasan Single Boot

[build-single-boot.sh](../tools/build-single-boot.sh) menerapkan kedua
patch secara berurutan pada worktree `common` terisolasi. Pertahankan
checkout utama dan pisahkan jalur [repack lima image](../docs/6.18/guides/BUILD.md#repack-5-image).

| Urutan | Alasan | Syarat pelepasan |
|---|---|---|
| 1. [initramfs-last](common-6.18-single-boot-initramfs-last.patch) | Membuka initrd bootloader lebih dulu agar modul 6.18 menimpa modul bawaan tanpa mengganti `init`, `fstab` dan isi recovery lainnya. | Android dan recovery memilih modul 6.18 dengan urutan ekstraksi bawaan dan tetap memenuhi [batas ukuran](../docs/6.18/SINGLE-BOOT.md#mengapa-modul-berada-di-kernel). |
| 2. [modload](common-6.18-single-boot-modload.patch) | Memuat modul DLKM dalam dua fase. Loader menyimpan modul yang menunggu firmware sebelum `switch_root` dan memuatnya setelah vendor siap. | Jalur pengganti memuat seluruh dependensi dalam urutan yang benar, menunggu firmware dan menjaga recovery tanpa loader tambahan. |

Ketika toleransi loader aktif, upaya memuat modul DLKM bawaan yang tidak
kompatibel dapat dilaporkan berhasil. Pastikan modul pengganti benar-benar
termuat dengan [memeriksa kedua fase](../docs/6.18/SINGLE-BOOT.md#kapan-firmware-siap).

## Patch manual

| Patch dan sasaran | Kapan digunakan | Syarat pelepasan |
|---|---|---|
| [abie-zstd-ramdisk](abie-zstd-ramdisk.patch) pada Android Boot Image Editor | [Repack lima image](../docs/6.18/guides/BUILD.md#setup-patch-zstd-untuk-android_boot_image_editor) memerlukan dukungan ramdisk Zstd dan fragmen recovery kosong. | Editor bawaan bisa membongkar dan mengemas ulang kedua jenis ramdisk serta mempertahankan bagian `vendor_boot` yang wajib identik. |
| [selinux-x6871](selinux-x6871-6.18.patch) pada salinan policy platform dan vendor | Untuk kernel tanpa bypass, [sesuaikan izin dan label](../docs/6.18/guides/SELINUX.md#patch-policy-android) sebelum membangun ulang policy dan image ROM. Mengubah policy saja tidak membatalkan bypass di kernel. | Policy bawaan sudah mendefinisikan izin, memberi akses yang diperlukan dan melabeli firmware dengan benar. |
