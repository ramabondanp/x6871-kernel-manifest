<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Cara kerja Single Boot 6.18-lts pada X6871

Single Boot mengemas kernel dan modul yang dibutuhkan Android serta
recovery dalam satu `boot.img`. Hanya partisi `boot` yang diganti.
Pertahankan DTB dan DTBO bawaan serta pastikan partisi lain kompatibel,
terutama setelah berpindah dari [set lima image](FLASH-AND-TEST.md#1-pilih-jalur).

[Build dan verifikasi](BUILD.md#build-single-boot) · [Status tiap varian](STATUS.md#image-rujukan) · [Flash dan rollback](FLASH-AND-TEST.md#3-flash-dan-rollback)

## Mengapa modul berada di kernel

Bootloader X6871 membatasi ruang gabungan ramdisk vendor dan ramdisk
boot. Ukuran ramdisk vendor juga bergantung pada recovery yang terpasang.
Dengan menautkan arsip modul Zstd ke kernel, kedua varian Single Boot
dapat memakai kumpulan modul yang sama. Ramdisk luar varian standar
kosong. Pada varian KernelSU, ramdisk luar memuat komponen KernelSU.

| Batas | Dasar pemeriksaan |
|---|---|
| Partisi `boot` | Image akhir dengan header v4 dan footer AVB harus sesuai ukuran partisi 64 MiB. |
| Kernel setelah dekompresi | Tersedia 124,5 MiB antara alamat muat kernel `0x40000000` dan DTB `0x47c80000`. [Profil X6871](../../../devices/x6871/device.env) membatasi `Image` mentah hingga 115 MiB. |
| Ramdisk bootloader | Alokasi 64 MiB mencakup ramdisk vendor, ramdisk boot dan ruang tambahan `0x400` byte. |

Angka tersebut khusus X6871. [Analisis preloader dan LK](SINGLE-BOOT-PLAN.md#2-kelayakan-hardware--anggaran-ukuran-terukur-pada-61866)
memuat pengukuran awal dan keterbatasan format LZ4 bawaan.

## Urutan pemuatan modul

[Patch `initramfs_last`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/patches/common-6.18-single-boot-initramfs-last.patch)
membuka initrd dari bootloader lebih dulu, lalu menempatkan modul 6.18
di `/lib/modules`. Berkas `init`, `fstab` dan komponen recovery dari
ramdisk bawaan tetap tersedia.

| Tahap | Daftar muat | Perilaku |
|---|---|---|
| Recovery | [`modules.load.recovery`](../../../devices/x6871/modules.load.recovery) | Memuat modul recovery tanpa menjalankan kedua fase DLKM Android. |
| Android awal | [`modules.load`](../../../devices/x6871/modules.load) | Pengemas menambahkan [`single_boot_dlkm.ko`](../../../tools/single-boot/single_boot_dlkm.c) sebagai entri terakhir untuk memicu loader kernel. |
| Fase 1 | `single_boot_batch.load` | Memuat modul yang sudah bisa berjalan dan menyimpan berkas Fase 2 ke memori sebelum `switch_root`. |
| Fase 2 | `single_boot_post_vendor.load` | Menunggu firmware tersedia, memuat modul yang ditunda sesuai urutan dependensi, lalu membebaskan buffer. |

[Pengemas modul](../../../profiles/7.3/tools/image/initramfs.py) menggabungkan
daftar `system_dlkm`, `odm_dlkm`, `vendor_dlkm` dan [modul yang diminta layanan](../../../devices/x6871/ondemand-modules.txt).
Jika ada nama ganda, salinan `system_dlkm` yang bertanda tangan mendapat
prioritas. Modul yang sudah diperlukan pada tahap awal tetap di sana.
[Daftar Fase 2](../../../devices/x6871/stage2-modules.txt) menentukan modul
yang harus menunggu firmware. Modul lain yang bergantung padanya secara
langsung atau tidak langsung ikut ditunda.

### Kapan firmware siap

[Loader](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/patches/common-6.18-single-boot-modload.patch) memeriksa
`/vendor/firmware/conninfra.cfg` dan `/odm` pada sistem berkas selain
ramfs atau tmpfs. Ini mencegah salinan firmware di ramdisk recovery
memicu pemuatan radio terlalu dini. Setelah dua detik, keberadaan
`/vendor/firmware` pada sistem berkas yang memenuhi syarat juga cukup.

Batas tunggu Fase 1 adalah 60 detik. Jika firmware belum siap setelah
30 detik di Fase 2, loader mencatat timeout dan membebaskan buffer tanpa
memuat modul yang ditunda. Periksa log `single_boot_modload` dari
[kedua fase](FLASH-AND-TEST.md#4-verifikasi-boot) saat mendiagnosis
gangguan konektivitas.

## Pemeriksaan hasil build

- [Skrip Single Boot](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/tools/build-single-boot.sh) menerapkan dua
  patch di worktree terpisah. Relink harus mempertahankan rilis kernel,
  isi `vmlinux.symvers` dan sertifikat penandatanganan Kleaf dari build
  yang sama. `CONFIG_MODULE_SIG_PROTECT` tetap aktif.
- Opsi `--verify` menjalankan [verifier KMI/ABI](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/tools/verify-kmi-abi.py)
  dengan `--strict-vermagic` pada staging yang dikemas. Ikuti
  [pemeriksaan sebelum flash](BUILD.md#verifikasi-sebelum-flash)
  untuk audit struktur privat dan callback KCFI.
- Setelah loader aktif, `single_boot_tolerate=1` dapat mengabaikan
  `-ENOEXEC`, `-ENOKEY` dan `-EKEYREJECTED` saat sistem mencoba memuat
  kembali modul bawaan dari jalur DLKM atau `/vendor/lib/modules/`.
  Pesan `ignored incompatible stock DLKM` tidak membuktikan modul
  penggantinya sudah termuat. Periksa jumlah kegagalan dan
  [kesiapan modul Android](TRACKER.md#boot-dan-pemuatan-modul).
