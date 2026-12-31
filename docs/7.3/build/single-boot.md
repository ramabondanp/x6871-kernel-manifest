<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Single Boot dan modul KernelSU di 7.3

[Jalur utama](README.md) · [CI dan server sementara](ci.md) · [Audit](audit.md)

Semua modul dikemas di dalam `Image`, sehingga flash cukup ke partisi `boot`.
Tahap [`image`](README.md#tahap-build) di `build.sh` menjalankan seluruh langkah
berikut melalui [image.sh](../../../profiles/7.3/tools/image/image.sh).

## Relink

1. Sebelum kernel dibangun, [patches.py](../../../profiles/7.3/tools/build/patches.py)
   memasang [tiga patch Single Boot](../../../profiles/7.3/patches/single-boot/README.md)
   di salinan `lab/common`. Kernel pertama ditautkan dengan initramfs kosong.
2. Konfigurasi, release, sertifikat publik, daftar modul dan symvers disalin
   ke `lab/evidence/baseline/`. `relink.json` mengikat hash modul, objek
   dan lingkungan build.
3. Setelah modul selesai, objek kernel disalin ke `work/out`. Kunci privat
   tetap di `lab/kernel`. Modul bertanda tangan disusun menjadi arsip,
   dikompresi Zstd, lalu ditautkan ulang ke kernel.
4. Verifier menolak relink yang mengompilasi ulang kode inti, mengubah ekspor
   atau memakai arsip lain. Log ada di `work/relink.log`.

Kedua varian memakai satu `Image`. Pada input yang sama, kompresi dan
relink dilewati.

## Isi paket

| Berkas di `work/dist` | Ramdisk luar |
|---|---|
| `boot.img` | Kosong |
| `boot-ksu.img` | [Ramdisk bawaan](../../../profiles/7.3/ramdisk/kernelsu-ramdisk-7.3.lz4) menyediakan `init`. `kernelsu.ko` diganti hasil build baru. |

Image memakai header v4 dan footer AVB `NONE`, dengan batas 115 MiB untuk
Image mentah dan 64 MiB untuk image boot.

Target firmware diambil dari [`firmware.env`](../../../profiles/7.3/firmware.env).
`.buildinfo` mencatat perangkat, target firmware, pin dan hash. Verifier
menolak paket dengan target yang hilang atau berbeda. Build tidak memeriksa
ponsel. Sebelum memasang, jalankan
[pemeriksaan pra-instalasi](../firmware/165SP09/README.md#pemeriksaan-pra-instalasi).

### Tanggal patch boot

Footer AVB membawa `com.android.build.boot.security_patch=2099-12-31`.
Boot stock 155 dan 165SP09 memakai `2026-08-05`. Nilainya diatur lewat
`boot_security_patch` di `firmware.env`.

> **Cadangkan data sebelum memasang.** Kunci `/data` mungkin naik ke tingkat
> 2099. Setelahnya boot stock atau image bertanggal lama berisiko tidak bisa
> membuka data. Kembali ke stock setelah image 2099 **belum diuji**.

Image tanpa properti ini terbaca sebagai `boot_patchlevel = 0`. Pada satu
HP dengan firmware 165SP09, kunci `/data` yang terakhir dipakai boot stock
ditolak dan init masuk recovery:

```
Trustonic TEE: 501(6)|CONFIGURE: os_version=160000, os_patchlevel=202611, vendor_patchlevel = 20261105, boot_patchlevel = 0
vold: keystore2 Keystore createOperation returned service specific error: -38
vold: [TRAN] ERROR: Original systemwide key is invalid!
```

Setelah properti ditambahkan, HP itu boot normal dengan data utuh. Namun
satu HP firmware 155SP20 dengan ROM port justru gagal dengan galat yang sama:

```
Trustonic TEE: 501(5)|CONFIGURE: os_version=170000, os_patchlevel=202610, vendor_patchlevel = 20261001, boot_patchlevel = 20260805
vold: keystore2 Keystore createOperation returned service specific error: -38
```

Pengguna melaporkan HP kedua boot kembali dengan `boot_patchlevel` 0.
**Satu nilai tidak cocok untuk semua HP.**

| HP | Tanpa tanggal | Dengan `2026-08-05` |
|---|---|---|
| Firmware 165, dari boot stock | Masuk recovery | Boot, data utuh |
| Firmware 155SP20, ROM port | Boot menurut pengguna | Masuk recovery |

- Aturan pastinya belum diketahui. Dugaan: tingkat patch harus cocok
  dengan yang dipakai saat kunci `/data` terakhir dibuat atau dinaikkan.
  Riwayat image dan format data HP kedua belum diketahui.
- Paket 11.09 WIB dengan tanggal 2099 dipakai menguji sidik jari di ROM
  port sampai kunci layar terbuka. Pengelola lalu memilihnya untuk semua
  paket berikutnya.
- Bila boot masuk recovery setelah ganti image, pasang lagi image
  sebelumnya. Jangan langsung format data.

## Mengapa modul ditautkan ke kernel

Modul ditautkan ke `Image`, bukan ditaruh di ramdisk `boot`, supaya image
tidak bergantung pada ukuran `vendor_boot` atau recovery yang terpasang.
Batas berikut dibaca dari biner 165SP09 dan sama dengan
[analisis awal di firmware 155](../../archive/6.18/SINGLE-BOOT-PLAN.md#2-kelayakan-hardware--anggaran-ukuran-terukur-pada-61866).

| Biner 165SP09 | Temuan |
|---|---|
| `preloader_ufs.img`, MD5 `90ae76e724bedf9bcbd5a284580c27ed` | `mb_kernel` 124,5 MiB di `0x40000000`, `mb_dtb` 4 MiB di `0x47c80000`, `mb_ramdisk` 64 MiB di `0x66f00000` |
| `lk.img`, MD5 `a1938dfa3cf1d4c1495324bb9beb6978` | `boot_linux_from_storage()` berhenti lewat assert bila seluruh ramdisk `vendor_boot`, ramdisk `boot` dan `0x400` byte melebihi `mb_ramdisk`. Bagian recovery selalu ikut dihitung. Ramdisk `boot` disalin tepat di belakang ramdisk vendor. |
| `vendor_boot.img`, MD5 `67a0d0a3f17909f330380e771e8c27fb` | Ramdisk 33.742.778 byte (32,2 MiB) dalam format LZ4 legacy tanpa penanda akhir |

Arsip modul dari image 7.3.11 berukuran 103,3 MiB sebelum kompresi. Total
ramdisk bila arsip itu dipindah ke `boot`, dengan batas 64 MiB:

| Kompresi | Arsip | Dengan `vendor_boot` stock | Dengan OrangeFox 43,5 MiB |
|---|---:|---:|---:|
| Zstd | 24,2 MiB | 56,4 MiB | 67,7 MiB, lewat batas |
| Gzip | 30,5 MiB | 62,7 MiB | 74,0 MiB, lewat batas |
| LZ4 legacy | 36,5 MiB | 68,6 MiB, lewat batas | 80,0 MiB, lewat batas |

Ukuran OrangeFox berasal dari analisis 6.18 dan belum diukur ulang.
Ramdisk KernelSU belum termasuk dalam total ini.

**Dua kesimpulan arsip perlu dibaca dengan koreksi berikut.**

- Bentrok format bukan penghalang mutlak. Pada simulasi host dengan
  `unlz4()` dari pin `common`, Zstd dan gzip yang langsung menempel gagal
  dengan `data corrupted`. Dengan empat byte nol di depan arsip, `unlz4()`
  selesai normal dan posisi berikutnya tepat di awal arsip modul.
  Cara ini belum dicoba di perangkat.
- Ramdisk bootloader yang gagal dibuka tidak langsung memicu panic. Kernel
  7.3 mencatat galat lalu melanjutkan boot. Panic hanya berlaku untuk
  initramfs bawaan.

Jalur ramdisk mungkin dipakai dengan `vendor_boot` stock, tetapi LK akan
berhenti pada OrangeFox. Relink hanya memerlukan sekitar satu menit,
jadi jalur sekarang dipertahankan. Tinjau ulang bila ukuran
ramdisk vendor, arsip modul atau alokasi LK berubah.

## Modul KernelSU

Build lokal dan CI memakai [pin KernelSU](../../../profiles/7.3/tools/image/kernelsu.py)
yang sama. [Builder](../../../profiles/7.3/tools/image/build-lkm.sh)
menyimpan riwayat Git di `work/kernelsu.git` untuk perhitungan versi.
Setiap pengemasan memakai checkout bersih dan direktori objek baru.
Kbuild memakai toolchain, konfigurasi dan header yang sama dengan kernel.
Jika build gagal, proses berhenti tanpa memakai modul bawaan.

Resep DDK dari fork dipakai pada salinan privat `modpost` dan melewati
pemeriksaan ekspor untuk modul ini. `check_symbol` memeriksa keberadaan
impor langsung terhadap `vmlinux`. Ini tidak membuktikan kecocokan CRC.
Pengemasan juga memeriksa rilis pada `vermagic` dan membandingkan BTF kernel
dengan BTF mandiri yang dihasilkan dari DWARF modul sebelum stripping.
[Pemeriksaan layout](../../../profiles/7.3/tools/image/lkm_layout.py)
mencocokkan ukuran struct dan union, urutan nama anggota, offset bit
dan lebar bitfield untuk tipe bernama yang ditemukan pada kedua sisi.
Tipe yang hanya muncul di modul dihitung terpisah. Tipe yang dihilangkan
compiler dan perilaku saat runtime tidak tercakup.

Templat LZ4 memakai format newc dengan `init` lalu `kernelsu.ko`.
Pengemasan mempertahankan isi dan metadata `init`. Audit memeriksa pin dan hash
modul di dalam image terhadap `.buildinfo`.

Untuk mengganti modul KernelSU saja, ubah pinnya lalu jalankan tahap
[`image` dan `audit`](README.md#tahap-build). Kernel dan modul lain dipakai
ulang. Audit memerlukan image standar serta image KernelSU jika
`.buildinfo` mencatat varian itu. Ukuran setiap image harus sesuai dengan
`boot_bytes` dan `SHA256SUMS` harus mencakup seluruh isi paket.
