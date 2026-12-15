<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana pembaruan MTK common X6871 di Linux 7.3

Keputusan 15 Desember 2026 (diperbarui setelah promosi pin AOSP `3006a2e4ab01`) · **D1–D3.1 selesai di modul (38 commit, 8/8 ABI lokal PASS; boot D3 PASS boot-only, D3.1 ikut boot PASS saat promosi pin `3006a2e4ab01`) · D8 ditutup: pertahankan `a16w` · D4–D7 terbuka**

Semua perubahan dari donor Samsung MT6835 dikembangkan dan diuji **di 7.3
terlebih dahulu**. Selama D1–D8, cabang stabil 6.18-lts hanya menjadi
pembanding. Setelah seluruh tahap selesai, kita bisa mempertimbangkan
backport per perubahan. Tidak ada backport otomatis.

Rincian per commit untuk D1–D3.1 yang sudah selesai disimpan di arsip
[`MTK-COMMON-D1-D3.md`](../archive/7.3/MTK-COMMON-D1-D3.md); dokumen ini
memuat peta D1–D8, ringkasan status, rencana D4–D7, dan kriteria selesai.

**Status terkini:** **[D1](#d1-perbaikan-bug-terverifikasi-dan-driver-umum)**
(22 commit, `cb1bc85`..`715adc54251f`, sudah teruji boot Android 17 pada `7.3.2`),
**[D2](#d2-storage-usbtype-c-dan-buspmic-inti)** (9 commit atomik,
`28368a3`..`e18bd02fd975`), dan **[D3](#d3-modem-5g-dan-konektivitas)** (3 commit
atomik, `9c41382`..`21be439` device, `08408dc` vendor) sudah diterapkan di
`alps-kernel_device_modules` (`x6871-android18-7.3`) dan lulus build penuh
`7.3.2` + **8/8 ABI lokal** (D1 dengan kriteria M5.3 saat audit; D2/D3
diverifikasi ulang dengan kriteria ABI build `full` aktif). Kandidat D3 sudah
**boot PASS (boot-only)**; D2 tercakup pada boot D3. **Tindak lanjut kernel
D3.1** (`d7e5713`, `4c3b74d`, `ddb3e94`, `edd0f40`) selesai, dibangun ulang
dalam build penuh pada pin `3006a2e4ab01`, dan lulus **8/8 ABI lokal**;
kandidat promosi `7.3.2 + D3.1 + 3006a2e4ab01` juga **boot PASS** menurut
konfirmasi pengguna (rincian log belum dilampirkan). Kriteria fungsional
D3/D2 ditunda/dilonggarkan sampai muncul bug jelas. Kriteria ABI lokal aktif
memakai ABI build `full` terbaru + allowlist `x6871.raw`
([`PLAN.md`](PLAN.md#abi-lokal-x6871)); checkpoint berikutnya wajib memakai
kriteria aktif.
**D8 ditutup:** evaluasi stock X6871 dan donor Samsung `a17` menunjukkan `a17`
tidak kompatibel dengan firmware CSF stock (header `0.3` vs `0.4`) dan tidak
membawa platform `mt6895`; `a16w` (`r54p1-11eac0`, UK API 1.38) dipertahankan
(lihat [D8](#d8-evaluasi-mali-a17)).
**[D4](#d4-fabric-multimedia-co-processor-dan-apusys)** masih terbuka.

## Peta kerja (D1–D8)

D1–D8 mengelompokkan seluruh subsistem aktif X6871 untuk mendukung
[M7–M8](PLAN.md). Setiap tahap dapat selesai dengan keputusan mempertahankan
implementasi lokal.

| Tahap | Fokus (Prioritas Modul Aktif X6871) | Bukti yang menentukan keputusan |
|---|---|---|
| [D1](#d1-perbaikan-bug-terverifikasi-dan-driver-umum) | **D1a + D1b selesai (`715adc54251f`, 22 commit, 8/8 lokal, boot 7.3.2 PASS)** | Bug memori/lock/race teratasi dan perilaku jalur X6871 terverifikasi tanpa regresi |
| [D2](#d2-storage-usbtype-c-dan-buspmic-inti) | **D2.1–D2.3 selesai di modul (`e18bd02fd975`, 9 commit, 8/8 lokal kriteria aktif; boot tercakup pada D3)** | I/O storage, pengisian PD, OTG/gadget, suspend/resume, dan bus sensor/touch stabil |
| [D3](#d3-modem-5g-dan-konektivitas) | **D3 prioritas 1–3 selesai di modul (`21be439`, `08408dc`, 3 commit, 8/8 lokal kriteria aktif, boot PASS boot-only); tindak lanjut kernel D3.1 selesai (4 commit) dan ikut boot PASS pada promosi pin `3006a2e4ab01`** · Modem 5G+ (ECCCI/DPMAIF/MDDP), Conninfra/ConnFEM, ConnSCP/ConnADP/BTIF, BT, GPS, FM, WLAN Gen4m | 5G+ dual SIM, data, transfer, hotspot/P2P, dan pemulihan pasca-suspend tetap berfungsi |
| [D4](#d4-fabric-multimedia-co-processor-dan-apusys) | CMDQ/GCE, IOMMU, SMI, MMQOS, DMA-BUF Heaps, SCP/VCP, APUSYS | Jalur multimedia/SVP, co-processor SCP/VCP, dan NPU berjalan tanpa fault atau leak |
| [D5](#d5-daya-thermal-gpu-gedgpueb-fpsgosbe-dan-cpufreq) | Thermal/Power Throttling, GPU GED/GPUEB, FPSGO/SBE/Game, CPUFreq | Manfaat terukur tanpa regresi latensi, daya, atau suhu *(ADSP nonaktif di X6871 dilewati)* |
| [D6](#d6-scheduler-task-turbo-dan-vip) | Scheduler, Task Turbo, VIP | Kebijakan punya pemakai nyata dan lolos uji scheduler serta Rust Binder |
| [D7](#d7-display-mdpmml-video-dan-kamera) | DRM, MML, MDP legacy, VCodec, Kamera | Fungsi panel RM69220, Iris5, kamera, OIS, dan codec terjaga |
| [D8](#d8-evaluasi-mali-a17) | **Ditutup — pertahankan `a16w` (`r54p1-11eac0`, UK 1.38)** | Stock X6871 cocok `a16w` + firmware CSF header `0.3`; donor `a17` (`r56p0-14bet0`, UK 1.39) menuntut firmware header `0.4` dan tidak membawa platform `mt6895` |

## Acuan perbandingan dan filter cakupan

| Komponen | Revisi |
|---|---|
| Donor privat Samsung A15x, MT6835, Linux 6.18.21 | `ramabondanp/samsung-mt6835-kernel-6.18` di `aef3e66c196f` |
| GKI 7.3 aktif (`common`, pin AOSP `7.3.2`) | `3006a2e4ab01` (sebelumnya `3859d07ba248`; acuan awal `7.3.1`: `f737500ce56a`) |
| Device dan vendor 7.3 (awal → pasca-D1 → pasca-D2 → pasca-D3 → pasca-D3.1) | `e93d6f1d083c` → `715adc54251f` → `e18bd02fd975` → `21be439108fb` dan `373c51c28a58` → `08408dc02803` → `4c3b74deb2f4` dan `edd0f40f9536` |
| Device dan vendor 6.18 | `a1c44ef086a3` dan `277ebdd3672a` |

Bandingkan `kernel/kernel_device_modules-6.18/` dan
`vendor/mediatek/kernel_modules/` donor dengan kedua repo modul lokal.
Gunakan [`full.lock`](../../experiment/7.3/full.lock) untuk menetapkan revisi
aktual sebelum setiap tahap. Pertahankan DTB/DTBO, firmware SP20, antarmuka
ruang pengguna, dan perilaku stock X6871 sebagai acuan.

**Hasil pemetaan ulang 502 modul terpaket X6871 (`M4-experimental/modules.json`):**
- Terdapat **1.200 berkas `.c`** lintas **134 subsistem** (setelah menyaring
  hunk khusus Samsung/Transsion/SoC lain/API 7.3) dan **37 berkas header** di
  `include/*.h` yang berbeda dari donor.
- **Audit header wajib ikut diperiksa:** perubahan struct, enum, atau prototipe
  di 37 berkas `include/*.h` harus ditinjau bersama seluruh modul pemakainya
  agar tidak memicu selisih ABI atau KCFI.
- **Hal yang wajib disaring / dilewati untuk X6871:**
  - Blok khusus Samsung (`CONFIG_SEC_*`, `CONFIG_BATTERY_SAMSUNG`,
    `CONFIG_DRV_SAMSUNG`, `CONFIG_PDIC_*`, `CONFIG_USB_NOTIFY`,
    `CONFIG_MTK_SRIL_SUPPORT`, `CONFIG_KUNIT`/`CONFIG_KTF_TEST_*`).
  - Blok fitur/SoC di luar MT6895 (`mt6991`/`mt6993`/`mt6995`/`mt6878`/
    `mt6835`/`mt6886`, `CONFIG_HYPER_SOS`, `CONFIG_MTK_PKVM_*`, SMMUv3).
  - Modul dengan hardware nonaktif atau tidak ada di DTB stock X6871
    ([`DEVICES.md`](../hardware/DEVICES.md#perangkat-penting)): **ADSP**
    (`adsp.ko`, `adsp-v2.ko`, `mtk-vow.ko` — ketiga node ADSP berstatus
    `disabled` di DTB stock), `ps5170.ko`, dan `rt4831a_drv.ko`.
  - Adaptasi Linux 7.3 lokal (`timer_delete`, `WQ_PERCPU`/`WQ_UNBOUND`,
    `system_percpu_wq`/`system_dfl_wq`, `register_syscore`, Rust Binder,
    `V4L2_PIX_FMT_MT_AV1`, `devm_drm_panel_alloc`) serta kustomisasi
    Transsion (`tran_sensor`, `tc_charger_framework`, `iris5`, `goodix`,
    `aw22xxx`, `fs1599`, `rfg-mtk-tran-conf-diff`).

## D1 Perbaikan bug terverifikasi dan driver umum

**Selesai di modul.** D1a menerapkan 15 commit atomik
(`cb1bc85`..`d005194d1949`) dan D1b 7 commit (`68b5ce8`..`715adc54251f`)
untuk bug memori/lock/race dan driver umum; seluruhnya lulus build penuh
`7.3.2`, audit statis, dan **8/8 ABI lokal**, lalu ikut boot PASS. Tiga
berkas audio dipertahankan lokal. Rincian per commit, bukti audit, dan
kandidat yang di-skip ada di
[`MTK-COMMON-D1-D3.md`](../archive/7.3/MTK-COMMON-D1-D3.md#d1-perbaikan-bug-terverifikasi-dan-driver-umum).

## D2 Storage, USB/Type-C, dan bus/PMIC inti

**Selesai di modul.** D2.1–D2.3 menerapkan 9 commit atomik
(`28368a3`..`e18bd02fd975`) untuk UFS/RPMB, Type-C PD/MT6375, MTU3, xHCI,
I2C, RTC, dan Clock; build penuh `7.3.2` dan **8/8 ABI lokal** lulus, boot
tercakup pada D3 (boot-only). Daftar kandidat yang dipertahankan lokal dan
rincian per commit ada di
[`MTK-COMMON-D1-D3.md`](../archive/7.3/MTK-COMMON-D1-D3.md#d2-storage-usbtype-c-dan-buspmic-inti).

## D3 Modem 5G+ dan konektivitas

**Prioritas 1–3 selesai di modul.** Tiga commit atomik
(`9c41382`..`21be439` device, `08408dc` vendor) untuk FM `own_lock`, ConnSCP
retry bound, dan RPC/CCMNI IMS flag lulus build penuh, audit statis, **8/8 ABI
lokal**, dan boot PASS (boot-only). Kandidat WLAN/conninfra/BT/GPS tetap
ditinjau, tahan, atau di-skip sesuai keputusan di arsip. Rincian perubahan,
tabel kandidat, dan alasan skip ada di
[`MTK-COMMON-D1-D3.md`](../archive/7.3/MTK-COMMON-D1-D3.md#d3-modem-5g-dan-konektivitas).

### Tindak lanjut kernel D3.1

**Selesai.** Empat commit atomik (`d7e5713`, `4c3b74d` device; `ddb3e94`,
`edd0f40` vendor) menangani dua `WARNING` boot (`mtu3` trace dan
`cache_parity`) serta dua cacat `own_lock` FM; build ulang penuh + Single Boot
dan **8/8 ABI lokal** lulus dengan `candidate.stg` identik D3 (`2ed14af…`),
lalu ikut boot PASS pada promosi pin `3006a2e4ab01` (konfirmasi pengguna;
rincian log belum dilampirkan). Rincian temuan dan kandidat yang di-skip ada
di
[`MTK-COMMON-D1-D3.md`](../archive/7.3/MTK-COMMON-D1-D3.md#tindak-lanjut-kernel-d31).

### Rencana uji perangkat (ditunda)

Boot D3 sudah PASS (boot-only); uji fungsional D3/D2 ditunda/dilonggarkan
sampai muncul bug jelas. Daftar berikut dipertahankan untuk dijalankan saat
prioritas uji fungsional dibuka kembali.

1. Perbaikan D3/D3.1 sudah menjadi commit atomik dan lolos build `full` 7.3.2
   (`3006a2e4ab01`), `check-private-structs.py` `3/3`, KCFI `0` mismatch, serta
   **8/8 ABI lokal** dengan [kriteria aktif](PLAN.md#abi-lokal-x6871); lihat
   hasil di [`STATUS.md`](STATUS.md) dan rincian D3.1 di
   [`MTK-COMMON-D1-D3.md`](../archive/7.3/MTK-COMMON-D1-D3.md). Kandidat
   promosi sudah boot PASS menurut konfirmasi pengguna; pastikan rincian
   `WARNING` kernel (`mtu3`, `cache_parity`) dari log bila tersedia.
   Kandidat yang masih berstatus tinjau/tahan belum diterapkan.
2. Uji tiga prioritas D3 sesuai tabel di arsip. Untuk FM, periksa juga tune,
   RDS dan volume. Untuk ConnSCP, bandingkan waktu tunggu pemanggil dan
   selesainya worker. Untuk RPC, uji IMS, data 5G+ dual SIM dan transisi
   Q0 → Q1 → Q0 dengan dan tanpa pengaturan ioctl.
3. Sebelum mengubah jalur modem lain, ukur latensi TX/RX DPMAIF, periksa
   pemulihan modem setelah mode pesawat dan suspend/resume, serta catat
   mode offload hasil negosiasi saat hotspot aktif.
4. Bandingkan GPS EMI pada DT saat boot dengan nilai dari kedua driver.
   Uji waktu hingga posisi pertama, tidur/bangun GPS bersamaan dengan WiFi,
   baca node info GPS saat inisialisasi ADIE dan buka ulang GPS setelah
   restart SCP.
5. Uji pairing dan audio BT, asosiasi dan transfer WiFi dua arah,
   hotspot/P2P, WoWLAN, suspend/resume serta coredump BT/WLAN. Pertahankan
   DTB/DTBO, firmware, NVRAM dan HAL stock selama perbandingan.

## D4 Fabric multimedia, co-processor, dan APUSYS

1. **CMDQ/GCE, IOMMU, SMI, MMQOS, dan DMA-BUF Heaps (`mtk-cmdq-drv-ext.ko`,
   `cmdq-sec-drv.ko`, `mtk_iommu.ko`, `iommu_secure.ko`, `mtk-smi.ko`,
   `mmqos-common.ko`, `system_heap.ko`, `mtk_sec_heap.ko`, `mtk-mminfra-*.ko`,
   `mtk-mm-monitor-controller.ko`):** tinjau perbaikan konkurensi, timeout
   interruptible di `cmdq-sec-helper.c`, validasi return `mmqos-vcp.c`, dan
   penanganan error/fault IOMMU/SMI. Lewati jalur pKVM/SMMUv3/`CONFIG_HYPER_SOS`.
2. **SCP, VCP, dan SoC (`scp.ko`, `vcp.ko`, `mtk-mmdvfs-v3.ko`, `mtk-mbox.ko`,
   `mtk-scpsys.ko`, `mtk-dvfsrc-helper.ko`, `mtk_slbc.ko`):** pastikan
   kompatibilitas penuh dengan firmware `scp.img`/VCP stock SP20 serta
   konsumen aktif (SensorHub, Touch, OIS, Elliptic, VDEC/VENC, MML).
3. **APUSYS (`apusys.ko`, `apu_top.ko`):** tinjau perbaikan penguncian
   `gtable_lock` di `apummu_mgt.c` serta penanganan error `dma_fence_signal`
   dan penghapusan leak alamat pointer kernel di trace `mdw_cmd.c`.

## D5 Daya, thermal, GPU GED/GPUEB, FPSGO/SBE, dan CPUFreq

- **Thermal dan Power Throttling (`thermal_interface.ko`, `soc_temp_lvts.ko`,
  `pmic_temp.ko`, `mtk_*_throttling.ko`, `mtk_peak_power_budget.ko`,
  `mtk_pbm.ko`):** evaluasi perbaikan di luar fix D1a dengan menjaga batas
  daya stock dan properti Transsion (`rfg-mtk-tran-conf-diff`).
- **GPU GED dan GPUEB (`ged.ko`, `mtk_gpu_hal.ko`, `mtk_gpu_qos.ko`,
  `mtk_gpueb.ko`):** tinjau perbaikan DVFS/event/hal di `ged` serta pemanggil
  `gpueb_timesync_update` pada platform aktif (pisahkan perubahan penguncian
  dari perubahan tipe hasil init). Uji beban GPU dan suspend/resume berulang.
- **FPSGO, SBE, dan Game (`mtk_fpsgo_v8.ko`, `mtk_sbe.ko`, `mtk_game.ko`,
  `mtk_perf_ioctl.ko`):** bandingkan distribusi waktu frame dan wakeup pada
  beban sama. Periksa urutan kerja lintas CPU sebelum mengganti single-thread
  workqueue (`max_active = 1` saja tidak menjamin serialisasi global).
- **CPUFreq dan DVFS (`cpudvfs.ko`, `mediatek-cpufreq-hw.ko`):** verifikasi
  satuan frekuensi, tabel OPP, dependensi firmware, dan pertahankan binding DT
  stock serta `WQ_PERCPU` pada `pf_ctrl.c`.
- **ADSP (`adsp.ko`, `adsp-v2.ko`, `mtk-vow.ko`) — Dilewati di X6871:**
  ketiga node ADSP berstatus `disabled` di DTB stock X6871
  ([`DEVICES.md`](../hardware/DEVICES.md#perangkat-penting)), sehingga tidak
  perlu di-port untuk X6871.

## D6 Scheduler, Task Turbo, dan VIP

Dari 47 nama registrasi hook langsung pada direktori scheduler donor, 45
ditemukan di ekspor tracepoint 7.3 awal. Periksa prototipe, konteks lock,
urutan pemanggilan, dan konfigurasi sebelum mengadopsi kebijakan baru.

| Hook yang berbeda | Keputusan awal |
|---|---|
| `android_rvh_update_deadline` | Donor memakai `mtk_scenario_policy/src/camera_policy.c`. Tinjau bila pemicu kebijakan kamera tersedia dan ada bukti masalah latensi. Ukur dampak terhadap EEVDF dan preemption. |
| `android_vh_dump_throttled_rt_tasks` | Lewati selama `CONFIG_RT_GROUP_SCHED` nonaktif. |

Evaluasi `sched_hook_ctrl`, `sched_knob_ctrl`, HAL, dan `gear_hint` beserta
konsumen masing-masing. Pertahankan hook Rust Binder, urutan registrasi,
dan cleanup Task Turbo serta VIP lokal. Jalankan uji M7 untuk CPU pause,
NOHZ, migrasi, PELT 1/2/4, VIP, transaksi Binder, dan freeze/thaw.
Jika perlu mengubah GKI, periksa AOSP Gerrit dan ikuti
[aturan seri patch](BUILD.md#seri-patch-dan-pembaruan-pin).

## D7 Display, MDP/MML, video, dan kamera

Pisahkan perubahan framebuffer dan fence DRM (`mediatek_drm_v1.ko`) dari
perubahan MML (`mtk-mml.ko`), **MDP legacy (`mdp_drv_mt6895.ko`, aktif di
`modules.load`; pertahankan fix off-by-one `63388444bc46`)**, codec
(`mtk-vcodec-*.ko`, `mtk_jpeg.ko`), dan framework kamera (`mtk-cam-isp.ko`,
`imgsensor.ko`, `mtk_imgsys_*.ko`, `camera_eeprom_v4l2.ko`). Pertahankan
jalur DDP, panel RM69220, Iris5, sensor, EEPROM, dan kalibrasi X6871. Uji
perubahan refresh rate, layar mati/nyala, pemutaran dan perekaman video,
pergantian kamera, fokus, dan OIS. Verifikasi kompatibilitas ioctl dengan
HAL stock sebelum menerima perubahan.

## D8 Evaluasi Mali A17

**Keputusan setelah tinjauan ulang — pertahankan `a16w` di X6871.**
Ada dua penghalang independen untuk mengganti driver secara langsung.
Target build `a17` tidak mencakup MT6895. Sekalipun platform sudah diport,
loader CSF `a17` akan menolak firmware SP20 sebelum negosiasi UK dengan
userspace. Perubahan minor UK sendiri belum membuktikan kegagalan aplikasi.

| Acuan yang diperiksa | Bukti |
|---|---|
| Stock X6871 `X6871-16.3.0.155SP20(OP008PF001AZ)`, `4a74bdd85d3f` | `mali_kbase_mt6895_a16w.ko` (`f5725a9a…`) melaporkan `r54p1-11eac0`, UK 1.38. `libGLES_mali.so` (`c91148dc…`) memuat string rilis yang sama. `vulkan.mali.so` bergantung pada pustaka ini. Hash di sini memakai SHA-256. |
| Build 7.3.2 D2, `common` `3859d07ba248`, device `e18bd02fd975`, vendor `373c51c28a58` | Ketiga modul Mali di staging sesuai `modules.json`. `mali_kbase_mt6895_a16w.ko` dimuat lewat `single_boot_post_vendor.load` dan melaporkan DDK serta UK yang sama dengan stock. |
| Samsung MT6835 `aef3e66c196f`, direktori `mali_avalon/a17` | `r56p0-14bet0`, UK 1.39. Perbandingan berdasarkan path relatif tanpa deteksi rename mencatat 209 berkas berubah, 38 hanya di `a16w`, dan 27 hanya di `a17`. |

### Firmware dan waktu kegagalan

DTB dasar stock `/mali@13000000` memuat `mediatek,mali`, `arm,mali-valhall`,
`ged-supply` dan `operating-points-v2`, tanpa properti `firmware-name`.
Berkas default `vendor/firmware/mali_csffw.bin` (`fb3201df…`, Git SHA
`d39012e5…`) memiliki magic `0xC3F13A6E` dan byte 4–5 `03 00` (minor, mayor).
Di `csf/mali_kbase_csf_firmware.c`, `kbase_csf_firmware_load_init()`
membandingkan kedua angka secara persis. Header ini lolos syarat versi
`a16w` (0.3) dan menghasilkan `-EINVAL` pada `a17` (0.4).

Kedua driver menunda pemuatan firmware. Di `mali_kbase_core_linux.c`,
`kbase_open()` memanggil `kbase_device_firmware_init_once()` sebelum membuat
konteks file. Penulisan kebijakan daya juga bisa memicu inisialisasi lebih
dulu. Jadi probe platform yang berhasil belum membuktikan GPU dapat dipakai.
Donor tidak menyertakan `mali_csffw.bin` pengganti. Mengubah byte versi
atau melonggarkan pemeriksaan tidak membuktikan kompatibilitas protokol.

### Platform dan workqueue

- `BUILD.bazel` untuk `a17` hanya mendaftarkan `mt6953`, `mt6991`, `mt6993`
  dan `mt6995`. Direktori ini tidak memiliki `platform/mt6895`,
  `mt6895.fragment`, `mtk_platform_devfreq_governor.c` atau
  `mtk_platform_devfreq_thermal.c`. Ketiga objek platform, governor dan
  thermal terkompilasi pada D2. Modul akhir memuat `mtk_devfreq_governor_init`
  dan `mtk_devfreq_thermal_get_real_power`.
- Varian terpisah `a17_jm` memang menyertakan kedua berkas devfreq dan
  sumber loader CSF 0.3. Targetnya hanya `mt6835` dengan `MALI_USE_CSF=0`.
  X6871 memakai `CONFIG_MALI_CSF_SUPPORT=y` dan `CONFIG_MALI_REAL_HW=y`.
  Kode yang tidak aktif di JM tidak memvalidasi jalur CSF X6871.
- Pada pin 7.3, `kernel/workqueue.c` masih mengekspor `system_wq` dengan
  peringatan deprekasi. Alokasi tanpa `WQ_PERCPU` atau `WQ_UNBOUND` memicu
  `WARN_ONCE` dan memilih `WQ_PERCPU`. Untuk port mendatang, tinjau jalur
  PM, CSF, reload firmware, KCPU dan reset terhadap perbaikan lokal
  `e8d1217da5ec` dan `373c51c28a58`. Ini risiko runtime, bukan bukti
  kegagalan link.

### UAPI arm64 dan pengguna stock

Probe Clang r596125 (`--target=aarch64-linux-gnu`) membandingkan nilai
`KBASE_IOCTL_*` dari `mali_kbase_ioctl.h` termasuk header CSF, serta layout
record melalui `-fdump-record-layouts-complete`. Profil dasar mengikuti
opsi X6871 dengan tes unit, SLC dinamis V2, pemaksaan halaman besar dan
optimisasi IRQ nonaktif.

| Pemeriksaan | Hasil |
|---|---|
| Nomor ioctl dan layout | 57 perintah di `a16w`, 53 di `a17`. Seluruh 53 nilai bersama dan 50 layout bernama `kbase_ioctl_*` yang sama tetap identik. |
| Handler | `DISJOINT_QUERY` dan `SET_LIMITED_CORE_COUNT` hilang dari dispatch `a17`. Makro `HWCNT_READER_SETUP` dan `HWCNT_SET` juga hilang dari header, tetapi keduanya sudah tidak ditangani di dispatch CSF `a16w`. |
| Pustaka stock | Dari pemanggilan langsung `ioctl@plt` di `libGLES_mali.so` arm64, 42 kode KBASE unik dapat dicocokkan ke kedua header. Tidak terlihat dua perintah yang kehilangan handler. Cakupan ini tidak mencakup semua pemanggilan tidak langsung atau klien lain. |
| Opsi konfigurasi donor | `CONFIG_MALI_MTK_SLC_DYNAMIC_POLICY_V2=y` mengubah `MEM_IMPORT` dari `0xc0188016` ke `0xc0288016` serta `MEM_ALLOC_EX` dari `0xc040803b` ke `0xc048803b`. Keduanya dipakai pustaka stock dengan kode lama. `CONFIG_MALI_MTK_ACCELERATION_STRUCTURE_FORCE_LARGE_PAGE=y` sendiri juga mengubah `MEM_ALLOC_EX`. |
| Tipe dan properti | `base_fence` dan `kbase_fence` sama-sama 8 byte dengan offset 0 dan 4. `mali_base_gpu_thread_props` bertambah dari 24 ke 32 byte. `GET_GPUPROPS` mengirim pasangan kunci/nilai dengan properti baru `NUM_ACTIVE_GRANULARITY`, sehingga kompatibilitas parser perlu diuji. |

Handshake dapat memilih UK 1.38 melalui `min_t()` jika mayor cocok.
**Batas bukti** — pengujian hanya mencakup artefak D2, analisis statis dan
kompilasi header. Driver `a17` belum dibangun atau diuji pada perangkat.
Buka kembali D8 bila ada pasangan driver CSF dan firmware resmi yang sesuai
untuk X6871, port MT6895 lengkap, serta bukti kompatibilitas userspace stock.
Uji grafis GLES/Vulkan, GED/DVFS, suhu dan suspend/resume pada build terpisah
sesuai syarat [verifikasi 7.3](BUILD.md#verifikasi-lokal-m54).

## Kriteria selesai dan keputusan backport

1. **Sebelum port**, catat pin, pemanggil aktif, kondisi pemicu, hasil
   pembanding, dan cara mengulang uji. Gunakan varian Single Boot dan
   firmware yang sama. Pisahkan satu perubahan perilaku per commit.
2. **Untuk setiap checkpoint yang mengubah kode**, ikuti
   [alur modul](../../experiment/7.3/MODULES.md), perbarui pin dan tree,
   lalu periksa build full, modpost, dependensi, CRC, layout, KCFI, serta
   paket boot dan recovery. Wajib lulus
   [ABI lokal 8/8](BUILD.md#verifikasi-lokal-m54) sebelum uji perangkat.
   Jangan mengubah allowlist `x6871.raw` untuk meloloskan kandidat; perubahan
   allowlist harus ditinjau dan di-commit tersendiri.
3. **Setelah uji**, catat bukti dan alasan keputusan di
   [`TRACKER.md`](TRACKER.md) serta hasil perangkat di [`STATUS.md`](STATUS.md).
   Terima hanya perubahan yang manfaatnya terbukti tanpa regresi. Batalkan
   perubahan yang gagal. Kandidat yang menunggu bukti tetap terbuka sampai
   ada keputusan eksplisit untuk menerima atau melewatinya.
4. **Sesudah semua D1–D8 ditutup**, ulangi
   [build independen bersih](BUILD.md#build-independen-m56) untuk seri
   akhir dan verifikasi regresi gabungan. Ikuti [`PLAN.md`](PLAN.md) untuk
   syarat stabilisasi dan rilis publik.
5. **Baru setelah itu**, pertimbangkan backport ke 6.18-lts. Pilih per
   commit berdasarkan kebutuhan nyata pada cabang stabil, dependensi, dan
   risiko. Jika disetujui, adaptasikan terhadap API 6.18 dan jalankan
   build, audit ABI, dan uji perangkat 6.18 secara terpisah.
