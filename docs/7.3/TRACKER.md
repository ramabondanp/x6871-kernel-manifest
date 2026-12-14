<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Tracker 7.3 — Isu Aktif, Patch Kompatibilitas, dan Known Limitation

Diperbarui: 2026-12-14 (UTC)

> Dokumen ini berfokus pada **akar masalah, bukti log, patch kompatibilitas
> sementara beserta syarat pelepasannya, isu terbuka, dan *known limitation***
> pada port X6871 di Linux 7.3.
> Untuk **status uji perangkat terkini, matriks subsistem, dan hash image
> rujukan**, lihat [`STATUS.md`](STATUS.md) (sumber tunggal status uji).

## 1. Ringkasan Isu

| Bagian | Topik | Status | Aksi / Syarat Pelepasan |
|---|---|---|---|
| §2.1 | `netd1shot-fail` (`netbpfload` tolak kernel `7.3.1` di Android 17) | **Selesai (compat)** | Patch [`netbpfload-uname-compat.patch`](../../experiment/7.3/patches/single-boot/netbpfload-uname-compat.patch) (`bfbf96a`); lepas di Android 18 / 27Q2+ |
| §2.2 | Firmware recovery GT9916 & haptic gagal `-2` | **Selesai** | Dua patch [`FIRMWARE-PATHS.md`](../../experiment/7.3/patches/common-7.3/FIRMWARE-PATHS.md) (`7341e46`, `f74a5f2`); sentuhan TWRP PASS di M6.2 |
| §2.3 | SELinux `SYSTEM__FIRMWARE_LOAD` pada policy vendor stock 6.12 | **Selesai (compat)** | Patch [`selinux-firmware-load-compat.patch`](../../experiment/7.3/patches/single-boot/selinux-firmware-load-compat.patch) (`aaa7012`); lepas saat policy vendor memberi izin `firmware_load` |
| §3.1 | `sensorhub` `ipi_comm_init` — `WARNING: kernel/workqueue.c:5951` | **Terbuka (non-fatal)** | Tambahkan flag eksplisit `WQ_PERCPU` atau `WQ_UNBOUND` di repo modul device |
| §3.2 | `trace_mmstat` — `system_unbound_wq` deprecated di 7.3 | **Terbuka (non-fatal)** | Migrasi ke `system_dfl_wq` di repo modul device |
| §3.3 | Reproduksi build independen bersih seri `aaa7012` | **Terbuka** | Ulangi [build independen M5.6](BUILD.md#build-independen-m56) dari direktori bersih sebelum M7/M8 |
| §3.4 | ABI resmi AOSP (`gki/aarch64/abi.stg` KMI 1) | **NOT RUN (upstream)** | Menunggu pembekuan KMI 1 `android18-7.3` (~Maret 2027); wajib 8/8 resmi untuk rilis |
| §4 | Verifikasi runtime fitur M3 & subsistem M7–M8 | **Known limitation / terbuka** | Uji runtime scheduler/PELT/VIP/EEVDF, Rust Binder `0x80`, kapasitas 512 B, IncFS, dan hardware penuh |

## 2. Blocker Bringup yang Sudah Diselesaikan (M6.1–M6.2)

### 2.1 `netd1shot-fail`: celah matriks versi Tethering APEX Android 17

- **Status:** **Selesai lewat kompatibilitas Single Boot** (`bfbf96a`, terverifikasi boot Android 17 penuh di M6.2).
- **Bukti log boot awal `7.3.1`:**

```text
NetBpfLoad: /apex/com.android.tethering/bin/netbpfload api:35/37.0/REL/3700 kver:7030001 (64-on-aarch64:4k) libbpf: v1.4 uid:0 rc:01 user:100
NetBpfLoad: Tethering APEX version 372038420
NetBpfLoad: Android V+ only supports LTS kernels.
NetBpfLoad: Unsupported kernel version (7030001).
reboot: Restarting system with command 'netd1shot-fail'
```

- **Akar masalah:** Tethering APEX Android 17 (`372038420`, cabang
  `android17-qpr2-release`) mengaktifkan varian program BPF `7.3+`
  (`ingress/stats`, `getsockopt/prog`, `setsockopt/prog` di `bpf/progs/netd.c`)
  hanya pada `Android 18 / 27Q2+`, sementara varian `26Q2` (`api:37.0.0=3700`)
  dibatasi `< 7.3`. Akibatnya `netbpfload` melewatkan ketiga program wajib
  tersebut lalu `netd1shot` memanggil `abort()`.
- **Penanganan:** [`netbpfload-uname-compat.patch`](../../experiment/7.3/patches/single-boot/netbpfload-uname-compat.patch)
  di `kernel/sys.c` (`override_release()`, aktif saat `CONFIG_SINGLE_BOOT_LOADER=y`)
  mengembalikan prefix rilis `6.18.255` khusus untuk proses `euid == 0` dengan
  `comm` `"netbpfload"` atau `"netd"`. Seluruh proses lain (`init`, `bpfloader`,
  `system_server`, `/proc/version`, `ro.kernel.version`) tetap membaca `7.3.1`.
  Tidak mengubah `UTS_RELEASE`, `VERMAGIC_STRING`, `.config`, atau simbol KMI;
  dapat dimatikan via cmdline `single_boot.netbpf_uname_compat=0`.
- **Syarat pelepasan:** hapus dari [`single-boot/series`](../../experiment/7.3/patches/single-boot/series)
  setelah perangkat memakai ROM Android 18 (`27Q2+`) atau Tethering APEX yang
  mendukung kombinasi `(26Q2 × 7.3)`.

### 2.2 Firmware recovery (`firmware_class.path` multi-direktori)

- **Status:** **Selesai** (`7341e46`, `f74a5f2`; sentuhan TWRP `gtx8_spi` terkonfirmasi aktif di M6.2).
- **Akar masalah:** parameter boot stock X6871 mengirim
  `firmware_class.path=/odm/firmware,/vendor/firmware`, tetapi pin `7.3.1`
  membacanya sebagai satu path tunggal. Pada recovery, probe SPI GT9916
  berhasil (PID 9916) namun permintaan `goodix_cfg_group.bin`,
  `goodix_firmware.bin`, dan `haptic_ram.bin` gagal dengan `-2` (`-ENOENT`)
  sehingga driver keluar sebelum mendaftarkan perangkat input.
- **Penanganan:** dua patch pada [`common-7.3/series`](../../experiment/7.3/patches/common-7.3/series)
  ([`FIRMWARE-PATHS.md`](../../experiment/7.3/patches/common-7.3/FIRMWARE-PATHS.md))
  memisahkan daftar direktori dan memvalidasi path dengan tes host
  `check-firmware.py`.
- **Syarat pelepasan:** lepas bila pin `common` baru sudah menyertakan patch
  multi-direktori `firmware_class.path` upstream yang setara.

### 2.3 SELinux `SYSTEM__FIRMWARE_LOAD` pada policy vendor stock 6.12

- **Status:** **Selesai lewat kompatibilitas Single Boot** (`aaa7012`, terverifikasi di M6.2).
- **Akar masalah:** kernel `6.18+`/`7.3` menegakkan izin SELinux
  `SYSTEM__FIRMWARE_LOAD` saat `kernel_read_file`/`kernel_load_data` memuat
  firmware (`mali_csffw.bin`, `conninfra.cfg`, `haptic_ram.bin`). Policy
  vendor stock X6871 berbasis 6.12 belum memberikan izin ini ke domain
  `kernel`, sehingga pembacaan firmware ditolak dengan `-13` (`-EACCES`) saat
  enforcing (lihat juga [`SELINUX-6.18.md`](../guides/SELINUX-6.18.md)).
- **Penanganan:** [`selinux-firmware-load-compat.patch`](../../experiment/7.3/patches/single-boot/selinux-firmware-load-compat.patch)
  melewati cek `SYSTEM__FIRMWARE_LOAD` khusus untuk `READING_FIRMWARE` /
  `LOADING_FIRMWARE` saat `CONFIG_SINGLE_BOOT_LOADER=y`. Cek SELinux untuk
  modul, policy, kexec, dan sertifikat tetap aktif.
- **Syarat pelepasan:** hapus dari [`single-boot/series`](../../experiment/7.3/patches/single-boot/series)
  ketika `vendor_sepolicy.cil` dan `vendor_file_contexts` perangkat sudah
  mendukung izin `firmware_load`.

## 3. Isu Terbuka (Non-Fatal & Reproduksi)

### 3.1 `sensorhub` `ipi_comm_init` — `WARNING: kernel/workqueue.c:5951`

- **Status:** **Terbuka (non-fatal saat boot).**
- **Akar masalah:** Linux 7.3 mewajibkan `alloc_workqueue()` menyertakan salah
  satu flag `WQ_PERCPU` atau `WQ_UNBOUND` secara eksplisit. Pemanggilan di
  `ipi_comm_init()` (`ipi_comm.c`, modul `sensorhub`) masih memanggil
  `alloc_workqueue()` tanpa flag tersebut sehingga memicu
  `WARNING: kernel/workqueue.c:5951` saat inisialisasi boot.
- **Rencana perbaikan:** tambahkan flag eksplisit (`WQ_PERCPU` atau
  `WQ_UNBOUND` sesuai konteks eksekusi handler IPI) di cabang
  `x6871-android18-7.3` repo `alps-kernel_device_modules`, lalu perbarui
  `full.lock`.

### 3.2 `trace_mmstat` — `system_unbound_wq` deprecated di 7.3

- **Status:** **Terbuka (non-fatal saat boot).**
- **Akar masalah:** `mmstat_work_handler` di `trace_mmstat` masih menjadwalkan
  pekerjaan ke `system_unbound_wq` yang sudah *deprecated* pada Linux 7.3
  (digantikan `system_dfl_wq`).
- **Rencana perbaikan:** migrasikan pemanggilan ke `system_dfl_wq` di cabang
  `x6871-android18-7.3` repo `alps-kernel_device_modules`.

### 3.3 Reproduksi build independen bersih seri `aaa7012`

- **Status:** **Terbuka.**
- **Keterangan:** paket M6.2 dibangun dengan GKI inkremental dan relink Single
  Boot di atas cache M4. Sebelum memasuki evaluasi final M7/M8, ulangi
  [build independen M5.6](BUILD.md#build-independen-m56) dari ruang kerja
  bersih tanpa cache sebelumnya untuk memastikan reproduksibilitas penuh seri
  `aaa7012` (atau seri baru setelah fix §3.1–§3.2).

### 3.4 ABI resmi AOSP (`gki/aarch64/abi.stg` KMI 1)

- **Status:** **NOT RUN (menunggu upstream AOSP).**
- **Keterangan:** pin `common` `f737500ce56a` (Linux `7.3.1`, KMI 0) belum
  memiliki `gki/aarch64/abi.stg` resmi. Pembanding diagnostik Gerrit 4468023
  PS6 (Linux `7.3.0`, status `NEW`) mencatat 6/8 akibat perbedaan revisi kernel
  dan 1.075 simbol non-KMI X6871 `notrim`. Pembekuan KMI 1 AOSP diperkirakan
  sekitar Maret 2027; kandidat rilis publik tetap mensyaratkan **8/8 ABI resmi**.

## 4. Known Limitation & Cakupan Uji M7–M8

Butir berikut lulus audit statis dan tes host di M3.6/M5, tetapi perilaku
aktualnya di perangkat masih perlu dibuktikan di M7–M8 (rincian statis lihat
[`M3.6-AUDIT.md`](../archive/7.3/M3.6-AUDIT.md)):

- **Scheduler, PELT, VIP, EEVDF, dan proxy execution:** `sizeof(struct rq)`
  berubah dari `5.248` ke `5.312` byte akibat `clock_task_mult` (dipertahankan
  untuk jalur DPT idle; 12 modul pemakai `runqueues` cocok Build ID dan 8 offset
  clock). Perlu uji runtime CPU pause/resume, NOHZ, migrasi task, perubahan
  multiplier PELT (1, 2, 4), dan interaksi VIP dengan EEVDF/proxy execution.
- **Alokasi data per task (`android_task_vendor_data_size`):** `struct mtk_task`
  berukuran `472` byte (tersisa `40` byte dari bootarg stock `512` byte).
  Perlu konfirmasi nilai alokasi aktual di `dmesg` perangkat saat boot.
- **Rust Binder & `TF_DEFER_COMPLETE` (`0x80`):** 7 hook lokal + port flag
  `0x80` menggantikan jalur Binder C untuk Task Turbo, VIP Engine, dan Hiber.
  Perlu uji runtime transaksi bersarang, balasan gagal/thread mati, freeze/thaw
  Hiber, serta konfirmasi pemakaian flag `0x80` dan urutan `BR_*` di SP20.
- **IncFS & pengguna VIP (`videogo`, `mtk_game`, `mtk-vcodec-sys-api`):** perlu
  uji instalasi inkremental IncFS, pemanggilan ioctl aktual Mali/VideoGo, dan
  jalur VIP pada enkode video/game.
- **Keterbatasan bawaan dari 6.18-lts yang ikut berlaku:** ADSP tetap `disabled`
  di DTB stock, dan `fpsgo`/`trans_sched` tetap tanpa source wrapper
  (lihat [`docs/6.18/TRACKER.md`](../6.18/TRACKER.md)).
