<!-- SPDX-License-Identifier: GPL-2.0-only -->

> **Arsip saat audit D9.5** · Sumber `4847424`. Status dan instruksi di bawah
> berlaku pada saat pencatatan. Lihat [status aktif](../../7.3/STATUS.md)
> dan [pekerjaan scheduler dan DVFS](SCHED-DVFS-D9.md).

# Tracker 7.3 — Isu Aktif, Patch Kompatibilitas, dan Known Limitation

Diperbarui: 2026-12-17 (UTC)

> Dokumen ini berfokus pada **akar masalah, bukti log, patch kompatibilitas
> sementara beserta syarat pelepasannya, isu terbuka, dan *known limitation***
> pada port X6871 di Linux 7.3.
> Untuk **status uji perangkat terkini, matriks subsistem, dan hash image
> rujukan**, lihat [`STATUS.md`](BUILD-HISTORY.md) (sumber tunggal status uji).
>
> **Kebijakan verifikasi fungsional (global, 16 Desember 2026):** verifikasi
> fungsional fitur/perangkat (D1–D8, M7–M8) dilonggarkan/ditunda sampai
> muncul bug yang benar-benar terasa. Boot, build, audit statis, dan ABI
> lokal 8/8 tetap wajib; checklist tiap tahap menjadi panduan regresi, bukan
> blocker.

## 1. Ringkasan Isu

| Bagian | Topik | Status | Aksi / Syarat Pelepasan |
|---|---|---|---|
| §2.1 | `netd1shot-fail` (`netbpfload` tolak kernel `7.3` di Android 17) | **Selesai (compat)** | Patch [`netbpfload-uname-compat.patch`](../../../experiment/7.3/patches/single-boot/netbpfload-uname-compat.patch) (`bfbf96a`); lepas di Android 18 / 27Q2+ |
| §2.2 | Firmware recovery GT9916 & haptic gagal `-2` | **Selesai** | Dua patch [`FIRMWARE-PATHS.md`](../../../experiment/7.3/patches/common-7.3/firmware/FIRMWARE-PATHS.md) (`7341e46`, `f74a5f2`); sentuhan TWRP PASS di M6.2 |
| §2.3 | SELinux `SYSTEM__FIRMWARE_LOAD` pada policy vendor stock 6.12 | **Selesai (compat)** | Patch [`selinux-firmware-load-compat.patch`](../../../experiment/7.3/patches/single-boot/selinux-firmware-load-compat.patch) (`aaa7012`); lepas saat policy vendor memberi izin `firmware_load` |
| §3.1 | `alloc_workqueue()` tanpa `WQ_PERCPU`/`WQ_UNBOUND` (`sensorhub` + 6 sibling) | **Boot 7.3.2 PASS (cek `dmesg` M7)** | Fix `57422f8260f5` (device) & `e8d1217da5ec` (vendor), 8/8 ABI lokal PASS; konfirmasi `dmesg` bersih di M7 |
| §3.2 | `system_wq` / `system_unbound_wq` deprecated (`trace_mmstat` + 11 modul) | **Boot 7.3.2 PASS (cek `dmesg` M7)** | Fix `e93d6f1d083c` (device) & `373c51c28a58` (vendor), 8/8 ABI lokal PASS (kedua simbol hilang dari `x6871.raw` 7.3.2); konfirmasi `dmesg` bersih di M7 |
| §3.3 | Off-by-one hex truncation `cmdq_mdp_check_TF_address()` (`mdp_common.c`) | **Boot 7.3.2 PASS** | Fix `63388444bc46` (device, `Fixes: 0f74e885855b`), 8/8 ABI lokal PASS |
| §3.4 | Reproduksi build independen bersih seri final | **Terbuka** | Ulangi [build independen M5.6](https://github.com/ramabondanp/x6871-kernel-manifest/blob/41ac67f7291de2203c12f41cac054fef650607a4/docs/7.3/BUILD.md#build-independen-m56) dari direktori bersih pada pin LTS `7.3.5` (`01edf3f5566f`, 11 patch) dengan kriteria ABI lokal aktif sebelum M7/M8 |
| §3.5 | ABI resmi AOSP (`gki/aarch64/abi.stg` KMI 1) | **NOT RUN (upstream)** | Menunggu pembekuan KMI 1 `android18-7.3` (~Maret 2027); wajib 8/8 resmi untuk rilis |
| §3.6 | Tahap D1 (D1a + D1b: 22 perbaikan modul aktif X6871 dari donor `aef3e66c196f`) | **Boot 7.3.2 PASS (uji aktif M7)** | 22 commit atomik `cb1bc85`..`715adc54251f` (device), 8/8 ABI lokal PASS; rincian di [`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#d1-perbaikan-bug-terverifikasi-dan-driver-umum) |
| §3.7 | Tahap D2 (D2.1–D2.3: 9 perbaikan UFS/RPMB, Type-C PD/MT6375, MTU3, xHCI, I2C, RTC, Clock) | **8/8 ABI lokal PASS kriteria aktif; boot tercakup pada D3 (boot-only)** | 9 commit atomik `28368a3`..`e18bd02fd975` (device); rincian di [`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#d2-storage-usbtype-c-dan-buspmic-inti) |
| §3.8 | Tahap D3 (FM `own_lock`, ConnSCP retry bound, RPC/CCMNI IMS flag) | **8/8 ABI lokal PASS kriteria aktif; boot D3 PASS (boot-only); kriteria fungsional ditunda** | 3 commit atomik `9c41382`, `21be439` (device) dan `08408dc` (vendor); rincian di [`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#d3-modem-5g-dan-konektivitas) |
| §3.9 | Tindak lanjut kernel D3.1 (`mtu3` trace, `cache-parity` IRQ, FM `hw_id`/retry) | **Build penuh + Single Boot + 8/8 ABI lokal PASS; boot kandidat promosi PASS (konfirmasi pengguna)** | 4 commit `d7e5713`, `4c3b74d` (device) dan `ddb3e94`, `edd0f40` (vendor); rincian di [`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#tindak-lanjut-kernel-d31) |
| §3.10 | Promosi pin AOSP `3006a2e4ab01` (pasca-7.3.2) | **Selesai: pin aktif `3006a2e4ab01`; build + audit 8/8 + boot PASS (konfirmasi pengguna)** | 9 commit upstream dianalisis di [`AOSP-7.3.2-FOLLOWUP.md`](AOSP-7.3.2-FOLLOWUP.md); commit promosi `c56c966` |
| §3.11 | Tahap D4 (fabric/IOMMU/heap/CMDQ, SCP/VCP, APUSYS) | **19 kandidat diterapkan (20 commit); build + Single Boot + 8/8 ABI lokal PASS; boot PASS (boot-only; bukti dmesg); fungsional dilonggarkan sampai bug jelas** | 20 commit atomik `41653e0`..`457c128` (device); APU-5 gugur karena API 7.3; rincian di [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#d4-fabric-multimedia-co-processor-dan-apusys) |
| §3.12 | WARNING boot D4/LTS: `mtk-scpsys`/clk/regulator dan alokasi `sbe_kthread`/`AppInit1` | **Terbuka untuk scpsys/`AppInit1`; alokasi order-5 SBE sudah diperbaiki D5.3-1 dan `page allocation failure` tidak muncul pada boot D5** | Detail di [§3.12](#312-warning-boot-d4-mtk-scpsysclkregulator-dan-alokasi-sbe); scpsys/`AppInit1` belum ada fix |
| §3.13 | Migrasi pin `kernel/common` ke `android18-7.3-lts` (7.3.5) | **Aktif: build + Single Boot + 8/8 ABI lokal + boot PASS (boot-only, varian KernelSU)** | Detail di [§3.13](#313-migrasi-pin-common-ke-lts); lepas patch kbuild setelah LTS memuat `3006a2e4ab01` |
| §3.14 | Tahap D5 (daya/thermal, GPU GED/gpu_bm, FPSGO/SBE/Game, CPUFreq/DVFS) | **13 kandidat diterapkan (13 commit); build + Single Boot + 8/8 ABI lokal PASS; boot PASS (boot-only, varian KernelSU, bukti dmesg); fungsional dilonggarkan sampai bug jelas** | 13 commit atomik `1d88d52`..`b872f53` (device); rincian di [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#d5-daya-thermal-gpu-gedgpueb-fpsgosbe-dan-cpufreq) |
| §3.15 | Tahap D6 (scheduler, Task Turbo, VIP) | **8 kandidat diterapkan (10 commit); build + Single Boot + 8/8 ABI lokal PASS; boot PASS (boot-only, varian KernelSU, bukti dmesg); fungsional dilonggarkan sampai bug jelas** | 10 commit `31418a6`..`dadc875` (device), termasuk 2 commit hardening; `candidate.stg` `dabdd8e0…` identik D5; rincian di [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#d6-scheduler-task-turbo-dan-vip) |
| §3.16 | Tahap D7 (display/DRM, MML, MDP legacy, VCodec, kamera, sensor/OIS) | **13 kandidat diterapkan (13 commit: 10 device, 3 vendor); build + Single Boot + 8/8 ABI lokal PASS; boot PASS (boot-only, varian KernelSU, bukti dmesg; 1 warning page allocation pasca-boot)** | 10 commit device `47ad4d8`..`6f6effe` dan 3 commit vendor `8403214`..`38c8dd3`; `candidate.stg` `dabdd8e0…` identik D6; rincian di [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#d7-display-mdpmml-video-dan-kamera) |
| §3.17 | Tindak lanjut D6 dan D7 | **Build penuh, Single Boot, dan 8/8 ABI lokal PASS melalui D7.1, boot KernelSU PASS** | Device `cf76ee0` ikut D7.1; rincian di [§3.18](#318-d71-revert-sinkronisasi-cache-kamera) |
| §3.18 | D7.1 dan kamera | **Hang sesi kedua tetap terjadi** | HAL menunggu buffer saat membuat permintaan pengisi. Seluruh buffer P1 pada transisi yang ditelusuri sudah kembali. |
| §3.19 | D7.2 dan kamera | **APU terhubung, pergantian mode PASS** | AI AF bawaan. Warning refcount CCD masih muncul. |
| §3.20 | Foto malam hitam | **HAL gagal membaca kode sensor** | Cocokkan jalur sysfs dengan driver bawaan, lalu uji ulang Malam dan Super Malam. |
| §4 | Verifikasi runtime fitur M3 & subsistem M7–M8 | **Known limitation / terbuka** | Uji runtime scheduler/PELT/VIP/EEVDF, Rust Binder `0x80` + `notify_poll`, kapasitas 512 B, IncFS, dan hardware penuh |

Catatan: hasil **8/8 ABI lokal** D1 dan audit M5.3 di bawah tercatat dengan
kriteria acuan beku M5.3 yang berlaku saat audit. D2, D3, D3.1, promosi
`3006a2e4ab01`, dan D4 sudah diverifikasi ulang pada 15 Desember 2026,
kandidat LTS 7.3.5 + D4 pada 16 Desember 2026, kandidat 7.3.5 + D5 pada
16 Desember 2026, kandidat 7.3.5 + D6 pada 16 Desember 2026, serta kandidat
7.3.5 + D7 pada 16 Desember 2026 (build, audit lokal, dan boot perangkat
boot-only), dengan kriteria ABI lokal aktif
(ABI build `full` terbaru + allowlist `x6871.raw`,
[`PLAN.md`](../../7.3/PLAN.md#abi-lokal-x6871)); checkpoint berikutnya wajib memakai
kriteria aktif.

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
- **Penanganan:** [`netbpfload-uname-compat.patch`](../../../experiment/7.3/patches/single-boot/netbpfload-uname-compat.patch)
  di `kernel/sys.c` (`override_release()`, aktif saat `CONFIG_SINGLE_BOOT_LOADER=y`)
  mengembalikan prefix rilis `6.18.255` khusus untuk proses `euid == 0` dengan
  `comm` `"netbpfload"` atau `"netd"`. Seluruh proses lain (`init`, `bpfloader`,
  `system_server`, `/proc/version`, `ro.kernel.version`) tetap membaca `7.3.1`.
  Tidak mengubah `UTS_RELEASE`, `VERMAGIC_STRING`, `.config`, atau simbol KMI;
  dapat dimatikan via cmdline `single_boot.netbpf_uname_compat=0`.
- **Syarat pelepasan:** hapus dari [`single-boot/series`](../../../experiment/7.3/patches/single-boot/series)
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
- **Penanganan:** dua patch pada [`common-7.3/series`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series)
  ([`FIRMWARE-PATHS.md`](../../../experiment/7.3/patches/common-7.3/firmware/FIRMWARE-PATHS.md))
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
  enforcing (lihat juga [`SELINUX-6.18.md`](../../guides/SELINUX-6.18.md)).
- **Penanganan:** [`selinux-firmware-load-compat.patch`](../../../experiment/7.3/patches/single-boot/selinux-firmware-load-compat.patch)
  melewati cek `SYSTEM__FIRMWARE_LOAD` khusus untuk `READING_FIRMWARE` /
  `LOADING_FIRMWARE` saat `CONFIG_SINGLE_BOOT_LOADER=y`. Cek SELinux untuk
  modul, policy, kexec, dan sertifikat tetap aktif.
- **Syarat pelepasan:** hapus dari [`single-boot/series`](../../../experiment/7.3/patches/single-boot/series)
  ketika `vendor_sepolicy.cil` dan `vendor_file_contexts` perangkat sudah
  mendukung izin `firmware_load`.

## 3. Isu Audit Modul & Reproduksi

### 3.1 `alloc_workqueue()` tanpa `WQ_PERCPU`/`WQ_UNBOUND` (`WARNING: kernel/workqueue.c:5951`)

- **Status:** **Boot 7.3.2 PASS (8/8 ABI lokal PASS; konfirmasi `dmesg` bersih di M7).**
- **Akar masalah:** Linux 7.3 mewajibkan `alloc_workqueue()` menyertakan salah
  satu flag `WQ_PERCPU` atau `WQ_UNBOUND` secara eksplisit. Selain
  `ipi_comm_init()` (`sensorhub`, muncul saat boot M6.2), audit menyeluruh
  2.188 berkas aktif X6871 menemukan 6 sibling lain di kedua repo modul.
- **Perbaikan:**
  - `alps-kernel_device_modules` commit `57422f8260f5` (`misc: mediatek: pass explicit locality flags to alloc_workqueue`): menambahkan `WQ_PERCPU` pada `sensorhub` (`ipi_comm.c`, `ready.c`), `ts_scp_common` (`touch_ipi_comm.c`), dan `cpudvfs` (`pf_ctrl.c`), serta mengganti konstanta salah `WORK_CPU_UNBOUND` dengan `WQ_UNBOUND` pada `adsp` (`adsp_core.c`).
  - `alps-vendor_mediatek_kernel_modules` commit `e8d1217da5ec` (`gpu: mali: pass explicit WQ_PERCPU flag in CSF alloc_workqueue`): menambahkan `WQ_PERCPU` pada Mali CSF KCPU (`mali_kbase_csf_kcpu.c`) dan GPU reset (`mali_kbase_csf_reset_gpu.c`).

### 3.2 `system_wq` dan `system_unbound_wq` deprecated di 7.3

- **Status:** **Boot 7.3.2 PASS (8/8 ABI lokal PASS; kedua simbol sudah hilang dari `x6871.raw` 7.3.2, konfirmasi `dmesg` bersih di M7).**
- **Akar masalah:** di GKI 7.3 (`kernel/workqueue.c`), `system_wq` dan
  `system_unbound_wq` ditandai `__WQ_DEPRECATED`. Audit 2.188 berkas aktif
  menemukan 18 pemanggilan lintas 12 modul terpaket (termasuk `trace_mmstat`
  yang terlihat pada boot M6.2).
- **Perbaikan:**
  - `alps-kernel_device_modules` commit `e93d6f1d083c` (`drivers: mediatek: replace deprecated system_wq and system_unbound_wq`): memigrasikan `system_unbound_wq` → `system_dfl_wq` (`trace_mmstat`, `tc_otg_ctrl`) dan `system_wq` → `system_percpu_wq` (`aee_aed`, `mtk-mmc`, `pd_dbg_info`, `rt-regmap`, `tcpc_mt6375`, `tran_extcon_usb`, `usb_xhci`).
  - `alps-vendor_mediatek_kernel_modules` commit `373c51c28a58` (`gpu: mali: replace deprecated system_wq with system_percpu_wq`): memigrasikan `system_wq` → `system_percpu_wq` pada `mali_kbase_pm_driver.c`, `mali_kbase_csf.c`, dan `mali_kbase_csf_firmware.c`.
  - Kedua simbol pengganti (`system_percpu_wq`, `system_dfl_wq`) sudah termasuk dalam cakupan KMI build/allowlist X6871 saat audit (`0` impor non-KMI baru), dan kedua simbol usang tidak lagi tercantum di `x6871.raw` pasca revisi acuan `7.3.2` (`df3fdcc`).

### 3.3 Off-by-one pemotongan hex MVA di `mdp_common.c`

- **Status:** **Boot 7.3.2 PASS (8/8 ABI lokal PASS).**
- **Akar masalah:** commit `0f74e885855b` (`media: mediatek: update MDP fence and command handling`) mengganti `strncpy` dengan `strscpy_pad(str2int, searchStr + 1, MDP_BUF_INFO_STR_LEN)` pada buffer `char str2int[MDP_BUF_INFO_STR_LEN + 1]` (9 byte), sehingga menyalin hanya 7 digit hex dan memotong nibble terakhir setiap MVA/ukuran di `cmdq_mdp_check_TF_address()`.
- **Perbaikan:** `alps-kernel_device_modules` commit `63388444bc46` (`media: mediatek: mdp: fix off-by-one hex truncation in TF address parser`) meneruskan `sizeof(str2int)` (9 byte).

### 3.4 Reproduksi build independen bersih seri final

- **Status:** **Terbuka.**
- **Keterangan:** paket aktif `7.3.2` (`single-732`) dibangun dari direktori
  terpisah dan menjadi dasar audit M5.2/M5.3 `7.3.2` (`df3fdcc`) saat itu.
  Sebelum memasuki evaluasi final M7/M8, ulangi
  [build independen M5.6](https://github.com/ramabondanp/x6871-kernel-manifest/blob/41ac67f7291de2203c12f41cac054fef650607a4/docs/7.3/BUILD.md#build-independen-m56) dari ruang kerja
  bersih dengan pin, seri patch, dan allowlist `x6871.raw` yang sama, lalu
  bandingkan `candidate.stg` dengan build pembanding memakai `stgdiff` untuk
  memastikan reproduksibilitas penuh.

### 3.5 ABI resmi AOSP (`gki/aarch64/abi.stg` KMI 1)

- **Status:** **NOT RUN (menunggu upstream AOSP).**
- **Keterangan:** pin `common` aktif `3006a2e4ab01` (Linux `7.3.2`, KMI 0)
  belum memiliki `gki/aarch64/abi.stg` resmi. Pembanding diagnostik Gerrit
  4468023 PS6 (Linux `7.3.0`, status `NEW`) mencatat 6/8 akibat perbedaan
  revisi kernel dan simbol non-KMI X6871 `notrim` (`1.073` tambahan di 7.3.2).
  Pembekuan KMI 1 AOSP diperkirakan sekitar Maret 2027; kandidat rilis publik
  tetap mensyaratkan **8/8 ABI resmi**.

### 3.6 Tahap D1 (D1a + D1b: 22 perbaikan modul aktif X6871)

- **Status:** **Boot 7.3.2 PASS (8/8 ABI lokal PASS; uji aktif subsistem di M7).**
- **Keterangan:**
  - **D1a (15 commit atomik `cb1bc85`..`d005194d1949`):** *heap overflow*
    `cmdq-sec-helper.c`, UAF & open race `port_proxy.c`, batas panjang &
    `snprintf` `mddp`, guard konteks atomik `clkchk.c`, batas `sscanf`
    `clk-fhctl-debug.c`, guard *double enqueue* & bind race `mtu3`, cakupan
    mutex `mtk_md_power_throttling.c`, cek OOM `mtk_battery_oc_throttling.c`,
    inisialisasi 10 slot `eas_previous_temp`, serialisasi lock
    `thermal_trace.c`, pencocokan arah DMA di `mtk_sec_heap`, cleanup OOM
    `kree_mem.c`, cek `pinmux < 0` & NULL `pinctrl`, mutex callback & mask IRQ
    nonaktif `devapc`, serta `DEFINE_RAW_SPINLOCK(hrtimer_lock)` di `hangdet.c`.
  - **D1b (7 commit atomik `68b5ce8`..`715adc54251f`):** `++*ppos` di
    `mtk_lp_sysfs_procfs.c`, baca ulang `GAUGE_PROP_COULOMB` pasca-callback di
    `mtk_battery_coulomb_service.c`, penguncian `sdc->lock` di
    `mtk_battery_interface.c`, propagasi error `regmap_raw_read()` di
    `mt6375-gauge.c`, perbaikan wrap `write_idx` & cegah underflow `uint32_t`
    di `audio_ipi_dma.c`, pemindahan `scp_wdt_reset(0)` ke luar
    `sensor_ready_lock` di `sensorhub/ready.c`, dan `kfree(buffer)` pada
    `__sensor_list_get_list_v2()` di `sensorhub/sensor_list.c`.
  - **Dipertahankan lokal di D1b:** `mtk-afe-fe-dai.c` (proteksi memif &
    `afe->irq_alloc_lock` sudah ada lokal; `irqs_lock` donor dead code),
    `mtk-scp-ultra-platform-driver.c` (mengubah ABI kcontrol/uevent Elliptic
    SP20), dan `mt6368.c` (donor menghapus rute `RCV_MUX_PLAYBACK_R_DAC`).
  - Rincian per commit tercatat di
    [`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#d1-perbaikan-bug-terverifikasi-dan-driver-umum).

### 3.7 Tahap D2 (D2.1–D2.3: 9 perbaikan UFS/RPMB, USB/Type-C, I2C, RTC, Clock)

- **Status:** **8/8 ABI lokal PASS dengan kriteria aktif (`18.060` ekspor STG konsisten, `3.961` cakupan lokal, `0` CRC mismatch, `0` non-KMI); boot tercakup dalam uji D3 (boot-only); regresi fungsional D2 ditunda.**
- **Keterangan:**
  - **D2.1 UFS & RPMB (2 commit atomik `28368a3`, `1201d35`):** pembersihan
    `MCQ_INTR_EN_MSK` tanpa syarat, guard `!ufshcd_is_ufs_dev_active(hba)` pada
    PM vreg/MTCMOS + cek error `ufshcd_system_suspend()` & `snprintf()` di
    `ufs-mediatek.c`; timeout `30 * HZ` dan retry `TEST_UNIT_READY` pada
    `UNIT_ATTENTION` di `ufs-mediatek-rpmb.c`.
  - **D2.2 Type-C PD, MT6375, MTU3, xHCI (4 commit atomik `4d54fff`..`5e46fcb`):**
    bebas leak `pd_event` + penguncian `access_lock`/`pd_lock` + guard VCONN &
    `payload` NULL di `tcpc_class`; non-CC `TYPEC_CC_OPEN` & `cancel_delayed_work`
    WD di `tcpc_mt6375.c`; perbaikan bitmask `check_clk |=` + cek clock resume +
    guard `pdev->dev.driver` & refcount di `mtu3_host.c`; zeroing stack buffer
    debugfs & guard `!sb->vdev` di `xhci-mtk-hcd-v2`. *(Poll `device_is_bound()`
    di `tcpci_core.c` dilewati karena bukan simbol KMI maupun allowlist `x6871.raw`.)*
  - **D2.3 I2C, RTC, Clock (3 commit atomik `3140c10`..`e18bd02`):** penundaan
    `dma_unmap_single()` setelah reset HW error + kepemilikan `kfree(dma_multi_wr_buf)`
    + cleanup runtime PM probe di `i2c-mt65xx.c`; perbaikan return `false` pada
    fungsi `bool`, preservasi `alm->time`/`p_alm.time`, & `rtc_shutdown_lock` di
    `rtc-mt6685.c`; guard konteks atomik `clkdbg` + cek NULL nama clock + cegah
    retry suspend kosong di `clkchk.c`.
  - Rincian per commit dan modul yang dipertahankan lokal tercatat di
    [`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#d2-storage-usbtype-c-dan-buspmic-inti),
    serta hash kandidat image di [`STATUS.md`](BUILD-HISTORY.md#image-rujukan).

### 3.8 Tahap D3 (FM `own_lock`, ConnSCP retry bound, RPC/CCMNI IMS flag)

- **Status:** **8/8 ABI lokal PASS dengan kriteria aktif (`18.060` ekspor STG
  konsisten, `3.961` cakupan lokal, `0` CRC mismatch, `0` non-KMI); dump STG
  identik dengan D2 (`2ed14af…`); boot D3 PASS (boot-only) pada 15 Desember
  2026; kriteria fungsional D3 ditunda/dilonggarkan sampai muncul bug jelas.**
- **Keterangan:**
  - **FM `own_lock` (vendor `08408dc`):** `drv_set_own()` melepas
    `fm_wcn_ops.own_lock` sebelum `return false` saat polling `conninfra_ready`
    timeout pada family `0x6983` (host `0x6895`). Guard `is_power_on` dan
    perubahan donor lain tidak diambil.
  - **ConnSCP retry bound (device `9c41382`):** `_send_msg()` membatasi 60
    kegagalan `conap_scp_ipi_send_data()` lalu mengembalikan `CONN_TIMEOUT`.
    Worst case sekitar 9,3 dtk (termasuk TX accept 2 dtk), sehingga worker
    tidak lagi macet tanpa batas. `msg_thread.c` dan filter `conn_wifi_off`
    tidak diubah.
  - **RPC/CCMNI (device `21be439`):** `ccci_rpc_remap_queue()` menyetel
    `ioctl_or_rpc = 0` saat remap TX kembali ke Q0; pengecualian ioctl `2`
    dipertahankan. `ccmni_select_queue()` kembali mengklasifikasikan ACK/VIP.
    `ccmni.c` tidak diubah karena reset di `ccmni_close()`/probe sudah ada.
  - **Build dan audit:** commit device `9c41382`..`21be439`, vendor `08408dc`;
    build penuh `7.3.2` + Single Boot standar/KernelSU, `502` modul, `3/3`
    private struct, `97` pasangan KCFI `0` mismatch (audit lokal `90` pasangan
    langsung `0` mismatch), `72/72` unit test, dan **8/8 ABI lokal** kriteria
    aktif. Hash image di [`STATUS.md`](BUILD-HISTORY.md#image-rujukan).
  - **Uji boot perangkat:** log boot 15 Desember 2026 masuk userspace penuh
    (`sys.boot_completed=1` pada 32,98 dtk, `502/502` modul, tanpa
    panic/Oops/BUG/hung task). Jalur normal: FM probe family `0x6983`/host
    `0x6895` tanpa timeout; ConnSCP `conap_scp_init DONE` dan `conap ready`
    tanpa `ipi_send fail`; `ccmni0`→HW queue3, `ccmni1`/`ccmni2`→queue0 dengan
    trafik `ccmni1`. Jalur gagal/timeout tidak terpicu.
  - **Belum diverifikasi:** kriteria fungsional D3 (FM timeout +
    tune/RDS/volume, ConnSCP worker/waktu tunggu, RPC IMS/data 5G+ dual SIM
    Q0 → Q1 → Q0 dengan dan tanpa ioctl) ditunda/dilonggarkan sampai muncul bug
    jelas; ABI resmi **NOT RUN**.
  - **Tindak lanjut:** dua temuan FM dan dua `WARNING` boot diterapkan di D3.1
    (§3.9). Tiga early-return `own_lock` FM tidak aktif di X6871 dan loop
    `btif_tx_worker()` dormant tetap di-skip.

### 3.9 Tindak lanjut kernel D3.1

- **Status:** **Build penuh `7.3.2` + pin `3006a2e4ab01`, Single Boot, dan
  8/8 ABI lokal PASS; boot kandidat PASS menurut konfirmasi pengguna.**
- **Keterangan:**
  - **`mtu3` trace event (device `d7e5713`):** `mtu3_gadget_ep_enable`,
    `_disable`, dan `_set_halt` mencetak `&__entry->gpd_ring->dma`, memicu
    `TRACE EVENT ERROR ... double dereference` dan `WARNING:
    kernel/trace/trace_events.c:421`. Simpan `gpd_ring_dma` (`dma_addr_t`) saat
    assignment dan cetak `&__entry->gpd_ring_dma`; format trace di `.ko` hasil
    build sudah memakai `REC->gpd_ring_dma`.
  - **`cache_parity` (device `4c3b74d`):** `devm_request_irq()` v2/v3 memakai
    `IRQF_ONESHOT` tanpa thread handler, sehingga `__setup_irq()` memicu
    `WARNING: kernel/irq/manage.c:1515`. Flag dihapus dari kedua registrasi
    non-threaded; v1 memang sudah tanpa flag.
  - **FM `hw_id` (vendor `ddb3e94`):** `drv_set_own()` memakai ulang `i` untuk
    polling `hw_id` dan `conninfra_ready`; bila `hw_id` timeout tetapi
    `conninfra_ready` sukses lebih awal, cek `i == MAX_SET_OWN_COUNT` terlewat
    dan fungsi bisa `true` dengan `conn_id` tidak cocok. Status `hw_id_ok`
    eksplisit dan kegagalan diproses sebelum poll `conninfra_ready`.
  - **FM `FM_LOCK` (vendor `edd0f40`):** kedua retry (`drv_set_own()`,
    `fm_smc_set_own()`) memakai `i == MAX_SET_OWN_COUNT`; bila lock didapat
    pada percobaan terakhir, `i == MAX` dan fungsi mengembalikan `false` tanpa
    unlock. Ganti cek dengan `ret`.
  - **Build/audit:** dibangun ulang dalam promosi pin `3006a2e4ab01`: `502`
    modul, `452` objek OOT, GKI `90` produksi + `42` KUnit, `3/3` private
    struct, `97` KCFI `0` mismatch, `72/72` unit test, **8/8 ABI lokal**
    dengan `candidate.stg` identik dengan D3 (`2ed14af…`); hash image di
    [`STATUS.md`](BUILD-HISTORY.md#image-rujukan).
  - **Boot:** kandidat `7.3.2 + D3.1 + pin 3006a2e4ab01` dinyatakan boot PASS
    oleh pengguna; rincian log (`WARNING`, jumlah modul, status `KernelSU`)
    belum dilampirkan. Uji fungsional D3/D2 tetap ditunda sampai muncul bug
    jelas. Early-return FM tidak aktif di X6871 dan `btif_tx_worker()` dormant
    di-skip.

### 3.10 Promosi pin AOSP `3006a2e4ab01` (pasca-7.3.2)

- **Status:** **Selesai dan dipromosikan (`c56c966`); build penuh + audit
  lokal 8/8 + boot PASS (konfirmasi pengguna).**
- **Keterangan:**
  - **Sumber:** `kernel/common` `android18-7.3` dari `3859d07ba248` ke
    `3006a2e4ab01` (+9 commit; 27 file, `+3.118/-4`; tetap Linux 7.3.2).
    Manifest dasar dan 52 pin proyek lain tidak berubah. Rincian di
    [`AOSP-7.3.2-FOLLOWUP.md`](AOSP-7.3.2-FOLLOWUP.md).
  - **Patch:** `pelt/multiplier.patch` hanya bergeser konteks `sched.h`;
    `task-turbo.patch` menyusut dari 10 file/+52/-1 menjadi 6 file/+15 karena
    hook `set_task_comm`, futex, dan header futex sudah upstream; sisa lokal
    hanya hook nice dan cgroup. `verify-m5.py` kini membaca daftar modul GKI
    dari `verify-gki.py` sehingga KUnit `40 → 42` tidak memerlukan konstanta
    manual.
  - **Build/audit:** `full-p73` + `single-p73`, `502` modul, GKI `90+42`,
    `18.060` ekspor; `Module.symvers`/`vmlinux.symvers` identik dengan D3.1
    (0 ekspor/CRC berubah); `candidate.stg` `2ed14af…` identik; **8/8 ABI lokal**
    PASS; `0` CRC mismatch, `0` non-KMI.
  - **KernelSU:** tidak ada perubahan source yang diperlukan; `kernelsu.ko`
    existing lolos `check_symbol` terhadap `vmlinux` baru dan ramdisk existing
    dipakai tanpa commit di repo KernelSU.
  - **Boot:** PASS menurut konfirmasi pengguna; rincian log belum dilampirkan.
    Hash image dan baseline commit di [`STATUS.md`](BUILD-HISTORY.md#image-rujukan).
  - **Belum:** build independen bersih M5.6 pada pin baru, `compare-uapi.py`
    (workspace 6.18 tidak tersedia), rincian log boot, dan ABI resmi
    **NOT RUN**; uji fungsional M7–M8 dilonggarkan sampai bug jelas.

### 3.11 Tahap D4 (fabric, SCP/VCP, dan APUSYS)

- **Status:** **19 kandidat diterapkan sebagai 20 commit atomik
  (`41653e0`..`457c128`, device); build penuh `7.3.2`, Single Boot standar +
  KernelSU, audit statis, dan 8/8 ABI lokal PASS; boot PASS (boot-only, bukti
  dmesg; `sys.boot_completed=1` 33,80 dtk); uji fungsional lanjutan
  dilonggarkan/ditunda sampai muncul bug yang terasa (keputusan global
  16 Desember 2026).**
- **Keterangan:**
  - **D4.1 fabric (6 commit):** rollback mapping parsial `mtk_iommu_map()`
    (`41653e0`), pencocokan `direction` cache IOVA `mtk_system_heap.c`
    (`12b5a88`), spinlock riwayat IRQ `cmdq-util.c` (`8200e52`), arm packet
    secure notify sekali (`5bffed5`), clear `task_alloc` setelah wait secure
    (`68793eb`), dan guard `cmdq_group_cb` (`10c7e57`).
  - **D4.2 SCP/VCP (6 commit + root fix VCP):** `.pre_cb` SCP (`467441d`),
    login SCPCTL + `mdelay(10)` di `scp_wdt_reset()` (`8fac170`), polling
    `scp_do_dump()` (`7d39d20`), `!system_shutdown` di `is_scp_ready()`
    (`fed4524`), wait/logger wakeup WDT VCP hanya di cabang reset STOP
    (`b687211`), dan `goto exit` di `scp_logger.c` (`bb61872`). Root fix
    `vcp_enable_pm_clk()` + `mmqos-vcp.c` (`e832287`) menormalkan return
    positif `pm_runtime_get_sync()` sehingga konsumen `vcodec`, `mmdvfs-v3`,
    dan `mmqos-mmup` aman.
  - **D4.3 APUSYS (7 commit):** ENQ early return (`a197b35`), `put_ref` di
    `remove_idr` (`c72decb`), ID sesi + `hash_ptr` kid dan pembersihan
    pointer MDW 3.0 (`819739d`, `457c128`), nama wait fence (`d236258`),
    unlock `aputop_func_mtx` (`def1bad`), dan `argv = {0}` (`f919ff1`).
  - **APU-5 gugur:** `dma_fence_signal()` bertipe `void` di Linux 7.3
    (`include/linux/dma-fence.h`), sehingga pemeriksaan return donor 6.18
    tidak dapat diterapkan; tidak ada patch.
  - **Build/audit:** `full-p73` + `single-d4`, `502` modul, GKI `90+42`,
    `3/3` private struct, `97` KCFI `0` mismatch, `72/72` unit test, **8/8 ABI
    lokal** kriteria aktif; dump `candidate.stg` identik dengan D3.1 sehingga
    tidak ada perubahan ABI.
  - **Boot D4 (boot-only, bukti dmesg):** kernel `7.3.2-android18-0-
    g3006a2e4ab01-dirty-4k`, Build ID `c5e6b185…` cocok dengan `single-d4`;
    `sys.boot_completed=1` 33,80 dtk dan `KernelSU: on_boot_completed!`
    34,01 dtk; launcher top activity 26,90 dtk; `bootanim` berhenti 33,39 dtk;
    tidak ada panic/Oops/BUG/hung/`invalid destroy`/IPI timeout/IOMMU fault.
    SCP 59 IPI + recovery success; VCP `vdec`/`venc` buka-tutup sekitar 39 dtk
    tanpa error; APUSYS `apu_top`/`reviser`/`mdw_init` probe normal.
    `[cmdq][err] no gce-event-names` (94×), `channel request fail` (2×), dan
    `hw trace client is null` (2×) identik dengan log D3; `gps_scp.ko` Exec
    format error juga pre-existing.
  - **Batas log:** log mencakup 3,21–50,26 dtk; `log_buf_len=2m` memotong ±3,2
    dtk awal. Hanya 138 baris load modul yang terlihat (bukan seluruh 502);
    tidak ada kegagalan load modul D4. `WARNING` trace `mtu3`/`irq/manage`
    dari log D3 sudah hilang.
  - **Pointer log tersisa:** log masih memuat pointer pre-existing dari
    `hw_logger_buf_alloc()` (2 baris) dan `apu_config_setup()` (1 baris),
    identik dengan log D3; log `mdw`/`reviser` belum terpicu karena belum ada
    command NPU. `mdw_cb_appendix`/HDS/v6 tidak aktif.
  - **Belum diverifikasi penuh:** fabric (stress secure CMDQ, map `mtk_mm`
    dua arah, fault/`-ENOMEM`); SCP/VCP (streaming SensorHub/OIS/Elliptic,
    rescue/WDT, shutdown/reboot; VDEC/VENC sudah terlihat buka-tutup di boot);
    APUSYS (ENQ/RUN/RUN_STALE lewat HAL NPU/MDLA, error `run_cmd`, log/trace
    MDW/reviser tanpa pointer mentah); build independen bersih M5.6; dan ABI
    resmi **NOT RUN**.
  - **Sisa nonaktif:** `%pK` di `mdw_cb_appendix.c` dan HDS hanya pada jalur
    v6/APUMMU/HDS yang tidak aktif di X6871; `mdw_plat_v6`/`midware/2.0`
    tidak diubah; `apu_sysmem_aram.c` masih memakai log debug pointer default
    nonaktif. Rincian di
    [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#d4-fabric-multimedia-co-processor-dan-apusys).

### 3.12 WARNING boot D4: `mtk-scpsys`/clk/regulator dan alokasi SBE

- **Status:** **Terbuka untuk `mtk-scpsys`/`AppInit1`; akar masalah alokasi
  order-5 SBE sudah diperbaiki D5.3-1 (`6259136`, commit D5, menunggu uji
  boot D5).** WARNING muncul pada boot `7.3.2 + D4` dan tidak ada pada log D3
  (`3859d07ba248`). Untuk stack `mtk-scpsys`, perlu log pembanding
  D3.1+`3006a2e4ab01` untuk memastikan apakah sudah ada sejak promosi pin.
- **Bukti log boot D4 (3,88 dtk):**

```text
cam_ya_larbx already disabled
WARNING: drivers/clk/clk.c:1257 at clk_core_disable+0xa0/0xc0, CPU#6: init/1
...
scpsys_power_off+0x338/0x11bc [mtk_scpsys]
mtk_register_power_domains+0xf4/0x260 [mtk_scpsys]
mt6895_scpsys_probe+0x6c/0x160 [mtk_scpsys_mt6895]
```

  Diikuti `cam_ra_larbx already disabled`, `cam_m_cam_suba_con already
  disabled`, `unbalanced disables for 6_vbuck3`, `Failed to power off domain
  cam_main(-5 1)`, dan `WARNING: mtk-scpsys/mtk-scpsys.c:1945 at
  mtk_register_power_domains`. `cksys2-regmap regmap is null(-19)` (39×)
  sudah ada di log D3.
- **Bukti log boot D4 (42,07 dtk):**

```text
sbe_kthread: page allocation failure: order:5, mode:0x40dc0(GFP_KERNEL|__GFP_ZERO|__GFP_COMP)
sbe_receive_frame_end+0x114/0x638 [mtk_sbe]
```

  Terjadi saat memori rendah (`free:6730` page); `mtk_sbe` tidak diubah D4
  dan warning ini juga tidak ada di log D3.
- **Analisa awal:** stack pertama sepenuhnya di `mtk-scpsys`/clk/regulator
  (probe `mt6895_scpsys_probe` mematikan domain kamera yang clock/regulatornya
  sudah off). Tidak ada file D4 (IOMMU, heap, CMDQ, SCP/VCP, APUSYS) di
  stack. Stack kedua di `mtk_sbe` saat alokasi order-5; tidak terkait D4 dan
  akar masalahnya sudah diidentifikasi di bawah. Untuk stack pertama, perlu
  bukti pembanding D3.1+`3006`/reproduksi sebelum menyimpulkan regresi pin
  atau perilaku probe.
- **Akar masalah alokasi SBE (analisa D5, 15 Desember 2026):**
  `__sbe_receive_frame_end()` mengalokasikan
  `kcalloc(FPSGO_MAX_RENDER_INFO_SIZE, sizeof(struct render_frame_info), GFP_KERNEL)`
  (`sbe/src/sbe_main.c:227`): `30 × 4.128 B = 123.840 B` (order 5). Donor
  dan modul stock `mtk_sbe.ko` memakai `vzalloc`/`vfree`; **D5.3-1**
  diterapkan pada D5 (`6259136`) dengan `vzalloc()`/`vfree()`. Rincian di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#d5-daya-thermal-gpu-gedgpueb-fpsgosbe-dan-cpufreq).
- **Tindak lanjut:** bandingkan dengan log D3.1+`3006`; tinjau
  `scpsys_power_off()`/`mtk_register_power_domains()` untuk domain kamera;
  `page allocation failure: order:5` sudah tidak muncul pada boot D5;
  jangan menambah `WARN`/`BUG` baru.
- **Boot LTS 7.3.5 + D4 (16 Desember 2026):** WARNING
  `mtk-scpsys`/clk/regulator identik dengan D4 (baris regulator bergeser ke
  `core.c:3264`). `sbe_kthread` order-5 tidak muncul, tetapi `AppInit1`
  mencatat `page allocation failure: order:0` pada 41,62 dtk saat memori
  rendah. D5.3-1 belum diterapkan pada boot tersebut; `AppInit1` order:0
  bukan alokasi SBE order-5 dan masih terbuka. Jangan anggap SBE selesai
  sebelum boot D5 mengonfirmasi.
- **Boot LTS 7.3.5 + D5 (16 Desember 2026, bukti dmesg):** WARNING
  `mtk-scpsys`/clk/regulator tetap identik (8 `WARNING` di 4,08 dtk; 13
  `Call trace` sama dengan baseline tanpa stack alokasi). `sbe_kthread`
  order-5 **tidak muncul** dan tidak ada `page allocation failure` dalam
  seluruh log 0–50,92 dtk; `AppInit1` order:0 dari boot LTS+D4 juga tidak
  muncul pada log ini. `mtk-scpsys`/`AppInit1` tetap terbuka; perlu
  pengamatan berulang.

### 3.13 Migrasi pin common ke LTS

- **Status:** **Aktif: build penuh, Single Boot, 8/8 ABI lokal, dan boot
  perangkat PASS (boot-only, varian KernelSU, bukti dmesg).**
- **Sumber:** `kernel/common` pindah dari `3006a2e4ab01` (`android18-7.3`,
  Linux 7.3.2) ke `01edf3f5566f` (`android18-7.3-lts`, Linux 7.3.5).
  Manifest dasar `common-android18-7.3`, `build/kernel` `f52b9bdfe10e`, 52
  pin proyek, dan `full.lock` (device `457c128f62e9`, vendor `edd0f40f9536`)
  tidak berubah. Manifest LTS hulu hanya berbeda pada `common` dan
  `superproject`. LTS memuat stable 7.3.3–7.3.5 dan `android18-7.3` sampai
  `436e52177b`; delta terhadap pin lama: 1.444 file, `+20.138/-8.781`, dengan
  perubahan terbanyak di `drivers/gpu/drm`, `mm`, `drivers/media/platform`,
  `net/wireless`, dan `arch/arm64/boot`. `bazel/`, `gki_defconfig`, daftar
  modul GKI, daftar ABI `android/`, trace hook, Binder, dan UAPI Binder tidak
  berubah. KMI tetap 0; ABI resmi **NOT RUN**.
- **Patch:** LTS belum memuat `3006a2e4ab01`
  (`FROMLIST: kbuild: serialize scripts after scripts_unifdef`), padahal
  `CONFIG_HEADERS_INSTALL=y`. Commit itu dibawa sebagai
  [`kbuild-scripts-unifdef.patch`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/kbuild/kbuild-scripts-unifdef.patch)
  (seri 11 patch; lihat
  [`KBUILD.md`](../../../experiment/7.3/patches/common-7.3/kbuild/KBUILD.md)).
  Sepuluh patch lama dan 3 patch Single Boot lulus apply, reverse-release, dan
  reapply bersih pada 7.3.5; hanya `kernel/sched/fair.c` dan
  `kernel/sched/ext/ext.c` yang bersinggungan dengan stable, tanpa hunk
  beririsan.
- **ABI/ekspor:** stable menghapus 2 ekspor (`pcie_link_speed_mbps`,
  `l2tp_session_set_header_len`) dan menambah 10; tidak ada yang tercantum di
  `x6871.raw` atau dipakai source modul X6871. Ekspor `full` vs `stock`:
  `67` tambah, `2` hapus, `3.568` CRC berubah. `candidate.stg`
  `4cb4f8c7…` berbeda dari D4 `2ed14af…`: `short.txt` mencatat 520 simbol
  hanya berubah CRC serta tipe `rc_map`, `can_dev_rcv_lists`, dan
  `inet_frag_queue`; tidak ada impor non-KMI baru. Audit 8/8 PASS:
  `18.060` ekspor full, `3.961` cakupan lokal (`2.888` KMI + `1.073` X6871),
  `0` CRC mismatch, `0` non-KMI.
- **Build/audit:** `full-lts` + `single-lts`, `502` modul (`166` first-stage,
  `215` recovery, `316` batch, `17` late), `452` objek OOT, `416` runtime,
  GKI `90+42`, `90` tanda tangan PKCS#7, `3/3` private struct, `97` KCFI
  (`0` mismatch), `72/72` unit test; verifikasi Single Boot `502 .ko`,
  `22.789` simbol, `0` unresolved, `0` CRC mismatch. `check-firmware.py`,
  `check-init.py`, dan `check-defer.py` PASS. `kernelsu.ko` existing lolos
  `check_symbol` terhadap vmlinux 7.3.5; ramdisk existing dipakai.
- **Image:** base `85f9e4ad…`, KernelSU `285cd464…`; unpadded `46.620.672` B
  base / `47.132.672` B KernelSU; `Image` `70.324.736` B. Hash lengkap di
  [`STATUS.md`](BUILD-HISTORY.md#image-rujukan).
- **Boot (16 Desember 2026, bukti dmesg):** varian KernelSU, kernel
  `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID
  `6f7b2c5986162903c5e85dcfc1bcd2622d1fbe35`; `sys.boot_completed=1` action
  pertama 33,09 dtk; `KernelSU: on_boot_completed!` 33,41 dtk; `su`/`ksud`
  dipanggil 47,37 dtk. `502` modul termuat (`169` init + `316` stage1 + `17`
  stage2), `failed=0`; `NetBpfLoad: success.`, `netd1shot` exit 0; sentuhan
  `goodix` dan `Task-Turbo` aktif. Tidak ada panic/Oops/kernel BUG/hung task/
  IOMMU fault/`invalid destroy`/IPI timeout. WARNING `mtk-scpsys`/clk/
  regulator identik D4; `sbe_kthread` order-5 tidak muncul, tetapi
  `AppInit1: page allocation failure: order:0` muncul 41,62 dtk saat memori
  rendah (non-fatal; D5.3-1 belum diterapkan pada boot tersebut). Kegagalan
  `insmod` stock (`fpsgo.ko`, `msync2_*`, `tms_device_modules.ko`, serta
  `bt`/`gps` `Exec format`) tetap sama dengan D4; 502 modul single-boot tetap
  termuat. Varian standar belum diuji terpisah.
- **Belum:** investigasi `AppInit1` order:0, build independen bersih M5.6,
  dan ABI resmi **NOT RUN**; uji fungsional M7–M8 dilonggarkan sampai bug
  jelas.

### 3.14 Tahap D5 (daya/thermal, GPU, FPSGO/SBE, CPUFreq/DVFS)

- **Status:** **13 kandidat diterapkan sebagai 13 commit atomik
  (`1d88d52`..`b872f53`, device); build penuh `7.3.5` LTS, Single Boot standar
  + KernelSU, audit statis, dan 8/8 ABI lokal PASS; boot perangkat PASS
  (boot-only, varian KernelSU, bukti dmesg); uji fungsional lanjutan
  dilonggarkan/ditunda sampai muncul bug yang terasa (keputusan global
  16 Desember 2026).**
- **Keterangan:**
  - **D5.1 thermal/power (3 commit):** `dram_data_rate` memakai DVFSRC
    `MTK_DVFSRC_CURR_DRAM_KHZ / 1000` (`1d88d52`), `pmic_temp`
    `mt6363`/`mt6368` memakai `nvmem_cell_get()` tanpa double-put
    (`f6c3e65`), dan cek alokasi `oc_thd` cabang `oc-thd-h/l` (`12ddd62`).
  - **D5.2 GPU GED/gpu_bm (4 commit):** `GE_ALLOC` memakai `ge_fd >= 0`
    (`a761772`), error path GE melepas file/fd/entry lalu
    `INIT_LIST_HEAD()` saat alokasi (`b6219c7`), batas buffer bridge 8208 B
    (`50f7be8`), dan `gpu_bm` mengabaikan input proc invalid (`65fc4a2`).
  - **D5.3 FPSGO/SBE/Game (3 commit):** `sbe` memakai `vzalloc()`/`vfree()`
    untuk 30 × 4.128 B (`6259136`), `fbt` memakai `>=` untuk dependency idle
    (`b045d70`), dan ketiga modul memeriksa `IS_ERR(kthread_create())` serta
    membersihkan state init (sysfs, timer/work SBE, hook game) (`0d1479b`).
  - **D5.4 CPUFreq/DVFS (3 commit):** gate `IS_ENABLED(CONFIG_ANDROID_VENDOR_HOOKS)`
    mengaktifkan hook freq QoS di 7.3 (`14a36ef`), record freq QoS diisi dan
    dibaca di bawah lock (`d99e467`), dan barrier `limits_changed` mengikuti
    mainline 7.3 (`b872f53`). Script init stock
    `vendor/etc/init/hw/init.cgroup.rc` menulis `scaling_governor=sugov_ext`
    untuk policy0/4/7.
  - **Allowlist/ABI:** `cpudvfs.ko` kini mengimpor tiga
    `__tracepoint_android_vh_freq_qos_{add,remove,update}_request` (CRC
    `0x57962c48`, diekspor vmlinux); ketiganya ditambahkan ke
    `experiment/7.3/abi/x6871/x6871.raw` dan `consumers.tsv` sehingga
    allowlist menjadi `1.076` simbol. `candidate.stg` berubah dari `4cb4f8c7…`
    ke `dabdd8e0…` hanya karena tiga simbol itu (`short.txt`: 3 variabel
    ditambahkan). Audit 8/8 PASS: `18.060` ekspor, `3.964` cakupan lokal
    (`2.888` KMI + `1.076` X6871), `0` CRC mismatch, `0` non-KMI; private
    struct `3/3`; KCFI `100` dicek (`93` pasangan langsung, `0` mismatch);
    unit test `72/72`.
  - **Build/image:** `full-lts` + `single-d5`, `502` modul (`166` first-stage,
    `215` recovery, `316` batch, `17` late), `452` objek OOT, `416` runtime,
    GKI `90+42`, `90` tanda tangan PKCS#7; Single Boot `502 .ko`, `22.789`
    simbol, `0` unresolved, `0` CRC mismatch; `check-firmware.py`,
    `check-init.py`, dan `check-defer.py` PASS. Build ID
    `f1817b436b815ab60aaf9c2d0203576c31008778`; hash image di
    [`STATUS.md`](BUILD-HISTORY.md#image-rujukan).
  - **Boot D5 (16 Desember 2026, bukti dmesg):** varian KernelSU, kernel
    `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID
    `f1817b436b815ab60aaf9c2d0203576c31008778` (cocok dengan `single-d5`);
    `sys.boot_completed=1` 33,36 dtk, `KernelSU: on_boot_completed!` 33,63
    dtk; 502 modul termuat (169 init + 316 stage1 + 17 stage2), `failed=0`;
    `NetBpfLoad: success.` dan `netd1shot` exit 0; sentuhan `goodix` dan
    `Task-Turbo` aktif. Log 0–50,92 dtk tidak memuat panic, Oops,
    kernel BUG, hung task, IOMMU fault, maupun `page allocation failure`;
    WARNING `mtk-scpsys`/clk/regulator identik D4/LTS (13 `Call trace`
    setara baseline, tanpa stack alokasi). Probe boot D5:
    `mtk_freq_qos init` (6,62 dtk) tanpa error registrasi hook,
    `mtk-pmic-temp` `mt6363`/`mt6368` selesai kalibrasi (6,43 dtk), parse
    `mtk_battery_oc_throttling` (`oc-thd-h/l`, 6,32 dtk), dan
    `fpsgo_cpu_policy_init` policy 0/4/7. Noise non-D5 identik baseline
    (`345` log `.gnu.linkonce.this_module`, `fpsgo.ko` missing, gps/bt
    `Exec format error`, `cfg80211` regulatory.db, taint `kernelsu`).
    Varian standar belum diuji terpisah; log termal `[D]` tercatat
    4266/5500/6400/2667 tetapi pembacaan sysfs/unit dan governor
    `sugov_ext` belum diverifikasi.
  - **Belum/tindak lanjut:** uji fungsional D5 ditunda/dilonggarkan sampai
    muncul bug yang terasa; checklist tersedia di
    [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d5);
    wrapper proprietary `fpsgo.ko`/`game.ko` tetap known limitation; error
    path registrasi hook `mtk_freq_qos` gagal (OOM) belum melewati cleanup;
    `game_exit`/`sbe_exit` belum membersihkan hook/timer (pre-existing, hook
    restricted tidak dapat di-unregister); build independen bersih M5.6
    terbuka; ABI resmi **NOT RUN**.

### 3.15 Tahap D6 (scheduler, Task Turbo, VIP)

- **Status:** **8 kandidat diterapkan dalam 10 commit atomik
  (`31418a6`..`dadc875`, device); build penuh `7.3.5` LTS, Single Boot
  standar + KernelSU, audit statis, dan 8/8 ABI lokal PASS; boot perangkat
  PASS (boot-only, varian KernelSU, bukti dmesg); uji fungsional D6
  dilonggarkan/ditunda sampai muncul bug yang terasa.** Rincian bukti,
  keputusan fitur, dan checklist uji di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#d6-scheduler-task-turbo-dan-vip).
- **Keterangan:**
  - **D6.1-1 (`31418a6`, `dadc875`):** `migrate_tasks()` menangani
    `RETRY_TASK`/`NULL` sebelum `is_per_cpu_kthread()` dan me-refresh clock rq
    bila `pick_task()` melepas lock (mengikuti `pick_next_task()` upstream).
  - **D6.1-2 (`b542999`, `fb9fecd`):** `core_ctl_force_pause_request()`
    memakai bitwise `|=`/`&=` di bawah `core_ctl_state_lock`; resume membaca
    mask terkini di bawah lock sehingga dua resume bersamaan tidak
    meninggalkan CPU pause dengan `force_pause_req == 0`.
  - **D6.2-1 (`07e6be5`):** `top_app_css` tidak di-cache saat module init;
    `is_top_app()` mencocokkan nama css CPU task (`top-app`) di bawah RCU.
    Log boot D5 hanya mengabaikan JoinCgroup controller `memory`; controller
    `cpu`/`cpuset` tetap v1 (`/dev/cpuctl/top-app`), sehingga `top-app` adalah
    child langsung root CPU, bukan nested cgroup2 app-isolation.
  - **D6.2-2 (`6952ef2`):** hook `android_vh_cgroup_set_task` v1-only diganti
    tracepoint `cgroup_attach_task` (v1+v2, setelah migrasi sukses) dengan
    iterasi threadgroup dan referensi task; registrasi gagal dibersihkan.
  - **D6.2-3 (`e59adac`):** enum mode `OFF/ON/SPECIAL`; default `SPECIAL`
    (`.data tt_vip_enable = 2` di build) saat `CONFIG_MTK_SCHED_VIP_TASK`;
    validasi 0..2; gate algoritma `== ON`; `set_vip_ctrl_node()` aktif untuk
    semua mode non-OFF; DT `vip-enable` divalidasi.
  - **D6.2-4 (`68f4585`):** workqueue uclamp memegang `get_task_struct()` dan
    `put_task_struct()` di semua jalur worker, termasuk early-match dan
    `queue_work()` gagal.
  - **D6.2-5 (`cd08bb2`):** `set_tdp()` memvalidasi pid, mem-pin task dengan
    RCU + ref, melepas RCU sebelum `set_task_priority()`, lalu melepas ref.
  - **D6.2-6 (`07a6ebd`):** hook default VIP (`set/unset_td`, `set/unset_tgd`,
    `turn_on/off_tgd`, wrapper Binder VIP dengan throttle 12 ms) dipasang ke
    API scheduler GPL; hook policy proprietary tetap NULL.
  - **Build/audit:** 502 modul (`166` first-stage, `215` recovery, `316`
    batch, `17` late), 452 objek OOT, 416 runtime, GKI `90+42`, 90 tanda
    tangan PKCS#7; `3/3` private struct; KCFI build penuh 99 pasangan (92
    langsung, 0 mismatch) dan audit lokal 92 pasangan (0 mismatch); `72/72`
    unit test. **8/8 ABI lokal PASS**: `18.060` ekspor, `3.964` cakupan lokal
    (`2.888` KMI + `1.076` X6871), 0 CRC mismatch, 0 non-KMI; `candidate.stg`
    `dabdd8e0…` identik D5 (`short.txt` kosong, allowlist tetap 1.076).
  - **Allowlist:** tidak ada simbol baru; `task_turbo.ko` tidak lagi
    mengimpor `__tracepoint_android_vh_cgroup_set_task` dan kini mengimpor
    `for_each_kernel_tracepoint` yang sudah ada di allowlist; impor hook VIP
    berasal dari `scheduler.ko`. ABI resmi **NOT RUN**; build independen
    bersih M5.6 masih terbuka.
  - **Boot D6 (16 Desember 2026, bukti dmesg):** varian KernelSU, kernel
    `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID
    `3299d638545b54cf2d45e7c1c0a845d923e9f589` (cocok dengan `single-d6b`);
    `sys.boot_completed=1` 33,739 dtk, `KernelSU: on_boot_completed!` 33,924
    dtk, `bootanim` dihentikan 33,473 dtk; `NetBpfLoad: success.` 16,543 dtk
    dan `netd1shot` exit 0 16,584 dtk. `single_boot_modload` mencatat
    `stage1 done: loaded=316 existed=0 failed=0 stashed=17` dan
    `stage2 done: loaded=17 existed=0 failed=0`. `Task-Turbo: Initializing
    HMP scheduler done` 6,655 dtk, `task_turbo_feats` 15/0 pukul
    37,197/37,452 dan 42,217/44,610 dtk, `core_ctl: en=0` 8,644 dtk. Tidak
    ada panic, Oops, kernel BUG, hung task, IOMMU fault, `page allocation
    failure`, `sbe_kthread`, `AppInit1`, atau `WARNING:` kernel; 3 `Call
    trace` tersisa (`cmdq` channel request fail 2 dan
    `btmtk_btif_send_and_recv` 1) sama dengan baseline D5. Log tersedia
    4,055–51,55 dtk sehingga baris first-stage paling awal tidak tercakup;
    81 baris `init: Loaded kernel module` terlihat dan stage1/stage2
    `failed=0`. Varian standar belum diuji terpisah.
  - **Known limitation:** `task_turbo_v.ko` proprietary (policy window/TT/
    camera/TGID/Binder VIP) tetap tidak tersedia; hook policy `vip_engine`
    tetap NULL; `trans_sched`/ODM stack tidak dibangun; Loom
    dedicated/force-pause opsional belum ada; wrapper `fpsgo.ko`/`game.ko`
    tetap D5. Uji fungsional D6 ditunda/dilonggarkan sesuai kebijakan global
    16 Desember 2026; kandidat D6.1-1/D6.2-4 memerlukan stress khusus dan
    pemicunya tidak muncul pada boot-only D5/D6.
- **Ditahan/ditolak:** `core_ctl_get_force_pause_mask` (getter debug Loom),
  `sugov_exit` hanya leader, `get_over_threshold` `<=` laten, `rotate` cek
  `!cpu_active`, rate-limit heavy task, ring `rwsem_tune` penuh, gate Loom;
  fitur donor `sched_hook_ctrl`, knob/prio, HAL, TAS, `camera_policy`,
  filter/spread, dan redesign VIP ditolak karena tidak ada pemakai; hook
  `android_rvh_update_deadline`/`android_vh_dump_throttled_rt_tasks` tidak
  tersedia di 7.3.

### 3.16 Tahap D7 (display, MML, MDP, VCodec, kamera)

- **Status:** **13 kandidat (1 P1, 6 P2, 6 P3) diterapkan dalam 13 commit
  atomik** (10 device `47ad4d8`..`6f6effe`, 3 vendor `8403214`..`38c8dd3`);
  build penuh `7.3.5` LTS, Single Boot standar + KernelSU, audit statis, dan
  **8/8 ABI lokal** PASS; **boot perangkat D7 PASS (boot-only, varian
  KernelSU, bukti dmesg)**; uji fungsional D7 belum dilakukan. Rincian bukti,
  keputusan fitur, dan checklist uji di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#d7-display-mdpmml-video-dan-kamera).
- **Keterangan:**
  - **D7.1-1 (`47ad4d8`):** `disp_pq_get_table_index()` menolak `pa_base == 0`;
    alamat fisik rendah (`0x4..0xffc`) tidak lagi cocok dengan entri
    `tuning_pa_table` kosong dan tidak lolos ke `ioremap/readl` atau
    `cmdq_pkt_write` PQ proxy.
  - **D7.1-2 (`5bf8ded`):** `mtk_drm_get_mode_ext_info_ioctl()` memeriksa
    `total_offset`/`real_te_duration`/`switch_mode_delay` sebelum loop
    `switch_mode_delay[i]`; kegagalan inner hanya membersihkan `j < i`.
  - **D7.1-3 (`30169bd`):** `mtk_dsi_recv_cnt()` memakai pengali `256` untuk
    byte panjang respons DSI long-read (laten; respons normal <=16 byte).
  - **D7.2-1 (`f07e28e`):** `command_make()` memakai
    `&ccfg[path->mutex_idx]`/`&ccfg[path->mutex2_idx]` untuk `wait_sof`,
    bukan `&ccfg[i]` (`i == path->node_cnt`).
  - **D7.2-2 (`88324ed`):** error `copy_from_user` di
    `cmdq_mdp_fill_isp_meta()`, `dma_buf_get()` di
    `cmdq_mdp_cmdqSecIspMeta_fd_to_handle()`, dan `dmabuf_to_sec_id()` di
    `cmdq_mdp_init_secure_id()` dikembalikan; `cmdq_mdp_handle_sec_setup()`
    gagal dengan `-EINVAL`/`-EFAULT`, membersihkan buffer ISP dan mengosongkan
    pointer; legacy `cmdq_mdp_setup_sec()` ikut mengecek hasil.
  - **D7.2-3 (`1f3e546`):** guard `!cmdq_group_cb` ditambahkan pada
    `cmdqCoreRegisterDispatchModCB()`, `cmdqCoreRegisterTrackTaskCB()`, dan
    `cmdqCoreRegisterErrorResetCB()`.
  - **D7.2-4 (`94795fe`):** `DP_BANDWIDTH()` membulatkan sisa pembagian ke
    atas; dampak kecil (<1 MB/s per hitungan).
  - **D7.2-5 (`1717a73`):** `mml_pq_task_create()` mengecek OOM empat buffer
    histogram dan membersihkan histogram/frame_data lewat label error
    gabungan.
  - **D7.3-1 (`94ee93c`):** `mtk_vdec_deinit_work()` menambah
    `mutex_lock/unlock(&ctx->worker_lock)` setelah `flush_dec_work(INIT)`
    untuk menutup race UAF saat close cepat.
  - **D7.3-2 (`6f6effe`):** `vb2ops_venc_buf_finish()` melepas dan mengosongkan
    `frm_buf.qprects_dma` sehingga ref `dma_buf` metadata ROI QP offset tidak
    bocor.
  - **D7.4-1 (`8403214`, vendor):** `mtk_cam_req_alloc()` mengecek
    `vzalloc(sizeof(*cam_req))` dan mengembalikan NULL saat OOM, menggantikan
    NULL deref di `spin_lock_init()`/`mutex_init()`.
  - **D7.4-2 (`64a371d`, vendor):** `ccu_lock` ditambahkan ke
    `struct mtk_cam_device`, di-init di `mtk_cam_master_bind()`, dan
    dipegang selama `mtk_cam_power_ctrl_ccu()`.
  - **D7.4-4 (`38c8dd3`, vendor):** `mtk_cam_vb2_buf` menyimpan `vb`, dan
    `mtk_cam_vb2_prepare()`/`finish()` melewati sync bila
    `skip_cache_sync_on_prepare`/`finish` aktif.
  - **Build/audit:** `502` modul (`165` first-stage + 1 trigger, `215`
    recovery, `316` batch, `17` late), `452` objek OOT, `414` modul berurutan
    dependensi, GKI `90` + MGK `16` + OOT `416`; `502` `.ko` lulus verifikasi
    simbol/CRC (`22.789` simbol, `0` unresolved, `0` CRC mismatch); KCFI build
    penuh `99` pasangan (`92` langsung, `0` mismatch) dan audit lokal `92`
    pasangan (`0` mismatch); `3/3` private struct/header; `72/72` unit test;
    `check-firmware.py`/`check-defer.py` PASS. **8/8 ABI lokal PASS**: `18.060`
    ekspor, `3.964` cakupan lokal (`2.888` KMI + `1.076` X6871), `0` CRC
    mismatch, `0` non-KMI; `candidate.stg` `dabdd8e0…` **identik** D6
    (`short.txt` kosong), allowlist tetap `1.076`.
  - **Allowlist/ABI:** tidak ada simbol baru; ABI resmi **NOT RUN**; build
    independen bersih M5.6 masih terbuka.
  - **Boot D7 (16 Desember 2026, bukti dmesg):** varian KernelSU; Build ID
    `4579d7cc72decb40608807df1b4a0fb78907af39` dan kernel
    `7.3.5-android18-0-g01edf3f5566f-dirty-4k` cocok dengan `single-d7`.
    `sys.boot_completed=1` pertama 31,155 dtk, `KernelSU: on_boot_completed!`
    31,364 dtk, `bootanim` dihentikan 30,792 dtk; `NetBpfLoad: success.`
    14,492 dtk dan `netd1shot` exit 0 14,550 dtk. `single_boot_modload`
    mencatat stage1 `loaded=316 existed=0 failed=0 stashed=17` dan stage2
    `loaded=17 existed=0 failed=0`. Tidak ada panic, Oops, kernel BUG, hung
    task, IOMMU fault, `sbe_kthread`, atau `AppInit1`; 2 `Call trace` adalah
    `conninfra` BT `pwr_on callback is not back` (baseline D6) dan stack
    `page allocation failure` order:0 `SatelliteAccess` 63,162 dtk
    (`Tainted: G W OE`; direct reclaim/swap, tidak fatal). Log mencakup
    3,17–83,87 dtk dengan `log_buf_len=2m` sehingga awal ±3,17 dtk tidak
    tercakup; varian standar belum diuji terpisah. VCodec `/dev/video3` dan
    `/dev/video4` terdaftar; error probe
    `vdec_gcon`/`venc_gcon` `-22` identik baseline D6. Checklist fungsional D7
    di
    [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d7).
  - **Uji perangkat:** **boot-only PASS** (varian KernelSU, bukti dmesg);
    uji fungsional D7 belum dilakukan dan ditunda/dilonggarkan sesuai
    kebijakan global 16 Desember 2026. Warning pasca-boot
    `SatelliteAccess` (`page allocation failure` order:0, 63,16 dtk) perlu
    dipantau bila berulang.
- **Ditahan/ditolak:** `mtk-vcu.ko` tidak dibangun; `cpu_hint_mode`/uclamp
  tidak aktif; HW break timeout VCodec nonaktif; union fence/frame submit/
  retrigger DRM, C3D/WDMA/CWB donor, `sink_fmt` ABI kamera, ESD async,
  `src_pad_idx` stagger, debugfs lock, HSF DAPC, slice fence VCP, dan fitur IPI
  donor ditolak/ditahan; OIS `dw9784ois` modul mati; flash dual-source bukan
  konflik; fix sensor/6.18 sudah ada.
- **Known limitation:** fungsi D7 tetap memakai implementasi lokal; panel
  RM69220/Iris5, kamera/OIS SensorHub, dan codec VCP dipertahankan; uji
  fungsional D7 ditunda/dilonggarkan sesuai kebijakan global 16 Desember 2026
  dan pemicu OOM/race/secure MDP/metadata ROI/PQ proxy belum direproduksi;
  ABI resmi **NOT RUN**; build independen bersih M5.6 terbuka.

### 3.17 Tindak lanjut D6 dan D7

Setelah D7, tiga commit di repo device memperbaiki jalur berikut.
Pin vendor dan seri patch `common` tetap sama.

- **`4e7deef` — kepemilikan CPU.** Permintaan pause bisa masuk setelah
  pemeriksaan mask terakhir dan sebelum resume. Kebijakan biasa juga
  dapat memilih CPU yang kemudian diambil alih peminta lain. Sekarang
  `core_ctl_pause_lock` melindungi pemeriksaan, operasi scheduler dan
  pembaruan status. Pemanggilan scheduler melepas `core_ctl_state_lock`
  dan notifikasi berjalan setelah kedua lock dilepas.
- **`cf83448` — PID pada `set_tdp`.** Parameter debug VIP kini menerima
  PID positif di bawah `PID_MAX_LIMIT`. Pencarian di namespace pemanggil
  menentukan apakah task masih ada. Referensi task tetap diambil di
  bawah RCU dan dilepas sesudah prioritas diterapkan.
- **`cf76ee0` — metadata VENC.** Kegagalan QBUF bisa melewati
  `buf_finish`. Kedua jalur kini melepas referensi DMA-BUF dan menghapus
  alias HDR serta parameter dinamis. Deskriptor ganda melepas referensi
  lama saat diganti. Pengajuan ulang buffer yang masih dimiliki vb2
  ditolak sebelum metadata berubah.

**Pemeriksaan host.** Kompilasi ARM64 terarah memakai konfigurasi dan
header 7.3.1 yang tersedia. Ketiga objek menghasilkan peringatan yang
sama dengan D7. Perbandingan `nm -u` menunjukkan dua impor tambahan pada
`core_ctl.o`, yaitu `_raw_spin_lock` dan `_raw_spin_unlock`. Keduanya
tercantum di daftar simbol GKI lokal 7.3.1. Periksa kembali pada 7.3.5 LTS
sebelum promosi. Allowlist X6871 tetap sama.

Uji host terisolasi menjalankan fungsi C dengan operasi kernel simulasi.
Uji mencakup 120.000 permintaan CPU dari tiga thread, perpindahan
kepemilikan dan kegagalan scheduler, PID 65.000 serta 64 kombinasi VENC
dengan pemeriksaan referensi dan sanitizer. Seluruh skenario lulus,
begitu pula 72 unit test manifest, tiga pemeriksaan struct privat dan
`verify_full_modules`. [Status kandidat](BUILD-HISTORY.md) mencatat batas
verifikasi dan image rujukan yang masih berlaku.

### 3.18 D7.1: revert sinkronisasi cache kamera

**Temuan regresi kamera D7** (dmesg Build ID `4579d7cc72de`, device
`6f6effe`, vendor `38c8dd3`). Empat sesi kamera tercatat dengan 70,
4, 780, dan 4 frame selesai. Sesi 2 dan 4 berhenti setelah frame keempat
dan tidak melanjutkan frame; keduanya mencatat
`mtk_camsys_frame_done:ctx-0:pipe-19:req(4) not found!` (pipe 19 =
MRAW0), lalu saat penutupan `hcp_send_internal hcp id:9 ack time out!`
(pada enum vendor `mtk_hcp_isp71`, id 9 =
`HCP_IMGSYS_DEINIT_ID`; timeout 4 dtk) dan `camerahalserver` mendapat
SIGKILL lalu restart. Sesi 1 dan 3 berjalan normal; sesi 3 berjalan setelah
HAL restart. Pola ini konsisten dengan hang pada sesi kedua setiap
lifetime HAL.

**Foto malam hitam.** Foto yang dilaporkan berukuran 2976x3968
(EXIF `20:52:43.969`, ExposureTime `0,110` dtk, ISO `24395`, flash tidak
menyala) dan seluruh piksel RGB-nya bernilai `0`; thumbnail 144x192 juga
nol. Waktu EXIF cocok dengan `mtk_jpeg_release ... outsize 185168` pada
1944,151 dtk, yaitu satu-satunya encode JPEG di log, dari sesi 1 yang
berjalan normal (bukan sesi hang). Sumber JPEG 2976x3968 diserahkan ke
`mtk_jpeg` dan encode selesai 12 ms tanpa error kernel. Isi buffer Y/UV
sebelum encode belum diukur. Lihat pembanding dan bukti HAL di §3.20.

**Warning lain di log.** `plane size is too small:15122432<24000000`
(VB2 melakukan clamp; identik baseline 6.18; muncul saat validasi request
still capture 1943,829 dtk); `imbalanced put on file reference count` di
`mtk_cam_img_working_buf_pool_release` → `mtk_ccd_put_buffer` →
`mtk_ccd_buf_put` (baseline 6.18; `f_count=0` sebelum put;
`mtk_ccd_put_buffer_fd()` dan `mtk_ccd_buf_put()` sama-sama memanggil
`dma_heap_buffer_free()`); serta 6 `WARN` scheduler
`drain_rq_cpu_stop` (baseline 6.18).

**Kandidat dan isolasi.** Perubahan perilaku data-path kamera D7 hanya
`38c8dd3` yang melewati sync cache DMA saat flag `skip_cache_sync_*` VB2
aktif (VB2 menyalakannya untuk DMA-BUF). D7.1 me-revert `38c8dd3`
menjadi `752ecfd0d2e4` dan mempertahankan device `cf76ee0eefe6`, dengan
pin `common` `01edf3f5566f` tetap. Warning refcount CCD diperbaiki
terpisah setelah hasil D7.1 agar penyebab hang dan foto hitam dapat
diisolasi.

**Build dan audit.** Lab `full-lts` di-refresh ke device `cf76ee0`/vendor
`752ecfd`, lalu tahap `objects`/`in-tree`/`link`/`runtime` dan Single Boot
KernelSU `single-d7.1` dibangun. Audit ABI lokal **8/8 PASS**;
`candidate.stg` `dabdd8e0…` identik D7, `short.txt` kosong, allowlist tetap
`1.076`; KCFI build penuh 99 pasangan (92 langsung) dan audit lokal 92
pasangan, 0 mismatch. Image base SHA-256
`69b0dadb2c6ac6584b45ffb26a316be90a1584b0914d3ee932bd3f52f306b2e6`
(MD5 `2a47e96681374dabd9001c1228cd2514`), KernelSU SHA-256
`d4a268ce64566cd37314569c410c116db4b18035a316a807e2fc7e8d14794b28`
(MD5 `49380a0b46510ca09263fb2fa5fea4f8`), Build ID
`e7edff349b4220587afa6bde220f4ec16eb34ab3`.

**Penelusuran sesi kedua, 17 Desember 2026.** Pada manifest
`aee3187`, SHA-256 partisi boot aktif dan Build ID kernel cocok dengan
D7.1 KernelSU. Kamera belakang berfungsi pada sesi pertama setelah HAL
dimulai ulang. Pergantian AI CAM → Video dan buka ulang tanpa mengganti
mode sama-sama memicu hang. Revert sinkronisasi cache tidak memulihkan
preview. Hasil uji per image ada di [STATUS.md](BUILD-HISTORY.md#image-rujukan).

Pada transisi AI CAM → Video (PID 12347), trace V4L2 menunjukkan 27
QBUF dari `InitFrameHandle` untuk tiga permintaan awal dan enam dari
`SttRR_Event` untuk frame keempat. `CAM_P1` menyelesaikan 33 DQBUF
dengan pasangan minor dan indeks yang sama. DQBUF terakhir pada
3511,644082 dtk mendahului pesan MRAW0 sekitar 33 ms. Tidak ada QBUF
P1 berikutnya saat macet. IRQ SOF tetap masuk dengan penghitung
`processed(4<->4)`. Timeout HCP dan SIGKILL terjadi saat penutupan.

```text
[ 3511.676723] mtk-cam 1a000000.camisp: mtk_camsys_frame_done:ctx-0:pipe-19:req(4) not found!
12-17 08:06:23.100 12347 12741 W MtkCam/SensorPipe: [operator()] sensorId(0) has no front job, wait again...
12-17 08:06:23.912 12347 12360 W ULogGuard: TimeBomb [waitForAvailable:BufId=6] of M[P1Node:401001] executed 1846 ms(>1000) TOO LONG, dispatch key = PipelineNode=P1Node (waitForAvailableBuf6)
[ 3524.042348] mtk_hcp soc:hcp@0: hcp_send_internal hcp id:9 ack time out !
[ 3525.163238] init: Service 'camerahalserver' (pid 12347) received SIGKILL
```

Stack `SttRR_Event` (TID 12820) menunjukkan `doHintEnQ` →
`hintForEnQ` → `insertPadJob` → `padJobCreate` → `jobStoreBufInit` →
`StorageBuffer::acquireBuf` → `waitForAvailable`. Sementara itu
`CAM_P1` menunggu di `SensorPipe::deque`. ID buffer internal HAL
tidak menunjukkan nomor buffer V4L2.

**Uji pembeda.** Dengan `vendor.debug.camera.camctrl.disable_inflight_pad=1`
sementara, sesi kedua berhenti pada tiga frame. Permintaan yang sama
terus dicoba saat SOF bertambah. Properti dikembalikan setelah uji.

```text
12-17 08:07:47.483 13454 13826 W Hal3AFlowCtrl_v1.0: [getSetting] [idx(0)] (fffffffc00000003/3) act(0), is_setting_stored(0), 3a_done(0), on_ready(0), need_sync(1), initial_req(0)
12-17 08:07:47.483 13454 13826 W RequestRegulator: [doHintEnQ] (#0xfffffffc00000003) fail, ReqSize(2) sof(88) ready(0) alt(1) result(#0xffffffffffffffff) ret(0)
```

**Hipotesis awal.** Penelusuran ID permintaan dilanjutkan di §3.19. Indeks SOF berlanjut antarsesi (contoh PID
13919 mulai sesi kedua pada 47). V4L2 menghitung urutan per file handle.
Belum ada bukti bahwa penghitung ini harus direset. Probe pada
`mtk_raw_sd_subscribe_event` juga menemukan `-EINVAL` untuk
`V4L2_EVENT_REQUEST_SENSOR_TRIGGER` (`0x08000004`), yang diterima
modul stock XOS 16.3 (Build ID `365d124b652f`). Penolakan juga terjadi
pada sesi pertama yang berjalan (PID 14957). Dampak pada sesi kedua
belum terbukti. Jangan menyimpulkan penyebab dari pesan MRAW0 saja.

### 3.19 D7.2 dan kamera

**Lokasi hang pada D7.1.** Dua stack HAL (PID 12347 dan 16163)
menempatkan `AFASST_Thread` di `std::__1::mutex::lock` dari
`AIAfAssistAlgoBase::extractAllAFS+112` dalam `lib3a.af.assist.so`.
Pada PID 16163, `3A_Thread` menunggu `ThreadHelper::WaitJobDone`
di `Hal3AImp::DoCalculation`. Hasil 3A tidak kembali dan P1 mencoba
menyisipkan frame pengisi hingga menunggu buffer (§3.18). Pemilik
mutex di library vendor belum diketahui.

**Pembeda runtime.** Pada D7.1, hanya menonaktifkan bantuan AI untuk
autofokus sebelum membuka kamera membuat preview tetap berjalan selama
tiga sesi dan tujuh pergantian mode (lihat [hasil](BUILD-HISTORY.md#image-rujukan)).
Untuk diagnosis sementara, gunakan `adb shell setprop vendor.debug.af.assist.ai.enable 0`
lalu buka ulang kamera. Reboot mengembalikan nilai bawaan. Langkah ini
tidak mengaktifkan APU dan dapat memengaruhi kualitas fokus.

**Masalah APU yang terverifikasi.** D7.1 memiliki node `/dev/apusys`
tetapi driver RPMsg `apu-mdw-rpmsg` tidak memiliki perangkat terikat.
`mdw_drv_open()` pada MDW 3.0 mengembalikan `-ENODEV` ketika `mdw_dev`
kosong. HAL gagal memulai runtime inferensi.

```text
[ 3243.093827] apusys/mdw: apu mdw no dev
12-17 08:03:56.149 11192 11703 E apusys  : apusysSession_createInstance: | open apusys device node fail, errno(19/No such device)|
12-17 08:03:56.149 11192 11703 E neuron  : ERROR: APUSysEngine initialization failed.
12-17 08:06:12.286 12347 12599 E AIAfAssistAlgoBase: [extractAllAFS()] Err:  1553:, #(6) runtime is not initialized
```

MT6895 memakai `F_PRELOAD_FIRMWARE | F_AUTO_BOOT`. Di pin `01edf3f5566f`,
`rproc_add()` menjadwalkan `attach_work` untuk `RPROC_DETACHED`.
Driver langsung menulis `RPROC_OFFLINE` dan melepas referensi PM. Jika
worker membaca status itu, `rproc_boot()` meminta berkas firmware meski
firmware sudah dimuat. Log boot LTS, D5, D6 dan D7 memperlihatkan
kegagalan tersebut. Contoh D7:

```text
[    6.337113] remoteproc remoteproc2: apusys_rv is available
[    6.343153] remoteproc remoteproc2: powering up apusys_rv
[    6.343199] remoteproc remoteproc2: Direct firmware load for mrv.elf failed with error -2
[    6.343205] remoteproc remoteproc2: request_firmware failed: -2
```

**Perubahan D7.2** (device `43badc2a304a`). Untuk kombinasi kedua flag
tersebut, driver mematikan auto-boot core, lalu memanggil `rproc_boot()`
secara sinkron setelah registrasi, sebelum melepas referensi PM.
`sysfs_read_only` menjaga atribut kontrol tanpa menimpa status core.
Jika attach gagal, driver melepas registrasi dan menjalankan jalur
pembersihan probe. Tidak ada perubahan DT, kernel `common` atau properti
kamera dalam image.

**Verifikasi D7.2 KernelSU.** Properti `vendor.debug.af.assist.ai.enable`
tidak disetel. ADB menunjukkan `apusys_rv` berstatus `attached` dan
driver `apu-mdw-rpmsg` terikat ke `190e1000.apusys_rv.apu-mdw-rpmsg.4.-1`.
Awal log kernel sudah bergulir (mulai 27,72 dtk). Baris attach awal
dan eksekusi inferensi AI per frame tidak diverifikasi langsung.

CameraService mencatat kamera 0 → 4 → 0 pada 08:30:42–08:30:58.
Empat sesi RAW0 dan MRAW0 masing-masing menyelesaikan 38, 59, 55 dan
40 frame. RAW1 juga menyelesaikan 55 frame. HAL tetap hidup (PID 1704).
Tidak ditemukan `req(4) not found`, timeout HCP id 9 atau SIGKILL HAL
selama sesi tersebut. Warning CCD saat melepas buffer masih terpisah:

```text
[   45.488489] imbalanced put on file reference count
[   45.489089] mtk_ccd_buf_put+0x5c/0x80 [mtk_ccd_remoteproc 8fc831b3cefe64fc7d2eaf46c76bf544176b70e6]
[   45.489103] mtk_cam_img_working_buf_pool_release+0x64/0xbc [mtk_cam_isp ba46a82b8ddeed21b11a0984929b63f53cccb3cc]
```

**Keputusan cache VB2.** D7.1 dan D7.2 sama-sama memakai revert
`752ecfd`. Revert saja gagal memperbaiki hang. D7.2 memulihkan attach
APU dan lolos uji dengan revert tetap aktif. Belum ada pembanding
dengan APU aktif dan `38c8dd3` dipulihkan. Pertahankan D7.2 sebagai
acuan. Untuk menguji penghapusan revert, ubah hanya penanganan hint
cache dan bandingkan pergantian mode, fokus, video serta isi JPEG
foto malam pada kedua image. VB2 menyetel kedua hint untuk DMA-BUF,
sehingga perubahan ini juga memengaruhi jalur data foto.

### 3.20 Foto malam hitam

**Pembanding D7.2.** Pada 17 Desember 2026, lima JPEG hitam berukuran
141.111 byte memiliki data gambar terkompresi yang identik dengan foto
D7 (§3.18). Seluruh piksel gambar utama 2976×3968, thumbnail 144×192
dan peta penguatan HDR 1488×1984 bernilai nol. Berikut tiga jepretan
berurutan dengan kamera belakang.

| Jam WIB | Jalur aplikasi | ISO | Eksposur | Ukuran JPEG | Hasil |
|---|---|---:|---:|---:|---|
| 08.58.52 | Super Malam | 582 | 30 ms | 141.111 byte | Hitam |
| 08.59.00 | HDR | 853 | 20 ms | 5.859.716 byte | Normal |
| 08.59.05 | Super Malam | 568 | 30 ms | 141.111 byte | Hitam |

Dua JPEG hitam sebelumnya (08.55.40 dan 08.56.56) memuat `scene:28`.
Tiga foto di tabel memuat `scene:0`. Nilai ini saja tidak cukup untuk
menentukan algoritme yang dipilih HAL.

Peringatan `plane size is too small:15122432<24000000` muncul pada ketiganya.
Encoder melaporkan `outsize` 185168, 3863760 dan 185168. Foto hitam juga
terjadi sebelum dan setelah revert VB2. Pertahankan pengaturan VB2 D7.2
untuk mengisolasi perubahan pembacaan kode sensor.

**Permintaan 123.** HAL memilih `TRAN_FEATURE_TRANMEGRAWSUPERNIGHT`
untuk enam frame dan melewati AInr. Saat inisialisasi, log mencatat
`RawSuperNightWrapper: (20371)[Tran_GetSensorName] cannot open tran_imgsensor_info!!!`.
Di HAL X6871-17.0.0.101, `AncRawAlgo::init()` memanggil
`Tran_GetSensorName`, `Tran_IDMapping` dan `Tran_GetSensorID`.
HAL memakai direktori `/odm/etc/asset/camera/anc_siq/` yang memuat
`superiq_model_s5khm6sx_17201869_back_d8200` dan varian `_fast`.
Log saat rana untuk Malam otomatis sudah tertimpa. Belum ada bukti
langsung bahwa kedua mode memakai algoritme yang sama atau bahwa
kegagalan membaca kode sensor sendirian menyebabkan gambar hitam.

**Perbedaan dengan kernel bawaan.** Pada D7.2, `imgsensor` aktif tetapi
`/sys/devices/virtual/tran_imgsensor/tran_imgsensor/tran_imgsensor_info`
tidak ada, termasuk saat diperiksa sebagai root. Kebijakan SELinux
mengizinkan `mtk_hal_camera` membuka dan membaca
`tran_imgsensor_info_isp7_file`. Modul `imgsensor.ko` bawaan X6871 SP20
memilih entri `sensor-matecodes` saat menemukan sensor. Fungsi
`imgsensor_info_show` menerbitkannya sebagai pasangan kunci dan nilai.

**Kandidat D7.3.** Vendor `1ae0e195893c` mencocokkan nama driver hasil
probe dengan `sensor-names` untuk mengambil kode pada indeks yang sama
di DT. Slot fisik X6871 0–3 memakai kunci `BACK_CAMERA`, `FRONT_CAMERA`,
`MAIN2_CAMERA` dan `MAIN4_CAMERA`. Uji fungsi format di host dengan
data DT perangkat menghasilkan nama model belakang dan depan yang cocok
dengan berkas ODM, termasuk kedua varian `_fast`.

**Uji pembeda.** Periksa label SELinux dan nilai
`BACK_CAMERA=s5khm6sx_17201869` setelah boot. Ulangi foto biasa, Malam
otomatis dan Super Malam pada adegan yang sama. Cocokkan log saat rana
dan piksel JPEG. Jika pembacaan berhasil tetapi foto tetap hitam,
periksa pemuatan model serta masukan dan keluaran pemrosesan RAW.

## 4. Known Limitation & Cakupan Uji M7–M8

Butir berikut lulus audit statis dan tes host di M3.6/M5, tetapi perilaku
aktualnya di perangkat masih perlu dibuktikan di M7–M8 (rincian statis lihat
[`M3.6-AUDIT.md`](M3.6-AUDIT.md)):
Sesuai keputusan global 16 Desember 2026, verifikasi fungsional M7–M8
dilonggarkan/ditunda sampai muncul bug yang benar-benar terasa; butir di
bawah adalah checklist regresi saat bug ditemukan.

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
  (lihat [`docs/6.18/TRACKER.md`](../../6.18/TRACKER.md)).
- **D5 daya/thermal/GPU/FPSGO:** wrapper proprietary `fpsgo.ko`/`game.ko`
  tidak tersedia (XGF runtime/PowerRL/touch latency/FSTB V2/LC frequency Game
  fallback); error path registrasi hook `mtk_freq_qos` dan cleanup
  `game_exit`/`sbe_exit` belum ditutup (kondisional, pre-existing); boot-only
  sudah PASS (varian KernelSU); uji beban SBE/game, thermal throttling,
  governor `sugov_ext`, dan suspend/resume ditunda/dilonggarkan sampai muncul
  bug yang terasa (keputusan global 16 Desember 2026).
- **D6 scheduler/Task Turbo/VIP:** 8 kandidat sudah diterapkan dalam 10 commit
  (`31418a6`..`dadc875`, device), build penuh + Single Boot + **8/8 ABI lokal**
  PASS; **boot PASS (boot-only, varian KernelSU, bukti dmesg)**; uji fungsional
  D6 ditunda/dilonggarkan sampai muncul bug yang terasa
  ([§3.15](#315-tahap-d6-scheduler-task-turbo-vip)).
  `task_turbo_v.ko` proprietary (policy window/TT/camera/TGID/Binder VIP)
  tidak tersedia; hook kebijakan `vip_engine` tetap NULL, sedangkan hook
  mekanisme scheduler GPL sudah dipulihkan lewat D6.2-6. Loom
  dedicated/force-pause opsional; `trans_sched`/ODM stack tetap known
  limitation; `sched_hook_ctrl`, knob/HAL/TAS/`camera_policy`/filter/spread,
  dan redesign VIP ditolak. Boot D6 membuktikan modul termuat, `core_ctl
  en=0`, dan `task_turbo_feats` ditulis; penandaan task top-app, default mode
  VIP, hook VIP, dan stress force pause/uclamp belum terverifikasi di
  perangkat.
- **D7 display/MML/MDP/VCodec/kamera:** 13 kandidat sudah diterapkan dalam 13
  commit (10 device `47ad4d8`..`6f6effe`, 3 vendor `8403214`..`38c8dd3`), build
  penuh + Single Boot + **8/8 ABI lokal** PASS; **boot perangkat D7 PASS
  (boot-only, varian KernelSU, bukti dmesg)**; uji fungsional D7 belum
  dilakukan ([§3.16](#316-tahap-d7-display-mml-mdp-vcodec-kamera)). Uji fungsional D7
  ditunda/dilonggarkan sampai muncul bug yang terasa; checklist regresi di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d7).
  Warning pasca-boot `SatelliteAccess` (`page allocation failure` order:0,
  63,16 dtk, tidak fatal) perlu dipantau bila berulang.
  `mtk-vcu.ko` tidak dibangun; `cpu_hint_mode`/uclamp dan HW break VCodec tidak
  aktif; OIS `dw9784ois` adalah modul mati dan OIS aktual lewat SensorHub/SCP;
  panel RM69220/Iris5, kamera, dan codec VCP tetap memakai implementasi lokal;
  fitur donor yang mengubah ABI (`sink_fmt`, IPI VCP, union fence) ditolak atau
  ditahan.
