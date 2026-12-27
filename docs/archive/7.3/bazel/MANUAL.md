<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Build manual M1–M5 di 7.3

[Jalur utama](../../../7.3/build/README.md) · [CI dan server sementara](../../../7.3/build/ci.md) · [Audit](../../../7.3/build/audit.md)

## Workspace dan optimasi build

Jalankan dari `ws` setelah menyiapkan [lingkungan profil](../../../7.3/validation/README.md#lingkungan-uji-host).
Untuk server baru, mulai dari [alur otomatis](../../../7.3/build/ci.md#server-sementara).

### Migrasi workspace AOSP ke fork

Untuk checkout baru, `sync.sh` langsung mengambil [fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3).
Untuk workspace lama dengan layout Repo standar, pindahkan checkout AOSP dan
metadata proyek ke cadangan. Jalankan dari `ws` saat build berhenti.
Pertahankan `.repo/project-objects/kernel/common.git` karena cadangan
dan salinan lokal dapat bergantung padanya.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/profiles/7.3"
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
seperti pada [server sementara](../../../7.3/build/ci.md#server-sementara). Ganti langkah `sync.sh` dengan perintah berikut,
lalu lanjutkan dari `cd ../x6871-7.3/ws`.

```bash
"$profil/sync.sh" --snapshot /mnt/snapshot-73 ../x6871-7.3
```

[Snapshot](tools/snapshot.py) hanya menyimpan
paket objek Git dari commit manifest dan tree masing-masing. Konfigurasi
Git lokal, kunci hasil build, lab dan work tetap di mesin asal. Saat
pemulihan, Git mengindeks paket, memeriksa konektivitas dan mengambil
revisi yang dikunci dari mirror sementara. Checkout diverifikasi kembali.
Paket yang kurang atau rusak menghentikan proses. Buat snapshot baru bila
pin manifest berubah. Koneksi masih diperlukan untuk inisialisasi Repo dan
manifest serta commit `full.lock` yang belum tersedia di checkout dasar.

### Uji relink dari objek M3

Mode satu output [memakai ulang objek M3](../../../7.3/validation/history/builds.md#uji-relink-m3)
secara default, termasuk saat `--prepare-only`, `--auto` atau `--low-resource`.
Gunakan server dengan ruang untuk salinan objek GKI. Simpan laporan
pembanding di luar output sebelum berpindah alur. Dari `ws`, siapkan
[`out` dan `work` untuk satu output](../../../7.3/validation/README.md#lingkungan-uji-host).

```bash
profil="$MANIFEST_ROOT/profiles/7.3"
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
Perubahan mode `--ccache`, lab dan work dibahas di [Uji cache](#uji-cache-compiler-m3-ke-m4).
`--clean` hanya membersihkan output, tanpa mengubah pilihan alur.
Kegagalan relink menghentikan build.

1. M3 memeriksa keempat patch di indeks salinan lab terhadap pin fork.
   Fragmen Kleaf mengaktifkan loader hanya untuk target GKI ini. M3
   membuat initramfs awal bawaan Kbuild dengan `CONFIG_INITRAMFS_SOURCE=""`.
   Salinan konfigurasi, release, sertifikat publik, inventaris dan symvers
   tersimpan di `lab/gki/m1/baseline/`. Rekaman `relink.json` mengikat
   hash modul produksi, objek, perintah dan lingkungan build.
2. Di bawah kunci lab, [alat relink](https://github.com/ramabondanp/x6871-kernel-manifest/blob/e1b1f182bd8eb822d9cd0e03536563f2d6d0a9eb/profiles/7.3/tools/single-boot/reuse.py)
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
[variabel satu output](../../../7.3/validation/README.md#lingkungan-uji-host).
Gunakan hanya untuk pengukuran pengembangan sampai kesetaraan build penuh
terverifikasi. Pada server baru, opsi ini mulai dari cache kosong.

```bash
"$profil/build-kernelsu.sh" --low-resource --ccache --development "$out"
```

Kleaf di lab memakai [salinan aturan lokal](tools/compiler-cache.sh)
untuk action KernelBuild. M4 memakai [wrapper Clang](tools/cache-clang.sh)
yang sama untuk objek C dalam tree. Setiap kompilasi membaca ulang header
melalui preprocessor. Kbuild menyimpan kedua direktori output terpisah.
Cache di lab memiliki target ukuran 4 GB. Jangan menyalin cache ini ke
server lain. Mengubah opsi `--ccache` mengganti lab dan work.

Bandingkan jumlah hit setelah M3 dan M4, waktu `M4.base`, waktu total dan
pemakaian RAM pada mesin sekelas dengan pin dan level Zstd yang sama.
Periksa ABI lokal 8/8, CRC ELF, KCFI dan tanda tangan per build.
Jalur debug dan sertifikat dapat berbeda. Gunakan
[verifikasi kandidat](../../../7.3/build/README.md#uji-lokal-dengan-satu-build).

## Sinkronisasi pertama

Gunakan Linux x86-64 dengan Git, Python 3.10+ (`Path.hardlink_to()` pada ekspor boot), Bash, Perl, `tar`, `rsync`,
`readelf`, `zstd`, OpenSSL, dan Android Repo di `PATH` (diuji dengan Repo 2.74.1).
Jalankan dari root `x6871-kernel-manifest`. Buat ruang kerja terpisah dari 6.18.
Jangan menyalin prebuilt atau cache dari workspace 6.18.
[Alur otomatis](../../../7.3/build/ci.md#server-sementara) menjalankan langkah berikut.
Untuk diagnosis manual, pilih jumlah job sesuai server.

```bash
set -e
export MANIFEST_ROOT="$PWD"
profil="$MANIFEST_ROOT/profiles/7.3"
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
[`sparse-clang.xml`](sparse-clang.xml) **sebelum checkout
pertama** untuk menekan pemakaian menjadi ~23,9 GiB (hanya mengekstrak
direktori Clang GKI dan `kleaf`):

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
| `minimal` | GKI fork dan graf modul minimum M2 ([`build-minimal.sh`](tools/build-minimal.sh)) | Pembanding modul saat menelusuri regresi (lihat [`BUILD-MILESTONES.md`](../BUILD-MILESTONES.md)). |
| `full` | Salinan bersih fork `common` + modul OOT [`full.lock`](../../../../profiles/7.3/full.lock) | **Target utama X6871.** Bangun kernel dan modul dalam satu set konsisten. |

Jangan pernah menerapkan patch pada checkout utama `common` atau mencampur
keluaran M1 dengan modul `full`.

### Seri patch dan pembaruan pin

[prepare-full.sh](tools/prepare-full.sh) menyalin fork pada
SHA [manifest](local_manifest-7.3.xml) ke lab M3.
`M3.sha256` dalam paket berisi checksum manifest. [Seri lama](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series)
mencatat 16 patch awal dan impor NoMount. Lihat [Rust Binder](../../../7.3/subsystems/binder.md)
untuk implementasi aktif di fork. Alur lama memasang empat patch
[Single Boot](../../../../profiles/7.3/patches/single-boot/series) di M4.
[Alur bawaan](#uji-relink-dari-objek-m3) memasangnya di lab M3.
Audit M5 memeriksa tree kedua tahap terhadap pin fork dan seri aktif.

Untuk workspace yang sudah memakai fork, perbarui checkout manifest
terlebih dahulu. Jalankan dari `ws` yang bersih. Pindahkan perubahan
lokal ke cabang kerja sebelum menyelaraskan pin.

- Checkout modul minimum pada SHA XML tetap di sana. Saat build `full`,
  skrip menyiapkan salinan sesuai [full.lock](../../../../profiles/7.3/full.lock).
- Perbarui kedua repo modul yang mengikuti pin `full`, termasuk yang
  berada di `detached HEAD`. Hanya izinkan fast-forward. Jika cabang
  berbeda atau riwayat menyimpang, periksa checkout sebelum melanjutkan.

```bash
(
    set -euo pipefail
    export profil="$MANIFEST_ROOT/profiles/7.3"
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
Untuk rilis stable baru, ikuti [cara rebase](../../../7.3/LTS-MERGE.md#5-rebase-commit-x6871).
Bila basis AOSP maju, tinjau integrasi yang sudah masuk upstream dan
perbarui anotasi `x-aosp-revision`. Salin XML ke `.repo/local_manifests/x6871-7.3.xml`
dan jalankan `repo sync -c --no-tags --no-clone-bundle common` dari `ws`.
Verifikasi pin, uji seri M4 dan lakukan [diagnostik STG](../../../7.3/build/audit.md#diagnostik-stg).

Commit perubahan driver di cabang `x6871-android18-7.3` repo modul.
Ikuti [alur modul](../../../../profiles/7.3/MODULES.md) untuk memperbarui
commit dan tree di `full.lock`. Pertahankan DTB dan DTBO stock.

## Integrasi M3.5

Gunakan jalur manual untuk mengisolasi kegagalan tahap tertentu.
Contoh berikut dimulai di `ws` dengan lab dan work baru.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/profiles/7.3"
lab=../full-73
work=../single-73
"$profil/tools/build/prepare-full.sh" "$lab"
(cd "$profil" && sha256sum -c "$OLDPWD/$lab/SHA256SUMS")
for tahap in gki prepare modules; do
    "$profil/tools/build/build-full.sh" "$lab" "$tahap"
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
Jika berhenti di M3, jalankan `"$profil/tools/build/build-full.sh" "$lab" audit`.
Jika lanjut ke M4, skrip Single Boot sudah memanggil audit ini.
Kesetaraan fitur dan UAPI diperiksa terpisah di
[audit fitur dan UAPI](../../../7.3/build/audit.md#audit-fitur-dan-uapi).

### Iterasi modul saja (tanpa bangun ulang GKI)

Untuk perubahan isi sumber OOT dengan graf dan konfigurasi tetap,
gunakan [wrapper](../../../7.3/build/README.md#iterasi-single-boot-kernelsu-73) atau jalankan
langkah berikut pada lab manual, lalu lanjutkan ke M4 dengan work baru.

```bash
"$profil/tools/build/refresh-full-modules.sh" "$lab"
"$profil/tools/build/build-full.sh" "$lab" modules
```

## Single Boot eksperimen M4

Sesudah `runtime`, [skrip M4](https://github.com/ramabondanp/x6871-kernel-manifest/blob/e1b1f182bd8eb822d9cd0e03536563f2d6d0a9eb/profiles/7.3/tools/single-boot/build-single-boot.sh)
menguji [seri Single Boot](../../../../profiles/7.3/patches/single-boot/series),
membangun `single_boot_dlkm.ko`, memeriksa tanda tangan PKCS#7 modul GKI
dan menautkan initramfs Zstd ke kernel.

```bash
"$profil/tools/single-boot/build-single-boot.sh" --experimental --with-kernelsu "$lab" "$work"
(cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
```

Hilangkan `--with-kernelsu` untuk varian standar saja. Gunakan
`--kernelsu-ramdisk PATH` untuk templat khusus. Keduanya memakai
`Image.lz4` yang sama dengan batas Image mentah 115 MiB dan boot 64 MiB,
header v4 serta footer AVB `NONE`. Periksa hasil dengan [audit lokal](../../../7.3/build/audit.md#verifikasi-lokal-m54).

| Berkas | Ramdisk luar |
|---|---|
| `boot-single-7.3-experimental-rama982.img` | Kosong |
| `boot-single-7.3-experimental-rama982-kernelsu.img` | [Ramdisk bawaan](../../../../profiles/7.3/ramdisk/kernelsu-ramdisk-7.3.lz4) menyediakan `init`. M4 mengganti `kernelsu.ko` dengan hasil build baru. |

Target firmware diambil dari [`firmware.env`](../../../../profiles/7.3/firmware.env)
dan tidak mengubah [`device.env`](../../../../devices/x6871/device.env). `.buildinfo`
kedua varian mencatat `device`, `product`, `model`, `firmware_target=165SP09`,
`firmware_build`, `firmware_op`, dan `firmware_incremental`; paket juga memuat
catatan distribusi `TARGET-FIRMWARE.txt`. Verifier paket menolak metadata target
yang hilang, perangkat salah, atau target berbeda. Pemeriksaan pra-instalasi
baca-saja tersedia lewat
[`check-preinstall.py`](../../../7.3/firmware/165SP09/README.md#pemeriksaan-pra-instalasi) dan tidak
dipanggil otomatis oleh build; build tanpa perangkat tetap berjalan. Verifikasi
paket tidak membuktikan firmware ponsel, dan pemasangan manual lewat `fastboot`
tidak menjalankan pemeriksaan host.

### Mengapa modul ditautkan ke kernel

Modul ditautkan ke `Image`, bukan ditaruh di ramdisk `boot`, supaya image
tidak bergantung pada ukuran `vendor_boot` atau recovery yang terpasang.
Batas berikut dibaca dari biner 165SP09 dan sama dengan
[analisis awal di firmware 155](../../6.18/SINGLE-BOOT-PLAN.md#2-kelayakan-hardware--anggaran-ukuran-terukur-pada-61866).

| Biner 165SP09 | Temuan |
|---|---|
| `preloader_ufs.img`, MD5 `90ae76e724bedf9bcbd5a284580c27ed` | `mb_kernel` 124,5 MiB di `0x40000000`, `mb_dtb` 4 MiB di `0x47c80000`, `mb_ramdisk` 64 MiB di `0x66f00000` |
| `lk.img`, MD5 `a1938dfa3cf1d4c1495324bb9beb6978` | `boot_linux_from_storage()` berhenti lewat assert bila seluruh ramdisk `vendor_boot`, ramdisk `boot` dan `0x400` byte melebihi `mb_ramdisk`. Bagian recovery selalu ikut dihitung. Ramdisk `boot` disalin tepat di belakang ramdisk vendor. |
| `vendor_boot.img`, MD5 `67a0d0a3f17909f330380e771e8c27fb` | Ramdisk 33.742.778 byte (32,2 MiB) dalam format LZ4 legacy tanpa penanda akhir |

Arsip modul dari image 7.3.11 berukuran 103,3 MiB sebelum kompresi. Total
ramdisk bila arsip itu dipindah ke `boot`, dengan batas 64 MiB:

| Kompresi | Arsip | Dengan `vendor_boot` stock | Dengan OrangeFox 43,5 MiB |
|---|---:|---:|---:|
| Zstd | 24,2 MiB | 56,4 MiB | 67,7 MiB, lewat batas |
| Gzip | 30,5 MiB | 62,7 MiB | 74,0 MiB, lewat batas |
| LZ4 legacy | 36,5 MiB | 68,6 MiB, lewat batas | 80,0 MiB, lewat batas |

Ukuran OrangeFox berasal dari analisis 6.18 dan belum diukur ulang.
Ramdisk KernelSU belum termasuk dalam total ini.

**Dua kesimpulan arsip perlu dibaca dengan koreksi berikut.**

- Bentrok format bukan penghalang mutlak. Pada simulasi host dengan
  `unlz4()` dari pin `common`, Zstd dan gzip yang langsung menempel gagal
  dengan `data corrupted`. Dengan empat byte nol di depan arsip, `unlz4()`
  selesai normal dan posisi berikutnya tepat di awal arsip modul.
  Cara ini belum dicoba di perangkat.
- Ramdisk bootloader yang gagal dibuka tidak langsung memicu panic. Kernel
  7.3 mencatat galat lalu melanjutkan boot. Panic hanya berlaku untuk
  initramfs bawaan.

Jalur ramdisk mungkin dipakai dengan `vendor_boot` stock, tetapi LK akan
berhenti pada OrangeFox. Relink hanya memerlukan 57 detik pada build
terukur, jadi jalur sekarang dipertahankan. Tinjau ulang bila ukuran
ramdisk vendor, arsip modul atau alokasi LK berubah.

### Modul KernelSU

Build lokal, CI dan repack memakai [pin KernelSU](../../../../profiles/7.3/tools/image/kernelsu.py)
yang sama. [Builder](../../../../profiles/7.3/tools/image/build-lkm.sh)
menyimpan riwayat Git di `work/kernelsu.git` untuk perhitungan versi.
Setiap pengemasan memakai checkout bersih dan direktori objek baru.
Kbuild memakai toolchain Kleaf, konfigurasi dan header M4 setelah relink.
Jika build gagal, proses berhenti tanpa memakai modul bawaan.

Resep DDK dari fork dipakai pada salinan privat `modpost` dan melewati
pemeriksaan ekspor untuk modul ini. `check_symbol` memeriksa keberadaan
impor langsung terhadap `vmlinux`. Ini tidak membuktikan kecocokan CRC.
M4 juga memeriksa rilis pada `vermagic` dan membandingkan BTF kernel
dengan BTF mandiri yang dihasilkan dari DWARF modul sebelum stripping.
[Pemeriksaan layout](../../../../profiles/7.3/tools/image/lkm_layout.py)
mencocokkan ukuran struct dan union, urutan nama anggota, offset bit
dan lebar bitfield untuk tipe bernama yang ditemukan pada kedua sisi.
Tipe yang hanya muncul di modul dihitung terpisah. Tipe yang dihilangkan
compiler dan perilaku saat runtime tidak tercakup.

Templat LZ4 memakai format newc dengan `init` lalu `kernelsu.ko`.
M4 mempertahankan isi dan metadata `init`. M5 memeriksa pin dan hash
modul di dalam image terhadap `.buildinfo`. Untuk mengemas ulang dari
workspace dengan hasil M4 yang sama, jalankan perintah berikut.

```bash
python3 -B "$profil/tools/single-boot/pack.py" --repack-kernelsu "$work/M4-experimental" --lab "$lab"
```

Jalankan kembali audit lokal dengan direktori laporan baru sebelum ekspor.
Audit dan repack memerlukan image standar serta image KernelSU jika
`.buildinfo` mencatat varian itu. Ukuran setiap image harus sesuai dengan
`boot_bytes` dan `SHA256SUMS` harus mencakup seluruh isi paket.

Untuk prosedur awal M0–M5, profil pembanding dan diagnostik Gerrit
PS6 opsional (`ABI_PROVISIONAL`), lihat
[arsip milestone](../BUILD-MILESTONES.md).
