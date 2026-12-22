<!-- SPDX-License-Identifier: GPL-2.0-only -->

# NoMount pada Kernel 7.3

NoMount adalah subsistem VFS yang mengalihkan path dan menyuntikkan
berkas tanpa membuat mount. Pada profil 7.3 subsistem ini dibangun
langsung ke kernel (`CONFIG_NOMOUNT=y`) dari sumber
[maxsteeel/nomount](https://github.com/maxsteeel/nomount) commit
`cd1cc93` dengan protokol kernel 24. Aturan redirection disimpan di RAM;
`/proc/mounts` tidak berubah.

[Patch dan catatan port](#nomount-untuk-x6871-73)
memuat asal, perubahan untuk 7.3 dan syarat pelepasan. Hasil build,
audit dan batas uji ada di [status](../STATUS.md#nomount).

## Status singkat

Fork memuat `fs/nomount/` dan `CONFIG_NOMOUNT=y` sejak `60c3c99a099f`.
Tidak ada perubahan DTB/DTBO, daftar modul, UAPI atau ekspor KMI.
Lihat [bukti boot](../validation/history.md#boot-pin-slub) dan [cakupan uji fungsi](../STATUS.md#nomount)
sebelum mencoba aturan pada perangkat.

## Mengapa built-in

Kernel 7.3 X6871 dibangun dari fork `common` X6871. NoMount
ditempatkan sebagai subsistem `fs/nomount` agar tidak memerlukan LKM
tambahan, tanda tangan modul atau daftar muat baru. Metamodule NoMount
mendeteksi driver yang sudah aktif melalui `nm version`, lalu tidak
memuat LKM bawaan. CLI `nm` dan metamodule tetap berasal dari rilis
NoMount pengguna (v2.4.0, protokol 24).

## Sumber dan port

- Patch: [`nomount.patch`](../../../experiment/7.3/patches/nomount/nomount.patch),
  kini commit fork `60c3c99a099f` ("fs: add NoMount as built-in VFS
  redirection subsystem") di atas `efadcaa75ba6`.
- Sumber hulu: commit `cd1cc931bafe07aafa42a5836fcaef0175a9d05a`,
  lima commit setelah v2.4.0; GPL-2.0-only.
- Perubahan port: SPDX pada berkas baru, impor namespace VFS Android
  dilewati untuk 7.x karena simbol 7.3 diekspor tanpa namespace, dan
  `-fno-stack-protector` hulu dihapus agar hardening GKI tetap aktif.
  Rincian ada di [catatan patch](#nomount-untuk-x6871-73).

## Build dan verifikasi

Gunakan [pin fork dan modul](../build/manual.md#seri-patch-dan-pembaruan-pin)
yang cocok. Jangan menerapkan ulang `nomount.patch`. Ikuti
[uji host NoMount](#uji-host-nomount) dan
[audit paket](../build/README.md#uji-lokal-dengan-satu-build). Untuk menjalankan
unit test NoMount dari root manifest, gunakan perintah berikut.

```bash
python3 -B -m unittest tests.build.test_nomount_73
```

## Memakai di perangkat

1. Pastikan [status kandidat](../STATUS.md) mengizinkan pengujian varian
   yang dipilih. Penuhi [syarat firmware 165SP09](../firmware/165SP09/README.md#sebelum-memasang)
   dan [syarat uji perangkat](../firmware/165SP09/MIGRATION.md#syarat-uji-perangkat).
   Siapkan boot stock untuk pemulihan. Gunakan hanya
   [salinan ekspor 7.3](../build/ci.md#ekspor-image-boot) dengan SHA-256 yang cocok.
   Pertahankan DTB dan DTBO stock.
2. Periksa `dmesg | grep -i nomount`. Pesan driver `NoMount: Loaded successfully`
   menandai inisialisasi. Pesan `nomount: boot completed safely.` saja
   belum membuktikan aturan VFS berfungsi.
3. Pasang metamodule NoMount v2.4.0 melalui KernelSU atau APatch.
   Jalankan `nm version` dari CLI NoMount dan pastikan protokol 24.
   Driver sudah built-in sehingga `nomount.ko` tidak diperlukan.
4. Uji penambahan dan pelepasan aturan, `whiteout`, `opaque` serta
   pengecualian UID. Bandingkan hasil akses berkas dan `/proc/mounts`
   sebelum dan sesudah setiap perubahan. Periksa log untuk `WARN` dan `BUG`.
5. Ulangi pada Android 16 DSU dan Android 17. Periksa suspend/resume
   dan pemulihan setelah reboot. Aturan CLI disimpan di RAM dan harus
   dipulihkan oleh metamodule setelah reboot.

## Batas dan risiko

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
  Tinjau integrasi di fork bila pin `common` atau API VFS berubah.

## Pelepasan

Lepas integrasi fork bila NoMount sudah mendukung 7.3 secara resmi
sebagai LKM GKI tanpa perubahan `common`, atau bila perubahan pin
membuat port tidak sesuai. Sebelum melepas, ulangi `prepare-full.sh`,
build penuh, audit lokal 8/8 dan boot pada perangkat.

## Pemeriksaan VFS

### VFS-001

**Risiko lookup, reboot dan teardown NoMount** · Diselidiki

Batasi pengujian aturan pada berkas yang dapat dipulihkan. Uji
`d_splice_alias` pada direktori, teardown superblock dan `mmap_prepare`
pada ext4/f2fs. Periksa akses menurut UID, pemulihan setelah reboot
paksa dan suspend/resume. Setelah pelepasan, ulangi juga uji aturan.
Lihat [catatan pelepasan](#pelepasan-1).

## Uji host NoMount

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Gunakan lab `full` dari [pin fork aktif](../STATUS.md#fork-common).
[Siapkan sumber](../validation/README.md#menyiapkan-sumber-untuk-simulasi) bila lab belum diselaraskan.
Skrip memeriksa `fs/nomount/`, hook Kconfig/Makefile/defconfig,
prototipe VFS 7.3 dan hasil deteksi Makefile.

```bash
python3 -B "$profil/tests/vfs/check-nomount.py" "$lab"
```

Lanjutkan ke [uji fungsi](#memakai-di-perangkat) setelah verifikasi paket.

## NoMount untuk X6871 7.3

[Patch NoMount](../../../experiment/7.3/patches/nomount/nomount.patch) menambahkan subsistem VFS NoMount di
`fs/nomount/`, sumber `fs/Kconfig`, entri `fs/Makefile`, dan
`CONFIG_NOMOUNT=y` pada `arch/arm64/configs/gki_defconfig`. Patch ini
kini terintegrasi sebagai commit fork `60c3c99a099f` ("fs: add NoMount
as built-in VFS redirection subsystem") di atas `efadcaa75ba6`; berkas
patch dipertahankan sebagai acuan impor. Isinya tidak bergantung pada
patch scheduler, Binder, firmware atau swap.

### Sumber

| Keterangan | Nilai |
|---|---|
| Repositori | [maxsteeel/nomount](https://github.com/maxsteeel/nomount), cabang `master` |
| Revisi | `cd1cc931bafe07aafa42a5836fcaef0175a9d05a` (lima commit setelah v2.4.0) |
| Berkas hulu | `kernel/src/nomount.c`, `nomount.h`, `Kconfig`, `Makefile` |
| Protokol kernel | `NOMOUNT_BASE_VERSION "24"` |
| Lisensi | GPL-2.0-only; SPDX ditambahkan pada keempat berkas baru |
| Pin common impor | `01edf3f5566fbf2637ea7d5b2cf0252f756fa0cf` (basis AOSP) |
| Commit fork | `60c3c99a099fa1732183c9cf5e9b2038e77fd250` di atas `efadcaa75ba6` |

### Port ke 7.3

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

### Integrasi build

- `fs/nomount/Kconfig` memilih `KEYS`, yang sudah aktif pada konfigurasi
  GKI 7.3.
- `CONFIG_NOMOUNT=y` membuat subsistem built-in di `Image`; tidak ada
  modul baru, perubahan daftar muat, header UAPI, DTB/DTBO atau ekspor
  KMI.
- `nomount_init` mendaftarkan key type `nomount` melalui `fs_initcall`.
  `MODULE_IMPORT_NS` untuk 7.x tidak ikut dikompilasi.

### Verifikasi

```bash
python3 experiment/7.3/tests/vfs/check-nomount.py "$FULL"
```

Uji host memeriksa SPDX, hook Kconfig/Makefile/defconfig, prototipe VFS
7.3 yang dipakai, hasil deteksi Makefile dan ketiadaan `BUG()` atau
`WARN()`. Hasil build, audit ABI lokal serta batas uji dicatat di
[status](../STATUS.md#nomount) dan
[panduan NoMount](#nomount-pada-kernel-73).

### Batas

- Dentri persisten 7.3 (`DCACHE_PERSISTENT`, antara lain procfs `self`)
  tidak dimodelkan oleh hijack dentry NoMount. Aturan pada pseudo-fs
  tersebut belum diuji dan bukan target modul X6871.
- Urutan teardown superblock 7.3, jalur `d_splice_alias` direktori dan
  `mmap_prepare` ext4/f2fs perlu diuji saat aturan dipasang di
  perangkat. Penggantian `mmap_prepare` dengan helper generik adalah
  perilaku hulu, bukan selisih 6.18 ke 7.3.

### Pelepasan

Lepas integrasi di fork bila NoMount mendukung 7.3 secara resmi dan dapat dibangun
sebagai LKM GKI tanpa patch `common`, atau bila perubahan pin mengubah
API VFS sehingga port ini tidak lagi sesuai. Sebelum melepas, jalankan
`prepare-full.sh`, build penuh, audit lokal 8/8 dan boot pada perangkat.
