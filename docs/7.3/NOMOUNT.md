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

Fork memuat `fs/nomount/` dan `CONFIG_NOMOUNT=y` sejak `60c3c99a099f`.
Tidak ada perubahan DTB/DTBO, daftar modul, UAPI atau ekspor KMI.
Lihat [bukti boot](validation/history.md#boot-pin-slub) dan [cakupan uji fungsi](STATUS.md#nomount)
sebelum mencoba aturan pada perangkat.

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

Gunakan [pin fork dan modul](BUILD.md#seri-patch-dan-pembaruan-pin)
yang cocok. Jangan menerapkan ulang `nomount.patch`. Ikuti
[uji host NoMount](#uji-host-nomount) dan
[audit paket](BUILD.md#uji-lokal-dengan-satu-build). Untuk menjalankan
unit test NoMount dari root manifest, gunakan perintah berikut.

```bash
python3 -B -m unittest tests.build.test_nomount_73
```

## Memakai di perangkat

1. Pastikan [status kandidat](STATUS.md) mengizinkan pengujian varian
   yang dipilih. Penuhi [syarat firmware 165SP09](firmware/165SP09/README.md#sebelum-memasang)
   dan [syarat uji perangkat](firmware/165SP09/MIGRATION.md#syarat-uji-perangkat).
   Siapkan boot stock untuk pemulihan. Gunakan hanya
   [salinan ekspor 7.3](BUILD.md#ekspor-image-boot) dengan SHA-256 yang cocok.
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
Lihat [catatan pelepasan](../../experiment/7.3/patches/common-7.3/nomount/README.md#pelepasan).

## Uji host NoMount

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](validation/README.md#lingkungan-uji-host).

Gunakan lab `full` dari [pin fork aktif](STATUS.md#fork-common).
Siapkan dari `ws` bila lab belum diselaraskan.
Skrip memeriksa `fs/nomount/`, hook Kconfig/Makefile/defconfig,
prototipe VFS 7.3 dan hasil deteksi Makefile.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/build-kernelsu.sh" --prepare-only
lab=../out-7.3/lab
python3 -B "$profil/tests/check-nomount.py" "$lab"
```

Lanjutkan ke [uji fungsi](#memakai-di-perangkat) setelah verifikasi paket.
