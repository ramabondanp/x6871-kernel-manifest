<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Panduan Build dan Verifikasi X6871 di Linux 7.3

**Target seri baru adalah 165SP09.** Ikuti [rencana migrasi](sp09/PLAN.md)
dan [syarat firmware](sp09/README.md#sebelum-memasang) sebelum uji perangkat.
Build lokal dan audit ABI tidak memeriksa firmware yang terpasang di ponsel.

Gunakan [profil `full`](#profil-build-m3) untuk [sumber aktif](STATUS.md#fork-common).
Pada mesin baru, mulai dari [server sementara](#server-sementara). Pisahkan semua direktori dari 6.18-lts.

Untuk [setiap iterasi](#iterasi-single-boot-kernelsu-73), jalankan satu
perintah dari `ws`. Kedua image dan laporan audit memakai direktori tetap
`../out-7.3`. Ekspor hasil yang ingin disimpan sebelum build berikutnya.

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
Jalankan perintah berikut sebagai pengganti langkah `sync.sh` di atas,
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

Mode satu output [memakai ulang objek M3](STATUS.md#uji-relink-m3)
secara default, termasuk saat `--prepare-only`, `--auto` atau `--low-resource`.
Gunakan server dengan ruang untuk salinan objek GKI. Simpan laporan
pembanding di luar output sebelum berpindah alur. Dari `ws` jalankan

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
python3 -B "$profil/tools/build/verify-manifest.py" --full
"$profil/build-kernelsu.sh"
(cd ../out-7.3/work/M4-experimental && sha256sum -c SHA256SUMS)
```

Opsi `--reuse-gki` tetap diterima. Untuk membangun basis M4 terpisah,
gunakan `"$profil/build-kernelsu.sh" --no-reuse-gki`. Opsi `--ccache`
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
   untuk kedua varian sebelum mempertimbangkan migrasi ke fork.

### Uji cache compiler M3 ke M4

Opsi eksperimen `--ccache` memerlukan ccache 4.x.
Gunakan hanya untuk pengukuran pengembangan sampai kesetaraan build penuh
terverifikasi. Pada server baru, opsi ini mulai dari cache kosong.

```bash
"$profil/build-kernelsu.sh" --low-resource --ccache --development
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

## Simulasi Transsion UX

Dari root workspace Repo, gunakan lab `full` yang sudah diselaraskan
dengan pin aktif. Perubahan Binder satu arah membutuhkan pin device
yang memuat konsumennya. Siapkan sumber tanpa kompilasi kernel.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/build-kernelsu.sh" --prepare-only
lab=../out-7.3/lab
```

Siapkan Python 3 dengan `unicorn==2.1.4` dan `pyelftools==0.32`,
`ld.lld` serta compiler host dengan ASan dan UBSan. Arahkan `sp09`
ke direktori [dump 165SP09](sp09/SOURCES.md#dump-stock-per-rilis) yang
berisi `odm_dlkm/lib/modules/trans_sched.ko`. Untuk membandingkan kedua
firmware, atur juga `sp20` ke direktori dump 155SP20 dengan struktur
yang sama. Jika `sp20` kosong atau belum diatur, hanya 165SP09 yang diuji.

Jika mengikuti [langkah audit stock](sp09/SOURCES.md#ulangi-komparasi-di-server-lain),
ambil modul tersebut secara terpisah dari revisi masing-masing. Perintah
`git clone --no-checkout` di sana hanya menyiapkan repositori Git.

```bash
(
    set -euo pipefail
    modul=odm_dlkm/lib/modules/trans_sched.ko
    stock=("${sp09:?Tentukan direktori dump 165SP09}/$modul")
    if [[ -n ${sp20:-} ]]; then
        stock+=("$sp20/$modul")
    fi
    for cc in gcc clang; do
        python3 -B "$profil/tests/check-trans-sched.py" \
            "$lab/kernel_device_modules-7.3" "${stock[@]}" --cc "$cc"
    done
)
```

[Skrip](../../experiment/7.3/tests/check-trans-sched.py) menjalankan
jalur ioctl, callback Binder satu arah dan keputusan setelah VIP
di host dengan layanan kernel tiruan. Skrip memeriksa SHA-256 modul stock lalu mengeksekusi blok ARM64
terpilih di Unicorn tanpa memuat modul ke kernel. Lihat [hasil dan batas
uji](STATUS.md#transsion-ux) sebelum menilai [perilaku HAL](TRACKER.md#transsion-ux).

## Uji host tabel swap

[Seri swap](TRACKER.md#urutan-patch-swap) mengubah `common`. Siapkan
[lab uji host](../../experiment/7.3/tools/checks/check-swap.sh) di output
yang sama. Hilangkan `--prepare-only` untuk menjalankan build lengkap.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/build-kernelsu.sh" --prepare-only
"$profil/tools/checks/check-swap.sh" ../out-7.3/lab
```

Skrip mengompilasi fungsi alokasi dan pelepasan dari `mm/swapfile.c` dengan
`HOSTCC` (bawaan `cc`). Pembanding melepas hanya patch cadangan tabel di direktori
sementara. Gunakan [audit dengan acuan sebelumnya](#verifikasi-lokal-m54)
untuk meninjau selisih ABI setelah build.

## Iterasi Single Boot KernelSU 7.3

Dari root workspace Repo 7.3 (`ws`), atur `MANIFEST_ROOT` ke checkout
manifest. Biarkan skrip memilih job sesuai [batas server](#server-sementara).
[build-kernelsu.sh](../../experiment/7.3/build-kernelsu.sh)
menjalankan M3, pengemasan kedua image dan audit ABI lokal M5.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
out=../out-7.3
lab="$out/lab"
work="$out/work"
audit="$out/audit"
"$profil/build-kernelsu.sh"
cat "$work/M4-experimental/.buildinfo"
cat "$audit/report.json"
```

[Pengelola output](../../experiment/7.3/tools/build/output.py) mengunci
satu direktori untuk seluruh proses. Untuk memilih disk lain, berikan
satu jalur tetap sebagai argumen terakhir. Mulai dari direktori kosong
atau yang belum ada, di luar workspace dan manifest. Jangan simpan data
pribadi di `lab`, `work` atau `audit`. Skrip dapat menghapus ketiganya.
Direktori lama di luar output tetap tidak dibersihkan otomatis.

- `lab/` berisi salinan sumber, GKI dan modul M3. `--prepare-only`
  menyiapkan sumber untuk uji host di sini.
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
[syarat kandidat M6](PLAN.md#abi-lokal-x6871). Cocokkan
revisi di `.buildinfo` dengan [pin modul](../../experiment/7.3/full.lock).
Simpan hash di [STATUS.md](STATUS.md) dan salin paket yang ingin dipertahankan.
Hanya gunakan paket yang cocok dengan audit saat ini.

### Uji host VINTF

Untuk [bootloop Android 16](TRACKER.md#bootloop-vintf-android-16),
gunakan work M4 hasil build aktif. Kedua versi Android memakai image yang sama.
Mode aktif secara default dan dapat dimatikan dengan parameter kernel
`single_boot.vintf_uname_compat=0`. Opsi ini terpisah dari penyesuaian
`netbpfload`. Uji berikut mengambil fungsi dari salinan M4 setelah build.

```bash
"$profil/tests/check-vintf-uname.sh" "$work"
```

### Ekspor image boot

Setelah memenuhi [syarat uji lokal atau final](PLAN.md#abi-lokal-x6871), ekspor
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
"$profil/build-kernelsu.sh" --development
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
`--clean`. Lihat [contoh perpindahan dari EEVDF ke SLUB](STATUS.md#fork-common).

Saat pin, mode atau seri berubah, `--prepare-only` menyelaraskan sumber
dan menunda GKI sampai build lengkap berikutnya. Jika GKI atau tahap
`prepare` gagal, ulangi perintah build dengan output yang sama. Skrip
mengulang kedua tahap sebelum membangun modul. Perubahan lokal di
`lab/common` harus diselesaikan sebelum mengganti seri.

### Pemeriksaan scheduler dan DVFS

Setelah build di atas atau `build-full.sh "$lab" audit`, jalankan pemeriksaan
opsional ini dari workspace Repo yang sama.

```bash
"$profil/tools/checks/check-scheduler.sh" "$lab"
```

Skrip mencocokkan hash empat modul runtime dengan inventaris audit, memeriksa
simbol scheduler, EAS+, CPUFreq serta PELT, lalu membandingkan layout `rq`
GKI dengan tiga konsumen. Pemeriksaan ini memakai hasil `full` tanpa kompilasi.
Uji respons frekuensi dan migrasi tetap memerlukan [perangkat](../archive/7.3/SCHED-DVFS-D9.md#diagnostik-opsional).

Untuk diagnosis terpisah Task Turbo dan Binder, siapkan aturan DDK profil
`minimal` lebih dulu. Jalankan `"$profil/tools/checks/check-scheduler.sh" --m2 "$lab"`
agar objek diagnosis tersedia di `$lab/out`, lalu gunakan
[check-task-turbo.sh](../../experiment/7.3/tools/checks/check-task-turbo.sh) atau
[check-binder.sh](../../experiment/7.3/tools/checks/check-binder.sh) dengan argumen `"$lab"`.
Skrip Binder menguji simbol dan membandingkan hash KCFI sembilan
pasangan hook dan callback pada empat modul konsumen.
Contoh dalam arsip memakai lokasi skrip lama.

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
menunjuk biner lokal. Lihat [delapan pemeriksaan](PLAN.md#abi-lokal-x6871).

## Uji lokal dengan satu build

Satu build cukup untuk semua perubahan dan kandidat final 7.3.
Gunakan [alur Single Boot](#iterasi-single-boot-kernelsu-73) dengan pin,
toolchain dan daftar izin yang ditinjau. M3, M4 dan M5 adalah tahapan
dalam build yang sama. Untuk kandidat final gunakan Zstd 19 tanpa
`--development` atau `--ccache`.

- Periksa sumber, tanda tangan, CRC, dependensi, KCFI, UAPI dan
  [ABI lokal 8/8](#verifikasi-lokal-m54) pada paket aktif.
- Tinjau `audit/short.txt` dan `diagnostic` di laporan bila tersedia.
  Untuk perubahan khusus M4 pada basis yang sama, pastikan `stgdiff`
  identik dengan pembanding yang tersedia. Catat bila belum ada acuan.
- Jika verifikasi gagal, perbaiki penyebabnya sebelum uji perangkat.
  Catat hash dan batas uji tiap varian. Gunakan [salinan ekspor](#ekspor-image-boot)
  pada firmware target. Jangan flash paket mentah M4.
- Rilis publik tetap memerlukan **8/8 ABI resmi AOSP** dan
  [syarat promosi](PLAN.md#promosi-setelah-m8).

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
`M3.sha256` dalam paket berisi checksum manifest. [Seri lama](../../experiment/7.3/patches/common-7.3/series)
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

### Laporan ABI M3

Periksa modul terhadap kernel dan `Module.symvers` dari build yang sama.
Audit meliputi CRC, `vermagic`, KCFI, dependensi dan DWARF `struct rq`.
Laporan di `out_bazel_7.3/m2/` menyertakan selisih ekspor `stock` hanya
jika `Module.symvers` dan `include/config/kernel.release` di direktori
yang sama cocok dengan rilis AOSP pada `x-aosp-revision`.
Gunakan `STOCK_SYMVERS` untuk menunjuk `Module.symvers` dari build AOSP
terpisah. Keluaran `build.sh gki` pada fork tidak memenuhi syarat ini.
Laporkan ABI resmi **NOT RUN** selama acuan AOSP yang sesuai belum tersedia.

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
[`check-preinstall.py`](sp09/README.md#pemeriksaan-pra-instalasi) dan tidak
dipanggil otomatis oleh build; build tanpa perangkat tetap berjalan. Verifikasi
paket tidak membuktikan firmware ponsel, dan pemasangan manual lewat `fastboot`
tidak menjalankan pemeriksaan host.

Untuk repack, cocokkan `kernelsu.ko` dengan `vmlinux` memakai `check_symbol`.
Jalankan `python3 -B "$profil/tools/single-boot/pack.py" --repack-kernelsu "$work/M4-experimental"`.
Periksa kembali checksum dan audit lokal setelah pengemasan ulang.
Audit dan repack memerlukan image standar serta image KernelSU jika
`.buildinfo` mencatat varian itu. Ukuran setiap image harus sesuai dengan
`boot_bytes` dan `SHA256SUMS` harus mencakup seluruh isi paket.

## Uji host MT6375 dan suhu kamera

Setelah menyiapkan lab `full`, jalankan
[uji callback](../../experiment/7.3/tests/check-tcpc-camera.py)
dari workspace Repo.

```bash
python3 -B "$profil/tests/check-tcpc-camera.py" "$lab"
```

Skrip memerlukan Python 3 dan `HOSTCC` (bawaan `cc`). Uji ini mengambil
fungsi TCPC dan V4L2 dari lab dan menyimulasikan alarm, I²C dan runtime PM.
Lihat [batas uji](STATUS.md#mt6375-dan-suhu-kamera) serta
[perilaku acuan](TRACKER.md#mt6375-dan-suhu-kamera).

Uji kontrak PD dan pembersihan TCPC memakai lab yang sama:

```bash
python3 -B "$profil/tests/check-tcpc-lifecycle.py" "$lab"
```

Skrip memeriksa `explicit_contract`, cleanup `tcpc_device_unregister` yang
idempoten, serta pelepasan port parsial `rt_pd_manager`.

## Uji present fence DRM v1

Dari workspace Repo dengan lab `full` sesuai pin aktif, jalankan simulasi
antrean dengan compiler host dan pthreads.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
python3 "$profil/tests/check-fence.py" "$lab"
```

Setelah audit dan boot pada X6871 165SP09, gunakan [konfigurasi 15 detik](../../experiment/7.3/tests/fence.pbtxt)
untuk membandingkan animasi launcher 120 Hz dan satu siklus OFF → DOZE → ON.
Event `mtk_drm/mtk_drm_fence` hanya aktif ketika diminta.

```bash
adb shell perfetto --txt -c - -o /data/misc/perfetto-traces/x6871-fence.pftrace < "$profil/tests/fence.pbtxt"
adb pull /data/misc/perfetto-traces/x6871-fence.pftrace
```

Untuk mode racing, hubungkan `mml_submit` dan `mml_wake` lewat indeks
fence job sebelumnya pada CRTC yang sama. Nilai `result` masing-masing
mencatat mode dan galat callback. Ukur `mml_wait` hingga `mml_wait_end`
pada fence masuk sebelum `commit_lock`. Nilai pertama menunjukkan flag
flush awal dan nilai terakhir menunjukkan hasil wait.

Periksa hasil impor di Trace Processor. Bila event kosong, periksa
`ftrace_setup_errors` dan dukungan tracefs pada image tersebut.

```sql
SELECT ts, utid, extract_arg(arg_set_id, 'stage') AS stage,
       extract_arg(arg_set_id, 'crtc_mask') AS mask,
       extract_arg(arg_set_id, 'fence') AS fence,
       extract_arg(arg_set_id, 'result') AS result
FROM ftrace_event WHERE name = 'mtk_drm_fence' ORDER BY ts LIMIT 100;
```

Cocokkan mask 1 dan indeks fence valid, lalu batasi per transaksi.
Indeks dapat berulang. Abaikan `4294967295` saat mencari pelepasan.
Token FrameTimeline dan nomor file descriptor memiliki ruang nomor sendiri.

| Interval | Arti |
|---|---|
| `submit` → `callback` | Waktu dari sebelum flush asinkron hingga callback CPU, termasuk pengiriman, eksekusi CMDQ dan latensi IRQ. |
| `callback` → `worker` | Publikasi, antrean dan penjadwalan. Cocokkan dengan `sched_waking` serta `sched_switch`. Callback ganda dapat terlihat sebelum penyaringan. |
| `worker` → `release` | Pelepasan yang benar-benar memajukan timeline. Kolom `result` berisi besar kenaikan. Pada callback dan worker kolom ini berisi kode CMDQ. |
| `commit_lock` → `commit_locked` → `pm_wait_end` | Waktu mengambil lock global dan waktu hingga penantian PM selesai. Periksa hasil PM dan pasangan `crtc_lock` → `crtc_locked` per CRTC. |
| `worker_lock` → `worker_locked` → `worker_crtc_locked` | Pisahkan penantian lock global dan CRTC di worker. Cocokkan dengan `commit_unlock` dan `worker_unlock`. |

## Uji host penantian daya DRM v1

Uji penantian `kernel_pm` memakai lab `full` sesuai pin aktif:

```bash
python3 -B "$profil/tests/check-drm-pm.py" "$lab"
```

Skrip mengekstrak helper penantian dari header DRM dan menguji resume
normal, terlambat, timeout, sinyal serta shutdown. Ia juga memeriksa
bahwa abort commit terjadi sebelum `flush_work` dan melepas prepared
planes, wakelock dilacak per CRTC, serta submit MML gagal sebelum alokasi.
Lihat [batas uji](STATUS.md#present-fence-drm-v1) dan
[temuan 165SP09](TRACKER.md#penantian-daya-drm-165sp09).

## Uji host teardown JPEG

Skrip mengambil fungsi JPEG langsung dari salinan sumber perangkat dan
menyimulasikan probe gagal, shutdown, remove dan remove berulang:

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
lab=../out-7.3/lab
python3 -B "$profil/tests/check-jpeg.py" "$lab/kernel_device_modules-7.3"
```

Skrip memerlukan GCC dan Clang di host serta direktori sementara di
`TMPDIR` atau `~/tmp`. Lihat [temuan 165SP09](TRACKER.md#pemulihan-resource-jpeg-165sp09).

## Uji host NoMount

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

Lihat [panduan NoMount](NOMOUNT.md) untuk penggunaan dan batas uji.

## Uji host panel RM69220

Dari `ws`, jalankan uji ini pada lab `full` setelah persiapan sumber.
Uji memerlukan Python 3 dan compiler C di host.

```bash
python3 "$profil/tests/check-display.py" "$lab"
```

Uji memeriksa urutan panggilan DSI dan Iris di sumber. Hash tabel
inisialisasi dan alpha yang dipakai pada SP20 juga cocok dengan modul
panel [165SP09](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310)
dengan SHA-256 `ba936046ba1ea4530a9df69f4e8db7dabfd03e7e5a1d462f74ee12d4926c9646`.
Simulasi C memeriksa sysfs, notifikasi, mode awal, callback DSI,
kecerahan, FOD, AOD, kedua urutan bangun dan regulator.

Setelah boot pada 165SP09, baca ketiga node tanpa memaksa status panel.

```bash
adb shell cat /sys/kernel/tran_display/lcm_name
adb shell cat /sys/kernel/tran_display/lcm_dimming_state
adb shell cat /sys/kernel/tran_display/lcm_doze_backlight
```

Nama yang diharapkan adalah `rm69220_fhdp_dsi_vdo_dsc_csot_csot_144hz_x6871`.
Cek log ColorDisplayService jika nama kosong atau koefisien cadangan
masih dipilih. Nilai awal `dimming status:100` juga dapat muncul setelah
permintaan diproses. Satu pembacaan tidak membuktikan aktivitas HDR.
Kedua string mengikuti format stock tanpa baris baru di akhir.

Tabel doze seharusnya berisi `lcm_doze_backlight:3;5;7;27;`. Periksa bahwa
SystemUI membaca tiga level. Bandingkan AOD dalam kondisi gelap dan terang,
kemudian uji bangun lewat tombol daya dan FOD. Cocokkan permintaan LED
dengan [pemetaan AOD](TRACKER.md#aod-terlalu-redup).

## Pemeriksaan firmware M6.1

Jalankan tes host berikut setelah menyiapkan lab. Ketiga uji terakhir
memakai sumber pada lab `full`. Jalankan dari `ws`.

```bash
(cd "$MANIFEST_ROOT" && python3 -B -m unittest discover -s tests)
python3 "$profil/tests/check-init.py" "$lab"
python3 "$profil/tests/check-defer.py" "$lab"
python3 "$profil/tests/check-firmware.py" "$lab/common"
```

Perintah diagnostik cepat di TWRP melalui ADB bila memeriksa firmware/input:

```bash
adb shell uname -r
adb shell cat /sys/module/firmware_class/parameters/path
adb shell 'ls -l /odm/firmware/goodix* /vendor/firmware/goodix* /odm/firmware/haptic_ram.bin /vendor/firmware/haptic_ram.bin'
adb shell cat /proc/bus/input/devices
```

Untuk prosedur awal M0–M5, profil pembanding dan diagnostik Gerrit
PS6 opsional (`ABI_PROVISIONAL`), lihat
[arsip milestone](../archive/7.3/BUILD-MILESTONES.md).
