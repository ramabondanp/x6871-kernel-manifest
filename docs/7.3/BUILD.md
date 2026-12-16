<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Panduan Build dan Verifikasi X6871 di Linux 7.3

Diperbarui: 2026-12-16 (UTC)

Panduan ini mencakup alur operasional aktif untuk membangun **profil `full`**,
mengemas **Single `boot.img` 7.3**, dan memverifikasi **ABI lokal 8/8**.
- Status uji perangkat terkini dan hash image rujukan: [`STATUS.md`](STATUS.md)
- Isu aktif dan patch kompatibilitas sementara: [`TRACKER.md`](TRACKER.md)
- Arsip prosedur milestone M1–M2 (GKI/objek), uji per subsistem M3.1–M3.6,
  pembekuan acuan M5.2–M5.3, audit M5.5, dan pembanding Gerrit PS6:
  [`BUILD-MILESTONES.md`](../archive/7.3/BUILD-MILESTONES.md)
- Profil stabil harian 6.18-lts: [`docs/guides/BUILD.md`](../guides/BUILD.md)

## Sinkronisasi pertama

Gunakan Linux x86-64 dengan Git, Python 3.9+, Bash, Perl, `tar`, `rsync`,
`readelf`, `zstd`, OpenSSL, dan Android Repo di `PATH` (diuji dengan Repo 2.74.1).
Jalankan dari root `x6871-kernel-manifest`. Buat ruang kerja terpisah dari 6.18;
jangan menyalin prebuilt atau cache dari workspace 6.18.

```bash
set -e
profil="$PWD/experiment/7.3"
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
repo sync -n -c -j4 --no-clone-bundle --no-tags --fail-fast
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
repo sync -l -j4 --fail-fast
python3 "$profil/tools/verify-manifest.py" --ws "$PWD"
repo manifest -r -o ../locked.xml
repo status
```

## Memeriksa baseline

[`verify-manifest.py`](../../experiment/7.3/tools/verify-manifest.py) mencocokkan
52 proyek pada manifest aktif dan `repo manifest -r` terhadap
[`local_manifest-7.3.xml`](../../experiment/7.3/local_manifest-7.3.xml).
Simpan `locked.xml` di luar Git manifest. Pastikan checkout utama `common`
tetap bersih (`repo status` kosong) dan tidak ada `prebuilts/rust-toolchain/linux-x86`.

## Profil build M3

| Profil | Sumber dan keluaran | Kegunaan |
|---|---|---|
| `stock` | GKI AOSP 7.3 pada pin M1 tanpa patch lokal | Acuan ekspor dan ABI kernel AOSP (bukan firmware bawaan X6871). |
| `minimal` | GKI acuan dan graf modul minimum M2 (`build.sh`) | Pembanding modul saat menelusuri regresi (lihat [`BUILD-MILESTONES.md`](../archive/7.3/BUILD-MILESTONES.md)). |
| `full` | Salinan terisolasi `common` + seri patch `common-7.3` + modul OOT [`full.lock`](../../experiment/7.3/full.lock) | **Target utama X6871.** Bangun kernel dan modul dalam satu set konsisten. |

Jangan pernah menerapkan patch pada checkout utama `common` atau mencampur
keluaran M1 dengan modul `full`.

### Seri patch dan pembaruan pin

[`prepare-full.sh`](../../experiment/7.3/prepare-full.sh) menyiapkan salinan
terisolasi `common` dan kedua repo modul (`device` + `vendor`) sesuai
[`full.lock`](../../experiment/7.3/full.lock) tanpa mengubah cabang kerja di
workspace utama:

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/prepare-full.sh" ../full-73
(cd "$profil/patches/common-7.3" && sha256sum -c "$OLDPWD/../full-73/SHA256SUMS")
```

Skrip menerapkan [`patches/common-7.3/series`](../../experiment/7.3/patches/common-7.3/series),
membalik urutan untuk menguji pelepasan bersih, lalu menerapkannya kembali ke
indeks Git salinan. Patch Single Boot diterapkan terpisah saat pengemasan.
Seri aktif berisi 11 patch; patch sementara serialisasi `scripts_unifdef`
beserta syarat pelepasannya ada di
[`KBUILD.md`](../../experiment/7.3/patches/common-7.3/KBUILD.md).

Aturan perawatan seri patch dan pin:
1. Catat SHA dasar, asal commit, Change-Id/patch set Gerrit (jika ada),
   dependensi, alasan, dan kondisi pelepasan pada README subsistem terkait.
2. Saat pin `common` berubah, uji ulang seri secara berurutan pada salinan
   bersih; bedakan patch yang masih perlu, sudah masuk upstream, atau konflik,
   dan hentikan penerapan bila terjadi konflik. Jalankan juga diagnostik
   `stgdiff` terhadap `candidate.stg` build sebelumnya (lihat
   [verifikasi lokal M5.4](#verifikasi-lokal-m54)) dan tinjau selisihnya.
3. Commit perubahan modul langsung di cabang `x6871-android18-7.3` repo device
   atau vendor, lalu perbarui [`full.lock`](../../experiment/7.3/full.lock)
   (lihat [`MODULES.md`](../../experiment/7.3/MODULES.md)).

### Laporan ABI M3

- **Lokal:** bandingkan seluruh modul `full` terhadap kernel dan `Module.symvers`
  dari build yang sama, serta periksa CRC, `vermagic`, KCFI, layout `struct rq`,
  kecocokan dump STG dengan ekspor/symvers build, dan cakupan impor terhadap
  daftar KMI build + allowlist `x6871.raw`. Selisih `stock` vs `full` dilaporkan
  bila `build.sh gki` sudah pernah dijalankan.
- **Upstream:** bandingkan dengan `gki/aarch64/abi.stg` resmi AOSP untuk cabang,
  KMI, arsitektur, dan ukuran halaman yang sesuai. Selama referensi resmi belum
  tersedia di pin, catat ABI resmi **NOT RUN**; pembanding Gerrit PS6 dilaporkan
  terpisah hanya sebagai diagnosis.

## Integrasi M3.5

Jalankan dari root workspace 7.3 setelah `prepare-full.sh` lulus:

`JOBS` mengikuti jumlah CPU dan memori mesin. Contoh di bawah memakai `24`
untuk mesin 96 vCPU (build D3); mesin 2 vCPU dapat memakai `4`.

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
lab=../full-73
export JOBS=24
"$profil/prepare-full.sh" "$lab"
for tahap in gki prepare objects in-tree link runtime audit; do
    "$profil/build-full.sh" "$lab" "$tahap"
done
```

Tahap `audit` tidak mewajibkan GKI `stock` dibangun lebih dulu. Jika
`ws/bazel-bin/common/kernel_aarch64/Module.symvers` tersedia (misalnya setelah
`build.sh gki` sekali jalan), laporan menyertakan selisih ekspor `stock` vs
`full`; bila tidak ada, selisih tersebut dilewati dan dicatat di laporan.

Ringkasan tahap [`build-full.sh`](../../experiment/7.3/build-full.sh):
- `gki` — bangun 3 target Kleaf GKI dari salinan ber-patch (`-dirty-4k`).
- `prepare` — siapkan workspace MGK terpisah dan aturan DDK graf `user`.
- `objects` — kompilasi seluruh objek OOT memakai `KERNELRELEASE` GKI eksperimen.
- `in-tree` — bangun modul in-tree MGK dengan `KBUILD_MIXED_TREE`.
- `link` — tautkan modul OOT terhadap ekspor `vmlinux` + in-tree (`modpost` wajib bersih).
- `runtime` — tautkan ulang hanya modul pilihan X6871 ke `m2/device` (dipisah dari varian SoC lain di `m2/obj`).
- `audit` — jalankan [`verify-full.py`](../../experiment/7.3/tools/verify-full.py) (CRC, `vermagic`, dependensi, DWARF `struct rq`, KCFI) dan tulis laporan di `out_bazel_7.3/m2/`; selisih GKI `stock` opsional.

### Iterasi modul saja (tanpa bangun ulang GKI)

Bila hanya commit modul OOT yang berubah dan pin/patch `common` tetap, lab
`full` yang sudah ada dapat digunakan ulang. Penyelarasan checkout modul,
`revisions`, dan revisi project modul di `manifest.xml` dilakukan oleh
[`refresh-full-modules.sh`](../../experiment/7.3/tools/refresh-full-modules.sh):

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
export JOBS=24
"$profil/tools/refresh-full-modules.sh" ../full-d3
for tahap in objects in-tree link runtime; do
    "$profil/build-full.sh" ../full-d3 "$tahap"
done
```

Tahap `gki` dan `prepare` tidak diulang. GKI hanya perlu dibangun ulang bila
pin/patch `common`, konfigurasi GKI, atau aturan MGK berubah; dalam hal itu
gunakan lab baru dari `prepare-full.sh`. Jika perubahan modul mengubah
Kbuild/target MGK, jalankan ulang tahap `prepare` sebelum `objects`. Build
inkremental tetap wajib lulus `audit` (dipanggil `build-single-boot.sh`) dan
`audit-m5.sh --local`; syarat build independen bersih M5.6 sebelum promosi
tidak berubah.

`build.sh stg` (otomatis dipanggil `audit-m5.sh` bila perlu) membangun biner
`stg` dan `stgdiff` Kleaf di output workspace untuk audit ABI lokal.

## Single Boot eksperimen M4

Jalankan dari root workspace 7.3 memakai hasil [`build-full.sh`](#integrasi-m35)
yang sudah lulus `audit`:

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
# Opsional untuk pembanding diagnostik Gerrit PS6 (tidak wajib):
# export ABI_PROVISIONAL=/path/ke/ps6.stg
"$profil/tools/build-single-boot.sh" --experimental ../full-73 ../single-73
# Tambahkan --with-kernelsu (memakai ramdisk/kernelsu-ramdisk-7.3.lz4) atau
# --kernelsu-ramdisk <path> untuk sekaligus mengemas varian KernelSU:
# "$profil/tools/build-single-boot.sh" --experimental --with-kernelsu ../full-73 ../single-73
(cd ../single-73/M4-experimental && sha256sum -c SHA256SUMS)
```

[`build-single-boot.sh`](../../experiment/7.3/tools/build-single-boot.sh)
menerapkan [`patches/single-boot/series`](../../experiment/7.3/patches/single-boot/series)
pada salinan terisolasi (uji apply/unapply), membangun pemicu `single_boot_dlkm.ko`,
memvalidasi modul + tanda tangan PKCS#7 GKI ([`verify-single-boot.py`](../../experiment/7.3/tools/verify-single-boot.py)),
melakukan relink `Image` dengan initramfs Zstandard tertanam, lalu mengemas
`boot-single-7.3-experimental-rama982.img` (64 MiB, header v4, ramdisk luar 0 byte,
footer AVB `NONE`) melalui [`pack.py`](../../experiment/7.3/tools/pack.py).
Bila `--with-kernelsu` (atau `--kernelsu-ramdisk <path>`) diberikan, `pack.py`
turut mengemas `boot-single-7.3-experimental-rama982-kernelsu.img` dari
`Image.lz4` yang sama memakai
[`experiment/7.3/ramdisk/kernelsu-ramdisk-7.3.lz4`](../../experiment/7.3/ramdisk/kernelsu-ramdisk-7.3.lz4)
(berisi `init` dan `kernelsu.ko` versi `32769`). Pada promosi pin
`3006a2e4ab01` tidak ada perubahan source KernelSU; ramdisk existing tetap
dipakai dan `kernelsu.ko` lolos `check_symbol` terhadap `vmlinux` baru.
Hal yang sama berlaku pada migrasi pin LTS `01edf3f5566f` (7.3.5):
`kernelsu.ko` existing lolos `check_symbol` terhadap `vmlinux` 7.3.5 dan
ramdisk existing dipakai tanpa rebuild.
`ksuinit` menyesuaikan vermagic/relokasi simbol saat boot; bangun ulang
ramdisk hanya bila source KernelSU berubah.
Untuk mengemas ulang hanya varian KernelSU dari direktori `M4-experimental` yang
sudah ada tanpa relink ulang, jalankan
`python3 -B "$profil/tools/pack.py" --repack-kernelsu ../single-73/M4-experimental`.
DTB dan DTBO stock tidak diubah.

> **Catatan iterasi cepat:** saat hanya mengubah patch di `single-boot/series`
> tanpa perubahan simbol GKI/OOT, relink inkremental (`relink.sh` + `finish.sh`)
> dapat dipakai untuk uji cepat, tetapi wajib tetap diaudit 8/8 lokal dan
> diulang lewat [build independen bersih](#build-independen-m56) sebelum promosi.

## Verifikasi lokal M5.4

Audit lokal memakai ABI build `full` terbaru pada pin + seri patch aktif.
Tidak ada direktori acuan STG beku yang disiapkan terpisah; allowlist
`x6871.raw` dan `consumers.tsv` divalidasi terhadap checksum di Git.
[`audit-m5.sh`](../../experiment/7.3/tools/audit-m5.sh) mencari biner
`stg`/`stgdiff` di output Kleaf workspace dan otomatis menjalankan
`build.sh stg` bila belum tersedia; variabel `STG`/`STGDIFF` tetap dapat
dipakai untuk override. Jalankan dari root workspace 7.3:

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/tools/audit-m5.sh" --local ../full-73 ../single-73 ../audit-local-73
# Saat pin/konfigurasi/seri patch common berubah, sertakan dump STG build
# sebelumnya sebagai diagnostik (tidak menggagalkan 8 gerbang):
# "$profil/tools/audit-m5.sh" --local ../full-73 ../single-73 ../audit-local-73 ../audit-lama/candidate.stg
```

[`audit-m5.sh --local`](../../experiment/7.3/tools/audit-m5.sh) memeriksa
checksum allowlist terhadap
[`experiment/7.3/abi/x6871/SHA256SUMS`](../../experiment/7.3/abi/x6871/SHA256SUMS)
dan menjalankan [`verify-m5.py`](../../experiment/7.3/tools/verify-m5.py) pada
8 gerbang: (1) sumber & pin, (2) KMI & `vermagic`, (3) ekspor terproteksi &
tanda tangan GKI, (4) boot awal & recovery, (5) seluruh impor lokal punya
penyedia & CRC cocok dengan build saat ini, (6) STG build cocok dengan
`Module.symvers`/ekspor aktual dan cakupan KMI build, (7) tidak ada impor
`vmlinux` baru di luar daftar KMI build + allowlist `x6871.raw`, dan (8)
daftar muat + kecocokan Build ID & DWARF `struct rq` 12 pemakai `runqueues`.
Laporan di direktori audit memuat `full.stg`, `candidate.stg`, `report.json`,
`private.txt`, `cfi.txt`, serta `short.txt` bila dump STG sebelumnya diberikan.
Simpan `candidate.stg` untuk diagnostik `stgdiff` pada perubahan pin/patch
`common` berikutnya; selisihnya wajib ditinjau, bukan gate otomatis.

Untuk tes unit host manifest:

```bash
python3 -B -m unittest discover -s tests
```

Suite di [`tests/`](../../tests/) adalah regresi host lintas profil (manifest,
urutan modul, packer, dan helper 7.3). Pemeriksaan host 7.3 yang membutuhkan
salinan build `full` berada di
[`experiment/7.3/tests/`](../../experiment/7.3/tests/) dan dijalankan terpisah,
misalnya pada [Pemeriksaan firmware M6.1](#pemeriksaan-firmware-m61).

## Build independen M5.6

Sebelum menganggap kandidat baru sebagai acuan M7/M8, ulangi build penuh di
direktori bersih tanpa memakai ulang objek, modul, atau sertifikat dari build
sebelumnya, dengan pin, seri patch, dan allowlist `x6871.raw` yang sama:

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
(cd "$profil/abi/x6871" && sha256sum -c SHA256SUMS)
lab=../full-clean
work=../single-clean
audit=../audit-clean
export JOBS=24
"$profil/prepare-full.sh" "$lab"
for tahap in gki prepare objects in-tree link runtime audit; do
    "$profil/build-full.sh" "$lab" "$tahap"
done
"$profil/tools/build-single-boot.sh" --experimental "$lab" "$work"
(cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
"$profil/tools/audit-m5.sh" --local "$lab" "$work" "$audit"
sha256sum "$work"/M4-experimental/boot-*.img
```

Bandingkan `candidate.stg` kandidat bersih terhadap build pembanding dengan
`stgdiff`; catat hasilnya sebagai bukti reproduksibilitas (wajib ditinjau,
bukan gate 8/8 otomatis). Sertifikat ephemeral Kleaf wajar berbeda antar build
bersih sehingga tanda tangan modul GKI diverifikasi terhadap sertifikat build
masing-masing.

## Pemeriksaan firmware M6.1

Uji host untuk patch multi-direktori `firmware_class.path` sebelum pengemasan:

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
python3 "$profil/tests/check-firmware.py" ../full-73/common
```

Perintah diagnostik cepat di TWRP melalui ADB bila memeriksa firmware/input:

```bash
adb shell uname -r
adb shell cat /sys/module/firmware_class/parameters/path
adb shell 'ls -l /odm/firmware/goodix* /vendor/firmware/goodix* /odm/firmware/haptic_ram.bin /vendor/firmware/haptic_ram.bin'
adb shell cat /proc/bus/input/devices
```

## Arsip prosedur milestone

Prosedur satu kali yang sudah diselesaikan pada tahap awal bringup dipindahkan
ke [`docs/archive/7.3/BUILD-MILESTONES.md`](../archive/7.3/BUILD-MILESTONES.md):
- Uji prebuilt compiler M0, build GKI & analisis MGK M1, kompilasi objek OOT M2.
- Uji objek per subsistem M3.1 (scheduler), M3.2 (PELT), M3.3 (Task Turbo),
  M3.4 (Rust Binder), dan audit fitur M3.6.
- Pembekuan acuan ABI lokal M5.2–M5.3, audit kandidat M5.5, dan pembandingan
  diagnostik Gerrit 4468023 PS6.
