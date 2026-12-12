<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Menyiapkan workspace X6871 untuk Linux 7.3

Tahap [M0](PLAN.md#m0--kunci-revisi-dan-pisahkan-ruang-kerja) menyiapkan
source dan prebuilt untuk Single Boot. Skrip build GKI 7.3 menyusul di
M1. Untuk 6.18-lts, gunakan [panduan stabil](../guides/BUILD.md).

## Sinkronisasi pertama

Gunakan Linux x86-64 dengan Git, Python 3, `readelf` dan Android Repo di `PATH`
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

Pastikan kedua objek bertipe AArch64. Pemeriksaan ini hanya mencakup
persiapan source dan toolchain. Lihat [analisis port](PORTING-ANALYSIS.md) untuk pekerjaan integrasi
Kleaf, header dan ABI yang masih terbuka.
