<!-- SPDX-License-Identifier: GPL-2.0-only -->

# NoMount untuk X6871 7.3

[Patch NoMount](nomount.patch) menambahkan subsistem VFS NoMount di
`fs/nomount/`, sumber `fs/Kconfig`, entri `fs/Makefile`, dan
`CONFIG_NOMOUNT=y` pada `arch/arm64/configs/gki_defconfig`. Patch ini
kini terintegrasi sebagai commit fork `60c3c99a099f` ("fs: add NoMount
as built-in VFS redirection subsystem") di atas `efadcaa75ba6`; berkas
patch dipertahankan sebagai acuan impor. Isinya tidak bergantung pada
patch scheduler, Binder, firmware atau swap.

## Sumber

| Keterangan | Nilai |
|---|---|
| Repositori | [maxsteeel/nomount](https://github.com/maxsteeel/nomount), cabang `master` |
| Revisi | `cd1cc931bafe07aafa42a5836fcaef0175a9d05a` (lima commit setelah v2.4.0) |
| Berkas hulu | `kernel/src/nomount.c`, `nomount.h`, `Kconfig`, `Makefile` |
| Protokol kernel | `NOMOUNT_BASE_VERSION "24"` |
| Lisensi | GPL-2.0-only; SPDX ditambahkan pada keempat berkas baru |
| Pin common impor | `01edf3f5566fbf2637ea7d5b2cf0252f756fa0cf` (basis AOSP) |
| Commit fork | `60c3c99a099fa1732183c9cf5e9b2038e77fd250` di atas `efadcaa75ba6` |

## Port ke 7.3

- Impor namespace `ANDROID_GKI_VFS_internal_*`, `VFS_internal_*` dan
  `ANDROID_GKI_VFS_EXPORT_ONLY` hanya diperlukan sampai 6.18. Pada 7.3
  simbol VFS internal yang dipakai NoMount diekspor dengan
  `EXPORT_SYMBOL` tanpa namespace, sehingga blok impor dilewati untuk
  versi 7.x.
- `nm_inode_is_new()` memakai `inode_state_read_once()` untuk 6.19 ke
  atas; jalur ini sudah ada di sumber hulu.
- API 7.3 lain yang dipakai sudah cocok: `getattr` empat argumen dengan
  idmap, `d_revalidate` empat argumen, `iterate_shared` tanpa
  `->iterate`, `mmap_prepare`, `xattr_handler.get` tanpa `__get`, dan
  `fscrypt_get_inode_info()`. Makefile mendeteksi fitur dari header.
- Hardening GKI dipertahankan: `-fno-stack-protector` dari Makefile
  hulu dihapus agar stack protector tetap aktif untuk `fs/nomount`.
  Flag lain mengikuti hulu (`-O3`, `-std=gnu11`,
  `-Wno-declaration-after-statement`).
- `config NOMOUNT` memakai `default n` dan diaktifkan eksplisit melalui
  `CONFIG_NOMOUNT=y`. Hulu memakai `default y`; dengan `default y`,
  `savedefconfig` Kleaf menghapus baris defconfig dan pemeriksaan
  konfigurasi GKI gagal. `default n` juga menjaga fitur tetap opt-in
  pada konfigurasi lain.
- `NOMOUNT_COMMITS` tidak aktif karena repo `common` bukan repo
  NoMount; versi yang dilaporkan tetap `24`.

## Integrasi build

- `fs/nomount/Kconfig` memilih `KEYS`, yang sudah aktif pada konfigurasi
  GKI 7.3.
- `CONFIG_NOMOUNT=y` membuat subsistem built-in di `Image`; tidak ada
  modul baru, perubahan daftar muat, header UAPI, DTB/DTBO atau ekspor
  KMI.
- `nomount_init` mendaftarkan key type `nomount` melalui `fs_initcall`.
  `MODULE_IMPORT_NS` untuk 7.x tidak ikut dikompilasi.

## Verifikasi

```bash
python3 experiment/7.3/tests/check-nomount.py "$FULL"
```

Uji host memeriksa SPDX, hook Kconfig/Makefile/defconfig, prototipe VFS
7.3 yang dipakai, hasil deteksi Makefile dan ketiadaan `BUG()` atau
`WARN()`. Hasil build, audit ABI lokal serta batas uji dicatat di
[status](../../../../../docs/7.3/STATUS.md#nomount) dan
[panduan NoMount](../../../../../docs/7.3/NOMOUNT.md).

## Batas

- Dentri persisten 7.3 (`DCACHE_PERSISTENT`, antara lain procfs `self`)
  tidak dimodelkan oleh hijack dentry NoMount. Aturan pada pseudo-fs
  tersebut belum diuji dan bukan target modul X6871.
- Urutan teardown superblock 7.3, jalur `d_splice_alias` direktori dan
  `mmap_prepare` ext4/f2fs perlu diuji saat aturan dipasang di
  perangkat. Penggantian `mmap_prepare` dengan helper generik adalah
  perilaku hulu, bukan selisih 6.18 ke 7.3.
- Boot teramati pada pin SLUB (lihat [status](../../../../../docs/7.3/STATUS.md#boot-pin-slub));
  uji fungsi lengkap pada X6871 belum dijalankan.

## Pelepasan

Lepas patch bila NoMount mendukung 7.3 secara resmi dan dapat dibangun
sebagai LKM GKI tanpa patch `common`, atau bila perubahan pin mengubah
API VFS sehingga port ini tidak lagi sesuai. Sebelum melepas, jalankan
`prepare-full.sh`, build penuh, audit lokal 8/8 dan boot pada perangkat.
