<!-- SPDX-License-Identifier: GPL-2.0-only -->

> **Arsip saat audit D9.5** · Sumber `4847424`. Status dan instruksi di bawah
> berlaku pada saat pencatatan. Lihat [status aktif](../../7.3/STATUS.md)
> dan [pekerjaan scheduler dan DVFS](SCHED-DVFS-D9.md).

# Rencana pembaruan MTK common X6871 di Linux 7.3

Keputusan 15 Desember 2026 (diperbarui 16 Desember 2026 setelah migrasi pin LTS
dan implementasi D5/D6/D7) · **D1–D7 selesai di modul (94 commit, 8/8 ABI lokal
PASS; boot D3 PASS boot-only, D3.1 ikut boot PASS saat promosi pin
`3006a2e4ab01`; D4–D7 boot PASS boot-only; D7 varian KernelSU, bukti dmesg) ·
D8 ditutup: pertahankan `a16w`**

**Tindak lanjut D6–D7 dan D7.1.** Tiga commit tambahan menangani
kepemilikan CPU, validasi PID VIP dan pelepasan metadata VENC. D7.1
kemudian me-revert `38c8dd3` (sinkronisasi cache kamera) sambil
mempertahankan device `cf76ee0`; build penuh, Single Boot, dan 8/8 ABI
lokal lulus, sedangkan uji perangkat belum dijalankan. Jumlah 94 commit
dan hasil boot di atas merujuk ke D1–D7 awal. Lihat
[catatan teknis D6–D7](TRACKER-HISTORY.md#317-tindak-lanjut-d6-dan-d7),
[catatan D7.1](TRACKER-HISTORY.md#318-d71-revert-sinkronisasi-cache-kamera), dan
[status verifikasi](BUILD-HISTORY.md).

Semua perubahan dari donor Samsung MT6835 dikembangkan dan diuji **di 7.3
terlebih dahulu**. Selama D1–D8, cabang stabil 6.18-lts hanya menjadi
pembanding. Setelah seluruh tahap selesai, kita bisa mempertimbangkan
backport per perubahan. Tidak ada backport otomatis.

Rincian per commit untuk D1–D3.1 yang sudah selesai disimpan di arsip
[`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md); dokumen ini
memuat peta D1–D8, ringkasan status, implementasi D4–D7, dan kriteria selesai.

**Kebijakan verifikasi fungsional (keputusan global 16 Desember 2026):**
verifikasi fungsional fitur/perangkat untuk seluruh tahap D1–D8 dan M7–M8
dilonggarkan/ditunda sampai muncul bug yang benar-benar terasa. Boot, build,
audit statis, dan ABI lokal 8/8 tetap wajib; checklist uji tiap tahap adalah
panduan regresi saat bug ditemukan, bukan blocker.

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
([`PLAN.md`](../../7.3/PLAN.md#abi-lokal-x6871)); checkpoint berikutnya wajib memakai
kriteria aktif.
**D8 ditutup:** evaluasi stock X6871 dan donor Samsung `a17` menunjukkan `a17`
tidak kompatibel dengan firmware CSF stock (header `0.3` vs `0.4`) dan tidak
membawa platform `mt6895`; `a16w` (`r54p1-11eac0`, UK API 1.38) dipertahankan
(lihat [D8](#d8-evaluasi-mali-a17)).
**[D4](#d4-fabric-multimedia-co-processor-dan-apusys)** selesai di modul
sebagai **20 commit atomik** (`41653e0`..`457c128` device) dari 19 kandidat
yang diterapkan; APU-5 gugur karena `dma_fence_signal()` bertipe `void` di
7.3. Seluruh commit lulus checkpatch commit message, build penuh `7.3.2`,
Single Boot standar + KernelSU, audit statis, dan **8/8 ABI lokal**; boot
perangkat D4 PASS (boot-only), uji fungsional lanjutan ditunda/dilonggarkan
sampai muncul bug yang terasa (keputusan global 16 Desember 2026).
Prioritas 1 `gtable_lock` apummu ternyata tidak
aktif di X6871; kandidat aktif utama ada di CMDQ/IOMMU/heap, SCP/VCP, dan
jalur ioctl APUSYS. Rincian di
[D4](#d4-fabric-multimedia-co-processor-dan-apusys).
**[D5](#d5-daya-thermal-gpu-gedgpueb-fpsgosbe-dan-cpufreq)** selesai di modul:
**13 commit atomik** (`1d88d52`..`b872f53`, device) untuk 13 kandidat
(1 P1, 7 P2, 5 P3) — thermal/power, GPU GED/gpu_bm, FPSGO/SBE/Game, dan
CPUFreq/DVFS. Akar masalah `sbe_kthread: page allocation failure: order:5`
(`kcalloc()` 123.840 B di `__sbe_receive_frame_end()`) diganti
`vzalloc()`/`vfree()`; error path `kthread_create()` kini membersihkan sumber
daya init; hook freq QoS `cpudvfs` aktif di 7.3; allowlist X6871 diperluas ke
`1.076` simbol. Build penuh `7.3.5` LTS, Single Boot standar + KernelSU,
audit statis, dan **8/8 ABI lokal** lulus; **boot perangkat D5 PASS
(boot-only, varian KernelSU, bukti dmesg)**; uji fungsional D5
dilonggarkan/ditunda sampai muncul bug yang terasa (keputusan 16 Desember
2026).
Perubahan workqueue FPSGO donor tetap ditolak karena tidak lagi menjamin
serialisasi lintas CPU; wrapper proprietary `fpsgo.ko`/`game.ko` tetap known
limitation. Rincian di
[D5](#d5-daya-thermal-gpu-gedgpueb-fpsgosbe-dan-cpufreq).
**[D6](#d6-scheduler-task-turbo-dan-vip)** selesai di modul: **8 kandidat
diterapkan dalam 10 commit** (`31418a6`..`dadc875`, device; dua commit
lanjutan menutup recheck `force_pause_req` sebelum resume dan refresh clock rq
setelah `RETRY_TASK`). Build penuh `7.3.5` LTS, Single Boot standar + KernelSU,
audit statis, dan **8/8 ABI lokal** lulus; **boot perangkat D6 PASS
(boot-only, varian KernelSU, bukti dmesg)**; uji fungsional D6
dilonggarkan/ditunda sampai muncul bug yang terasa. `candidate.stg` tetap
`dabdd8e0…` identik D5 tanpa simbol ABI baru;
`task_turbo.ko` beralih dari `android_vh_cgroup_set_task` ke tracepoint
`cgroup_attach_task` yang sudah di allowlist. Default `tt_vip_enable` kembali
`SPECIAL` (2), dan hook VIP yang menargetkan API scheduler GPL terpasang.
Sebagian besar fitur donor (`sched_knob_ctrl`, HAL, TAS, `camera_policy`,
filter/spread, prio task control, redesign VIP) tetap ditolak karena tidak ada
pemakai nyata di X6871; hook `android_rvh_update_deadline` tidak tersedia di
7.3, dan policy `task_turbo_v` proprietary tetap known limitation. Rincian di
[D6](#d6-scheduler-task-turbo-dan-vip).
**[D7](#d7-display-mdpmml-video-dan-kamera)** selesai di modul: **13 kandidat
diterapkan dalam 13 commit atomik** (10 commit device `47ad4d8`..`6f6effe`,
3 commit vendor `8403214`..`38c8dd3`). Build penuh `7.3.5` LTS, Single Boot
standar + KernelSU, audit statis, dan **8/8 ABI lokal** lulus; `candidate.stg`
tetap `dabdd8e0…` identik D6 tanpa simbol ABI baru. Race UAF worker INIT VDEC
ditutup dengan barrier `worker_lock`; validasi alamat rendah PQ proxy DRM,
indeks `ccfg` MML, error path metadata secure MDP, kebocoran `qprects_dma`
VENC, OOM request kamera, race `ccu_lock` kamera, serta kandidat P3 (OOM mode
ext DRM, skala DSI long-read, guard `cmdq_group_cb`, ceiling `DP_BANDWIDTH`,
cleanup OOM histogram MML PQ, hint cache-sync vb2) diterapkan. **Boot perangkat
D7 PASS (boot-only, varian KernelSU, bukti dmesg)**; uji fungsional D7 belum
dilakukan. Rincian di [D7](#d7-display-mdpmml-video-dan-kamera).

**Pin `kernel/common` pindah ke LTS (16 Desember 2026):** cabang
`android18-7.3-lts` pada `01edf3f5566f` (Linux 7.3.5, KMI 0) menggantikan
`android18-7.3` `3006a2e4ab01`. Manifest dasar `common-android18-7.3`, proyek
lain, dan `full.lock` tidak berubah. Hasil D1–D4 di bawah tetap diukur pada
7.3.2; D5–D7 diukur pada pin LTS 7.3.5. Build, audit 8/8, dan boot PASS
(boot-only, varian KernelSU) pin LTS ada di [`STATUS.md`](BUILD-HISTORY.md) dan
[`TRACKER.md`](TRACKER-HISTORY.md#313-migrasi-pin-common-ke-lts).

## Peta kerja (D1–D8)

D1–D8 mengelompokkan seluruh subsistem aktif X6871 untuk mendukung
[M7–M8](../../7.3/PLAN.md). Setiap tahap dapat selesai dengan keputusan mempertahankan
implementasi lokal.

| Tahap | Fokus (Prioritas Modul Aktif X6871) | Bukti yang menentukan keputusan |
|---|---|---|
| [D1](#d1-perbaikan-bug-terverifikasi-dan-driver-umum) | **D1a + D1b selesai (`715adc54251f`, 22 commit, 8/8 lokal, boot 7.3.2 PASS)** | Bug memori/lock/race teratasi dan perilaku jalur X6871 terverifikasi tanpa regresi |
| [D2](#d2-storage-usbtype-c-dan-buspmic-inti) | **D2.1–D2.3 selesai di modul (`e18bd02fd975`, 9 commit, 8/8 lokal kriteria aktif; boot tercakup pada D3)** | I/O storage, pengisian PD, OTG/gadget, suspend/resume, dan bus sensor/touch stabil |
| [D3](#d3-modem-5g-dan-konektivitas) | **D3 prioritas 1–3 selesai di modul (`21be439`, `08408dc`, 3 commit, 8/8 lokal kriteria aktif, boot PASS boot-only); tindak lanjut kernel D3.1 selesai (4 commit) dan ikut boot PASS pada promosi pin `3006a2e4ab01`** · Modem 5G+ (ECCCI/DPMAIF/MDDP), Conninfra/ConnFEM, ConnSCP/ConnADP/BTIF, BT, GPS, FM, WLAN Gen4m | 5G+ dual SIM, data, transfer, hotspot/P2P, dan pemulihan pasca-suspend tetap berfungsi |
| [D4](#d4-fabric-multimedia-co-processor-dan-apusys) | **Selesai di modul (`457c128`, 20 commit, 8/8 lokal); boot PASS boot-only; fungsional dilonggarkan sampai bug jelas** · CMDQ/GCE, IOMMU, SMI, MMQOS, DMA-BUF Heaps, SCP/VCP, APUSYS | Jalur multimedia/SVP, co-processor SCP/VCP, dan NPU berjalan tanpa fault atau leak |
| [D5](#d5-daya-thermal-gpu-gedgpueb-fpsgosbe-dan-cpufreq) | **Selesai di modul (`b872f53`, 13 commit, 8/8 lokal); boot PASS boot-only; uji fungsional dilonggarkan sampai bug jelas** · Thermal/Power Throttling, GPU GED/GPUEB, FPSGO/SBE/Game, CPUFreq | Manfaat terukur tanpa regresi latensi, daya, atau suhu *(ADSP nonaktif di X6871 dilewati)* |
| [D6](#d6-scheduler-task-turbo-dan-vip) | **Selesai di modul (`dadc875`, 10 commit, 8/8 lokal); boot PASS boot-only; uji fungsional dilonggarkan sampai bug jelas** · Scheduler, Task Turbo, VIP | Kebijakan punya pemakai nyata dan lolos uji scheduler serta Rust Binder |
| [D7](#d7-display-mdpmml-video-dan-kamera) | **Selesai di modul (`6f6effe` device, `38c8dd3` vendor, 13 commit, 8/8 lokal); boot PASS boot-only, fungsional dilonggarkan** · DRM, MML, MDP legacy, VCodec, Kamera | Fungsi panel RM69220, Iris5, kamera, OIS, dan codec terjaga |
| [D8](#d8-evaluasi-mali-a17) | **Ditutup — pertahankan `a16w` (`r54p1-11eac0`, UK 1.38)** | Stock X6871 cocok `a16w` + firmware CSF header `0.3`; donor `a17` (`r56p0-14bet0`, UK 1.39) menuntut firmware header `0.4` dan tidak membawa platform `mt6895` |

## Acuan perbandingan dan filter cakupan

| Komponen | Revisi |
|---|---|
| Donor privat Samsung A15x, MT6835, Linux 6.18.21 | `ramabondanp/samsung-mt6835-kernel-6.18` di `aef3e66c196f` |
| GKI 7.3 aktif (`common`, pin AOSP `7.3.5` LTS) | `01edf3f5566f` (sebelumnya `3006a2e4ab01`; acuan awal `7.3.1`: `f737500ce56a`; `7.3.2`: `3859d07ba248`) |
| Device dan vendor 7.3 (awal → pasca-D1 → pasca-D2 → pasca-D3 → pasca-D3.1 → pasca-D4 → pasca-D5 → pasca-D6 → pasca-D7) | `e93d6f1d083c` → `715adc54251f` → `e18bd02fd975` → `21be439108fb` dan `373c51c28a58` → `08408dc02803` → `4c3b74deb2f4` dan `edd0f40f9536` → `457c128f62e9` dan `edd0f40f9536` → `b872f53d1f85` dan `edd0f40f9536` → `dadc8751e94e` dan `edd0f40f9536` → `6f6effe0c2f7` dan `38c8dd314b5d` |
| Device dan vendor 7.3 setelah tindak lanjut D6–D7 | `cf76ee0eefe6` dan `38c8dd314b5d` |
| Device dan vendor 7.3 D7.1 (revert `38c8dd3`) | `cf76ee0eefe6` dan `752ecfd0d2e4` |
| Device dan vendor 6.18 | `a1c44ef086a3` dan `277ebdd3672a` |

Bandingkan `kernel/kernel_device_modules-6.18/` dan
`vendor/mediatek/kernel_modules/` donor dengan kedua repo modul lokal.
Gunakan [`full.lock`](../../../experiment/7.3/full.lock) untuk menetapkan revisi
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
    ([`DEVICES.md`](../../hardware/DEVICES.md#perangkat-penting)): **ADSP**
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
[`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#d1-perbaikan-bug-terverifikasi-dan-driver-umum).

## D2 Storage, USB/Type-C, dan bus/PMIC inti

**Selesai di modul.** D2.1–D2.3 menerapkan 9 commit atomik
(`28368a3`..`e18bd02fd975`) untuk UFS/RPMB, Type-C PD/MT6375, MTU3, xHCI,
I2C, RTC, dan Clock; build penuh `7.3.2` dan **8/8 ABI lokal** lulus, boot
tercakup pada D3 (boot-only). Daftar kandidat yang dipertahankan lokal dan
rincian per commit ada di
[`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#d2-storage-usbtype-c-dan-buspmic-inti).

## D3 Modem 5G+ dan konektivitas

**Prioritas 1–3 selesai di modul.** Tiga commit atomik
(`9c41382`..`21be439` device, `08408dc` vendor) untuk FM `own_lock`, ConnSCP
retry bound, dan RPC/CCMNI IMS flag lulus build penuh, audit statis, **8/8 ABI
lokal**, dan boot PASS (boot-only). Kandidat WLAN/conninfra/BT/GPS tetap
ditinjau, tahan, atau di-skip sesuai keputusan di arsip. Rincian perubahan,
tabel kandidat, dan alasan skip ada di
[`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#d3-modem-5g-dan-konektivitas).

### Tindak lanjut kernel D3.1

**Selesai.** Empat commit atomik (`d7e5713`, `4c3b74d` device; `ddb3e94`,
`edd0f40` vendor) menangani dua `WARNING` boot (`mtu3` trace dan
`cache_parity`) serta dua cacat `own_lock` FM; build ulang penuh + Single Boot
dan **8/8 ABI lokal** lulus dengan `candidate.stg` identik D3 (`2ed14af…`),
lalu ikut boot PASS pada promosi pin `3006a2e4ab01` (konfirmasi pengguna;
rincian log belum dilampirkan). Rincian temuan dan kandidat yang di-skip ada
di
[`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md#tindak-lanjut-kernel-d31).

### Rencana uji perangkat (ditunda)

Boot D3 sudah PASS (boot-only); uji fungsional D3/D2 ditunda/dilonggarkan
sampai muncul bug yang terasa (keputusan global 16 Desember 2026). Daftar
berikut adalah checklist regresi saat bug ditemukan.

1. Perbaikan D3/D3.1 sudah menjadi commit atomik dan lolos build `full` 7.3.2
   (`3006a2e4ab01`), `check-private-structs.py` `3/3`, KCFI `0` mismatch, serta
   **8/8 ABI lokal** dengan [kriteria aktif](../../7.3/PLAN.md#abi-lokal-x6871); lihat
   hasil di [`STATUS.md`](BUILD-HISTORY.md) dan rincian D3.1 di
   [`MTK-COMMON-D1-D3.md`](MTK-COMMON-D1-D3.md). Kandidat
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

**Diterapkan 15 Desember 2026 sebagai 20 commit atomik.** Perbandingan source
lokal 7.3.2 (device `4c3b74deb2f4`, vendor `edd0f40f9536`, pin
`3006a2e4ab01`) terhadap donor Samsung MT6835 6.18.21 (`aef3e66c196f`) dan
modul stock SP20 (`4a74bdd85d3f`), diverifikasi dengan daftar 502 modul, objek
build, DTB/DTBO stock, serta simbol dan disassembly modul stock. Dari 20
kandidat analisa, **19 diterapkan** dan **APU-5 gugur** karena
`dma_fence_signal()` bertipe `void` di Linux 7.3 sehingga pemeriksaan return
donor tidak dapat diterapkan. APU-3 diikuti satu commit pembersihan pointer
tambahan (`457c128`). Seluruh commit lulus checkpatch commit message, build
`full` 7.3.2, Single Boot standar + KernelSU, audit statis, dan **8/8 ABI
lokal**. Perangkat **boot PASS (boot-only)** pada 15 Desember 2026
(`sys.boot_completed=1` 33,80 dtk); uji fungsional lanjutan D4
ditunda/dilonggarkan sampai muncul bug yang terasa (keputusan global
16 Desember 2026).

### Hasil penerapan D4

| ID | Modul & berkas | Perubahan | Commit (`alps-kernel_device_modules`) |
|---|---|---|---|
| D4.1-A | `mtk_iommu.ko` · `mtk_iommu.c` | Rollback mapping parsial sebelum retry `-ENOMEM` | `41653e0` |
| D4.1-B | `system_heap.ko` · `mtk_system_heap.c` | Cocokkan dan set `direction` di cache IOVA | `12b5a88` |
| D4.1-C | `mtk-cmdq-drv-ext.ko` · `cmdq-util.c` | Serialisasi riwayat IRQ per GCE | `8200e52` |
| D4.1-D | `cmdq-sec-drv.ko` · `cmdq-sec-mailbox.c` | Arm packet secure notify sekali | `5bffed5` |
| D4.1-E | `cmdq-sec-drv.ko` · `cmdq-sec-helper.c` | Clear `task_alloc` setelah wait secure | `68793eb` |
| D4.1-F | `cmdq_helper_inf.ko` · `cmdq_helper_inf.c` | Guard `cmdq_group_cb` NULL | `10c7e57` |
| D4.1-J | `mmqos-common.ko` · `mmqos-vcp.c`; `vcp.ko` · `vcp_helper.c` | Return positif VCP tidak dianggap error + normalisasi | `e832287` |
| D4.2-C1 | `scp.ko` · `scp_ipi_table.h` | `.pre_cb` untuk `scp_clr_spm_reg` | `467441d` |
| D4.2-C2 | `scp.ko` · `scp_helper.c` | Login SCPCTL + `mdelay(10)` di `scp_wdt_reset()` | `8fac170` |
| D4.2-C3 | `scp.ko` · `scp_excep.c` | Polling `scp_do_dump()` DO/SKIP + log timeout | `7d39d20` |
| D4.2-C4 | `scp.ko` · `scp_helper.c` | `!system_shutdown` di `is_scp_ready()` | `fed4524` |
| D4.2-C5 | `vcp.ko` · `vcp_irq.c` | Wait/logger wakeup hanya di cabang reset STOP | `b687211` |
| D4.2-C6 | `scp.ko` · `scp_logger.c` | `goto exit` pada `w_pos` di luar rentang | `bb61872` |
| D4.3-APU1 | `apusys.ko` · `mdw_cmd.c` | Early return ENQ; hapus unlock tanpa lock | `a197b35` |
| D4.3-APU2 | `apusys.ko` · `mdw_cmd.c` | `put_ref` di `remove_idr` (leak ref eksekusi) | `c72decb` |
| D4.3-APU3 | `apusys.ko` · midware 3.0/reviser | ID sesi + `hash_ptr` kid; hapus pointer mentah MDW 3.0 | `819739d` |
| D4.3-APU3 | `apusys.ko` · reviser/apu_sysmem | Hapus pointer mentah KVA reviser dan `apu_sysmem` | `457c128` |
| D4.3-APU4 | `apusys.ko` · `mdw_cmd.c` | Nama wait fence memakai `c->wait_fence` | `d236258` |
| D4.3-APU5 | — | **Tidak diterapkan:** `dma_fence_signal()` void di 7.3 | — |
| D4.3-APU6 | `apu_top.ko` · `aputop_drv.c` | Unlock `aputop_func_mtx` pada dua early return | `def1bad` |
| D4.3-APU7 | `apusys.ko` · `reviser_dbg.c` | `argv[MAX_ARG] = {0}` | `f919ff1` |

**Temuan utama:**

- **Prioritas 1 rencana D4.3 tidak aktif di X6871.** DTB dan DTBO stock tidak
  memuat node `mediatek,rv-apummu` maupun `mediatek,apu-apummu-rpmsg`; backend
  memori APU yang aktif adalah Reviser 2.0 (`mediatek, rv-reviser`). Perubahan
  `apummu_mgt.c` tidak di-port; defect yang ditemukan dicatat di
  [D4.3](#d43-apusys) untuk platform yang kelak memakai node apummu.
- **Bukti perilaku stock tersedia dari modul `.ko` stock SP20.** Untuk SCP/VCP,
  perbandingan donor saja tidak cukup; simbol, relokasi, dan disassembly modul
  stock menunjukkan `pre_cb` SCP, `SCPCTL_DEBUG_LOGIN` di `scp_wdt_reset()`,
  `system_shutdown` di `is_scp_ready()`, dan urutan handler WDT VCP.
- **Dua bug aktif di jalur ioctl APUSYS lokal:** `mutex_unlock()` tanpa lock
  pada `MDW_CMD_IOCTL_ENQ` dan refcount `mdw_cmd` bocor pada jalur error `RUN`.
  Alamat pointer kernel juga masih bocor ke userspace lewat `inference_id` dan
  ke log/trace lewat `kid`/`mpriv`.
- **Firmware stock diekstrak dari OTA Google X6871-OP** (paket
  `3f0dddd9bd12dea1e5673b39e2c5938517a0be20`, 9.239.211.151 B; metadata OTA
  `post-build` `Infinix/X6871-OP/.../301550059`, OS `16.3.0.155`). `scp.img`
  1.298.432 B, `vcp.img` 2.113.536 B, `apusys.img` 1.691.648 B, ditambah
  `sspm`/`mcupm`/`gpueb`/`spmfw`/`mvpu_algo`. Hash, isi, dan dampaknya ada di
  [D4.2](#d42-scp-vcp-mmdvfs-mbox-scpsys-dvfsrc-dan-slbc) serta
  [Batas bukti D4](#batas-bukti-d4). Firmware OTA ini adalah biner stock yang
  sama dengan acuan SP20; selisih MD5 `a797f979...` di
  [`SENSORHUB-RE.md`](../6.18/SENSORHUB-RE.md) berasal dari salinan `dd`
  (offset/padding berbeda), bukan firmware berbeda.

### Jalur aktif dan batas bukti

| Subsistem | Bukti aktif di X6871 |
|---|---|
| CMDQ/GCE | `mtk-cmdq-drv-ext.ko`, `cmdq-sec-drv.ko`, `cmdq-platform-mt6895.ko`, `cmdq_helper_inf.ko` aktif; node `/soc/gce@1e980000`, `/soc/gce@1e990000`, `cmdq-config@0` (`gce-core-num=<2>`, `sec-cmdq-enable=<1 1>`). |
| IOMMU | `mtk_iommu.ko`, `iommu_secure.ko`, `iommu_gz.ko`, `iommu_debug.ko`, `mtk_iommu_util.ko`, `iommu_test.ko` (stub) aktif; node disp/mdp/apu0/apu1 dan bank-nya. |
| SMI, MMQOS, heaps, mminfra | `mtk-smi.ko`, `mmqos-common/mt6895/wrapper.ko`, `system_heap.ko`, `mtk_sec_heap.ko`, `mtk_heap_debug.ko`, `mtk-mminfra-*.ko` aktif; node `smi-*`, `interconnect` (`mt6895-mmqos`), heap secure, `mminfra_config@1e800000`. |
| mm-monitor | Modul aktif, tetapi DTB/DTBO stock tidak memuat node `mm-axi-monitor`/`mm-ela`/`mm-cti`; `mm-monitor-platform-mt6895.c` hanya stub. Belum terbukti ada perangkat mm-monitor. |
| SCP, VCP, SoC | `scp.ko`, `vcp.ko`, `vcp_status.ko`, `mtk-mmdvfs(-v3).ko`, `mtk-mbox*.ko`, `mtk-scpsys*.ko`, `mtk-dvfsrc*.ko`, `mtk_slbc*.ko` aktif. SCP memakai `scp/rv`, VCP memakai `vcp/rv` (bukan `rv_v2`). |
| APUSYS | `apusys.ko` (MDW 3.0, `mdw_plat_v2`), `apu_top.ko`, `mtk_apu_power_throttling.ko` aktif. Node stock: `apusys_rv`, `apu_mdw_rpmsg` (`v2`), `apu_top_3`, `apusys_reviser`; `apu-power-throttling` tidak ada node. |

### D4.1 CMDQ/GCE, IOMMU, SMI, MMQOS, DMA-BUF Heaps, mminfra, mm-monitor

Kandidat yang diterima dan diterapkan (7; A–F, J):

| Berkas / modul | Bukti terverifikasi | Keputusan |
|---|---|---|
| `mtk_iommu.ko` · `mtk_iommu.c` | `mtk_iommu_map()` mengulang `map_pages()` saat `-ENOMEM` tanpa membersihkan `*mapped`; retry dapat menemukan mapping parsial. Donor memanggil `iommu_unmap()` atas `*mapped` sebelum retry. Objek dan simbol `mtk_iommu_map` aktif; DTB memuat 4 node IOMMU dan bank-nya. | **Terima.** Rollback hanya atas halaman yang sudah ter-map; belum diuji injeksi `-ENOMEM`. |
| `system_heap.ko` · `mtk_system_heap.c` | `get_iova_cache()` hanya mencocokkan `tab_id` + `coherent`; field `direction` sudah ada di `struct iova_cache_data` (D1 `250eec0`) tetapi tidak dicocokkan/disetel di `system_heap`. D1 hanya memperbaiki `mtk_sec_heap_main.c`. Heap `mtk_mm` dibuat tanpa syarat dan `mtk_mm_heap_map_dma_buf` aktif. | **Terima** (sibling D1). Teruskan `dir` ke `get_iova_cache()` dan set `cache_data->direction`. |
| `mtk-cmdq-drv-ext.ko` · `cmdq-util.c` | `cmdq_thrd_irq_history_record()` menulis riwayat tanpa lock; pemanggil ada di IRQ handler, timeout work, remove task, dan check complete. Donor menambah spinlock per GCE. | **Terima.** Serialisasi pencatatan riwayat IRQ thread. |
| `cmdq-sec-drv.ko` · `cmdq-sec-mailbox.c` | `cmdq_sec_irq_notify_start()` menempatkan `cmdq_pkt_wfe()`/`finalize_loop()`/`clear_event()` di luar `if (!clt_pkt)` (regresi lokal). Setiap start ulang setelah `notify_run=false` menambah 3 instruksi ke packet loop; ekornya tidak terjangkau. | **Terima.** Pindahkan ketiganya ke blok inisialisasi sekali. |
| `cmdq-sec-drv.ko` · `cmdq-sec-helper.c` | `cmdq_sec_pkt_wait_complete()` tidak membersihkan `pkt->task_alloc` setelah wait. Setelah error submit secure (`rec_irq==0`), `cmdq_pkt_is_exec()` menganggap packet masih berjalan sehingga destroy mencetak "invalid destroy" dan `dump_stack()`. | **Terima** `pkt->task_alloc = false`. |
| `cmdq_helper_inf.ko` · `mdp/cmdq_helper_inf.c` | `cmdqCoreRegisterCB()` langsung memakai `cmdq_group_cb[engGroup]` tanpa cek NULL; alokasi di `cmdq_core_initialize()` tidak dicek. | **Terima** guard NULL. |
| `mmqos-common.ko` · `mmqos-vcp.c`; akar `vcp/rv/vcp_helper.c` | `mtk_mmqos_enable_vcp()` menganggap return positif `vcp_register_feature_ex()` sebagai error. Di `vcp/rv/vcp_enable_pm_clk()`, `pm_runtime_get_sync()` dapat mengembalikan 1 bila VCP device `RPM_ACTIVE`; `vcp-ao-feature` tidak ada di DTB stock. Donor memakai `< 0`. `mmqos-mmup.c` dan konsumen `vcodec`/`mmdvfs-v3` memakai pola `if (ret)` serupa. | **Terapkan (`e832287`).** `if (ret < 0)`, `while (... < 0)`, normalisasi return; root fix `vcp_enable_pm_clk()` ikut diterapkan sehingga semua konsumen aman. |

**Ditahan:**

| Berkas / modul | Bukti terverifikasi | Keputusan |
|---|---|---|
| `mtk_iommu.ko` · `mtk_iommu_isr()` | Donor menambah `mtk_iommu_power_get()`/`put()` di seluruh jalur ISR; lokal membaca register tanpa cek power. | **Tahan** sampai ada bukti IRQ/fault saat IOMMU power off (suspend/resume). |
| `mtk_iommu.ko` · `mtk_iommu_attach_device()` | `tab_id` dari DT mengindeks `init_mutexs[]` tanpa cek `PGTBALE_NUM`; 338 entri `iommus` DTB stock hanya memakai tab 0/1 dan DTBO tidak memuat tab 3. | **Tahan** (hardening). |
| `mtk_sec_heap.ko` · `mtk_tmem_interop.c` `page_alloc_v2()` | UAF lokal: `kfree(buffer->ssheap)` lalu memakai `buffer->ssheap->pmm_msg_list`; hanya jika `tmem_api_ver()==2` (`page-based-v2-enabled` tidak ada di DTB/DTBO stock). | **Tahan**; perbaiki bila fitur v2 diaktifkan. |

**Ditolak/dipertahankan lokal:** hunk `wait_for_completion_interruptible()` +
`continue` di `cmdq-sec-helper.c` ditolak karena sinyal tertunda membuat loop
menyibukkan CPU; wait lokal dipertahankan. Bounds `subsys_id` SMI tidak aktif
di DTB stock (`pd-id` tidak ada); `mtk-smi-dbg` hanya debugfs root; refcount
`mtk_smi_larb_clamp_and_lock()` hanya jalur timeout dump imgsys. `sync_lock`/
`need_align` donor dan argumen SMC `in4` vs konstanta TF-A mengikuti model
TF-A berbeda; pertahankan fix lokal `mtk_iommu_hypmmu_tab_id` untuk tabel
bersama MT6895. SMMUv3, `iommu_engine`, `iommu_test` (stub), `mtk_heap_refill`
(tidak dimuat), fitur mm-monitor/mmqos-wrapper/mminfra, serta
`mmqos_vcp_ready_done`/HRT debug di-skip karena tidak aktif atau fitur donor;
node mm-monitor perlu verifikasi bila overlay berubah.

### D4.2 SCP, VCP, MMDVFS, MBOX, SCPSYS, DVFSRC, dan SLBC

Kandidat yang diterima dan diterapkan (6; C1–C6):

| Berkas / modul | Bukti terverifikasi | Keputusan |
|---|---|---|
| `scp.ko` · `scp/rv/scp_ipi_table.h` | `scp_mboxdev` lokal memakai `.post_cb = scp_clr_spm_reg`; donor `.pre_cb`. Stock `scp.ko` SP20 menaruh `scp_clr_spm_reg` di `scp_mboxdev+0x60` (`pre_cb`), lokal di `+0x68`; `mtk_mbox_isr()` stock membaca `pre_cb`. `post_cb` menghapus bit SPM baru saat handler IPI masih berjalan (risiko lost SCP wake/IPI). | **Terima** `.pre_cb`; uji SensorHub/touch/OIS/Elliptic. |
| `scp.ko` · `scp/rv/scp_helper.c` `scp_wdt_reset()` | Lokal tidak mengirim login; donor dan stock mengirim `SCPCTL_DEBUG_LOGIN` lewat IPI 18 (`0x05515521_00000002`) + `mdelay(10)`. Login lokal hanya ada di `wdt_reset_store()` yang tidak dikompilasi (`CONFIG_MTK_TINYSYS_SCP_DEBUG_SUPPORT=n`); jalur aktif dari SensorHub `ready.c`. Firmware `scp.img` memuat handler SCPCTL (`scp_scpctl.c`, `IPI_IN_SCPCTL_1`, `magic_num`). | **Terima** di awal `scp_wdt_reset()`; pertahankan unlock lokal. |
| `scp.ko` · `scp/rv/scp_excep.c` | Lokal memanggil `scp_do_dump(DO_DUMP)`/`(SKIP_DUMP)` sekali dan mengabaikan status; donor/stock polling `POLLING_RETRY` (400) dan mencatat "Force reset time out". | **Terima**; uji exception/WDT SCP. |
| `scp.ko` · `scp/rv/scp_helper.c` `is_scp_ready()` | Lokal hanya `scp_ready[id]`; donor/stock memeriksa `!system_shutdown`; lokal sudah menyetel `system_shutdown` di `scp_device_shutdown()`. Firmware `scp.img` memuat jalur `AP Shutdown`. | **Terima**; uji shutdown/reboot dan audio/ultra/conn. |
| `vcp.ko` · `vcp/rv/vcp_irq.c` | Handler WDT VCP lokal memanggil `wait_vcp_ready_to_reboot()` + logger wakeup sebelum cek `vcp_set_reset_status() == RESET_STATUS_STOP`; donor/stock hanya di cabang STOP. Tanpa cek, `udelay` hingga `VCP_AWAKE_TIMEOUT` dapat terjadi di softirq saat reset berjalan. | **Terima**; uji WDT/VDEC/VENC. |
| `scp.ko` · `scp/rv/scp_logger.c` | Pada `w_pos >= DRAM_BUF_LEN`, lokal `return` setelah `mutex_lock(&scp_logger_mutex)`/`scp_awake_lock()`; donor `goto exit`. | **Terima** (defensif). |

**Ditahan/ditolak:**

- **MMDVFS V3** (`mtk-mmdvfs-v3.c`): sign return `mtk_mmdvfs_enable_vcp()`,
  return notifier `MMDVFS_INIT`, `dpc_fp[]`, dan bounds `pwr_idx` tidak aktif di
  X6871 karena `/mmdvfs` diikat `mtk-mmdvfs.ko` legacy; tidak ada node
  `mtk-mmdvfs-v3`/`mux`/`user`, properti `debug-version`/`use-v3-pwr`/
  `mmdvfs-free-run` tidak ada, dan `mmdvfs_free_run=false`. Catat untuk aktivasi
  MMDVFS V3 kemudian; `BUG_ON` donor ditolak.
- **VCP** `vcp_support` global ditimpa probe `vcp-iommu-*`: hygiene, belum
  terbukti berdampak; `vcp_excep` dump debug: stock debug-off.
- **DVFSRC** `dram_type` bounds: hardening, stock 6.12 juga tanpa cek dan
  `dram_type=0`; MET `PMQOS_DPC`: telemetry, bukan jalur kontrol X6871.
- **SCPSYS hypervisor/SMC**, **MBOX SCP probe threaded**, **SLBC API/offset
  dinamis**, **VOW layout**, **IPI 56/57/count 59**, **memori ID baru**, serta
  **SAP/audio-mbox/SAP node**: fitur donor, tidak ada node stock, atau
  dipertahankan lokal sesuai bukti stock.
- **`audio_mbox`** error path dan **`scp_dvfs`** fitur donor: tidak aktif atau
  fitur SoC donor.

**Firmware OTA dan kompatibilitas SP20.** Firmware diekstrak dari OTA Google
X6871-OP `3f0dddd9bd12dea1e5673b39e2c5938517a0be20` (9.239.211.151 B; SHA-256
`5da3b69570f77fffb845284b3cda2e46cb042682384a50cfb6e79dbae8470475`; metadata
OTA `post-build` `Infinix/X6871-OP/Infinix-X6871:16/BP2A.250605.031.A3/301550059`,
OS `16.3.0.155`; properti `vendor`/`system` hasil ekstrak melaporkan
`transsion/tssi/tssi:16/BP2A.250605.031.A3/301550100`). Driver SCP/VCP tidak
memanggil `request_firmware()`; komunikasi memakai IPI/shared-memory/SMC.

| Berkas | Ukuran (B) | SHA-256 | Isi/versi |
|---|---:|---|---|
| `scp.img` | 1.298.432 | `a9079635673f896baa6f994203e428f152d7d08085b05a35514cc616d59166d1` | `tinysys-scp-RV55_A` (main 0x13b600), cert1/cert2, FreeRTOS `v10.1.0.1`; sensor stack, SCPCTL, WDT, `AP Shutdown` |
| `vcp.img` | 2.113.536 | `4865d5c5a798c7b79c4e17c8e6e47d2aa2d85004d91745f6dbd64594c98ae278` | `tinysys-vcp-RV55_A` (0x26fa0) + `tinysys-vcp-RV55_A_dram` (0x1da98c), cert; FreeRTOS; VDEC/VENC, SMI, MMQOS, MMDVFS/VDVFS |
| `apusys.img` | 1.691.648 | `c7b580ee6c386a522a666028ddbf6469af52fd4dfb98e335e93e5b6db37bc764` | `tinysys-apusys-RV33_A`; MDLA v3, EDMA, MVPN/MVPU, APUMMU, Reviser, MDW 2.0; `FW_VER/mt6895/20260223113737/...` |
| `sspm`, `mcupm`, `gpueb`, `spmfw`, `mvpu_algo` | — | lihat bukti OTA | Firmware SoC/APU pendukung; bukan DSB MMDVFS |

Bukti fitur di biner: `scp.img` memuat sensor stack (`stk3bfx`, `lsm6dsv`,
`dw9828`, `mmc5603`, `af6133e`, `elliptic_fusion`,
`anti_touch_ultrasound`, `head_posture`, `pickup`, `vehicle`), handler SCPCTL
(`drivers/common/scpctl/scp_scpctl.c`, `IPI_IN_SCPCTL_1`, `magic_num`), `AP
Shutdown`, dan WDT; `vcp.img` memuat video/SMI/MMQOS/MMDVFS (VDEC/VENC,
VDVFS) dengan commit VCP `39eb97fa...`/`ee1bc787...`/`51a1dccb...`/`7a546b89...`;
`apusys.img` memuat MDLA v3, EDMA, MVPN/MVPU, APUMMU, Reviser, dan MDW 2.0.
Tidak ada image MMDVFS/DSB terpisah; `apusys.img` tetap memuat APUMMU internal,
tetapi host hanya mengikat `apusys_reviser`.

Modul stock dari OTA dibandingkan dengan modul stock GitLab `4a74bdd85d3f`:
`scp.ko`, `vcp.ko`, `mtk-scpsys*`, `mtk-mbox*`, `mmdvfs*`, `slbc*`,
`apusys.ko`, dan modul D4 lain yang tersedia di kedua sisi identik; modul
seperti `mtk_iommu.ko`, `mmqos-common.ko`, `system_heap.ko`,
`cmdq-sec-drv.ko`, dan `apu_top.ko` juga tersedia di OTA dengan hash
masing-masing. DTB/DTBO OTA juga mengonfirmasi tidak adanya node
`rv-apummu`, `apu-power-throttling`, `mm-axi-monitor`/`mm-ela`/`mm-cti`,
`page-based-v2-enabled`, `mtk-mmdvfs-v3`/`mux`/`user`, `vcp-ao-feature`,
`aiste`, `sap`, maupun `scp-audio-mbox`; node `mmdvfs` tetap legacy dan tabel
IPI SCP memuat kanal 0x38/0x39 (56/57) serta kanal 0x12 (18). `scp.img` OTA
ini (MD5 partisi langsung `99cdfa09...`; dipadding nol 6 MiB `bae3237b...`)
adalah biner stock yang sama dengan acuan SP20. MD5 `a797f979...` di
[`SENSORHUB-RE.md`](../6.18/SENSORHUB-RE.md) dihitung dari salinan `dd`
dengan offset/padding berbeda, bukan firmware berbeda; struktur, nama image,
dan fitur utama tetap sama.

Bukti protokol host tetap berlaku: stock `scp.ko` mendaftarkan 59 channel IPI;
DTB `scp@1c700000` memakai channel 56/57; tabel memori SCP V1 (ID 0..5,
7..12) dan VCP 8 entri 2-field cocok dengan parser lokal; `mtk-scp-vow.ko`
stock memakai ID memori 5 (`VOW_BARGEIN_MEM_ID`); `slbc_ipi.ko` stock memakai
offset SRAM tetap seperti lokal; `scp.ko` stock mengimpor `mtk_mbox_probe`
generik.

### D4.3 APUSYS

Kandidat yang diterima (7; 6 diterapkan, APU-5 gugur karena API 7.3):

| Berkas / modul | Bukti terverifikasi | Keputusan |
|---|---|---|
| `apusys.ko` · `midware/3.0/mdw_cmd.c` `MDW_CMD_IOCTL_ENQ` | Jalur ENQ membuat command lalu mencapai `mutex_unlock(&c->mtx)` tanpa pernah `mutex_lock()` (hanya blok RUN/RUN_STALE yang mengunci). Donor melakukan early return ENQ sebelum blok RUN. Aktif lewat `/dev/apusys`. | **Terima P1.** Tambahkan early return ENQ yang mengisi `args->out.exec` (`fence`, `id`, `ext_id`) lalu `goto out`. |
| `apusys.ko` · `midware/3.0/mdw_cmd.c` jalur error `RUN` | Setelah `c->get_ref(c)`, kegagalan fd/fence/sync_file/`run_cmd` menuju `remove_idr` lalu `mdw_cmd_delete()` yang hanya `put_ref` sekali; ref eksekusi tidak dilepas sehingga `mdw_cmd`/`mdw_fpriv` bocor. | **Terima P1.** Tambahkan `c->put_ref(c)` di `remove_idr` setelah `up(&c->exec_sem)`; `idr_alloc` gagal tetap langsung `delete_cmd`. |
| `apusys.ko` · `mdw_cmd.c`, `mdw_drv.c`, `mdw_plat_v2.c`, `mdw_fence.c` | `c->kid = (uint64_t)c`; `MDW_CMD_GEN_INFID((uint64_t)mpriv, ...)` mengisi `inference_id` yang dapat dibaca userspace; `rmc->session_id/cmd_id` ke firmware; log/trace `%llx` pointer mentah. Donor memakai `hash_ptr(c, 64)`, `mpriv->id`, `%pK`. Firmware `apusys.img` memperlakukan `session_id`/`cmd_id` sebagai ID opaque (`session(0x%08x%08x)`, `cmd_id`). | **Terima P2 bertahap.** Minimal hash kid + ID sesi untuk `inference_id`/trace/log; parity penuh mengubah nilai opaque ke firmware/HAL sehingga wajib uji SP20. |
| `apusys.ko` · `mdw_cmd.c` wait fence log | `get_driver_name(f)`/`get_timeline_name(f)` memakai `f = &c->fence->base_fence`, padahal fence yang ditunggu `c->wait_fence`; donor juga masih salah. | **Terima P3** (debug). Ganti argumen ke `c->wait_fence`. |
| `apusys.ko` · `mdw_cmd.c` `dma_fence_signal` | Return tidak dicek; donor 6.18 menambah warning + nama fence. Di Linux 7.3 `dma_fence_signal()` dideklarasikan `void` (`include/linux/dma-fence.h`), sehingga nilai return tidak ada untuk diperiksa. | **Gugur (false positive untuk 7.3).** Tidak ada patch; catat sebagai perbedaan API donor. |
| `apu_top.ko` · `power/3.0/aputop_drv.c` | `aputop_func_mtx` tidak di-unlock pada `return -ENODEV`/`-EINVAL`; donor memperbaiki. Pemicu module param 0644 (root). | **Terima P3**. |
| `apusys.ko` · `reviser/2.0/common/reviser_dbg.c` | `argv[MAX_ARG]` tanpa inisialisasi; token <5 tetap dikirim ke remote. | **Terima P3** (`= {0}`). |

**Tidak di-port — APUMMU.** `apummu_mgt.c` (prioritas 1 rencana) tidak
di-probe pada X6871: `apummu_device.c` hanya match `mediatek,rv-apummu*`, tidak
ada node tersebut di DTB/DTBO stock, dan Reviser 2.0 sudah memiliki
`apu_mem_ops`. Firmware `apusys.img` memuat kode APUMMU internal untuk
MDLA/MVPU, tetapi host tetap hanya mengikat `apusys_reviser` sehingga perubahan
`apummu_mgt.c` tidak dieksekusi. Defect yang ditemukan bila kelak aktif:
`session_table_alloc()`
memasukkan entri list sebelum `DRAM_and_SLB_alloc()` berhasil (entri menggantung
bila gagal); `partial_DRAM_FB_alloc_and_add_pool()` melepas `gtable_lock`
sebelum membaca `alloc_subcmd_refcnt`; `enable_slc()` tanpa `gtable_lock`;
`ammu_session_table_add_SLB()` tanpa `slb_mtx`; `check_SLB()` membaca
`stable_info` tanpa `stable_lock`; fallback `ammu_SSID_alloc()` memakai ulang
SSID saat bitmap penuh. Jangan menyalin perubahan itu ke X6871 saat ini.

**Tidak aktif/di-skip:** `mtk_apu_power_throttling.ko` (tidak ada node
`mediatek,apu-power-throttling`; callback tidak terdaftar), `mdw_ch.c` (heap
overflow hanya dipakai `mdw_plat_v6`; X6871 memakai `v2`),
`mdla_cmd_proc_v2_0.c`/`v1_x.c` (X6871 memakai `mdla-rv`), `aiste` (tidak ada
node), fitur donor `ENQ_APU`/`ABORT`/`io_table_dva`/CDD/`mdw_plat_v6/v7`.
Pertahankan perbaikan lokal yang lebih aman (`hds_dev` unlock sebelum power-off,
`hw_logger` tanpa `kfree` di `seq_next`, `apu_rproc` power-off saat boot gagal,
`apu_sysmem` mutex, `reviser_drv` `%p` hashed, `mdw_dplcy` lock lebih ketat).

### Hasil boot perangkat D4 (boot-only)

- **Identitas:** kernel `7.3.2-android18-0-g3006a2e4ab01-dirty-4k`, Build ID
  `c5e6b185eebb5b849a9d45afd42e121f3b746b4d` (cocok dengan `single-d4`).
  `sys.boot_completed=1` mulai diproses 33,80 dtk; `KernelSU:
  on_boot_completed!` 34,01 dtk; launcher top activity 26,90 dtk; `bootanim`
  dihentikan 33,39 dtk.
- **Tidak ditemukan:** panic, Oops, BUG, hung task, `invalid destroy`,
  `Force reset time out`, IPI timeout, IOMMU fault, atau `already mapped`.
- **Bukti D4:** SCP mendaftarkan 59 IPI, `[SCP] recovery success`, logger
  notify; VCP probe dan `vdec`/`venc` buka-tutup codec sekitar 39 dtk dengan
  `vcp_enable_pm_clk`/`vcp_disable_pm_clk` tanpa error; APUSYS
  `apu_top`/`reviser`/`mdw_init` probe normal. `[cmdq][err]
  no gce-event-names` (94×), `channel request fail` (2×), dan `hw trace
  client is null` (2×) identik dengan log D3.
- **WARNING baru vs log D3:** `mtk-scpsys`/clk/regulator saat probe kamera
  (`cam_ya_larbx already disabled`, `unbalanced disables for 6_vbuck3`,
  `Failed to power off domain cam_main(-5 1)`) dan `sbe_kthread` gagal alokasi
  order-5 pada 42,07 dtk. Stack keduanya bukan dari file D4; pelacakan di
  [`TRACKER.md`](TRACKER-HISTORY.md#312-warning-boot-d4-mtk-scpsysclkregulator-dan-alokasi-sbe).
  WARNING trace event `mtu3`/`irq/manage` dari log D3 sudah hilang.
- **Batas log:** log mencakup 3,21–50,26 dtk; `log_buf_len=2m` memotong awal
  boot (±3,2 dtk pertama). Tercatat 138 baris load modul yang terlihat (bukan
  seluruh 502); tidak ada kegagalan load modul D4. Log masih memuat pointer
  pre-existing dari `hw_logger_buf_alloc()` dan `apu_config_setup()` (sama
  dengan log D3).

### Rencana uji perangkat D4 (boot-only PASS; fungsional dilonggarkan)

1. CMDQ/IOMMU/heap: stress secure CMDQ (DRM/kamera/video) dengan sesi berulang
   dan error submit; picu `-ENOMEM`/fault mapping multimedia; map buffer
   `mtk_mm` dua arah dari device berbeda.
2. SCP/VCP: streaming SensorHub/touch/OIS/Elliptic, reset SCP/SensorHub rescue,
   WDT/exception SCP dan VCP, shutdown/reboot, VDEC/VENC, serta cek log
   `ipi timeout`/`Force reset time out`.
3. APUSYS: ioctl ENQ/RUN/RUN_STALE via HAL NPU/MDLA, kegagalan `run_cmd`/fd
   habis, cek `dmesg`/trace tidak memuat pointer mentah, `apu_top` module param
   dan `remoteop` debugfs Reviser.
4. Ulangi [build independen bersih M5.6](https://github.com/ramabondanp/x6871-kernel-manifest/blob/41ac67f7291de2203c12f41cac054fef650607a4/docs/7.3/BUILD.md#build-independen-m56) setelah
   seri D4 selesai; ABI resmi tetap **NOT RUN**. Seluruh butir di atas menjadi
   checklist regresi yang dilonggarkan/ditunda sampai muncul bug yang terasa
   (boot-only sudah PASS; keputusan global 16 Desember 2026); hasil
   build/audit/boot D4 ada di [`STATUS.md`](BUILD-HISTORY.md).

### Batas bukti D4

Semua temuan D4 berasal dari analisa statis (source, objek build,
`modules.json`, DTB/DTBO stock, simbol/disassembly modul stock, dan firmware
OTA yang diekstrak). Implementasi 19 kandidat (20 commit) sudah melewati
checkpatch commit message, build `full` 7.3.2, Single Boot standar + KernelSU,
audit statis (`3/3` private struct, `97` KCFI `0` mismatch, `72/72` unit test),
dan **8/8 ABI lokal**; dump STG identik dengan D3.1 sehingga tidak ada
perubahan ABI. Boot perangkat D4 **PASS (boot-only)**; uji fungsional lanjutan
(stress secure CMDQ/IOMMU/heap, rescue/WDT SCP/VCP, ENQ/RUN NPU/MDLA,
error `run_cmd`, pointer log MDW/reviser) **ditunda/dilonggarkan sampai muncul
bug yang terasa** (keputusan global 16 Desember 2026), sehingga dampak
runtime dan kecocokan perilaku dengan firmware stock SP20 belum terbukti
penuh. APU-5
(pemeriksaan return `dma_fence_signal()`) gugur karena API 7.3 `void`. Nilai
magic host `0x05515521` tidak ditemukan sebagai literal di `scp.img`; handler
SCPCTL dan validasi `magic_num` ada, tetapi kecocokan perilaku login tetap
perlu uji perangkat. Selisih MD5 `a797f979...` di
[`SENSORHUB-RE.md`](../6.18/SENSORHUB-RE.md) berasal dari salinan `dd`
(offset/padding berbeda), bukan firmware berbeda; tidak ada image MMDVFS/DSB
terpisah di OTA (`mcf_ota.img` adalah berkas OTA modem MCF, bukan MMDVFS).
Cakupan tinjauan belum menyeluruh untuk `mmqos-mtk.c` (diff besar),
`mminfra`/`mm_monitor`, sebagian MDLA/MVPU/VPU/EDMA/MNOC, dan
`mdw_ch`/`mdla_v2_0` yang tidak aktif. Sisa jalur nonaktif/`%pK` di
`mdw_cb_appendix.c`, HDS, `mdw_plat_v6`, dan `apu_sysmem_aram.c` (log debug
default nonaktif) tidak diubah; `mdw_plat_v2.c` masih menyimpan `rvid`
internal yang tidak dicetak ke log/trace. `mdw_cb_appendix.c` hanya dipanggil
dari jalur v6/APUMMU/HDS yang tidak aktif di X6871. Log boot D4 juga masih
memuat pointer pre-existing dari `hw_logger_buf_alloc()` dan
`apu_config_setup()` (identik dengan log D3); keduanya di luar patch APU-3.

## D5 Daya, thermal, GPU GED/GPUEB, FPSGO/SBE, dan CPUFreq

**Selesai di modul 16 Desember 2026: 13 commit atomik
`1d88d52`..`b872f53` (device, branch `x6871-android18-7.3`).** Analisa
15 Desember 2026 membandingkan source lokal 7.3.2 (device `457c128f62e9`,
vendor `edd0f40f9536`, pin `3006a2e4ab01`) terhadap donor Samsung MT6835
6.18.21 (`aef3e66c196f`) dan modul stock SP20 (`4a74bdd85d3f`), diverifikasi
dengan daftar 502 modul, objek build, DTB/DTBO stock, serta simbol dan
disassembly modul stock. Seluruh kandidat yang diterima menjadi satu commit
atomik per topik dan lulus build `full` `7.3.5` LTS, audit statis, serta
**8/8 ABI lokal**; boot perangkat D5 PASS (boot-only, varian KernelSU, bukti
dmesg), sedangkan uji fungsional D5 dilonggarkan/ditunda sampai muncul bug
yang terasa (keputusan global 16 Desember 2026).

**Temuan utama:**

- **Alokasi order-5 SBE adalah regresi lokal yang sudah terbukti di
  perangkat.** `__sbe_receive_frame_end()` memakai
  `kcalloc(FPSGO_MAX_RENDER_INFO_SIZE, sizeof(struct render_frame_info), GFP_KERNEL)`
  (`sbe/src/sbe_main.c:227`): `30 × 4.128 B = 123.840 B` (order 5). Boot D4
  mencatat `sbe_kthread: page allocation failure: order:5` dengan stack
  `sbe_receive_frame_end`. Donor dan modul stock `mtk_sbe.ko` memakai
  `vzalloc`/`vfree`; kandidat **D5.3-1** (P1).
- **Perubahan workqueue FPSGO donor ditolak.** Lokal memakai
  `create_singlethread_workqueue()` (ordered, serialisasi global; stock
  memakai flag ordered/unbound yang sama). Donor mengganti ke
  `alloc_workqueue(..., WQ_HIGHPRI | WQ_MEM_RECLAIM, 1)` tanpa `WQ_UNBOUND`;
  `max_active = 1` hanya membatasi per-CPU, sehingga urutan kerja lintas CPU
  tidak lagi dijamin.
- **`gpueb_timesync_update()` tidak aktif di X6871.** Pemanggilnya hanya GHPM
  (`ghpm_swwa`, `ghpm_mt6991`, `ghpm_mt6993`), `ghpm-support = 0`, dan modul
  GHPM tidak dimuat. Perubahan locking dan tipe return `gpueb_timesync_init()`
  donor tidak berdampak; keduanya di-skip dan dipisahkan bila GHPM kelak
  diaktifkan.
- **Wrapper proprietary `fpsgo.ko`/`game.ko` tetap known limitation.** Stock
  memuatnya setelah core open-source; lokal tidak punya source atau binary
  yang kompatibel 7.3. Tanpa wrapper, XGF runtime, `powerRL`, touch latency,
  FSTB target-fps V2, event buffer wakeup, engine cooler, dan LC frequency
  Game nonaktif atau fallback. Perintah stock-only `mtk_perf_ioctl`
  `0x40206701` dan API `fpsgo_get_perf_data` juga belum ada di lokal; perlu
  verifikasi userspace stock.
- **Pesan error boot sebagian besar adalah fallback stock yang diharapkan**
  (node/properti opsional tidak ada di DTB/DTBO stock), bukan regresi D5.
  Pengecualian yang terkonfirmasi adalah alokasi order-5 SBE. Aksi init stock
  `insmod /vendor/lib/modules/fpsgo.ko` juga gagal, tetapi itu bukan jalur
  pemuatan modul single-boot: `mtk_fpsgo_v8` dimuat dari ramdisk dan membuat
  `/sys/kernel/fpsgo`; kegagalan tersebut hanya menunjukkan wrapper proprietary
  tidak tersedia di build single-boot.

### Jalur aktif dan bukti

| Subsistem | Bukti aktif di X6871 |
|---|---|
| Thermal/power | `thermal_interface.ko`, `soc_temp_lvts.ko`, `pmic_temp.ko`, `thermal_trace.ko`, `board_temp.ko`, `pmic_lbat_service.ko`, `mtk_battery_oc_throttling.ko`, `mtk_low_battery_throttling.ko`, `mtk_cpu_power_throttling.ko`, `mtk_md_power_throttling.ko`, `mtk_gpu_power_throttling.ko`, `mtk_bp_thl.ko`, `mtk_dynamic_loading_throttling.ko`, `mtk_pbm.ko` aktif. Node stock: `lvts@10315000`, `thermal-zones`, `mt6363_temp`, `mt6368_temp`, `thermal-ntc1..3`, `low-battery-throttling`, `cpu_power_throttling`, `gpu-power-throttling`, `md_power_throttling`, `pbm`. `peak-power-budget@117780` berstatus `disabled`; `mtk_apu_power_throttling` tanpa node; `pmic_lvsys_notify` tanpa child node; legacy thermal tidak dibangun. |
| GPU | `ged.ko`, `mtk_gpueb.ko`, `mtk_gpufreq_wrapper.ko`, `mtk_gpufreq_mt6895.ko`, `mtk_gpu_hal.ko`, `mtk_gpu_qos.ko`, `mtk_gpu_power_throttling.ko` aktif. Node stock: `mali@13000000`, `ged`, `gpufreq`, `gpufreq_wrapper`, `gpueb@13c00000` (`ghpm-support = 0`, `gpueb-logger-support = 0`), `gpu_fdvfs` (`fdvfs-policy-support = 0`). `gpu_dcs`, `gpu_async_ratio`, `gpu_reduce_mips`, `gpu_qos`, `gpu_slc`, `gpu_memsys` tidak ada; modul GHPM tidak dimuat. |
| FPSGO/SBE/Game | `mtk_fpsgo_v8.ko`, `mtk_sbe.ko`, `mtk_sbe_ioctl.ko`, `mtk_game.ko`, `mtk_perf_ioctl.ko`, `mtk_perf_common.ko`, `perf_common_v.ko`, `cpufreq_sugov_ext.ko` dimuat lewat batch single-boot; `mtk_fpsgo_v8` membuat `/sys/kernel/fpsgo` (`fpsgo_sysfs.c`). Node DT `fpsgo` (`sbe-resceue-enable = 1`). `mtk_perf_ioctl_magt.ko` ter-build tetapi tidak dimuat; `fpsgo.ko`/`game.ko` proprietary tidak ada di build lokal. |
| CPUFreq/DVFS | `mediatek-cpufreq-hw.ko` (vendor_boot), `mcupm.ko`, `cpudvfs.ko`, `ccidvfs.ko`, `cpuqos_v3.ko`, `scheduler.ko`, `cpufreq_sugov_ext.ko` aktif. DT: 3 performance domain untuk CPU 0–3/4–6/7, `cpuhvfs`, `eas-info`, `mcupm`, `fhctl`; tidak ada `dpt-info`, `pf-ctrl`, OPP CPU `operating-points-v2`, `reserve-memory-mcupm_share`, `fdvfs-unit`, atau `cpuqos-v3`. |
| ADSP | Ketiga node `adsp`/`adsp-v2`/`mtk-vow` berstatus `disabled` di DTB stock ([`DEVICES.md`](../../hardware/DEVICES.md#perangkat-penting)); dilewati. |

### D5.1 Thermal dan power throttling

Kandidat yang diterima (3):

| ID / berkas | Bukti terverifikasi | Keputusan |
|---|---|---|
| D5.1-1 `thermal_interface.c` | `get_dram_data_rate()` (`:1890-1900`) memakai `mtk_dramc_get_data_rate()` (MB/s); stock `thermal_interface.ko` mengimpor `mtk_dvfsrc_query_opp_info` (bukan `mtk_dramc_get_data_rate`) dan disassembly-nya memanggil id 7 (`MTK_DVFSRC_CURR_DRAM_KHZ`) lalu `/1000`; donor identik stock. Node `therm_intf` aktif. | **Terima P2.** Samakan sumber/satuan; tidak mengubah batas daya. |
| D5.1-2 `pmic_temp.c` | `mt6363_get_cali_data()`/`mt6368_get_cali_data()` (`:280/287`, `:390/397`) memakai `devm_nvmem_cell_get()` lalu `nvmem_cell_put()`; devres release memanggil put lagi (`common/drivers/nvmem/core.c`). Stock/donor memakai `nvmem_cell_get()`. `mt6363_temp`/`mt6368_temp` aktif. | **Terima P2.** Ganti ke `nvmem_cell_get()`; pertahankan `nvmem_cell_put()`. |
| D5.1-3 `mtk_battery_oc_throttling.c` | Cabang fallback `oc-thd-h/l` (`:644-646`) memakai `oc_thd` tanpa cek NULL. DT stock hanya punya `oc-thd-h/l` dan boot D4 membuktikan cabang ini aktif. Donor menambah cek; stock juga belum. | **Terima P3** (defensif OOM; threshold/batas daya tidak berubah). |

**Ditahan/ditolak:** urutan mutex `pmic_lbat_service` (stock sama; belum
terbukti NULL-deref); `table_idx > max_tb_num` di
`mtk_low_battery_throttling.c:997` (donor `>=`) tidak aktif karena
`switch_pt = false` di X6871; gap `board_temp` Transsion (`TOO_HOT` uevent,
`tran_hbm`) nyata tetapi perlu spesifikasi userspace; `exec_thl_enable_pct`
dan ekspor stock `get_cpu_cooler_dbg`/`get_cpu_temp_info`/
`set_ttj_for_fixed_power` tidak punya konsumen aktif. Fitur donor e1/es,
`fab_info`, `soft-disable`, `bootup-*`, `cmep/swpt`, `preuv`,
`mtk_peak_power_budget` (node `disabled`),
`mtk_apu_power_throttling` (tanpa node), `pmic_lvsys_notify` (tanpa child),
`thermal-generic-adc` (tanpa node), dan legacy thermal
(`CONFIG_MTK_LEGACY_THERMAL` off) di-skip. LVTS donor menambah
`MT6895_TS6_1`/tiga sensor AP_CTRL1 dan memindahkan init keluar kernel;
ditolak karena peta stock 25 sensor dan `lvts_init` kernel.
`mt6366_get_cali_data()` masih memakai `devm_nvmem_cell_get()` seperti
sebelumnya, tetapi node `mt6366-pmic-temp` tidak ada di DT stock X6871
(hanya `mt6363_temp`/`mt6368_temp`), sehingga tidak diubah.

**Dipertahankan:** fix D1a (`eas_previous_temp[0..9]`, mutex
`thermal_trace_data.lock`), properti Transsion `rfg-mtk-tran-conf-diff`,
nama supply `"battery"`, peta sensor MT6895 lokal, parsing ambang
`*-lv%d` beserta fallback default stock.

### D5.2 GPU GED, GPUEB, HAL/QoS, dan gpufreq

Kandidat yang diterima (4):

| ID / berkas | Bukti terverifikasi | Keputusan |
|---|---|---|
| D5.2-1 `ged/src/ged_ge.c` | `ged_bridge_ge_alloc()` (`:354-361`) memakai `!!ge_fd`; `ged_ge_alloc()` mengembalikan `-1` saat gagal sehingga `-1` dilaporkan `GED_OK`. Donor memakai `ge_fd >= 0`; disassembly stock `ged.ko` (`0x27d7c`) juga hanya menganggap `ge_fd == 0` gagal. | **Terima P2.** Ganti kondisi menjadi `ge_fd >= 0`. |
| D5.2-2 `ged/src/ged_ge.c` | Error path setelah `anon_inode_getfile()` (`:130-181`) melepas fd dan entri tanpa `fput(entry->file)`; donor menambah `fput` pada label error yang tepat. Stock juga bocor. | **Terima P2 (diterapkan).** Pisahkan label agar `fput` hanya untuk file valid, inisialisasi node list tepat setelah alokasi `entry`, dan bebaskan `entry->data` sekali di `ge_entry_release()`. |
| D5.2-3 `ged/src/ged_main.c` | `ged_dispatch()` (`:217-248`) hanya memeriksa ukuran positif; `kmalloc`/`kzalloc` memakai ukuran userspace tanpa batas atas. Donor menambah `GED_BRIDGE_BUFFER_SIZE`; payload GE_SET terbesar lokal `16 + GE_MAX_REGION_SIZE (8192) = 8208` B. | **Terima P2.** Batasi kedua ukuran ke 8208 B; jangan pakai angka donor 2588 yang memutus GE 8192. |
| D5.2-4 `gpu_bm/gpu_bm.c` | `_mgq_proc_write()` (`:96-142`) tetap men-set `setting_priority` dan menimpa freq saat `kstrtoint()` gagal (`mode = -1`); donor hanya memproses mode valid. Stock juga sama. | **Terima P3 (prioritas rendah).** Lewati update state bila parse gagal; jangan port refactor API QoS. |

**Ditahan/ditolak:** race lifetime `main_head` di `ged_kpi.c` nyata, tetapi
lock `gMainHeadLock` donor hanya menutup sebagian (swap/free/pembaca lain);
tahan sampai desain lifetime lengkap. `ged_log` NULL deref saat OOM,
GPUEB logger dummy `"gozilla"` (logger tidak aktif; stock sama), dan
`target_fps_vsync` nilai 0 (semantik belum terbukti) ditahan. Bug precedence
`mtk_gpueb_mbrain_read` hanya reachable lewat FastDVFS V2 (`eb_policy_dts_flag
= 0`) sehingga tidak aktif. Fitur DCS/Async/FastDVFS V2/MBrain/SLC/MEMSYS/
SKI/`ged_platform`, logger/sysfs GPUEB baru, API QoS/HAL baru, dan struct
`gpufreq` donor di-skip. Pertahankan `CONFIG_MTK_GPUFREQ_TRAN_MT6895_ABI`
(layout `gpufreq_shared_status` stock), history/debugfs gpufreq lokal,
`GE_MAX_REGION_SIZE = 8192`, API QoS lama, serta return `bool` dan
`strscpy_pad` di `mtk_gpu_utility.c`.

**`gpueb_timesync_update()`/`gpueb_timesync_init()`:** `ghpm-support = 0`,
modul GHPM tidak dimuat, `ghpm_swwa.c` tidak dikompilasi, dan `need_sync`
tidak pernah diset. Tidak ada pemanggil aktif; perubahan locking donor hanya
relevan bila GHPM diaktifkan. Tipe return `unsigned int -> int` tidak mengubah
perilaku karena pemanggil memakai `if (ret)`. Keduanya di-skip; jangan gabung
jika kelak diadopsi.

### D5.3 FPSGO, SBE, Game, dan perf_ioctl

Kandidat yang diterima (3):

| ID / berkas | Bukti terverifikasi | Keputusan |
|---|---|---|
| D5.3-1 `sbe/src/sbe_main.c` | `__sbe_receive_frame_end()` (`:227`) memakai `kcalloc(30, 4128, GFP_KERNEL)` = 123.840 B (order 5); `kfree` di `:248`. `sbe_extra_sub_en_deque_enable = 1` default (`sbe_cpu_ctrl.c:2537`). Donor dan stock `mtk_sbe.ko` memakai `vzalloc`/`vfree`; stock memanggil `vzalloc_noprof` pada offset yang sama. Boot D4: `sbe_kthread: page allocation failure: order:5` + stack `sbe_receive_frame_end+0x114/0x638`. | **Terima P1.** Ganti ke `vzalloc(sizeof(struct render_frame_info) * FPSGO_MAX_RENDER_INFO_SIZE)`/`vfree`; uji boot dan beban game. |
| D5.3-2 `fpsgo_v8/fbt/src/fbt_cpu.c` | `fbt_query_dep_list_loading()` (`:1772`) memakai `cur_runtime > prev_runtime`; donor dan stock memakai `>=` (stock membandingkan `prev - 1` dengan `cur`). Saat delta runtime nol, `loading` dependency lokal tetap stale. | **Terima P2.** Ubah `>` menjadi `>=`; uji thread dependency idle/aktif. |
| D5.3-3 `fpsgo_main.c`, `game.c`, `sbe_main.c` | `kthread_create()` mengembalikan `ERR_PTR` saat gagal, bukan NULL; lokal mengecek `== NULL` (`fpsgo_main.c:1156-1158`, `game.c:271-273`, `sbe_main.c:1629-1631`). Donor sudah `IS_ERR()` untuk FPSGO/Game; SBE belum. | **Terima P3 (diterapkan).** Ganti ke `IS_ERR()` dan set pointer NULL; lepas sysfs FPSGO, batalkan timer/work SBE, serta daftarkan hook game setelah kthread ada karena hook restricted tidak dapat di-unregister. |

**Ditolak — workqueue FPSGO donor:** lokal dan stock memakai
`create_singlethread_workqueue()` untuk `fpt_cpu_load_wq`/`fpt_cpu_ctrl_wq`
(flag ordered/unbound). Donor memakai `alloc_workqueue(..., WQ_HIGHPRI |
WQ_MEM_RECLAIM, 1)` tanpa `WQ_UNBOUND`; `max_active = 1` hanya per-CPU
sehingga work dari CPU berbeda dapat berjalan paralel dan urutan update
freq/loading tidak lagi dijamin. Jika kelak perlu prioritas, gunakan
`alloc_ordered_workqueue()`, bukan pola donor.

**Wrapper proprietary `fpsgo.ko`/`game.ko`:** stock memuat keduanya setelah
core open-source; lokal hanya memuat `mtk_fpsgo_v8`/`mtk_game` lewat batch
single-boot. Source wrapper tidak ada di tree; binary stock ber-KMI 6.12
sehingga tidak dapat dimuat di 7.3. `/sys/kernel/fpsgo` tetap ada karena
dibuat oleh core `mtk_fpsgo_v8` (`fpsgo_sysfs.c`), bukan oleh wrapper. Aksi
init stock `init.mt6895.rc` masih mencoba memuat wrapper dari path vendor:

```text
init: Command 'insmod /vendor/lib/modules/fpsgo.ko' action=boot (...) failed: open("/vendor/lib/modules/fpsgo.ko") failed: No such file or directory
```

Kegagalan baris init tersebut tidak menunjukkan core FPSGO gagal dimuat; jalur
pemuatan single-boot memakai daftar modul ramdisk, dan aksi init stock yang
tersisa juga gagal untuk `msync2_*`. Yang menjadi limitasi adalah fitur wrapper
yang tidak tersedia: tanpa wrapper, XGF runtime (`xgf_est_runtime_fp`) mengembalikan `-ENOENT`
sehingga raw/ema runtime nol, event buffer wakeup tidak terekam, RL
closed-loop/PowerRL/touch-latency/FSTB target-fps V2 mati atau fallback, dan
engine cooler/LC frequency Game tidak aktif. Perintah stock-only
`mtk_perf_ioctl` `0x40206701` (`fpsgo_get_perf_data_fp`) dan API
`fpsgo_get_perf_data` juga tidak ada di lokal; perlu verifikasi HAL/userspace
stock. Ini known limitation, bukan kandidat patch tanpa source resmi.

**Ditahan/tidak aktif:** `mtk_perf_ioctl_magt.ko` ter-build tetapi tidak
dimuat; double `put_task_struct()` dan hilangnya bounds check di
`perf_ioctl_magt.c`, serta leak callback MAGT di `fpsgo_main.c`, ditahan
sampai MAGT dipakai. `game_ec.c` membaca `render_info` melebihi `ret` dan
vmalloc tidak di-zero (dormant tanpa `engine_cooler_get_info`), ditahan.
Race `g_dep_arr` SBE, `memcpy(..., 16)` di `sbe_split_task_tid()`, perbedaan
`fbt_update_freq_qos_min()`, clamp `fbt_get_expected_fpks()`, dan guard
`cpu_online()` ditahan. Fitur donor bitask/perf_calib/sbe_frame_rescue/
ux_engine/loom_ofp/fpsgo_v3 di-skip. Pertahankan hook
`task_turbo_enforce_ct_to_vip_fp`, `se.sum_exec_runtime`, `qr_enable`
default stock 0, dan `fpsgo_search_and_add_render_info` lokal.

### D5.4 CPUFreq dan DVFS

Kandidat yang diterima (3):

| ID / berkas | Bukti terverifikasi | Keputusan |
|---|---|---|
| D5.4-1 `cpufreq_lite/mtk_freq_qos.c` | Gate `#if (LINUX_VERSION_CODE < KERNEL_VERSION(6, 13, 0))` (`:22-30`) membuat `FREQ_QOS_VH_EXISTS = 0` di 7.3.2, padahal hook `android_vh_freq_qos_{add,update,remove}_request` ada, dipanggil `common/kernel/power/qos.c`, diekspor `vendor_hooks.c`, dan `CONFIG_ANDROID_VENDOR_HOOKS = 1`; stock 6.12 mendaftarkannya. Donor menaikkan gate ke `6.19.0` yang tetap menonaktifkan 7.3.2. | **Terima P2.** Gunakan `IS_ENABLED(CONFIG_ANDROID_VENDOR_HOOKS)` atau batas versi yang benar untuk 7.3; jangan salin `6.19.0`. |
| D5.4-2 `cpufreq_lite/mtk_freq_qos.c` | `mtk_freq_qos_write_buf()` (`:40-61`) melepas spinlock sebelum mengisi record; donor mengisi record di dalam lock. Race penulis/record rusak aktif setelah D5.4-1. | **Terima P3 (diterapkan).** Pindahkan unlock ke akhir pengisian record, lalu snapshot head/tail dan salinan record di bawah lock pada pembaca `/proc/mtk_freq_qos/freq_req_buf`; commit terpisah. |
| D5.4-3 `sched/sugov/cpufreq_sugov_main.c` | `sugov_limits()` (`:1679-1693`) dan `sugov_should_update_freq()` (`:219-225`) belum memasang barrier; mainline 7.3 `schedutil.c` memakai `smp_wmb()`/`smp_mb()` + READ/WRITE_ONCE. Script init stock `vendor/etc/init/hw/init.cgroup.rc` menulis `scaling_governor=sugov_ext` untuk policy0/4/7; default config `schedutil`. | **Terima P3 (kondisional).** Tambahkan barrier seperti mainline; verifikasi governor aktif dan thermal throttling. |

**Ditahan:** `sugov_exit()` hanya membersihkan `sg_policy` milik
`policy->cpu` (donor membersihkan seluruh `policy->cpus`); perbaikan benar
tetapi pemicu `get_cpufreq_policy()` (DPT v2) mati di DT stock. Fallback
latensi `CPUFREQ_ETERNAL` (65,5 ms) perlu diukur terhadap mainline 1 ms.
`init_opp_cap_info()` mengembalikan `-ENODEV` meski inisialisasi legacy
selesai (log kosmetik; donor sama). Double-free `pf_circ_buf.buf` di
`pf_ctrl.c:817-829` tidak aktif karena node `pf-ctrl` tidak ada. `mpmm_store()`
invalid `free_page()` dan `mtk_freq_qos` hashtable/plist race, `cpufreq_cpu_get`
tanpa referensi tahan, serta `notifier_min/max` salin struktur by value
ditahan. `sugov_limits` immediate clamp donor belum terbukti.

**Ditolak/di-skip:** fitur donor `fdvfs-unit`/per-CPU FDVFS/pcai/per-core/
per-domain brake, `cpufreq_limit`, `pf_ctrl` V2/multi-cluster, `sugov_ext`
core-base/DPT v2/GEARLESS/rate-limit API/tunables RCU, `mcupm` v3,
`ccidvfs` prototype, `mediatek-mcupm-cpufreq.c` (unbuilt), dan `cpuqos_v3`
(tanpa node).

**Satuan/OPP/firmware:** `mediatek-cpufreq-hw` membaca LUT 12/14-bit dari
CPUSRAM/ESRAM/LKG dan mengalikannya `1000` ke kHz (`:26-43,376-381`); tidak
ada OPP CPU di DT dan tidak ada `request_firmware` (tabel disiapkan
bootloader/LK). `pwr_tbl_ver` berasal dari USRAM `0x114400+0xBFC`.
`FDVFS_FREQU = 26000` cocok mainline/stock; `fdvfs_enabled = 0` karena tidak
ada node `fdvfs`. `init_brake_policy0/4/7` dalam kHz dan cocok domain
0/4/7 stock. `WQ_PERCPU` di `pf_ctrl.c:784` dipertahankan meskipun
`pf_ctrl` tidak aktif di DT stock.

**`dpt-info`/`mcupm`:** tidak ada `dpt-info` di DTB/DTBO stock;
`init_dpt_io()` gagal `-ENODEV`, tetapi `init_opp_cap_info()` tetap
menjalankan inisialisasi legacy (tabel kapasitas, margin, hook FPSGO, proc
`pd_capacity_tbl_legacy`) dan hanya mengembalikan `-19` yang dicetak
`cpufreq_sugov_ext: init_opp_cap_info failed`; jalur legacy aman dan donor
tidak memperbaikinya. `mcupm` `no node for reserved memory` dan
`invalid resource (null)` berasal dari `reserve-memory-mcupm_share`/
`mbox0_init` yang tidak ada di DT stock; logger dimatikan, `mtk_mbox_probe`
tidak gagal, dan `init_base_reg` tidak punya pemanggil aktif.

### Klasifikasi pesan boot D4

- **Bug terkonfirmasi:** alokasi order-5 `sbe_kthread` (D5.3-1).
- **Bukan kegagalan pemuatan FPSGO:** `insmod /vendor/lib/modules/fpsgo.ko`
  adalah aksi init stock untuk wrapper proprietary di luar batch single-boot;
  core `mtk_fpsgo_v8` sudah dimuat lewat batch dan `/sys/kernel/fpsgo` aktif.
- **Fallback stock/DT yang diharapkan:** parse `gpu-power-throttling`
  (`lbat-limit-freq-lv*` tidak cocok dengan array DT stock; default 981000
  kHz tetap dipakai), GED tanpa node `gpu_dcs`/`gpu_async_ratio`/
  `gpu_reduce_mips`/`gpu_qos`/`gpu_slc`/`gpu_memsys`/`gpu_fdvfs_swrgo`,
  `mt6985_efuse_segment_cell`/APO/frame-base-optimize, gpufreq history tanpa
  `sysram_mfg_history`, `thermal_interface` tanpa `therm_cputcm`,
  `board_ntc` `invalid resource (null)` (node TIA tanpa `io-channels`),
  `low_battery_throttling_probe` tanpa properti opsional, `md-soc-throttle-l`
  dan `lbat-dedicate-volts` (fallback `md_thl_uisoc_enable = 0`/notifier),
  serta `dpt-info`/`mcupm` di atas.
- **Belum dapat direproduksi dari DTS SP20:** dua
  `parse_md_limit_table: get lbat cpu limit fail -22`; properti
  `oc-reduce-tx-lv1/2` dan `lbat-reduce-tx-lv1..3` ada di DTS stock dan cocok
  dengan source. Perlu verifikasi node `/md_power_throttling` pada DTB runtime
  perangkat; jangan ubah properti.

### Implementasi D5

Seluruh 13 kandidat diterapkan sebagai 13 commit atomik di
`alps-kernel_device_modules` branch `x6871-android18-7.3`
(`1d88d52`..`b872f53`); repo vendor tidak berubah. Tiga perbaikan
ditambahkan hasil review internal sebelum build final: inisialisasi node list
GE tepat setelah alokasi (D5.2-2), cleanup error path `kthread_create()`
termasuk urutan registrasi hook game (D5.3-3), dan snapshot record di bawah
lock untuk pembaca proc freq QoS (D5.4-2).

| Kandidat | Commit (device) | Ringkasan perbaikan |
|---|---|---|
| D5.1-1 | `1d88d52345d9` | `thermal_interface`: `dram_data_rate` dari `mtk_dvfsrc_query_opp_info(MTK_DVFSRC_CURR_DRAM_KHZ) / 1000` (MHz), cocok stock/donor. |
| D5.1-2 | `f6c3e651d366` | `pmic_temp`: `mt6363`/`mt6368` memakai `nvmem_cell_get()`; `nvmem_cell_put()` tunggal, tanpa double-put devres. |
| D5.1-3 | `12ddd62b5384` | `mtk_battery_oc_throttling`: cek alokasi `oc_thd` cabang `oc-thd-h/l`; threshold tidak berubah. |
| D5.2-1 | `a7617721c6ee` | `ged_ge`: `ged_bridge_ge_alloc()` memakai `ge_fd >= 0` sehingga kegagalan `-1` dilaporkan `GED_ERROR_OOM`. |
| D5.2-2 | `b6219c71f965` | `ged_ge`: error path `fput()`/`put_unused_fd()`, `INIT_LIST_HEAD()` saat alokasi, `ge_entry_release()` aman, `kfree(entry->data)` sekali. |
| D5.2-3 | `50f7be81e5e9` | `ged`: batas `GED_BRIDGE_BUFFER_SIZE = 16 + 8192 = 8208` B untuk buffer masukan/keluaran bridge. |
| D5.2-4 | `65fc4a2ead51` | `gpu_bm`: `_mgq_proc_write()` mengabaikan input `kstrtoint()` invalid tanpa mengubah state. |
| D5.3-1 | `625913699bb7` | `sbe`: `__sbe_receive_frame_end()` memakai `vzalloc()`/`vfree()` untuk 30 × 4.128 B; order-5 hilang. |
| D5.3-2 | `b045d70382f6` | `fpsgo_v8/fbt`: `cur_runtime >= prev_runtime` mereset loading dependency yang idle. |
| D5.3-3 | `0d1479b252eb` | `fpsgo`/`game`/`sbe`: cek `IS_ERR(kthread_create())`, pointer NULL, dan cleanup init-time (sysfs, timer/work SBE, hook game setelah kthread). |
| D5.4-1 | `14a36ef25941` | `cpudvfs`: gate `IS_ENABLED(CONFIG_ANDROID_VENDOR_HOOKS)` mengaktifkan hook freq QoS di 7.3. |
| D5.4-2 | `d99e46723950` | `cpudvfs`: record freq QoS diisi di bawah lock; head/tail dan record dibaca konsisten oleh proc. |
| D5.4-3 | `b872f53d1f85` | `sugov_ext`: `WRITE_ONCE`/`READ_ONCE` + `smp_wmb()`/`smp_mb()` pada `limits_changed` seperti mainline 7.3. |

**Build/audit D5 (16 Desember 2026):** `full-lts` + `single-d5` pada pin LTS
`01edf3f5566f`; `502` modul (`166` first-stage, `215` recovery, `316` batch,
`17` late), `452` objek OOT, `416` runtime, GKI `90+42`; `3/3` private struct,
`100` KCFI dicek (`93` pasangan langsung, `0` mismatch), `72/72` unit test;
**8/8 ABI lokal PASS**, `18.060` ekspor, `3.964` cakupan lokal
(`2.888` KMI + `1.076` X6871), `0` CRC mismatch, `0` non-KMI. Allowlist
X6871 diperluas dari `1.073` menjadi `1.076` simbol dengan menambahkan tiga
tracepoint `__tracepoint_android_vh_freq_qos_{add,remove,update}_request`
yang diimpor `cpudvfs.ko`; `candidate.stg` berubah dari `4cb4f8c7…` ke
`dabdd8e0…` hanya karena tiga simbol tersebut (`short.txt`: 3 symbol
ditambahkan, tidak ada perubahan/penghapusan lain). `check-firmware.py`,
`check-init.py`, dan `check-defer.py` PASS. ABI resmi **NOT RUN**; build
independen bersih M5.6 masih terbuka.

**Boot D5 (16 Desember 2026, bukti dmesg):** varian KernelSU, kernel
`7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID
`f1817b436b815ab60aaf9c2d0203576c31008778` (cocok dengan `single-d5`);
`sys.boot_completed=1` 33,36 dtk, `KernelSU: on_boot_completed!` 33,63 dtk;
`NetBpfLoad: success.` dan `netd1shot` exit 0. `502` modul termuat (`169`
init + `316` stage1 + `17` stage2), `failed=0`. Tidak ada panic, Oops, kernel
BUG, hung task, atau IOMMU fault; WARNING `mtk-scpsys`/clk/regulator identik
D4/LTS (8 `WARNING`, 13 `Call trace` setara baseline). `sbe_kthread` order-5
dan `page allocation failure` **tidak muncul** pada log 0–50,92 dtk;
`AppInit1` order:0 dari boot LTS+D4 juga tidak muncul. Probe boot D5:
`mtk_freq_qos init` (6,62 dtk) tanpa error registrasi hook, `mtk-pmic-temp`
`mt6363`/`mt6368` selesai kalibrasi (6,43 dtk), parse
`mtk_battery_oc_throttling` (`oc-thd-h/l`, 6,32 dtk), dan
`fpsgo_cpu_policy_init` policy 0/4/7. Varian standar belum diuji terpisah;
log termal `[D]` mencatat 4266/5500/6400/2667 tetapi verifikasi unit/sysfs
dan governor `sugov_ext` belum dilakukan.

### Rencana uji perangkat D5

Boot-only varian KernelSU sudah PASS (16 Desember 2026). Sesuai keputusan
global 16 Desember 2026, verifikasi fungsional D5 dilonggarkan/ditunda sampai
muncul bug yang benar-benar terasa; butir berikut adalah checklist regresi
saat bug ditemukan, bukan blocker D5.

1. Thermal/power: pantau suhu LVTS/PMIC/NTC, sysfs `dram_data_rate` (MHz,
   bukan MB/s), throttle CPU/GPU/MD saat beban dan pengisian; uji
   `pmic_temp` unbind/rmmod atau probe-fail untuk memastikan tidak ada
   double-put; uji OOM path `oc-thd-h/l` bila memungkinkan.
2. GPU: beban GLES/Vulkan/game, DVFS dan event GED/GPUEB, siklus
   suspend/resume berulang, GE_ALLOC dengan region invalid/valid 8192 dan
   buffer bridge di atas 8208 harus ditolak; tulis invalid ke
   `/proc/mgq/job_status` untuk menguji D5.2-4.
3. FPSGO/SBE/Game: beban game/scroll/WebView, ukur distribusi frame/wakeup,
   pastikan `page allocation failure: order:5` tetap hilang pada beban
   (`page allocation failure` sudah tidak muncul pada log boot D5),
   verifikasi loading dependency (`>=`),
   `/proc/mtk_freq_qos/freq_req_buf` konsisten saat request QoS berubah, dan
   uji error-path init bila OOM injection tersedia.
4. CPUFreq/DVFS: verifikasi frekuensi/OPP kHz, `pwr_tbl_ver`, governor aktif
   (`sugov_ext` ditulis init stock policy0/4/7 vs default `schedutil`),
   `/proc/mtk_freq_qos` setelah request QoS, thermal throttling,
   suspend/resume, serta `mcupm_alive`/timesync.
5. Ulangi [build independen bersih M5.6](https://github.com/ramabondanp/x6871-kernel-manifest/blob/41ac67f7291de2203c12f41cac054fef650607a4/docs/7.3/BUILD.md#build-independen-m56)
   setelah seri D5 selesai; ABI resmi tetap **NOT RUN**.

### Batas bukti D5

Semua temuan D5 berasal dari analisa statis (source, objek build,
`modules.json`, DTB/DTBO stock, simbol/disassembly modul stock, dan log boot
D3/D4), lalu diverifikasi pada build `7.3.5` LTS: build penuh, Single Boot
standar + KernelSU, audit statis, dan **8/8 ABI lokal** PASS. **Boot perangkat
D5 PASS (boot-only, varian KernelSU, bukti dmesg); uji fungsional belum
dijalankan dan dilonggarkan/ditunda sampai muncul bug yang terasa (keputusan
global 16 Desember 2026)** — checklist thermal/power, beban GPU, distribusi
frame/wakeup, suspend/resume, `dram_data_rate`, dan governor `sugov_ext`
tersedia di atas. Varian standar belum diuji terpisah. Wrapper
`fpsgo.ko`/`game.ko` tidak dapat diport
dari source yang tersedia; command stock-only `0x40206701` dan
`fpsgo_get_perf_data` perlu pengecekan userspace. Dua log MD throttle tidak
cocok dengan DTS stock dan memerlukan pembacaan DTB runtime. Beberapa bug
laten (`MAGT`, `game_ec`, `pf_ctrl`, `mpmm`, DPT v2) tidak aktif pada profil
saat ini dan ditahan. Error path minor yang belum ditutup: registrasi hook
`mtk_freq_qos` gagal (OOM) belum melepas hook/notifier yang sudah terdaftar;
`game_exit`/`sbe_exit` belum membersihkan hook/timer (pre-existing; hook
restricted tidak dapat di-unregister).

## D6 Scheduler, Task Turbo, dan VIP

**Analisa dan implementasi selesai 16 Desember 2026: 8 kandidat (2 P1, 5 P2,
1 P3) diterapkan dalam 10 commit (`31418a6`..`dadc875`, device).** Analisa
membandingkan source lokal `7.3.5` LTS (device `b872f53d1f85`, vendor
`edd0f40f9536`, pin `01edf3f5566f`) terhadap donor Samsung MT6835 6.18.21
(`aef3e66c196f`) dan modul stock SP20 (`4a74bdd85d3f`, dump OTA). Verifikasi
memakai daftar 502 modul, objek build, DTB/DTBO stock, simbol dan disassembly
modul stock, init rc serta `libpowerhal.so` stock, dan log boot D5. Build
penuh `7.3.5` LTS, Single Boot standar + KernelSU, audit statis, dan **8/8 ABI
lokal** lulus; **boot perangkat D6 PASS (boot-only, varian KernelSU, bukti
dmesg)**; **uji fungsional perangkat D6 belum dilakukan.**

**Temuan utama:**

- **Dua kandidat P1 (crash/UAF) pada subsistem aktif.** `migrate_tasks()` di
  `eas/core_pause.c:119` memanggil `pick_task(rq, rf)` tanpa menangani
  `RETRY_TASK`/`NULL`; `is_per_cpu_kthread(next)` lalu membaca flags dari
  `(void *)-1` saat CPU pause (D6.1-1; donor menambah kedua guard). Workqueue
  uclamp `vip_engine` menyimpan `task_struct *` tanpa `get_task_struct()`;
  worker dapat memakai task yang sudah dibebaskan (D6.2-4; donor menambah
  `get_task_struct()`/`put_task_struct()` di semua jalur; stock 6.12 juga
  belum).
- **Race force pause:** `core_ctl_force_pause_request()` melakukan RMW
  `force_pause_req` dari snapshot di luar lock; requester powerhal (`mask 4`)
  dan power throttling (`mask 8`) dapat saling menimpa bit sehingga CPU
  di-resume lebih awal (D6.1-2).
- **Launch turbo `task_turbo.ko` tidak menandai task di X6871.** `top_app_css`
  di-cache sekali saat module init pukul 6,60 dtk, sebelum userspace membuat
  cgroup `top-app` (pukul 8,9 dtk), sehingga `is_top_app()` selalu false
  (D6.2-1). Hook `android_vh_cgroup_set_task` hanya dipanggil jalur cgroup v1
  dan mengabaikan `threadgroup`; donor memakai tracepoint `cgroup_attach_task`
  yang dipancarkan v1+v2 setelah migrasi sukses (D6.2-2). **Klarifikasi
  hierarki:** log boot D5 hanya mencatat peringatan JoinCgroup `memory`
  diabaikan; controller `cpu`/`cpuset` tetap v1 (`/dev/cpuctl/top-app`), dan
  path `/sys/fs/cgroup/{system,apps}/uid_<uid>/pid_<pid>` berasal dari
  hierarki cgroup2 terpisah. Karena itu `is_top_app()` tetap mencocokkan nama
  css CPU task (`top-app` adalah child langsung root CPU), bukan ancestor
  walk. Boot D5 mencatat `task_turbo_feats` diubah userspace ke 15 lalu 0,
  tetapi jalur penandaan otomatis lewat cgroup/rename tidak berjalan dan log
  D5 tidak menunjukkan task top-app yang ditandai.
- **Default/mode VIP lokal berbeda dari stock.** `tt_vip_enable` stock
  (`vip_engine.ko`) berada di `.data` dengan nilai `2` (`VIPE_MODE_SPECIAL`);
  donor juga memakai `VIPE_MODE_SPECIAL` saat `CONFIG_MTK_SCHED_VIP_TASK`.
  Lokal memakai boolean `.bss` default 0; akibatnya `set_vip_ctrl_node()`
  dari SBE (default `set_deplist_vip=1`) dan VVIP Task Turbo nonaktif,
  sedangkan `enable_tt_vip` lokal menerima nilai >2 dan mengubah nilai 2
  menjadi 1 (D6.2-3).
- **Hook VIP stock diisi `task_turbo_v.ko` proprietary yang tidak ada di
  lokal.** Relokasi `init_task_turbo_hook` stock mengisi
  `set_td_hook`/`set_tgd_hook`/`turn_on_tgd_hook`/`binder_*_vip_inherit_hook`
  ke fungsi scheduler GPL, serta hook kebijakan (`tt_vip_algo_hook`,
  `wi_add_tgid_hook`, `is_target_found_hook`). Semua pointer di
  `vip_engine.ko` lokal NULL; `libpowerhal.so` stock mereferensikan path
  `enable_tgd`/`set_tgd`/`unset_tgd` sehingga jalur ini no-op. Hook yang
  targetnya fungsi scheduler GPL dapat dipulihkan (D6.2-6); hook kebijakan
  tetap known limitation.
- **Sebagian besar fitur donor tidak punya pemakai X6871.**
  `sched_hook_ctrl` hanya wrapper `irq_log_*` (IRQ monitor off);
  `sched_knob_ctrl`/`knob_user`/`MTK_PRIO_TASK_CONTROL`, HAL, TAS,
  `camera_policy`, filter, spread, dan redesign VIP tidak punya config, node
  DT, atau pemakai userspace stock. `android_rvh_update_deadline` tidak
  diekspor kernel 7.3; `android_vh_dump_throttled_rt_tasks` juga tidak
  tersedia dan `CONFIG_RT_GROUP_SCHED` nonaktif.
- **Konfigurasi efektif X6871 berbeda dari defconfig.** Overlay
  `entry_level_legacy.config` mematikan `MTK_GEARLESS_SUPPORT`,
  `MTK_CPUQOS_EXT`, `MTK_LEAKAGE_HIT`, `MTK_SCHED_FAST_LOAD_TRACKING`, dan
  `MTK_SCHED_GROUP_AWARE`; `MTK_IRQ_MONITOR` juga off. `eas_ext.ko`,
  `cpuqos_ext.ko`, dan `mtk_em.ko` tidak dibangun/dimuat; `cpuqos_v3.ko`
  dimuat tetapi mencatat `cpuqos_v3 is disable at this platform`. `core_ctl`
  boot dengan `en=0`, `sched_proxy_exec: enabled`, dan
  `init_loom_loading_ctrl` aktif.

**Cakupan hook:** 47 nama literal `register_trace_android_[rv]h_*` di donor
`sched/`; 45 ada di `single-d5/out/Module.symvers`, dua tidak
(`android_rvh_update_deadline`, `android_vh_dump_throttled_rt_tasks`). Makro
`REGISTER_ANDROID_HOOK` (19 pemanggilan, 14 nama baru) tidak dihitung dalam
angka itu; dengan makro, donor `sched/` menjadi 61 hook unik (59 tersedia).
Ditambah `task_turbo/` donor 11 literal (9 tersedia; dua hook Binder non-Rust
diganti Rust Binder 7.3), total donor 71 unik (67 tersedia). Build lokal
mendaftarkan 65 hook unik (`scheduler` 43, `task_turbo` 17, `vip_engine` 4,
`cpufreq_sugov_ext` 5, `mtk_core_ctl` 3 setelah dedup); stock D6 punya 46
hook unik dan hanya dua hook Binder non-Rust yang tidak ada di lokal. Tujuh
hook Rust Binder 7.3 tersedia dan terdaftar (Task Turbo, VIP, dan Hiber;
`set`/`restore` dipakai bersama) tanpa double-handling Binder C. Urutan
registrasi/rollback Task Turbo–VIP dan `synchronize_srcu` bersih.

### Jalur aktif dan bukti D6

| Subsistem | Bukti aktif di X6871 |
|---|---|
| Scheduler core | `scheduler.ko`, `cpufreq_sugov_ext.ko`, dan `mtk_core_ctl.ko` termuat; log boot D5 mencatat `scheduler: min_cap_orig_cpu = 0`, `core_ctl: start to init core_ioctl driver`, `core_ctl: en=0` (semua CPU online), dan `sched_proxy_exec: enabled`. Userspace stock memakai `/proc/easmgr/eas_ioctl` (ioctl 20–85), `/proc/cpumgr/core_ioctl`, dan `/proc/sys/kernel/sched_pelt_multiplier` (init menulis 4). |
| Task Turbo | `task_turbo.ko` termuat; log boot D5 mencatat `Task-Turbo: Initializing HMP scheduler done` (6,60 dtk) dan `Task-Turbo: task_turbo_feats is change to 15 successfully` (35,66 dtk; kembali 0, lalu 15/0). Stock memakai `task_turbo_v.ko` proprietary; lokal memakai `task_turbo.ko` GPL dengan parameter `feats`. |
| VIP Engine | `vip_engine.ko` termuat; `mtk_sbe` aktif dengan default `set_deplist_vip=1`; `mtk_fpsgo_v8` memanggil `task_turbo_enforce_ct_to_vip_fp`; `videogo` memanggil `enforce_ct_to_vip`, tetapi DT stock `ct-to-vip = <0x00>`. `libpowerhal.so` stock mereferensikan parameter `vip_engine` (`enable_tgd`, `set_tgd`, `unset_tgd`, `enforce_ct_to_vip_param`). |
| Loom/Game | `mtk_game.ko` lokal menginisialisasi `init_loom_loading_ctrl` (log boot D5 7,18 dtk) dan memakai `vip_loom_select_cfg_apply`; `loom_enable_by_process`/`loom_task_cfg` tersedia. Mode dedicated/force-pause stock tidak ada; `/vendor/etc/loom.cfg` tidak ada di dump OTA. |
| ODM/Transsion | Service `vendor.trans_sched_aidl` start di boot D5, tetapi `trans_sched.ko`/`tran_health_sched.ko` tidak ada di build lokal (known limitation). `cpuqos_v3.ko` dimuat tetapi disable di platform; `eas_ext`/`cpuqos_ext`/`mtk_em` tidak dibangun. |

### Implementasi D6

Seluruh 8 kandidat diterapkan di branch device `x6871-android18-7.3` sebagai
10 commit atomik (`31418a6`..`dadc875`; repo vendor tidak berubah):

| Kandidat | Commit | Perubahan |
|---|---|---|
| D6.1-1 | `31418a6` + `dadc875` | `eas/core_pause.c`: guard `RETRY_TASK`/`NULL` sebelum `is_per_cpu_kthread()`; refresh `update_rq_clock()` bila clock diinvalidasi saat `pick_task()` melepas rq lock. |
| D6.1-2 | `b542999` + `fb9fecd` | `core_ctl/core_ctl.c`: update `force_pause_req` bitwise `|=`/`&=` di bawah `core_ctl_state_lock`; recheck mask terkini sebelum memutuskan resume agar dua resume bersamaan tidak sama-sama menunda resume. |
| D6.2-1 | `07e6be5` | `task_turbo/task_turbo.c`: hapus cache `top_app_css`; `is_top_app()` membaca nama css CPU task (`top-app`) di bawah RCU setiap pemeriksaan. |
| D6.2-2 | `6952ef2` | `task_turbo/task_turbo.c`: ganti hook cgroup v1-only dengan tracepoint `cgroup_attach_task` (registrasi `for_each_kernel_tracepoint`, cleanup init-failure, iterasi threadgroup dengan ref task). |
| D6.2-3 | `e59adac` | `vip_engine.c`: enum `VIPE_MODE_{OFF,ON,SPECIAL}`, default `SPECIAL` bila `CONFIG_MTK_SCHED_VIP_TASK`, validasi 0..2, `disable_tt_vip_hook` untuk OFF/SPECIAL, gate `== ON`, validasi DT `vip-enable`. |
| D6.2-4 | `68f4585` | `vip_engine.c`: `get_task_struct()` di produsen work uclamp, `put_task_struct()` di semua jalur worker termasuk early-match dan `queue_work()` gagal. |
| D6.2-5 | `cd08bb2` | `vip_engine.c`: validasi pid, RCU + `get_task_struct()` di `set_tdp()`, lepas RCU sebelum `set_task_priority()`, lalu `put_task_struct()`. |
| D6.2-6 | `07a6ebd` | `vip_engine.c`: pasang hook default `set/unset_td`, `set/unset_tgd`, `turn_on/off_tgd` dan wrapper Binder VIP (throttle 12 ms; mapping WORKER/priority/VVIP) ke API scheduler GPL; hook policy proprietary tetap NULL. |

**Build/audit D6 (16 Desember 2026):** `full-lts` + `single-d6b` pada pin LTS
`01edf3f5566f`; device `dadc8751e94e`, vendor `edd0f40f9536` (`dirty=0`);
`502` modul (`166` first-stage, `215` recovery, `316` batch, `17` late), `452`
objek OOT, `416` runtime, `414` modul dalam urutan dependensi, GKI `90+42`,
`90` tanda tangan PKCS#7; `3/3` private struct; KCFI build penuh `99`
pasangan (`92` langsung, `0` mismatch; satu pasangan berkurang karena hook
cgroup v1 tidak lagi didaftarkan) dan audit lokal `92` pasangan (`0`
mismatch); `72/72` unit test; `check-firmware.py`/`check-init.py`/
`check-defer.py` PASS. **8/8 ABI lokal PASS**: `18.060` ekspor, `3.964`
cakupan lokal (`2.888` KMI + `1.076` X6871), `0` CRC mismatch, `0` non-KMI;
`candidate.stg` `dabdd8e0…` **identik** dengan D5 (`short.txt` kosong) karena
tidak ada simbol vmlinux baru (impor `for_each_kernel_tracepoint` sudah ada
di allowlist; impor hook VIP berasal dari `scheduler.ko`). ABI resmi
**NOT RUN**; build independen bersih M5.6 masih terbuka. `vip_engine.ko`
terverifikasi `.data tt_vip_enable = 2`; `task_turbo.ko` tidak lagi mengimpor
`__tracepoint_android_vh_cgroup_set_task` dan mengimpor
`for_each_kernel_tracepoint`.

**Boot D6 (16 Desember 2026, bukti dmesg):** varian KernelSU; build ID
`3299d638545b54cf2d45e7c1c0a845d923e9f589` dan kernel
`7.3.5-android18-0-g01edf3f5566f-dirty-4k` cocok dengan `single-d6b`.
Log yang tersedia mencakup 4,055–51,55 dtk; `sys.boot_completed=1` pertama
33,739 dtk, `KernelSU: on_boot_completed!` 33,924 dtk, dan `bootanim`
dihentikan 33,473 dtk. `single_boot_modload` mencatat stage1
`loaded=316 existed=0 failed=0 stashed=17` dan stage2
`loaded=17 existed=0 failed=0`; `NetBpfLoad: success.` 16,543 dtk dan
`netd1shot` exit 0 16,584 dtk. `Task-Turbo: Initializing HMP scheduler done`
6,655 dtk, `task_turbo_feats` diubah ke 15/0 pukul 37,197/37,452 dan
42,217/44,610 dtk, `scheduler: min_cap_orig_cpu = 0` 6,132 dtk, serta
`core_ctl: en=0` 8,644 dtk. Tidak ada panic, Oops, kernel BUG, hung task,
IOMMU fault, `page allocation failure`, `sbe_kthread`, atau `AppInit1` pada
segmen log; tidak ada `WARNING:` kernel. Tiga `Call trace` tersisa adalah
`cmdq` channel request fail (2) dan `btmtk_btif_send_and_recv` (1), sama
dengan baseline D5. Log dimulai pukul 4,055 dtk sehingga sebagian baris muat
first-stage paling awal tidak tercakup; 81 baris `init: Loaded kernel module`
terlihat dan stage1/stage2 `failed=0`. Varian standar belum diuji terpisah.

### Kandidat D6 yang diterima

**D6.1 — Scheduler core, Core Control, dan CPUFreq:**

| ID | Berkas | Bukti ringkas | Prioritas |
|---|---|---|---|
| D6.1-1 | `eas/core_pause.c:119` | `migrate_tasks()` tidak menangani `RETRY_TASK` (`(void *)-1`) atau `NULL` dari `pick_task()` di 7.3; `is_per_cpu_kthread(next)` langsung membaca `next->flags`. Donor menambah `if (next == RETRY_TASK) continue;` dan `if (!next) break;`. Aktif lewat `CORE_PAUSE`/`CORE_CTL` dan force pause powerhal/power throttling. | **P1** |
| D6.1-2 | `core_ctl/core_ctl.c:1277-1328` | `core_ctl_force_pause_request()` membaca `force_pause_req`, melepas lock, lalu menulis kembali `test_req_mask`; requester berbeda (powerhal `mask 4`, power throttling `mask 8`) dapat saling menimpa bit. Donor memakai update bitwise `|=`/`&=` di dalam `core_ctl_state_lock`. | **P2** |

**D6.2 — Task Turbo dan VIP Engine:**

| ID | Berkas | Bukti ringkas | Prioritas |
|---|---|---|---|
| D6.2-1 | `task_turbo.c:1441-1453, 1552` | `init_top_app_css()` dipanggil saat module init (6,60 dtk), sebelum userspace membuat cgroup `top-app` (8,9 dtk); `top_app_css` NULL dan tidak di-refresh, sehingga `is_top_app()` selalu false dan launch turbo/cgroup/rename tidak dapat menandai task top-app. Donor juga memanggil awal; perbaikan perlu resolusi dinamis/lazy. | **P2** |
| D6.2-2 | `task_turbo.c:1332-1352` | Hook `android_vh_cgroup_set_task` hanya dipanggil jalur cgroup v1 (`cgroup-v1.c:535`) dan mengabaikan `threadgroup`; donor memakai tracepoint `cgroup_attach_task` (v1+v2, setelah migrasi sukses). Implementasi menambahkan iterasi threadgroup dengan ref task. | **P2** |
| D6.2-3 | `vip_engine.c:57, 205-230, 1808-1822` | Stock `.data tt_vip_enable = 2` (`VIPE_MODE_SPECIAL`); donor default SPECIAL saat `CONFIG_MTK_SCHED_VIP_TASK`; lokal boolean `.bss` default 0. `set_vip_ctrl_node()` SBE (default `set_deplist_vip=1`) dan VVIP Task Turbo nonaktif; `enable_tt_vip` lokal menerima >2 dan mengubah 2 menjadi 1. | **P2** |
| D6.2-4 | `vip_engine.c:660-715` | `set_sched_attr_non_blocking()` memasukkan `task_struct *` ke workqueue uclamp tanpa ref; `sched_attr_work_func()` dapat memakai task yang sudah dibebaskan. Donor menambah `get_task_struct()` di produsen dan `put_task_struct()` di semua jalur worker. Aktif lewat SBE uclamp/Binder uclamp. | **P1** |
| D6.2-5 | `vip_engine.c:1893-1908` | `set_tdp()` memanggil `find_task_by_vpid()` tanpa RCU lalu `set_task_priority()` tanpa ref; donor memakai RCU + `get_task_struct()`/`put_task_struct()`; stock 6.12 juga belum. Parameter debug/root. | **P3** |
| D6.2-6 | `vip_engine.c:145-500, 1556-1559, 2062-2066` | Stock `task_turbo_v.ko` `init_task_turbo_hook` mengisi hook pointer `vip_engine` ke `set_task_basic_vip`, `set_tgid_vip`, `turn_on_tgid_vip`, dan wrapper Binder VIP; lokal semua NULL. Akibatnya SBE default `WORKER_VIP` dan parameter `enable_tgd`/`set_tgd`/`unset_tgd` no-op; hook kebijakan proprietary tetap NULL. | **P2** |

D6.2-3 dan D6.2-6 dipisah dalam dua commit. D6.2-3 memulihkan mode/default
(`set_vip_ctrl_node` untuk VVIP dan VVIP Task Turbo); D6.2-6 memasang hook
yang targetnya fungsi scheduler GPL (`set_td_hook`, `set_tgd_hook`,
`turn_on/off_tgd_hook`, wrapper `binder_*_vip_inherit_hook`) sehingga SBE
`WORKER_VIP` dan parameter TGID berfungsi. Hook kebijakan
`tt_vip_algo_hook`, `wi_add/del_tgid_hook`, `is_target_found_hook`,
`disable_tt_vip_hook`, dan `set_tdtgd_hook` tetap NULL karena butuh policy
`task_turbo_v` proprietary.

### Ditahan, ditolak, dan known limitation

**Ditahan:**

| ID | Item | Alasan |
|---|---|---|
| D6.1-3 | `core_ctl_get_force_pause_mask` tidak diekspor | Stock mengekspor; satu-satunya pemakai `vip_engine` untuk getter param debug `loom_force_pause`. Tidak ada konsumen lokal; tahan sampai jalur Loom/VIP stock dipulihkan. |
| D6.1-4 | `sugov_exit()` hanya membersihkan `sg_policy` CPU leader | `sugov_start()` mengisi semua `policy->cpus`; donor membersihkan semua. Tidak ada pembaca `get_cpufreq_policy()` aktif setelah governor stop dan tidak ada importer eksternal. |
| D6.1-5 | `get_over_threshold()` memakai `<= MAX_CLUSTER_NR` | Index 3 membaca `over_thres[3]`; caller in-module hanya 0..2, stock juga memakai `<=`. Laten, tidak diusulkan sebagai bug aktif. |
| D6.1-6 | `rotate.c` tidak mengecek `!cpu_active` | `cpu_paused` sudah membersihkan `cpu_active_mask`; core_ctl `en=0` di boot; tidak ada bukti hotplug offline. |
| D6.1-7 | Rate-limit `system_has_many_heavy_task()` | Optimasi donor; belum ada pengukuran regresi di X6871. |
| D6.2-7 | `rwsem_tune_ring` penuh meninggalkan tuning turbo | Ring 32 penuh membuat `rwsem_stop_turbo_inherit()` tidak menjadwalkan `unset_scheduler_tuning()`; edge backlog, prioritas rendah. |
| D6.2-8 | Gate `is_device_support_loom()` hilang di `vip_loom_select_cfg_apply()` | Aturan hwcode stock dan donor berbeda; hwcode X6871 belum diverifikasi, jangan salin buta. |

**Ditolak/tidak diport:** `sched_hook_ctrl` (hanya wrapper `irq_log_*`),
`sched_knob_ctrl`/`knob_user`/`MTK_PRIO_TASK_CONTROL` (tidak ada pemakai
stock; ABI ioctl 20–85 sudah cocok), HAL (tidak ada node `hal-setting`/
`wl-info`/`cpuqos-v3`), `gear_hint.c` split (logika sudah ada di lokal),
TAS, `camera_policy`/`android_rvh_update_deadline`, filter, spread,
`sched_lock_ctrl.h`, redesign VIP scheduler (stock/lokal memakai struktur
`vip_push_runnable`/`vip_task_struct` yang sama), UEST/DPT2/
`WithoutDPTCtl`, `task_turbo_launch_turbo_notify`, dan export Loom
dedicated/force-pause tanpa pemakai. `tt_vip_algo_hook` signature 5 vs 6 arg
hanya relevan untuk `task_turbo_v` proprietary.

**Known limitation:**

- **Policy `task_turbo_v.ko` proprietary tidak tersedia.** Window
  (`update_win_pid_status` -> `wi_add/del_tgid_hook`), `tt_vip_algo`,
  `is_target_found`, `disable_tt_vip`, camera/SSID/SUI VIP, `set_tid_tgid_vip`
  dan Binder VIP inheritance policy tetap tidak berjalan di lokal. Sebagian
  hook mekanisme sudah dipulihkan lewat D6.2-6 (hook default ke API scheduler
  GPL terpasang); policy-nya tetap known limitation sampai ada source resmi.
- **Stock ODM/Transsion:** `trans_sched.ko`/`tran_health_sched.ko` dan
  `/dev/trans_sched` tidak ada di build lokal meskipun service AIDL berjalan
  di boot D5 (sudah tercatat di §4). Ini di luar modul MTK donor.
- **Loom dedicated/force-pause** (`loom_cpu_dedicated`,
  `loom_ctask_cpu_dedicated`, `loom_force_pause`) tidak ada di `vip_engine`/
  `mtk_game` lokal; Loom per-task affinity dan loading ctrl tetap ada. Fitur
  ini opsional (`/vendor/etc/loom.cfg` tidak ada di dump OTA) dan belum
  terbukti aktif default.
- **Stock-only sysfs/param:** `mtk_game` aturan `loom_disable_fpsgo_passive_mode`,
  `loom_early_bypass`, `kernel_core_ctrl_force_mode` hanya di-`chown` init rc;
  `update_win_pid_status` di `/sys/module/task_turbo` tidak punya provider di
  stock maupun lokal; provider `/sys/devices/system/cpu/sched/{cpu_prefer,
  idle_prefer,sched_boost}` belum teridentifikasi dan perlu verifikasi
  runtime.
- Wrapper proprietary `fpsgo.ko`/`game.ko` tetap known limitation D5.

### Rencana uji perangkat D6

Boot-only varian KernelSU sudah **PASS** (16 Desember 2026, bukti dmesg; log
4,055–51,55 dtk), setelah build penuh dan 8/8 ABI lokal PASS. Sesuai
keputusan global 16 Desember 2026, verifikasi fungsional D6
dilonggarkan/ditunda sampai muncul bug yang terasa; butir berikut adalah
checklist regresi saat bug ditemukan, bukan blocker.

1. Scheduler/PELT/VIP: boot dan baca `/proc/sys/kernel/sched_pelt_multiplier`
   (init menulis 4), uji CPU pause/resume dengan beban RT/DL, NOHZ, migrasi,
   PELT 1/2/4, dan `sched_core_pause_info`.
2. Force pause: picu requester powerhal (`CORE_CTL_FORCE_PAUSE_CPU`, mask 4)
   bersamaan power throttling (`mask 8`) pada CPU yang sama; verifikasi bit
   `force_pause_req`, CPU tidak resume lebih awal, dan dua resume bersamaan
   tidak meninggalkan CPU pause dengan mask nol.
3. Task Turbo: pindah aplikasi ke top-app dan rename `RenderThread`; cek
   trace `turbo_set`/`sched_turbo_nice_set`; uji task profile CPU dan
   threadgroup move (tracepoint `cgroup_attach_task`).
4. VIP: baca default `enable_tt_vip` (harus 2), tulis 0/1/2/3, uji SBE
   `set_deplist_vip=1`/`sbe_consistency_policy`, VVIP, Binder VIP/UCLAMP,
   `set_td`/`set_tgd`/`set_vvtd`, dan VVIP Task Turbo (`turbo_vvip_set`);
   mode 1 untuk Binder VIP/TGD, mode 2 untuk `set_vvtd`/VVIP.
5. Loom/opsional: `/sys/kernel/game/loom_*`, `loom_enable_by_process`,
   `update_win_pid_status`, dan `/dev/trans_sched` (known limitation).
6. Binder/freeze: transaksi bersarang, thread mati, freeze/thaw Hiber, dan
   stress workqueue uclamp (KASAN bila tersedia).

### Batas bukti D6

Semua temuan D6 berasal dari analisa statis (source, diff donor, objek build,
simbol/disassembly modul stock, DTB/DTBO, dan userspace vendor/ODM stock),
serta log boot D5, lalu diverifikasi pada build `7.3.5` LTS: build penuh,
Single Boot standar + KernelSU, audit statis, dan **8/8 ABI lokal** PASS.
**Boot perangkat D6 PASS (boot-only, varian KernelSU, bukti dmesg; log
4,055–51,55 dtk)**, tetapi **uji fungsional D6 belum dilakukan**. Kandidat
D6.1-1/D6.2-4 memerlukan stress khusus (pause dengan RT/DL dan task exit saat
workqueue uclamp); pemicu tidak muncul pada boot-only D5/D6. Segmen log D6
dimulai pukul 4,055 dtk sehingga baris first-stage paling awal tidak tercakup.
Partisi
system/product/framework stock tidak diekstrak lengkap, sehingga pemanggil
`enable_tt_vip`/`loom_init`/`set_loom_enable_by_pid` dari framework belum
dapat dipastikan; `task_turbo_v.ko` stock ber-KMI 6.12 dan tidak dapat dimuat
di 7.3. `ws/common` bersih berbeda dari `single-d6b/common` yang dipakai build
(patch integrasi 7.3), sehingga ketersediaan hook diverifikasi dari
`Module.symvers` build.

## D7 Display, MDP/MML, video, dan kamera

**Implementasi selesai 16 Desember 2026: 13 kandidat (1 P1, 6 P2, 6 P3)
diterapkan dalam 13 commit atomik (10 device, 3 vendor).** Analisa
membandingkan source lokal `7.3.5` LTS (awal device `dadc8751e94e`, vendor
`edd0f40f9536`, pin `01edf3f5566f`, build `single-d6b`) terhadap donor Samsung
MT6835 6.18.21 (`aef3e66c196f`) dan modul stock SP20 (`4a74bdd85d3f`),
memakai daftar 502 modul, `modules.load`/`single_boot_batch.load`, DTB/DTBO
stock, sumber dan disassembly modul stock, serta diff source. Hasil akhir:
device `6f6effe0c2f7`, vendor `38c8dd314b5d`. Build penuh, Single Boot standar
+ KernelSU, audit statis, dan **8/8 ABI lokal** lulus; **boot perangkat D7
PASS (boot-only, varian KernelSU, bukti dmesg)**; uji fungsional D7 belum
dilakukan.

**Ringkasan hasil:**

- **P1 (UAF race VCodec) sudah ditutup.** `mtk_vdec_deinit_work()` kini
  menunggu worker melepas `ctx->worker_lock` setelah `flush_dec_work(INIT)`,
  sehingga close cepat tidak membebaskan `ctx` saat worker masih di
  `mutex_unlock()` (D7.3-1).
- **P2 sudah diterapkan.** DRM menolak `pa_base` nol pada tabel PQ proxy
  (D7.1-1); MML memakai `ccfg[path->mutex_idx]`/`mutex2_idx` untuk `wait_sof`
  (D7.2-1); MDP mengembalikan error metadata ISP secure dan membersihkan
  buffer (D7.2-2); VENC melepas ref `qprects_dma` (D7.3-2); kamera mengecek
  `vzalloc` request (D7.4-1) dan menserialkan `mtk_cam_power_ctrl_ccu()` dengan
  `ccu_lock` (D7.4-2).
- **P3 sudah diterapkan.** Cek OOM `mode_ext_info` DRM (D7.1-2), perbaikan
  skala `mtk_dsi_recv_cnt()` (D7.1-3), guard `cmdq_group_cb` di
  `cmdq_helper_ext` (D7.2-3), pembulatan ke atas `DP_BANDWIDTH()` MDP (D7.2-4),
  cleanup OOM histogram MML PQ (D7.2-5), dan hint cache-sync vb2 kamera
  (D7.4-4).
- **Fitur donor yang ditolak/tidak aktif tetap di luar patch.** `mtk-vcu.ko`
  tidak dibangun; `cpu_hint_mode`/`mtk_vcodec_set_uclamp` tidak aktif tanpa
  properti DT; HW break VCodec dinonaktifkan; union fence/frame
  submit/retrigger DRM tidak punya pemakai stock; `sink_fmt` kamera mengubah
  ABI; ESD async tidak aktif; OIS `dw9784ois` adalah modul mati tanpa node DT;
  dua node flash adalah dual-source IC; fix sensor/6.18 sudah ada di lokal.

### Implementasi D7

Seluruh 13 kandidat diterapkan pada branch `x6871-android18-7.3`: 10 commit di
repo device (`dadc875`..`6f6effe`) dan 3 commit di repo vendor
(`edd0f40`..`38c8dd3`).

| Kandidat | Commit | Perubahan |
|---|---|---|
| D7.1-1 | `47ad4d8` (device) | `mtk_disp_pq_helper.c`: `disp_pq_get_table_index()` menolak `pa_base == 0` sehingga alamat fisik rendah tidak lolos validasi PQ proxy. |
| D7.1-2 | `5bf8ded` (device) | `mtk_drm_drv.c`: cek outer allocation `total_offset`/`real_te_duration`/`switch_mode_delay` sebelum loop `switch_mode_delay[i]`; cleanup inner failure hanya `j < i`. |
| D7.1-3 | `30169bd` (device) | `mtk_dsi.c`: `mtk_dsi_recv_cnt()` memakai pengali `256` untuk byte panjang respons DSI long-read. |
| D7.2-1 | `f07e28e` (device) | `mtk-mml-core.c`: `command_make()` memakai `&ccfg[path->mutex_idx]` dan `&ccfg[path->mutex2_idx]` untuk `wait_sof`. |
| D7.2-2 | `88324ed` (device) | `mdp_common.c`/`.h`: error `fill_isp_meta`, `fd_to_handle`, dan `init_secure_id` dikembalikan ke caller; buffer ISP dibersihkan dan pointer di-null; legacy `cmdq_mdp_setup_sec()` ikut mengecek hasil. |
| D7.2-3 | `1f3e546` (device) | `cmdq_helper_ext.c`: guard `!cmdq_group_cb` pada registrasi dispatch, track task, dan error reset callback. |
| D7.2-4 | `94795fe` (device) | `mdp_common.c`: `DP_BANDWIDTH()` membulatkan sisa pembagian ke atas. |
| D7.2-5 | `1717a73` (device) | `mtk-mml-pq-core.c`: cek OOM empat buffer histogram dan cleanup gabungan frame_data/histogram. |
| D7.3-1 | `94ee93c` (device) | `mtk_vcodec_dec.c`: barrier `mutex_lock/unlock(&ctx->worker_lock)` setelah `flush_dec_work(VCODEC_WORK_INIT)`. |
| D7.3-2 | `6f6effe` (device) | `mtk_vcodec_enc.c`: `vb2ops_venc_buf_finish()` melepas dan mengosongkan `frm_buf.qprects_dma`. |
| D7.4-1 | `8403214` (vendor) | `mtk_cam.c`: `mtk_cam_req_alloc()` mengembalikan NULL bila `vzalloc(sizeof(*cam_req))` gagal. |
| D7.4-2 | `64a371d` (vendor) | `mtk_cam.h`/`mtk_cam.c`: tambah `ccu_lock`, init di `mtk_cam_master_bind()`, lock/unlock di `mtk_cam_power_ctrl_ccu()`. |
| D7.4-4 | `38c8dd3` (vendor) | `mtk_cam_vb2-dma-contig.c`: simpan `vb2_buffer *vb`, hormati `skip_cache_sync_on_prepare`/`finish`. |

**Build/audit D7 (16 Desember 2026):** `full-lts` + `single-d7` pada pin LTS
`01edf3f5566f`; device `6f6effe0c2f7`, vendor `38c8dd314b5d` (`dirty=0`);
kernel `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID
`4579d7cc72decb40608807df1b4a0fb78907af39`. `502` modul dalam `414` modul
berurutan dependensi; `452` objek OOT AArch64 (`425` nama unik), GKI `90` +
MGK `16` + OOT `416`; `502` `.ko` lulus verifikasi simbol/CRC (`22.789`
simbol, `0` unresolved, `0` CRC mismatch); first-stage `165` (+1 trigger),
recovery `215`, batch `316`, late `17`; initramfs `103,55 MiB` raw,
`25.386.868` B zst; `Image` `70.324.736` B, `Image.lz4` `46.623.850` B.
Audit statis: `3/3` pemeriksaan private struct/header (`vb2_dc_buf`, `0`
redefinisi, `ack_headers.bzl` `110` entri), KCFI build penuh `99` pasangan
(`92` langsung, `0` mismatch) dan audit lokal `92` pasangan (`0` mismatch),
`72/72` unit test, `check-firmware.py`/`check-defer.py` PASS. **8/8 ABI lokal
PASS**: `18.060` ekspor, `3.964` cakupan lokal (`2.888` KMI + `1.076` X6871),
`0` CRC mismatch, `0` non-KMI; `candidate.stg` `dabdd8e0…` **identik** D6
(`short.txt` kosong, allowlist tetap `1.076`). ABI resmi **NOT RUN**; build
independen bersih M5.6 masih terbuka.

**Boot D7 (16 Desember 2026, bukti dmesg):** varian KernelSU; Build ID
`4579d7cc72decb40608807df1b4a0fb78907af39` dan kernel
`7.3.5-android18-0-g01edf3f5566f-dirty-4k` cocok dengan `single-d7`.
`sys.boot_completed=1` pertama 31,155 dtk, `KernelSU: on_boot_completed!`
31,364 dtk, `bootanim` dihentikan 30,792 dtk; `NetBpfLoad: success.`
14,492 dtk dan `netd1shot` exit 0 14,550 dtk. `single_boot_modload` mencatat
stage1 `loaded=316 existed=0 failed=0 stashed=17` dan stage2
`loaded=17 existed=0 failed=0`. Tidak ada panic, Oops, kernel BUG, hung task,
IOMMU fault, `sbe_kthread`, atau `AppInit1`; 2 `Call trace` adalah
`conninfra` BT `pwr_on callback is not back` (baseline D6) dan stack
`page allocation failure` order:0 `SatelliteAccess` 63,162 dtk (direct
reclaim/swap, `Tainted: G W OE`, tidak fatal). VCodec `/dev/video3` dan
`/dev/video4` terdaftar; error probe `vdec_gcon`/`venc_gcon` `-22` identik
baseline D6. Log mencakup 3,17–83,87 dtk dengan `log_buf_len=2m`, sehingga
awal ±3,17 dtk tidak tercakup. Varian standar belum diuji terpisah.

### Jalur aktif dan bukti D7

| Subsistem | Bukti aktif di X6871 |
|---|---|
| DRM/display | `mediatek_drm_v1.ko`, `mtk_panel_ext.ko`, `panel-rm69220-vdo-x6871.ko` di `modules.load`; DT `dispsys_config@14000000` = `mediatek,mt6895-disp`; Iris5 aktif; panel memakai RM69220 VDO/Iris. |
| MML/MDP | `mtk-mml.ko`, `mtk-mml-mt6895.ko`, `mdp_drv_mt6895.ko` dimuat; path MML MT6895 memuat `MML_MMLSYS` dan `MML_MUTEX`; MDP `CMDQ_SECURE_PATH_SUPPORT` aktif dan ioctl `cmdq_mdp_handle_sec_setup()` dipanggil dari `mdp_ioctl_ex.c:905`. |
| VCodec | `mtk-vcodec-{common,dec,enc,sys-api}.ko` dan `vcp.ko` dimuat; **tidak ada `mtk-vcu.ko`**; log boot D5 mencatat `decoder registered as /dev/video3`, `encoder registered as /dev/video4`, `vdec_vcp_ipi_send()`, `venc_vcp_ipi_send()`. |
| Kamera | `mtk-cam-isp.ko`, `mtk-cam-plat-mt6895.ko`, `mtk_imgsys_*.ko`, `camera_dpe_isp70.ko`, `camera_eeprom_v4l2.ko`, `mtk_aie_71.ko`, `imgsensor.ko`, `camera_af_media.ko` dimuat lewat batch; DT node `imgsys_fw`, `aie`, `camera_camsys_ccu`, `camsv1..4`, `mtk_composite_v4l2_2` ada. |
| Sensor/OIS/flash | `s5khm6sx`, `gc32e1`, `gc02m3`, `gc02m3macro` adalah empat node `mediatek,imgsensor`; `flashlight.ko`, `ocp81375_v4l2.ko`, `sgm37864_v4l2.ko` dimuat; OIS aktual lewat SensorHub/SCP `dw9828`. |

### D7.1 Display dan DRM

| ID | Modul dan berkas | Perubahan dan bukti | P | Keputusan |
|---|---|---|---|---|
| D7.1-1 | `mediatek_drm_v1.ko` · `drivers/gpu/drm/mediatek/mediatek_v2/v1/mtk_disp_pq_helper.c:510-547` | `disp_pq_get_table_index()` tidak menolak `pa_base == 0`; `tuning_pa_table` kosong untuk DITHER/C3D/ODDMR_OD dapat cocok dengan `pa 0x4..0xffc`, sehingga `disp_pq_tuning_pa_valid()` meloloskan alamat fisik rendah. Donor menambah `if (!pa_base) return -1;`; stock `disp_pq_tuning_pa_valid` (`0x1b3e8c`) memeriksa `pa & 0xfffff000` sebelum pencocokan. `MTK_PQ_PROXY_IOCTL` (`mtk_drm_drv.c:10626`, flags `0`) dapat `ioremap/readl` atau `cmdq_pkt_write` alamat rendah. | **P2** | **Terima** (validasi input) |
| D7.1-2 | `mediatek_drm_v1.ko` · `drivers/gpu/drm/mediatek/mediatek_v2/v1/mtk_drm_drv.c:9002-9031` | `mtk_drm_get_mode_ext_info_ioctl()` memakai `switch_mode_delay[i]` sebelum memeriksa `!switch_mode_delay`; jika `kcalloc` outer gagal (OOM), terjadi NULL deref. Cleanup error donor juga membatasi `for (j = 0; j < i; j++)`. | **P3** | **Terima** (hardening OOM) |
| D7.1-3 | `mediatek_drm_v1.ko` · `drivers/gpu/drm/mediatek/mediatek_v2/v1/mtk_dsi.c:8034` | `mtk_dsi_recv_cnt()` menghitung panjang long-read `read_data[1] + read_data[2] * 16`; donor memakai `* 256`; stock `mtk_dsi_recv_cnt` (`0x10604c`) memakai `ldurh` 16-bit little-endian (`data[1] + data[2] * 256`). Hanya berbeda bila panjang respons >255 byte; MT6895 tidak set `support_512byte_rx` dan pemanggil normal <=16 byte. | **P3** | **Terima (laten)** |

Ditahan: **D7.1-4** (`mtk_dsi_vdo_timing_change()` memakai `else if` sehingga
melewatkan HFP saat bit `MODE_DSI_CLK` aktif; belum ada bukti kombinasi
`MODE_DSI_CLK|MODE_DSI_HFP` di X6871) dan **D7.1-5** (`mtk_crtc_gce_flush()`
menunggu mode-switch tanpa timeout setelah `wait_event_interruptible`; perlu
bukti sinyal saat mode switch). Ditolak/known limitation: union fence/frame
submit/retrigger/`MSG_QUEUE`/`PKT_POOL` tanpa pemakai stock; perubahan
C3D/WDMA/CWB donor tidak boleh menimpa fix X6871 `ac19f94d5e3e` dan
`536205472255`; `platform/mtk_drm_6835.c` tidak dipakai MT6895; perubahan
`mtk_mipi_tx` hanya untuk mt6873/mt6858; hook Iris dipertahankan; partial
update default off; ESD async tidak aktif (`esd_check_enable=0`); gap ATA/factory
panel adalah perilaku stock-only; `DISP_PM_CHECK` refcount leak tidak punya
pemanggil aktif.

### D7.2 MML dan MDP legacy

| ID | Modul dan berkas | Perubahan dan bukti | P | Keputusan |
|---|---|---|---|---|
| D7.2-1 | `mtk-mml.ko` · `drivers/gpu/drm/mediatek/mml/mtk-mml-core.c:588,590,607,609` | `command_make()` memakai `&ccfg[i]` untuk `wait_sof`; setelah loop tile, `i == path->node_cnt` sehingga bukan `path->mutex_idx`/`mutex2_idx`. `mutex_wait_sof()` (`mtk-mml-mutex.c:279-296`) membaca `ccfg->pipe`; pada pipe 1/dual-pipe atau `mutex2` ini memakai `task->pkts[]`/`cfg->path[]` yang salah. Donor memakai `&ccfg[path->mutex_idx]` dan `&ccfg[path->mutex2_idx]`. | **P2** | **Terima** |
| D7.2-2 | `mdp_drv_mt6895.ko` · `drivers/misc/mediatek/mdp/mdp_common.c:1220-1265,1445-1560,1566-1618` | Jalur secure ISP metadata mengabaikan error `copy_from_user` (`cmdq_mdp_fill_isp_meta()` tetap `void`), error `dma_buf_get()` pada `cmdq_mdp_cmdqSecIspMeta_fd_to_handle()` dan `cmdq_mdp_init_secure_id()`, serta error caller di `cmdq_mdp_handle_sec_setup()` (`:1512-1515`, `:1541`). Donor mengembalikan `-EFAULT`/`-EINVAL` dan membebaskan buffer; aktif lewat ioctl `mdp_ioctl_ex.c:905` dan `CMDQ_SECURE_PATH_SUPPORT`. | **P2** | **Terima** |
| D7.2-3 | `mdp_drv_mt6895.ko` · `drivers/misc/mediatek/mdp/cmdq_helper_ext.c:317-365` | `cmdqCoreRegisterDispatchModCB()`, `cmdqCoreRegisterTrackTaskCB()`, dan `cmdqCoreRegisterErrorResetCB()` langsung memakai `cmdq_group_cb[engGroup]` tanpa cek NULL; donor menambah guard `!cmdq_group_cb` (sibling D4.1-F di `cmdq_helper_inf.c`). Urutan normal aman karena `cmdq_core_initialize()` lebih dulu; guard melindungi alokasi gagal/registrasi dini. | **P3** | **Terima** |
| D7.2-4 | `mdp_drv_mt6895.ko` · `drivers/misc/mediatek/mdp/mdp_common.c:98-110` | Makro `DP_BANDWIDTH()` memotong hasil `div_u64(numerator, denominator)` ke bawah; donor menambah `if (numerator % denominator != 0) bandwidth++`. Dipakai update PMQOS MDP/ISP (`:2998`, `:3032`, `:3300`, `:3326`); dampak kecil (<1 MB/s per hitungan) tetapi arah pembulatan benar. | **P3** | **Terima** |
| D7.2-5 | `mtk-mml.ko` · `drivers/gpu/drm/mediatek/mml/mtk-mml-pq-core.c:324-340` | `mml_pq_task_create()` mengalokasikan empat buffer histogram (`pipe0_hist`/`pipe1_hist` AAL dan HDR) tanpa cek NULL dan tanpa cleanup gabungan; donor menambah cek per alokasi serta label `err_cleanup_hist`. Hanya OOM, tetapi jalur gagal dapat NULL deref/leak. | **P3** | **Terima** |

Ditahan/ditolak: `translate_engine_rdma()` donor yang menolak engine invalid
(lokal fallback RDMA0; belum ada bukti pemanggil mengirim engine invalid);
refactor lock `cmdq_mdp_consume_handle()`; fix cache sync M2M 6.18 sudah ada di
lokal; fitur MML auto-guest/ADL/AUX dan perubahan MML PQ pool donor tidak
punya pemakai X6871; fix off-by-one MDP `63388444bc46` dipertahankan.

### D7.3 VCodec, JPEG, dan AIE

| ID | Modul dan berkas | Perubahan dan bukti | P | Keputusan |
|---|---|---|---|---|
| D7.3-1 | `mtk-vcodec-dec.ko` · `drivers/media/platform/mtk-vcodec/mtk_vcodec_dec.c:2341-2356,303-309,4709-4720` | Worker INIT memanggil `complete_all(&work->done)` sebelum `mutex_unlock(&ctx->worker_lock)`; `mtk_vdec_deinit_work()` hanya `flush_dec_work(INIT)` lalu `vdec_if_deinit`/`kfree(ctx)`. Close cepat setelah init dapat membebaskan `ctx` saat worker masih menulis lock (UAF). Donor menambah `mutex_lock/unlock(&ctx->worker_lock)` setelah flush (`:2454-2464`). Aktif di VCP (`/dev/video3`). | **P1** | **Terima** |
| D7.3-2 | `mtk-vcodec-enc.ko` · `drivers/media/platform/mtk-vcodec/mtk_vcodec_enc.c:2351-2369,2205-2208,2801-2885` | `qprects_dma` diambil dengan `dma_buf_get()` + `mtk_vcodec_dma_attach_map()` lalu disimpan di `frm_buf`; qbuf berikutnya mereset pointer tanpa `dma_buf_put()`, dan `vb2ops_venc_buf_finish()` tidak melepas `qprects_dma`. Donor menambah cleanup `dma_buf_put(qprects_dma)` (`:3036-3041`). Dipicu metadata `METADATA_ROI_QPOFFSET_RECTS` lewat fd di VENC VCP (`/dev/video4`). | **P2** | **Terima** |

Ditahan: **D7.3-3** slice fence VCP (lokal `mtk_vcodec_util.c:693` memakai
`dma_resv_add_fence()` dengan `dma_fence_array` tanpa
`dma_resv_reserve_fences()`, dan `slice_count` tidak pernah diisi di
`mtk_vcodec_dec.c:5143-5157`; donor menambah `mtk_vcodec_add_fence()` serta
handler `SLICE_DONE_ISR`, tetapi enum/struct IPI VCP donor berbeda dari
`vcp.img` stock sehingga harus ABI-aware); **D7.3-4** static
`v4l2_event` pada jalur error (race data diagnostik). Ditolak/tidak aktif:
`mtk-vcu.ko` tidak dibangun dan `cpu_hint_mode`/`mtk_vcodec_set_uclamp` tidak
aktif karena DTBO tidak punya `vdec/venc-cpu-hint-mode`; fix unit `usec` HW
break tidak aktif (`mtk_vdec_hw_break()` dikomentari di
`mtk_vcodec_dec_pm.c:641`, DTB `venc-disable-hw-break = <1>`); fitur IPI/ABI
donor (`batch`, VGO boost, `meta_size[]`, timestamp, slice BS) tidak disalin;
refactor `enc_sem`/`pw_cnt` ditunda sampai ada bukti unbalanced power/suspend.
AIE/JPEG/imgsys/driver kamera non-ISP tidak menunjukkan kandidat aktif; fix
6.18 yang sudah ada (DPE/AIE `v4l2_fh`, `cam_cal` X6871/OIS) tidak diusulkan
ulang.

### D7.4 Framework kamera dan imgsys

| ID | Modul dan berkas | Perubahan dan bukti | P | Keputusan |
|---|---|---|---|---|
| D7.4-1 | `mtk-cam-isp.ko` · `mtkcam/camsys/isp7_1/cam/mtk_cam.c:3848-3857` | `mtk_cam_req_alloc()` memanggil `vzalloc(sizeof(*cam_req))` lalu langsung `spin_lock_init()`/`mutex_init()` tanpa cek NULL; donor menambah `if (WARN_ON(!cam_req)) return NULL;` (`:3866-3878`). Stock SP20 juga punya guard (`0x46b2c`, `cbz`). Aktif via `.req_alloc` (`:4071`) dan request API; OOM pada alokasi request besar (stock ±2,6 MB) memicu NULL deref/panic. | **P2** | **Terima** |
| D7.4-2 | `mtk-cam-isp.ko` · `mtkcam/camsys/isp7_1/cam/mtk_cam.c:6420-6468` | `mtk_cam_power_ctrl_ccu()` menjalankan `rproc_get_by_phandle`, `rproc_boot/shutdown`, dan `regulator_enable/disable` tanpa `ccu_lock`; donor menambah `struct mutex ccu_lock` (`mtk_cam.h:506`), lock/unlock (`:6445-6493`), dan init (`:7898`). Aktif lewat node `camera_camsys_ccu` dan start/stop ctx (`:6550,6748,6919`). Stock juga tanpa lock; race dua context/start-stop cepat. | **P2** | **Terima (uji konkurensi)** |
| D7.4-4 | `mtk-cam-isp.ko` · `mtkcam/camsys/isp7_1/cam/mtk_cam_vb2-dma-contig.c:22-43,98-118` | `mtk_cam_vb2_prepare()`/`finish()` selalu `dma_sync_sgtable_for_*`; donor menyimpan `struct vb2_buffer *vb` dan melewati sync bila `skip_cache_sync_on_prepare`/`finish` (`:42,99-124`). Stock SP20 juga memeriksa bit flag tersebut (`0x47230`/`0x47288`); vb2 7.3 menyetel flag untuk DMABUF dan `V4L2_BUF_FLAG_NO_CACHE_*`. | **P3** | **Terima** |

Ditahan: **D7.4-3** `mtk_cam_ctx_stream_off()` memeriksa/membersihkan
`ctx->streaming` di luar lock dan baru membersihkannya setelah
`mtk_ctx_watchdog_stop()` (`:7506-7525`); donor membersihkan di dalam lock
sebelum watchdog stop (`:7534-7549`). Watchdog aktif, tetapi stock juga
late-clear dan pemicu race belum direproduksi. **D7.4-5**
`camera_af_media` probe error path memakai `devm_kzalloc` lalu `kfree`
(`lens/vcm/v4l2/media/mtk-composite.c:165-243`); donor tidak memiliki modul
ini, stock SP20 juga berpola sama, jadi inherited/known limitation.
Ditolak: `src_pad_idx` uninitialized di stagger/HDR (keempat sensor X6871
`hdr_type = 0`, tidak ada mode HDR); `sink_fmt` pointer donor (ABI inline field
X6871 dipertahankan); lock debugfs `mtk_cam-debug.c`; DAPC disable HSF;
perubahan `cam_cal`/`imgsys`/`mtk-dpe`/`mtk-aie` hanya forward-decl/debug/guard
dan fix 6.18 sudah ada; `rproc_get_by_phandle` leak CCU juga ada di donor/stock.

### D7.5 Imgsensor, OIS, dan flash

**Tidak ada kandidat yang diterima.** `dw9784ois.ko` di stock ODM adalah modul
mati: DTBO/base DTB tidak punya node `dw9784`/`dw9784_ois`/`camera_tele_ois`/
`cam2_oisvdd`, userspace stock tidak mereferensikan `/dev/dw9784_ois`, dan OIS
X6871 aktual berjalan lewat SensorHub/SCP `dw9828`; branch 6.18 juga tidak
memiliki `dw9784ois`. Dua node flash (`ocp81375_v4l2@63` dan
`sgm37864_v4l2@64`) adalah dual-source IC dengan `part=0/1` dan port terpisah,
bukan konflik. `i2c_table_cntinuburst_write()` di
`imgsensor/src-v4l2/adaptor-subdrv-ctrl.c` adalah dead code tanpa pemanggil;
sensor wajib memakai `i2c_table_write()`. Fix 6.18 untuk `s5khm6sx`, `gc02m3`,
`cam_cal`, dan OIS X6871 sudah diwarisi di 7.3. Kandidat lemah **D7.5-1**
(`gc32e1`/`gc02m3*` mengubah `frame_length` tanpa memperbarui
`frame_length_rg`, sedangkan donor menambah update serupa di imx481/imx586)
ditahan sampai ada verifikasi live.

### Rencana uji perangkat D7

Kandidat D7 sudah dipatch dan lulus build penuh, Single Boot, audit statis,
8/8 ABI lokal, serta **boot perangkat D7 PASS (boot-only, varian KernelSU,
bukti dmesg)**; **uji fungsional D7 belum dilakukan**. Checklist ini menjadi
panduan regresi dan dilonggarkan sesuai kebijakan global 16 Desember 2026:

1. Display: boot ke home, brightness, refresh-rate switch, layar mati/nyala,
   rotasi, MML PQ/dual-pipe, dan validasi `MTK_PQ_PROXY_IOCTL` menolak alamat
   rendah (bila jalur izin tersedia).
2. MML/MDP: playback full-screen/HDR, mode dual-pipe, secure video/Widevine
   (jalur metadata secure MDP), dan pemantauan CMDQ timeout/bandwidth.
3. VCodec: buka-tutup decoder berulang cepat (D7.3-1), rekam video dengan
   metadata ROI QP offset (D7.3-2), low-latency/slice hanya setelah D7.3-3
   diverifikasi ABI-aware; cek refcount dma-buf/`qprects_dma`.
4. Kamera: buka/tutup dan start/stop dua context bersamaan (D7.4-2), foto,
   video, ganti sensor, fokus, flash, dan OIS SensorHub; cek request OOM dan
   hint cache DMABUF/no-cache.
5. Sensor/OIS/flash: verifikasi OIS lewat SensorHub/SCP dan pemilihan flash
   dual-source; tidak diharapkan node `dw9784`.

### Batas bukti D7

Semua temuan D7 berasal dari analisa statis (diff source lokal/donor, build
`single-d6b`, `modules.load`/`single_boot_batch.load`, DTB/DTBO stock, serta
simbol/disassembly modul stock SP20). Kandidat sudah diverifikasi pada build
`7.3.5` LTS: build penuh, Single Boot standar + KernelSU, audit statis, dan
**8/8 ABI lokal** PASS (`candidate.stg` identik D6). **Boot perangkat D7 PASS
(boot-only, varian KernelSU, bukti dmesg)**; **uji fungsional D7 belum
dilakukan**. Satu warning pasca-boot `SatelliteAccess: page allocation
failure: order:0` (63,16 dtk, direct reclaim/swap, tidak fatal) perlu
dipantau bila berulang. Pemicu OOM, race close/stream-off, secure MDP,
metadata ROI, dan PQ proxy belum direproduksi di perangkat. Donor
adalah snapshot MT6835 6.18.21 (SoC berbeda); fitur/platform/ABI donor tidak
boleh dianggap bug X6871. Pesan boot yang juga ada di string stock (mis.
MML AAL/HDR/TDSHP IRQ, probe `vcodec_gcon`, format default imgsys,
`__pm_stay_awake(fail)` imgsensor) tidak dijadikan temuan.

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
sesuai syarat [verifikasi 7.3](../../7.3/build/audit.md#verifikasi-lokal-m54).

## Kriteria selesai dan keputusan backport

1. **Sebelum port**, catat pin, pemanggil aktif, kondisi pemicu, hasil
   pembanding, dan cara mengulang uji. Gunakan varian Single Boot dan
   firmware yang sama. Pisahkan satu perubahan perilaku per commit.
2. **Untuk setiap checkpoint yang mengubah kode**, ikuti
   [alur modul](../../../experiment/7.3/MODULES.md), perbarui pin dan tree,
   lalu periksa build full, modpost, dependensi, CRC, layout, KCFI, serta
   paket boot dan recovery. Wajib lulus
   [ABI lokal 8/8](../../7.3/build/audit.md#verifikasi-lokal-m54) sebelum uji perangkat.
   Jangan mengubah allowlist `x6871.raw` untuk meloloskan kandidat; perubahan
   allowlist harus ditinjau dan di-commit tersendiri.
3. **Setelah uji**, catat bukti dan alasan keputusan di
   [`TRACKER.md`](TRACKER-HISTORY.md) serta hasil perangkat di [`STATUS.md`](BUILD-HISTORY.md).
   Terima hanya perubahan yang manfaatnya terbukti tanpa regresi. Batalkan
   perubahan yang gagal. Kandidat yang menunggu bukti tetap terbuka sampai
   ada keputusan eksplisit untuk menerima atau melewatinya.
4. **Sesudah semua D1–D8 ditutup**, ulangi
   [build independen bersih](https://github.com/ramabondanp/x6871-kernel-manifest/blob/41ac67f7291de2203c12f41cac054fef650607a4/docs/7.3/BUILD.md#build-independen-m56) untuk seri
   akhir dan verifikasi regresi gabungan. Ikuti [`PLAN.md`](../../7.3/PLAN.md) untuk
   syarat stabilisasi dan rilis publik.
5. **Baru setelah itu**, pertimbangkan backport ke 6.18-lts. Pilih per
   commit berdasarkan kebutuhan nyata pada cabang stabil, dependensi, dan
   risiko. Jika disetujui, adaptasikan terhadap API 6.18 dan jalankan
   build, audit ABI, dan uji perangkat 6.18 secara terpisah.
