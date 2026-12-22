<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Panduan Build dan Verifikasi X6871 di Linux 7.3

**Target seri baru adalah 165SP09.** Ikuti [rencana migrasi](firmware/165SP09/MIGRATION.md)
dan [syarat firmware](firmware/165SP09/README.md#sebelum-memasang) sebelum uji perangkat.
Build lokal dan audit ABI tidak memeriksa firmware yang terpasang di ponsel.

Gunakan [profil `full`](#profil-build-m3) untuk [sumber aktif](STATUS.md#pin-aktif-dan-bukti-per-varian).
Pada mesin baru, mulai dari [server sementara](#server-sementara). Pisahkan semua direktori dari 6.18-lts.

Untuk [setiap iterasi](#iterasi-single-boot-kernelsu-73), jalankan satu
perintah dari `ws`. Kedua image dan laporan audit memakai direktori bawaan
`../out-7.3`. Ekspor hasil yang ingin disimpan sebelum build berikutnya.

[Pilih uji driver](validation/README.md) · [Kontrak ABI](ABI.md) ·
[Boot dan recovery](validation/boot.md) · [Tahap manual](#sinkronisasi-pertama)

## GitHub Actions

Setelah [workflow](../../.github/workflows/build-x6871-7.3.yml) tersedia
di cabang default, buka **Actions → X6871 7.3 Single Boot → Run workflow**.
Pilih cabang manifest yang akan dibangun. Workflow hanya berjalan manual
dan memakai runner GitHub Ubuntu 24.04 sementara. Langkah persiapan
menghapus SDK bawaan yang tidak dipakai untuk menghemat ruang.

Setelah audit ABI lokal 8/8 lulus, workflow mengunggah dua artefak ZIP
terpisah dengan kompresi level 9. Nama artefak mengikuti nama image di
dalamnya. GitHub menambahkan `.zip` saat diunduh.

- Standar — `boot-x6871-rama982-<versi>-<YYYYMMDD-HHMM>.img.zip`
- KernelSU — `boot-x6871-rama982-<versi>-<YYYYMMDD-HHMM>-ksu.img.zip`

Ekstrak ZIP dan cocokkan SHA-256 image dengan ringkasan run. Hasil ini belum
membuktikan boot di perangkat atau kesesuaian firmware yang terpasang.

## Server sementara

Jalankan dari root manifest pada Linux x86-64 dengan
[dependensi build](#sinkronisasi-pertama). Gunakan direktori baru.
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

[Sinkronisasi](../../experiment/7.3/sync.sh) memeriksa pin 52 proyek,
mengaktifkan checkout parsial Clang dan menjalankan setup. Gunakan
`--full-clang` bila memerlukan semua versi Clang. Checkout parsial
mengurangi ruang ekstraksi. Unduhan Git masih mencakup objek proyek
Clang pada revisi tersebut.

`--auto` adalah default. [Pengatur job](../../experiment/7.3/tools/build/resources.py)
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

## Iterasi Single Boot KernelSU 7.3

Dari root workspace Repo 7.3 (`ws`), atur `MANIFEST_ROOT` ke checkout
manifest. Periksa nilai `out` bila memakai ulang shell. Jika kosong,
skrip berikut memilih `../out-7.3`. Biarkan skrip memilih job sesuai [batas server](#server-sementara).
[build-kernelsu.sh](../../experiment/7.3/build-kernelsu.sh)
menjalankan M3, pengemasan kedua image dan audit ABI lokal M5.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
out="${out:-../out-7.3}"
lab="$out/lab"
work="$out/work"
audit="$out/audit"
"$profil/build-kernelsu.sh" "$out"
cat "$work/M4-experimental/.buildinfo"
cat "$audit/report.json"
```

[Pengelola output](../../experiment/7.3/tools/build/output.py) mengunci
satu direktori untuk seluruh proses. Untuk memilih disk lain, berikan
satu jalur tetap sebagai argumen terakhir. Mulai dari direktori kosong
atau yang belum ada, di luar workspace dan manifest. Jangan simpan data
pribadi di `lab`, `work` atau `audit`. Skrip dapat menghapus ketiganya.
Direktori lama di luar output tetap tidak dibersihkan otomatis.

- `lab/` berisi salinan sumber, GKI dan modul M3. Sebelum menjalankan
  `--prepare-only`, [amankan hasil yang diperlukan](validation/README.md#menyiapkan-sumber-untuk-simulasi).
  Penyelarasan sumber juga dapat menghapus laporan dan image lama.
- `work/` berisi hasil M4. [Relink bawaan](#uji-relink-dari-objek-m3) menyalin objek M3.
- `audit/` diganti saat build berikutnya dimulai. Sebelum itu, skrip
  menyimpan satu `previous.stg` dari audit terakhir yang lulus untuk
  perbandingan otomatis. Hasil gagal tidak mengganti pembanding.
  Jika checksum STG berubah, proses berhenti sebelum membersihkan
  laporan. Periksa dan pindahkan laporan yang rusak ke luar output
  sebelum melanjutkan.
- `--clean` membangun dari nol di lokasi yang sama, termasuk saat cache
  rusak. Simpan salinan ekspor dan laporan yang diperlukan terlebih dahulu.

Format lama `[--incremental] LAB WORK LAPORAN_BARU` tetap tersedia
untuk diagnosis manual. Mode ini tetap meminta laporan baru.

Pastikan `audit/report.json` menunjukkan **8/8 lokal**. Sebelum uji perangkat, ikuti
[syarat kandidat M6](ABI.md#abi-lokal-x6871). Cocokkan
revisi di `.buildinfo` dengan [pin modul](../../experiment/7.3/full.lock).
Simpan hash di [STATUS.md](STATUS.md) dan salin paket yang ingin dipertahankan.
Hanya gunakan paket yang cocok dengan audit saat ini.

### Ekspor image boot

Setelah memenuhi [syarat uji lokal atau final](ABI.md#abi-lokal-x6871), ekspor
salinan untuk diunduh ke direktori di luar paket M4. Perintah ini
memeriksa audit lokal 8/8 dan kecocokan SHA-256 daftar isi paket.
Catat jenis verifikasi dan hash setiap varian di [status](STATUS.md).

```bash
python3 "$profil/tools/single-boot/export-boot.py" "$work" "$audit" ../unduhan
```

Sertakan SHA-256 lengkap yang dicetak untuk setiap salinan. Contoh nama
untuk kernel 7.3.5 yang dikemas pada 20 Desember 2026 pukul 09.41 UTC:

- `boot-x6871-rama982-7.3.5-20261220-0941.img`
- `boot-x6871-rama982-7.3.5-20261220-0941-ksu.img`

Versi berasal dari `kernel_release` dan waktu dari `packed_utc` di
`.buildinfo`. Pengemasan ulang KernelSU mencatat `kernelsu_packed_utc`
tersendiri. Jalankan ulang audit lokal setelah pengemasan ulang.
Paket lama tanpa waktu pengemasan perlu dikemas dan diaudit ulang.

Ekspor ulang dengan isi sama memakai nama yang sama. Jika nama sudah
dipakai untuk isi berbeda, skrip menambahkan delapan digit heksadesimal
awal SHA-256 sebelum `.img`. Nama internal dan checksum M4 tetap utuh.

### Iterasi berikutnya

Setelah mengubah isi sumber modul, perbarui [pin modul](../../experiment/7.3/MODULES.md).
Jalankan kembali perintah yang sama. Untuk iterasi cepat, gunakan

```bash
"$profil/build-kernelsu.sh" --development "$out"
```

`--development` memilih Zstd 10. Build biasa memakai level 19.
Nilai eksplisit `ZSTD_LEVEL` (1–19) mengesampingkan keduanya. Baris `[time]` mencatat durasi dan kode keluar.
Waktu M4 mencakup satu audit M3.

### Paralelisme M3

Tahap `modules` mengunci lab dan memeriksa sumber sekali untuk empat
langkah Kbuild. Default `M3_SCHED=shared` memakai jobserver GNU Make agar
`objects` dan `in-tree` berbagi satu anggaran job di direktori terpisah.
Cabang yang masih berjalan bisa memakai slot yang sudah bebas. Untuk
pembanding, `M3_SCHED=split` membagi job secara tetap dengan sisa ke
`objects`. `M3_SCHED=serial` menjalankan tiap cabang bergantian dengan
seluruh jatah job. Dengan `JOBS=1` kedua tahap selalu berurutan.

Profil `full` membangun `kernel_aarch64` dan `kernel_aarch64_system_dlkm_image`.
Verifier tetap memeriksa kernel, modul dan `system_dlkm.modules.load`.
Gunakan `GKI_ARTIFACTS=1` bila perlu paket boot GKI tambahan.
Jalur pembanding `build.sh gki` tetap membuat paket itu.

Setelah keduanya berhasil, `link` lalu `runtime` memakai seluruh jatah job.
Jika salah satu gagal, skrip menunggu keduanya selesai dan berhenti sebelum
`link`. Gunakan durasi `M3.modules` untuk membandingkan waktu proses karena
waktu `M3.objects` dan `M3.in-tree` bisa tumpang tindih. Audit sebelum M4
tetap memeriksa ulang sumber dan keluaran M3.

Pada alur satu direktori, skrip memilih bagian yang perlu dibangun ulang.

| Kondisi | Tindakan |
|---|---|
| Isi sumber atau `BUILD.bazel` modul berubah | Skrip menyelaraskan lab ke `full.lock`, menjalankan ulang `prepare` bila graf MGK berubah, lalu Kbuild inkremental dari `objects` sampai `runtime`. |
| Dasar M4 sama | Pakai ulang Kbuild dan trigger yang terverifikasi. Staging memeriksa hash sebelum memakai ulang modul. Depmod, tanda tangan dan CRC tetap diperiksa. |
| Isi, nama, mode berkas staging dan level Zstd sama | Lewati kompresi serta relink. Pengemasan tetap membuat salt AVB baru. Bandingkan `Image.lz4`, initramfs dan ramdisk untuk memeriksa isi. |
| Hanya ramdisk KernelSU berubah | Pengemasan memakai ramdisk baru. Periksa kompatibilitasnya. |
| Seri Single Boot atau mode reuse berubah | Skrip menyesuaikan patch di lab, mempertahankan cache Bazel, menjalankan GKI dan mengganti work. |
| Trigger berubah atau rekaman cache hilang | Skrip mengganti work. [Rekaman cache](../../experiment/7.3/tools/single-boot/m4cache.py) dibuat ulang setelah pengemasan berhasil. |
| Pin fork berubah (konfigurasi sama) | Skrip menyelaraskan `lab/common`, mempertahankan cache Bazel dan mengganti work M4. GKI berjalan sekali, diikuti `M3.prepare`, `M3.modules`, M4 dan audit M5. |
| Konfigurasi GKI, toolchain atau akhiran rilis berubah | Skrip mengganti lab dan work. Ini termasuk perubahan [`device.env`](../../devices/x6871/device.env), urutan overlay dan patch aturan MGK. |

Lab lama yang belum memiliki kunci konfigurasi yang cocok dapat dibuat
ulang sekali saat beralih ke [mekanisme inkremental](https://github.com/ramabondanp/x6871-kernel-manifest/commit/969c57db09984f10ca4565d1b67cb04ca6accfc9).
Untuk perubahan pin berikutnya, jalankan perintah build yang sama tanpa
`--clean`. Lihat [contoh perpindahan dari EEVDF ke SLUB](validation/history.md#build-slub-sebelum-perubahan-gpueb).

Saat pin, mode atau seri berubah, `--prepare-only` menyelaraskan sumber
dan menunda GKI sampai build lengkap berikutnya. Jika GKI atau tahap
`prepare` gagal, ulangi perintah build dengan output yang sama. Skrip
mengulang kedua tahap sebelum membangun modul. Perubahan lokal di
`lab/common` harus diselesaikan sebelum mengganti seri.

## Verifikasi lokal M5.4

`build-kernelsu.sh` menjalankan tahap ini otomatis. Untuk build manual atau
diagnostik tambahan, gunakan direktori laporan baru dan pasangan
lab/work dari build yang sama.

```bash
"$profil/tools/abi/audit-m5.sh" --local "$lab" "$work" ../audit-manual
```

Saat pin fork, konfigurasi atau seri M4 berubah, tambahkan
`../audit-lama/candidate.stg` sebagai argumen terakhir. Tinjau `short.txt`
dari `stgdiff`. Simpan `full.stg`, `candidate.stg`, `report.json`, `private.txt`
dan `cfi.txt`. [audit-m5.sh](../../experiment/7.3/tools/abi/audit-m5.sh)
memanggil `build.sh stg` jika diperlukan. `STG` dan `STGDIFF` dapat
menunjuk biner lokal. Lihat [delapan pemeriksaan](ABI.md#abi-lokal-x6871).

## Uji lokal dengan satu build

Satu build cukup untuk semua perubahan dan kandidat final 7.3.
Gunakan [alur Single Boot](#iterasi-single-boot-kernelsu-73) dengan pin,
toolchain dan daftar izin yang ditinjau. M3, M4 dan M5 adalah tahapan
dalam build yang sama. Untuk kandidat final gunakan Zstd 19 tanpa
`--development` atau `--ccache`.

- Periksa sumber, tanda tangan, CRC, dependensi, KCFI,
  [UAPI](#audit-fitur-dan-uapi) dan [ABI lokal 8/8](#verifikasi-lokal-m54)
  pada paket aktif.
- Tinjau `audit/short.txt` dan `diagnostic` di laporan bila tersedia.
  Untuk perubahan khusus M4 pada basis yang sama, pastikan `stgdiff`
  identik dengan pembanding yang tersedia. Catat bila belum ada acuan.
- Jika verifikasi gagal, perbaiki penyebabnya sebelum uji perangkat.
  Catat hash dan batas uji tiap varian. Gunakan [salinan ekspor](#ekspor-image-boot)
  pada firmware target. Jangan flash paket mentah M4.
- Rilis publik tetap memerlukan **8/8 ABI resmi AOSP** dan
  [syarat promosi](ROADMAP.md#promosi-setelah-m8).

## Workspace dan optimasi build

Jalankan dari `ws` setelah menyiapkan [lingkungan profil](validation/README.md#lingkungan-uji-host).
Untuk server baru, mulai dari [alur otomatis](#server-sementara).

### Migrasi workspace AOSP ke fork

Untuk checkout baru, `sync.sh` langsung mengambil [fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3).
Untuk workspace lama dengan layout Repo standar, pindahkan checkout AOSP dan
metadata proyek ke cadangan. Jalankan dari `ws` saat build berhenti.
Pertahankan `.repo/project-objects/kernel/common.git` karena cadangan
dan salinan lokal dapat bergantung padanya.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
export REPO_CONFIG_DIR="$(dirname "$PWD")/config"
test "$(git -C common remote get-url aosp)" = https://android.googlesource.com/kernel/common
test -z "$(git -C common status --porcelain)"
test -L common/.git
test -d .repo/projects/common.git
backup=$(mktemp -d ../common-aosp.XXXXXXXX)
mkdir -p "$backup/.repo/projects"
ln -s "$PWD/.repo/project-objects" "$backup/.repo/project-objects"
cp .repo/local_manifests/x6871-7.3.xml "$backup/"
mv common "$backup/"
mv .repo/projects/common.git "$backup/.repo/projects/"
cp "$profil/local_manifest-7.3.xml" .repo/local_manifests/x6871-7.3.xml
repo sync -c -j1 --no-manifest-update --no-clone-bundle --no-tags --fail-fast common
python3 "$profil/tools/build/verify-manifest.py" --full
```

Simpan cadangan sampai pin baru terverifikasi. Untuk menghemat ruang,
jalankan `git -C "$backup/common" sparse-checkout set --cone` pada cadangan
bersih. Pulihkan semua berkas dengan `git -C "$backup/common" sparse-checkout disable`.
Jika sinkronisasi terputus,
ulangi perintah `repo sync` dan verifikasi. Jangan ulangi pemindahan.
Setelah migrasi, ikuti [pembaruan pin fork](#seri-patch-dan-pembaruan-pin)
untuk revisi berikutnya. Pertahankan direktori output yang sama agar
skrip dapat memakai ulang lab yang kompatibel.
Buat ulang snapshot sumber untuk server berikutnya.

### Snapshot sumber dan toolchain

Bila tersedia penyimpanan pribadi terpisah, buat snapshot sekali dari
workspace tersinkronisasi. Jalankan dari `ws` dengan `profil` seperti di atas.

```bash
python3 "$profil/tools/build/snapshot.py" save ../snapshot-73
```

Pindahkan direktori snapshot ke server baru melalui penyimpanan tepercaya.
Dari root manifest di server tujuan, tetapkan `MANIFEST_ROOT` dan `profil`
seperti pada [server sementara](#server-sementara). Ganti langkah `sync.sh` dengan perintah berikut,
lalu lanjutkan dari `cd ../x6871-7.3/ws`.

```bash
"$profil/sync.sh" --snapshot /mnt/snapshot-73 ../x6871-7.3
```

[Snapshot](../../experiment/7.3/tools/build/snapshot.py) hanya menyimpan
paket objek Git dari commit manifest dan tree masing-masing. Konfigurasi
Git lokal, kunci hasil build, lab dan work tetap di mesin asal. Saat
pemulihan, Git mengindeks paket, memeriksa konektivitas dan mengambil
revisi yang dikunci dari mirror sementara. Checkout diverifikasi kembali.
Paket yang kurang atau rusak menghentikan proses. Buat snapshot baru bila
pin manifest berubah. Koneksi masih diperlukan untuk inisialisasi Repo dan
manifest serta commit `full.lock` yang belum tersedia di checkout dasar.

### Uji relink dari objek M3

Mode satu output [memakai ulang objek M3](validation/history.md#uji-relink-m3)
secara default, termasuk saat `--prepare-only`, `--auto` atau `--low-resource`.
Gunakan server dengan ruang untuk salinan objek GKI. Simpan laporan
pembanding di luar output sebelum berpindah alur. Dari `ws`, siapkan
[`out` dan `work` untuk satu output](validation/README.md#lingkungan-uji-host).

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
python3 -B "$profil/tools/build/verify-manifest.py" --full
"$profil/build-kernelsu.sh" "$out"
(cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
```

Opsi `--reuse-gki` tetap diterima. Untuk membangun basis M4 terpisah,
gunakan `"$profil/build-kernelsu.sh" --no-reuse-gki "$out"`. Opsi `--ccache`
dan format tiga direktori otomatis memakai alur lama. Keduanya tidak
dapat digabung dengan `--reuse-gki` eksplisit. Pada mode satu output, pergantian
mode reuse mempertahankan lab dan cache Bazel jika konfigurasi tetap
sama. Skrip mengganti work M4 dan menjalankan ulang GKI serta `prepare`.
Mengubah opsi `--ccache` mengganti lab dan work. `--clean` hanya membersihkan output,
tanpa mengubah pilihan alur. Kegagalan relink menghentikan build.

1. M3 memeriksa keempat patch di indeks salinan lab terhadap pin fork.
   Fragmen Kleaf mengaktifkan loader hanya untuk target GKI ini. M3
   membuat initramfs awal bawaan Kbuild dengan `CONFIG_INITRAMFS_SOURCE=""`.
   Salinan konfigurasi, release, sertifikat publik, inventaris dan symvers
   tersimpan di `lab/gki/m1/baseline/`. Rekaman `relink.json` mengikat
   hash modul produksi, objek, perintah dan lingkungan build.
2. Di bawah kunci lab, [alat relink](../../experiment/7.3/tools/single-boot/reuse.py)
   menyalin objek biasa ke `work/out` dan menolak referensi arsip di luar
   salinan. Kunci privat tetap di M3. Trigger memakai `Module.symvers`
   aktif. Staging, pemeriksaan PKCS#7 dan CRC tetap berjalan.
3. Setelah penggantian atomik arsip, Kbuild menerima
   `CONFIG_INITRAMFS_SOURCE` lewat argumen khusus target
   `usr/initramfs_data.o`. Ini menjaga konfigurasi tersimpan identik.
   Relink memakai anggota `vmlinux.a` yang sama. Pemeriksaan membandingkan
   data yang dibaca assembler, arsip di Image, sertifikat, release dan
   ekspor dengan bukti M3. Kedua varian memakai satu Image.
4. Periksa `lab/gki/m1/commands.log` dari metadata Kbuild, serta
   `work/trigger.log` dan `work/relink.log` dari `V=1`. Pada cache hit
   log tersebut berasal dari kompilasi terakhir. Ulangi tanpa perubahan,
   lalu dengan satu perubahan modul OOT. Input identik harus melewati
   kompresi dan relink. Bandingkan waktu per tahap, RAM, disk dan OOM
   dengan alur lama pada kondisi setara. Tinjau hasil STG serta 8/8 lokal
   untuk kedua varian sebelum uji perangkat.

### Uji cache compiler M3 ke M4

Opsi eksperimen `--ccache` memerlukan ccache 4.x. Siapkan
[variabel satu output](validation/README.md#lingkungan-uji-host).
Gunakan hanya untuk pengukuran pengembangan sampai kesetaraan build penuh
terverifikasi. Pada server baru, opsi ini mulai dari cache kosong.

```bash
"$profil/build-kernelsu.sh" --low-resource --ccache --development "$out"
```

Kleaf di lab memakai [salinan aturan lokal](../../experiment/7.3/tools/build/compiler-cache.sh)
untuk action KernelBuild. M4 memakai [wrapper Clang](../../experiment/7.3/tools/build/cache-clang.sh)
yang sama untuk objek C dalam tree. Setiap kompilasi membaca ulang header
melalui preprocessor. Kbuild menyimpan kedua direktori output terpisah.
Cache di lab memiliki target ukuran 4 GB. Jangan menyalin cache ini ke
server lain. Mengubah opsi `--ccache` mengganti lab dan work.

Bandingkan jumlah hit setelah M3 dan M4, waktu `M4.base`, waktu total dan
pemakaian RAM pada mesin sekelas dengan pin dan level Zstd yang sama.
Periksa ABI lokal 8/8, `stgdiff`, CRC, KCFI dan tanda tangan per build.
Jalur debug dan sertifikat dapat berbeda. Gunakan
[verifikasi kandidat](#uji-lokal-dengan-satu-build).

## Sinkronisasi pertama

Gunakan Linux x86-64 dengan Git, Python 3.10+ (`Path.hardlink_to()` pada ekspor boot), Bash, Perl, `tar`, `rsync`,
`readelf`, `zstd`, OpenSSL, dan Android Repo di `PATH` (diuji dengan Repo 2.74.1).
Jalankan dari root `x6871-kernel-manifest`. Buat ruang kerja terpisah dari 6.18.
Jangan menyalin prebuilt atau cache dari workspace 6.18.
[Alur otomatis](#server-sementara) menjalankan langkah berikut.
Untuk diagnosis manual, pilih jumlah job sesuai server.

```bash
set -e
export MANIFEST_ROOT="$PWD"
profil="$MANIFEST_ROOT/experiment/7.3"
JOBS=${JOBS:-2}
mkdir ../x6871-7.3
cd ../x6871-7.3
export TMPDIR="$PWD/tmp" REPO_CONFIG_DIR="$PWD/config"
mkdir "$TMPDIR" "$REPO_CONFIG_DIR" ws
cd ws

repo init -u https://android.googlesource.com/kernel/manifest \
    -b 738ede0f697c93681f733c53c31c76dc0e0cd07e \
    --depth=1 --no-clone-bundle
mkdir -p .repo/local_manifests
cp "$profil/local_manifest-7.3.xml" .repo/local_manifests/x6871-7.3.xml
repo manifest -o ../resolved.xml
repo sync -n -c -j"$JOBS" --no-clone-bundle --no-tags --fail-fast
df -h .
```

### Pilihan untuk ruang terbatas

Memerlukan Git 2.25+. Direktori `.repo` memakai ~8,7 GiB dan checkout penuh
memerlukan ~34 GiB tambahan. Pasang
[`sparse-clang.xml`](../../experiment/7.3/sparse-clang.xml) **sebelum checkout
pertama** untuk menekan pemakaian menjadi ~23,9 GiB (hanya mengekstrak
`clang-r596125` dan `kleaf`):

```bash
cp "$profil/sparse-clang.xml" .repo/local_manifests/x6871-sparse-clang.xml
repo manifest -o ../sparse.xml
grep 'sparse-path' ../sparse.xml
```

### Checkout dan verifikasi

```bash
repo sync -l -j"$JOBS" --fail-fast
python3 "$profil/tools/build/verify-manifest.py" --ws "$PWD"
repo manifest -r -o ../locked.xml
repo status
```

Pastikan 52 proyek terkunci dan `repo status` bersih. Simpan `locked.xml`
di luar Git manifest. Hindari `prebuilts/rust-toolchain/linux-x86`.

## Profil build M3

| Profil | Sumber dan keluaran | Kegunaan |
|---|---|---|
| `stock` | GKI AOSP 7.3 terpisah pada `x-aosp-revision` | Acuan ekspor dan ABI kernel AOSP (bukan firmware bawaan X6871). |
| `minimal` | GKI fork dan graf modul minimum M2 (`build.sh`) | Pembanding modul saat menelusuri regresi (lihat [`BUILD-MILESTONES.md`](../archive/7.3/BUILD-MILESTONES.md)). |
| `full` | Salinan bersih fork `common` + modul OOT [`full.lock`](../../experiment/7.3/full.lock) | **Target utama X6871.** Bangun kernel dan modul dalam satu set konsisten. |

Jangan pernah menerapkan patch pada checkout utama `common` atau mencampur
keluaran M1 dengan modul `full`.

### Seri patch dan pembaruan pin

[prepare-full.sh](../../experiment/7.3/prepare-full.sh) menyalin fork pada
SHA [manifest](../../experiment/7.3/local_manifest-7.3.xml) ke lab M3.
`M3.sha256` dalam paket berisi checksum manifest. [Seri lama](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series)
mencatat 16 patch awal dan impor NoMount. Lihat [Rust Binder](../../experiment/7.3/patches/common-7.3/binder/RUST-BINDER.md)
untuk implementasi aktif di fork. Alur lama memasang empat patch
[Single Boot](../../experiment/7.3/patches/single-boot/series) di M4.
[Alur bawaan](#uji-relink-dari-objek-m3) memasangnya di lab M3.
Audit M5 memeriksa tree kedua tahap terhadap pin fork dan seri aktif.

Untuk workspace yang sudah memakai fork, perbarui checkout manifest
terlebih dahulu. Jalankan dari `ws` yang bersih. Pindahkan perubahan
lokal ke cabang kerja sebelum menyelaraskan pin.

- Checkout modul minimum pada SHA XML tetap di sana. Saat build `full`,
  skrip menyiapkan salinan sesuai [full.lock](../../experiment/7.3/full.lock).
- Perbarui kedua repo modul yang mengikuti pin `full`, termasuk yang
  berada di `detached HEAD`. Hanya izinkan fast-forward. Jika cabang
  berbeda atau riwayat menyimpang, periksa checkout sebelum melanjutkan.

```bash
(
    set -euo pipefail
    export profil="$MANIFEST_ROOT/experiment/7.3"
    cp "$profil/local_manifest-7.3.xml" .repo/local_manifests/x6871-7.3.xml
    repo sync -c --no-tags --no-clone-bundle common
    repo forall -e kernel_device_modules-7.3 vendor/mediatek/kernel_modules -c '
        set -eu
        changes=$(git status --porcelain)
        test -z "$changes" || { echo "$REPO_PATH belum bersih" >&2; exit 1; }
        branch=$(git branch --show-current)
        head=$(git rev-parse HEAD)
        case "$branch" in
            "") if test "$head" = "$REPO_RREV"; then exit 0; fi ;;
            x6871-android18-7.3) ;;
            *) echo "Periksa cabang $branch di $REPO_PATH" >&2; exit 1 ;;
        esac
        case "$REPO_PATH" in
            kernel_device_modules-7.3) key=commit ;;
            vendor/mediatek/kernel_modules) key=vendor_commit ;;
        esac
        pin=$(sed -n "s/^${key}=//p" "$profil/full.lock")
        test "$head" = "$pin" && exit 0
        git fetch alps "$pin"
        git merge --ff-only "$pin"
        test "$(git rev-parse HEAD)" = "$pin"
    '
    python3 -B "$profil/tools/build/verify-manifest.py" --full
)
```

Jika SHA minimum di XML ikut berubah, perbarui hanya checkout minimum
yang terdampak setelah menyalin XML dan sebelum `repo forall`. Misalnya,
untuk vendor yang masih di pin minimum lama, jalankan
`repo sync -d vendor/mediatek/kernel_modules`. Pastikan tidak ada
pekerjaan lokal yang perlu disimpan. Lanjutkan build hanya setelah
verifikasi 52 proyek lulus.

Untuk mengubah kernel, commit di cabang `x6871-android18-7.3` pada fork.
Setelah commit tersedia di GitHub, perbarui `revision` proyek `common`.
Bila basis AOSP maju, tinjau integrasi yang sudah masuk upstream dan
perbarui anotasi `x-aosp-revision`. Salin XML ke `.repo/local_manifests/x6871-7.3.xml`
dan jalankan `repo sync -c --no-tags --no-clone-bundle common` dari `ws`.
Verifikasi pin, uji seri M4 dan lakukan [diagnostik STG](#verifikasi-lokal-m54).

Commit perubahan driver di cabang `x6871-android18-7.3` repo modul.
Ikuti [alur modul](../../experiment/7.3/MODULES.md) untuk memperbarui
commit dan tree di `full.lock`. Pertahankan DTB dan DTBO stock.

## Integrasi M3.5

Gunakan jalur manual untuk mengisolasi kegagalan tahap tertentu.
Contoh berikut dimulai di `ws` dengan lab dan work baru.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
lab=../full-73
work=../single-73
"$profil/prepare-full.sh" "$lab"
(cd "$profil" && sha256sum -c "$OLDPWD/$lab/SHA256SUMS")
for tahap in gki prepare modules; do
    "$profil/build-full.sh" "$lab" "$tahap"
done
```

| Tahap | Hasil |
|---|---|
| `gki` | Dua target Kleaf secara default. Rilis `full` dan `vermagic` memakai `7.3.x-android18-0-g<sha12>-x6871-rama982-4k`. |
| `prepare` | Workspace MGK dan aturan DDK graf `user` |
| `objects` / `in-tree` | Objek OOT dan modul MGK dengan `KBUILD_MIXED_TREE` |
| `link` / `runtime` | Tautkan OOT dengan ekspor GKI dan in-tree. Tautkan ulang hanya modul X6871 ke `m2/device`. Pastikan `modpost` bersih. |

Untuk mengisolasi kegagalan, ganti `modules` dengan empat langkah di tabel
secara berurutan. Setiap pemanggilan manual memeriksa sumber kembali.
Jika berhenti di M3, jalankan `"$profil/build-full.sh" "$lab" audit`.
Jika lanjut ke M4, skrip Single Boot sudah memanggil audit ini.

### Audit fitur dan UAPI

Kedua pemeriksaan berikut bersifat manual dan tidak dipanggil workflow
bawaan. Jalankan dari `ws` 7.3 dengan `MANIFEST_ROOT` menunjuk checkout
manifest.

**Kesetaraan fitur.** Baseline adalah inventaris minimum M1/M2 pada pin
yang sama dengan lab `full`; jangan membuat baseline dari kandidat atau
memakai baseline pin lama. Hash `Module.symvers` M1 di baseline harus
cocok dengan workspace. `build.sh` memakai jalur minimum/GKI, bukan
`build-full.sh`.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
lab=../full-73
export TMPDIR="$(dirname "$PWD")/tmp"
mkdir -p "$TMPDIR"
"$profil/build.sh" gki
"$profil/build.sh" objects
python3 -B "$profil/tools/checks/verify-feature-parity.py" \
    > ../inventory-m3.json
python3 -B "$profil/tools/checks/verify-feature-parity.py" \
    --baseline ../inventory-m3.json --full "$lab" > ../parity-m36.json
```

Mode baseline membaca `out_bazel_7.3/m2/obj`, `out_bazel_7.3/m2/common/.config`
dan `bazel-bin/common/kernel_aarch64/Module.symvers`. Mode `--full` membaca
salinan `full` atau arsip datar yang memuat `abi.json`, `modules.sha256`,
`runtime.txt`, `objects.txt`, `load-order.txt`, `device.symvers`,
`gki/Module.symvers` dan `mgk-final.config`. Periksa `errors`, `added`,
`excluded` serta perubahan konfigurasi. Pemeriksaan ini tidak menjalankan
modul; `not_checked` mencantumkan runtime, ioctl dan registrasi.

**UAPI.** Pemeriksaan header memerlukan root workspace 6.18 (`WS_618`)
yang memuat `common`, `kernel_device_modules-6.18` dan `vendor`, serta
Clang r596125 di `ws/prebuilts/clang/host/linux-x86/clang-r596125/bin`
dan header host `/usr/include/asm-generic`. `--full` menunjuk salinan
`prepare-full.sh` (sumber dengan patch). Perintah dijalankan dari `ws` 7.3,
bukan dari dalam lab.

```bash
WS_618=/path/ke/ws-6.18
python3 -B "$profil/tools/checks/compare-uapi.py" "$WS_618" --full "$lab" \
    > ../uapi-m36.json
```

Perbandingan mencakup kode ioctl, layout arm64 dan flag Binder untuk
header Binder, Mali, VideoGo dan Hiber; dengan `--full` flag Binder wajib
cocok termasuk `TF_DEFER_COMPLETE=0x80`. Tanpa `--full`, selisih flag
hanya dilaporkan. Pemeriksaan ini tidak menjalankan driver dan tidak
membuktikan ioctl atau payload runtime; hasil runtime tetap belum diuji.

### Iterasi modul saja (tanpa bangun ulang GKI)

Untuk perubahan isi sumber OOT dengan graf dan konfigurasi tetap,
gunakan [wrapper](#iterasi-single-boot-kernelsu-73) atau jalankan
langkah berikut pada lab manual, lalu lanjutkan ke M4 dengan work baru.

```bash
"$profil/tools/build/refresh-full-modules.sh" "$lab"
"$profil/build-full.sh" "$lab" modules
```

## Single Boot eksperimen M4

Sesudah `runtime`, [skrip M4](../../experiment/7.3/tools/single-boot/build-single-boot.sh)
menguji [seri Single Boot](../../experiment/7.3/patches/single-boot/series),
membangun `single_boot_dlkm.ko`, memeriksa tanda tangan PKCS#7 modul GKI
dan menautkan initramfs Zstd ke kernel.

```bash
"$profil/tools/single-boot/build-single-boot.sh" --experimental --with-kernelsu "$lab" "$work"
(cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
```

Hilangkan `--with-kernelsu` untuk varian standar saja. Gunakan
`--kernelsu-ramdisk PATH` untuk ramdisk khusus. Keduanya memakai
`Image.lz4` yang sama dengan batas Image mentah 115 MiB dan boot 64 MiB,
header v4 serta footer AVB `NONE`. Periksa hasil dengan [audit lokal](#verifikasi-lokal-m54).

| Berkas | Ramdisk luar |
|---|---|
| `boot-single-7.3-experimental-rama982.img` | Kosong |
| `boot-single-7.3-experimental-rama982-kernelsu.img` | [Ramdisk bawaan](../../experiment/7.3/ramdisk/kernelsu-ramdisk-7.3.lz4) berisi `init` dan `kernelsu.ko` versi 32769 |

Target firmware diambil dari [`firmware.env`](../../experiment/7.3/firmware.env)
dan tidak mengubah [`device.env`](../../devices/x6871/device.env). `.buildinfo`
kedua varian mencatat `device`, `product`, `model`, `firmware_target=165SP09`,
`firmware_build`, `firmware_op`, dan `firmware_incremental`; paket juga memuat
catatan distribusi `TARGET-FIRMWARE.txt`. Verifier paket menolak metadata target
yang hilang, perangkat salah, atau target berbeda. Pemeriksaan pra-instalasi
baca-saja tersedia lewat
[`check-preinstall.py`](firmware/165SP09/README.md#pemeriksaan-pra-instalasi) dan tidak
dipanggil otomatis oleh build; build tanpa perangkat tetap berjalan. Verifikasi
paket tidak membuktikan firmware ponsel, dan pemasangan manual lewat `fastboot`
tidak menjalankan pemeriksaan host.

Untuk repack, cocokkan `kernelsu.ko` dengan `vmlinux` memakai `check_symbol`.
Jalankan `python3 -B "$profil/tools/single-boot/pack.py" --repack-kernelsu "$work/M4-experimental"`.
Periksa kembali checksum dan audit lokal setelah pengemasan ulang.
Audit dan repack memerlukan image standar serta image KernelSU jika
`.buildinfo` mencatat varian itu. Ukuran setiap image harus sesuai dengan
`boot_bytes` dan `SHA256SUMS` harus mencakup seluruh isi paket.

Untuk prosedur awal M0–M5, profil pembanding dan diagnostik Gerrit
PS6 opsional (`ABI_PROVISIONAL`), lihat
[arsip milestone](../archive/7.3/BUILD-MILESTONES.md).

## Pemeriksaan khusus

Gunakan [matriks validasi](validation/README.md) untuk memilih uji dan menyiapkan variabel. Judul berikut mempertahankan rujukan lama.

### Simulasi Transsion UX

Lihat [Scheduler dan DVFS](subsystems/scheduler.md#simulasi-transsion-ux).

### Uji host tabel swap

Lihat [Memori, swap dan SLUB](subsystems/memory.md#uji-host-tabel-swap).

### Uji host VINTF

Lihat [pemeriksaan boot dan recovery](validation/boot.md#uji-host-vintf).

### Pemeriksaan scheduler dan DVFS

Lihat [Scheduler dan DVFS](subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs).

### Uji host MT6375 dan suhu kamera

Lihat [uji gabungan](validation/regression.md#uji-host-mt6375-dan-suhu-kamera).

### Uji present fence DRM v1

Lihat [Display, DRM dan panel](subsystems/display.md#uji-present-fence-drm-v1).

### Uji host penantian daya DRM v1

Lihat [Display, DRM dan panel](subsystems/display.md#uji-host-penantian-daya-drm-v1).

### Uji host teardown JPEG

Lihat [Kamera, JPEG dan flash](subsystems/camera.md#uji-host-teardown-jpeg).

### Uji host NoMount

Lihat [integrasi NoMount](NOMOUNT.md#uji-host-nomount).

### Uji host panel RM69220

Lihat [Display, DRM dan panel](subsystems/display.md#uji-host-panel-rm69220).

### Pemeriksaan firmware M6.1

Lihat [pemeriksaan boot dan recovery](validation/boot.md#pemeriksaan-firmware-m61).

### Laporan ABI M3

Lihat [kontrak ABI](ABI.md#laporan-abi-m3).
