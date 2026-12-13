<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Build GKI dan objek driver X6871 untuk Linux 7.3

Tahap [M0](PLAN.md#m0--kunci-revisi-dan-pisahkan-ruang-kerja) menyiapkan
source dan prebuilt. Jika sudah tersinkronisasi, lanjutkan ke
[build GKI dan analisis MGK](#build-gki-dan-analisis-mgk). Untuk 6.18-lts, gunakan [panduan stabil](../guides/BUILD.md).

## Sinkronisasi pertama

Gunakan Linux x86-64 dengan Git, Python 3.9+, Bash, Perl, `tar`, `rsync`,
`readelf` dan Android Repo di `PATH`
(diuji dengan Repo 2.74.1). Jalankan dari root `x6871-kernel-manifest`.
Contoh ini membuat direktori baru sejajar dengan checkout manifest.
Jangan gunakan workspace 6.18 atau menyalin prebuilt dari sana.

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

`-n` hanya mengunduh objek Git. Jika unduhan terputus, ulangi perintah
`repo sync -n` di atas dengan opsi yang sama. Lanjutkan di shell yang sama.

### Pilihan untuk ruang terbatas

Opsi ini memerlukan Git 2.25 atau lebih baru. Direktori `.repo` memakai
sekitar 8,7 GiB pada revisi M0. Untuk checkout penuh,
siapkan sekitar 34 GiB lagi di luar cache dan hasil build. Jika ruang
terbatas, pasang [overlay Clang](../../experiment/7.3/sparse-clang.xml)
berikut **sebelum checkout pertama**. Dengan opsi ini pemakaian terukur
23,9 GiB termasuk `.repo`. Lewati blok ini untuk mengekstrak semua versi
compiler.

```bash
cp "$profil/sparse-clang.xml" .repo/local_manifests/x6871-sparse-clang.xml
repo manifest -o ../sparse.xml
grep 'sparse-path' ../sparse.xml
```

Pastikan Repo menampilkan `clang-r596125` dan `kleaf`. Bila keduanya
tidak muncul, perbarui Repo agar mendukung `sparse-path` sebelum
melanjutkan. Hanya dua direktori itu beserta berkas tingkat atas yang
diekstrak di repo Clang. SHA tetap sama. Sesuaikan direktori saat
`CLANG_VERSION` berubah. Untuk checkout yang sudah ada, perbarui
pilihan direktori dengan `git sparse-checkout set` di repo Clang.

### Checkout dan verifikasi

```bash
repo sync -l -j4 --fail-fast
python3 "$profil/verify-manifest.py" --ws "$PWD"
repo manifest -r -o ../locked.xml
repo status
```

## Memeriksa baseline

[Verifier manifest](../../experiment/7.3/verify-manifest.py) membandingkan
SHA `kernel/manifest`, nama, jalur, revisi dan cabang proyek pada manifest
aktif dan hasil `repo manifest -r` dengan [pin dalam profil](../../experiment/7.3/local_manifest-7.3.xml).
Hasil yang diharapkan adalah 52 proyek cocok. Periksa `repo status`
secara terpisah untuk perubahan lokal yang belum masuk commit.
Simpan `locked.xml` bersama catatan workspace di luar Git manifest.

Repositori modul menggunakan SHA tetap. Repo dapat menempatkan checkout
pada `detached HEAD` meskipun cabang `x6871-android18-7.3` sudah ada di
GitHub. Saat memperbarui pin, periksa perubahan sejak audit terakhir,
salin ulang XML profil, sinkronkan dan periksa kembali semua proyek.

## Uji compiler

Verifikasi bahwa prebuilt sesuai dengan `common/bazel/constants.scl`.
Kleaf mencari Rust di `linux-x86` lebih dahulu sehingga direktori lama
tidak boleh ikut terbawa ke workspace 7.3.

```bash
test -x tools/bazel
test -f MODULE.bazel
test ! -e prebuilts/rust-toolchain/linux-x86
prebuilts/clang/host/linux-x86/clang-r596125/bin/clang --version
prebuilts/rust-toolchain/linux-musl-x86/1.98.1.p1/bin/rustc --version --verbose
```

Uji singkat berikut menghasilkan dua objek AArch64 di luar source.
Untuk target Android ini, Rust memerlukan `-Zbranch-protection=bti`
agar cocok dengan `core` dan `compiler_builtins` bawaan. Opsi ini
berlaku untuk uji prebuilt dan tidak mengatur flag build kernel.

```bash
clang=prebuilts/clang/host/linux-x86/clang-r596125/bin/clang
rustc=prebuilts/rust-toolchain/linux-musl-x86/1.98.1.p1/bin/rustc
printf 'int probe(void) { return 73; }\n' | \
    "$clang" --target=aarch64-linux-android31 -ffreestanding -x c -c - \
    -o "$TMPDIR/probe.o"
printf '#![no_std]\npub fn probe() -> i32 { 73 }\n' | \
    "$rustc" --target=aarch64-linux-android -Zbranch-protection=bti \
    --crate-name probe --crate-type lib --emit=obj -o "$TMPDIR/probe-rust-arm64.o" -
readelf -h "$TMPDIR/probe.o" "$TMPDIR/probe-rust-arm64.o" | grep AArch64
```

Pastikan kedua objek bertipe AArch64.

## Build GKI dan analisis MGK

Gunakan root workspace 7.3. Jika membuka shell baru, tetapkan
`MANIFEST_ROOT` ke checkout manifest dan pastikan `repo` serta `rsync`
dapat dipanggil. Jika masih memakai pin M0 atau M1, perbarui salinan XML
profil dan sinkronkan kedua repo modul setelah menyimpan perubahan
lokal. Pertahankan revisi AOSP yang sama.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
export TMPDIR="$PWD/../tmp" REPO_CONFIG_DIR="$PWD/../config"
# Khusus migrasi dari pin M0 atau M1
cp "$profil/local_manifest-7.3.xml" .repo/local_manifests/x6871-7.3.xml
repo sync -c -j2 --no-clone-bundle --no-tags --fail-fast \
    kernel_device_modules-7.3 vendor/mediatek/kernel_modules
```

Jika memperbarui workspace M1, salinan aturan MGK mungkin masih memakai
patch lama. Periksa dulu selisih yang dilaporkan `setup.sh`. Pindahkan
hanya direktori hasil setup lama ke lokasi cadangan yang belum ada,
misalnya dengan `mv -T out_bazel_7.3/mgk/ws out_bazel_7.3/mgk/ws-m1`.
Setup berikutnya membuat salinan baru dari commit yang dikunci.

Untuk workspace dengan pin yang sesuai, jalankan kedua mode M1 berikut.
`JOBS` mengatur jumlah pekerjaan Bazel dan Make. Nilai defaultnya empat.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
JOBS=4 "$profil/build.sh" gki
sha256sum -c out_bazel_7.3/m1/SHA256SUMS
JOBS=4 "$profil/build.sh" analyze
```

- **Setup otomatis** memeriksa 52 pin, kebersihan `common`, toolchain,
  registry X6871 dan overlay. Skrip menyalin aturan Motorola dari HEAD
  ke `out_bazel_7.3/mgk/ws`, menerapkan patch pada salinan, lalu
  menyertakan ekstensi MGK dalam salinan `MODULE.bazel` Kleaf.
  `setup.sh` bisa dijalankan sendiri. Jika isi salinan berubah, periksa
  selisih dan pindahkan direktori tersebut sebelum menjalankan ulang.
- **`gki`** memakai `--config=local` dan `--config=stamp` di root AOSP.
  Targetnya `//common:kernel_aarch64`, `//common:kernel_aarch64_gki_artifacts`
  dan `//common:kernel_aarch64_system_dlkm_image`. Biarkan `OUT_DIR` tidak
  disetel agar cache 6.18 tetap terpisah.
- **`analyze`** memakai output Bazel tersendiri di `out_bazel_7.3/mgk/out`
  dan memeriksa `//kernel_device_modules-7.3:mgk_64_k73_customer_modules_install.user`
  untuk `TARGET_DEVICE=x6871`, `SUPPORT_PLATFORM=mt6895` dengan
  `--nobuild`. Mode ini belum mengompilasi modul.

### Artefak dan pemeriksaan M1

| Lokasi relatif terhadap workspace | Isi |
|---|---|
| `bazel-bin/common/kernel_aarch64/` | `Image`, `vmlinux`, `Module.symvers`, modul GKI dan `include/config/kernel.release` |
| `bazel-bin/common/kernel_aarch64_system_dlkm_image/` | `system_dlkm.modules.load` dan staging GKI |
| `out_bazel_7.3/m1/` | `manifest.xml`, `modules-production.txt` sesuai urutan muat dan `SHA256SUMS` untuk empat berkas acuan |

[verify-gki.py](../../experiment/7.3/verify-gki.py) mencocokkan daftar
produksi dari `common/bazel/modules_private.bzl` dengan MGK dan urutan
muat GKI. Skrip memeriksa arsitektur, revisi, `vermagic`, trailer tanda
tangan dan format `Module.symvers`. Simpan berkas acuan dari satu build
untuk M3. Kunci penandatanganan tetap lokal.

## Kompilasi objek OOT M2

Sesudah M1, jalankan dari root workspace Repo 7.3.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
JOBS=4 "$profil/build.sh" objects
python3 -B "$MANIFEST_ROOT/tools/check-private-structs.py" --ws "$PWD" --kver 7.3
python3 -B kernel_device_modules-7.3/kernel/kleaf/devices/test_runtime_allowlist.py
```

Mode `objects` memeriksa checksum M1 lalu menjalankan `cquery` pada
target perangkat user. Kleaf menghasilkan `modules_prepare`, aturan
DDK dan konfigurasi khusus GPS dan Mali. [objects.py](../../experiment/7.3/objects.py)
menempatkan aturan dan flag per target di `out_bazel_7.3/m2`.
Direktori `src` berisi symlink ke paket sumber. `common` menyimpan hasil
persiapan kernel khusus perangkat. Biarkan kunci build di workspace lokal.

Kbuild mengompilasi objek dalam `obj` sampai target `modules.order`.
Seperti pada profil stabil, `-Wno-error=missing-prototypes` membiarkan
peringatan prototipe lama terlihat. Tahap ini memakai sumber lokal
sehingga belum menguji pembatasan input per aksi Bazel. Untuk uji
bersih, pindahkan direktori `m2` sebelumnya sebelum menjalankan ulang.

| Hasil di `out_bazel_7.3/m2/` | Penggunaan |
|---|---|
| `targets` | Label aturan DDK dan konfigurasi modul dari graf user |
| `obj/modules.order` | Jalur objek relatif terhadap `obj` untuk audit simbol |
| `objects.txt` | Nama modul yang dipetakan dari objek ELF AArch64 untuk pengecekan daftar. Ekstensi `.ko` di sini hanya nama tujuan. |

Untuk mengulang pemeriksaan impor sebelum `modpost`, jalankan dari
root workspace dengan prebuilt Clang yang sesuai pin.

```bash
root="$PWD"
nm="$root/prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-nm"
(
    cd out_bazel_7.3/m2/obj
    xargs -a modules.order "$nm" -A -u > ../imports.txt
)
imports=out_bazel_7.3/m2/imports.txt
awk '/__tracepoint_android_/ {print $NF}' "$imports" | sort -u | wc -l
grep -E '(__scx_switched_all|__sched_proxy_exec)$' "$imports"
comm -23 <(awk '/__tracepoint_android_/ {print $NF}' "$imports" | sort -u) \
         <(awk '{print $2}' bazel-bin/common/kernel_aarch64/Module.symvers | sort -u)
```

Pada pin M2, lewati ke M3 bila verifikasi objek lulus dan daftar
tracepoint tanpa ekspor dari `comm` kosong. Simpan juga daftar impor
untuk dibandingkan dengan hasil `modpost` dan modul final.

**Jangan flash image GKI.** Belum ada Single Boot X6871 yang siap diuji.
Lihat [hasil dan batas verifikasi](STATUS.md).
