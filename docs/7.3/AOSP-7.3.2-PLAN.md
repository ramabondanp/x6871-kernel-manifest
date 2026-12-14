<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana migrasi X6871 ke AOSP 7.3.2

14 Desember 2026 · **Kandidat sudah diperiksa di salinan terpisah. Pin aktif tetap 7.3.1.**

Usulan urutan kerja adalah menguji D1 pada 7.3.1 sebagai kontrol, menaikkan
`kernel/common` ke 7.3.2 dengan modul D1 yang sama, lalu melanjutkan
[D2](MTK-COMMON-PLAN.md#d2-storage-usbtype-c-dan-buspmic-inti). D2 menyentuh
USB dan bus perangkat yang juga berubah di upstream. Memisahkan dua perubahan
ini memudahkan pelacakan regresi probe, OTG dan pengisian daya.

**Dua hal perlu diselesaikan lebih dahulu.** Patch lokal Rust Binder
berkonflik dengan perbaikan notifikasi epoll. Selain itu, ukuran
`struct device_type` berubah dalam uji header arm64. Build penuh dan audit
ABI lokal 7.3.2 belum dijalankan.

## Revisi yang dibandingkan

| Komponen | Acuan |
|---|---|
| Manifest X6871 pasca-D1 | `7e03947ec019` |
| Device dan vendor [full.lock](../../experiment/7.3/full.lock) | `715adc54251f` dan `373c51c28a58` |
| AOSP `kernel/manifest` cabang `common-android18-7.3` | `738ede0f697c93681f733c53c31c76dc0e0cd07e` tetap |
| [Superproject AOSP](https://android.googlesource.com/kernel/superproject/+/0349f6bce7439e9a4f9c61bf34f791736727e200) | `0349f6bce7439e9a4f9c61bf34f791736727e200` |
| Pin aktif `android18-7.3` | `f737500ce56abe03552e81a470e40e78f905e98f` |
| [Kandidat 7.3.2](https://android.googlesource.com/kernel/common/+/331a65dde90f48d8b353cb5f5c39ed5120746994) | `331a65dde90f48d8b353cb5f5c39ed5120746994` |

Dari 48 proyek AOSP dalam profil, 47 cocok dengan superproject dan hanya
`common` berubah. Pertahankan Kleaf, Clang r596125, Rust 1.98.1.p1, dua
proyek Motorola dan kedua pin modul. Tetap pada cabang `android18-7.3`.
Kandidat masih KMI 0 tanpa `gki/aarch64/abi.stg` resmi.

[Rentang Gitiles](https://android.googlesource.com/kernel/common/+log/f737500ce56abe03552e81a470e40e78f905e98f..331a65dde90f48d8b353cb5f5c39ed5120746994)
dan Git menghasilkan 749 SHA yang sama. Ada 548 commit Linux stable,
200 commit Android dan satu [merge 7.3.2](https://android-review.googlesource.com/c/kernel/common/+/4508285).
Dari 200 commit Android, 198 berjudul KVM atau pKVM. Dua lainnya menyentuh
CMA dan daftar simbol virtual device. Perubahan bersih mencakup 492 file
(+14.332, −3.224 baris). Gunakan satu pin utuh agar riwayat merge dan
dependensi tetap konsisten.

## Hasil pemeriksaan awal

### Konflik Rust Binder

Tiga file yang disentuh seri lokal juga berubah di upstream. Patch untuk
`kernel/sched/ext/ext.c` dan `fs/exec.c` masih dapat diterapkan. Seri asli
berhenti pada patch ke-8 dari 10 di
[common-7.3/series](../../experiment/7.3/patches/common-7.3/series).
Hunk lama baris 1532 di `drivers/android/binder/thread.rs` dalam
[binder-defer-complete.patch](../../experiment/7.3/patches/common-7.3/binder-defer-complete.patch)
mengabaikan hasil `push_work(completion)`.

[Perubahan upstream efb488fd08fd](https://android.googlesource.com/kernel/common/+/efb488fd08fd9993d5bad6b6e2848d12a16e1a3a)
membangunkan pemantau epoll ketika thread mengantrekan pekerjaan untuk
dirinya sendiri. Pin baru belum menyediakan `TF_DEFER_COMPLETE`.
Pencarian pesan commit Gerrit untuk flag ini pada cabang yang sama juga
belum menemukan padanan pada tanggal tinjauan.

Saat mengadaptasi [port Binder](../../experiment/7.3/patches/common-7.3/RUST-BINDER.md),
pertahankan kedua perilaku berikut.

- Balasan sukses dengan bit `0x80` memakai `push_work_deferred`. Jangan
  memicu notifikasi langsung hanya karena completion ditunda.
- Balasan biasa memakai `push_work`. Setelah lock thread dilepas, panggil
  `notify_poll(false)` hanya untuk `PushWorkRes::OkNotifyPoll`. Pertahankan
  urutan `deliver_reply` serta perubahan upstream pada jalur lain.

| Pemeriksaan di salinan terpisah | Hasil |
|---|---|
| Seri asli pada 7.3.1 | 10 patch integrasi dan 3 Single Boot diterapkan dan dibalik bersih |
| Seri asli pada 7.3.2 | Tujuh patch pertama lulus, patch kedelapan konflik, tujuh patch dibalik bersih |
| Simulasi 7.3.2 dengan satu hunk Binder disesuaikan | 13/13 lulus `git apply --cached`, `git diff --cached --check` dan pelepasan terbalik hingga tree awal identik |
| Uji host antrean Binder | Harness lama gagal E0599 karena model `Process` tidak memiliki `notify_poll`. Simulasi dengan penghitung notifikasi lulus untuk non-poll, poll, penundaan dan urutan FIFO |
| Uji host firmware dan init | Jalur pencarian firmware serta uji registrasi Task Turbo/VIP lulus |
| [Perbandingan UAPI arm64](../../experiment/7.3/compare-uapi.py) dengan acuan 6.18 | 119 perintah dan 124 layout diperiksa, tanpa selisih atau perubahan flag transaksi |

Penyesuaian patch dan harness hanya dipakai untuk simulasi. Pengujian host
menggunakan pengganti lock dan antrean. Perilaku epoll, konkurensi Binder
serta boot SP20 masih perlu diperiksa di perangkat.

### ABI dan pemakai modul

Uji Clang arm64 memakai konfigurasi serta header hasil build 7.3.1 dengan
dua set header sumber. Set kedua menimpa header yang berubah dengan versi
7.3.2. Ketiga tipe berikut terdapat dalam STG lokal beku M5.3.

| Tipe | Ukuran 7.3.1 → simulasi 7.3.2 | Hal yang harus diperiksa |
|---|---|---|
| `struct device_type` | 48 → 56 byte | `need_parent_lock` ditambahkan pada offset 48 byte |
| `struct bus_type` | 168 → 168 byte | Anggota `need_parent_lock` pada offset 161 byte dihapus |
| `struct irqaction` | 128 → 128 byte | Ada anggota baru `thread_dtor` meski ukuran total tetap |

Pada 403 modul OOT yang dipetakan dari build pra-D1, dependensi kompilasi
mencakup `device.h` pada 388 modul, `device/bus.h` pada 389,
`interrupt.h` pada 287 dan `net/mptcp.h` pada Hiber serta MDDP.
Angka ini saling tumpang tindih. Jumlah modul yang CRC-nya berubah
baru diketahui setelah kompilasi. Ulangi pemetaan pada D1.

## Urutan penerapan

1. **Siapkan kontrol dan pemulihan.** Gunakan [status uji D1](STATUS.md)
   untuk memilih image pembanding. Catat pin, konfigurasi, Build ID,
   firmware SP20 dan hasil boot kontrol. Simpan image pemulihan beserta
   checksum. Sediakan ruang untuk output baru. Build sebelumnya memakai
   sekitar 19 GiB untuk direktori full dan Single Boot saja.
2. **Perbarui kandidat secara terisolasi.** Sinkronkan SHA `common` di
   [overlay](../../experiment/7.3/local_manifest-7.3.xml) dan konstanta
   `PIN` di [verifier M5](../../experiment/7.3/tools/verify-m5.py).
   Perbarui hunk Binder, dokumentasi asal patch dan
   [tes antrean](../../experiment/7.3/tests/check-defer.py) bersama.
   Verifikasi manifest 52 proyek, urutan patch serta pelepasannya pada
   salinan bersih. Hentikan bila konflik baru muncul.
3. **Bangun stock lalu full pada pin yang sama.** Ikuti
   [panduan build](BUILD.md#integrasi-m35) dari cache terpisah. Bandingkan
   ekspor, CRC dan STG stock lama dengan stock baru, kemudian stock baru
   dengan full baru. Pisahkan perubahan upstream dari efek patch lokal.
   Periksa `i2c_bus_type`, `platform_bus_type`, `pci_bus_type` dan
   tracepoint IRQ. Periksa juga penambahan `disable_work` dan `enable_work`
   pada daftar virtual device tanpa mengubah daftar beku X6871.
4. **Bangun ulang seluruh modul dan Single Boot standar.** Gunakan artefak
   dari satu build. Periksa modpost, layout `struct rq`, struktur privat,
   KCFI, modul bertanda tangan, dependensi boot/recovery, AVB dan batas
   64 MiB. Jalankan [audit lokal 8/8](BUILD.md#verifikasi-lokal-m54)
   terhadap 3.961 simbol beku. Jika STG atau CRC berbeda, hentikan promosi,
   kelompokkan selisih per simbol dan konsumen, lalu tinjau solusi. Setiap
   usulan revisi acuan memerlukan keputusan serta commit tersendiri.
   Jangan menghasilkan acuan baru dari kandidat selama verifikasi.
5. **Uji perangkat dan ulangi build.** Ikuti ketentuan
   [M5–M8](PLAN.md#abi-lokal-x6871) untuk audit independen dan uji
   perangkat eksperimental. Jalankan matriks di bawah pada varian standar.
   Untuk KernelSU, siapkan dan periksa ramdisk yang sesuai dengan release
   baru. Ramdisk bawaan mengandung modul ber-vermagic 7.3.1 tanpa CRC impor
   yang dapat diaudit. Uji boot dan fungsi root secara terpisah.
6. **Putuskan pin sebelum D2.** Bila regresi muncul, kembali ke set lengkap
   7.3.1 dengan pin modul yang sama untuk mengulang uji. Catat keputusan
   dan penyebab di [TRACKER.md](TRACKER.md) dan hasil perangkat di
   [STATUS.md](STATUS.md). Lanjutkan D2 di atas satu baseline yang sudah
   dipilih. Aturan rilis publik tetap mengikuti [PLAN.md](PLAN.md).

## Matriks uji perangkat

| Area upstream | Uji pembanding terhadap kontrol |
|---|---|
| Rust Binder `efb488fd08fd` | Looper poll dan non-poll, completion biasa/tertunda, panggilan bertingkat, balasan gagal, thread keluar, Hiber freeze/thaw dan pemulihan prioritas |
| Driver core dan USB `6ad5071fbef6`, `16da5d271322`, `444dd434b508` | Probe tertunda, cabut-pasang USB, OTG, ADB, pergantian peran dan resume sebelum perubahan donor D2 |
| IRQ `62fa0acd3bd8`, `08aaea3e62b2` | Sensor, touch TWRP, FPSGO, aktivitas IRQ selama suspend/resume dan penutupan driver |
| Scheduler dan cgroup `0b5282963734`, `13610241843c` | CPU pause/resume, migrasi cgroup saat fork, NOHZ, PELT, Task Turbo dan VIP |
| CMA `46fb4c9be100` | Kamera, video, display dan beban alokasi buffer berulang |
| Exec `ababac26fb49` dan Single Boot | Urutan loader, firmware Goodix, Android hingga boot penuh, layanan jaringan, Wi-Fi dan data seluler |

**Belum diuji pada 7.3.2** — kompilasi GKI dan modul, ABI lokal 8/8,
pengemasan, boot, KernelSU dan regresi perangkat. ABI resmi AOSP tetap
`NOT RUN` pada kandidat ini. Pembanding Gerrit PS6 tetap dilaporkan terpisah.
