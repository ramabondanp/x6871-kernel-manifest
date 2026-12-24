<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Direktori firmware X6871 di recovery

Status fork: kedua patch di bawah sudah terintegrasi pada
[pin aktif](../STATUS.md#pin-aktif-dan-bukti-per-varian).
Teks berikut adalah catatan impor historis. Gejala ini adalah bagian dari [BOOT-002](../validation/boot.md#boot-002).

X6871 SP20 memberikan `firmware_class.path=/odm/firmware,/vendor/firmware`.
Pada pin awal `f737500ce56abe03552e81a470e40e78f905e98f`, pemuat firmware
memperlakukan seluruh nilai sebagai satu direktori. Setelah probe SPI
GT9916 berhasil, pembacaan konfigurasi dan firmware mengembalikan
`-ENOENT`. Kegagalan pembaruan menghentikan inisialisasi sebelum
registrasi input. Haptic juga gagal meminta `haptic_ram.bin`.

## Urutan patch

1. Patch historis `firmware-paths.patch` ([tautan berkas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/firmware/firmware-paths.patch)) adalah ekspor asli
   [Gerrit 4463788 PS1](https://android-review.googlesource.com/c/kernel/common/+/4463788/1),
   status `NEW` pada 14 Desember 2026, revisi
   `1e23046d1e53bba63c1cd5fa35327c443649d582`, karya Prasad Sodagudi.
   Change-Id `I31d1470d7dd0255c7aefd856f3c129bdb4b7f2e8` juga dipakai
   [perubahan 6.18 PS5](https://android-review.googlesource.com/c/kernel/common/+/3878981/5)
   yang sudah masuk sebagai `66b6be383cac26e4972bca7f1cfc10c2bd9f368b`.
   Patch ini mandiri terhadap patch scheduler dan Binder.
2. Patch historis kedua `firmware-paths-validation.patch` ([tautan berkas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/firmware/firmware-paths-validation.patch))
   bergantung pada PS1. Perubahan lokal memvalidasi semua entri sebelum
   mengganti daftar, menghapus sisa entri lama, melewati entri kosong
   dan menjaga batas 255 byte per direktori. Maksimum sepuluh direktori.
   Direktori bawaan tetap dicoba setelah daftar kustom.

Pada pin aktif kedua patch sudah di fork; jangan menerapkan ulang.
Saat pin berubah, lepas keduanya dari fork bila dukungan setara sudah
tersedia di upstream. Uji [seri lengkap](../build/manual.md#seri-patch-dan-pembaruan-pin).
Jalankan tes host dari `ws` dengan variabel profil dan `lab` seperti di
[lingkungan uji host](../validation/README.md#lingkungan-uji-host):

```bash
python3 "$profil/tests/boot/check-firmware.py" "$lab/common"
```

Tes host memakai kode parameter dan pembentukan nama file dari
`main.c` dengan simulasi keberadaan file. Di TWRP, periksa direktori
yang benar-benar tersedia saat probe, izin baca, log Goodix tahap
kedua, peristiwa input dan getaran. Jika ada `-EACCES`, periksa
penolakan `firmware_load` pada kebijakan recovery. Jika tetap
`-ENOENT`, periksa keberadaan file di ramdisk dan waktu mount.
