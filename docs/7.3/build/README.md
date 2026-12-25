<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Panduan Build dan Verifikasi X6871 di Linux 7.3

**Target seri baru adalah 165SP09.** Ikuti [rencana migrasi](../firmware/165SP09/MIGRATION.md)
dan [syarat firmware](../firmware/165SP09/README.md#sebelum-memasang) sebelum uji perangkat.
Build lokal dan audit ABI tidak memeriksa firmware yang terpasang di ponsel.

Gunakan [profil `full`](manual.md#profil-build-m3) untuk [sumber aktif](../STATUS.md#pin-aktif-dan-bukti-per-varian).
Pada mesin baru, mulai dari [server sementara](ci.md#server-sementara). Pisahkan semua direktori dari 6.18-lts.

Untuk [setiap iterasi](#iterasi-single-boot-kernelsu-73), jalankan satu
perintah dari `ws`. Kedua image dan laporan audit memakai direktori bawaan
`../out-7.3`. Ekspor hasil yang ingin disimpan sebelum build berikutnya.

[Pilih uji driver](../validation/README.md) · [Kontrak ABI](../ABI.md) ·
[Boot dan recovery](../validation/boot.md) · [Tahap manual](manual.md#sinkronisasi-pertama)

## Uji lokal dengan satu build

Satu build cukup untuk semua perubahan dan kandidat final 7.3.
Gunakan [alur Single Boot](#iterasi-single-boot-kernelsu-73) dengan pin,
toolchain dan daftar izin yang ditinjau. M3, M4 dan M5 adalah tahapan
dalam build yang sama. Untuk kandidat final gunakan Zstd 19 tanpa
`--development` atau `--ccache`.

- Periksa sumber, tanda tangan, CRC, dependensi, KCFI,
  [UAPI](audit.md#audit-fitur-dan-uapi) dan [ABI lokal 8/8](audit.md#verifikasi-lokal-m54)
  pada paket aktif.
- Untuk perubahan pin, konfigurasi atau seri M4, lakukan
  [diagnostik STG manual](audit.md#diagnostik-stg). Periksa `short.txt`
  dan catat bila belum ada acuan.
- Jika verifikasi gagal, perbaiki penyebabnya sebelum uji perangkat.
  Catat hash dan batas uji tiap varian. Gunakan [salinan ekspor](ci.md#ekspor-image-boot)
  pada firmware target. Jangan flash paket mentah M4.
- Rilis publik tetap memerlukan **8/8 ABI resmi AOSP** dan
  [syarat promosi](../PLAN.md#promosi-setelah-m8).

[Jalur utama](README.md) · [CI dan server sementara](ci.md) ·
[Build manual](manual.md) · [Audit](audit.md)

## Iterasi Single Boot KernelSU 7.3

Dari root workspace Repo 7.3 (`ws`), atur `MANIFEST_ROOT` ke checkout
manifest. Periksa nilai `out` bila memakai ulang shell. Jika kosong,
skrip berikut memilih `../out-7.3`. Biarkan skrip memilih job sesuai [batas server](ci.md#server-sementara).
[build-kernelsu.sh](../../../experiment/7.3/build-kernelsu.sh)
menjalankan M3, kompilasi KernelSU pada M4, pengemasan kedua image
dan audit ABI lokal M5. Build pertama memerlukan akses GitHub untuk
mengambil [source KernelSU](https://github.com/ramabondanp/kernelsu/commit/803701fe8f6f89320c598dad5fdf0525e3700efc).
Build berikutnya memakai cache Git selama pin tersedia. Lihat
[pemeriksaan layout dan repack](manual.md#modul-kernelsu).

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

[Pengelola output](../../../experiment/7.3/tools/build/output.py) mengunci
satu direktori untuk seluruh proses. Untuk memilih disk lain, berikan
satu jalur tetap sebagai argumen terakhir. Mulai dari direktori kosong
atau yang belum ada, di luar workspace dan manifest. Jangan simpan data
pribadi di `lab`, `work` atau `audit`. Skrip dapat menghapus ketiganya.
Direktori lama di luar output tetap tidak dibersihkan otomatis.

- `lab/` berisi salinan sumber, GKI dan modul M3. Sebelum menjalankan
  `--prepare-only`, [amankan hasil yang diperlukan](../validation/README.md#menyiapkan-sumber-untuk-simulasi).
  Penyelarasan sumber juga dapat menghapus laporan dan image lama.
- `work/` berisi hasil M4. [Relink bawaan](manual.md#uji-relink-dari-objek-m3) menyalin objek M3.
- `audit/` diganti saat build berikutnya dimulai. Simpan bukti yang
  diperlukan di luar output sebelum memulai build lain. Build normal
  memakai ELF dan tidak membaca atau menyimpan pembanding STG.
- `--clean` membangun dari nol di lokasi yang sama, termasuk saat cache
  rusak. Simpan salinan ekspor dan laporan yang diperlukan terlebih dahulu.

Format lama `[--incremental] LAB WORK LAPORAN_BARU` tetap tersedia
untuk diagnosis manual. Mode ini tetap meminta laporan baru.

Pastikan `audit/report.json` menunjukkan **8/8 lokal**. Sebelum uji perangkat, ikuti
[syarat kandidat M6](../ABI.md#abi-lokal-x6871). Cocokkan
revisi di `.buildinfo` dengan [pin modul](../../../experiment/7.3/full.lock).
Simpan hash di [STATUS.md](../STATUS.md) dan salin paket yang ingin dipertahankan.
Hanya gunakan paket yang cocok dengan audit saat ini.

### Iterasi berikutnya

Setelah mengubah isi sumber modul, perbarui [pin modul](../../../experiment/7.3/MODULES.md).
Jalankan kembali perintah yang sama. Untuk iterasi cepat, gunakan

```bash
"$profil/build-kernelsu.sh" --development "$out"
```

Nilai `ZSTD_LEVEL` pada alur biasa lihat [CI](ci.md#server-sementara).
Nilai eksplisit `ZSTD_LEVEL` (1–19) mengesampingkan keduanya. Baris `[time]` mencatat durasi dan kode keluar.
Waktu M4 mencakup satu audit M3.

### Uji commit tanpa mengubah pin

Untuk mencoba commit yang belum menjadi pin, berikan SHA lengkapnya.
Opsi `--pin` dapat diulang untuk `common`, `device` dan `vendor`.

```bash
"$profil/build-kernelsu.sh" --pin common=<SHA> --pin device=<SHA> "$out"
```

[trial-pins.sh](../../../experiment/7.3/tools/build/trial-pins.sh) menyalin
manifest ke `../manifest-uji`, mengganti pin di salinan itu dan membangun
dari sana. Repo manifest tetap bersih. Commit boleh hanya ada di checkout
`ws`. Jika belum ada, skrip mengambilnya dari remote `alps`.

- Selama build, HEAD repo yang diuji dan XML lokal di `ws` berubah. Skrip
  mengembalikannya saat selesai atau gagal. Bila proses mati mendadak,
  menjalankan `--pin` lagi memulihkannya lebih dulu.
- Simpan image dengan [ekspor boot](ci.md#ekspor-image-boot) sebelum build
  berikutnya. Jalankan ekspor dan uji host dengan
  `profil=../manifest-uji/experiment/7.3` karena skrip di repo utama
  menolak paket yang pinnya berbeda.
- Untuk kandidat final, naikkan pin lalu jalankan build biasa.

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
Jalur pembanding `build-minimal.sh gki` tetap membuat paket itu.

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
| Hanya ramdisk KernelSU berubah | M4 mempertahankan init dari templat, membangun ulang modul dan memeriksa layout terhadap kernel aktif. |
| Seri Single Boot atau mode reuse berubah | Skrip menyesuaikan patch di lab, mempertahankan cache Bazel, menjalankan GKI dan mengganti work. |
| Trigger berubah atau rekaman cache hilang | Skrip mengganti work. [Rekaman cache](../../../experiment/7.3/tools/single-boot/m4cache.py) dibuat ulang setelah pengemasan berhasil. |
| Pin fork berubah (konfigurasi sama) | Skrip menyelaraskan `lab/common`, mempertahankan cache Bazel dan mengganti work M4. GKI berjalan sekali, diikuti `M3.prepare`, `M3.modules`, M4 dan audit M5. |
| Konfigurasi GKI, toolchain atau akhiran rilis berubah | Skrip mengganti lab dan work. Ini termasuk perubahan [`device.env`](../../../devices/x6871/device.env), urutan overlay dan patch aturan MGK. |

Lab lama yang belum memiliki kunci konfigurasi yang cocok dapat dibuat
ulang sekali saat beralih ke [mekanisme inkremental](https://github.com/ramabondanp/x6871-kernel-manifest/commit/969c57db09984f10ca4565d1b67cb04ca6accfc9).
Untuk perubahan pin berikutnya, jalankan perintah build yang sama tanpa
`--clean`. Lihat [contoh perpindahan dari EEVDF ke SLUB](../validation/history/builds.md#build-slub-sebelum-perubahan-gpueb).

Saat pin, mode atau seri berubah, `--prepare-only` menyelaraskan sumber
dan menunda GKI sampai build lengkap berikutnya. Jika GKI atau tahap
`prepare` gagal, ulangi perintah build dengan output yang sama. Skrip
mengulang kedua tahap sebelum membangun modul. Perubahan lokal di
`lab/common` harus diselesaikan sebelum mengganti seri.
