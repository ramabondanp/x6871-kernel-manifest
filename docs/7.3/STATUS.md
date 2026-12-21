<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Status Linux 7.3 LTS

**[Migrasi 165SP09](sp09/README.md) · Boot pin `746297545a17` terverifikasi mencapai `boot_completed`; kandidat terverifikasi pada firmware target belum dinyatakan.**
Hasil uji terdahulu tidak meluluskan seri baru. Periksa
[syarat firmware](sp09/README.md#sebelum-memasang) sebelum pemasangan.

**[VINTF](#vintf-android-16-dan-17) · Boot Android 16 DSU dan Android 17 berhasil. Varian standar belum diuji.**

## Fork common

[Manifest](../../experiment/7.3/local_manifest-7.3.xml) mengunci
[common `746297545a17`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/746297545a17).
Tahap pertama Linux 7.4 berisi 15 commit upstream terpisah di atas
`79b7874e361f`. Untuk mengisolasi regresi, gunakan batas seri berikut.

| Pin akhir | Tambahan | Fokus uji perangkat |
|---|---|---|
| `04973fcfabaf` | 7 MGLRU | Reclaim, refault dan tekanan memori |
| `8a338a95dc92` | 4 swap folio besar | Pemecahan folio saat zram penuh atau kuota swap terbatas |
| `3d371e68b635` | 4 EEVDF | Latensi wakeup, frame saat scroll dan konsumsi daya |

Tahap 2A menambahkan [optimasi SLUB](https://github.com/torvalds/linux/commit/1b87ea06a34b213e45e3e0c4effd5043f15046ed)
di `746297545a17`. Kbuild ARM64 dengan `gki_defconfig` berhasil mengompilasi
`mm/slub.o` dan `lib/maple_tree.o`. Bandingkan latensi `mmap` dan penggunaan
memori slab dengan `3d371e68b635` pada beban yang sama. SIS_UTIL tetap ditunda.

Pada tahap pertama, verifikasi 52 proyek, metadata
ACK, patch-id, penerapan empat patch Single Boot di indeks dan uji host
alokator swap dengan kedua mode reserve lulus. Sebanyak 33 tes manifest
dan Single Boot lulus. Kbuild ARM64 dengan `gki_defconfig` berhasil
mengompilasi `vmscan.o`, `swapfile.o`, `memcontrol.o`, `page_counter.o`,
`shmem.o` dan `fair.o`.

Build penuh pin `746297545a17` (alur reuse, 32 job) selesai dalam 1012 dtk
dengan `M3.refresh` inkremental dari lab `3d371e68b`; audit lokal **8/8**,
CRC dan non-KMI kosong, `stgdiff` identik dengan build sebelumnya.
Boot pada firmware target terverifikasi dari log perangkat (lihat bawah);
ABI resmi AOSP tetap **NOT RUN**.

[Pin modul](../../experiment/7.3/full.lock)
memasangkan [device `912b8ade7cb8`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/912b8ade7cb89c3297c5c367d98a7696337704d4)
dan vendor `25ed5c2709f4`. Perbarui [kedua checkout](BUILD.md#seri-patch-dan-pembaruan-pin)
bersama karena prototipe hook [Rust Binder](../../experiment/7.3/patches/common-7.3/binder/RUST-BINDER.md)
berubah. Riwayat sebelum pemisahan commit `1837d1f25558` tersedia di cabang
`backup/x6871-android18-7.3-pre-binder-ea657791d7f2` pada fork.

### Hasil sebelum tahap pertama Linux 7.4

- **165 tes host** dan verifikasi pin 52 proyek lulus.
- Kompilasi objek ARM64 Rust Binder, Task Turbo, VIP Engine, Hiber dan
  Transsion UX lulus. Sembilan pasangan KCFI cocok. Delapan CRC simbol
  cocok dengan daftar lokal. VIP Engine menghasilkan 29 peringatan
  `missing-prototypes` yang juga muncul pada pin sebelumnya.
- Empat patch Single Boot dapat dipasang dan dilepas di indeks Git.
  Kleaf menghasilkan `-g79b7874e361f-x6871-rama982` pada checkout bersih.
  Seri ROCCET `79b7874` identik isi dan tree dengan pendahulunya
  `fe7273286` (patch-id sama); hanya metadata ACK/UPSTREAM yang dibenahi.
- Simulasi [hook PELT](../../experiment/7.3/patches/common-7.3/pelt/README.md)
  memakai `ea657791d7f2`. Uji host swap dan simulasi pemeriksaan sumber M5
  memakai `da8659d6663e`.
- Build penuh pada pin `fe7273286` selesai (1254 dtk, 32 job, alur reuse
  bawaan): M3/M4/M5 semua rc=0, audit lokal **8/8**, CRC dan non-KMI
  kosong, `stgdiff` identik dengan build pin sebelumnya. `CONFIG_TCP_CONG_ROCCET=y`
  aktif. Boot pada pin baru dan ABI resmi **belum dijalankan**. Hasil boot
  VINTF di bawah berasal dari build sebelumnya.
- Perubahan pin kecil kini menyelaraskan lab secara inkremental
  (`M3.refresh` + build GKI inkremental); reset penuh hanya untuk
  `--clean` atau perubahan konfigurasi/toolchain nyata.

## Uji relink M3

[Relink dari objek M3](BUILD.md#uji-relink-dari-objek-m3) menjadi
alur bawaan Single Boot dengan satu direktori output tanpa ccache. Uji ini memakai `79b7874`. Empat patch dapat dipasang dan
dilepas pada pin tersebut. **180 tes host, 1 kegagalan lama** (cache
compiler `test_cache_separate_trees_header_invalidation`), termasuk uji
cache Clang, pergantian alur dan penolakan bukti M3 yang berubah.

Uji Kbuild ARM64 kecil menggunakan Clang AOSP, loader aktif, KCFI,
modversions, sertifikat sementara dan modul contoh bertanda tangan.
Direktori ekspor dan lingkungan Kleaf disimulasikan. Hitungan berikut
berasal dari perintah Kbuild dengan `V=1`.

| Tahap | CC | AS | RUSTC | LD |
|---|---:|---:|---:|---:|
| Kernel awal | 571 | 34 | 0 | 5 |
| Trigger eksternal | 3 | 0 | 0 | 1 |
| Relink pertama pada salinan baru | 2 | 4 | 0 | 4 |
| Arsip kedua pada salinan yang sama | 1 | 4 | 0 | 4 |

Target CC saat relink hanya `.vmlinux.export.o` dan
`init/version-timestamp.o`. Arsip kedua hanya memerlukan CC untuk
timestamp. Kedua Image memuat arsip masing-masing dan sertifikat yang
sesuai. Dekompresi LZ4 cocok per byte, release serta CRC tetap sama.
Verifikasi PKCS#7 menerima modul contoh asli dan menolak perubahan satu byte.

Build penuh Kleaf (`--reuse-gki`, 32 job) kini sudah diuji pada pin
fork `fe7273286` (tree identik dengan `79b7874`): total 1254 dtk (M3.gki 393 dtk, M3.modules 245 dtk, M4
169 dtk dengan relink `CC=2 AS=4 RUSTC=0 LD=4`, M5 227 dtk), semua rc=0.
Build pin sebelumnya `60c3c99a0` tercatat 1490 dtk dengan hasil sama.
Percobaan pertama gagal di `M4.base` karena `isolate()` menolak
`work/out` kosong dari pipeline; perbaikan ter-commit terpisah.
`.buildinfo` mencatat `build_flow=m3-relink-v1` dan bukti M3 terverifikasi
di M5. Audit lokal **8/8** lulus, CRC/non-KMI kosong, KCFI lulus, dan
`stgdiff` identik dengan build alur lama sebelumnya
(`879bab2df7ce...` pada `report.json`, `short.txt` kosong).
ABI resmi dan build independen M5.6 belum dijalankan. Bukti boot pin
terbaru ada di subbagian berikut. Hasil [NoMount](#nomount) di bawah
tetap berlaku untuk integrasi fork.

### Boot pin `746297545a17` pada firmware target

Log perangkat (`dmesg` 18.746 baris; `logcat` 107.066 baris) dari image
build pin SLUB `746297545a17` terverifikasi berikut. Rentang `dmesg`
mencakup timestamp kernel hingga ~74,9 dtk; `logcat` hingga
`12-21 21:52:51`. Identitas kernel pada log cocok dengan rilis build:

```text
[   10.734628] fsck.f2fs:     to "7.3.5-android18-0-g746297545a17-x6871-rama982-4k"
[   12.943569] [I][1223:1223][zn-daemon64]:Kernel: 7.3.5-android18-0-g746297545a17-x6871-rama982-4k aarch64
```

Boot mencapai `boot_completed` dan VINTF diproses tanpa SIGABRT
`system_server`:

```text
12-21 21:51:49.869   915   915 I hwservicemanager: getDeviceHalManifest: Successfully processed VINTF information
12-21 21:51:49.869   915   915 I hwservicemanager: getFrameworkHalManifest: Successfully processed VINTF information
12-21 21:52:12.325   993  1016 I keystore2: ... wait_for_boot_completed done, triggering GC
12-21 21:52:12.330  2201  2397 D SystemServerTiming: broadcastIntent-0-android.intent.action.LOCKED_BOOT_COMPLETED
```

NoMount built-in aktif dan dinyatakan aman pada boot ini; tidak ada
panic/Oops nyata (0 hasil untuk `Kernel panic`, `Unable to handle kernel
NULL`, `Internal error: Oops`) dan tidak ada SIGABRT:

```text
[   12.882971] nomount: NoMount module boot log started
[   12.886974] nomount: Kernel API ready (post-fs-data)
[   32.907210] nomount: boot completed safely.
```

| Pemeriksaan | Hasil |
|---|---|
| Identitas | Rilis `7.3.5-android18-0-g746297545a17-x6871-rama982-4k` pada `fsck.f2fs` dan daemon; target build 165SP09. |
| Boot | `keystore2 wait_for_boot_completed done`; broadcast `LOCKED_BOOT_COMPLETED` diterima service. |
| VINTF | Manifest framework dan perangkat diproses sukses; 0 SIGABRT pada `system_server`. |
| NoMount | `Kernel API ready (post-fs-data)` dan `boot completed safely`. |
| Fatal | 0 panic/Oops nyata; satu-satunya hit thermal adalah `No trip points found for sensor0@10`. |
| Batas | Rentang log pendek: belum ada bukti suspend/resume, reboot paksa, atau uji fungsi (kamera, konektivitas, MGLRU/EEVDF/SLUB di bawah beban). ABI resmi **NOT RUN**. |

## Satu direktori output

Sebelum migrasi fork, [alur satu direktori](BUILD.md#iterasi-single-boot-kernelsu-73) lulus
**162 tes manifest** dan verifikasi pin 52 proyek. Uji host memakai
repo Git kecil untuk memasang patch dan memperbarui pin modul pada
lab yang sama. Simulasi M3–M5 memeriksa pemakaian ulang, pergantian
basis, build terputus, audit gagal, checksum paket, integritas STG,
penguncian dan penolakan direktori asing.

Build kernel penuh dengan alur baru (pin fork `60c3c99a0` + NoMount)
lulus dan diaudit **8/8 lokal**; boot dan ABI resmi belum dijalankan.
Pengukuran durasi lama di bawah berasal dari alur sebelumnya pada basis
AOSP `01edf3f5566f`. NoMount kini terintegrasi di fork (commit
`60c3c99a0`), bukan lagi hanya impor seri historis.

## NoMount

[NoMount](NOMOUNT.md) dibangun built-in melalui commit fork
`60c3c99a099f` ("fs: add NoMount as built-in VFS redirection subsystem")
dari `maxsteeel/nomount` commit `cd1cc93` (protokol kernel 24); patch
yang sama dipertahankan di
[patch common](../../experiment/7.3/patches/common-7.3/nomount/nomount.patch)
sebagai acuan impor. `CONFIG_NOMOUNT=y` aktif pada GKI dan M4; tidak ada
modul baru, perubahan DTB/DTBO, daftar muat, UAPI atau ekspor KMI.

Build berikut adalah build penuh pertama pada pin fork `60c3c99a0`
dengan alur satu direktori `out-7.3` (M3 890+971 dtk, M4 1218 dtk, M5
248 dtk, total 3509 dtk pada 4 job, Zstd 19). Cache M4 kosong
(`cache-check` 0 dtk, 524 modul dibangun ulang). Build independen M5.6
belum diulang.

| Pemeriksaan | Hasil |
|---|---|
| Persiapan | `prepare-full.sh` (mode `--prepare-only`) memverifikasi pin 52 proyek dan menyalin fork `60c3c99a0` + modul `full.lock` ke lab baru; `check-nomount.py` PASS pada lab. |
| Build `full` | Release `7.3.5-android18-0-g60c3c99a099f-x6871-rama982-4k`; device `912b8ade7cb8`, vendor `25ed5c2709f4`, common `60c3c99a0`; `.buildinfo` mencatat `kernel_dirty_files=0` dan `vendor_dirty_files=0`. 453 objek OOT (426 nama unik), 503 modul terstaging, staging `first 166 / recovery 215 / batch 317 / late 17`. |
| Audit lokal | **8/8 lokal** lulus (semua cek `true` di `report.json`, `crc` dan `non_kmi` kosong); struktur privat dan header lulus; KCFI 89 pasangan 0 mismatch; `official=NOT RUN`. Audit pertama pada direktori ini tidak mempunyai `previous.stg`, sehingga `stgdiff` terhadap build sebelumnya belum tersedia. |
| Paket | `SHA256SUMS` lulus untuk seluruh isi paket M4; `TARGET-FIRMWARE.txt` target 165SP09; `verify.txt`/`verify-kernelsu.txt` lulus. |
| Batas | Boot dan fungsi perangkat, suspend/resume, aturan pada pseudo-fs (`DCACHE_PERSISTENT`), teardown superblock, `mmap_prepare` ext4/f2fs dan pemulihan reboot belum diuji. ABI resmi dan build independen M5.6 belum dijalankan. Peringatan kompilasi vendor lama (`missing-prototypes`, format) tetap ada dan bukan kegagalan build. |

Build ID `879bab2df7ce44678d8cc411dee6ce9399a7f3ab092641c4c531838b`. Kedua
salinan ekspor berukuran 64 MiB dengan `packed_utc=20261221-1018`. Jangan
flash keluaran mentah M4; gunakan salinan ekspor setelah membaca
[batas uji](NOMOUNT.md#batas-dan-risiko).

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-x6871-rama982-7.3.5-20261221-1018.img` | 67.108.864 | `a4c02be74879af5ea335a40f21e5c6e1` | `696def55b5409f2c6248bf42846222464ec282755a52f2137e3e20e85ecf28e3` |
| `boot-x6871-rama982-7.3.5-20261221-1018-ksu.img` | 67.108.864 | `247d8192da7dd6665a8e2796b14aa336` | `207e304002cc52a627f57f3997538b7f663831abc84c901088c367d94a4b86f3` |
| `Image` | 70.455.808 | `d5d203fdb430b3736c4d414613325174` | `e059e109ecabc955de33418dd28477d822b630987594b38fed4e3dda65f2eba0` |
| `Image.lz4` | 46.695.703 | `0328357e0e22c9b197da483b1b1473f0` | `2c7b5a76194979136d639d15ea4572b359d5123349a28ead64e5f536be6758ce` |

## Build di server sementara

[Profil 2–4 core dan RAM 8 GB](BUILD.md#server-sementara) diuji pada
basis AOSP `01edf3f5566f` dengan seri integrasi lama. Seluruh 157 tes
manifest lulus. Checkout 52 proyek cocok dengan pin. Perubahan hanya menyentuh alur build di manifest.

| Pemeriksaan | Hasil |
|---|---|
| Batas sumber daya | Simulasi CPU, RAM, cgroup v1 dan v2 serta argumen Kleaf lulus. Bazel berhasil menganalisis kedua target GKI dengan satu job Bazel, dua job Kbuild dan heap 1536 MiB. |
| [Paralelisme M3](BUILD.md#paralelisme-m3) | Simulasi Kbuild bertingkat menguji batas job bersama, urutan tahap, kegagalan dan pemakaian kembali lab lama. |
| Snapshot | Ekspor dan pemulihan lokal dengan Repo lulus pada tiga proyek. Uji paket rusak menghentikan pemulihan. Pemulihan seluruh 52 proyek belum diuji. |
| Cache compiler | Pada uji Kbuild arm64 terbatas, tujuh dari tujuh kompilasi yang dapat disimpan memakai cache pada pengulangan dengan direktori output berbeda. Setelah informasi debug dilepas, `lib/string.o` dan `lib/hexdump.o` identik dengan kontrol tanpa cache. Uji terpisah dengan dua tree mengompilasi ulang saat header berubah. |
| Build penuh | Simulasi 4 CPU dan RAM 8 GiB (`memory.max=8 GiB`, swap nonaktif) lulus dalam 6119 detik dengan `--auto`: Kbuild 4 job, Bazel 2 job, heap JVM 2048 MiB, Zstd 19. Puncak memori 8 GiB tanpa OOM (`memory.events max=5906`, `oom=0`). |
| Audit artefak | Audit lokal **8/8 lokal** lulus; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. `stgdiff` terhadap build sebelumnya identik. ABI resmi **NOT RUN**. |
| Paket | `SHA256SUMS` lulus; `.buildinfo` mencatat `packed_utc=20261220-1727`, `kernel_dirty_files=0`, dan `vendor_dirty_files=0`. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-x6871-rama982-7.3.5-20261220-1727.img` | 67.108.864 | `9c0ecfe5ab1a6eb56f91cdbd84622269` | `7133bcfbf989e7746f4dcc89d57985543b76f058f6bc2fab904757e927d84d78` |
| `boot-x6871-rama982-7.3.5-20261220-1727-ksu.img` | 67.108.864 | `df39dec7eafe74de3f5615741ee486c6` | `611e24288509ef451e6caed8b9b2aab1d4fe22a5391944e545da47378da7add1` |
| `Image.lz4` | 46.667.003 | — | `c55817e3b6d24b7b06ebab082ece73bf540c6ab094bdb0fd9d5d54003f2238aa` |

Build penuh pada batas 4 CPU dan 8 GiB sudah diukur dengan durasi, puncak
RAM dan audit lokal. Persentase hit M3 ke M4 dengan `--ccache` belum
diukur; opsi ini masih eksperimental dan nonaktif secara default. ABI
resmi AOSP dan boot perangkat belum dijalankan.

## VINTF Android 16 dan 17

[Bootloop saat verifikasi VINTF](TRACKER.md#bootloop-vintf-android-16)
pada rilis `7.3.5-android18-0-g01edf3f5566f-x6871-rama982-4k`.
Setelah patch `e6ea571`, kedua sistem mencapai `sys.boot_completed=1`
pada slot `_a`. **Uji ini tidak meluluskan target 165SP09.**

- Android 16 DSU (SDK 36) memproses matriks VINTF dan menerima
  `BOOT_COMPLETED`. PID `system_server` tetap 1782 sampai permintaan
  kembali ke sistem normal. Tidak ada SIGABRT VINTF. Proses `adbd`
  sempat abort saat mengatur konteks SELinux, lalu aktif lagi dengan
  PID 1555. Penyebab kegagalan awal ADB belum diperiksa.
- Android 17 (SDK 37) kembali ke sistem normal dengan PID
  `system_server` 2187. Parameter kompatibilitas aktif. SHA-256
  `boot_a` cocok dengan salinan KernelSU di bawah. Hash partisi
  diperiksa setelah kembali dari DSU.
- `check-preinstall.py --device` menolak ID build
  `X6765-17.0.0.103(IN001PF001AZ)`. Properti perangkat menyebut
  `Infinix-X6871`. Incremental pada `/vendor/build.prop` adalah
  `301550100`, berbeda dari target `301650065`.

Bukti Android 16 DSU dan permintaan reboot dari notifikasi DSU

```text
12-20 22:14:56.858  1782  1930 I system_server: getDeviceCompatibilityMatrix: Successfully processed VINTF information
12-20 22:15:13.024  2788  2788 I extservices: AdServices files cleanup receiver received BOOT_COMPLETED broadcast for user 0
12-20 22:15:38.878  3369  3369 D DynamicSystemInstallationService: onStartCommand(): action=com.android.dynsystem.ACTION_REBOOT_TO_NORMAL
```

Bukti kernel saat boot Android 17

```text
[   27.603498] single_boot: VINTF compat release 7.3.5+android18-0-g01edf3f5566f-x6871-rama982-4k
```

| Pemeriksaan | Hasil |
|---|---|
| Sebelum patch | 14 SIGABRT pada `system_server` dengan target SDK 36 pada pustaka framework. Fingerprint menyebut Android 17. Pada boot pembanding, ADB melaporkan SDK sistem 37, rilis kernel sama dan `sys.boot_completed=1`. Hash kedua image tidak diketahui. |
| Parser | `libkver` Android 16 di `132cba8d2b27` membaca GKI 18 dari rilis asli dan menolak format dengan pemisah `+`. Jalur numerik dari `libvintf` di `2ef218d3586b` menghasilkan `7.3.5` pada simulasi host. |
| [Uji host](BUILD.md#uji-host-vintf) | GCC dan Clang lulus 32 kombinasi sakelar, UID, proses, thread dan rilis pada fungsi M4. Seluruh 149 tes manifest lulus. |
| Basis | [Build tabel swap](#tabel-swap) lulus 8/8. Hanya `kernel/sys.c` berubah di M4. Pin, seri M3, kunci dan konfigurasi tetap sama kecuali jalur initramfs. Dari 503 modul, hanya `single_boot_dlkm.ko` berbeda. Salinan pembanding identik setelah menghapus informasi debug dan Build ID. |
| Audit | **8/8 lokal**, `stgdiff` identik, CRC cocok, 90 tanda tangan GKI valid. Struktur privat dan header lulus. KCFI memeriksa 90 pasangan tanpa mismatch, dua nama tidak berpasangan. UAPI arm64 cocok dengan 6.18 untuk 119 perintah, 124 layout dan flag Binder. Uji host inisialisasi, penundaan Binder dan pemuatan firmware lulus. |
| Batas uji | [Satu build untuk uji lokal](BUILD.md#uji-lokal-dengan-satu-build). Build independen dihentikan saat link modul dan tidak dipakai. ABI resmi AOSP **NOT RUN**. Uji fungsi, stabilitas dan pembanding dengan mode dimatikan belum dijalankan. |

Build ID `422939385fd8081e250c9c0ccee1ba7e3c9b0802`. Kedua salinan
ekspor berukuran 64 MiB. Pastikan [firmware slot aktif](sp09/README.md#sebelum-memasang)
sebelum uji. Jangan flash keluaran mentah M4.

| Salinan ekspor | Status | MD5 | SHA-256 |
|---|---|---|---|
| `boot-x6871-rama982-7.3.5-20261220-1456.img` | Standar siap uji lokal | `631a141abf495097f8f005af731d14ce` | `b25e208ce1696a09e6768139c24699a982b54df5c8a3f82a963f48997879b72d` |
| `boot-x6871-rama982-7.3.5-20261220-1456-ksu.img` | KernelSU boot Android 16 DSU dan 17 di luar target | `998c325d87386310c46ab0fb39657c62` | `9ffdaa8ef8eb40db2f19598ccd3f63dac80f2e799408c28668a565356efb7077` |

## Tindak lanjut SP09 sebelum integrasi

- Device `e30c459ff84e` membatalkan registrasi parsial dan melepas listener
  Transsion. `f69b639eff8f` menyiapkan work baterai lebih awal dan membatalkannya
  setelah notifier dilepas. Uji host mencakup delapan kegagalan alokasi,
  dua pemilik, registrasi ulang dan notifikasi terakhir saat cleanup.
- Device `bae3439a6374` menangani error pointer CMDQ di enam jalur kontrol
  display dan memulihkan daya sementara AOD ketika alokasi gagal.
  `dfe6b0d55dd4` menambahkan tahap trace MML sebelum lock commit.
  Perilaku timeout, ESD dan Iris PQ tetap sama.
- Pemeriksaan pra-instalasi mencocokkan ID build lengkap. Uji negatif
  mencakup awalan versi dan model yang berbeda dalam ID build.
- Sebanyak 146 tes unit lulus. Uji host GCC dan Clang lulus untuk TCPC, kamera, DRM PM, panel,
  fence dan JPEG. Pemeriksaan jalur galat CMDQ dan urutan trace bersifat
  statis. Build dan audit ABI lokal sudah dijalankan pada pin ini; boot
  dan fungsi perangkat belum diuji. Hasil audit dan checksum di bawah
  berlaku per pin masing-masing.

## Build TCPC dan trace MML SP09.8

| Pemeriksaan | Hasil |
|---|---|
| Build `full` | Build inkremental lulus dengan release `7.3.5-android18-0-g01edf3f5566f-rama982-4k`, device `dfe6b0d55dd4`, vendor `25ed5c2709f4`. |
| Audit lokal | **8/8 lokal** lulus; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Paket | `SHA256SUMS` lulus untuk kedua varian Single Boot target 165SP09; `.buildinfo` mencatat `kernel_dirty_files=0` dan `vendor_dirty_files=0`. |
| Batas | Boot, uji perangkat dan ABI resmi 8/8 belum dijalankan. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-single-7.3-experimental-rama982.img` | 67.108.864 | `7b87b411f82d5360191d19b256f99fb3` | `2dffe2f42e2a377c0ebae486aa85aaa6e671096e0d89f595f5e76d3c952ca4f4` |
| `boot-single-7.3-experimental-rama982-kernelsu.img` | 67.108.864 | `38d9dfc4a86df0873e7d676d17dcf473` | `677862e783323f29e620b9628a9d48f1b4a6acae763620a285886d3f69179e1c` |
| `Image.lz4` | 46.652.056 | — | `822dda2a0a09042a5f52f9554aadcaf0fe9eff2b754ee5d578d608b2de9d3ac0` |

## Target 165SP09 dan paket

Target firmware dicatat di
[`firmware.env`](../../experiment/7.3/firmware.env). `.buildinfo` kedua varian
Single Boot memuat `device`, `product`, `model`, `firmware_target=165SP09`,
`firmware_build`, `firmware_op`, dan `firmware_incremental`; paket juga
memuat `TARGET-FIRMWARE.txt`. Verifier paket menolak metadata target hilang,
perangkat salah, dan target berbeda.

| Pemeriksaan | Hasil |
|---|---|
| Pemeriksaan paket | Unit test lulus untuk metadata lengkap, kedua varian, field target hilang, perangkat/model salah, target SP20 atau OP lain, catatan distribusi hilang, dan profil tidak konsisten. |
| [Pemeriksaan pra-instalasi](sp09/README.md#pemeriksaan-pra-instalasi) | Bukti dump SP09 lolos; dump SP20 ditolak. Unit test mencakup SP09 cocok, SP20, versi kosong, model salah, kode OP belum diverifikasi, partisi campuran, slot tidak cocok, mode `--device` baca-saja, dan kegagalan adb. Build tidak memanggil pemeriksaan ini. |
| Audit acuan uji host | Tabel, hash, offset dan relokasi SP09 di [audit acuan](sp09/SOURCES.md#audit-acuan-uji-host) cocok untuk `check-display.py` dan `display.c`. Harness `tcpc-camera.c` memakai ID dan 56 nilai tabel timer SP09; perbedaan perilaku port dan stock dicatat. |
| Batas | Pemeriksaan perangkat aktual dan boot pada 165SP09 belum dijalankan. Verifikasi paket dan pra-instalasi tidak membuktikan firmware ponsel; pemasangan manual lewat fastboot tidak menjalankan pemeriksaan host. |

## Kontrol SP09.2

Kontrol dibangun di lab, work dan audit baru dengan pin device
`e2fb7da0b724`, vendor `25ed5c2709f4`, common `01edf3f5566f`, target
165SP09 dan seri patch yang sama. Tidak ada perubahan perilaku driver
pada kontrol ini.

| Pemeriksaan | Hasil |
|---|---|
| Build `full` | Release `7.3.5-android18-0-g01edf3f5566f-rama982-4k`, 453 objek OOT AArch64 (426 nama unik daftar X6871), 503 modul dalam urutan muat: 165 awal + trigger, 215 recovery, 317 batch dan 17 pasca-vendor. |
| Audit lokal | **8/8 lokal** lulus. Struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Uji host | `check-init`, `check-defer`, `check-firmware`, `check-display` (GCC/Clang), `check-tcpc-camera` (GCC/Clang), `check-fence` dan `check-scheduler` lulus. |
| Paket | `.buildinfo` mencatat target 165SP09, `TARGET-FIRMWARE.txt` ada dan `sha256sum -c SHA256SUMS` lulus. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-single-7.3-experimental-rama982.img` | 67.108.864 | `83c9313191a11af68daa6a00fe227c53` | `2e9fb244a11208fb7dd3c4d4b7cc5747d5bbb1a85b2aea4324392f65ee79ea1b` |
| `boot-single-7.3-experimental-rama982-kernelsu.img` | 67.108.864 | `437fc6f59475d8911e10688cbf7aff01` | `47c7ff7fb0101b91e6b5dd1fb8362453ed99b799dbfd9d66aab632867caafda9` |
| `Image` | 70.324.736 | — | `416ca38d2e4b509ef86e1f29be59b4aa3c97cf4d28690efad6eff52159911899` |
| `Image.lz4` | 46.656.397 | — | `2660b4ebcdae3fcf32ace02032bacbcf24732b071acb97ca1b418a786a6cb822` |

Boot pada 165SP09, audit statis pasca-boot dan kandidat perangkat belum
dijalankan. Image kontrol tetap terisolasi untuk pemeriksaan lokal; jangan
flash atau merilisnya sebagai kandidat terverifikasi.

## TCPC dan pengisian SP09.3

Device `0dbc39ad6060` mempertahankan `explicit_contract` setelah
Source_Capabilities baru, membersihkan work, notifier baterai, thread,
workqueue dan wakeup TCPC sebelum `device_unregister`, serta melepas semua
port yang telah diakuisisi `rt_pd_manager_remove_helper`.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | **8/8 lokal** lulus untuk pin ini; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Uji host TCPC | `check-tcpc-lifecycle.py` lulus untuk GCC dan Clang: kontrak PD, cleanup idempoten, dan pelepasan parsial `rt_pd_manager`. `check-tcpc-camera.py` lulus untuk GCC dan Clang dengan tabel timer SP09. |
| DT dan PE5 | Verifikasi statis DT gabungan SP09 dan source: `dpm-caps` aktif, source PDO 5 V 0,5/2 A, policy `0x21`, tanpa flag FOD/DP lama; PE5 membaca 425/1200/45 dan sembilan baris FFC menghasilkan 425 mA pada rasio 2:1. Tidak ada perubahan DT atau source pengisian. |
| Batas | Yang belum diport tercatat di [tracker](TRACKER.md#tcpc-dan-pengisian-165sp09). Uji perangkat USB data, PD, OTG, cabut-pasang dan suspend/resume belum dijalankan. |

## Penantian daya DRM SP09.4

Device `e0b0dd249788` membatasi penantian `kernel_pm` tiga jalur DRM ke
10 detik, membatalkan commit sebelum akses register saat domain masih
suspend, melacak wakelock per CRTC, dan menggagalkan submit MML sebelum
alokasi. `drm_atomic_helper_unprepare_planes` masuk daftar izin lokal
lewat commit terpisah.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | Pemeriksaan lokal diulang pada pin ini dengan daftar izin baru dan lulus **8/8 lokal**; struktur privat, header, dan KCFI lulus. ABI resmi **NOT RUN**. |
| Uji host DRM | `check-drm-pm.py` lulus untuk GCC dan Clang: resume normal, terlambat, timeout, sinyal dan shutdown. `check-fence.py` lulus 12.288 frame dengan callback ganda, FIFO dan guard fence. |
| MML dan papan | Alias `mml_color0`/`mml_tdshp0`, jalur error CMDQ, dan kepemilikan hasil MML cocok dengan stock SP09. Panel `144hz_x6871` dan Goodix GT9916 dipertahankan; ukuran `ext_params` port berbeda dari stock dan tidak dicampur. |
| Batas | Penantian flush MML tanpa batas, jalur AOD di luar tiga fungsi, dan `poll_power_cnt` negatif tetap seperti stock/port. Uji perangkat dan pengukuran hang/glitch belum dijalankan. |

## JPEG, kamera dan flash SP09.5

Device `9ed2ae2f2889` memisahkan teardown core hybrid dan pelepasan
resource non-devm untuk JPEG, hanya melepas notifier/proc/IRQ yang
terdaftar, serta membersihkan probe gagal lewat satu jalur. Resource devm
tetap dikelola device core dan model IRQ probe-owned dipertahankan.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | **8/8 lokal** lulus untuk pin ini; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Uji host JPEG | `check-jpeg.py` lulus pada GCC dan Clang: probe gagal pada setiap tahap, shutdown saat core aktif, remove berulang, urutan teardown dan pelepasan resource, serta objek devm tidak dilepas. |
| Kamera, flash, CCU | DT `camera0` dan register suhu `0x013a` cocok dengan source; indeks flash SGM37864 SP09 cocok dengan DT setelah konversi; jalur CCU aman memakai `lib3a.ccu_dummy` dan SMC. Tidak ada perubahan source/DT. |
| Batas | Remove saat decode aktif, shutdown dan probe ulang di perangkat belum diuji. Referensi device larb masih disimpan seperti source lama. |

## GPU, thermal, dan scheduler SP09.6

Audit statis stock SP09 pada pin ini tidak menemukan patch source minimum
yang terbukti diperlukan:

| Pemeriksaan | Hasil |
|---|---|
| Mali dan memtrack | `kbase_mmu_sync_pgd_cpu` ada di source; migrasi halaman dimatikan untuk kernel ≥6.18; CSF port lebih baru. `mtk_heap_debug` port memuat kprobe dan penanda EGL untuk memtrack. |
| Thermal | Empat profil `GameThermalEngineTypeList.xml` SP09 memakai jendela PCB 10 s, sampel 3 s dan callback 6 s; `thermal_policy_20/21` ada di firmware. Tidak ada perubahan zona atau batas proteksi di kernel. |
| Scheduler dan DVFS | `cpufreq_sugov_ext` memanggil `pd_util2freq` seperti SP09; integrasi D9 dipertahankan. `check-scheduler.sh` lulus untuk simbol scheduler, EAS+, CPUFreq dan layout `rq`. |
| Batas | Uji perangkat untuk GPU/firmware `mali_csffw.bin` SP09, `ged`/fault, TYPE thermal aktif, suhu PCB/frame/clock, memtrack dan kprobe belum dijalankan. |

## Boot, penyimpanan, dan konektivitas SP09.7

| Pemeriksaan | Hasil |
|---|---|
| Daftar muat | 503 modul di staging profil `full`; `modules.dep`, closure `modules.load`/recovery/batch/post-vendor dan `verify-single-boot.py` lulus. Tidak ada penyedia RPMB, UFS, blocktag, cqhci atau `mtk-mmc` yang hilang. |
| Selisih modul stock | Modul stock tanpa padanan port tercatat di [tracker](TRACKER.md#audit-modul-sp0967): fork storage 6.12, telemetri proprietary Transsion, wrapper `fpsgo`/`game`/`task_turbo_v`, `exynos-hvm`, panel X6861/CL8/CL9 dan modul GKI lama. Modul padanan port memakai common 7.3 dan daftar GKI 7.3. |
| UFS | DT memakai `mediatek,mt8183-ufshci`, `disable-mcq`, `rtff-mtcmos`; PM QoS dan quirk `THGJFJT1E45BATP` tersedia di common 7.3. Fork storage stock tidak dimasukkan. |
| Firmware SOC7 | DT memilih `flavor-bin = "b"` sehingga varian Wi-Fi/Bluetooth/MCU `1b_1` dipakai. Firmware lengkap 165SP09 tetap wajib. |
| Batas | Model UFS aktual, transfer Wi-Fi/Bluetooth/GPS, panggilan/IMS dan konsumen modul GKI baru belum diuji perangkat. `exynos-hvm` dan panel X6861/CL8/CL9 sengaja dilewati. |

## Present fence DRM v1

Lihat [temuan pada jalur CMDQ](TRACKER.md#present-fence-drm-v1) dan
[panduan simulasi serta rekaman](BUILD.md#uji-present-fence-drm-v1).
Device `ea9ac25ddfd1` mempertahankan prioritas worker dan urutan pelepasan fence.

| Pemeriksaan | Hasil |
|---|---|
| Antrean host | GCC dan Clang lulus. Enam thread produsen mengirim 24.576 callback untuk 12.288 frame pada tiga CRTC simulasi. Setiap frame menghasilkan satu entri dan satu permintaan wakeup. Urutan FIFO, indeks tidak valid dan kegagalan alokasi diuji. |
| Sanitizer | 50 putaran GCC dengan ASan dan UBSan lulus. Pengunci host memakai pthread. IRQ, waitqueue kernel dan waktu penyelesaian hardware tidak disimulasikan. |
| Integrasi | Lab baru memverifikasi 52 proyek, kedua pin modul dan pemasangan, pelepasan serta pemasangan ulang 16 patch common. Uji panel dan antrean lulus di lab. Pemeriksaan struktur privat, header dan 127 tes manifest lulus. |
| Perfetto | Konfigurasi 15 detik lolos parser protobuf. Trace Processor membaca field event sintetis melalui SQL panduan. |
| Batas | Belum ada build kernel atau modul, audit artefak, KCFI, ABI lokal 8/8, ABI resmi, boot atau rekaman perangkat setelah perubahan. Dampak pada jank dan transisi daya belum terukur. |

## Transsion UX

Hasil berikut memakai device `d611e334f727`.

Profil `full` memuat `trans_sched.ko` setelah `scheduler.ko`.
Lihat [cakupan port](TRACKER.md#transsion-ux) dan
[cara mengulang simulasi](BUILD.md#simulasi-transsion-ux).

| Pemeriksaan | Hasil |
|---|---|
| Kebijakan UX | GCC dan Clang masing-masing cocok dalam 8.582 perbandingan per firmware dengan blok ARM64 stock 165SP09 dan 155SP20. Termasuk perubahan penanda, batas UID dan pemilihan tag penerima. |
| Driver di host | ASan dan UBSan lulus untuk 10 ioctl, VIP, proxy, pemakaian ulang PID dan 65 permintaan `SET_TARGET` yang sebelumnya gagal pada 23 TID. Simulasi mengulang urutan permintaan gagal dengan TID pengganti, tanpa meniru seluruh sesi HAL. |
| Binder di host | Callback diuji langsung untuk pengiriman, penerimaan, pelepasan, tag eksplisit, anggaran CPU, kegagalan alokasi dan transaksi lama setelah perubahan mode. RCU disimulasikan secara sinkron. |
| Objek ARM64 terpisah | Rust Binder, `ux.o`, `sched_main.o` dan `vip.o` dikompilasi di lab tanpa peringatan baru. ID KCFI pemanggil dan callback satu arah cocok (`0xe65b3a35`). CRC tracepoint lokal `0x57962c48`. |
| Integrasi sumber | `prepare-full.sh` memverifikasi pin 52 proyek, menerapkan dan melepas 16 patch pada salinan bersih. Kelima berkas Binder cocok dengan sumber objek lab. Pemeriksaan struktur privat, header dan 127 tes manifest lulus. |
| Batas uji | Build penuh, audit statis modul hasil link, STG, ABI lokal 8/8, ABI resmi, boot dan uji HAL di perangkat belum dijalankan. Konkurensi, latensi, daya dan suhu belum diukur. |

## MT6375 dan suhu kamera

Pengujian berikut memakai device `dba60751dcc4` dan vendor `25ed5c2709f4`.

| Pemeriksaan | Hasil |
|---|---|
| [MT6375](TRACKER.md#penolakan-suspend-oleh-mt6375) | Pada simulasi alarm langsung kedaluwarsa, fungsi lama melewatkan event dan menyisakan penghitung 1 dengan hasil suspend −16. Fungsi baru menangani 1.000 event PE_IDLE dan mengembalikan penghitung ke nol. Event dan transaksi aktif tetap menahan suspend. |
| [Suhu kamera](TRACKER.md#suhu-kamera-utama) | Konversi 256 kode sesuai SP20. Uji mencakup kamera nonaktif, bus SCP, kunci sibuk, transfer pendek, kegagalan I²C serta kedua varian runtime PM. |
| [Uji host](BUILD.md#uji-host-mt6375-dan-suhu-kamera) | Lulus dengan GCC, Clang, ASan dan UBSan. Uji menyimulasikan alarm, perangkat dan konkurensi. |
| Integrasi sumber | Lab baru lulus persiapan 52 proyek, pemasangan dan pelepasan seri common, pemeriksaan struktur privat dan header, uji panel serta model swap. |
| Batas uji | Belum ada build kernel atau modul, pemeriksaan KCFI, ABI lokal 8/8, ABI resmi, boot atau uji perangkat pada pin ini. Dampak pada suspend dan data suhu fisik belum terukur. |

## Tabel swap

[Perubahan pada allocator](TRACKER.md#alokasi-tabel-swap) memakai pin
common `01edf3f5566f` dengan seri baru. [Alur build](BUILD.md#uji-host-tabel-swap)
mengganti lab dan work jika seri lama masih digunakan.

| Pemeriksaan | Hasil |
|---|---|
| Persiapan | `prepare-full.sh` memverifikasi 52 proyek dan kedua pin modul, memasang, melepas dan memasang ulang seri di lab baru. |
| Kompilasi | Kbuild mengompilasi `mm/swapfile.o` ARM64 dengan konfigurasi X6871, halaman 4 KiB, THP swap dan memcg aktif. |
| Model host | GCC, Clang serta GCC dengan ASan dan UBSan lulus dengan dan tanpa cadangan. Saat alokasi biasa gagal pada reclaim, cadangan memenuhi permintaan tanpa retry. Uji juga mencakup pool kosong, kegagalan inisialisasi, pelepasan melalui callback RCU dan konflik kepemilikan cluster. |
| Build dan audit | Build penuh profil `full` di lab dan work baru lulus dengan release `7.3.5-android18-0-g01edf3f5566f-x6871-rama982-4k`, device `dfe6b0d55dd4`, vendor `25ed5c2709f4`. Audit lokal **8/8 lokal** lulus; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| ABI lama | `stgdiff` terhadap `candidate.stg` build sebelum perubahan akhiran rilis identik; tidak ada perubahan graph tipe atau simbol. |
| Paket | `SHA256SUMS` lulus untuk kedua varian Single Boot target 165SP09; `.buildinfo` mencatat `kernel_dirty_files=0` dan `vendor_dirty_files=0`. |
| Batas uji | Alokasi, pool, penguncian dan RCU disimulasikan. Uji perangkat, ABI resmi 8/8, boot, frekuensi kegagalan dan latensi reclaim belum diuji untuk seri ini. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-single-7.3-experimental-rama982.img` | 67.108.864 | `e81a3000c4cfa6e879159c252eed75b4` | `60602e1d250410be14979a3d31a9058c55004897d98bccea1a9a7ce4d3a5377b` |
| `boot-single-7.3-experimental-rama982-kernelsu.img` | 67.108.864 | `bb941fa9e7216c7548b8836aa2b2f356` | `8a6097ec80f1a292057d9c5a1bd88056244d9289d6a09fb404eb8748d055ae2d` |
| `Image.lz4` | 46.659.416 | — | `2641d4adcb3d2506abf1a347a03537bb35038794242de2372c608e3378d9e0db` |

## Panel RM69220

Device `e2fb7da0b724` memulihkan kecerahan setelah inisialisasi penuh.
Lihat [urutan perintah dan risiko kilatan](TRACKER.md#garis-dan-gambar-bergerak).

- Emulasi ARM64 modul panel 165SP09 dengan Unicorn mengonfirmasi
  perilaku `0x51` pada 256 urutan di empat mode layar.
- Simulasi terpisah dengan GCC, Clang serta GCC dengan ASan dan UBSan
  lulus untuk 40.984 kasus per konfigurasi. Cakupannya 5.120 level
  normal dan tiga kode AOD pada empat mode, dengan dan tanpa galat
  inisialisasi. Pemeriksaan struktur privat, header dan 127 tes
  manifest lulus.
- Belum ada build kernel atau modul, audit KCFI dan ABI, boot atau
  pengukuran di perangkat untuk pin ini. Simulasi tidak mengukur
  keluaran Iris, kilatan saat bangun atau glitch saat pengisian daya.

### Mode awal dan dimming

Device `f6ac8a4c6c9f` menyediakan nama panel dan kontrol dimming untuk
Android serta memilih mode saat inisialisasi. Lihat [bukti dan batas
perubahan](TRACKER.md#garis-dan-gambar-bergerak). Gejala saat pengisian
dan warna hijau saat redup belum terverifikasi pada revisi ini.

| Pemeriksaan | Hasil pada `f6ac8a4c6c9f` |
|---|---|
| [Simulasi panel](BUILD.md#uji-host-panel-rm69220) | GCC, Clang, ASan dan UBSan lulus. Uji mencakup 5.120 level, AOD, FOD, urutan bangun, sysfs, notifikasi dan pemilihan mode awal. Hash 126 entri dan 504 pasangan alpha cocok dengan SP09. |
| Permintaan saat pengiriman | Simulasi menyisipkan permintaan baru saat mengirim perintah dimming. Permintaan tetap tersedia pada pembaruan berikutnya. Uji ini tidak menjalankan dua thread kernel. |
| Regresi | 124 tes manifest serta pemeriksaan struktur privat dan header lulus. |
| Batas uji | Belum ada build kernel atau modul, audit KCFI dan ABI, boot atau pengukuran pada perangkat untuk pin ini. |

### Riwayat AOD

Device `aae55a8d79be` memulihkan [kecerahan khusus AOD](TRACKER.md#aod-terlalu-redup).
Uji host GCC, Clang, ASan dan UBSan lulus untuk format sysfs SP20
`lcm_doze_backlight:3;5;7;27;`, kegagalan pendaftaran dan pemilihan
callback. Pada simulasi bangun lebih awal, CRTC sudah keluar doze
sementara DSI masih dalam doze. Urutan aktual dan kecerahan fisik belum
diukur pada perangkat.

Perbaikan sebelumnya masuk pada device `381cd3a9ec01`. Perubahan sejak
`f98ab99b6b96` memulihkan pengiriman kecerahan lewat jalur LED saat
doze. Urutan daya, RDIS, pengaturan Iris dan kurva kecerahan tetap.

Pengujian callback di host mereproduksi [regresi AOD dan saat bangun](TRACKER.md#aod-gelap-dan-layar-sulit-dibangunkan).
Tabel menunjukkan kode DCS `0x51` untuk input AOD 12 dan input bangun 1062.

| Revisi device | AOD | Bangun sebelum keluar doze | Bangun setelah keluar doze |
|---|---:|---:|---:|
| `e81d080fd843`, `d55340632481`, `27404ca58ddd` | 10 | 911 | 911 |
| `179af7855857`, `f98ab99b6b96` | Tidak dikirim | Tidak dikirim | 862 |
| `381cd3a9ec01` | 13 | 862 | 862 |
| `aae55a8d79be` | 62 | 862 | 862 |

| Pemeriksaan | Hasil pada revisi panel `aae55a8d79be` |
|---|---|
| Persiapan | `prepare-full.sh` lulus di lab baru. Pin 52 proyek cocok, commit dan tree modul sesuai, seri common dapat dipasang dan dilepas. |
| [Uji panel di host](BUILD.md#uji-host-panel-rm69220) | Lulus untuk kedua urutan saat bangun, termasuk bangun setelah FOD, 5.120 input kecerahan dan alpha FOD, ambang AOD, peredupan, simulasi regulator dan RDIS. Hash 126 entri inisialisasi serta 504 pasangan alpha cocok dengan SP20. Urutan DSI dan Iris diperiksa di sumber. |
| [Paralelisme M3](BUILD.md#paralelisme-m3) | Uji host dengan simulasi Kbuild mencakup pembagian job, urutan tahap, kegagalan, audit terpisah dan kompatibilitas lab sebelumnya. Durasi build kernel belum diukur. |
| Regresi | Seluruh 124 tes manifest lulus, termasuk 88 tes profil 7.3. Uji host Binder, firmware dan inisialisasi serta pemeriksaan struktur privat dan header lulus. |
| Integrasi | Build kernel dan modul, audit artefak, KCFI, ABI lokal 8/8, ABI resmi, boot dan pengujian perangkat belum dijalankan. |

Uji host tidak mengukur tegangan atau respons layar. Penyebab
[garis dan gambar bergerak](TRACKER.md#garis-dan-gambar-bergerak) masih
terbuka. Sebelum perubahan swap, pengguna melaporkan AOD kembali normal
dan gangguan gambar belum berulang. Log 7.3.5 mencatat enam kali masuk
doze dengan level 12 dipetakan ke 13, autentikasi FOD dan layar kembali
`ON`. Hash image dan revisi modul perangkat belum dicocokkan.

## Status uji perangkat dan subsistem

**Belum ada hasil perangkat untuk seri 165SP09.** Tabel ini mencatat
bukti terakhir per subsistem dan batasnya untuk uji regresi. Identifikasi
paket lama dengan SHA-256 karena nama berkas dipakai ulang. Lihat
[image D9.6 dan hasil boot](../archive/7.3/SCHED-DVFS-D9.md#image-d96)
serta [P4 dan paket terdahulu](../archive/7.3/BUILD-HISTORY.md#image-rujukan).

| Subsistem | Bukti terakhir | Batas verifikasi |
|---|---|---|
| Scheduler, PELT, Task Turbo, VIP | Boot dan UI D9.6 KernelSU lulus; policy 0/4/7 `sugov_ext`, frekuensi merespons beban, scroll dan app switch tanpa ANR | Perilaku runtime D9.1–D9.4 belum diukur terarah; belum ada pembanding performa |
| Panel dan video | P4 melalui siklus layar, kecerahan, transisi 60↔120 Hz dan rotasi YouTube tanpa timeout CMDQ, underflow OVL atau timeout fence | Kecerahan saat transisi 144 Hz dan pemeriksaan visual setelah layar menyala belum dicatat |
| Kamera | Pergantian mode dengan AI AF bawaan lulus pada D7.2 | Malam otomatis, Super Malam dan HDR setelah perubahan D7.3 belum dikonfirmasi |
| TWRP dan sentuhan | Sentuhan recovery lulus pada 7.3.1, sentuhan Android berfungsi pada 7.3.2 | Perlu uji ulang recovery pada LTS |
| Konektivitas | Wi-Fi tersambung di 7.3.2, data CCMNI tercatat pada D3 | Transfer, panggilan, IMS, Bluetooth dan GPS belum diuji menyeluruh |
| Sensor, audio, pengisian, NFC dan sidik jari | Perangkat terdeteksi pada 7.3.2 | Uji fungsi pada LTS masih terbuka |
| Mali, haptic, LED, Iris5, IncFS | [Bukti awal](../archive/7.3/BUILD-HISTORY.md#status-uji-perangkat--subsistem) | Belum ada verifikasi lengkap pada LTS |
| Stabilitas | Boot D9.6 KernelSU dengan uptime sekitar 8 jam; 0 panic, lockup, BUG atau thermal trip | Suspend/resume, deep sleep dan beban berulang masih terbuka |

## Ringkasan fase M0–M8

- **[M0–M6.2 selesai](../archive/7.3/BRINGUP-PLAN.md)** untuk bringup awal, termasuk boot Android 17.
- **M7 terbuka.** Prioritaskan [kontrol 165SP09](sp09/PLAN.md#sp092--bangun-kontrol-dan-periksa-boot-awal)
  dan tindak lanjut [regresi](TRACKER.md) saat muncul gejala. Pertahankan
  [integrasi D9](../archive/7.3/SCHED-DVFS-D9.md#integrasi-d96) sebagai acuan scheduler.
- **M8 terbuka.** Stabilitas dan [audit seri final](BUILD.md#uji-lokal-dengan-satu-build)
  masih diperlukan. Rilis publik mengikuti [syarat promosi](PLAN.md#promosi-setelah-m8).

Lihat [indeks arsip 7.3](../README.md#arsip-73-archive73) untuk riwayat teknis.
