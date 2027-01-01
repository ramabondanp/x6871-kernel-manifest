<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Panduan Build dan Verifikasi X6871 di Linux 7.3

**Target seri baru adalah 165SP09.** Ikuti [rencana migrasi](../firmware/165SP09/MIGRATION.md)
dan [syarat firmware](../firmware/165SP09/README.md#sebelum-memasang) sebelum uji perangkat.
Build lokal dan audit ABI tidak memeriksa firmware yang terpasang di ponsel.

Build memakai Kbuild langsung dengan LLVM dan Rust dari kernel.org.
Sumbernya hanya empat repo X6871: manifest ini, `common`, modul device
dan modul vendor. [Build Bazel lama](../../archive/7.3/bazel/README.md) sudah diarsipkan.

[Single Boot dan KernelSU](single-boot.md) · [CI dan ekspor](ci.md) ·
[Audit](audit.md) · [Pilih uji driver](../validation/README.md) ·
[Kontrak ABI](../ABI.md) · [Boot dan recovery](../validation/boot.md)

## Menyiapkan workspace

Gunakan Linux x86-64 dengan sekitar **25 GiB ruang kosong**
([rincian](ci.md#pemakaian-disk)). Pada
Ubuntu 24.04 pasang paket berikut. `ccache` opsional.

```bash
sudo apt-get install bc bison build-essential cmake cpio curl flex git kmod \
    libdw-dev libelf-dev libssl-dev lz4 openssl python3 rsync tzdata xz-utils \
    zlib1g-dev zstd
```

Dari root manifest, jalankan [sync.sh](../../../profiles/7.3/sync.sh).

```bash
export MANIFEST_ROOT="$PWD"
"$MANIFEST_ROOT/profiles/7.3/sync.sh" ../x6871-7.3
cd ../x6871-7.3/ws
```

Skrip ini mengambil tiga repo sumber pada [full.lock](../../../profiles/7.3/full.lock)
dan memasang toolchain dari [toolchain.lock](../../../profiles/7.3/toolchain.lock).
Setiap unduhan diperiksa dengan SHA-256. Jalankan ulang perintah yang sama
setelah pin berubah. Checkout yang berada di cabang atau memiliki perubahan
lokal dibiarkan.

## Iterasi Single Boot KernelSU 7.3

Jalankan satu perintah dari `ws`. Skrip membangun kernel dan modul,
mengemas image standar serta KernelSU, lalu menjalankan audit ABI lokal.

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/profiles/7.3"
out="${out:-../out-7.3}"
"$profil/build.sh" "$out"
cat "$out/work/dist/.buildinfo"
cat "$out/audit/report.json"
```

Build pertama memerlukan akses GitHub untuk [sumber KernelSU](https://github.com/ramabondanp/kernelsu/commit/803701fe8f6f89320c598dad5fdf0525e3700efc).
Pastikan `report.json` menunjukkan **8/8 lokal** dan revisi di `.buildinfo`
cocok dengan pin. [Ekspor image](ci.md#ekspor-image-boot) yang ingin
disimpan sebelum build berikutnya, lalu catat hash di [STATUS.md](../STATUS.md).

| Direktori di `out` | Isi |
|---|---|
| `lab/` | Salinan sumber terkunci, kernel dan modul |
| `work/` | Relink, staging dan paket kedua varian |
| `audit/` | Laporan ABI, KCFI dan struktur privat dari paket aktif |

[Pengelola output](../../../profiles/7.3/tools/build/output.py) mengunci
direktori ini dan dapat menghapus ketiganya. Jangan simpan data pribadi di
dalamnya. Lokasi lain dapat diberikan sebagai argumen terakhir, di luar
workspace dan manifest.

| Opsi | Kegunaan |
|---|---|
| `--development` | Zstd level 10 agar iterasi lebih cepat. Kandidat final memakai level 19. |
| `--ccache` | Pakai ccache 4.x. Mengubah opsi ini membuat lab baru. |
| `--low-resource` | Terapkan batas job untuk server kecil |
| `--pin common\|device\|vendor=SHA` | [Uji commit](#uji-commit-tanpa-mengubah-pin) tanpa mengubah pin |
| `--clean` | Bangun dari nol di lokasi yang sama |

### Iterasi berikutnya

Setelah mengubah sumber, perbarui [pin](../../../profiles/7.3/MODULES.md) dan
jalankan perintah yang sama. Skrip memilih bagian yang perlu dibangun ulang.

| Perubahan | Yang dibangun ulang |
|---|---|
| Sumber modul device atau vendor | Modul yang berubah, paket dan audit. Kernel dipakai ulang. |
| Pin `common`, patch Single Boot, `kernel.sh` atau `kbuild.sh` | Kernel secara inkremental, lalu modul, paket dan audit |
| `OVERLAYS`, `PLATFORM`, daftar modul di `devices/` atau aturan modul di `tools/build` | Modul, paket dan audit |
| Toolchain, `env.sh`, `--ccache` atau susunan lab lama | Semua, dengan lab dan work baru |
| Tidak ada | Pemeriksaan sumber, tanda tangan, CRC dan audit tetap berjalan |

Perubahan lokal di `lab` menghentikan build. Pindahkan perubahan itu ke
repo asalnya. Baris `[time]` mencatat durasi tiap tahap.

### Uji commit tanpa mengubah pin

Berikan SHA lengkap. Opsi `--pin` dapat diulang.

```bash
"$profil/build.sh" --pin common=<SHA> --pin device=<SHA> "$out"
```

[trial-pins.sh](../../../profiles/7.3/tools/build/trial-pins.sh) menyalin
manifest ke `../manifest-uji`, mengganti pin di salinan itu dan membangun
dari sana. Repo manifest dan checkout di `ws` tidak berubah. Commit boleh
hanya ada di `ws`. Jika belum ada, skrip mengambilnya dari remote `alps`.

- Jalankan ekspor dan uji host dengan `profil=../manifest-uji/profiles/7.3`
  karena skrip di repo utama menolak paket dengan pin berbeda.
- Untuk kandidat final, naikkan pin lalu jalankan build biasa.

## Tahap build

Sebutkan nama tahap untuk menjalankan satu bagian saja, misalnya setelah
memperbaiki kegagalan. `build.sh` menolak tahap yang hasil sebelumnya
belum ada atau berasal dari sumber dan konfigurasi lain. Paket dan laporan
yang ada tidak dihapus bila tahap ditolak.

```bash
"$profil/build.sh" modules "$out"
```

| Tahap | Hasil |
|---|---|
| [`source`](../../../profiles/7.3/tools/build/source.sh) | Salinan `common`, device dan vendor pada pin. Patch Single Boot dipasang di `lab/common`. Cukup untuk [uji host](../validation/README.md#menyiapkan-sumber-untuk-simulasi). |
| [`kernel`](../../../profiles/7.3/tools/build/kernel.sh) | Kernel dan modul GKI di `lab/kernel`, hasil ekspor di `lab/gki`. Release berformat `7.3.x-android-g<sha12>-x6871-rama982-4k`. |
| [`modules`](../../../profiles/7.3/tools/build/modules.sh) | Modul MTK dari `common` di `lab/mgk`. Modul device dan vendor di `lab/modules`. |
| [`image`](../../../profiles/7.3/tools/image/image.sh) | Pemeriksaan simbol, CRC, dependensi dan KCFI modul, lalu [kedua image](single-boot.md) di `work/dist` |
| [`audit`](../../../profiles/7.3/tools/verify/audit.sh) | [Laporan ABI lokal](audit.md#verifikasi-abi-lokal), KCFI dan struktur privat di `audit` |

[module_rules.py](../../../profiles/7.3/tools/build/module_rules.py) membaca deklarasi modul
di `BUILD.bazel` dan `.bzl` repo device serta vendor, lalu menulis `Kbuild`
di `lab/modules/rules`. Berkas itu hanya dibaca sebagai daftar sumber,
dependensi dan flag. Bazel tidak dijalankan. Pilihan target berasal dari
[profil perangkat](../../../devices/x6871/device.env) dan
`kernel/kleaf/devices/registry.bzl` di repo device. Setelah menambah modul,
periksa `lab/modules/targets`.

## Uji lokal dengan satu build

Satu build cukup untuk semua perubahan dan kandidat final 7.3. Untuk
kandidat final gunakan Zstd 19 tanpa `--development` atau `--ccache`.

- Periksa sumber, tanda tangan, CRC, dependensi, KCFI,
  [UAPI](audit.md#audit-fitur-dan-uapi) dan [ABI lokal 8/8](audit.md#verifikasi-abi-lokal)
  pada paket aktif.
- Jika verifikasi gagal, perbaiki penyebabnya sebelum uji perangkat.
  Catat hash dan batas uji tiap varian. Gunakan [salinan ekspor](ci.md#ekspor-image-boot)
  pada firmware target. Jangan flash paket mentah di `work`.
- Rilis publik mengikuti [syarat rilis](../ABI.md#syarat-rilis-publik),
  termasuk uji di perangkat.

## Memperbarui toolchain

Ganti nama, SHA-256 dan URL di [toolchain.lock](../../../profiles/7.3/toolchain.lock),
lalu jalankan `sync.sh` lagi. Ambil hash LLVM dari `sha256sums.asc`
[kernel.org](https://mirrors.edge.kernel.org/pub/tools/llvm/rust/files/). Paket itu
memuat LLVM dan Rust dengan versi LLVM yang sama, sehingga KCFI
antara C dan Rust memakai aturan yang sama. Versi baru wajib bebas peringatan
compiler dan lulus audit satu build.
