<!-- SPDX-License-Identifier: GPL-2.0-only -->

# NoMount pada Kernel 7.3

NoMount adalah subsistem VFS yang mengalihkan path dan menyuntikkan
berkas tanpa membuat mount. Pada profil 7.3 subsistem ini dibangun
langsung ke kernel (`CONFIG_NOMOUNT=y`) dari sumber
[maxsteeel/nomount](https://github.com/maxsteeel/nomount) commit
`cd1cc93` dengan protokol kernel 24. Aturan redirection disimpan di RAM;
`/proc/mounts` tidak berubah.

[Patch dan catatan port](../../experiment/7.3/patches/common-7.3/nomount/README.md)
memuat asal, perubahan untuk 7.3 dan syarat pelepasan. Hasil build,
audit dan batas uji ada di [status](STATUS.md#nomount).

## Status singkat

| Pemeriksaan | Hasil |
|---|---|
| Integrasi sumber | `fs/nomount/` dan `CONFIG_NOMOUNT=y` masuk sebagai commit fork `60c3c99a099f`; tidak ada perubahan DTB/DTBO, daftar modul, UAPI atau ekspor KMI. Berkas `nomount.patch` dipertahankan sebagai acuan impor. |
| Build dan audit | Lihat [status](STATUS.md#nomount). |
| Boot perangkat | **Teramati** pada pin SLUB (lihat [status](STATUS.md#boot-pin-slub)); uji fungsi lengkap belum dijalankan. |
| Khusus | NoMount bukan security boundary; hanya untuk root dan penelitian. |

## Mengapa built-in

Kernel 7.3 X6871 dibangun dari fork `common` X6871. NoMount
ditempatkan sebagai subsistem `fs/nomount` agar tidak memerlukan LKM
tambahan, tanda tangan modul atau daftar muat baru. Metamodule NoMount
mendeteksi driver yang sudah aktif melalui `nm version`, lalu tidak
memuat LKM bawaan. CLI `nm` dan metamodule tetap berasal dari rilis
NoMount pengguna (v2.4.0, protokol 24).

## Sumber dan port

- Patch: [`nomount.patch`](../../experiment/7.3/patches/common-7.3/nomount/nomount.patch),
  kini commit fork `60c3c99a099f` ("fs: add NoMount as built-in VFS
  redirection subsystem") di atas `efadcaa75ba6`.
- Sumber hulu: commit `cd1cc931bafe07aafa42a5836fcaef0175a9d05a`,
  lima commit setelah v2.4.0; GPL-2.0-only.
- Perubahan port: SPDX pada berkas baru, impor namespace VFS Android
  dilewati untuk 7.x karena simbol 7.3 diekspor tanpa namespace, dan
  `-fno-stack-protector` hulu dihapus agar hardening GKI tetap aktif.
  Rincian ada di [catatan patch](../../experiment/7.3/patches/common-7.3/nomount/README.md).

## Build dan verifikasi

Karena mengubah `common`, build memakai pin fork baru. Perubahan pin
kecil diselaraskan secara inkremental (`M3.refresh` pada lab yang ada);
perubahan konfigurasi atau `--clean` mengganti lab dan work.

```bash
python3 experiment/7.3/tests/check-nomount.py "$FULL"
```

Uji host memeriksa hook Kconfig/Makefile/defconfig, SPDX, prototipe VFS
7.3, hasil deteksi Makefile dan ketiadaan `BUG()`/`WARN()` pada sumber.
Build penuh menjalankan verifikasi GKI, audit statis M3/M4, KCFI dan
audit ABI lokal 8/8. Prosedur lengkap ada di [panduan build](BUILD.md).
Unit test manifest dijalankan dengan:

```bash
python3 -B -m unittest discover -s tests
```

## Memakai di perangkat

1. Pasang image hasil build yang sudah lulus audit memakai prosedur
   [flash dan rollback](../guides/FLASH-AND-TEST.md#3-flash-dan-rollback).
   Panduan flash itu memakai contoh image stabil 6.18; untuk 7.3 ikuti
   [syarat firmware 165SP09](sp09/README.md#sebelum-memasang) dan
   [syarat uji perangkat 7.3](sp09/PLAN.md#syarat-uji-perangkat) terlebih
   dahulu, lalu gunakan nama ekspor 7.3 dari [STATUS](STATUS.md).
   Jangan mengubah DTB atau `dtbo.img`.
2. Pasang metamodule NoMount v2.4.0 dari rilis hulu melalui KernelSU
   atau APatch. Driver sudah built-in, jadi berkas `nomount.ko` tidak
   diperlukan.
3. Periksa `dmesg | grep NoMount` untuk `NoMount: Loaded successfully`
   dan `nm version` untuk versi protokol 24.
4. Uji aturan sederhana, lalu periksa daftar berkas dan `/proc/mounts`.
   Aturan CLI hanya bertahan sampai reboot; metamodule memulihkannya.

## Batas dan risiko

- Boot teramati pada pin SLUB (lihat [status](STATUS.md#boot-pin-slub));
  uji fungsi lengkap, suspend/resume dan pemulihan reboot belum dijalankan.
  Periksa juga Android 16
  DSU, Android 17, suspend/resume dan pemulihan setelah reboot paksa.
- Dentri persisten 7.3 (`DCACHE_PERSISTENT`, misalnya procfs `self`)
  belum dimodelkan; aturan pada pseudo-fs tersebut belum diuji. Urutan
  teardown superblock dan `mmap_prepare` ext4/f2fs juga belum diuji.
- NoMount mengubah operasi VFS dan penyimpanan key; kegagalan dapat
  memengaruhi lookup berkas dan boot. Siapkan image `boot` stock untuk
  pemulihan.
- Hanya proses dengan `CAP_SYS_ADMIN` yang dapat mengirim aturan.
  Redirection dapat menyembunyikan berkas dari alat userspace; jangan
  menganggapnya sebagai batas keamanan.
- Sumber hulu menandai proyek ini untuk penelitian dan pengembangan.
  Perbarui patch bila pin `common` atau API VFS berubah.

## Pelepasan

Lepas integrasi fork bila NoMount sudah mendukung 7.3 secara resmi
sebagai LKM GKI tanpa perubahan `common`, atau bila perubahan pin
membuat port tidak sesuai. Sebelum melepas, ulangi `prepare-full.sh`,
build penuh, audit lokal 8/8 dan boot pada perangkat.
