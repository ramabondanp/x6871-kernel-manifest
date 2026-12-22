<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana migrasi X6871 ke AOSP 7.3.2

> **Arsip historis (*read-only*):** rencana ini sudah selesai dan dipromosikan
> sebagai pin aktif. Untuk status terkini, lihat
> [`STATUS.md`](../../7.3/STATUS.md) dan [`TRACKER.md`](../../7.3/TRACKER.md).

14 Desember 2026 · **Selesai dan dipromosikan sebagai pin aktif utama 7.3 (`3859d07ba248`, commit `6eeacee` & `df3fdcc`).**

> **Tindak lanjut:** perubahan pasca-7.3.2 (`3859d07ba248` →
> `3006a2e4ab01`) dianalisis di
> [AOSP-7.3.2-FOLLOWUP.md](AOSP-7.3.2-FOLLOWUP.md) dan sudah dipromosikan
> lewat commit `c56c966`.

> **Catatan historis kriteria ABI:** verifikasi 7.3.2 di dokumen ini (termasuk
> `df3fdcc`) memakai acuan beku M5.3 yang berlaku saat itu. Kriteria ABI lokal
> aktif kini memakai ABI build `full` terbaru + allowlist `x6871.raw`; lihat
> [`PLAN.md`](../../7.3/PLAN.md#abi-lokal-x6871).

Migrasi `kernel/common` ke AOSP `7.3.2` (`3859d07ba248`) dengan modul pasca-D1
(`715adc54251f` / `373c51c28a58`) telah dibangun penuh (`stock` + `full` +
Single Boot standar dan KernelSU), diuji boot Android 17 di Infinix GT 20 Pro
(`STATUS.md`), dan dibekukan ulang acuan ABI lokal M5.2/M5.3-nya (`8/8` lokal
PASS) sebelum melanjutkan [D2](MTK-COMMON-D1-D3.md#d2-storage-usbtype-c-dan-buspmic-inti).

**Ringkasan hasil eksekusi:** konflik Rust Binder (`efb488fd08fd`) diadaptasi
bersama `check-defer.py`; build `stock` (`17.995` ekspor, `+46` VFIO/pKVM),
`full` (`18.060` ekspor, `502` modul terpaket, `0` unresolved), dan Single
Boot (`46.391.296` B unpadded) lulus seluruh audit statis; `stgdiff` terhadap
acuan lama `7.3.1` mengonfirmasi 10 perubahan struct murni upstream (`0`
`non_kmi`, `0` impor `vmlinux` baru). Setelah boot berhasil, pin aktif dan
acuan lokal M5.2/M5.3 diperbarui (`3.961` simbol = `2.888` KMI + `1.073`
X6871, `8/8` lokal PASS). Detail hash image dan uji perangkat terkini dirawat
di [STATUS.md](../../7.3/STATUS.md).

## Revisi yang dibandingkan

| Komponen | Acuan |
|---|---|
| Manifest X6871 pasca-D1 | `7e03947ec019` (baseline kode D1b; rencana awal di `fab57892669b`) |
| Device dan vendor [full.lock](../../../experiment/7.3/full.lock) | `715adc54251f` dan `373c51c28a58` |
| AOSP `kernel/manifest` cabang `common-android18-7.3` | `738ede0f697c93681f733c53c31c76dc0e0cd07e` tetap |
| [Superproject AOSP](https://android.googlesource.com/kernel/superproject/+/470fcf4b017756dbdb2663dcc87ee7d06a8fc9d1) | `470fcf4b017756dbdb2663dcc87ee7d06a8fc9d1` (sebelumnya `0349f6bce743`) |
| Pin aktif `android18-7.3` | `f737500ce56abe03552e81a470e40e78f905e98f` |
| [Kandidat 7.3.2 terbaru](https://android.googlesource.com/kernel/common/+/3859d07ba248c7b8bb6f26391665fed28b5983d6) | `3859d07ba248c7b8bb6f26391665fed28b5983d6` (sebelumnya `331a65dde90f`) |

Dari 48 proyek AOSP dalam profil, 47 cocok dengan superproject dan hanya
`common` berubah. Pertahankan Kleaf, Clang r596125, Rust 1.98.1.p1, dua
proyek Motorola dan kedua pin modul. Tetap pada cabang `android18-7.3`.
Kandidat masih 7.3.2 KMI 0 tanpa `gki/aarch64/abi.stg` resmi.

[Rentang Gitiles](https://android.googlesource.com/kernel/common/+log/f737500ce56abe03552e81a470e40e78f905e98f..3859d07ba248c7b8bb6f26391665fed28b5983d6)
mencakup 817 commit (749 commit dari tinjauan sebelumnya hingga
`331a65dde90f` ditambah 68 commit baru pada
`331a65dde90f..3859d07ba248`). Rinciannya: 548 commit Linux stable, 268
commit Android dan satu
[merge 7.3.2](https://android-review.googlesource.com/c/kernel/common/+/4508285).
Dari 268 commit Android, 266 berada di area KVM, pKVM, VFIO, pvIOMMU dan
virtualisasi (seluruh 68 commit baru sejak `331a65dde90f` berada di area
ini), sedangkan dua lainnya menyentuh CMA dan daftar simbol `virtual_device`.
Perubahan bersih mencakup 550 file (+19.019, −3.374 baris; tambahan sejak
`331a65dde90f`: 59 file, +4.687, −150 baris).

Selain kode sumber, dua commit baru (`220b1fe7b` dan `adecae443`)
mengaktifkan empat opsi built-in di `arch/arm64/configs/gki_defconfig`:
`CONFIG_VFIO=y`, `CONFIG_VFIO_PKVM_IOMMU=y`, `CONFIG_VFIO_PLATFORM=y`, dan
`CONFIG_PKVM_PVIOMMU=y`. Gunakan satu pin utuh agar riwayat merge dan
dependensi tetap konsisten, serta periksa dampaknya pada ukuran `Image`
terhadap batas 64 MiB Single Boot.

## Hasil pemeriksaan awal

### Konflik Rust Binder

Tidak ada file patch lokal tambahan yang disentuh dalam 68 commit baru
(`331a65dde90f..3859d07ba248`). Tiga file yang disentuh seri lokal tetap
sama: `kernel/sched/ext/ext.c`, `fs/exec.c`, dan
`drivers/android/binder/thread.rs`. Patch untuk `ext.c` dan `exec.c` masih
dapat diterapkan. Seri asli berhenti pada patch ke-8 dari 10 di
[common-7.3/series](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series).
Hunk lama baris 1532 di `drivers/android/binder/thread.rs` dalam
[binder-defer-complete.patch](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/binder/binder-defer-complete.patch)
mengabaikan hasil `push_work(completion)`.

[Perubahan upstream efb488fd08fd](https://android.googlesource.com/kernel/common/+/efb488fd08fd9993d5bad6b6e2848d12a16e1a3a)
membangunkan pemantau epoll ketika thread mengantrekan pekerjaan untuk
dirinya sendiri. Pin `3859d07ba248` tetap belum menyediakan
`TF_DEFER_COMPLETE`. Pencarian pesan commit Gerrit untuk flag ini pada
cabang yang sama juga belum menemukan padanan pada tanggal tinjauan.

Saat mengadaptasi [port Binder](../../../experiment/7.3/patches/common-7.3/binder/RUST-BINDER.md),
pertahankan kedua perilaku berikut.

- Balasan sukses dengan bit `0x80` memakai `push_work_deferred`. Jangan
  memicu notifikasi langsung hanya karena completion ditunda.
- Balasan biasa memakai `push_work`. Setelah lock thread dilepas, panggil
  `notify_poll(false)` hanya untuk `PushWorkRes::OkNotifyPoll`. Pertahankan
  urutan `deliver_reply` serta perubahan upstream pada jalur lain.

| Pemeriksaan di salinan terpisah (`3859d07ba248`) | Hasil |
|---|---|
| Seri asli pada 7.3.1 | 10 patch integrasi dan 3 Single Boot diterapkan dan dibalik bersih |
| Seri asli pada 7.3.2 | Tujuh patch pertama lulus, patch kedelapan konflik pada hunk `thread.rs` yang sama, tujuh patch dibalik bersih |
| Simulasi 7.3.2 dengan satu hunk Binder disesuaikan | 13/13 lulus `git apply --index`, `git diff --cached --check` dan pelepasan terbalik hingga tree awal identik (`563147a73baa`) |
| Uji host antrean Binder | Harness lama gagal `E0599` karena model `Process` tidak memiliki `notify_poll`. Simulasi dengan penghitung notifikasi lulus untuk non-poll, poll (`LooperFlag::Poll`), penundaan `0x80` tanpa notifikasi dan urutan FIFO |
| Uji host firmware dan init | `check-firmware.py` dan `check-init.py` (30 kegagalan tahap, 6 RVH penuh, 2 sukses, 1 RVH bersama) lulus seluruhnya |
| [Perbandingan UAPI arm64](../../../experiment/7.3/tools/checks/compare-uapi.py) | `include/uapi/linux/android/binder.h` tetap 0 baris diff sepanjang `f737500ce56a..3859d07ba248`. Tambahan UAPI baru hanya `kvm.h` dan `vfio.h` di luar set X6871 (119 perintah dan 124 layout tetap sama terhadap acuan 6.18) |

Penyesuaian patch dan harness hanya dipakai untuk simulasi. Pengujian host
menggunakan pengganti lock dan antrean. Perilaku epoll, konkurensi Binder
serta boot SP20 masih perlu diperiksa di perangkat.

### ABI dan pemakai modul

Uji Clang arm64 memakai konfigurasi serta header hasil build 7.3.1 dengan
dua set header sumber (`7.3.1` vs `3859d07ba248`). Enam struct berikut
terdapat dalam STG lokal beku M5.3 dan mengalami perubahan layout atau
prototipe.

| Tipe | Ukuran 7.3.1 → simulasi 7.3.2 | Hal yang harus diperiksa |
|---|---|---|
| `struct device_type` | 48 → 56 byte | `need_parent_lock` ditambahkan pada offset 48 byte |
| `struct bus_type` | 168 → 168 byte | Anggota `need_parent_lock` pada offset 161 byte dihapus |
| `struct irqaction` | 128 → 128 byte | Anggota baru `thread_dtor` ditambahkan pada offset 96 byte (mengisi padding; ukuran total tetap) |
| `struct pkvm_module_ops` | 712 → 728 byte | Baru sejak `331a65dde90f`: `device_register_ops` (offset 456) dan `iommu_register_pviommu_drv` (offset 464) ditambahkan sebelum `ANDROID_KABI_RESERVE` |
| `struct pkvm_iommu_ops` | 112 → 128 byte | Baru sejak `331a65dde90f`: prototipe `init` berubah ke `init(pkvm_handle_t drv_id)`, ditambah `dev_block_dma` (offset 112) dan `get_iommu_token_by_id` (offset 120) |
| `struct kvm_hyp_iommu_domain` | 24 → 32 byte | Baru sejak `331a65dde90f`: anggota `void *owner` ditambahkan pada offset 24 byte |

Ketiga struct pKVM baru di atas terjangkau dari graf tipe STG lokal beku M5.3
melalui `struct module` → `struct pkvm_el2_module`
(`arch/arm64/include/asm/module.h`), sehingga akan ikut muncul saat `stgdiff`
dijalankan. Pada level CRC `genksyms` modul OOT, `asm/module.h` hanya
melakukan *forward declaration* untuk `struct pkvm_module_ops`, sehingga
dampak CRC terbatas pada modul yang langsung menyertakan
`asm/kvm_pkvm_module.h`.

Pemetaan ulang dependensi kompilasi pada build pasca-D1 (`715adc54251f`,
**386 modul OOT terpaket** dari 446 direktori build) mencatat pemakaian
header terdampak sebagai berikut (angka saling tumpang tindih):

| Header berubah | Modul OOT terpaket D1 (total build) | Catatan |
|---|---|---|
| `include/linux/device/bus.h` | 372 (426) | Membawa `struct bus_type` |
| `include/linux/device.h` | 371 (425) | Membawa `struct device_type` |
| `include/linux/interrupt.h` | 270 (302) | Membawa `struct irqaction` |
| `arch/arm64/include/asm/kvm_pkvm_module.h` | 4 (4) | `cmdq-sec-drv`, `mtk-cmdq-drv-ext`, `mtk_sec_heap`, `trusted_mem` |
| `include/net/mptcp.h` | 2 (2) | `hiber`, `mddp` |
| `arch/arm64/include/asm/kvm_host.h`, `uapi/linux/kvm.h` | 1 (2–3) | `mtk-swpm-perf-arm-pmu-legacy` |
| `include/linux/arm-smccc.h` | 386 (446) | Perubahan `331a65dde90f..3859d07ba248` hanya makro konstanta HVC (tanpa perubahan struct/ABI) |

Jumlah modul yang CRC-nya benar-benar berubah baru diketahui setelah
kompilasi penuh pada pin `3859d07ba248`.

## Urutan penerapan

1. **Siapkan kontrol dan pemulihan.** Gunakan [status uji D1](../../7.3/STATUS.md)
   untuk memilih image pembanding. Catat pin, konfigurasi, Build ID,
   firmware SP20 dan hasil boot kontrol. Simpan image pemulihan beserta
   checksum. Sediakan ruang untuk output baru. Build sebelumnya memakai
   sekitar 19 GiB untuk direktori full dan Single Boot saja.
2. **Perbarui kandidat secara terisolasi.** Sinkronkan SHA `common` ke
   `3859d07ba248c7b8bb6f26391665fed28b5983d6` di
   [overlay](../../../experiment/7.3/local_manifest-7.3.xml) dan konstanta
   `PIN` di [verifier M5](../../../experiment/7.3/tools/abi/verify-m5.py).
   Perbarui hunk Binder, dokumentasi asal patch dan
   [tes antrean](../../../experiment/7.3/tests/binder/check-defer.py) bersama.
   Verifikasi manifest 52 proyek, urutan patch serta pelepasannya pada
   salinan bersih. Hentikan bila konflik baru muncul.
3. **Bangun stock lalu full pada pin yang sama.** Ikuti
   [panduan build](../../7.3/BUILD.md#integrasi-m35) dari cache terpisah. Bandingkan
   ekspor, CRC dan STG stock lama dengan stock baru, kemudian stock baru
   dengan full baru. Pisahkan perubahan upstream dari efek patch lokal.
   Periksa `i2c_bus_type`, `platform_bus_type`, `pci_bus_type`, tracepoint
   IRQ, serta ketiga struct pKVM baru (`pkvm_module_ops`, `pkvm_iommu_ops`,
   `kvm_hyp_iommu_domain`) dan dampak keempat opsi built-in `gki_defconfig`
   baru terhadap ukuran `Image`. Periksa juga penambahan `disable_work` dan
   `enable_work` pada daftar virtual device tanpa mengubah daftar beku
   X6871.
4. **Bangun ulang seluruh modul dan Single Boot standar.** Gunakan artefak
   dari satu build. Periksa modpost, layout `struct rq`, struktur privat,
   KCFI, modul bertanda tangan, dependensi boot/recovery, AVB dan batas
   64 MiB. Jalankan [audit lokal 8/8](../../7.3/BUILD.md#verifikasi-lokal-m54)
   terhadap 3.961 simbol beku. Jika STG atau CRC berbeda, hentikan promosi,
   kelompokkan selisih per simbol dan konsumen, lalu tinjau solusi. Setiap
   usulan revisi acuan memerlukan keputusan serta commit tersendiri.
   Jangan menghasilkan acuan baru dari kandidat selama verifikasi.
5. **Uji perangkat dan ulangi build.** Ikuti ketentuan
   [M5–M8](../../7.3/PLAN.md#abi-lokal-x6871) untuk audit independen dan uji
   perangkat eksperimental. Jalankan matriks di bawah pada varian standar.
   Untuk KernelSU, siapkan dan periksa ramdisk yang sesuai dengan release
   baru. Ramdisk bawaan mengandung modul ber-vermagic 7.3.1 tanpa CRC impor
   yang dapat diaudit. Uji boot dan fungsi root secara terpisah.
6. **Putuskan pin sebelum D2.** Bila regresi muncul, kembali ke set lengkap
   7.3.1 dengan pin modul yang sama untuk mengulang uji. Catat keputusan
   dan penyebab di [TRACKER.md](../../7.3/TRACKER.md) dan hasil perangkat di
   [STATUS.md](../../7.3/STATUS.md). Lanjutkan D2 di atas satu baseline yang sudah
   dipilih. Aturan rilis publik tetap mengikuti [PLAN.md](../../7.3/PLAN.md).

## Matriks uji perangkat

| Area upstream | Uji pembanding terhadap kontrol |
|---|---|
| Rust Binder `efb488fd08fd` | Looper poll dan non-poll, completion biasa/tertunda, panggilan bertingkat, balasan gagal, thread keluar, Hiber freeze/thaw dan pemulihan prioritas |
| Driver core dan USB `6ad5071fbef6`, `16da5d271322`, `444dd434b508` | Probe tertunda, cabut-pasang USB, OTG, ADB, pergantian peran dan resume sebelum perubahan donor D2 |
| IRQ `62fa0acd3bd8`, `08aaea3e62b2` | Sensor, touch TWRP, FPSGO, aktivitas IRQ selama suspend/resume dan penutupan driver |
| Scheduler dan cgroup `0b5282963734`, `13610241843c` | CPU pause/resume, migrasi cgroup saat fork, NOHZ, PELT, Task Turbo dan VIP |
| CMA `46fb4c9be100` | Kamera, video, display dan beban alokasi buffer berulang |
| pKVM / VFIO / pvIOMMU `220b1fe7b`, `adecae443`, `3859d07ba` | Pastikan empat opsi built-in baru tidak menambah error probe/boot pada X6871 serta modul `cmdq-sec-drv`, `mtk-cmdq-drv-ext`, `mtk_sec_heap`, dan `trusted_mem` tetap dimuat normal |
| Exec `ababac26fb49` dan Single Boot | Urutan loader, firmware Goodix, Android hingga boot penuh, layanan jaringan, Wi-Fi dan data seluler |

**Hasil & sisa uji pada 7.3.2 (`3859d07ba248`)** — kompilasi `stock` + `full`
+ modul, audit statis (`3/3` struct privat, `90` KCFI, DWARF `struct rq`),
repack Single Boot standar & KernelSU (`32769`), ABI lokal **8/8 PASS** pada
acuan M5.3 `7.3.2` (`df3fdcc`), serta boot awal Android 17 sudah diverifikasi
(rincian hash dan bukti di [STATUS.md](../../7.3/STATUS.md)). Yang masih terbuka: uji
fungsional aktif M7–M8, re-uji TWRP dan fungsi root KernelSU di perangkat,
build independen bersih M5.6 terhadap acuan beku `df3fdcc`, dan ABI resmi AOSP
KMI 1 (**NOT RUN**).
