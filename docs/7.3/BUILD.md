<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Panduan Build dan Verifikasi X6871 di Linux 7.3

**Target seri baru adalah 165SP09.** Ikuti [rencana migrasi](sp09/PLAN.md)
dan [syarat firmware](sp09/README.md#sebelum-memasang) sebelum uji perangkat.
Build lokal dan audit ABI tidak memeriksa firmware yang terpasang di ponsel.

Gunakan [profil `full`](#profil-build-m3) untuk [sumber aktif](STATUS.md#present-fence-drm-v1).
Pada mesin baru, mulai dari [server sementara](#server-sementara). Pisahkan semua direktori dari 6.18-lts.

Perubahan sumber atau `BUILD.bazel` modul diselaraskan ke lab yang ada:
tahap `prepare` dijalankan ulang bila graf MGK berubah, lalu Kbuild
dilanjutkan secara inkremental dengan GKI yang sama. Gunakan direktori
lab dan work baru hanya bila pin atau patch `common`, konfigurasi GKI,
toolchain atau akhiran rilis berubah.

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
"$profil/build-kernelsu.sh" --auto ../lab ../work ../audit
(cd ../work/M4-experimental && sha256sum -c SHA256SUMS)
```

[Sinkronisasi](../../experiment/7.3/sync.sh) memeriksa pin 52 proyek,
mengaktifkan checkout parsial Clang dan menjalankan setup. Gunakan
`--full-clang` bila memerlukan semua versi Clang. Checkout parsial
mengurangi ruang ekstraksi. Unduhan Git masih mencakup objek proyek
Clang pada revisi tersebut.

`--auto` adalah default. [Pengatur job](../../experiment/7.3/tools/build/resources.py)
memakai CPU affinity dan kuota cgroup, serta nilai terkecil antara RAM host
dan batas cgroup. Batas otomatis tetap empat job. Pada mesin dengan paling
banyak empat CPU atau RAM sampai 9 GiB, skrip membatasi paralelisme Bazel
dan heap JVM. `--low-resource` menerapkan batas tersebut juga pada host besar.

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

Build pertama tanpa `--incremental` menghasilkan kedua varian dari satu
kernel dan tetap menjalankan audit M3 serta M5. Untuk pengembangan, tambahkan
`--development` agar Zstd memakai level 10. Gunakan level 19 untuk pembanding
akhir. Jika masih akan mengulang build di mesin yang sama, sertakan
`--incremental` sejak build pertama agar M4 menyimpan rekaman cache.
Ikuti [verifikasi dan ekspor](#ekspor-image-boot) sebelum uji perangkat.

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

### Uji cache compiler M3 ke M4

Opsi eksperimen `--ccache` memerlukan ccache 4.x, lab dan work baru.
Gunakan hanya untuk pengukuran pengembangan sampai kesetaraan build penuh
terverifikasi. Pada server baru, opsi ini mulai dari cache kosong.

```bash
"$profil/build-kernelsu.sh" --low-resource --ccache --development ../lab-cc ../work-cc ../audit-cc
```

Kleaf di lab memakai [salinan aturan lokal](../../experiment/7.3/tools/build/compiler-cache.sh)
untuk action KernelBuild. M4 memakai [wrapper Clang](../../experiment/7.3/tools/build/cache-clang.sh)
yang sama untuk objek C dalam tree. Setiap kompilasi membaca ulang header
melalui preprocessor. Kbuild menyimpan kedua direktori output terpisah.
Cache di lab memiliki target ukuran 4 GB. Jangan menyalin cache ini ke
server lain. Gunakan lab dan work baru tanpa `--ccache` untuk kontrol.

Bandingkan jumlah hit setelah M3 dan M4, waktu `M4.base`, waktu total dan
pemakaian RAM pada mesin sekelas dengan pin dan level Zstd yang sama.
Periksa ABI lokal 8/8, `stgdiff`, CRC, KCFI dan tanda tangan per build.
Jalur debug dan sertifikat dapat berbeda. Gunakan
[build independen](#uji-lokal-dengan-satu-build) sesuai cakupan perubahan.

## Simulasi Transsion UX

Dari root workspace Repo, gunakan lab `full` yang sudah diselaraskan
dengan pin aktif. Perubahan Binder satu arah membutuhkan pin device
yang memuat konsumennya. Gunakan direktori lab, work dan audit baru
untuk build pertama setelah seri `common` berubah. Siapkan lab simulasi
dengan perintah berikut.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
lab=../lab-trans-sched-oneway
"$profil/prepare-full.sh" "$lab"
```

Siapkan Python 3 dengan `unicorn==2.1.4` dan `pyelftools==0.32`,
`ld.lld` serta compiler host dengan ASan dan UBSan. Arahkan `sp09`
ke direktori [dump 165SP09](sp09/SOURCES.md#dump-stock-per-rilis) yang
berisi `odm_dlkm/lib/modules/trans_sched.ko`. Untuk perbandingan opsional,
arahkan `sp20` ke direktori dump 155SP20 dengan struktur yang sama.

Jika mengikuti [langkah audit stock](sp09/SOURCES.md#ulangi-komparasi-di-server-lain),
ambil modul tersebut secara terpisah dari revisi masing-masing. Perintah
`git clone --no-checkout` di sana hanya menyiapkan repositori Git.

```bash
for cc in gcc clang; do
    python3 -B "$profil/tests/check-trans-sched.py" \
        "$lab/kernel_device_modules-7.3" \
        "$sp09/odm_dlkm/lib/modules/trans_sched.ko" \
        "$sp20/odm_dlkm/lib/modules/trans_sched.ko" --cc "$cc" || break
done
```

[Skrip](../../experiment/7.3/tests/check-trans-sched.py) menjalankan
jalur ioctl, callback Binder satu arah dan keputusan setelah VIP
di host dengan layanan kernel tiruan. Skrip memeriksa SHA-256 modul stock lalu mengeksekusi blok ARM64
terpilih di Unicorn tanpa memuat modul ke kernel. Lihat [hasil dan batas
uji](STATUS.md#transsion-ux) sebelum menilai [perilaku HAL](TRACKER.md#transsion-ux).

## Uji host tabel swap

[Seri swap](TRACKER.md#urutan-patch-swap) mengubah `common`. Untuk build
pertama dari lab yang memakai seri sebelumnya, gunakan tiga direktori
baru dari root workspace Repo.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/build-kernelsu.sh" ../lab-swap-reserve ../work-swap-reserve ../audit-swap-reserve
```

Untuk [uji host](../../experiment/7.3/tools/checks/check-swap.sh) saja,
gunakan lab terpisah tanpa build kernel.

```bash
"$profil/prepare-full.sh" ../lab-swap-reserve-host
"$profil/tools/checks/check-swap.sh" ../lab-swap-reserve-host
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
lab=../lab-rm69220
work=../work-rm69220
"$profil/build-kernelsu.sh" --incremental "$lab" "$work" ../audit-rm69220-01
(cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
cat "$work/M4-experimental/.buildinfo"
```

Gunakan tiga direktori baru untuk build awal. Pastikan `report.json` di
direktori audit menunjukkan **8/8 lokal**. Sebelum uji perangkat, ikuti
[syarat kandidat M6](PLAN.md#abi-lokal-x6871). Cocokkan
revisi di `.buildinfo` dengan [pin modul](../../experiment/7.3/full.lock).
Simpan hash di [STATUS.md](STATUS.md) dan salin paket yang ingin dipertahankan.
Build berikutnya mengganti `M4-experimental` setelah verifikasi paket.

### Uji host VINTF

Untuk [bootloop Android 16](TRACKER.md#bootloop-vintf-android-16),
gunakan work M4 baru. Kedua versi Android memakai image yang sama.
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
python3 "$profil/tools/single-boot/export-boot.py" "$work" ../audit-rm69220-01 ../unduhan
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
Gunakan lab dan work yang sama serta
**direktori audit baru**. Jalankan dari shell dan workspace yang sama.

```bash
"$profil/build-kernelsu.sh" --incremental --development \
    "$lab" "$work" ../audit-rm69220-02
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

Lab tanpa ccache dari dua revisi penjadwalan sebelumnya tetap bisa
dipakai bila input dasar MGK lainnya cocok. Perubahan graf tetap memicu
`prepare`. Setelah pembaruan skrip relink, gunakan work M4 baru.

| Kondisi | Tindakan |
|---|---|
| Isi sumber atau `BUILD.bazel` modul berubah | Skrip menyelaraskan lab ke `full.lock`, menjalankan ulang `prepare` bila graf MGK berubah, lalu Kbuild inkremental dari `objects` sampai `runtime`. |
| Dasar M4 sama | Pakai ulang Kbuild dan trigger yang terverifikasi. Staging memeriksa hash sebelum memakai ulang modul. Depmod, tanda tangan dan CRC tetap diperiksa. |
| Isi, nama, mode berkas staging dan level Zstd sama | Lewati kompresi serta relink. Pengemasan tetap membuat salt AVB baru. Bandingkan `Image.lz4`, initramfs dan ramdisk untuk memeriksa isi. |
| Hanya ramdisk KernelSU berubah | Lakukan [repack](#single-boot-eksperimen-m4) setelah memeriksa kompatibilitas. |
| Seri M4 atau trigger berubah, cache M4 rusak, atau pembaruan cache terputus | Gunakan work baru. [Rekaman cache](../../experiment/7.3/tools/single-boot/m4cache.py) dibuat ulang setelah pengemasan berhasil. |
| Pin atau patch common, konfigurasi GKI, toolchain atau akhiran rilis berubah | Gunakan lab dan work baru. Ini termasuk perubahan [`device.env`](../../devices/x6871/device.env), urutan overlay dan jalur patch dalam `series`. |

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
Contoh dalam arsip memakai lokasi skrip lama.

## Verifikasi lokal M5.4

`build-kernelsu.sh` menjalankan tahap ini otomatis. Untuk build manual atau
diagnostik tambahan, gunakan direktori laporan baru dan pasangan
lab/work dari build yang sama.

```bash
"$profil/tools/abi/audit-m5.sh" --local "$lab" "$work" ../audit-manual
```

Saat pin, konfigurasi atau seri patch common berubah, tambahkan
`../audit-lama/candidate.stg` sebagai argumen terakhir. Tinjau `short.txt`
dari `stgdiff`. Simpan `full.stg`, `candidate.stg`, `report.json`, `private.txt`
dan `cfi.txt`. [audit-m5.sh](../../experiment/7.3/tools/abi/audit-m5.sh)
memanggil `build.sh stg` jika diperlukan. `STG` dan `STGDIFF` dapat
menunjuk biner lokal. Lihat [delapan pemeriksaan](PLAN.md#abi-lokal-x6871).

## Uji lokal dengan satu build

Untuk uji perangkat selama iterasi **khusus patch Single Boot**, gunakan
lab M3 yang sudah lulus audit dan work M4 baru. Jalankan secara berurutan.
Tahap ini memakai kembali hasil build GKI dan modul M3.

```bash
work=../work-lokal-baru
audit=../audit-lokal-baru
"$profil/tools/single-boot/build-single-boot.sh" --experimental --with-kernelsu "$lab" "$work"
"$profil/tools/abi/audit-m5.sh" --local "$lab" "$work" "$audit" "$audit_lama/candidate.stg"
(cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
```

- Tetapkan `profil`, `lab` dan `audit_lama` ke profil, lab dan laporan
  pembanding yang sudah lulus 8/8. Pastikan pin, seri M3, konfigurasi,
  toolchain, modul sumber, kunci dan daftar izin sama.
- Periksa selisih sumber M4 dan modul yang dikemas. Jalankan uji host
  yang relevan. Wajib lulus audit statis, tanda tangan, CRC, dependensi,
  UAPI dan **8/8 lokal** pada paket ini. Hasil `stgdiff` harus identik.
- Catat hash dan batas uji tiap varian. Gunakan [salinan ekspor](#ekspor-image-boot)
  hanya untuk uji lokal pada firmware target. Jangan flash paket mentah M4.
- Jika verifikasi gagal, hentikan dan perbaiki penyebabnya. Jika acuan
  belum ada atau cakupan berubah, gunakan jalur build independen.
  Semua kandidat final tetap memerlukan M5.6.

## Build independen M5.6

Untuk [kandidat final M6](PLAN.md#abi-lokal-x6871) dan
[seri final sebelum promosi](PLAN.md#promosi-setelah-m8), pakai tiga
direktori baru dengan pin, patch dan allowlist yang sama. Hilangkan
`--incremental` dan `--development`.

```bash
(cd "$profil/abi/x6871" && sha256sum -c SHA256SUMS)
"$profil/build-kernelsu.sh" ../full-clean ../single-clean ../audit-clean
(cd ../single-clean/M4-experimental && sha256sum -c SHA256SUMS)
```

Bandingkan `candidate.stg` kedua build dengan `stgdiff` dan catat hasilnya.
Verifikasi tanda tangan modul GKI dengan sertifikat setiap build karena
Kleaf membuat sertifikat baru.

## Sinkronisasi pertama

Gunakan Linux x86-64 dengan Git, Python 3.9+, Bash, Perl, `tar`, `rsync`,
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
| `stock` | GKI AOSP 7.3 pada pin M1 tanpa patch lokal | Acuan ekspor dan ABI kernel AOSP (bukan firmware bawaan X6871). |
| `minimal` | GKI acuan dan graf modul minimum M2 (`build.sh`) | Pembanding modul saat menelusuri regresi (lihat [`BUILD-MILESTONES.md`](../archive/7.3/BUILD-MILESTONES.md)). |
| `full` | Salinan terisolasi `common` + seri patch `common-7.3` + modul OOT [`full.lock`](../../experiment/7.3/full.lock) | **Target utama X6871.** Bangun kernel dan modul dalam satu set konsisten. |

Jangan pernah menerapkan patch pada checkout utama `common` atau mencampur
keluaran M1 dengan modul `full`.

### Seri patch dan pembaruan pin

[prepare-full.sh](../../experiment/7.3/prepare-full.sh) membuat salinan
terisolasi dan menguji penerapan serta pelepasan [seri common](../../experiment/7.3/patches/common-7.3/series).
Catat asal commit atau Change-Id, dependensi, alasan dan syarat pelepasan.
Bila pin berubah, uji pada salinan bersih. Tinjau patch yang sudah masuk
upstream dan hentikan proses bila ada konflik. Lakukan [diagnostik STG](#verifikasi-lokal-m54).

Commit perubahan driver di cabang `x6871-android18-7.3` repo modul.
Ikuti [alur modul](../../experiment/7.3/MODULES.md) untuk memperbarui
commit dan tree di `full.lock`. Pertahankan DTB dan DTBO stock.

### Laporan ABI M3

Periksa modul terhadap kernel dan `Module.symvers` dari build yang sama.
Audit meliputi CRC, `vermagic`, KCFI, dependensi dan DWARF `struct rq`.
Laporan di `out_bazel_7.3/m2/` menyertakan selisih ekspor `stock` hanya
jika keluaran `build.sh gki` tersedia untuk rilis yang sesuai.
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
(cd "$profil/patches/common-7.3" && sha256sum -c "$OLDPWD/$lab/SHA256SUMS")
for tahap in gki prepare modules; do
    "$profil/build-full.sh" "$lab" "$tahap"
done
```

| Tahap | Hasil |
|---|---|
| `gki` | Tiga target Kleaf. Rilis `full` dan `vermagic` memakai `7.3.x-android18-0-g<sha12>-x6871-rama982-4k`. |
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
lab=../lab-sp09-0
python3 -B "$profil/tests/check-jpeg.py" "$lab/kernel_device_modules-7.3"
```

Skrip memerlukan GCC dan Clang di host serta direktori sementara di
`TMPDIR` atau `~/tmp`. Lihat [temuan 165SP09](TRACKER.md#pemulihan-resource-jpeg-165sp09).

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
