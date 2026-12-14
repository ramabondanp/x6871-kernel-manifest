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

## Profil build M3

Nama profil menjelaskan peran setiap build. Gunakan perintah berikut
dari root workspace setelah M1 dan M2 lulus.

| Profil | Sumber dan keluaran | Kegunaan |
|---|---|---|
| `stock` | GKI AOSP 7.3 pada pin M1 tanpa patch lokal | Acuan ekspor dan ABI kernel. Istilah ini tidak merujuk ke firmware bawaan X6871. |
| `minimal` | GKI acuan dan graf modul minimum M2 | Pembanding saat menelusuri regresi. Bukti saat ini terbatas pada kompilasi objek OOT. |
| `full` | Salinan GKI dengan seri patch M3 dan modul MediaTek yang dipulihkan | Target utama integrasi X6871. Bangun ulang kernel dan modul sebagai satu set. |

Mode `gki`, `analyze` dan `objects` di atas mereproduksi M1–M2.
Setup memeriksa kebersihan `common`. Jangan menerapkan patch M3 pada
checkout tersebut atau memakai hasil M1 untuk menautkan modul eksperimen.
[Profil lengkap M3](PLAN.md#m3--selesaikan-dependensi-scheduler-dan-binder)
memerlukan salinan sumber dan output terpisah. Lihat [integrasi M3.5](#integrasi-m35).

### Seri patch dan pembaruan pin

M3.0 menyiapkan salinan sumber untuk `full` dan mengukur profil acuan.
Gunakan tujuan baru di luar workspace Repo. Pertahankan checkout sumber
karena salinan Git lokal berbagi penyimpanan objek dengan Repo.

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
sha256sum -c out_bazel_7.3/m1/SHA256SUMS
python3 "$profil/verify-feature-parity.py" > ../inventory-m3.json
"$profil/prepare-full.sh" ../full-73
(cd "$profil/patches/common-7.3" && sha256sum -c "$OLDPWD/../full-73/SHA256SUMS")
```

Inventaris membaca impor kuat dari setiap objek di `modules.order`
dengan `llvm-nm`, lalu mencocokkannya dengan ekspor GKI. Kolom
`reference` menandai konsumen historis untuk 15 hook dan dua static key.
Periksa `not_checked` sebelum menafsirkan hasil. Alat tahap awal ini
belum menguji modul final atau perilaku perangkat.

Profil `full` menerima checkout device dan vendor pada pin minimum atau commit
[full.lock](../../experiment/7.3/full.lock). Manifest XML tetap mengunci
profil minimum. Skrip mengambil kedua commit modul yang dikunci
dari Git lokal atau remote `alps`, lalu memeriksa SHA dan tree tanpa
mengubah cabang kerja. Build M1–M2 tetap memerlukan pin minimum.

Untuk `common`, skrip memeriksa pin dan kebersihan sumber, menerapkan
`patches/common-7.3/series`, membalik urutan untuk melepas semua patch,
memeriksa kebersihan lalu menerapkannya kembali. Salinan akhir memuat
perubahan di indeks Git. Buang hasil yang gagal dan ulangi di tujuan
baru. Kelompokkan patch menurut subsistem. Terapkan patch Single Boot
hanya pada tahap pengemasan.

1. Catat SHA dasar, asal commit, Change-Id dan patch set Gerrit jika ada,
   dependensi, alasan serta kondisi pelepasan setiap patch. Tandai
   perubahan lokal yang tidak memiliki padanan upstream.
2. Saat pin berubah, periksa perubahan AOSP dan uji patch sesuai urutan
   pada salinan baru. Bedakan patch yang masih diperlukan, sudah masuk
   upstream, atau konflik. Periksa titik panggil dan perilaku sebelum
   menghapus patch yang tampak setara. Hentikan penerapan saat konflik.
3. Catat SHA dan checksum seri, konfigurasi, toolchain serta checksum
   artefak per profil. Pisahkan direktori output, cache dan staging.
   Untuk mengulang hasil sebelumnya, gunakan kembali pin dan seri
   terakhir yang lulus pada salinan bersih.

### Laporan ABI M3

- **Lokal.** Periksa setiap modul `full` terhadap kernel dan
  `Module.symvers` dari build yang sama. Laporkan impor tak terpenuhi,
  CRC, `vermagic`, CFI dan perubahan layout. Bandingkan ekspor dengan
  `stock` untuk mengidentifikasi dampak patch lokal.
- **Upstream.** Bandingkan ABI `full` dengan referensi resmi AOSP untuk
  cabang, KMI, arsitektur dan ukuran halaman yang sesuai. Catat revisi
  referensi dan selisih simbol atau tipe. Jika referensi belum tersedia,
  beri status resmi **NOT RUN**. Hasil dari patch Gerrit sementara tetap
  terpisah. Kelulusan lokal tidak menggantikan syarat **8/8 PASS** di M5.

### Uji scheduler M3.1

Gunakan salinan baru yang disiapkan dengan versi skrip yang sama.
Setelah M2, dari root workspace Repo jalankan langkah M3.0 di atas lalu:

```bash
JOBS=4 "$profil/check-scheduler.sh" ../full-73
```

Skrip memakai konfigurasi MGK, aturan DDK dan flag dari M2. Sumber
scheduler dan header GKI berasal dari salinan `full`. Kbuild menulis
objek dan laporan simbol di `out/` milik salinan. Pemeriksaan mencakup
ekspor, referensi dari fair dan impor modul. Uji ini berhenti sebelum
`modpost`. Lihat [sumber modul](../../experiment/7.3/MODULES.md)
untuk pemeriksaan lanjutan.

### Uji PELT M3.2

Mulai M3.2, uji scheduler juga memeriksa impor dan ekspor notifier
PELT. Pakai direktori baru untuk setiap versi seri. Simpan keluaran
M3.1 dari revisi manifest `d6e9c0d00046` untuk pembandingan. Sesuaikan
nama kedua direktori dengan hasil masing-masing tahap.

```bash
"$profil/prepare-full.sh" ../full-32
JOBS=4 "$profil/check-scheduler.sh" ../full-32
python3 "$profil/check-rq-layout.py" ../full-32 --before ../full-31
```

Tanpa `--before`, pemeriksa hanya mencocokkan ukuran `struct rq` dan
offset clock dari DWARF kernel dengan ketiga modul pada build baru.
[Asal patch PELT](../../experiment/7.3/patches/common-7.3/pelt/README.md)
menjelaskan perubahan dan batas uji. Ulangi build seluruh konsumen
sebelum integrasi. Jangan mencampur objek dari kedua tahap.

### Uji Task Turbo M3.3

Setelah M2, jalankan dari root workspace 7.3 memakai direktori baru.
Skrip pertama mengambil [commit device](../../experiment/7.3/full.lock)
dan menerapkan seri GKI ke salinan `common`. Jika checkout device
masih di M3.2, perbarui cabang 7.3 dengan fast-forward terlebih dahulu
atau gunakan checkout minimum yang sudah tersinkronisasi.

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/prepare-full.sh" ../full-33
JOBS=4 "$profil/check-scheduler.sh" ../full-33
python3 "$profil/check-rq-layout.py" ../full-33
JOBS=4 "$profil/check-task-turbo.sh" ../full-33
```

[Pemeriksa Task Turbo](../../experiment/7.3/check-task-turbo.sh)
memakai konfigurasi MGK dan flag scheduler ditambah direktori header
Task Turbo. Kbuild mengompilasi konsumen secara eksplisit hingga
`modules.order` di `out/turbo`. Periksa `imports`, `*.exports` dan
`*.calls` untuk empat hook M3.3 dan hook penyisipan waiter rwsem.
`kernel.layout` dan `module.layout` harus cocok. Lihat
[asal patch dan audit lock](../../experiment/7.3/patches/common-7.3/TASK-TURBO.md).

Uji ini belum mengaktifkan Task Turbo dalam graf DDK atau daftar muat.
Rust Binder tetap aktif.

### Uji Rust Binder M3.4

Gunakan salinan M3.3 yang sudah memuat pin dan seri patch terbaru.
Untuk salinan baru, jalankan dari root workspace setelah M2.

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/prepare-full.sh" ../full-34
JOBS=4 "$profil/check-scheduler.sh" ../full-34
JOBS=4 "$profil/check-binder.sh" ../full-34
```

[Pemeriksa Binder](../../experiment/7.3/check-binder.sh) mengompilasi
direktori Rust Binder dan enam modul hingga `modules.order`. Uji
mengaktifkan makro modul Task Turbo dan VIP Engine hanya untuk kompilasi
eksternal. Videogo dan MTK Game memakai aturan DDK M2. Empat modul lain
memakai flag scheduler. Peringatan prototipe vendor tetap ditampilkan
tanpa menggagalkan uji. Periksa `out/binder-modules/*.symbols` untuk
panggilan Rust, ekspor jembatan C dan impor modul. Lihat
[kontrak dan batas uji](../../experiment/7.3/patches/common-7.3/RUST-BINDER.md).

### Integrasi M3.5

Jalankan dari root Repo setelah memverifikasi GKI M1. Pilih tujuan
baru di luar checkout. [Builder](../../experiment/7.3/build-full.sh)
memeriksa pin, tree kedua repo modul dan isi indeks `common` terhadap
seri patch. Pertahankan workspace selama salinan digunakan.

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
lab=../full-35
export JOBS=4
"$profil/prepare-full.sh" "$lab"
for tahap in gki prepare objects in-tree link runtime audit; do
    "$profil/build-full.sh" "$lab" "$tahap"
done
```

- `gki` membangun tiga target Kleaf dari salinan dengan patch. Akhiran
  `-dirty-4k` menandai perubahan yang tercatat di indeks salinan.
  Periksa `gki/m1/SHA256SUMS` dan `gki/m1/modules-production.txt`.
- `prepare` membuat workspace MGK terpisah, mengambil aturan DDK dari
  graf `user` dan memulihkan konfigurasi modul. Overlay device harus
  mengaktifkan Task Turbo dan VIP Engine sebagai modul.
- `objects` memakai Kbuild gabungan untuk semua target OOT dengan
  konfigurasi dari DDK. `KERNELRELEASE` berasal dari GKI eksperimen.
- `in-tree` membangun modul MGK dengan `KBUILD_MIXED_TREE`.
- `link` memeriksa konfigurasi dan menautkan modul OOT menggunakan ekspor `vmlinux` dan modul in-tree.
  Pertahankan kegagalan `modpost` jika ada impor yang belum dipenuhi.
- `runtime` menautkan ulang hanya penyedia yang dipilih daftar X6871.
  Kbuild membaca unit kompilasi dari setiap `.mod` beserta CRC aslinya.
  Gunakan hasil `m2/device` untuk audit. Direktori `m2/obj` juga memuat
  varian SoC lain dengan nama ekspor yang sama. Jangan menggabungkan
  kedua direktori saat staging.
- `audit` memeriksa modul produksi GKI, modul tambahan MGK dan modul
  OOT. [Pemeriksa](../../experiment/7.3/verify-full.py) membandingkan
  CRC, `vermagic`, dependensi dan ekspor terhadap M1, memeriksa DWARF
  serta menjalankan pemindai callback CFI. Tinjau setiap `UNSCANNED`.
  Gunakan `ABI_PROVISIONAL` berisi jalur absolut STG Gerrit untuk
  perbandingan tambahan. [Pemeriksaan resmi](#laporan-abi-m3)
  tetap terpisah.

Hasil audit berada di `out_bazel_7.3/m2` dalam salinan. Simpan
`abi.json`, `cfi.txt`, `modules.sha256` dan `load-order.txt` bersama
checksum GKI. Urutan ini dihitung dari daftar perangkat beserta
dependensinya. Tahap M4 memeriksa kembali hasil pengemasan.
Lihat [alokasi data task](../../experiment/7.3/patches/common-7.3/TASK-VENDOR-SIZE.md)
dan [hasil integrasi](STATUS.md#integrasi-m35).

### Audit fitur M3.6

Jalankan dari root workspace 7.3 dengan JSON [inventaris M3.0](#seri-patch-dan-pembaruan-pin),
ekspor M1 dan salinan `full` setelah tahap `audit`. Arahkan
`WS_618` ke root Repo 6.18 yang memuat ketiga source pembanding.

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
python3 "$profil/verify-feature-parity.py" --baseline ../inventory-m3.json \
    --full ../full-73 > ../parity-m36.json
python3 "$profil/tests/check-init.py" ../full-73
python3 "$profil/tests/check-defer.py" ../full-73
python3 "$profil/compare-uapi.py" "$WS_618" --full ../full-73 > ../uapi-m36.json
```

Periksa `errors`, `added`, `excluded` serta perubahan konfigurasi.
Pemeriksa membandingkan SHA-256 setiap modul OOT dengan inventaris
M3.5 lalu membaca impor kuat dan urutan muat. Untuk memakai hasil
yang diarsipkan, arahkan `--full` ke direktori dengan modul langsung di
`modules/`, `gki/Module.symvers`, `device.symvers`, `mgk-final.config`
dan laporan `abi.json`, `modules.sha256`, `objects.txt`, `runtime.txt`
serta `load-order.txt` dari build yang sama.

Probe UAPI memerlukan header Linux sistem dan Clang workspace 7.3.
Dengan `--full`, gunakan salinan sumber hasil penerapan patch.
Perbandingan mencakup kode perintah, layout arm64 dan flag transaksi
Binder termasuk 0x80. Tanpa opsi tersebut, skrip membandingkan header
minimum dan hanya melaporkan selisih flag.

Uji host memerlukan sumber lengkap. `check-init.py` memakai `cc` untuk
menjalankan fungsi inisialisasi dengan pengganti API kernel yang dapat
gagal di setiap tahap. `check-defer.py` memakai Rust workspace untuk
menjalankan logika antrean dengan payload sederhana, lock pengganti
dan simulasi sinyal. Kedua uji tidak menjalankan kernel atau firmware.
Lihat [hasil, keterbatasan dan uji M6–M8](M3.6.md).

## Pemeriksaan firmware M6.1

Sesudah menerapkan [seri lengkap](#seri-patch-dan-pembaruan-pin),
jalankan dari root Repo 7.3 sebelum pengemasan. Sesuaikan lokasi
salinan sumber dengan build yang diuji.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
python3 "$profil/tests/check-firmware.py" ../full-73/common
```

[Asal patch dan batas tes](../../experiment/7.3/patches/common-7.3/FIRMWARE-PATHS.md)
menjelaskan perubahan pada `firmware_class.path`. Ulangi
[audit kandidat](#audit-kandidat-m55) dan [build independen](#build-independen-m56)
untuk seri baru. Cocokkan hash dengan [status M6.1](STATUS.md#firmware-recovery-m61).

Saat menguji di TWRP, simpan log sebelum reboot. Periksa keberadaan
file dan coba sentuh layar selama `getevent` berjalan. Hentikan dengan
Ctrl+C. Periksa juga getaran melalui antarmuka TWRP.

```bash
adb shell uname -r
adb shell cat /sys/module/firmware_class/parameters/path
adb shell 'ls -l /odm/firmware/goodix* /vendor/firmware/goodix* /odm/firmware/haptic_ram.bin /vendor/firmware/haptic_ram.bin'
adb shell cat /proc/bus/input/devices
adb shell dmesg > dmesg-recovery.txt
adb shell getevent -lt
```

## Single Boot eksperimen M4

Gunakan sumber dan output [integrasi M3.5](#integrasi-m35) yang lulus
[audit fitur M3.6](#audit-fitur-m36). Pertahankan cache GKI Kleaf untuk
konfigurasi, kunci dan sertifikat yang sama. Perlu OpenSSL, Zstandard
dan [STG sementara PS6](#bandingkan-abi-sementara-aosp) di luar source.
Jalankan dari root Repo 7.3 dengan direktori tujuan baru.

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
export ABI_PROVISIONAL="$PWD/out_bazel_7.3/abi-review/ps6.stg"
"$profil/tools/build-single-boot.sh" --experimental ../full-73 ../single-73
cd ../single-73/M4-experimental
sha256sum -c SHA256SUMS
```

[Builder](../../experiment/7.3/tools/build-single-boot.sh) mengulang
audit M3.5 dan memeriksa checksum GKI. Ia menerapkan [patch M4](../../experiment/7.3/patches/single-boot/README.md)
di salinan baru, melepaskannya, membandingkan tree dengan M3 lalu
menerapkannya lagi. Relink mempertahankan ekspor dan sertifikat.
Staging memakai modul produksi GKI dan modul pilihan dari inventaris
SHA-256. Pemicu dibangun bersama kernel hasil relink.

[Verifier](../../experiment/7.3/tools/verify-single-boot.py) memeriksa
CRC, KMI, halaman, vermagic, dependensi, urutan fase dan tanda tangan
PKCS#7 dengan sertifikat build. Lihat `modules.json` untuk impor per
modul di luar daftar simbol arm64. `abi.json` mencatat perbandingan
dengan PS6. [Packer](../../experiment/7.3/tools/pack.py) membandingkan
arsip newc dengan staging, mencari arsip Zstandard di Image, memeriksa
dekompresi LZ4, batas ukuran serta header dan isi hasil unpack. Footer
AVB menguji integritas lokal tanpa kunci produksi. Lihat `.buildinfo`
dan `verify.txt`. Simpan direktori kerja privat di luar Git.

Pengemasan M4 saja belum memenuhi syarat uji perangkat. Cocokkan
SHA-256 dengan [kandidat M5.6](STATUS.md#build-independen-m56)
sebelum uji M6. Rilis memerlukan 8/8 resmi.

## Acuan ABI lokal

**Acuan M5.2 dan perluasan M5.3.** [Panduan AOSP](https://source.android.com/docs/core/architecture/kernel/howto-abi-monitor#build-abi)
menggunakan `tools/bazel run //common:kernel_aarch64_abi_dist` untuk
menghasilkan ABI build saat ini. Pembuatan dump dapat dilakukan
sebelum pin memuat referensi resmi `common/gki/aarch64/abi.stg`.
Jangan menjalankan target pembaruan acuan pada checkout utama.

1. Untuk M1, gunakan target `//common:kernel_aarch64_abi_dump` dengan
   [opsi profil M1](#bandingkan-abi-sementara-aosp). Untuk M4, gunakan
   `vmlinux` hasil relink dan modul GKI tanpa strip dari build terkait
   seperti pada [audit sementara](#audit-sementara-m5).
2. Simpan dump lengkap dan hasil filter `abi_symbollist` untuk tiap build.
   Bandingkan M1 dengan M4 memakai `stgdiff`. Tinjau perubahan CRC dan
   tipe, termasuk `struct rq`. Simpan dump di luar Git bersama manifest,
   seri patch, konfigurasi, versi toolchain dan checksum.
3. Pisahkan impor dari `vmlinux` dalam `non_kmi` dari impor antarmodul.
   Setelah peninjauan, gunakan gabungan daftar arm64 dan tambahan X6871
   untuk menyaring ulang dump lengkap M4. Pastikan semua simbol terpantau
   tersedia dan CRC cocok dengan `Module.symvers`. Bekukan hash acuan
   dan daftar sebelum membangun kandidat independen.

[Verifier lokal M5.4](#verifikasi-lokal-m54) memakai acuan beku M5.3.
Menguji ulang build pembentuk acuan belum memenuhi M5.6.

### Periksa acuan beku M5.2

Simpan dua subdirektori `m1/` dan `m4/` di luar Git. Gunakan nama dalam
[daftar SHA-256](../../experiment/7.3/abi-m5.sha256). Untuk masing-masing
build, simpan `manifest.xml`, `.config`, `kernel.release`,
`Module.symvers` GKI, `abi_symbollist` dan `abi_symbollist.raw`.
Salin juga `.buildinfo`, `M3.sha256`, `full.lock` dan `vmlinux.symvers`
dari paket M4. Gunakan konfigurasi dan rilis hasil relink untuk M4.

Untuk mengulang ekstraksi, siapkan direktori keluaran baru untuk
setiap build. Tetapkan `CACHE` ke direktori `cache/last_build/common`
GKI terkait, `ELF` ke `vmlinux` M1 atau hasil relink M4 dan `DEST`
ke direktori yang berisi `abi_symbollist` build tersebut. Gunakan
path absolut dan biner `STG` seperti pada [audit PS6](#audit-sementara-m5).

```bash
(
    set -euo pipefail
    cd "$CACHE"
    mapfile -t modules < <(sed 's/\.o$/.ko/' modules.order)
    [[ ${#modules[@]} == 130 ]]
    "$STG" --files '*.h' --output "$DEST/abi-full.stg" --elf "$ELF" "${modules[@]}"
    "$STG" --symbols ":$DEST/abi_symbollist" --output "$DEST/abi.stg" --stg "$DEST/abi-full.stg"
)
```

Dari root manifest, periksa arsip dengan `BASELINE` menunjuk ke induk
`m1/` dan `m4/`.

```bash
python3 -B experiment/7.3/tools/check-m5-baseline.py "$BASELINE"
```

Pemeriksa memvalidasi SHA-256 arsip, semua CRC, cakupan daftar dan
ekspor hasil relink. Hash konfigurasi M4 mencakup path initramfs
build asli. Gunakan pemeriksa ini hanya untuk arsip sumber acuan.
Evaluasi kandidat baru terhadap ABI beku secara terpisah. Pertahankan
dump arm64 ini saat menambahkan cakupan X6871 pada M5.3.

### Reproduksi M5.3

Gunakan workspace Repo 7.3 pada pin M1, direktori `BASELINE` M5.2
dan paket `M4_EXPERIMENTAL` lengkap dari [build ulang M4](STATUS.md#verifikasi-ulang-m52-pada-14-desember-2026).
Tetapkan `DEST` ke direktori baru di luar Git. Siapkan `stg` Kleaf,
`readelf`, OpenSSL dan Zstandard. Jalankan dari root workspace.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
export STG="$PWD/bazel-out/k8-opt-exec/bin/external/+new_kleaf_local_repository+stg/stg"
python3 -B "$profil/tools/review-m53.py" "$BASELINE" "$M4_EXPERIMENTAL" "$DEST"
(cd "$DEST" && sha256sum -c "$profil/abi/x6871/SHA256SUMS")
```

[Alat tinjauan](../../experiment/7.3/tools/review-m53.py) memeriksa
18 berkas acuan M5.2 dan checksum internal paket. Untuk `m4/.config`
dan `m4/.buildinfo` berlaku checksum paket yang dibangun ulang.
Pemeriksaan arsip asli 20 berkas tetap terpisah. Jangan mengganti
hash M5.2 ketika dua berkas tersebut berbeda.

Alat membaca impor berversi dan ekspor langsung dari modul dalam
initramfs, memeriksa CRC, lalu menyaring `m4/abi-full.stg` dengan
gabungan daftar arm64 dan simbol tambahan. Bandingkan hasil dengan
[checksum dalam Git](../../experiment/7.3/abi/x6871/SHA256SUMS).
Simpan `abi_symbollist` dan `abi.stg` gabungan di luar Git bersama
`x6871.raw` dan `consumers.tsv`. Kolom `crc_m1` bernilai `-` bila
ekspor baru muncul di M4. [Hasil M5.3](STATUS.md#cakupan-lokal-m53)
khusus untuk X6871 4 KiB `notrim`. Verifikasi kandidat harus membaca
acuan yang dibekukan tanpa membuat ulang daftar dari kandidat.

## Verifikasi lokal M5.4

Gunakan profil X6871 arm64 4 KiB `notrim`. Dari root Repo 7.3,
tetapkan `M53_REFERENCE` ke direktori berisi keempat berkas hasil
[peninjauan M5.3](#reproduksi-m53) yang sudah dibekukan. Gunakan
salinan M3 dan hasil relink M4 dari build yang sama. Pertahankan cache
GKI, modul tanpa strip dan staging hasil pengemasan. Pilih direktori
laporan baru di luar sumber, hasil build dan acuan.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
export STG="$PWD/bazel-out/k8-opt-exec/bin/external/+new_kleaf_local_repository+stg/stg"
export STGDIFF="$PWD/bazel-bin/external/+new_kleaf_local_repository+stg/stgdiff"
"$profil/tools/audit-m5.sh" --local ../full-73 ../single-73 \
    "$M53_REFERENCE" ../audit-local-73
```

Opsi `--local` memilih mode lokal secara eksplisit. Tanpa opsi ini,
skrip tetap mengharuskan STG Gerrit PS6. Gunakan direktori laporan
terpisah. Pemeriksa membaca [checksum M5.3 dari Git](../../experiment/7.3/abi/x6871/SHA256SUMS).
Acuan hilang atau berubah menghentikan proses. Jangan membuat
ulang acuan dari kandidat yang sedang diuji.

[Verifier](../../experiment/7.3/tools/verify-m5.py) menerima
`--local-reference` dan `--single-boot-dir` dari skrip. Mode ini
menolak `--local-stg` dari luar. Verifier mengekstrak `full.stg` dari
`vmlinux` hasil relink dan 130 modul GKI, lalu menyaring `candidate.stg`
dengan daftar gabungan beku. Periksa `private.txt`, `cfi.txt`,
`short.txt` dan `report.json`. Syarat lulus mencakup kode keluar
nol dan delapan nilai benar dalam `checks`.

- Pemeriksaan 1–5 dan 8 tetap memakai alur [audit M5](#audit-sementara-m5).
- Pemeriksaan 6 (`local_abi`) memeriksa tipe melalui `stgdiff`, himpunan
  nama, CRC seluruh simbol terpantau dan CRC impor. Tinjau `missing`,
  `extra`, `changed`, `crc` dan `stg_identical`. Kode 4 dari `stgdiff`
  berarti ada selisih. Galat alat menghentikan audit.
- Pemeriksaan 7 (`local_imports`) menolak impor `vmlinux` di luar
  3.961 nama oleh konsumen selain GKI terproteksi. `non_kmi` mencatat
  pelanggaran tersebut. Ekspor modul lain tetap diperiksa terhadap
  penyedia sebenarnya.

Untuk menjalankan tes perubahan tipe pada dump nyata, ekspor
`M53_REFERENCE` dan `STGDIFF` lalu jalankan
`python3 -B -m unittest discover -s tests` dari root manifest.
Tanpa kedua variabel itu, tes integrasi STG dilewati. Lihat
[hasil kontrol M5.4](STATUS.md#verifier-lokal-m54).

## Audit kandidat M5.5

Gunakan [builder Single Boot](#single-boot-eksperimen-m4) dengan
direktori baru dan hasil M3.6 yang sudah diaudit. Biarkan label
`M4-experimental` pada paket sampai validasi selesai. Catat SHA-256
image yang diuji. Jangan menimpa paket pembentuk acuan.

1. Cocokkan empat hash [acuan M5.3](#reproduksi-m53) dengan Git
   sebelum memulai build. Pertahankan acuan itu untuk M5.6.
2. Jalankan [verifikasi lokal](#verifikasi-lokal-m54) dan
   [perbandingan PS6](#audit-sementara-m5) pada kandidat yang sama
   dengan direktori laporan terpisah. Periksa juga checksum paket,
   `.buildinfo`, laporan AVB dan cakupan audit statis.
3. Tinjau kunci `rq` di laporan lokal. Verifier mencari pemakai
   `runqueues` dari impor berversi di luar GKI terproteksi. Ia
   mencocokkan Build ID setiap modul dalam staging dengan hasil
   tautan di `out_bazel_7.3/m2/device`, lalu membandingkan DWARF
   objek masukan modul dengan `out/kernel/sched/core.o` kandidat.
   Pertahankan objek dan simbol debug. Ukuran `struct rq` serta
   delapan offset clock wajib tersedia dan sama.
4. Periksa kembali jalur idle DPT, multiplier PELT dan clock VIP bila
   patch atau pin berubah. Uji perilaku scheduler di perangkat hanya
   setelah kandidat lulus hingga M5.6.

## Build independen M5.6

Ulangi [integrasi penuh](#integrasi-m35) dengan direktori baru, termasuk
cache Kleaf dan keluaran MGK. Gunakan pin, konfigurasi, toolchain dan
seri patch yang sama dengan [kandidat M5.5](STATUS.md#kandidat-m55).
Pertahankan `Module.symvers` M1 untuk pembanding audit. Gunakan
[acuan M5.3](#reproduksi-m53) yang sudah dibekukan dan simpan laporan
M5.5 di `AUDIT_M55`. Jangan menyalin objek, modul atau kunci dari
build terdahulu.

Dari root Repo 7.3, tetapkan `STG`, `STGDIFF` dan `M53_REFERENCE`
seperti pada [verifikasi lokal](#verifikasi-lokal-m54). Tetapkan
`ABI_PROVISIONAL` ke STG PS6 yang sudah diverifikasi. Gunakan path
absolut untuk acuan dan laporan.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
(cd "$M53_REFERENCE" && sha256sum -c "$profil/abi/x6871/SHA256SUMS")
lab=../full-m56
work=../single-m56
audit=../audit-m56
export JOBS=4 ABI_PROVISIONAL
"$profil/prepare-full.sh" "$lab"
for tahap in gki prepare objects in-tree link runtime audit; do
    "$profil/build-full.sh" "$lab" "$tahap"
done
"$profil/tools/build-single-boot.sh" --experimental "$lab" "$work"
(cd "$work/M4-experimental" && sha256sum -c SHA256SUMS)
"$profil/tools/audit-m5.sh" --local "$lab" "$work" "$M53_REFERENCE" "$audit"
"$STGDIFF" --stg "$AUDIT_M55/candidate.stg" "$audit/candidate.stg" \
    --format short --output "$audit/m55-m56.txt"
sha256sum "$work"/M4-experimental/boot-*.img
```

Periksa delapan hasil lokal dan [cakupan statis](#audit-kandidat-m55)
pada kedua kandidat. `stgdiff` harus keluar dengan kode 0.
Catat identitas image secara terpisah. Sertifikat yang dihasilkan
Kleaf dapat berbeda pada build bersih. Verifikasi modul GKI dengan
sertifikat dari build masing-masing. Jalankan [diagnosis PS6](#audit-sementara-m5)
di direktori laporan tersendiri.

## Audit sementara M5

Gunakan direktori M3 dan M4 dari build yang sama, termasuk cache
modul GKI dengan DWARF. Pertahankan checkout utama pada pin M1.
Siapkan [STG PS6](#bandingkan-abi-sementara-aosp) di luar source.
Dari root Repo 7.3, gunakan biner `stg` dan `stgdiff` Kleaf. Jika perlu,
tambahkan target `@stg//:stg` di samping `@stg//:stgdiff` dalam
perintah Bazel untuk ABI sementara di bawah.

```bash
set -e
profil="$MANIFEST_ROOT/experiment/7.3"
export STG="$PWD/bazel-bin/external/+new_kleaf_local_repository+stg/stg"
export STGDIFF="$PWD/bazel-bin/external/+new_kleaf_local_repository+stg/stgdiff"
"$profil/tools/audit-m5.sh" ../full-73 ../single-73 \
    "$PWD/out_bazel_7.3/abi-review/ps6.stg" ../audit-73
```

[Pemeriksa](../../experiment/7.3/tools/audit-m5.sh) membutuhkan tujuan
baru dan menolak SHA-256 selain Gerrit 4468023 PS6. Ia memeriksa
struktur privat dan KCFI pada modul yang dikemas, lalu membuat STG
dari `vmlinux` hasil relink beserta modul GKI tanpa strip. Gunakan
`abi_symbollist` gabungan Kleaf untuk filter STG. Daftar mentah
`abi_symbollist.raw` dipakai untuk memeriksa kelengkapan hasil.

[Verifier](../../experiment/7.3/tools/verify-m5.py) mengikat
`--single-boot-dir` pada staging M4, mencocokkan isi arsip dan checksum,
lalu memeriksa kedua jalur boot secara terpisah. Periksa `private.txt`,
`cfi.txt`, `short.txt` dan `report.json`. Kunci `crc` menyimpan CRC
lokal dan PS6 per modul. `non_kmi` hanya mencakup impor dari vmlinux
oleh modul di luar kelompok GKI terproteksi. `outside_by_provider`
merinci semua impor di luar daftar mentah menurut penyedia.

Proses keluar dengan kode bukan nol jika ada selisih. Hasil saat ini
menghasilkan kode 1 setelah menulis laporan. Jika pemeriksaan awal
gagal, perbaiki input dan ulangi di tujuan baru. Jangan menyimpulkan
hasil dari kode keluar saja. Lihat [hasil M5](STATUS.md#audit-sementara-m5).
PS6 bersifat diagnostik. Syarat uji perangkat mengikuti [ABI lokal](PLAN.md#abi-lokal-x6871).

## Bandingkan ABI sementara AOSP

Jalankan dari root workspace 7.3 setelah M1. Gunakan `curl` dan
`base64` untuk mengambil [patch set 6](https://android-review.googlesource.com/c/kernel/common/+/4468023/6)
di luar `common`. Kleaf menghasilkan dua dump. Bandingkan `abi.stg`
yang sudah disaring dengan daftar simbol KMI arm64 4 KiB.

```bash
(
    set -euo pipefail
    source "$MANIFEST_ROOT/experiment/7.3/profile.env"
    unset KLEAF_REPO_DIR_OVERRIDE
    review="$OUT/abi-review"
    mkdir -p "$review"
    rev=0df0d0e657e8dacfecae11e4b7d522ec73bb54f0
    sha=f0498e2f97d950ad30931896a57de0df2d85c55fa701c2055029419f682cb072
    url="https://android.googlesource.com/kernel/common/+/$rev/gki/aarch64/abi.stg"
    curl -fsSL "$url?format=TEXT" | base64 -d > "$review/ps6.stg"
    echo "$sha  $review/ps6.stg" | sha256sum -c -

    tools/bazel --output_root="$OUT" --batch "--host_jvm_args=-Djava.io.tmpdir=$TMPDIR" \
        build --lockfile_mode=off --jobs="$JOBS" --make_jobs="$JOBS" --config=stamp \
        --repo_manifest="$WS:$OUT/m1/manifest.xml" --config=local \
        //common:kernel_aarch64_abi_dump @stg//:stgdiff
    sha256sum -c "$OUT/m1/SHA256SUMS"
    diffbin=bazel-bin/external/+new_kleaf_local_repository+stg/stgdiff
    local_stg=bazel-bin/common/kernel_aarch64_abi_dump/abi.stg
    rc=0
    "$diffbin" --stg "$review/ps6.stg" "$local_stg" \
        --format short --output "$review/short.txt" || rc=$?
    echo "stgdiff = $rc"
    [[ $rc == 0 || $rc == 4 ]] || exit "$rc"
    awk '/^type .struct / {types++} /^  byte size changed/ {size++}
         END {print "Struktur berubah", types+0, "ukuran berubah", size+0}' "$review/short.txt"
)
```

Kode keluar `0` berarti kedua ABI sama dan `4` berarti ada perbedaan.
Laporan ringkas tersedia di `out_bazel_7.3/abi-review/short.txt`.
Hitungan struktur di atas hanya mencakup entri utama pada laporan ini.
Untuk mengulang [hitungan CRC](STATUS.md#abi-sementara-aosp), buat
`imports.txt` dari objek M2 sesuai langkah sebelumnya. Contoh ini hanya
memakai pembaca STG dari alat 6.18. Verifikasi resmi 7.3 tetap terpisah.

```bash
python3 -B - "$MANIFEST_ROOT" <<'PYTHON'
from pathlib import Path
import runpy
import sys

out = Path("out_bazel_7.3")
read = runpy.run_path(sys.argv[1] + "/tools/verify-kmi-abi.py")["load_abi_stg"]
ref = read(out / "abi-review/ps6.stg")
lines = Path("bazel-bin/common/kernel_aarch64/Module.symvers").read_text().splitlines()
gki = {name: int(crc, 16) for crc, name, *_ in map(str.split, lines)}
local = read("bazel-bin/common/kernel_aarch64_abi_dump/abi.stg")
assert local and all(gki.get(name) == crc for name, crc in local.items())
print("CRC STG lokal cocok dengan M1", len(local))
imports = (out / "m2/imports.txt").read_text().splitlines()
used = {row[-1] for row in map(str.split, imports) if row[-2] == "U"}
print("Nama Gerrit tanpa ekspor M1", len(ref.keys() - gki.keys()))
print("Cakupan, total, CRC sama, CRC berbeda, di luar STG")
for label, names in [("Gerrit", ref.keys() & gki.keys()), ("M2", used & gki.keys())]:
    shared = names & ref.keys()
    same = sum(ref[n] == gki[n] for n in shared)
    print(label, len(names), same, len(shared) - same, len(names - shared))
PYTHON
```

**Jangan flash image GKI.** Lihat [status kandidat Single Boot](STATUS.md) sebelum uji M6.
Lihat [hasil dan batas verifikasi](STATUS.md).
