<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Direktori firmware X6871 di recovery

X6871 SP20 memberikan `firmware_class.path=/odm/firmware,/vendor/firmware`.
Pada pin awal `f737500ce56abe03552e81a470e40e78f905e98f`, pemuat firmware
memperlakukan seluruh nilai sebagai satu direktori. Setelah probe SPI
GT9916 berhasil, pembacaan konfigurasi dan firmware mengembalikan
`-ENOENT`. Kegagalan pembaruan menghentikan inisialisasi sebelum
registrasi input. Haptic juga gagal meminta `haptic_ram.bin`.

## Urutan patch

1. [firmware-paths.patch](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/firmware/firmware-paths.patch) adalah ekspor asli
   [Gerrit 4463788 PS1](https://android-review.googlesource.com/c/kernel/common/+/4463788/1),
   status `NEW` pada 14 Desember 2026, revisi
   `1e23046d1e53bba63c1cd5fa35327c443649d582`, karya Prasad Sodagudi.
   Change-Id `I31d1470d7dd0255c7aefd856f3c129bdb4b7f2e8` juga dipakai
   [perubahan 6.18 PS5](https://android-review.googlesource.com/c/kernel/common/+/3878981/5)
   yang sudah masuk sebagai `66b6be383cac26e4972bca7f1cfc10c2bd9f368b`.
   Patch ini mandiri terhadap patch scheduler dan Binder.
2. [firmware-paths-validation.patch](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/firmware/firmware-paths-validation.patch)
   bergantung pada PS1. Perubahan lokal memvalidasi semua entri sebelum
   mengganti daftar, menghapus sisa entri lama, melewati entri kosong
   dan menjaga batas 255 byte per direktori. Maksimum sepuluh direktori.
   Direktori bawaan tetap dicoba setelah daftar kustom.

Saat memperbarui pin, lepas PS1 jika dukungan setara sudah tersedia.
Tinjau ulang patch kedua dan lepas bila validasi serta penggantian
daftar sudah ditangani upstream. Jangan menerapkan kedua patch pada
checkout utama. Uji [seri lengkap](../../../../../docs/7.3/BUILD.md#seri-patch-dan-pembaruan-pin)
dan jalankan dari root manifest dengan `FULL` menunjuk salinan hasil
`prepare-full.sh`.

```bash
python3 experiment/7.3/tests/boot/check-firmware.py "$FULL/common"
```

Tes host memakai kode parameter dan pembentukan nama file dari
`main.c` dengan simulasi keberadaan file. Di TWRP, periksa direktori
yang benar-benar tersedia saat probe, izin baca, log Goodix tahap
kedua, peristiwa input dan getaran. Jika ada `-EACCES`, periksa
penolakan `firmware_load` pada kebijakan recovery. Jika tetap
`-ENOENT`, periksa keberadaan file di ramdisk dan waktu mount.
