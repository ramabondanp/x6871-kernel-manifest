<!-- SPDX-License-Identifier: GPL-2.0-only -->

# CI, server sementara dan ekspor 7.3

[Jalur utama](README.md) · [Build manual](manual.md) · [Audit](audit.md)

## Pemeriksaan manifest

[Workflow pemeriksaan](../../../.github/workflows/checks.yml) hanya berjalan
jika dimulai manual dari tab Actions. Workflow memeriksa tautan dokumentasi
dan menjalankan [unit test manifest](../../../tests/README.md), tanpa membangun
kernel. Jalankan pemeriksaan yang sama sebelum push:

```bash
python3 tools/check-doc-links.py
python3 -B tools/run-tests.py
```

## GitHub Actions

Setelah [workflow](../../../.github/workflows/build-x6871-7.3.yml) tersedia
di cabang default, buka **Actions → X6871 7.3 Single Boot → Run workflow**.
Pilih cabang manifest yang akan dibangun. Workflow hanya berjalan manual
dan memakai runner GitHub Ubuntu 24.04 sementara. Langkah persiapan
menghapus SDK bawaan yang tidak dipakai untuk menghemat ruang.

Runner menjalankan audit lokal ELF tanpa membuat dump STG. Perbandingan
tipe lintas versi tersedia melalui [diagnostik manual](audit.md#diagnostik-stg).
Setelah audit ABI lokal 8/8 lulus, workflow mengunggah dua artefak ZIP
terpisah dengan kompresi level 9. Nama artefak mengikuti nama image di
dalamnya. GitHub menambahkan `.zip` saat diunduh.

- Standar — `boot-x6871-rama982-<versi>-<YYYYMMDD-HHMM>.img.zip`
- KernelSU — `boot-x6871-rama982-<versi>-<YYYYMMDD-HHMM>-ksu.img.zip`

Ekstrak ZIP dan cocokkan SHA-256 image dengan ringkasan run. Hasil ini belum
membuktikan boot di perangkat atau kesesuaian firmware yang terpasang.

## Server sementara

Jalankan dari root manifest pada Linux x86-64 dengan
[dependensi build](manual.md#sinkronisasi-pertama). Gunakan direktori baru.
Sediakan sekitar **60 GiB ruang kosong** sebagai anggaran awal untuk
checkout hemat ruang, lab, work dan keluaran sementara. Tambahkan ruang
untuk snapshot bila disimpan di disk yang sama.

```bash
set -euo pipefail
export MANIFEST_ROOT="$PWD"
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/sync.sh" ../x6871-7.3
cd ../x6871-7.3/ws
export REPO_CONFIG_DIR="$(dirname "$PWD")/config"
"$profil/build-kernelsu.sh"
```

[Sinkronisasi](../../../experiment/7.3/sync.sh) memeriksa pin 52 proyek,
mengaktifkan checkout parsial Clang dan menjalankan setup. Gunakan
`--full-clang` bila memerlukan semua versi Clang. Checkout parsial
mengurangi ruang ekstraksi. Unduhan Git masih mencakup objek proyek
Clang pada revisi tersebut.

`--auto` adalah default. [Pengatur job](../../../experiment/7.3/tools/build/resources.py)
memakai CPU affinity dan kuota cgroup, serta nilai terkecil antara RAM host
dan batas cgroup. Pada mesin kecil dengan paling banyak empat CPU atau RAM
sampai 9 GiB, jumlah job dibatasi menurut RAM dan Bazel serta heap JVM
dibatasi; plafon otomatisnya empat job. Pada host besar (lebih dari empat
CPU dan RAM di atas 9 GiB) mode `auto` memakai CPU efektif sampai plafon
32 job, dengan Bazel mengikuti jumlah Kbuild dan heap JVM default.
`--low-resource` menerapkan batas mesin kecil juga pada host besar.

Jumlah CPU diambil dari affinity dan kuota cgroup (bukan `nproc`, yang
dapat dibatasi `OMP_NUM_THREADS`/`MKL_NUM_THREADS` pada shell tertentu).
Bersihkan kedua variabel itu pada invocation build bila `nproc` tampak
tidak cocok dengan affinity, misalnya `env -u OMP_NUM_THREADS -u
MKL_NUM_THREADS "$profil/build-kernelsu.sh"`.

| CPU efektif, RAM 8 GB | Repo dan Kbuild | Bazel | Heap maksimum JVM |
|---|---:|---:|---:|
| 2 | 2 | 1 | 1536 MiB |
| 3 | 3 | 1 | 2048 MiB |
| 4 | 4 | 2 | 2048 MiB |

`JOBS`, `BAZEL_JOBS` dan `BAZEL_HEAP_MIB` eksplisit mengesampingkan pilihan
otomatis. `JOBS` juga mengatur Zstd dan jumlah pekerja verifikasi M4.
Batas heap hanya berlaku untuk JVM. Pantau RSS linker dan `memory.events`
saat menguji server baru. Jika kehabisan memori, mulai dengan
`JOBS=2 BAZEL_JOBS=1`. Skrip tidak mengubah swap server.

Mode satu direktori selalu mengaktifkan cache inkremental M4 dan
menjalankan audit M3 serta M5. Untuk pengembangan, tambahkan
`--development` agar Zstd memakai level 10. Build biasa memakai level 19.
Ikuti [verifikasi dan ekspor](#ekspor-image-boot) sebelum uji perangkat.

## Ekspor image boot

Setelah memenuhi [syarat uji lokal atau final](../ABI.md#abi-lokal-x6871), ekspor
salinan untuk diunduh ke direktori di luar paket M4. Perintah ini
memeriksa audit lokal 8/8 dan kecocokan SHA-256 daftar isi paket.
Catat jenis verifikasi dan hash setiap varian di [status](../STATUS.md).
Variabel `profil`, `work` dan `audit` mengacu pada build yang sama.
Siapkan seperti di [alur utama](README.md#iterasi-single-boot-kernelsu-73)
atau tetapkan langsung:

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
out="${out:-../out-7.3}"
work="$out/work"
audit="$out/audit"
```

```bash
python3 "$profil/tools/single-boot/export-boot.py" "$work" "$audit" ../unduhan
```

Sertakan SHA-256 lengkap yang dicetak untuk setiap salinan. Contoh nama
untuk kernel 7.3.5 yang dikemas pada 20 Desember 2026 pukul 16.41 WIB:

- `boot-x6871-rama982-7.3.5-20261220-1641.img`
- `boot-x6871-rama982-7.3.5-20261220-1641-ksu.img`

Versi berasal dari `kernel_release` dan waktu dari `packed_utc` di
`.buildinfo`. Nama berkas memakai WIB, sedangkan `.buildinfo` tetap UTC.
Salinan yang diekspor sebelum 25 Desember 2026 pukul 10.00 WIB masih
memakai UTC pada namanya. Pengemasan ulang KernelSU mencatat `kernelsu_packed_utc`
tersendiri. Jalankan ulang audit lokal setelah pengemasan ulang.
Paket lama tanpa waktu pengemasan perlu dikemas dan diaudit ulang.

Ekspor ulang dengan isi sama memakai nama yang sama. Jika nama sudah
dipakai untuk isi berbeda, skrip menambahkan delapan digit heksadesimal
awal SHA-256 sebelum `.img`. Nama internal dan checksum M4 tetap utuh.
