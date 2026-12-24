<!-- SPDX-License-Identifier: GPL-2.0-only -->

> **Arsip 6.18 dari manifest `5041e860d73f`.** Hasil uji dan petunjuk di bawah
> berlaku pada saat pencatatan. Lihat [status aktif](../../6.18/STATUS.md),
> [diagnosis regresi](../../6.18/TRACKER.md) dan [panduan build](../../6.18/guides/BUILD.md).

# Status Eksekusi Port 6.18

Diperbarui: 2026-12-16 (UTC)

> Dokumen ini adalah **sumber tunggal status uji perangkat terkini, checklist item belum terverifikasi, dan MD5 build terbaru** untuk port 6.18 (dokumen lain merujuk ke sini tanpa menduplikasi status uji).

- Analisis akar masalah, bukti log, commit fix, dan *known limitation*: [`TRACKER.md`](TRACKER-HISTORY.md)
- Arsip audit statis commit modul OOT (`P0`–`P2`, P3 ditutup, dan batch pasca-hang): [`COMMIT-AUDIT.md`](COMMIT-AUDIT.md)
- Syarat SELinux `firmware_load` untuk boot sistem 6.18: [`SELINUX-6.18.md`](../../6.18/guides/SELINUX.md)
- Kronologi bringup `test1`–`test13` dan analisa yang sudah ditutup: [`BRINGUP-LOG.md`](BRINGUP-LOG.md)
- Arsip riwayat build & uji `6.18.65`–`6.18.66` (25 November–6 Desember 2026): [`TEST-HISTORY.md`](TEST-HISTORY.md)

## Status Uji Terkini & Image Rujukan

- **Kebijakan verifikasi fungsional (global, 16 Desember 2026):** verifikasi
  fungsional fitur/perangkat 6.18-lts dilonggarkan/ditunda sampai muncul bug
  yang benar-benar terasa. Boot, build, audit statis, dan verifikasi ABI lokal
  tetap wajib; checklist uji di bawah tetap menjadi panduan regresi saat bug
  ditemukan dan status yang belum diuji dicatat eksplisit.
- **6.18-lts (`6.18.67`, KMI 6 build GKI lokal — jalur utama: Single `boot.img`):**
  dipakai sebagai perangkat harian oleh maintainer. **Single `boot.img`**
  (`boot-single-6.18-lts-rama982.img`, metode `initramfs_last` + loader 2-fase)
  menjadi **jalur utama `6.18-lts`**, sedangkan set **5 image** (`vendor_boot`
  + DLKM) dipertahankan sebagai **legacy/fallback** (untuk `6.12`, GKI resmi,
  atau bringup awal kernel major berikutnya). Tiga hari pemakaian sejak fix
  (30 November–3 Desember 2026) tanpa hang senyap berulang meskipun perangkat
  di-reboot lebih dari 10 kali dari TWRP; akar masalah pasti hang 29 November
  belum dibuktikan. Build yang dipakai dalam periode: `6.18.65` build
  **`ce7029e8c275`** (SensorHub v10 `0ef1be65910c`), single-boot v2
  `6.18.66` **`89065264eb5cf7ea55c36dec65927d46`** (**PASS fresh boot live
  Wi-Fi/BT & TWRP**), dan single-boot Iris5 Tahap 2 v3 `6.18.66`
  **`9f8f31aa7471d1f9e79a2f84f2e492f0`** (**PASS uji reboot live ADB**).
  Profil manifest `local_manifest-6.18-lts.xml` kini menunjuk ke
  `3a182c7628ca` (`6.18.67`, KMI 6) dengan satu patch SHA-gated
  `patches/common-6.18-selinux-firmware-load-compat.patch` (menghasilkan
  `8c68c7fdb2f2`; fix `blk_finish_plug()` sudah masuk upstream sejak `6.18.66`
  melalui `b459d8fc7a59e`). Single-boot `6.18.67` varian KernelSU telah
  lulus **boot Android dan akses root** di X6871. Varian standar, TWRP pada
  build ini, dan set 5-image legacy lengkap masih menunggu uji perangkat.
- **Arsip 6.12 (`x6871-android16-6.12`, frozen):** branch `6.12` dibekukan
  tanpa pemeliharaan/backport lanjutan pada commit `701c96fc8584` / vendor
  `422b53f` (compile test `user` PASS 9 Desember 2026, belum diuji ulang di
  perangkat). Seluruh panduan build/flash dan status terakhirnya dipindahkan
  ke [`docs/archive/6.12/BUILD-AND-FLASH.md`](../6.12/BUILD-AND-FLASH.md).

Untuk audit source, baseline manifest `41aeda93ea4c` dibandingkan dengan
`common` `8c68c7fdb2f2`, repo modul perangkat `c1ed0ff6192ab`, dan repo
modul vendor `277ebdd3672a`. Tes host allowlist Kleaf (5), profil kamera
vendor (3), urutan daftar modul manifest (3), dan audit private struct (3/3)
lulus. Build, repack, dan uji boot untuk HEAD kedua repo modul belum dijalankan
dalam audit ini.

Verifikasi ulang staging image rujukan mencatat 8/8 KMI/ABI pada 502 modul.
Pemindaian KCFI terhadap `vmlinux` single-boot dan 502 modul itu menemukan 0
mismatch dari 90 pasangan, dengan 2 nama tanpa pasangan dan satu modul
`ufs-mediatek-mod.ko` tidak terpindai. Image rujukan memakai commit dari
`.buildinfo`.

Audit skrip memvalidasi ulang staging legacy dari hasil build X6871 yang
tersedia. Kedua daftar muat cocok persis dengan profil perangkat (165
first-stage dan 215 recovery, dari 221 modul). Pada uji Single Boot,
staging yang lengkap lulus 8/8 KMI/ABI dan repack host. Daftar Fase 2 kosong
ditolak sebelum image atau `.buildinfo` ditulis. Lima tes manifest lulus.
Repack set 5-image penuh, build HEAD modul, dan uji boot perangkat belum
dijalankan dalam audit ini. Lihat [temuan skrip](TRACKER-HISTORY.md#516-audit-skrip-build-dan-repack-x6871).

Audit profil berikutnya berhasil mengemas `vendor_dlkm` dan `odm_dlkm`
dari staging build yang sama. Kedua hashtree lulus verifikasi AVB dan ukuran
image cocok dengan profil perangkat (24.551.424 B dan 4.206.592 B). Verifier
strict lulus 8/8 untuk 488 modul dari kedua direktori DLKM dan staging
recovery. Pengujian ini belum mengemas ulang `vendor_boot.img` dengan
OrangeFox, membangun ulang HEAD modul, atau menguji boot perangkat.
Lihat [audit profil](TRACKER-HISTORY.md#517-audit-manifest-patch-dan-profil-x6871).

| Set build | Peran | Artefak & MD5 | Verifikasi build |
|---|---|---|---|
| `6.18.67-android17-6-g8c68c7fdb2f2-rama982-4k` (kernel `c1ed0ff6192ab`, vendor `277ebdd3672a`, manifest `bf33825831f4`, 10 Des 2026) | **Single Boot untuk uji HEAD modul** | `boot-single-6.18-lts-rama982.img`: `fabdfbf341795137446cead5cfa0cf2c` (64 MiB, ramdisk 0 B, 502 modul, 317 Fase 1, 16 Fase 2)<br>`boot-single-6.18-lts-rama982-kernelsu.img`: `499f94efb6eb05bf9489897a7f0aec8c` (64 MiB, ramdisk 499.069 B) | Build bersih `user` dan GKI lulus. `imgsensor.ko` memuat registrasi keempat sensor wajib dan `CONFIG_TRAN_CAM_CAL_X6871=y` aktif. Paritas `vmlinux.symvers` dan sertifikat X.509, KMI/ABI strict 8/8, AVB, serta audit private struct 3/3 lulus. KCFI 0 mismatch dari 90 pasangan, 2 nama tanpa pasangan, dan `ufs-mediatek-mod.ko` tidak terpindai. Varian KernelSU lulus AVB dan memakai payload kernel identik. Ramdisk berasal dari image `2da2d8accc4dde781307f323d7af67c7`. Hasil KMI/ABI 8/8 mencakup 502 modul single-boot. `kernelsu.ko` di ramdisk tidak menyediakan CRC impor yang dapat diperiksa. **Uji ADB 10 Des 2026:** MD5 `boot_a` cocok dengan image KernelSU, `sys.boot_completed=1`, `vendor.all.modules.ready=1`, SELinux `Enforcing`, 506 modul termuat, dan `su -c id` melaporkan `uid=0(root)` dengan `context=u:r:ksu:s0`. Layanan kamera melaporkan 5 perangkat kamera. Wi-Fi aktif tanpa koneksi dan Bluetooth mati saat diperiksa. Log kernel yang tersedia sejak `t=53,2 s` tidak memuat Oops, panic, UBSAN, KCFI failure, Unknown symbol, atau WARNING CPU. **Boot varian standar, TWRP, koneksi Wi-Fi/Bluetooth, dan pengambilan gambar belum diuji.** |
| `6.18.67-android17-6-g8c68c7fdb2f2-rama982-4k` (`951bec5` + vendor `07ca4b9`, 10 Des 2026) | **Single Boot Image `64 MiB` (`3a182c7628ca`, Linux `6.18.67`, refactor Fase 2b ekstraksi lapisan `soc/mt6895`: `mt6895_modules.bzl`, `soc/mt6895.config`, `devices/soc/mt6895/`) — compile/ABI/KCFI PASS, belum diuji boot di perangkat** | `boot-single-6.18-lts-rama982.img`: `08a378c1abf9d96111928cefaf59b3c0` (`67.108.864` B / `64 MiB` tepat `boot_a`, `Image.lz4` `44.092.176` B / `42 MiB`, `Image` uncompressed `66.750.976` B / `63 MiB`; `502` `.ko`: `165+1` first-stage, `215` recovery, `317` Fase 1, `16` Fase 2) | `vmlinux.symvers` (`9.857` simbol) & `certs/signing_key.x509` 100% byte-identical dengan Kleaf sebelum & sesudah relink, `8/8` `verify-kmi-abi.py --strict-vermagic --single-boot-dir` (`502` modul, `10.049` simbol ABI, `0` unresolved/`0` CRC mismatch), `3/3` `check-private-structs.py`, `scan-cfi-tracepoints.py` (`97` pasang, `0` mismatch), `avbtool verify_image` PASS, `0` warning baru, `kernel_dirty_files=0`, `vendor_modules_dirty_files=0`; **belum diuji boot di perangkat** |
| `6.18.67-android17-6-g8c68c7fdb2f2-rama982-4k` (`5b6806c` + vendor `07ca4b9`, 10 Des 2026) | **Single Boot Image `64 MiB` (`3a182c7628ca`, Linux `6.18.67`, refactor multi-device Fase 0–2: config berlapis, `TARGET_DEVICE` registry, guard Kconfig, loader `single_boot_dlkm`) — compile/ABI/KCFI PASS, belum diuji boot di perangkat** | `boot-single-6.18-lts-rama982.img`: `a05b1165ea7a58da78672802b110fb92` (`67.108.864` B / `64 MiB` tepat `boot_a`, `Image.lz4` `44.094.334` B / `42 MiB`, `Image` uncompressed `66.816.512` B / `63 MiB`; `502` `.ko`: `165+1` first-stage, `215` recovery, `317` Fase 1, `16` Fase 2) | `vmlinux.symvers` (`9.857` simbol) & `certs/signing_key.x509` 100% byte-identical dengan Kleaf sebelum & sesudah relink, `8/8` `verify-kmi-abi.py --strict-vermagic --single-boot-dir` (`502` modul, `10.049` simbol ABI, `0` unresolved/`0` CRC mismatch), `3/3` `check-private-structs.py`, `scan-cfi-tracepoints.py` (`97` pasang, `0` mismatch), `avbtool verify_image` PASS, `0` warning baru, `kernel_dirty_files=0`, `vendor_modules_dirty_files=0`; **belum diuji boot di perangkat** |
| `6.18.67-android17-6-g8c68c7fdb2f2-rama982-4k` (`5e4eccc2` + vendor `6ed2725`, 8 Des 2026) | **Single Boot Image `64 MiB` (`3a182c7628ca`, Linux `6.18.67`, Iris5 Tahap 2 v3 `5e4eccc2`) — compile/ABI/KCFI PASS, belum diuji boot di perangkat** | `boot-single-6.18-lts-rama982.img`: `3fb8e05544c439001c3ad04943dd7d10` (`67.108.864` B / `64 MiB` tepat `boot_a`, `Image.lz4` `44.096.069` B / `42 MiB`, `Image` uncompressed `66.816.512` B / `63 MiB`; `502` `.ko`: `165+1` first-stage, `215` recovery, `317` Fase 1, `16` Fase 2)<br>`boot-single-6.18-lts-rama982-kernelsu.img`: `370aea8eb52fd5935d4ab6d0c5ae8b5a` (`67.108.864` B, ramdisk `499.069` B) | `vmlinux.symvers` (`9.857` simbol) & `certs/signing_key.x509` 100% byte-identical dengan Kleaf sebelum & sesudah relink, `8/8` `verify-kmi-abi.py --strict-vermagic --single-boot-dir` (`502` modul, `10.049` simbol ABI, `0` unresolved/`0` CRC mismatch), `3/3` `check-private-structs.py`, `scan-cfi-tracepoints.py` (`90` pasang, `0` mismatch), `avbtool verify_image` PASS, `kernel_dirty_files=0`; **belum diuji boot di perangkat; set 5 image legacy `6.18.67` dan branch `6.12` belum dibangun** |
| `6.18.66-android17-6-g2b579a354616-rama982-4k` (`5e4eccc2` + vendor `6ed2725`, 6 Des 2026) | **Single Boot Image `64 MiB` (Pixelworks Iris5 Tahap 2 v3: I2C boot preload paritas stock `5e4eccc2`) — PASS uji reboot live ADB (bebas glitch *boot animation*, `0` `WARNING: CPU`, `0` error I2C/CMDQ)** | `boot-single-6.18-lts-rama982.img`: `68a15cc90c64980d87d579093a46938f` (`67.108.864` B / `64 MiB` tepat `boot_a`, `Image.lz4` `44.065.200` B / `42 MiB`, `Image` uncompressed `66.746.880` B; `502` `.ko`: `165+1` first-stage, `215` recovery, `317` Fase 1, `16` Fase 2)<br>`boot-single-6.18-lts-rama982-kernelsu.img`: `9f8f31aa7471d1f9e79a2f84f2e492f0` (`67.108.864` B, ramdisk `499.069` B) | `8/8` `verify-kmi-abi.py --strict-vermagic --single-boot-dir` (`502` modul, `10.030` simbol ABI, `0` unresolved/`0` CRC mismatch), `3/3` `check-private-structs.py`, `avbtool verify_image` PASS, `0` warning baru, `kernel_dirty_files=0`; **uji reboot live ADB (6 Des 2026, `boot_a` `9f8f31aa7471d1f9e79a2f84f2e492f0`, SELinux `Enforcing`)**: **bebas glitch saat *boot animation*** (konfirmasi visual pengguna), `507` modul (`0` Oops/panic/`WARNING: CPU`/UBSAN/KCFI), `iris_send_cont_splash enter i2c preload` PASS di background (`chip version: 0x6935, chip id: 0x1`, `enter PT 1 us, light up 983509 us, exit PT 0 us`, `0` error I2C, `power down other domains` + `power down mipi`), `abyp status gpio: 1`, HAL `IRIS_LOG_SERV`/`IRIS_LOG_IO` aktif; **fitur userspace XOS Display/Video Enhancement/MEMC/HDR & boot TWRP pada v3 belum diuji; backport `6.12` (`d304c6d8`) belum dibangun** |
| `6.18.66-android17-6-g2b579a354616-rama982-4k` (`0ef1be65910c` + vendor `0f7a30c`, 2 Des 2026) | **Single Boot Image `64 MiB` v2 (jalur utama harian — PASS uji fresh boot live Wi-Fi/BT & TWRP)** | `boot-single-6.18-lts-rama982.img`: `89065264eb5cf7ea55c36dec65927d46` (`67.108.864` B / `64 MiB` tepat `boot_a`, `Image.lz4` `44.324.372` B / `42,3 MiB` + `~21,7 MiB` headroom KernelSU; `Image` uncompressed `67.009.024` B; `539` `.ko`: `165+1` first-stage, `215` recovery, `317` Fase 1, `16` Fase 2) | `vmlinux.symvers` (`9.836` simbol) & `certs/signing_key.x509` 100% byte-identical dengan Kleaf, `0` unresolved/`0` CRC mismatch (`15.658` simbol, `539` `.ko`), `0` mismatch KCFI (`97` pasang), `avbtool verify_image` PASS; **uji fresh boot live ADB (2 Des 2026)**: `stage1 done: loaded=317 failed=0` (`1287 ms`), `stage2 starting after 127 ms (/vendor/firmware ready, sb=0xe0f5e1e2)` (`6 ms` pasca `/vendor` erofs mount), `stage2 done: loaded=16 failed=0` (`312 ms`), `507` modul aktif, `0` error `conninfra.cfg`/`Get conf fail`, Bluetooth `State: ON` (`crashed 0 times`) & Wi-Fi (`wlan0`) langsung normal sejak fresh boot; **uji TWRP/Recovery PASS** (laporan pengguna, 5 Des 2026; [`SINGLE-BOOT-PLAN.md`](SINGLE-BOOT-PLAN.md)) |

**Item terbuka, belum terverifikasi penuh, atau di-skip:**

Sejak keputusan global 16 Desember 2026, verifikasi fungsional pada daftar ini
dilonggarkan/ditunda sampai muncul bug yang benar-benar terasa; item dengan
gejala nyata tetap ditindaklanjuti dan dicatat buktinya.

- **Foto post-processing intermiten hitam (`s5khm6sx_mipi_raw` `6ed2725` /
  `6.12` `422b53f` + `mtk-mml` `ea5ef71e55c9` / `6.12` `c6da71519460`):**
  kedua perbaikan paritas stock sudah live pada single-boot
  `boot-single-6.18-lts-rama982.img` (`74b946598b03409e488fc94563fc1444`,
  `8/8` `verify-kmi-abi.py --strict-vermagic`, `3/3`
  `check-private-structs.py`, `0` warning baru). **Uji live awal (laporan
  pengguna, 6 Desember 2026): boot PASS dan gejala foto hitam belum muncul.**
  Karena gejala sebelumnya bersifat intermiten dan belum sempat terekam log
  ADB, pemantauan pemakaian kamera berlanjut dan perlu tangkapan
  `dmesg`/`logcat` bila gejala berulang (`6.12` belum dibangun;
  [`TRACKER.md` §5.15](TRACKER-HISTORY.md#515-foto-post-processing-intermiten-hitam-s5khm6sx_mipi_raw--mtk-mml)).

- **SuperCharge TFCP/RFC 45W (`a61bedecd305`..`750173b998c9`, backport `6.12`
  `4454becdd918`..`e9eadd402e74` belum dibangun):** keempat perbaikan lintas
  modul (`tc_hl7139a`, `tc_tfcp_ta`, `pca_tfcp_ta`, `tc_pep50` + `tc_charger`)
  sudah live di build single-boot `boot-single-6.18-lts-rama982.img`
  (`b8d8b3d9ecc093cc2548263daa3e603e`, `kernel_commit` `750173b9` + vendor
  `0f7a30c`) dan lulus `8/8` `verify-kmi-abi.py` serta `3/3`
  `check-private-structs.py`. **Uji PD/PPS 68 W (5 Desember 2026): terukur
  ~22 W, di bawah stock (>30 W)**; penyebab terkonfirmasi `chg_speed=MID`
  (`tpcb_curlmt_1` level 14 @45 °C → `ita=2000 mA`). Menulis `1:1` ke
  `/sys/devices/platform/charger/chgspeed_ctl` menaikkan daya ke ~30 W
  (`tpcb_curlmt_0` level 13 @45 °C → `ita=3600 mA`). Perbaikan permanen
  mengikuti jalur stock `persist.sys.mutilelvel.charge=1`/service, bukan
  mengubah default thermal kernel. **Validasi charger ori 45 W TFCP
  ditunda/di-skip sementara** karena identitas adaptor uji belum dikonfirmasi,
  sehingga status TFCP tetap belum PASS/FAIL
  ([`TRACKER.md` §5.13](TRACKER-HISTORY.md#513-supercharge-tfcprfc-45w-gagal-terdeteksi--pengisian-lambat)).

- **Akar masalah hang senyap 29 November (`ce7029e8c275`):** rekurensi tidak
  teramati selama tiga hari pemakaian (30 November–3 Desember 2026) dan >10
  reboot TWRP, tetapi penyebab pasti hang `39m22s` pada
  `2b0728cc9b7b5ff1f6603fa4cb990dc7` belum dibuktikan dan uptime kontinu
  tidak diukur karena reboot
  ([`TRACKER.md` §5.10](TRACKER-HISTORY.md#510-stabilitas-hang-senyap-29-november-2026)).
- **Verifikasi `dmesg` boot awal `spmi-mtk-pmif` & `tc_gauge` (`ce7029e8c275`):**
  kedua fix (`efe9fd0a24e5`, `c57b6faadd68`) sudah masuk build harian, tetapi
  tangkapan `dmesg` detik-detik awal boot belum diambil pasca-flash.
- **Display C3D dual-pipe & Pixelworks Iris5 (`ac19f94d5e3e`, `175efc9f11d7`, `afc58bba`, `0e998e1d`, `f17506b9`, `e64168c3`, `e7ec4acf`, `4fee4081`, `ca490228`, `5e4eccc2`):**
  boot & PQ normal di pemakaian harian, tetapi *half tint* kembali muncul
  sekali pada **sisi kiri** layar saat *boot animation* pasca reboot dari
  TWRP (6 Desember 2026; normal kembali setelah 1× screen off/on). Audit
  stock mengungkap bahwa chip fisik **Pixelworks Iris5 (`0x6935`)** aktif di
  DTBO stock (`fragment@19`/`45`, `ro.odm.transsion.pixelworks.support=1`).
  **Tahap 2 v2 (`ca490228`)** sudah **PASS uji live ADB** (`boot_a`
  `239be9babae3ebc3079ce46fd05af1a7`: `0` `WARNING: CPU`, `0` timeout CMDQ
  screen-off `55 us`, wake `36,4 ms`, HAL `IRIS_LOG_SERV`/`IRIS_LOG_IO`
  aktif), namun uji reboot mengungkap glitch sekilas saat *boot animation*
  karena `iris_send_cont_splash()` masih keluar ABYP lewat MIPI VDO→CMD.
  **Tahap 2 v3 (`5e4eccc2`, backport `6.12` `d304c6d8` belum dibangun)**
  sudah **PASS uji reboot live ADB** (`boot_a`
  `9f8f31aa7471d1f9e79a2f84f2e492f0`, `8/8` `verify-kmi-abi.py`, `3/3`
  `check-private-structs.py`): **bebas glitch saat *boot animation***,
  `iris_send_cont_splash enter i2c preload` selesai mulus di background
  (`enter PT 1 us, light up 983509 us, exit PT 0 us`, `0` error I2C, `0`
  `WARNING: CPU`). Sisa verifikasi: uji fitur userspace XOS Display/Video
  Enhancement/MEMC/HDR, pemantauan *half tint* pasca reboot TWRP, dan boot
  TWRP pada v3 ([`IRIS-RE.md`](IRIS-RE.md)).
- **Touch `report_rate_switch=1`:** pengukuran terpisah recovery report rate
  pasca sleep/wake belum dijalankan.
- **`tranhalconfig` (terbuka, userspace/SELinux):** `222` AVC & `audit_lost:
  21` ([`TRACKER.md` §5.5](TRACKER-HISTORY.md#55-tranhalconfig--userspacesepolicy)).
- **Patch kernel `firmware_load` (6.18-lts):** bypass penuh untuk pembacaan
  firmware kernel dan fallback loader **PASS boot normal** pada
  `6.18.65-android17-6-g15b092a2c7fb-rama982-4k` (laporan pengguna,
  1 Desember 2026). Pemeriksaan `dmesg` khusus `mali_csffw`/`haptic_ram`
  belum dilampirkan; AVC userspace lain tetap terpisah.
- **SensorHub Transsion, CWB ALS, Elliptic Proximity, CAM_CAL OTP & OIS (`964a8422777a`..`bc0a9b5e493d`, vendor `8e261b8`..`5233535`):**
  uji live v3–v7 (`vendor_boot` `72042d23b9b2f82b193ea639131abc4e`,
  `vendor_dlkm` v7 `0fe650472def6b0c523e07854453c8b1`) **PASS** untuk
  enumerasi 25 sensor, capture CWB RGB live, IPI `cmd = 12`/`13`, kompensasi
  OLED ALS (`32–35 lux` stabil), 2x siklus Doze/AOD (`underrun_cnt=0`),
  **`Elliptic Proximity` (`AP 80`)** (`/dev/elliptic0`, `0` `Unsupport mixer
  ctl`, event nyata `5.00` ↔ `0.00` terverifikasi di `dumpsys sensorservice`
  dan uji manual), pembacaan penuh **CAM_CAL OTP (`X6871_CAM_CAL_QUERY` +
  `X6871_CAM_CAL_READ` `ret=0x0` untuk `3A_GAIN` / `SHADING_TABLE` /
  `PDAF`, `0` `ERR_NO_PDAF`)**, serta **OIS OTP `0xc0306911` + `dw9828`
  (`AP 73`, `gyro_gain_x=12035, gyro_gain_y=11409`, `2.421` event / `~250 Hz`
  saat preview) + SCP `700 MHz`**.
  Uji live & uji otomatis ADB v8 (`b6cc7bc0b92c` + `bc0a9b5e493d`,
  `vendor_boot_a` `ac34755c981d8fa00bbef99e0dd19ee6`, `vendor_dlkm_a`
  `c0544c18606b40952b2be869bc56c81f`, `odm_dlkm_a`
  `06ff802d6247f783706b1ef7847cca12`) **PASS di device** untuk boot penuh
  (`506` modul, `25` hardware sensor, `0` UBSAN/Oops/`hung_task`/EMIMPU/
  MIUMPU/`rcu_preempt`), `/proc/rgb_screeninfo` mode `0666` (`-rw-rw-rw-`,
  baca non-root OK, `0` AVC `proc_rgb_screeninfo`), verifikasi kanal murni
  R/G/B (`bl=4095`: `5:232:38:4` / `5:71:239:33` / `5:65:45:245`), siklus
  layar mati penuh (`Display State=OFF`, `brightness=0` → `5:0:0:0`) → AOD
  (`Dozing`, `5:1:1:1`) → bangun penuh (`Awake`, `5:13:10:8`), serta Camera
  Foto + Video otomatis (`afState=2` `isFocused=1`, OIS OTP `12035`/`11409`,
  SCP `175 → 700 → 175 MHz`, foto `237.399` B JPEG & video `16` MB MP4
  bersih tanpa hang stream-off).
  Sisa uji terbuka: penilaian subjektif/genggam tangan pengguna atas
  **kecepatan fokus PDAF/AF dan stabilisasi fisik OIS** di Camera, serta
  *deep suspend* penuh (`Asleep`) tanpa kabel USB.
  Lihat [`TRACKER.md` §5.11](TRACKER-HISTORY.md#511-sensorhub-transsion--hasil-uji-live-dan-gap-porting)
  dan [`SENSORHUB-PLAN.md` (arsip)](SENSORHUB-PLAN.md).
- **SensorHub hardening v10 (`14239d347358`, `0866ffd4ec29`, `0ef1be65910c`):**
  **PASS live parsial (2 Des 2026).** `/proc/tran_sensor_stats` dan
  `/proc/hf_manager_stats` aktif; HWC ioctl valid `ret=0`, length invalid
  `-EINVAL`; state monitor init/poll/stop/destroy `ret=0` dengan
  `type=5 state=1`; CWB `active=1`, `cwb_rgb_tx`/`brightness_tx` sukses tanpa
  fail; `dmesg` tanpa `cmdq_sec_pkt_wait_complete`, `hung_task`, `UBSAN`,
  `Oops`, `invalid cwb`, atau `WARNING: CPU`. `nv_store=3` tetapi
  `nv_restore=0` karena SCP recovery belum dipicu; fallback CWB gagal
  registrasi juga belum diuji. Setelah SCP recovery, `dmesg` harus memuat
  `transceiver restored 3 NV block(s) type=5`.
- **Observasi `WARNING: CPU` non-SensorHub saat uji kamera:**
  - *(v3)* `mtk_ccd_remoteproc` (`__file_ref_put_badval` saat
    `mtk_cam_ctx_stream_off` pasca `mtk_ctx_watchdog_stop: complete timeout`)
    dan `scheduler` (`deactivate_task`/`dequeue_task_rt` di
    `drain_rq_cpu_stop` / `migration/2`) — `0` kemunculan saat uji v8.
  - *(v8, transisi Foto → Video)* `mtk_cam_vb2_buf_prepare+0x1c0/0x1d4
    [mtk_cam_isp]` (`videobuf2-core.h:1231` `WARN_ON_ONCE` setelah `plane
    size is too small:15122432<24000000`; `vb2_set_plane_payload()` meng-clamp
    aman dan perekaman Video tetap berhasil).
  Detail ada di [`TRACKER.md` §5.11](TRACKER-HISTORY.md#511-sensorhub-transsion--hasil-uji-live-dan-gap-porting).
- **Known limitation / skip:** ADSP (`disabled` di DTB stock) dan wrapper
  `fpsgo`/`trans_sched` (tanpa source). Catatan log TEE/Widevine ditutup
  sebagai non-isu kernel karena perangkat uji memakai modul root
  `TEESimulator` ([`TRACKER.md` §5.7](TRACKER-HISTORY.md#57-teewidevine--bukan-isu-kernel-dipengaruhi-modul-teesimulator)).

## Status Subsistem Saat Ini

| Subsistem / Area | Status | Keterangan |
|---|---|---|
| Boot GKI 6.18 + TWRP (touch Goodix & vibrator) | **PASS di device** | Memakai policy TWRP `kernel` permissive di `vendor_boot` (`test12`/`test13-clean`) |
| Boot Android + SELinux `firmware_load` | **PASS di device (patch kernel lts)** | Boot normal dengan `6.18.65-android17-6-g15b092a2c7fb-rama982-4k` tanpa patch policy `system`/`vendor`; patch melewati `firmware_load` untuk firmware kernel dan fallback loader ([SELINUX-6.18.md](../../6.18/guides/SELINUX.md)) |
| Single Boot Image (`initramfs_last` + 2-fase DLKM) | **PASS fresh boot live & TWRP (jalur utama `6.18-lts`)** | Metode standar built-in `initramfs_last` (`ramdisk_size = 0`, `64 MiB` padding `boot_a`, `zstd -19 -T0`, fix `path_on_real_fs()` `89065264eb5cf7ea55c36dec65927d46`): `stage1` `317` & `stage2` `16` (`sb=0xe0f5e1e2`, `127 ms`) `0 failed`, `507` modul aktif, `0` error `conninfra.cfg`/`Get conf fail`, Wi-Fi & BT langsung normal sejak fresh boot, serta **TWRP/Recovery PASS** (laporan pengguna, 5 Des 2026; [SINGLE-BOOT-PLAN.md](SINGLE-BOOT-PLAN.md)) |
| Wi-Fi & Bluetooth (`conninfra`) | **PASS di device** | Berfungsi setelah allow `connsys_vendor_file` (`firmware_load`) |
| Audio (`mt6895-mt6368`, FS1599) | **PASS di device** | Fix 17 link DPCM dua arah di `mt6895-mt6368.c`; speaker & amplifier aktif |
| Touch (`gt9916_common` + `adaptive-ts`) | **PASS di device** | `~352–354 Hz` (`getevent -lt`), `/proc/report_rate_switch`, `/proc/tp_report_rate_switch`, `/proc/border_suppression`, `/dev/tppolldrv`, `vendor.hardware.trantp-service`, dan `charger mode in/out` + `resume restore charger mode` PASS (`004169f83006`..`80f4abf529e2`, `0` error kirim); recovery sleep/wake pada `report_rate_switch=1` belum diukur terpisah |
| APU IOMMU + MIUMPU/RCU stall | **PASS di device** | `mtk_iommu_hw_program()` saat resume RCX (`6ebc4934a74a`) + hook stage-1; `0` `[MIUMPU]srinfo_r 3`, `EMIMPU`, maupun RCU stall di `6.18.65` |
| Video V4L2/H.264/VENC, Kamera & AIE | **PASS di device (pemantauan intermiten foto hitam berlanjut)** | `priv == NULL` (`050d89c`/`41f442c`/`29ba44c`), AIE `96f4120` (`STREAM STOP` bersih), kamera `s5khm6sx_mipi_raw`, flashlight `ocp81375_v4l2`, VENC `1920x1080@30fps` PASS (`0` Oops/`MTK_V4L2_ERR`), dan orientasi makro/depth `gc02m3*` (`0f7a30c`) PASS di perangkat (3 Des 2026). Fix paritas stock `s5khm6sx` + `mtk-mml` (`6ed2725` + `ea5ef71e55c9`, `74b946598b03409e488fc94563fc1444`) **boot PASS dan belum muncul foto hitam** (laporan pengguna, 6 Des 2026); pemantauan jangka panjang berlanjut |
| Thermal LVTS (`soc_temp_lvts`) | **PASS di device** | Tabel 25 sensor stock (`cbabf0ea8c34`); `0` `Failed to register lvts tz`, `40` thermal zone aktif (`soc_max` `59.5°C` -> `72.6°C`; `apu2` `No data available` saat idle; `camera0..4` belum didaftarkan `imgsensor`) |
| DPE `v4l2_fh` & CMDQ `vote mminfra` | **PASS di device** | `b83dca0` (`0` `v4l2_open` WARN, `[DPE]DPE open`/`release` bersih) & `a71cfd2` (`0` `vote mminfra on err`) |
| Video VP8 / VP9 / AV1 | **PASS di device** | `213a184315ef` + `a719a23cee6d` + `ac2e63fe0411` (`VDEC_VP8 = 5`); VP9 (`25` sesi s.d. `1080x1920`), VP8 720p (`c2.mtk.vpx.decoder`, 120/120 frame, `132.0 fps`), dan AV1 720p/1080p (`c2.mtk.av1.decoder`, 120/120 frame, `228.0 / 110.5 fps`) PASS (`0` error) |
| Display dual-pipe (`mediatek_drm_v1` & `panel-rm69220`) | **C3D boot PASS; fix panel PASS (10+ reboot TWRP tanpa half-tint)** | C3D (`ac19f94d5e3e` / `b0786849b492`) boot `6.18.65` PASS (`0` `skip flip`/`SRAM config`/`flush failed`); fix `panel-rm69220` pasca reboot TWRP (`175efc9f11d7` / `175263d9b928`) terverifikasi pada 10+ reboot dari TWRP tanpa layar setengah hijau/biru (laporan pengguna, 3 Desember 2026) |
| Error minor kernel | **4 fixed (2 PASS, 2 belum dicek `dmesg`); 9 skip** | `kthread_run_worker()` (`7d92fc24ce41`) & `/proc/mtk_typec` (`112de113630b`) PASS; `spmi-mtk-pmif` (`efe9fd0a24e5`) & `tc_gauge` (`c57b6faadd68`) masuk `ce7029e8c275`, belum dicek di `dmesg` boot awal; 9 item lain paritas stock/userspace |
| Stabilitas jangka panjang | **Fix terpasang (`ce7029e8c275`); 3 hari tanpa hang & >10 reboot TWRP** | Hang senyap 29 November 2026 (`39m22s`) pada build `gc985884f48da`; 4 fix scheduler/`task_turbo` (`6fbdc0abdbe2`..`ce7029e8c275`) sudah dibuild (`8/8` KMI/ABI). Tiga hari pemakaian (30 November–3 Desember 2026) tanpa hang berulang meski >10 reboot TWRP; akar masalah pasti belum dibuktikan dan uptime kontinu tidak diukur ([TRACKER §5.10](TRACKER-HISTORY.md#510-stabilitas-hang-senyap-29-november-2026)) |
| SensorHub Transsion (`hf_manager`, brightness sync, NV restore, CWB, OIS, ultrasound) | **CWB R/G/B + `bl=0` + ALS OLED + `Elliptic Proximity` + CAM_CAL OTP + OIS `dw9828`/`700 MHz` + hardening v10 PASS live parsial; sisa uji fisik fokus/OIS, deep suspend, & restore NV pasca SCP recovery** | Uji live v3–v8 (`02eb46721357`..`bc0a9b5e493d`, vendor `5233535`) & hardening v10 (`0ef1be65910c`, vendor `0f7a30c`, `vendor_boot` `aaaec5e73459a4cef91f59b1435a81af`, `vendor_dlkm` `9af8c5da91e3bbaed9fd09681f00d50d`): `25` h/w sensor, CWB RGB murni R/G/B (`5:232:38:4` / `5:71:239:33` / `5:65:45:245`), siklus layar mati `bl=0` (`5:0:0:0`) → AOD → bangun, `/proc/rgb_screeninfo` `0666`, **`Elliptic Proximity` PASS** (`/dev/elliptic0`, `5.00` ↔ `0.00`), **`X6871_CAM_CAL_READ` PASS** (`ret=0x0` untuk `3A_GAIN`/`SHADING_TABLE`/`PDAF`), **OIS OTP & `dw9828` PASS** (`12035`/`11409`, `~250 Hz`, SCP `700 MHz`), serta v10 `/proc/tran_sensor_stats`, `/proc/hf_manager_stats`, HWC ioctl valid/invalid, dan state monitor PASS (`nv_store=3`, `nv_restore=0` belum dipicu SCP recovery) ([`TRACKER.md` §5.11](TRACKER-HISTORY.md#511-sensorhub-transsion--hasil-uji-live-dan-gap-porting)) |
| `tranhalconfig` | **Terbuka (userspace)** | Service/sepolicy vendor belum aktif (`222` AVC di `dmesg`, `audit_lost: 21`) |
| ADSP / `fpsgo`/`trans_sched` / TEE Widevine | **Known limitation / skip** | ADSP disabled di DTB stock (`total 0` core; early boot `t=5.77s` mencatat 1x `adsp_system_bootup fail ret(-14)` + 80x `invalid cid` lalu berhenti); `trans_sched`/`fpsgo` wrapper tanpa source; TEE/Widevine stack kernel aktif dan log error berasal dari modul root `TEESimulator`/non-kernel (ditutup) |

## Riwayat Build & Uji Sebelumnya

Riwayat tabel build `6.18.65`–`6.18.66` dan catatan uji terverifikasi periode
25 November–5 Desember 2026 diarsipkan di
[`TEST-HISTORY.md`](TEST-HISTORY.md).

## Ringkasan Fase

| Fase | Status | Catatan |
|---|---|---|
| 0 — Manifest, branch, workspace | **Selesai** | Workspace 6.18 terisolasi dari baseline 6.12 (`local_manifest-6.18.xml`) |
| 1 — Kleaf/MGK + device tree 6.18 | **Selesai** | Kernel `6.18.32` (`android17-6.18-2026-09_r13`), target `mgk_64_k618` |
| 2 — Codemod API 6.13–6.18 | **Selesai** | Build penuh 546 `.ko` berhasil |
| 3 — Milestone `vendor_boot` | **Selesai** | 221 modul (tanpa `mkp.ko`), `emi-mpu-hook-v1.ko` di stage-1 |
| Gerbang boot #1 | **Lulus** | TWRP PASS (touch + vibrator); boot sistem PASS setelah patch SELinux; Wi-Fi/BT PASS |
| 4 — DLKM berat | **Selesai** | Sched, Mali, WLAN, cam/vcodec/audio |
| 5 — Repack + verifier 8 gerbang | **Selesai** | 8/8 PASS, 488 modul runtime (`221` + `210` + `57`) |

## Komposisi Build & Verifikasi 8 Gerbang

- **Target build:** `//kernel_device_modules-6.18:mgk_64_k618_customer_modules_install.user`
- **Staging penuh:** `549` `.ko` pada v5 (`380` device OOT + `39` vendor OOT + `130` GKI, termasuk `elliptic-ultrasound.ko`); `548` `.ko` (`547` unik) pada pin `6.18-lts` `c22205f6c5bc` v0–v4; `547` `.ko` (`129` GKI) pada set uji live `g39d19ad1a460`; `546` `.ko` (`128` GKI) pada baseline `r13`
- **Single Boot `6.18.67` rujukan:** `502` berkas `.ko` setelah
  deduplikasi dan pemangkasan modul di luar daftar muat serta dependensinya.
- **Set 5-image legacy:** 488 entri modul dari profil X6871 = **221**
  `vendor_boot` + **210** `vendor_dlkm` + **57** `odm_dlkm`. Modul GKI
  pada partisi `system_dlkm` dihitung terpisah.
- **Verifier (`tools/verify-kmi-abi.py --kver 6.18`):** **8/8 PASS** pada kedua profil (0 mismatch CRC, 0 impor `vmlinux` non-KMI, 0 kolisi `CONFIG_MODULE_SIG_PROTECT`, 0 unresolved symbol):
  - Baseline default `r13` (`6.18.32-android17-5-gecdaacc9a0ee-4k`, KMI 5): `abi.stg` `9.593` simbol.
  - Profil uji `6.18-lts` (KMI 6): `abi.stg` `10.049` simbol pada pin `3a182c7628ca` (`6.18.67`, `g8c68c7fdb2f2`), `10.030` simbol pada pin `8822b8a9b90c` (`6.18.66`, `g2b579a354616`), `9.877` simbol pada pin `c22205f6c5bc` (`6.18.65`, `gc985884f48da`/`g15b092a2c7fb`), dan `9.843` simbol pada set teruji live penuh awal (`g39d19ad1a460`).

## Perintah kerja

Untuk panduan lengkap lingkungan, repack, dan konfigurasi overlay berlapis
(`mtk_6.18_oot.config`, `transsion_common.config`, `soc/mt6895.config`,
`devices/x6871.config`), lihat [`BUILD.md`](../../6.18/guides/BUILD.md).

```bash
cd "$HOME/x6871-6.18/ws"

# build profil utama 6.18-lts (modul + GKI lokal; KVER default 6.18)
OUT_DIR="$PWD/out_bazel_6.18_lts" \
  "$HOME/x6871-kernel-manifest/build.sh" user
OUT_DIR="$PWD/out_bazel_6.18_lts" \
  "$HOME/x6871-kernel-manifest/build.sh" gki

# kemas single boot.img (jalur utama, 64 MiB) beserta verifikasi 8 gerbang
"$HOME/x6871-kernel-manifest/tools/build-single-boot.sh" \
  --verify --out "$HOME/x6871-out/boot-single-6.18-lts-rama982.img"

# verifikasi akhir 8 gerbang (mandiri untuk single-boot, tanpa repack 5-image)
cd "$HOME/x6871-kernel-manifest"
./tools/verify-kmi-abi.py --strict-vermagic \
  --ws "$HOME/x6871-6.18/ws" \
  --out-dir "$HOME/x6871-6.18/ws/out_bazel_6.18_lts" \
  --single-boot-dir "$HOME/tmp/single-boot-work/stage/rd/lib/modules"
```

## Catatan risiko

- `mtk_6.18_oot.config` menonaktifkan simbol config yang **namanya dipakai bersama**
  Kconfig in-tree dan OOT (`clk-*`, `pinctrl-*`). Target OOT tetap dibangun
  karena tidak memakai `kconfig`/`defconfig`, namun setiap perubahan config wajib
  melewati 8 gerbang `verify-kmi-abi.py` dan uji boot.
- Jangan pernah mencampur image KMI 6 (6.12) dengan image 6.18.
- `kernel-6.18` / `common` **tidak boleh diedit** untuk adaptasi modul; seluruh
  adaptasi berada di device modules, vendor modules, atau overlay manifest
  (pengecualian sementara hanya untuk profil uji `6.18-lts`: `setup.sh`
  menerapkan satu patch SHA-gated
  `patches/common-6.18-selinux-firmware-load-compat.patch`).
- Profil `6.18-lts` memakai patch kernel `firmware_load` agar policy Android 16
  tidak perlu diubah; kernel 6.18 lain tetap memerlukan patch policy
  ([`SELINUX-6.18.md`](../../6.18/guides/SELINUX.md)).

## Dokumen 6.18 terkait

- [`TRACKER.md`](TRACKER-HISTORY.md) — analisis akar masalah, bukti log, commit fix, dan *known limitation*
- [`SENSORHUB-RE.md`](SENSORHUB-RE.md) — hasil analisis RE `sensorhub` Transsion (`mediatek,tran_sensor`) dan kelayakan porting X6871
- [`IRIS-RE.md`](IRIS-RE.md) — hasil analisis RE Pixelworks Iris5 (`X5 Turbo`, `0x6935`) dan strategi penerapan X6871
- [`SINGLE-BOOT-PLAN.md`](SINGLE-BOOT-PLAN.md) — arsitektur & panduan Single Boot Image `6.18-lts` (metode standar built-in `initramfs_last`, loader 2-fase in-kernel, dan batas `preloader`/`lk`)
- [`MULTI-DEVICE-PLAN.md`](MULTI-DEVICE-PLAN.md) — rancangan final arsitektur 4 lapis untuk portabilitas perangkat Transsion lain
- [`SELINUX-6.18.md`](../../6.18/guides/SELINUX.md) — patch policy SELinux `firmware_load`
- [`COMMIT-AUDIT.md`](COMMIT-AUDIT.md) — arsip audit statis commit porting 6.12 & bringup 6.18 pada modul OOT
- [`API-AUDIT.md`](API-AUDIT.md) — arsip audit perubahan semantik API 6.13–6.18 dan scan KCFI
- [`PMX110-REFERENCE.md`](PMX110-REFERENCE.md) — arsip referensi biner `.ko` OPPO PMX110 (MediaTek 6.18, Fase 2)
- [`PLAN-INITIAL.md`](PLAN-INITIAL.md) — arsip rencana awal Fase 0–5
- [`BRINGUP-LOG.md`](BRINGUP-LOG.md) — arsip kronologi bringup `test1`–`test13`, analisa MIUMPU/APU, dan regresi audio DPCM
- [`SENSORHUB-PLAN.md`](SENSORHUB-PLAN.md) — arsip rencana & catatan penerapan bertahap `sensorhub` Transsion (Tahap 1–3, hardening v10)
- [`TEST-HISTORY.md`](TEST-HISTORY.md) — arsip tabel build lama (`6.18.65`–`6.18.66`) dan riwayat uji terverifikasi periode 25 November–5 Desember 2026
