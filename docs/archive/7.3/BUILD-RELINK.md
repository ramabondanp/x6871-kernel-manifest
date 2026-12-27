<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Riwayat build satu direktori dan relink M3

Arsip tertutup. Hasil, batas uji dan hash di bawah berlaku pada pin
masing-masing. Gunakan [status aktif](../../7.3/STATUS.md) untuk menilai
kandidat dan [panduan build](../../7.3/build/README.md) untuk iterasi baru.

## Uji relink M3

[Relink dari objek M3](bazel/MANUAL.md#uji-relink-dari-objek-m3) menjadi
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
ABI resmi dan build independen M5.6 belum dijalankan.

## Satu direktori output

Sebelum migrasi fork, [alur satu direktori](../../7.3/build/README.md#iterasi-single-boot-kernelsu-73) lulus
**162 tes manifest** dan verifikasi pin 52 proyek. Uji host memakai
repo Git kecil untuk memasang patch dan memperbarui pin modul pada
lab yang sama. Simulasi M3–M5 memeriksa pemakaian ulang, pergantian
basis, build terputus, audit gagal, checksum paket, integritas STG,
penguncian dan penolakan direktori asing.

Build kernel penuh dengan alur baru (pin fork `60c3c99a0` + NoMount)
lulus dan diaudit **8/8 lokal**; boot dan ABI resmi belum dijalankan.
Pengukuran [server sementara](#build-di-server-sementara) memakai basis
AOSP `01edf3f5566f`. NoMount kini terintegrasi di fork (commit
`60c3c99a0`), bukan lagi hanya impor seri historis.

## NoMount

[NoMount](../../7.3/subsystems/nomount.md) dibangun built-in melalui commit fork
`60c3c99a099f` ("fs: add NoMount as built-in VFS redirection subsystem")
dari `maxsteeel/nomount` commit `cd1cc93` (protokol kernel 24); patch
yang sama dipertahankan di
[patch common](../../../profiles/7.3/patches/nomount/nomount.patch)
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
salinan ekspor berukuran 64 MiB dengan `packed_utc=20261221-1018`. Identitas
ini hanya berlaku untuk paket pengujian awal.

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-x6871-rama982-7.3.5-20261221-1018.img` | 67.108.864 | `a4c02be74879af5ea335a40f21e5c6e1` | `696def55b5409f2c6248bf42846222464ec282755a52f2137e3e20e85ecf28e3` |
| `boot-x6871-rama982-7.3.5-20261221-1018-ksu.img` | 67.108.864 | `247d8192da7dd6665a8e2796b14aa336` | `207e304002cc52a627f57f3997538b7f663831abc84c901088c367d94a4b86f3` |
| `Image` | 70.455.808 | `d5d203fdb430b3736c4d414613325174` | `e059e109ecabc955de33418dd28477d822b630987594b38fed4e3dda65f2eba0` |
| `Image.lz4` | 46.695.703 | `0328357e0e22c9b197da483b1b1473f0` | `2c7b5a76194979136d639d15ea4572b359d5123349a28ead64e5f536be6758ce` |

## Build di server sementara

[Profil 2–4 core dan RAM 8 GB](../../7.3/build/ci.md#server-sementara) diuji pada
basis AOSP `01edf3f5566f` dengan seri integrasi lama. Seluruh 157 tes
manifest lulus. Checkout 52 proyek cocok dengan pin. Perubahan hanya menyentuh alur build di manifest.

| Pemeriksaan | Hasil |
|---|---|
| Batas sumber daya | Simulasi CPU, RAM, cgroup v1 dan v2 serta argumen Kleaf lulus. Bazel berhasil menganalisis kedua target GKI dengan satu job Bazel, dua job Kbuild dan heap 1536 MiB. |
| [Paralelisme M3](https://github.com/ramabondanp/x6871-kernel-manifest/blob/56c09e0a18aaf2e939ac8ee4a17e9ff363b637fb/docs/7.3/build/README.md#paralelisme-m3) | Simulasi Kbuild bertingkat menguji batas job bersama, urutan tahap, kegagalan dan pemakaian kembali lab lama. |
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
