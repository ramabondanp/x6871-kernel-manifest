<!-- SPDX-License-Identifier: GPL-2.0-only -->

> **Arsip saat audit D9.5** · Sumber `4847424`. Status dan instruksi di bawah
> berlaku pada saat pencatatan. Lihat [status aktif](../../7.3/STATUS.md)
> dan [pekerjaan scheduler dan DVFS](SCHED-DVFS-D9.md).

# Status X6871 di Linux 7.3

Diperbarui: 2026-12-17 (UTC)

> Dokumen ini adalah **sumber tunggal status uji perangkat terkini, matriks
> subsistem, dan hash image rujukan** untuk port eksperimen X6871 di Linux 7.3.

- Analisis akar masalah, bukti log, patch kompatibilitas sementara, dan *known limitation*: [`TRACKER.md`](TRACKER-HISTORY.md)
- Panduan build, pengemasan Single Boot, dan verifikasi lokal 8/8: [`BUILD.md`](../../7.3/build/README.md)
- Rencana fase M0–M8, kebijakan ABI lokal, dan syarat promosi: [`PLAN.md`](../../7.3/PLAN.md)
- Arsip kronologi bringup M1–M6.1: [`BRINGUP-LOG.md`](BRINGUP-LOG.md)
- Arsip prosedur milestone M1–M5.5 & PS6: [`BUILD-MILESTONES.md`](BUILD-MILESTONES.md)
- Arsip audit fitur M3.6 & analisis porting awal: [`M3.6-AUDIT.md`](M3.6-AUDIT.md), [`PORTING-ANALYSIS.md`](PORTING-ANALYSIS.md)

## Ringkasan Terkini (7.3.5 LTS Aktif · M6.2+ · Pasca-D7)

- **[D9.1–D9.5 — scheduler dan DVFS](SCHED-DVFS-D9.md#papan-progres).**
  [Pin sumber](../../../experiment/7.3/full.lock) menunjuk device `e81d080fd843`.
  D9.4 memperbaiki deteksi perubahan `UCLAMP_MAX` saat enqueue. Uji
  ekspresi C di host, pemeriksaan struktur privat dan checkpatch lulus.
  Audit D9.5 mempertahankan afinitas cluster MTK dan siklus governor.
  Prediksi satu domain LLC berasal dari DT stock dan model di host.
  Build gabungan dan audit ABI lokal dijadwalkan di D9.6. D9 belum diuji
  di perangkat.
- **P4 — sinkronisasi DSI dan panel.** Image rujukan memakai device
  `8d6751cb875a`. Perubahan FPS dan penulisan panel kini memakai
  [token CABC stock](OVL-UNDERFLOW.md#token-cabc-pada-mt6895).
  Boot KernelSU **PASS**. Siklus layar mati/nyala, perubahan kecerahan
  saat FPS 60↔120 berganti, dan rotasi YouTube tanpa timeout CMDQ,
  underflow OVL, atau timeout fence. Varian standar belum diuji.
  Lihat [hasil uji P4](OVL-UNDERFLOW.md#hasil-uji-perangkat-p4).
- **OVL P2 — pembatasan dump berulang.** Device `920f055211e4`
  mempertahankan perbaikan RPO dan membatasi dump
  lengkap status `0x5` di CRTC0 MT6895. Dalam [simulasi P2](OVL-UNDERFLOW.md#p2-untuk-dump-berulang-pada-mt6895),
  198 laporan status tetap tercatat dan 6 dump lengkap dijalankan.
  Build Single Boot dan audit ABI lokal **8/8 PASS**. Boot KernelSU
  **PASS**. Log rotasi YouTube tanpa underflow OVL atau timeout CMDQ.
  Dua sesi YouTube mencatat tujuh timeout fence Codec2. Dampak pembatas dump
  pada latensi belum terukur. Lihat [hasil uji P2](#image-rujukan).
- **OVL RPO — perbaikan video lanskap** di device `8b266e1a8aa9`.
  Pin kernel dan vendor tetap sama dengan D7.3.
  P0 belum memperbaiki kerusakan video lanskap. Pada dua reproduksi,
  196 dump CMDQ dengan RSZ menunjukkan posisi layer diterapkan dua
  kali. Kandidat mengikuti modul stock MT6895 dengan mempertahankan
  koordinat lokal sebelum scaler. Build Single Boot dan ABI lokal
  **8/8 PASS**. Pada 17 Desember 2026, boot PASS dan video lanskap
  dilaporkan normal (KernelSU, Build ID `bcdfc7f2…`); log perangkat
  mencatat 0 `ovl status error:0x5` dan 0 `frame underflow`. Uji
  berulang dan skenario FPS tetap belum dicatat. Lihat [bukti offset](OVL-UNDERFLOW.md#offset-rpo-pada-mt6895),
  [hasil uji RPO](OVL-UNDERFLOW.md#hasil-uji-perangkat-rpo),
  dan [image rujukan](#image-rujukan).
- **D7.3 untuk uji foto malam** memakai vendor `1ae0e195893c`.
  Perubahan terhadap D7.2 hanya pada `imgsensor`. Pin kernel, device
  dan perilaku cache VB2 tetap sama dengan D7.2.
- **D7.2 KernelSU (attach APU)** — device
  `43badc2a304a`, vendor `752ecfd0d2e4` dan pin kernel tetap
  `01edf3f5566f`. **Boot PASS, pergantian mode kamera PASS** pada uji
  pengguna dengan AI AF bawaan. Lihat
  [analisis APU dan AI AF](TRACKER-HISTORY.md#319-d72-dan-kamera).
- **D7.1 KernelSU** — boot PASS, kamera FAIL dengan pengaturan bawaan.
  Menonaktifkan sementara bantuan AI untuk autofokus memulihkan pergantian
  mode pada perangkat uji. Kualitas fokus belum dinilai.
- **Kebijakan verifikasi fungsional (global, 16 Desember 2026):** verifikasi
  fungsional fitur/perangkat lintas tahap (D1–D8, M7–M8) dilonggarkan/ditunda
  sampai muncul bug yang benar-benar terasa. Boot, build, audit statis, dan
  **8/8 ABI lokal** tetap wajib; checklist uji fungsional tetap tersedia
  sebagai panduan regresi dan status belum diuji dicatat eksplisit.
- **Pin aktif:** AOSP `7.3.5` LTS (`01edf3f5566f`, cabang
  `android18-7.3-lts`), menggantikan `3006a2e4ab01` (`7.3.2`). Kriteria ABI
  lokal aktif memakai ABI build `full` terbaru pada pin + seri patch aktif
  (tanpa dump STG beku penuh) dengan allowlist `x6871.raw` yang ditinjau;
  lihat [`PLAN.md`](../../7.3/PLAN.md#abi-lokal-x6871).
- **Migrasi LTS 7.3.5 + D4:** build penuh, Single Boot standar + KernelSU,
  **8/8 ABI lokal**, dan **boot perangkat PASS (boot-only, varian KernelSU,
  bukti dmesg)**. LTS memuat stable 7.3.3–7.3.5; `common` tetap KMI 0;
  manifest dasar, proyek lain, dan `full.lock` tidak berubah. Rincian di
  [`TRACKER.md`](TRACKER-HISTORY.md#313-migrasi-pin-common-ke-lts).
- **Tahap D2, D3, dan D3.1 selesai di modul:** D2 (9 commit atomik UFS/RPMB,
  Type-C PD/MT6375, MTU3, xHCI, I2C, RTC, Clock — `28368a3`..`e18bd02fd975`),
  D3 (FM `own_lock`, ConnSCP retry bound, RPC/CCMNI IMS flag — device
  `9c41382`..`21be439`, vendor `08408dc`), dan D3.1 (`d7e5713`, `4c3b74d`,
  `ddb3e94`, `edd0f40`) lulus build penuh dan **8/8 ABI lokal** dengan
  kriteria aktif pada 15 Desember 2026.
- **Tahap D4 selesai di modul:** 20 commit atomik (`41653e0`..`457c128`,
  device) untuk fabric/IOMMU/heap/CMDQ, SCP/VCP, dan APUSYS; 19 kandidat
  diterapkan, APU-5 gugur karena `dma_fence_signal()` bertipe `void` di 7.3.
  Build penuh `7.3.2`, Single Boot standar + KernelSU, audit statis, dan
  **8/8 ABI lokal** lulus; dump STG identik dengan D3.1. Kandidat
  **7.3.2 + D4 boot PASS (boot-only; `sys.boot_completed=1` 33,80 dtk)**;
  uji fungsional lanjutan D4 **ditunda/dilonggarkan sampai muncul bug yang
  terasa** (keputusan global 16 Desember 2026).
- **Tahap D5 selesai di modul:** 13 commit atomik (`1d88d52`..`b872f53`,
  device) untuk thermal/power, GPU GED/gpu_bm, FPSGO/SBE/Game, dan
  CPUFreq/DVFS; 13 kandidat diterapkan. Build penuh `7.3.5` LTS, Single Boot
  standar + KernelSU, audit statis, dan **8/8 ABI lokal** lulus; allowlist
  X6871 menjadi `1.076` simbol (`candidate.stg` `dabdd8e0…`, `short.txt`: 3
  tracepoint freq QoS ditambahkan). Kandidat **7.3.5 LTS + D5 boot PASS
  (boot-only, varian KernelSU, bukti dmesg; `sys.boot_completed=1` 33,36 dtk;
  KernelSU `on_boot_completed` 33,63 dtk)**; 502 modul termuat, tanpa
  panic/Oops/BUG/hung, `sbe_kthread` order-5 dan `page allocation failure`
  tidak muncul. Uji fungsional D5 **dilonggarkan/ditunda sampai muncul bug
  yang benar-benar terasa** (keputusan global 16 Desember 2026).
- **Tahap D6 selesai di modul:** 8 kandidat diterapkan dalam 10 commit
  (`31418a6`..`dadc875`, device) untuk scheduler/core_ctl, Task Turbo, dan
  VIP Engine; `core_pause` menangani `RETRY_TASK`, force pause memakai
  bitmask di lock, `top-app` diresolusi dinamis, tracepoint
  `cgroup_attach_task` menggantikan hook cgroup v1, default `tt_vip_enable`
  kembali `SPECIAL` (2), dan task di-pin pada workqueue uclamp/`set_tdp`.
  Build penuh `7.3.5` LTS, Single Boot standar + KernelSU, audit statis, dan
  **8/8 ABI lokal** lulus; allowlist tetap `1.076` simbol (`candidate.stg`
  `dabdd8e0…` identik D5, `short.txt` kosong); KCFI build penuh 99 pasangan
  (92 langsung, 0 mismatch) dan audit lokal 92 pasangan (0 mismatch).
  **Boot perangkat D6 PASS (boot-only, varian KernelSU, bukti dmesg; log
  4,055–51,55 dtk)**; uji fungsional D6 ditunda/dilonggarkan sampai muncul
  bug yang terasa. Checklist D6 di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d6).
- **Tahap D7 selesai di modul:** 13 kandidat diterapkan dalam 13 commit
  atomik (10 device `47ad4d8`..`6f6effe`, 3 vendor `8403214`..`38c8dd3`):
  race UAF worker INIT VDEC, validasi alamat rendah PQ proxy DRM, indeks
  `ccfg` MML, error path metadata secure MDP, kebocoran `qprects_dma` VENC,
  OOM request kamera, race `ccu_lock` kamera, serta 6 hardening P3. Build
  penuh `7.3.5` LTS, Single Boot standar + KernelSU, audit statis, dan **8/8
  ABI lokal** lulus; allowlist tetap `1.076` simbol (`candidate.stg`
  `dabdd8e0…` identik D6, `short.txt` kosong); KCFI build penuh 99 pasangan
  (92 langsung, 0 mismatch) dan audit lokal 92 pasangan (0 mismatch).
  **Boot perangkat D7 PASS (boot-only, varian KernelSU, bukti dmesg;
  `sys.boot_completed=1` 31,15 dtk; KernelSU `on_boot_completed!` 31,36
  dtk; Build ID `4579d7cc72de` cocok)**; uji fungsional D7 ditunda/
  dilonggarkan sampai muncul bug yang terasa. Satu `page allocation failure`
  order:0 di `SatelliteAccess` pada 63,16 dtk (setelah boot, saat direct
  reclaim/swap; tidak fatal) perlu dipantau; checklist D7 di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d7);
  varian standar belum diuji terpisah.
- **Boot:** kandidat D3 sudah **boot penuh Android 17 (boot-only)**; kandidat
  **7.3.2 + D3.1 + pin `3006a2e4ab01`** juga **boot PASS** menurut
  konfirmasi pengguna setelah build penuh dan **8/8 ABI lokal**. Kandidat
  **7.3.2 + D4** juga **boot PASS (boot-only)** berdasarkan log perangkat
  (`sys.boot_completed=1` 33,80 dtk; KernelSU `on_boot_completed` 34,01 dtk).
  Kandidat **7.3.5 LTS + D4** juga **boot PASS (boot-only, varian KernelSU,
  bukti dmesg; `sys.boot_completed=1` 33,09 dtk; KernelSU `on_boot_completed`
  33,41 dtk)**; varian standar belum diuji terpisah. Kandidat **7.3.5 LTS +
  D5** **boot PASS (boot-only, varian KernelSU, bukti dmesg)**; 502 modul,
  WARNING `mtk-scpsys`/clk/regulator identik D4/LTS, `sbe_kthread` order-5 dan
  `page allocation failure` tidak muncul. Kandidat **7.3.5 LTS + D6** **boot
  PASS (boot-only, varian KernelSU, bukti dmesg; `sys.boot_completed=1` 33,74
  dtk; KernelSU `on_boot_completed` 33,92 dtk)**; log tersedia 4,055–51,55
  dtk, tanpa panic/Oops/BUG/hung maupun kernel WARNING pada segmen tersebut.
  Kandidat **7.3.5 LTS + D7** **boot PASS (boot-only, varian KernelSU, bukti
  dmesg; `sys.boot_completed=1` 31,15 dtk; KernelSU `on_boot_completed!`
  31,36 dtk; Build ID `4579d7cc72de` cocok)**; log mencakup 3,17–83,87 dtk
  dengan `log_buf_len=2m`, stage1 `316/316` dan stage2 `17/17` `failed=0`,
  tanpa panic/Oops/BUG/hung/IOMMU fault; 2 `Call trace` (BT `conninfra`
  baseline dan stack `page allocation failure` order:0 `SatelliteAccess`
  63,16 dtk). **Uji fungsional D7 belum dilakukan.**
  Uji fungsional perangkat ditunda/dilonggarkan sampai muncul bug yang terasa
  (keputusan global 16 Desember 2026).
- **Audit lokal:** D2/D3/D3.1, promosi `3006a2e4ab01`, dan D4 lulus `3/3`
  private struct, `97` pasangan KCFI `0` mismatch, dan dump STG identik dengan
  D2/D3 (`2ed14af…`). Kandidat 7.3.5 LTS + D4 lulus **8/8** dengan
  `candidate.stg` `4cb4f8c7…` yang berbeda dari D4 karena perubahan stable
  (`short.txt`: 520 simbol hanya CRC berubah; tipe `rc_map`,
  `can_dev_rcv_lists`, `inet_frag_queue`). Kandidat 7.3.5 LTS + D5 lulus
  **8/8** dengan `candidate.stg` `dabdd8e0…`; selisih dari `4cb4f8c7…` hanya
  tiga `__tracepoint_android_vh_freq_qos_*` yang ditambahkan ke allowlist,
  tanpa impor/tipe lain berubah; `100` KCFI dicek (`93` pasangan langsung,
  `0` mismatch). Kandidat 7.3.5 LTS + D6 lulus **8/8** dengan `candidate.stg`
  `dabdd8e0…` identik D5 (`short.txt` kosong, allowlist tetap `1.076`); KCFI
  build penuh `99` pasangan (`92` langsung, `0` mismatch) dan audit lokal
  `92` pasangan (`0` mismatch). Kandidat 7.3.5 LTS + D7 juga lulus **8/8**
  dengan `candidate.stg` `dabdd8e0…` identik D6 (`short.txt` kosong,
  allowlist tetap `1.076`); audit lokal `92` pasangan KCFI (`0` mismatch).
- **Uji perangkat 7.3.2 pasca-D1 (14–15 Desember 2026):** seluruh perangkat
  keras utama terdeteksi aktif di `Device Info HW` (Wi-Fi tersambung, dual
  SIM, layar sentuh `gtx8_spi`, PMIC `mt6375`, audio
  `fs15xx`/`mt6895mt6368`, NFC `nxp,pn544`, sidik jari `tran_keys`, dan
  seluruh sensor `lsm6dsvq`/`stk35f62_als`/`Elliptic`/`mmc5603`).

**Item utama yang masih terbuka:**
- **Foto malam hitam pada D7 dan D7.2.** Bandingkan hasil Malam otomatis,
  Super Malam dan HDR saat kode sensor sudah terbaca di D7.3. Lihat
  [analisis pemilihan model kamera](TRACKER-HISTORY.md#320-foto-malam-hitam).
- **Verifikasi P4.** Varian standar belum diuji. Perubahan kecerahan
  bersamaan dengan transisi 144 Hz dan pemeriksaan visual panel
  sesudah siklus layar mati/nyala belum dicatat.
- **Verifikasi OVL P2.** Konfirmasi visual video kecil dengan komentar
  belum dicatat. Jika status `0x5` berulang, ukur waktu tunggu commit serta frekuensi
  dump lengkap. Uji tanpa error hanya memeriksa regresi jalur normal.
  Skenario FPS tetap, PiP dan siklus layar tetap tersedia sebagai
  [panduan regresi](OVL-UNDERFLOW.md#verifikasi-perangkat).
- **Uji fungsional kandidat 7.3.5 LTS + D7** (`6f6effe` device, `38c8dd3`
  vendor; **boot-only PASS**, varian KernelSU, bukti dmesg, log 3,17–83,87
  dtk) **ditunda/dilonggarkan sampai muncul bug yang terasa** (keputusan
  global 16 Desember 2026); checklist D7 (display/PQ proxy, MML/MDP secure,
  close-buka decoder, metadata ROI QP offset, start/stop kamera bersamaan,
  hint cache DMABUF) ada di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d7).
- **Riwayat D7.1 (tidak terulang pada D7.2).** Kamera gagal pada sesi kedua dalam proses HAL yang sama.
  AI CAM → Video dan buka ulang mode yang sama berhenti setelah empat
  frame. HAL menunggu buffer P1 sebelum mengantrekan frame berikutnya.
  Thread AI AF tertahan di mutex.
  Warning refcount CCD tetap ditangani terpisah. Lihat
  [bukti dan batas kesimpulan](TRACKER-HISTORY.md#318-d71-revert-sinkronisasi-cache-kamera).
- **Warning pasca-boot D7:** satu `SatelliteAccess: page allocation failure:
  order:0` pada 63,16 dtk saat direct reclaim/swap (`Tainted: G W OE`, free
  memori rendah); tidak fatal dan proses boot tetap selesai, tetapi perlu
  dipantau bila berulang.
- **Uji fungsional kandidat 7.3.5 LTS + D6** (`dadc875`; boot-only PASS pada
  varian KernelSU, bukti dmesg, log 4,055–51,55 dtk) **ditunda/dilonggarkan
  sampai muncul bug yang terasa** (keputusan global 16 Desember 2026).
  Checklist D6 (CPU pause/`RETRY_TASK`, force pause paralel, top-app/
  RenderThread, mode VIP 0/1/2, hook VIP GPL, Binder uclamp/UCLAMP EINVAL,
  `set_tdp`) ada di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d6);
  varian standar belum diuji terpisah.
- Uji fungsional kandidat **7.3.5 LTS + D5** (`b872f53`; boot-only PASS pada
  varian KernelSU, varian standar belum diuji terpisah) **ditunda/dilonggarkan
  sampai muncul bug yang terasa** (keputusan global 16 Desember 2026).
  Checklist bila bug muncul: beban game/FPSGO, `dram_data_rate` MHz/DVFSRC,
  pmic nvmem, `GE_ALLOC` invalid/8192 dan batas buffer 8208,
  `/proc/mgq/job_status`, governor `sugov_ext` + thermal throttling,
  `/proc/mtk_freq_qos`, serta suspend/resume (lihat
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d5)).
- Uji fungsional lanjutan **7.3.5 LTS + D4** (`457c128`; boot-only PASS pada
  varian KernelSU, varian standar belum diuji terpisah) **ditunda/dilonggarkan
  sampai muncul bug yang terasa** (keputusan global 16 Desember 2026).
  Checklist bila bug muncul: stress secure CMDQ/IOMMU/heap, map `mtk_mm` dua
  arah, rescue/WDT SCP, WDT VCP, ENQ/RUN/RUN_STALE NPU/MDLA, error `run_cmd`,
  dan konfirmasi log/trace MDW/reviser tanpa pointer mentah.
- **WARNING boot D4/LTS:** `mtk-scpsys`/clk/regulator mencatat `cam_ya_larbx
  already disabled`, `unbalanced disables for 6_vbuck3`, dan gagal power-off
  `cam_main` saat probe; identik pada boot 7.3.5 D4 dan D5. `sbe_kthread`
  gagal alokasi order-5 pada D4 **tidak muncul** pada boot LTS+D4 maupun
  boot LTS+D5; pada boot D5 tidak ada `page allocation failure` sama sekali
  dalam log 50,92 dtk. `AppInit1: page allocation failure: order:0` (41,62
  dtk) muncul pada boot LTS+D4 dan **tidak muncul** pada log D5 ini;
  `mtk-scpsys` dan `AppInit1` masih perlu tinjauan lanjutan (lihat
  [`TRACKER.md`](TRACKER-HISTORY.md#312-warning-boot-d4-mtk-scpsysclkregulator-dan-alokasi-sbe)).
- Rincian log boot kandidat **7.3.2 + D3.1 + pin `3006a2e4ab01`** (jumlah modul, `WARNING` `mtu3`/`cache_parity`, status `KernelSU`) belum dilampirkan; boot PASS sudah dikonfirmasi pengguna. Build, Single Boot, dan **8/8 ABI lokal** sudah lulus.
- Uji fungsional perangkat D3/D2 **ditunda/dilonggarkan sampai muncul bug yang terasa** (keputusan global 16 Desember 2026); kriteria fungsional D3 (FM timeout + tune/RDS/volume, retry ConnSCP, transisi CCMNI/IMS Q1→Q0) dan regresi fungsional D2 tetap belum teruji.
- Uji fungsional aktif M7–M8 pada `7.3.5 LTS` (kamera, video, panggilan audio, transfer Wi-Fi/BT, GPS, NFC, sidik jari, haptic, LED, Iris5, suspend/deep sleep, sentuhan TWRP ulang, runtime scheduler/PELT/VIP/IncFS) **ditunda/dilonggarkan sampai muncul bug yang terasa** (keputusan global 16 Desember 2026); fokus saat ini perbaikan kernel dan konfirmasi `dmesg` bersih.
- Pengulangan [build independen bersih](https://github.com/ramabondanp/x6871-kernel-manifest/blob/41ac67f7291de2203c12f41cac054fef650607a4/docs/7.3/BUILD.md#build-independen-m56) pada pin LTS `7.3.5` (`01edf3f5566f`) untuk kandidat D5/D6/D7 dengan kriteria ABI lokal aktif (ABI build `full` + allowlist `x6871.raw`) sebelum promosi M7/M8.
- **ABI resmi AOSP (`8/8` KMI 1): `NOT RUN`** — pin `common` `01edf3f5566f` (`7.3.5` LTS) masih KMI 0 tanpa `gki/aarch64/abi.stg` resmi (menunggu pembekuan KMI 1 AOSP, sekitar Maret 2027).

## Image Rujukan

Identifikasi paket selalu menggunakan **SHA-256** karena builder eksperimen
memakai nama berkas yang sama lintas iterasi.

**7.3.5 LTS + OVL P4 untuk sinkronisasi DSI dan panel**

| Atribut | Nilai |
|---|---|
| Image | Single Boot standar dan KernelSU, masing-masing 64 MiB, header v4 |
| SHA-256 | Standar `ced5221267b4df7c7eadf1c6f289660d5923aed099efc5b1b255be866d8b2d99` · KernelSU `48aecb478d8cd8ac237ea1c2aa5533a5cf490da7361b57b09a92acdceacc9225` |
| MD5 | Standar `c19f9345843dc85b546f5545bffa4873` · KernelSU `70b33c98c5b535defee44a916e325da4` |
| Kernel | `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID `bdffb4c912c84a23ec9e24af4a7ffbce02f15edb` |
| Revisi | `common` `01edf3f5566f`, device `8d6751cb875a`, vendor `1ae0e195893c` |
| Perbandingan P2 | Dari 502 modul, hanya `mediatek_drm_v1.ko` dan pemicu `single_boot_dlkm.ko` yang berbeda. |
| Uji host | 81/81 tes unit, [simulasi ASan/UBSan dan model dua antrean](OVL-UNDERFLOW.md#uji-host-p4) serta verifikasi kedua image lulus. Peringatan dan daftar impor `mtk_drm_crtc.o` serta `mtk_dsi.o` sama dengan P2. |
| Audit statis | 3/3 pemeriksaan struktur dan header lulus. KCFI 99 pasangan saat build penuh dan 92 pada audit lokal, 0 mismatch. |
| ABI lokal | **8/8 PASS**, 0 CRC berbeda, 0 impor non-KMI. `candidate.stg` identik dengan P2 (`dabdd8e0…`). |
| Uji perangkat | KernelSU **boot PASS**. SHA-256 `boot_a` dan Build ID cocok. Siklus layar mati/nyala, perubahan kecerahan, dan rotasi YouTube tanpa timeout CMDQ, underflow OVL, atau timeout fence. Varian standar belum diuji. |
| Batas verifikasi | ABI resmi **NOT RUN** karena acuan KMI 1 belum tersedia. Build independen M5.6 belum dilakukan. |

**Uji perangkat OVL P4**

Pada 17 Desember 2026, SHA-256 partisi aktif `boot_a`
(`48aecb47…`) dan Build ID `bdffb4c9…` cocok dengan image KernelSU P4.
Android selesai boot dan `mediatek_drm_v1` aktif. Setelah duplikasi
antar-snapshot dmesg dihapus, log kernel (detik 17,8–1.148,6) mencatat
96 pemeriksaan perubahan mode, seluruhnya memakai `timing@0` dan
`_iris_switch()` kembali 0. Sebanyak 1.969 perintah
`lcm_setbacklight_cmdq` tercatat; 611 di antaranya berada dalam ±2 detik
transisi mode, termasuk pengujian kecerahan 20 ↔ 250 bersamaan dengan
perubahan FPS 60 ↔ 120. Tidak ada timeout CMDQ, `ovl status error`,
`frame underflow`, atau timeout fence Codec2.

Dua siklus tombol daya (detik 277 dan 444) mematikan dan menyalakan
kembali panel. Empat pesan `invalid ESD context` muncul tepat pada
siklus itu, sesuai mode panel tanpa `esd_check_enable`. Rotasi YouTube
tercatat 1 → 0 → 3 → 0 → 3 tanpa error OVL atau CMDQ. Satu baris
`C2MtkVdec onError` (`err 1`) muncul saat instance dekoder AV1 ditutup,
tanpa timeout fence. Enam `page allocation failure` order 0 tersebar
sepanjang boot (detik 73–861) dan bukan bagian P4.

Belum diuji: varian standar, perubahan kecerahan bersamaan dengan
transisi 144 Hz, dan pemeriksaan visual panel sesudah siklus layar
mati/nyala.

```text
[  277.176850] panel_ext_lcm_power_set status=0
[  277.188940] [DISP][E]mtk_disp_esd_check_switch:784 invalid ESD context, crtc id:0
[  278.190859] panel_ext_lcm_power_set status=1
[  290.753900] [DISP]mtk_drm_crtc_mode_check++ from 2 to 1
[  290.754045] mtk_panel_ext_param_set set mode=1 FPS from 60 to 120
[  290.754256] IRIS_LOG I _iris_switch(), return 0, total cost '1 us'
12-17 20:58:39.631 D/dc.compatiblemode.panel( 3160): onDisplayChange fromRotation=0, toRotation=3
```

**7.3.5 LTS + OVL P2 untuk membatasi dump berulang**

| Atribut | Nilai |
|---|---|
| Image | Single Boot standar dan KernelSU, masing-masing 64 MiB, header v4 |
| SHA-256 | Standar `d6415c3aa4daf4573f699629b1543c4b4c8337755f060fd3e260f8bc5cf3217a` · KernelSU `e42a03dc801cccb129e0e4ea72a945e42955f3c4a23f180302baf7692b364985` |
| MD5 | Standar `abbe9156c572cdcd70ae2bb8e3b3a27d` · KernelSU `bee42726e0f47911b41aed943460d60e` |
| Kernel | `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID `a862b55c966bf614133f99789bf3426887b98542` |
| Revisi | `common` `01edf3f5566f`, device `920f055211e4`, vendor `1ae0e195893c` |
| Perbandingan RPO | Dari 502 modul, hanya `mediatek_drm_v1.ko` dan pemicu `single_boot_dlkm.ko` yang berbeda. |
| Uji host | 81/81 tes unit, [simulasi UBSan](OVL-UNDERFLOW.md#batas-perubahan-dan-uji-host) dan verifikasi kedua image lulus. Daftar impor dan 62 peringatan kompilasi `mtk_drm_crtc.o` sama dengan RPO. |
| Audit statis | 3/3 pemeriksaan struktur dan header lulus. KCFI 99 pasangan saat build penuh dan 92 pada audit lokal, 0 mismatch. |
| ABI lokal | **8/8 PASS**, 0 CRC berbeda, 0 impor non-KMI. `candidate.stg` identik dengan RPO (`dabdd8e0…`). |
| Uji perangkat | KernelSU **boot PASS**, regresi video parsial. Varian standar belum diuji. |
| Batas verifikasi | ABI resmi **NOT RUN** karena acuan KMI 1 belum tersedia. Build independen M5.6 belum dilakukan. |

**Uji perangkat OVL P2**

Pada 17 Desember 2026, SHA-256 partisi aktif `boot_a` dan Build ID
cocok dengan image KernelSU P2. Android selesai boot dan
`mediatek_drm_v1` aktif. Logcat mencatat YouTube VP9 1280 × 720
60 fps dan rotasi 0 → 1 → 3 → 1 → 0. Dalam jendela kernel
9,236–152,574 detik, ada 36 pemeriksaan perubahan mode tanpa
`ovl status error`, `frame underflow` atau timeout CMDQ.
Pembatas dump tidak terpicu sehingga latensi saat error belum terukur.

Pada sesi pertama, layanan Codec2 MediaTek mencatat enam timeout fence pada detik
81,853–82,641. HWC tetap melaporkan 55,66 fps pada sampel berikutnya.
Urutan waktu saja belum membuktikan kaitan dengan perubahan mode.
Contoh baris kernel dan logcat dengan waktu monoton:

```text
    78.236  3195  3425 D dc.compatiblemode.panel: onDisplayChange fromRotation=0, toRotation=1
[   81.150564] [DISP]mtk_drm_crtc_mode_check++ from 1 to 2
    81.853  1467  9164 E C2IgbaBuffer: Waiting a sync fence failed 110 aidl(1: 1)
    82.641  1467  9164 E C2IgbaBuffer: Waiting a sync fence failed 110 aidl(1: 1)
    82.852  1459  1459 I hwcomposer: [HWCDisplay] (0 updateFps():4458), (type:1, mode:2) fps:55.655914,dur:1006.18,max:49.70,min:13.72
   127.971  3195  3425 D dc.compatiblemode.panel: onDisplayChange fromRotation=1, toRotation=3
   130.400  3195  3425 D dc.compatiblemode.panel: onDisplayChange fromRotation=3, toRotation=1
   136.306  3195  3425 D dc.compatiblemode.panel: onDisplayChange fromRotation=1, toRotation=0
```

**Pemeriksaan timing P2 sebelum perubahan P4**

Setelah menghapus duplikasi di dua rentang log kernel (9,236–359,304
dan 391,081–623,520 detik), ada 71 pemeriksaan mode. Sebanyak 62
transisi terjadi antara 60 dan 120 Hz, sedangkan 9 melibatkan 144 Hz.
Seluruhnya mencatat `timing@0` dan hasil Iris 0. Tidak ada laporan
underflow OVL, kegagalan pengiriman paket FPS atau timeout CMDQ.
Log P2 tidak mencatat waktu callback DSI. Lihat [perbandingan dengan
log terperinci P0](OVL-UNDERFLOW.md#korelasi-perubahan-fps-dan-iris).

```text
[   81.150855] mtk_panel_ext_param_set set mode=2 FPS from 120 to 60
[   81.151044] IRIS_LOG I _iris_switch(), new timing index: timing@0
[   81.151051] IRIS_LOG I _iris_switch(), return 0, total cost '1 us'
[  282.308222] [DISP]mtk_crtc_disp_mode_switch_begin++ from 2 to 1
[  282.308600] IRIS_LOG I _iris_switch(), new timing index: timing@0
[  282.308613] IRIS_LOG I _iris_switch(), return 0, total cost '1 us'
```

**Pemeriksaan fence Codec2 pada P2**

Kedua sesi memakai YouTube VP9 720p60. Thread `C2MtkBMCcFetchThread`
menunggu fence buffer grafis saat mengambil buffer. Disassembly
`libcodec2_vndk.so` dari partisi system dan vendor mengonfirmasi
argumen 16.666.666 ns ke `C2Fence::wait()`. Sesuai
[implementasi AOSP](https://android.googlesource.com/platform/frameworks/av/+/refs/heads/main/media/codec2/vndk/platform/C2IgbaBuffer.cpp#273),
`110` adalah kode timeout. `aidl(1: 1)` menunjukkan pelepasan melalui
allocator berhasil. Pemanggil menerima `C2_BLOCKING` agar dapat mencoba lagi.

| Sesi | Timeout | Laju antrean SurfaceView saat timeout | Perkembangan VDEC |
|---|---|---|---|
| Pertama | 6 pada 81,853–82,641 dtk | 55,66 dan 57,68 fps, jeda maksimum 33,94 dan 50,18 ms | 628 → 751 dalam 2,016 dtk |
| Kedua | 1 pada 282,340 dtk saat rotasi 1 → 3 dan transisi 60 → 120 Hz | 51,86 fps, jeda maksimum 117,49 ms | 139 → 260 → 381 dalam 4,036 dtk |

`decoded_frame_cnt` bertambah setelah `v4l2_m2m_buf_done()` di
`mtk_vcodec_dec.c`. Decoder tetap mengirim buffer, tetapi counter ini
tidak mengukur frame yang tampil di panel. Jeda antrean 1.292,17 ms
pada sesi pertama bertepatan dengan buffering YouTube yang dimulai
1,984 detik setelah timeout terakhir. Pada sesi kedua tidak ada
underflow OVL atau timeout CMDQ yang menyertai timeout fence.
Log belum mengidentifikasi pemilik fence. Bila stutter terasa, telusuri
fence dan waktu presentasi frame pada reproduksi yang sama.

```text
[   81.796447] [MTK_V4L2_DVFS_QOS] mtk_vdec_check_alive_work(),2260: [VDVFS] ctx:32, active:1, decoded_cnt:628, last_decoded_cnt:508
[   83.812404] [MTK_V4L2_DVFS_QOS] mtk_vdec_check_alive_work(),2260: [VDVFS] ctx:32, active:1, decoded_cnt:751, last_decoded_cnt:628
    84.625  6317  6317 E YT.mlplayer: MedialibPlayerEvents[86].onBuffering()
    85.778  6317  6317 E YT.mlplayer: MedialibPlayerEvents[86].onPlaying(role=PRIMARY)
   282.278  3195  3425 D dc.compatiblemode.panel: onDisplayChange fromRotation=1, toRotation=3
[  282.308248] mtk_panel_ext_param_set set mode=1 FPS from 60 to 120
   282.340  1467 11732 E C2IgbaBuffer: Waiting a sync fence failed 110 aidl(1: 1)
[  282.376925] [MTK_V4L2_DVFS_QOS] mtk_vdec_check_alive_work(),2260: [VDVFS] ctx:38, active:1, decoded_cnt:260, last_decoded_cnt:139
[  284.392704] [MTK_V4L2_DVFS_QOS] mtk_vdec_check_alive_work(),2260: [VDVFS] ctx:38, active:1, decoded_cnt:381, last_decoded_cnt:260
```

**7.3.5 LTS + OVL RPO untuk uji posisi layer sebelum RSZ**

| Atribut | Nilai |
|---|---|
| Image | Single Boot standar dan KernelSU, masing-masing 64 MiB, header v4 |
| SHA-256 | Standar `6a241c161a19cf3c9e49a0080e4e1e64b651eebb67eb09d610db4d62224491d2` · KernelSU `35363ba8a52b274b3ecd76be165013cc18667945ea1a7d8daa0a5cee63329cc7` |
| MD5 | Standar `0e143991c2105b17f8e3f6dd4e30ae55` · KernelSU `109843b53706bb37222dbfb8a04738a4` |
| Kernel | `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID `bcdfc7f21864600f2faa81eff936ec3d1b572a37` |
| Revisi | `common` `01edf3f5566f`, device `8b266e1a8aa9`, vendor `1ae0e195893c` |
| Perbandingan P0 | Dari 502 modul, hanya `mediatek_drm_v1.ko` dan pemicu `single_boot_dlkm.ko` yang berbeda dari paket KernelSU `9cd6310a…`. |
| Uji host | 81/81 tes unit, [simulasi UBSan](OVL-UNDERFLOW.md#offset-rpo-pada-mt6895) dan verifikasi kedua image lulus. Kompilasi terarah `mtk_drm_crtc.o` menghasilkan 62 peringatan dan daftar impor yang sama dengan P0. |
| Audit statis | 3/3 pemeriksaan struktur dan header lulus. KCFI 99 pasangan saat build penuh dan 92 pada audit lokal, 0 mismatch. |
| ABI lokal | **8/8 PASS**, 0 CRC berbeda, 0 impor non-KMI. `candidate.stg` identik dengan P0 (`dabdd8e0…`). |
| Uji perangkat | 17 Desember 2026 (KernelSU, Build ID `bcdfc7f2…`, SHA-256 `boot_a` `35363ba8…`): boot PASS, video lanskap dilaporkan normal, 0 `ovl status error:0x5`, 0 `frame underflow`. Uji berulang dan skenario FPS tetap belum dicatat. [Hasil uji RPO](OVL-UNDERFLOW.md#hasil-uji-perangkat-rpo). |
| Batas verifikasi | ABI resmi **NOT RUN** karena acuan KMI 1 belum tersedia. Build independen M5.6 dan uji berulang di perangkat belum dilakukan. |

**7.3.5 LTS + P0 OVL untuk uji perangkat dan analisis P1**

| Atribut | Nilai |
|---|---|
| Image | Single Boot standar dan KernelSU, masing-masing 64 MiB, header v4 |
| SHA-256 | Standar `4dd53be407e2ddf43f4e31f36373a634b38d667d0f1c8465e62df1a01aab27dc` · KernelSU `9cd6310acf3533ca07b2e6fd3b54be04fdd31df0a7ec7fa3437dfa82e0fa908d` |
| MD5 | Standar `5f7615b684e2d8aa4e1d22e400facac5` · KernelSU `aac1edccf3dcf5ad0666427e1aa6614c` |
| Kernel | `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID `9b37f704fa83d082510da0014c24ce4789e5f2e3` |
| Revisi | `common` `01edf3f5566f`, device `122cf683e594`, vendor `1ae0e195893c` (`dirty=0`) |
| Perbandingan D7.3 | Dari 502 modul, hanya `mediatek_drm_v1.ko` yang berubah; `single_boot_dlkm.ko` dibangun ulang bersama Single Boot. Kernel GKI, vendor, dan 500 modul lain identik. `mediatek_drm_v1.ko` memuat penanda `[DISP] ovl_split` yang tidak ada di D7.3. |
| Uji host | 72/72 tes unit, `check-firmware.py`/`check-defer.py`, 3/3 pemeriksaan struktur dan header, serta verifikasi kedua image lulus. KCFI 99 pasangan pada build penuh dan 92 pada audit lokal, 0 mismatch. |
| Modul & audit statis | `502` modul (`166` first-stage [165 + trigger], `215` recovery, `316` batch, `17` late), `452` objek OOT; `502` `.ko` lulus verifikasi simbol/CRC (`22.789` simbol, `0` unresolved, `0` CRC mismatch) |
| ABI lokal | **8/8 PASS**, 0 CRC mismatch, 0 non-KMI. `candidate.stg` identik dengan D7.3 (`dabdd8e0…`). |
| ABI resmi | **NOT RUN** (referensi KMI 1 resmi belum tersedia) |
| Uji perangkat | 17 Desember 2026 (KernelSU, Build ID `9b37f704…`): **gejala rusak layar bertahan**. Underflow OVL1_2L/OVL3_2L berulang saat rotasi ke lanskap; penanda `[DISP] ovl_split` tidak muncul. [Hasil P1](OVL-UNDERFLOW.md#hasil-p1). |
| Metode build | Build penuh lab `full-lts` (refresh modul ke device `122cf683e594`; GKI pin sama dipakai ulang) + Single Boot `single-p0`; `Image` `70.324.736` B; lz4 `46.647.965` B; initramfs `25.410.565` B; unpadded base `46.653.440` B / KernelSU `47.165.440` B; ramdisk KernelSU existing (`bbd39805…`) |

**7.3.5 LTS + P0 OVL untuk mengukur waktu build inkremental**

| Atribut | Nilai |
|---|---|
| Image | Single Boot standar dan KernelSU dari uji ulang P0, Zstd 19, masing-masing 64 MiB, header v4 |
| SHA-256 | Standar `396f1cfd4a3118a6c1b46c5a2f3f61d6adcc151cd6fc8609c46d77b31d4eee41` · KernelSU `36eecdcb963cd4ca594cf658b37679f12f920b05c5c594cf929ff9c4ed965d83` |
| MD5 | Standar `57e6045ac2e4d515bbca48581a95b15b` · KernelSU `4eb29b63cd7a5e7f2b425a0813ba417a` |
| Kernel | `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID `ef95261774d5c4050cdecd1f02fb7af6c6866217` |
| Revisi | `common` `01edf3f5566f`, device `122cf683e594`, vendor `1ae0e195893c` |
| Uji host | 81/81 tes unit, firmware, Binder, Task Turbo, VIP dan 3/3 pemeriksaan struktur serta header lulus. KCFI memeriksa 99 pasangan pada build penuh dan 92 pada audit lokal, 0 mismatch. |
| Simbol dan CRC | 502 modul, 22.789 simbol, 0 hilang dan 0 CRC berbeda |
| ABI lokal | **8/8 PASS**, 3.964 simbol lokal, 0 impor non-KMI. `candidate.stg` identik dengan D7.3 (`dabdd8e0…`). |
| Batas verifikasi | ABI resmi **NOT RUN** karena acuan KMI 1 belum tersedia. Pembanding GKI stock untuk pin ini tidak tersedia. Build independen M5.6 dan uji perangkat belum dijalankan. |

[Uji inkremental](../../7.3/build/README.md#iterasi-single-boot-kernelsu-73) memakai empat
job. M3 awal dari `gki` sampai `runtime` memakan 55 menit 21 detik.
Dengan lab yang sudah siap, M4 pertama pada D7.3 memakan 22 menit 43 detik
termasuk audit M3. Saat beralih ke P0, M4 turun menjadi 4 menit 4 detik
dan keseluruhan proses dari penyelarasan modul sampai audit lokal memakan
11 menit 24 detik. Staging memakai ulang 522 dari 523 modul sebelum
pemangkasan. Dari 502 modul dalam image, hanya `mediatek_drm_v1.ko`
yang berubah terhadap pembanding D7.3 pada lab yang sama. Pada pengulangan P0, seluruh 523 modul dipakai ulang dan M4
memakan 1 menit 48 detik. Total uji ulang P0 mencapai 9 menit 23 detik,
termasuk 4 menit 3 detik untuk audit lokal. Isi kedua varian boot sebelum
footer AVB identik antarbuild P0.

**7.3.5 LTS + D7.3 — kandidat uji Malam dan Super Malam**

| Atribut | Nilai |
|---|---|
| Image | Single Boot standar dan KernelSU, masing-masing 64 MiB, header v4 |
| SHA-256 | Standar `dde4f05ef95d81538a8bcf846bf25ea9f543b5b3f4c7a793199b8773d25e3ceb` · KernelSU `16399c4d20b38245b829ec29311e4438be0b18a475658a592e5c163b160e1e87` |
| MD5 | Standar `62f23a01918316aa647d00d384f8fd07` · KernelSU `843275bd83b2c021c0181e8c7e8ad38f` |
| Kernel | `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID `a9753b8a61fb462aa482f05e7f4245a7d7b0ae60` |
| Revisi | `common` `01edf3f5566f`, device `43badc2a304a`, vendor `1ae0e195893c` |
| Perbandingan D7.2 | Dari 502 modul, hanya `imgsensor.ko` yang berubah secara fungsional. Perbedaan `single_boot_dlkm.ko` terbatas pada Build ID. |
| Uji host | 72/72 tes unit, pemeriksaan firmware dan Binder, 3/3 pemeriksaan struktur dan header, serta kedua image lulus. KCFI 99 pasangan pada build penuh dan 92 pada audit lokal, 0 mismatch. |
| Simbol dan CRC | 502 modul, 22.789 simbol, 0 hilang dan 0 CRC berbeda |
| ABI lokal | **8/8 PASS**, 0 CRC mismatch, 0 non-KMI. `candidate.stg` identik dengan D7.2 (`dabdd8e0…`). |
| ABI resmi | **NOT RUN** (referensi KMI 1 resmi belum tersedia) |
| Uji perangkat | 17 Desember 2026: dilaporkan video YouTube rusak setengah layar saat video kecil lanskap + overlay komentar (screenshot/scrcpy normal; OVL underflow, lihat [analisis OVL underflow](OVL-UNDERFLOW.md)). Uji Malam/Super Malam dan pergantian mode kamera belum dicatat. |

**7.3.5 LTS + D7.2 — boot dan pergantian mode kamera PASS (KernelSU)**

| Atribut | Nilai |
|---|---|
| Image | Single Boot standar dan KernelSU, masing-masing 64 MiB, header v4 |
| SHA-256 | Standar `5fc8c3e724c8f17348ef9210a44eeaf4aaa6a18357f222c34095d289feaf3042` · KernelSU `56b8f16a8971ce814601120cd9d48c73ba327e221e5550f035468401eae23b05` |
| MD5 | Standar `2dc0ef71321eaf7358630e1c7fc4768a` · KernelSU `cd0ea9bdd3acc4d6f5625a45c1dfd7e9` |
| Kernel | `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID `7a1636cff9577536e8f296dce0bc25b936da4fb2` |
| Revisi | `common` `01edf3f5566f`, device `43badc2a304a`, vendor `752ecfd0d2e4`. Seri patch kernel sama dengan D7.1. |
| Uji host | 72/72 unit test, `check-firmware.py`, `check-defer.py`, 3/3 pemeriksaan struct/header dan verifikasi kedua image lulus. KCFI 99 pasangan pada build penuh dan 92 pada audit lokal, 0 mismatch. |
| ABI lokal | **8/8 PASS**, 0 CRC mismatch, 0 non-KMI. `candidate.stg` identik dengan D7.1 (`dabdd8e0…`). |
| ABI resmi | **NOT RUN** (referensi KMI 1 resmi belum tersedia) |
| Uji perangkat | 17 Desember 2026, KernelSU. SHA-256 slot aktif dan Build ID cocok. APU terhubung, MDW terikat. Pengguna mengonfirmasi kamera tidak macet atau crash saat berganti mode. Malam dan Super Malam menghasilkan foto hitam. Foto pembanding HDR normal. Kualitas fokus, rekaman dan varian standar belum diverifikasi. [Bukti dan batas uji](TRACKER-HISTORY.md#319-d72-dan-kamera). |

**7.3.5 LTS + D7.1 — boot KernelSU PASS, kamera FAIL**

Uji pembeda pada image yang sama dengan `vendor.debug.af.assist.ai.enable=0`
mempertahankan PID HAL 16661. Tiga sesi preview mencapai frame 45, 55
dan 55 pada saat sampel. Tujuh pergantian Video ↔ AI CAM berikutnya
mencapai frame 28, 52, 26, 53, 27, 54 dan 27. Uji ini hanya mencakup
preview kamera belakang. Kualitas fokus, hasil foto dan perekaman video
belum diuji. [Rincian](TRACKER-HISTORY.md#319-d72-dan-kamera).

| Atribut | Nilai |
|---|---|
| Image | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) |
| SHA-256 | Base: `69b0dadb2c6ac6584b45ffb26a316be90a1584b0914d3ee932bd3f52f306b2e6` · KernelSU: `d4a268ce64566cd37314569c410c116db4b18035a316a807e2fc7e8d14794b28` |
| MD5 | Base: `2a47e96681374dabd9001c1228cd2514` · KernelSU: `49380a0b46510ca09263fb2fa5fea4f8` |
| Kernel release | `7.3.5-android18-0-g01edf3f5566f-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) |
| Build ID | `e7edff349b4220587afa6bde220f4ec16eb34ab3` |
| Baseline revisi | `common` `01edf3f5566f` (`android18-7.3-lts`), device `cf76ee0eefe6`, vendor `752ecfd0d2e4` (revert `38c8dd3`; `dirty=0`), sesuai `full.lock` D7.1 |
| Seri patch | 11 [`common-7.3`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) + 3 [`single-boot`](../../../experiment/7.3/patches/single-boot/series) (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) |
| ABI lokal | **8/8 PASS** (ABI build `full` aktif: `18.060` ekspor STG, `3.964` cakupan lokal = `2.888` KMI + `1.076` X6871, `0` CRC mismatch, `0` non-KMI; `candidate.stg` `dabdd8e0…` identik D7; `short.txt` kosong, allowlist tetap 1.076; KCFI build penuh `99` pasangan (`92` langsung), audit lokal `92` pasangan, `0` mismatch; alasan di [`TRACKER.md`](TRACKER-HISTORY.md#318-d71-revert-sinkronisasi-cache-kamera)) |
| ABI resmi | **NOT RUN** (belum ada `gki/aarch64/abi.stg` KMI 1 resmi) |
| Modul & audit statis | `502` modul (`166` first-stage [165 + trigger], `215` recovery, `316` batch, `17` late), `452` objek OOT, `414` modul berurutan dependensi, GKI `90` + MGK `16` + OOT `416`; `502` `.ko` lulus verifikasi simbol/CRC (`22.789` simbol, `0` unresolved, `0` CRC mismatch); `3/3` struct privat; `72/72` unit test; `check-firmware.py`/`check-defer.py` PASS |
| Uji perangkat | 17 Desember 2026, KernelSU, X6871-17.0.0.101(OP001PF001AZ). SHA-256 boot aktif dan Build ID cocok. Preview awal berjalan. Sesi kedua gagal pada AI CAM → Video dan buka ulang. Foto malam dan varian standar belum diuji. |
| Metode build | Build penuh lab `full-lts` + Single Boot `single-d7.1`; `Image` `70.324.736` B; lz4 `46.615.954` B; initramfs `25.379.242` B; unpadded base `46.620.672` B / KernelSU `47.132.672` B; ramdisk KernelSU existing (`bbd39805…`) |

**7.3.5 LTS + D7 — boot PASS (boot-only, varian KernelSU, bukti dmesg):**

| Atribut | Nilai |
|---|---|
| Image | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) |
| SHA-256 | Base: `2e51f7b7968b49814cf194f13ea4984bbd48d34c037ea1e30f5faaa43c0186d5` · KernelSU: `62784a990e32d2597c4e02a91de7b7ece4d95f59fe51562470c49629b1950a96` |
| MD5 | Base: `a767d0201c84ba9254218177005d5f3d` · KernelSU: `4deda75e2268076d49355fe7f9b3a7ef` |
| Kernel release | `7.3.5-android18-0-g01edf3f5566f-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) |
| Build ID | `4579d7cc72decb40608807df1b4a0fb78907af39` |
| Baseline revisi | `common` `01edf3f5566f` (`android18-7.3-lts`), device `6f6effe0c2f7`, vendor `38c8dd314b5d` (`dirty=0`), sesuai `full.lock` pada manifest `55bd03d` |
| Seri patch | 11 [`common-7.3`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) + 3 [`single-boot`](../../../experiment/7.3/patches/single-boot/series) (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) |
| ABI lokal | **8/8 PASS** (ABI build `full` aktif: `18.060` ekspor STG, `3.964` cakupan lokal = `2.888` KMI + `1.076` X6871, `0` CRC mismatch, `0` non-KMI; `candidate.stg` `dabdd8e0…` identik D6; `short.txt` kosong, allowlist tetap 1.076; KCFI build penuh `99` pasangan (`92` langsung), audit lokal `92` pasangan, `0` mismatch; alasan di [`TRACKER.md`](TRACKER-HISTORY.md#316-tahap-d7-display-mml-mdp-vcodec-kamera)) |
| ABI resmi | **NOT RUN** (belum ada `gki/aarch64/abi.stg` KMI 1 resmi) |
| Modul & audit statis | `502` modul (`166` first-stage [165 + trigger], `215` recovery, `316` batch, `17` late), `452` objek OOT, `414` modul berurutan dependensi, GKI `90` + MGK `16` + OOT `416`; `502` `.ko` lulus verifikasi simbol/CRC (`22.789` simbol, `0` unresolved, `0` CRC mismatch); `3/3` struct privat; `72/72` unit test; `check-firmware.py`/`check-defer.py` PASS |
| Uji perangkat | **Boot PASS (boot-only, varian KernelSU; bukti dmesg)** — `sys.boot_completed=1` 31,15 dtk; `KernelSU: on_boot_completed!` 31,36 dtk; `bootanim` SIGKILL 30,79 dtk; stage1 `316/316`, stage2 `17/17`, `failed=0`; log 3,17–83,87 dtk; tanpa panic/Oops/BUG/hung/IOMMU fault; 2 `Call trace` (BT `conninfra` baseline; stack `page allocation failure` order:0 `SatelliteAccess` 63,16 dtk saat direct reclaim, tidak fatal); fungsional D7 ditunda/dilonggarkan; checklist di [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d7) |
| Metode build | Build penuh lab `full-lts` + Single Boot `single-d7`; `Image` `70.324.736` B; lz4 `46.623.850` B; initramfs `25.386.868` B; unpadded base `46.628.864` B / KernelSU `47.140.864` B; ramdisk KernelSU existing (`bbd39805…`) |

**Boot sebelumnya (D6): 7.3.5 LTS + D6 — boot PASS (boot-only, varian KernelSU, bukti dmesg):**

| Atribut | Nilai |
|---|---|
| Image | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) |
| SHA-256 | Base: `93a5ebaa4f9cdcb62a1a3667d0ce34b4c2dbf0c161e3b1bdec1af1df69d845ca` · KernelSU: `0eea692b6d637cc07bd5916083422bb735746787d8562e46c9282c6888205633` |
| MD5 | Base: `2e86d3e0320aab50d2acd335260c2824` · KernelSU: `b8ba46f41ff3843a8ee3ec292f472e63` |
| Kernel release | `7.3.5-android18-0-g01edf3f5566f-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) |
| Build ID | `3299d638545b54cf2d45e7c1c0a845d923e9f589` |
| Baseline revisi | `common` `01edf3f5566f` (`android18-7.3-lts`), device `dadc8751e94e`, vendor `edd0f40f9536` (`dirty=0`); `full.lock` diperbarui ke device `dadc8751e94e` |
| Seri patch | 11 [`common-7.3`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) + 3 [`single-boot`](../../../experiment/7.3/patches/single-boot/series) (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) |
| ABI lokal | **8/8 PASS** (ABI build `full` aktif: `18.060` ekspor STG, `3.964` cakupan lokal = `2.888` KMI + `1.076` X6871, `0` CRC mismatch, `0` non-KMI; `candidate.stg` `dabdd8e0…` identik D5; `short.txt` kosong, allowlist tetap 1.076; KCFI build penuh `99` pasangan (`92` langsung), audit lokal `92` pasangan, `0` mismatch; alasan di [`TRACKER.md`](TRACKER-HISTORY.md#315-tahap-d6-scheduler-task-turbo-vip)) |
| ABI resmi | **NOT RUN** (belum ada `gki/aarch64/abi.stg` KMI 1 resmi) |
| Modul & audit statis | `502` modul (`166` first-stage, `215` recovery, `316` batch, `17` late), `452` objek OOT, `416` runtime; GKI `90` produksi + `42` KUnit; `90` tanda tangan PKCS#7 GKI; `3/3` struct privat; `72/72` unit test; `check-firmware.py`/`check-init.py`/`check-defer.py` PASS |
| Uji perangkat | **Boot PASS (boot-only, varian KernelSU; bukti dmesg)** — `sys.boot_completed=1` 33,74 dtk; `KernelSU: on_boot_completed!` 33,92 dtk; `bootanim` stop 33,47 dtk; stage1 `316/316`, stage2 `17/17`, `failed=0`; tanpa panic/Oops/BUG/hung maupun kernel WARNING pada log 4,055–51,55 dtk; 3 `Call trace` tersisa (`cmdq` 2, BT 1) identik D5; baris first-stage paling awal tidak tercakup karena log mulai 4,055 dtk; fungsional D6 dilonggarkan; varian standar belum diuji terpisah |
| Metode build | Build penuh lab `full-lts` + `single-d6b` (`JOBS=24`); `Image` `70.324.736` B; lz4 `46.667.799` B; initramfs `25.430.611` B; unpadded base `46.673.920` B / KernelSU `47.185.920` B; ramdisk KernelSU existing (`bbd39805…`) |

**Boot sebelumnya (D5): 7.3.5 LTS + D5 — boot PASS (boot-only, varian KernelSU, bukti dmesg):**

| Atribut | Nilai |
|---|---|
| Image | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) |
| SHA-256 | Base: `9bceff0c478823a026ab66065af33aed14ade28746a4c1d246539b0d106b3a2d` · KernelSU: `5ef9360f6a11e8a6679851b4749b00ecce951f592cb2e88d7de765aa0d6517e5` |
| MD5 | Base: `bd5527d929aad51007d034b528951476` · KernelSU: `53ec54ccd2c6b6cbf8356672d64be8db` |
| Kernel release | `7.3.5-android18-0-g01edf3f5566f-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) |
| Build ID | `f1817b436b815ab60aaf9c2d0203576c31008778` |
| Baseline revisi | `common` `01edf3f5566f` (`android18-7.3-lts`), device `b872f53d1f85`, vendor `edd0f40f9536` (`dirty=0`); `full.lock` diperbarui ke device `b872f53d1f85` |
| Seri patch | 11 [`common-7.3`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) + 3 [`single-boot`](../../../experiment/7.3/patches/single-boot/series) (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) |
| ABI lokal | **8/8 PASS** (ABI build `full` aktif: `18.060` ekspor STG, `3.964` cakupan lokal = `2.888` KMI + `1.076` X6871, `0` CRC mismatch, `0` non-KMI; `candidate.stg` `dabdd8e0…`; `short.txt`: 3 tracepoint freq QoS ditambahkan, tanpa perubahan lain; alasan di [`TRACKER.md`](TRACKER-HISTORY.md#314-tahap-d5-dayathermal-gpu-fpsgosbe-cpufreqdvfs)) |
| ABI resmi | **NOT RUN** (belum ada `gki/aarch64/abi.stg` KMI 1 resmi) |
| Modul & audit statis | `502` modul (`166` first-stage, `215` recovery, `316` batch, `17` late), `452` objek OOT, `416` runtime; GKI `90` produksi + `42` KUnit; `90` tanda tangan PKCS#7 GKI; `3/3` struct privat; `100` KCFI dicek (`93` pasangan langsung, `0` mismatch); `72/72` unit test; `check-firmware.py`/`check-init.py`/`check-defer.py` PASS |
| Uji perangkat | **Boot PASS (boot-only, varian KernelSU; bukti dmesg)** — `sys.boot_completed=1` 33,36 dtk; `KernelSU: on_boot_completed!` 33,63 dtk; 169+316+17=502 modul; tanpa panic/Oops/BUG/hung; `sbe_kthread` order-5 dan `page allocation failure` tidak muncul; WARNING `mtk-scpsys`/clk/regulator identik D4/LTS; varian standar belum diuji terpisah |
| Metode build | Build penuh lab `full-lts` + `single-d5` (`JOBS=24`); `Image` `70.324.736` B; lz4 `46.667.085` B; initramfs `25.429.981` B; unpadded base `46.673.920` B / KernelSU `47.185.920` B; ramdisk KernelSU existing (`bbd39805…`) |

**Boot sebelumnya: 7.3.5 LTS + D4 — boot PASS (boot-only, varian KernelSU, bukti dmesg):**

| Atribut | Nilai |
|---|---|
| Image | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) |
| SHA-256 | Base: `85f9e4adc60b63b6a3b729aeff444c567e12c0af4d1cc1229a9a4ca5433c0c5c` · KernelSU: `285cd46448d42932e1e80fb797a17713f0ecf9ac782b99ecb7c4564697359851` |
| MD5 | Base: `1102a17c379c02f5a0b794d989fbccb5` · KernelSU: `3536e4e313f0f8823dd65958b89d0a62` |
| Kernel release | `7.3.5-android18-0-g01edf3f5566f-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) |
| Build ID | `6f7b2c5986162903c5e85dcfc1bcd2622d1fbe35` |
| Baseline revisi | `common` `01edf3f5566f` (`android18-7.3-lts`), device `457c128f62e9`, vendor `edd0f40f9536` (`dirty=0`); `full.lock` tidak berubah |
| Seri patch | 11 [`common-7.3`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) + 3 [`single-boot`](../../../experiment/7.3/patches/single-boot/series) (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) |
| ABI lokal | **8/8 PASS** (ABI build `full` aktif: `18.060` ekspor STG, `3.961` cakupan lokal = `2.888` KMI + `1.073` X6871, `0` CRC mismatch, `0` non-KMI; `candidate.stg` `4cb4f8c7…`; berbeda dari D4 `2ed14af…` karena perubahan stable, rincian di [`TRACKER.md`](TRACKER-HISTORY.md#313-migrasi-pin-common-ke-lts)) |
| Modul & audit statis | `502` modul (`166` first-stage, `215` recovery, `316` batch, `17` late), `452` objek OOT, `416` runtime; GKI `90` produksi + `42` KUnit; `3/3` struct privat, `97` KCFI (`0` mismatch), `72/72` unit test |
| Uji perangkat | **Boot PASS (boot-only, varian KernelSU; bukti dmesg)** — `sys.boot_completed=1` 33,09 dtk; `KernelSU: on_boot_completed!` 33,41 dtk; 169+316+17=502 modul; tanpa panic/Oops/BUG/hung; varian standar belum diuji terpisah |
| Metode build | Build penuh lab `full-lts` + `single-lts` (`JOBS=24`); `Image` `70.324.736` B; unpadded base `46.620.672` B / KernelSU `47.132.672` B; ramdisk KernelSU existing (`bbd39805…`) |

| Atribut | Sebelumnya: 7.3.2 + D4 (Boot PASS, boot-only) | Arsip: 7.3.2 + D3.1 + pin `3006a2e4ab01` (Boot PASS) | Arsip Kontrol: 7.3.1 M6.2 (Boot & TWRP PASS) |
|---|---|---|---|
| Image | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) | `boot-single-7.3-experimental-rama982.img` (64 MiB, header v4, AVB `NONE`) |
| SHA-256 | Base: `539d41801f3a55fca1a88e89743115b616d33bd96cdb38b75223a035337afcc9` · KernelSU: `8cc9c2e26d287755c19d489dda3e749cc2c7bfd0c1cfb813553ffde22b611b19` | Base: `b1748795b1813801fd2d75eadc23e7648ebdce323d0fc523820cec1f44b28aab` · KernelSU: `15f83c5eaefee00b4a9039cf7283bf3b0a8922585436b458df1b8bdef9ef1f2d` | `3e1d16f0a95621e3d9d2f1c54f029c9de59afa3e0e726a64a290797fbd22ac2e` |
| MD5 | Base: `5fb92db73a13ceda2bd06f12893d5376` · KernelSU: `7e489539c8f51985a4e739cf77305202` | Base: `8318ea3a0a0f0215a089adc5c5e3312e` · KernelSU: `6ac8ff715695dd6758c6411b31ddd0bc` | `83fd62dd17a3bc8ca41db769a151117d` |
| Kernel release | `7.3.2-android18-0-g3006a2e4ab01-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) | `7.3.2-android18-0-g3006a2e4ab01-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) | `7.3.1-android18-0-gf737500ce56a-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) |
| Baseline revisi | Manifest D4 (`full.lock` device `457c128f62e9`, vendor `edd0f40f9536`), `common` `3006a2e4ab01`, device `457c128f62e9`, vendor `edd0f40f9536` (`dirty=0`) | Manifest `c56c966`, `common` `3006a2e4ab01`, device `4c3b74deb2f4`, vendor `edd0f40f9536` (`dirty=0`) | Manifest `aaa7012`, `common` `f737500ce56a`, device `380ea964fd06`, vendor `57d846709b26` (`dirty=0`) |
| Seri patch | 10 [`common-7.3`](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) + 3 [`single-boot`](../../../experiment/7.3/patches/single-boot/series) (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) | 10 `common-7.3` + 3 `single-boot` (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) | 10 `common-7.3` + 3 `single-boot` (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) |
| ABI lokal | **8/8 PASS** (kriteria ABI build `full` aktif: `18.060` ekspor STG konsisten, `3.961` cakupan lokal = `2.888` KMI + `1.073` X6871, `0` CRC mismatch, `0` non-KMI; `candidate.stg` `2ed14af…` identik D3.1) | **8/8 PASS** (kriteria ABI build `full` aktif: `18.060` ekspor STG konsisten, `3.961` cakupan lokal = `2.888` KMI + `1.073` X6871, `0` CRC mismatch, `0` non-KMI; `candidate.stg` `2ed14af…` identik D2/D3/D3.1) | **8/8 PASS** (kriteria M5.3 saat audit: `3.961` simbol = `2.886` KMI + `1.075` X6871, `0` CRC mismatch, `0` non-KMI) |
| ABI resmi | **NOT RUN** (belum ada `gki/aarch64/abi.stg` KMI 1 resmi) | **NOT RUN** (belum ada `gki/aarch64/abi.stg` KMI 1 resmi) | **NOT RUN** (pembanding diagnostik Gerrit 4468023 PS6: 6/8) |
| Modul & audit statis | `502` modul (`166` first-stage, `215` recovery, `316` fase 1, `17` fase 2; `452` objek OOT, `416` runtime), `90` produksi + `42` KUnit GKI, `90` sig GKI, `3/3` struct privat, `97` KCFI (`0` mismatch), `72/72` unit test | `502` modul (`166` first-stage, `215` recovery, `316` fase 1, `17` fase 2; `452` objek OOT, `416` runtime), `90` sig GKI, `3/3` struct privat, `97` KCFI (`0` mismatch), `72/72` unit test | `502` modul (`166` first-stage, `215` recovery, `316` fase 1, `17` fase 2), `90` sig GKI, `12` `runqueues` (`5.312` B), `3/3` struct privat, `90` KCFI |
| Uji perangkat | **Boot Android 17 PASS (boot-only; bukti dmesg)** — `sys.boot_completed=1` 33,80 dtk; fungsional lanjutan dilonggarkan sampai bug jelas | **Boot Android 17 PASS (boot-only; konfirmasi pengguna)** (15 Desember 2026; rincian log `dmesg` belum dilampirkan) | **Boot Android 17 + sentuhan TWRP PASS** (14 Desember 2026) |
| Metode build | Build penuh lab `full-p73` (refresh modul ke pin D4) + `single-d4` (`46.649.344` B base / `47.161.344` B KernelSU unpadded, `JOBS=24`); GKI `90+42`; audit lokal 8/8; ramdisk KernelSU existing | Build penuh lab `full-p73` + `single-p73` (`46.641.152` B base / `47.153.152` B KernelSU unpadded, `JOBS=24`); GKI `90+42`; audit lokal 8/8; ramdisk KernelSU existing | GKI inkremental + relink Single Boot di atas cache M4 |

Arsip boot sebelumnya: **7.3.2 + D1** (`715adc54251f`/`373c51c28a58`, manifest
`9537a20`) — SHA-256 base `3236f96b…`, KernelSU `61edf13f…`; MD5 base
`df5a6aa9…`, KernelSU `8f0e14d8…`; `46.391.296` B base unpadded.
**7.3.2 + D2** (`e18bd02fd975` device, `373c51c28a58` vendor) — SHA-256 base
`ca13fb5f…`, KernelSU `3e15fa03…`; MD5 base `a5137cc6…`, KernelSU `e0447162…`;
`46.612.480` B base / `47.124.480` B KernelSU unpadded. D2 tidak diuji
terpisah; seluruh commit D2 tercakup pada boot D3.
**7.3.2 + D3.1 pin `3859d07ba248`** (`4c3b74d` device, `edd0f40` vendor) —
SHA-256 base `3f59188c…`, KernelSU `cf5a2d42…`; MD5 base `fc249702…`, KernelSU
`4420e11d…`; `46.641.152` B base / `47.153.152` B KernelSU unpadded. Tidak
diuji boot terpisah; seluruh perbaikan D3.1 tercakup pada promosi
`3006a2e4ab01`.
**7.3.2 + D4** (`457c128` device, `edd0f40` vendor) — SHA-256 base
`539d4180…`, KernelSU `8cc9c2e2…`; MD5 base `5fb92db7…`, KernelSU
`7e489539…`; `46.649.344` B base / `47.161.344` B KernelSU unpadded. Build
penuh, Single Boot, dan 8/8 ABI lokal lulus; **boot PASS (boot-only)**.

## Status Uji Perangkat & Subsistem

Pengujian perangkat dijalankan di **Infinix GT 20 Pro (`Infinix X6871`,
Android 17)**. Pada 17 Desember 2026, perangkat menjalankan D7.2 KernelSU.
Hang sesi kedua pada D7.1 tidak terulang. Hasil D6 KernelSU sebelumnya
berasal dari 16 Desember 2026. Data log D6 yang
tersedia mencakup 4,055–51,55 dtk. Boot `7.3.5 + D5` sebelumnya juga PASS
(boot-only, varian KernelSU, bukti dmesg). Boot `7.3.5 + D4` sebelumnya juga
PASS (boot-only, varian KernelSU). Boot D4
sebelumnya memakai `7.3.2-android18-0-g3006a2e4ab01-dirty-4k` (Build ID
`c5e6b185eebb5b849a9d45afd42e121f3b746b4d`, cocok dengan `single-d4`) dan
boot D3 memakai `7.3.2-android18-0-g3859d07ba248-dirty-4k`; hasil perangkat
lain di bawah ini masih dari 7.3.2 dan varian standar LTS/D5 belum diuji
terpisah.

**Boot 7.3.5 LTS + D6 (boot-only, 16 Desember 2026, bukti dmesg):**

- Kernel `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID
  `3299d638545b54cf2d45e7c1c0a845d923e9f589` (cocok dengan `single-d6b`);
  varian KernelSU. Log yang tersedia mencakup 4,055–51,55 dtk; baris awal
  boot sebelum 4,055 dtk dan baris muat first-stage paling awal tidak
  tercakup.
- `sys.boot_completed=1` action pertama 33,739 dtk; `KernelSU:
  on_boot_completed!` 33,924 dtk; `bootanim` dihentikan 33,473 dtk;
  `NetBpfLoad: success.` 16,543 dtk dan `netd1shot` exit 0 16,584 dtk.
- `single_boot_modload: stage1 done: loaded=316 existed=0 failed=0
  stashed=17`; `stage2 done: loaded=17 existed=0 failed=0`; 81 baris
  `init: Loaded kernel module` terlihat pada segmen ini (termasuk
  `single_boot_dlkm.ko`). Image berisi 502 modul.
- `Task-Turbo: Initializing HMP scheduler done` 6,655 dtk; `task_turbo_feats`
  diubah ke 15/0 pukul 37,197/37,452 dan 42,217/44,610 dtk;
  `scheduler: min_cap_orig_cpu = 0` 6,132 dtk; `core_ctl: en=0` 8,644 dtk.
- Tidak ada panic, Oops, kernel BUG, hung task, IOMMU fault, `page allocation
  failure`, `sbe_kthread`, `AppInit1`, maupun `WARNING:` kernel pada segmen
  log, termasuk WARNING `mtk-scpsys`/clk/regulator yang tercatat pada D5.
  Tiga `Call trace` tersisa adalah `cmdq` channel request fail (2) dan
  `btmtk_btif_send_and_recv` (1), sama dengan baseline D5.
- Penandaan task top-app, default mode VIP, hook VIP, force pause, dan stress
  workqueue uclamp belum dapat diverifikasi dari boot-only dmesg; checklist
  fungsional D6 ada di
  [`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d6).

**Boot 7.3.5 LTS + D5 (boot-only, 16 Desember 2026, bukti dmesg):**

- Kernel `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID
  `f1817b436b815ab60aaf9c2d0203576c31008778` (cocok dengan `single-d5`);
  varian KernelSU (`kernelsu.ko` existing, `KernelSU version 32769`). Varian
  standar belum diuji terpisah.
- `sys.boot_completed=1` action pertama 33,36 dtk; `KernelSU:
  on_boot_completed!` 33,63 dtk; `bootanim` dihentikan 33,12 dtk;
  `NetBpfLoad: success.` 15,98 dtk dan `netd1shot` exit 0 16,04 dtk. Sentuhan
  `goodix` dan `Task-Turbo` aktif. Log mencakup 0–50,92 dtk.
- 502 modul termuat: 169 lewat init + 316 batch stage1 + 17 late stage2;
  `failed=0` pada kedua stage (`stage1 done` 7,19 dtk, `stage2 done` 8,35
  dtk; `single_boot_dlkm.ko` termuat 7,19 dtk).
- Tidak ada panic, Oops, kernel BUG, hung task, IOMMU fault, `invalid
  destroy`, atau IPI timeout. WARNING `mtk-scpsys`/clk/regulator identik D4
  (8 `WARNING` di 4,08 dtk; 13 `Call trace` setara baseline — stack cmdq/
  conninfra, tanpa stack alokasi). `sbe_kthread` order-5 **tidak muncul** dan
  tidak ada `page allocation failure` dalam seluruh log; `AppInit1` order:0
  dari boot LTS+D4 juga tidak muncul pada log ini.
- Sanity boot D5: `mtk_freq_qos_init: nr_cpus: 8` dan `mtk_freq_qos init`
  (6,62 dtk) tanpa error registrasi hook; `mtk-pmic-temp mt6363_temp` dan
  `mt6368_temp` menyelesaikan probe kalibrasi (6,43 dtk); parse
  `mtk_battery_oc_throttling` (`oc-thd-h/l`, 6,32 dtk) dan
  `fpsgo_cpu_policy_init` policy 0/4/7 berjalan. Log termal mencatat `[D]`
  4266/5500/6400/2667; verifikasi unit `dram_data_rate` via sysfs dan
  governor `sugov_ext` + thermal throttling belum dilakukan.
- Noise non-D5 identik dengan baseline LTS+D4: 345 log `.gnu.linkonce.
  this_module section size must match` dari percobaan modul vendor, kegagalan
  `insmod` stock (`fpsgo.ko`, gps/bt `Exec format error`), `cfg80211: failed
  to load regulatory.db`, dan taint `kernelsu` unsigned.

```text
[    7.191473] single_boot_modload: stage1 done: loaded=316 existed=0 failed=0 stashed=17 (24376 KiB, 1953 ms)
[    7.191558] init: Loaded kernel module /lib/modules/single_boot_dlkm.ko
[    8.349763] single_boot_modload: stage2 done: loaded=17 existed=0 failed=0 (936 ms)
[   33.358160] init: processing action (ro.boot.mode=normal && ro.vendor.tran.anti.crack.p7.support=1 && sys.boot_completed=1) from (/system/etc/init/hw/init.rc:1241)
[   33.629245] KernelSU: on_boot_completed!
```

**Boot 7.3.5 LTS + D4 (boot-only, 16 Desember 2026, bukti dmesg):**

- Kernel `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Build ID
  `6f7b2c5986162903c5e85dcfc1bcd2622d1fbe35`; varian KernelSU (`kernelsu.ko`
  existing, `KernelSU version 32769`). Varian standar belum diuji terpisah.
- `sys.boot_completed=1` action pertama 33,09 dtk; `KernelSU:
  on_boot_completed!` 33,41 dtk; `bootanim` dihentikan 32,70 dtk; `su`/`ksud`
  dipanggil 47,37 dtk. Sentuhan `goodix` dan `Task-Turbo` aktif.
- 502 modul termuat: 169 lewat init + 316 batch stage1 + 17 late stage2;
  `failed=0` pada kedua stage. `NetBpfLoad: success.` dan `netd1shot` exit 0.
- Tidak ada panic, Oops, kernel BUG, hung task, IOMMU fault, `invalid destroy`,
  atau IPI timeout. WARNING `mtk-scpsys`/clk/regulator identik D4; `sbe_kthread`
  order-5 tidak muncul. Muncul `AppInit1: page allocation failure: order:0`
  (41,62 dtk) saat memori rendah; non-fatal, D5.3-1 belum diterapkan pada
  boot tersebut.

```text
[    7.072841] single_boot_modload: stage1 done: loaded=316 existed=0 failed=0 stashed=17 (24376 KiB, 1888 ms)
[    8.089514] single_boot_modload: stage2 done: loaded=17 existed=0 failed=0 (852 ms)
[   33.412240] KernelSU: on_boot_completed!
[   41.619001] AppInit1: page allocation failure: order:0, mode:0xc0d60(GFP_NOFS|__GFP_HIGH|__GFP_ZERO|__GFP_COMP|__GFP_NOMEMALLOC), nodemask=(null),cpuset=background,mems_allowed=0
```

**Boot kandidat promosi (15 Desember 2026, konfirmasi pengguna):**

- Image `7.3.2 + D3.1 + pin 3006a2e4ab01` dinyatakan **boot PASS** oleh
  pengguna. Rincian log (`sys.boot_completed`, jumlah modul, `WARNING`
  `mtu3`/`cache_parity`, status `KernelSU`) belum dilampirkan sehingga belum
  dikutip di dokumen ini.
- Build penuh, Single Boot, dan audit lokal **8/8** untuk image tersebut lulus;
  uji fungsional tetap ditunda/dilonggarkan sampai muncul bug yang terasa
  (keputusan global 16 Desember 2026).

**Uji boot 7.3.2 + D3 (boot-only, 15 Desember 2026 WIB):**

- `sys.boot_completed=1` mulai diproses pada 32,98 dtk; layar sentuh, unlock,
  dan UI berjalan; tidak ada panic, Oops, BUG, atau hung task.
- `502/502` modul termuat: `316` fase 1 + `17` fase 2 (`failed=0`) + `169`
  lewat init termasuk `single_boot_dlkm.ko`; cocok dengan `modules.json`.
- Jalur normal D3 terlihat: FM probe family `0x6983`/host `0x6895` lalu dibuka
  dan ditutup audio HAL tanpa timeout; ConnSCP `conap_scp_init DONE` dan
  `conap ready` tanpa `ipi_send fail`; `ccmni0`→HW queue3, `ccmni1`/`ccmni2`→
  queue0, dengan trafik RX/TX pada `ccmni1`. Tidak ada timeout FM, kegagalan
  IPI, atau transisi Q1→Q0 sehingga kriteria fungsional D3 belum teruji.
- Dua `WARNING` kernel tersisa dari trace event `mtu3` dan `cache_parity`;
  keduanya diperbaiki di D3.1 (verifikasi boot masih menunggu).

**Tindak lanjut kernel D3.1 dan promosi pin:** empat commit (`d7e5713`,
`4c3b74d`, `ddb3e94`, `edd0f40`) ikut dibangun ulang dalam build penuh
`7.3.2` pada pin `3006a2e4ab01`; hasilnya `502` modul, GKI `90+42`, **8/8 ABI
lokal**, `candidate.stg` identik D3 (`2ed14af…`), dan boot PASS menurut
konfirmasi pengguna. Ramdisk KernelSU existing dipakai tanpa rebuild karena
tidak ada perubahan source KernelSU. Rincian log `dmesg` dan status
`WARNING`/`KernelSU` belum dilampirkan; uji fungsional D3/D2 tetap
ditunda/dilonggarkan sampai muncul bug yang terasa (keputusan global
16 Desember 2026).

**Boot 7.3.2 + D4 (boot-only, 15 Desember 2026, bukti dmesg):**

- `sys.boot_completed=1` mulai diproses pada 33,80 dtk; `KernelSU:
  on_boot_completed!` pada 34,01 dtk; launcher menjadi top activity pada
  26,90 dtk dan `bootanim` dihentikan pada 33,39 dtk. Tidak ada panic, Oops,
  BUG, hung task, `invalid destroy`, `Force reset time out`, atau IPI timeout.

```text
[   33.797445] init: processing action (ro.boot.mode=normal && ro.vendor.tran.anti.crack.p7.support=1 && sys.boot_completed=1) from (/system/etc/init/hw/init.rc:1241)
[   34.012529] KernelSU: on_boot_completed!
[    6.078663] scp_ipidev (with 59 IPI) has registered.
[    7.429076] [SCP] recovery success
```

- Log perangkat mencakup 3,21–50,26 dtk; `log_buf_len=2m` sehingga awal
  boot (±3,2 dtk pertama) terpotong *ring buffer*. Tercatat 138 baris
  `init: Loaded kernel module` yang terlihat (bukan seluruh 502 modul);
  tidak ada kegagalan load modul D4. `gps_scp.ko` gagal `Exec format error`
  dan noise GPU/GED/AVB juga ada di log D3 (pre-existing).
- Bukti subsistem D4: SCP mendaftarkan `59` IPI, `[SCP] recovery success`,
  dan logger notify tanpa timeout; VCP menyelesaikan `vcp_device_probe`,
  `vdec`/`venc` probe dan buka/tutup codec sekitar 39 dtk dengan
  `vcp_enable_pm_clk`/`vcp_disable_pm_clk` tanpa error; APUSYS
  `apu_top`/`reviser`/`mdw_init` terdaftar, tetapi registrasi driver belum
  membuktikan MDW terikat. Lihat [kegagalan attach](TRACKER-HISTORY.md#319-d72-dan-kamera).
  Tidak ada IOMMU fault atau
  `already mapped`; `[cmdq][err] no gce-event-names` (94×), `channel request
  fail` (2×), dan `hw trace client is null` (2×) identik dengan log D3.
- `WARNING` baru dibanding log D3: `mtk-scpsys`/clk/regulator saat probe
  kamera (`cam_ya_larbx already disabled`, `unbalanced disables for 6_vbuck3`,
  `Failed to power off domain cam_main(-5 1)`) dan `sbe_kthread` gagal
  alokasi order-5 pada 42,07 dtk; keduanya bukan dari file yang diubah D4
  (lihat [`TRACKER.md`](TRACKER-HISTORY.md#312-warning-boot-d4-mtk-scpsysclkregulator-dan-alokasi-sbe)).
  `WARNING` trace event `mtu3` dan `irq/manage` dari log D3 tidak muncul lagi.
- Uji fungsional D4 yang belum tercakup log ini: stress secure CMDQ/IOMMU/
  heap, rescue/WDT SCP, WDT VCP, ENQ/RUN/RUN_STALE NPU/MDLA, error `run_cmd`,
  dan verifikasi log MDW/reviser tanpa pointer mentah. Log masih memuat
  pointer pre-existing dari `hw_logger_buf_alloc()` dan `apu_config_setup()`
  (sama dengan log D3, di luar patch APU-3).

**Build dan audit D4:** 20 commit atomik (`41653e0`..`457c128`) membentuk
build penuh `full-p73` dan Single Boot `single-d4` (standar + KernelSU).
Hasilnya `502` modul, GKI `90+42`, `3/3` private struct, `97` pasangan KCFI
`0` mismatch, `72/72` unit test, dan **8/8 ABI lokal** kriteria aktif;
`candidate.stg` identik dengan D3.1 (`2ed14af…`) sehingga tidak ada perubahan
ABI. APU-5 (`dma_fence_signal()` return check) gugur karena API 7.3 `void`.
Kandidat D4 **boot PASS (boot-only)**; checklist fungsional lanjutan
(dilonggarkan sampai bug jelas) tercantum di
[`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d4-boot-only-pass-fungsional-dilonggarkan).

**Build dan audit D5:** 13 commit atomik (`1d88d52`..`b872f53`, device)
membentuk build penuh `full-lts` dan Single Boot `single-d5` (standar +
KernelSU) pada pin `7.3.5` LTS (`01edf3f5566f`). Hasilnya `502` modul, GKI
`90+42`, `452` objek OOT, `416` runtime, `90` tanda tangan PKCS#7, `3/3`
private struct, `100` KCFI dicek (`93` pasangan langsung, `0` mismatch),
`72/72` unit test, dan **8/8 ABI lokal** kriteria aktif; allowlist X6871
menjadi `1.076` simbol (`1.073` → `1.076`) untuk tiga tracepoint freq QoS
yang diimpor `cpudvfs.ko`; `candidate.stg` `dabdd8e0…` berbeda dari
`4cb4f8c7…` hanya karena tiga simbol itu. `check-firmware.py`,
`check-init.py`, dan `check-defer.py` PASS. Kandidat D5 **boot PASS
(boot-only, varian KernelSU, bukti dmesg; rincian di bagian Status Uji
Perangkat)**; checklist fungsional D5 (dilonggarkan sampai bug jelas)
tercantum di
[`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d5).

**Build dan audit D6:** 10 commit atomik (`31418a6`..`dadc875`, device)
membentuk build penuh `full-lts` dan Single Boot `single-d6b` (standar +
KernelSU) pada pin `7.3.5` LTS (`01edf3f5566f`). Hasilnya `502` modul, GKI
`90+42`, `452` objek OOT, `416` runtime, `90` tanda tangan PKCS#7, `3/3`
private struct, KCFI build penuh `99` pasangan (`92` langsung, `0` mismatch)
dan audit lokal `92` pasangan (`0` mismatch), `72/72` unit test, serta
**8/8 ABI lokal** kriteria aktif; allowlist tetap `1.076` simbol dan
`candidate.stg` `dabdd8e0…` identik D5 (`short.txt` kosong). `check-firmware.py`,
`check-init.py`, dan `check-defer.py` PASS. Kandidat D6 **boot PASS (boot-only,
varian KernelSU, bukti dmesg; log 4,055–51,55 dtk)**; checklist fungsional D6
(dilonggarkan sampai bug jelas) tercantum di
[`MTK-COMMON-PLAN.md`](MTK-COMMON-D4-D8.md#rencana-uji-perangkat-d6).

| Subsistem / Komponen | Status | Bukti / Catatan |
|---|---|---|
| Migrasi LTS 7.3.5 | **Boot PASS (boot-only, varian KernelSU; bukti dmesg)** | `sys.boot_completed=1` 33,09 dtk; `KernelSU: on_boot_completed!` 33,41 dtk; 502 modul; WARNING scpsys/clk/regulator sama dengan D4; `AppInit1` order:0 saat memori rendah; varian standar belum diuji terpisah |
| Boot Android 17 | **PASS (7.3.2 + D4, boot-only; bukti dmesg)** | `sys.boot_completed=1` 33,80 dtk; launcher/touch/haptic/KernelSU aktif; tanpa panic/Oops/BUG/hung. Boot D3.1 PASS (konfirmasi pengguna) dan D3 PASS (`sys.boot_completed=1` 32,98 dtk) |
| Tindak lanjut kernel D3.1 | **Build + 8/8 ABI lokal + boot PASS (konfirmasi pengguna)** | `mtu3` trace event, `cache_parity` IRQ, FM `hw_id`/retry (`d7e5713`, `4c3b74d`, `ddb3e94`, `edd0f40`); rincian `WARNING` dari log boot belum dilampirkan |
| Tahap D4 (fabric, SCP/VCP, APUSYS) | **Build + Single Boot + 8/8 ABI lokal + boot PASS (boot-only; bukti dmesg); fungsional dilonggarkan sampai bug jelas** | 20 commit `41653e0`..`457c128` (device); 19 kandidat diterapkan, APU-5 gugur (API `void`); STG identik D3.1; boot 33,80 dtk; checklist fungsional & WARNING scpsys/SBE di [`TRACKER.md`](TRACKER-HISTORY.md#311-tahap-d4-fabric-scpvcp-dan-apusys) |
| Tahap D5 (daya/thermal, GPU, FPSGO/SBE, CPUFreq) | **Build + Single Boot + 8/8 ABI lokal + boot PASS (boot-only; bukti dmesg); fungsional dilonggarkan sampai bug jelas** | 13 commit `1d88d52`..`b872f53` (device); 13 kandidat diterapkan; allowlist `1.076`; `candidate.stg` `dabdd8e0…`; boot 33,36 dtk; 502 modul, WARNING scpsys/clk/regulator identik D4, tanpa `page allocation failure`/`sbe_kthread` order-5; checklist fungsional di [`TRACKER.md`](TRACKER-HISTORY.md#314-tahap-d5-dayathermal-gpu-fpsgosbe-cpufreqdvfs) |
| Tahap D6 (scheduler, Task Turbo, VIP) | **Build + Single Boot + 8/8 ABI lokal + boot PASS (boot-only, varian KernelSU, bukti dmesg); fungsional dilonggarkan sampai bug jelas** | 10 commit `31418a6`..`dadc875` (device); 8 kandidat diterapkan (+2 hardening); default `tt_vip_enable=2`, hook VIP GPL, tracepoint `cgroup_attach_task`; allowlist tetap `1.076`; `candidate.stg` `dabdd8e0…` identik D5; boot 33,74 dtk (log 4,055–51,55 dtk), stage1 316/316 + stage2 17/17 `failed=0`, tanpa kernel WARNING/panic; checklist di [`TRACKER.md`](TRACKER-HISTORY.md#315-tahap-d6-scheduler-task-turbo-vip) |
| TWRP & sentuhan recovery | **PASS di 7.3.1 (re-uji 7.3.2 terbuka)** | Sentuhan `gtx8_spi` terbukti aktif di M6.2 (`7.3.1`) dengan patch `firmware_class.path` yang sama (`7341e46`, `f74a5f2`); perlu konfirmasi ulang di 7.3.2 |
| Layar sentuh (`gtx8_spi`) | **Terdeteksi (7.3.2)** | Terbaca di `Device Info HW` (`gtx8_spi (spi2.0)`) dan berfungsi di Android 17; uji report rate / gesture M7 terbuka |
| SensorHub & sensor | **Terdeteksi (7.3.2)** | `lsm6dsvq_acc`, `lsm6dsvq_gyro`, `stk35f62_als`, `Elliptic`, `mmc5603` aktif di `Device Info HW`; konfirmasi `dmesg` bebas warning workqueue menunggu M7 ([`TRACKER.md`](TRACKER-HISTORY.md#31-alloc_workqueue-tanpa-wq_percpuwq_unbound-warning-kernelworkqueuec5951)) |
| Daya & pengisian (`mt6375`) | **Terdeteksi (7.3.2)** | PMIC `mt6375 (i2c 5-0034)` (`USE PMIC`) aktif di `Device Info HW`; uji fast charge & thermal M7 terbuka |
| Seluler / Modem | **Terdeteksi + data CCMNI (7.3.2 + D3)** | Indikator dual SIM aktif; `ccmni1` menunjukkan RX/TX pada boot D3; panggilan, IMS penuh, dan transisi Q1→Q0 belum diuji |
| Wi-Fi (`CONSYS_MT6895`) | **Tersambung (7.3.2)** | `CONSYS_MT6895` terdeteksi dan ikon Wi-Fi tersambung di status bar; uji throughput & Bluetooth M7 terbuka |
| Audio (`fs15xx`, `mt6895mt6368`) | **Terdeteksi (7.3.2)** | Speaker `fs15xx (i2c 6-0034, i2c 6-0035)` & suara `mt6895mt6368` terdeteksi; uji playback/mikrofon/panggilan M7 terbuka |
| NFC (`nxp,pn544`) | **Terdeteksi (7.3.2)** | Terdeteksi di `i2c 3-0028`; uji tap/emulasi kartu M7 terbuka |
| Sidik jari (`tran_keys`) | **Terdeteksi (7.3.2)** | Perangkat terdeteksi di `Device Info HW`; uji enroll/unlock M7 terbuka |
| Kamera, codec video, Mali GPU | **Belum diuji aktif** | Mali `r54p1` terinisialisasi saat boot; uji foto/rekam video/playback/game M7 terbuka |
| Haptic, LED AW22127, GPS, Iris5 | **Belum diuji aktif** | Uji fungsional M7 belum dijalankan |
| Scheduler, PELT, VIP, IncFS | **Boot PASS (D6); uji runtime/fungsional belum** | Audit statis & host lulus (termasuk `notify_poll` Rust Binder dan D6); uji CPU pause/NOHZ/migrasi, `TF_DEFER_COMPLETE`, kapasitas 512 B, dan instalasi IncFS M7–M8 terbuka |
| Stabilitas & suspend/resume | **Belum diuji** | Uji deep sleep, reboot berulang, suhu, dan daya M8 terbuka |

## Ringkasan Fase M0–M8

Detail lengkap hasil M1–M6.1 tersimpan di [`BRINGUP-LOG.md`](BRINGUP-LOG.md).

| Fase | Status | Ringkasan |
|---|---|---|
| M0 — Baseline | **Selesai (diperbarui ke 7.3.5 LTS `01edf3f5566f`)** | 52 proyek terkunci (`common` `01edf3f5566f`, Kleaf `f52b9bdfe10e`, Clang `r596125`, Rust `1.98.1.p1`), ruang kerja terpisah dari 6.18 |
| M1 — GKI & MGK | **Selesai** | 3 target GKI arm64 4 KiB (`90` modul produksi + `42` KUnit; `18.060` ekspor full, `17.995` stock) dan analisis MGK lulus |
| M2 — Modul minimum | **Selesai** | 448 objek OOT dikompilasi; daftar modul ditunda beserta konsumennya tercatat |
| M3 — Integrasi `full` | **Selesai** | Scheduler, PELT, Task Turbo, VIP Engine, Rust Binder (7 hook + `TF_DEFER_COMPLETE` adaptasi `notify_poll`), Hiber, dan adaptor codec pulih; `522` modul lulus `modpost` & audit fitur M3.6 |
| M4 — Single Boot | **Selesai** | Image Single Boot 64 MiB (`502` modul, `90` tanda tangan GKI PKCS#7 valid, DTB/DTBO stock utuh; varian standar + KernelSU `32769`) |
| M5 — Verifikasi ABI lokal | **Selesai (lokal 7.3.2; 7.3.5 LTS lulus)** | Audit M5.3 `7.3.2` (`3.961` simbol = `2.888` KMI + `1.073` X6871, `df3fdcc`) lulus **8/8 lokal** dengan kriteria saat itu. Kriteria aktif (ABI build `full` terbaru + allowlist `x6871.raw`) juga lulus **8/8 lokal** pada build 7.3.2 + D2, D3, D3.1, promosi `3006a2e4ab01`, D4 (15 Desember 2026), 7.3.5 LTS + D4, 7.3.5 LTS + D5, dan 7.3.5 LTS + D6 (16 Desember 2026); build independen bersih M5.6 pada 7.3.5 terbuka; ABI resmi **NOT RUN** |
| M6 — Boot pertama & TWRP | **Selesai (M6.2 · 7.3.2 boot); boot 7.3.5 LTS + D4, D5, dan D6 PASS (boot-only, varian KernelSU, bukti dmesg)** | Patch firmware recovery (M6.1) + kompatibilitas `netbpfload` & SELinux `firmware_load` (M6.2); Android 17 boot penuh pada `7.3.2` + D1, D3, D3.1, dan D4 (`sys.boot_completed=1` 33,80 dtk; boot-only; bukti dmesg D4); boot 7.3.5 LTS + D4 PASS (boot-only, varian KernelSU, bukti dmesg; `sys.boot_completed=1` 33,09 dtk); boot 7.3.5 LTS + D5 PASS (boot-only, varian KernelSU, bukti dmesg; `sys.boot_completed=1` 33,36 dtk, 502 modul, tanpa `page allocation failure`); boot 7.3.5 LTS + D6 PASS (boot-only, varian KernelSU, bukti dmesg; `sys.boot_completed=1` 33,74 dtk, log 4,055–51,55 dtk) |
| M7 — Hardware inti | **Terbuka (verifikasi fungsional dilonggarkan sampai muncul bug jelas)** | Checklist verifikasi aktif seluruh subsistem, re-uji TWRP/KernelSU di 7.3.5 LTS, dan regresi terhadap `6.18-lts` |
| M8 — Kandidat harian | **Terbuka** | Uji stabilitas berulang, build independen bersih seri final, dan syarat **8/8 ABI resmi** untuk rilis |

## Perintah Kerja Cepat

Jalankan dari root workspace 7.3 dengan `MANIFEST_ROOT` menunjuk ke checkout manifest:

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
# 1. Tes unit manifest (dari $MANIFEST_ROOT)
python3 -B -m unittest discover -s tests

# 2. Verifikasi firmware multi-path pada salinan common
python3 "$profil/tests/check-firmware.py" ../full-73/common

# 3. Verifikasi lokal 8/8 pada hasil build Single Boot
"$profil/tools/audit-m5.sh" --local ../full-73 ../single-73 ../audit-local-73
# Saat pin/konfigurasi/seri patch common berubah, tambahkan dump STG sebelumnya:
# "$profil/tools/audit-m5.sh" --local ../full-73 ../single-73 ../audit-local-73 ../audit-lama/candidate.stg
```

Lihat [`BUILD.md`](../../7.3/build/README.md) untuk alur lengkap sinkronisasi, build `full`, pengemasan Single Boot, dan build independen bersih.

Untuk iterasi modul saja dengan `common`/seri patch tetap, gunakan
`tools/refresh-full-modules.sh` lalu tahap `objects`..`runtime`; lihat
[`BUILD.md`](../../7.3/build/manual.md#iterasi-modul-saja-tanpa-bangun-ulang-gki).
