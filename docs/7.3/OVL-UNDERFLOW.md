<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Analisis OVL Underflow Video YouTube 7.3

Diperbarui: 2026-12-17 (UTC)

> Referensi teknis untuk video YouTube yang rusak setengah layar pada
> `7.3.5 LTS + D7.3`. Status uji perangkat terkini dan hash image rujukan ada
> di [`STATUS.md`](STATUS.md); isu aktif lain ada di [`TRACKER.md`](TRACKER.md).

## Ringkasan

- **Terbuka.** Simulasi C menemukan kasus saat driver mengaktifkan layer
  kanan berukuran 0 × 0 tepat di batas dua pipe. Kandidat P0 sudah diuji
  di perangkat dan gejala rusak layar tetap muncul; penanda `ovl_split`
  tidak pernah tercatat. Penyebab underflow di perangkat belum
  terkonfirmasi.
- **Kandidat P0** di device `122cf683e594` sudah masuk `full.lock`.
  [Uji host](#implementasi-p0-dan-uji-regresi), build penuh, Single Boot
  standar + KernelSU, dan audit ABI lokal **8/8 PASS** lulus;
  `mediatek_drm_v1.ko` memuat penanda `ovl_split`. Uji perangkat:
  **gejala bertahan**. Hash image ada di
  [`STATUS.md`](STATUS.md#image-rujukan).
- **Hasil P1:** underflow terjadi pada frame yang memakai komposisi OVL
  langsung AFBC + RPO/RSZ saat rotasi ke lanskap, bukan pada frame output
  MML decouple. ROI, split, pitch, AFBC, dan sumber DRAM kedua pipe cocok
  dengan perhitungan driver. Rincian di [hasil P1](#hasil-p1).
- **Kandidat terdampak:** `7.3.5 LTS + D7.3`, Build ID
  `a9753b8a61fb462aa482f05e7f4245a7d7b0ae60`, kernel
  `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Android
  `X6871-17.0.0.101(OP001PF001AZ)` (17 Desember 2026).
- **Gejala:** video YouTube rusak setengah layar saat ditampilkan kecil di
  mode lanskap dengan overlay komentar di samping. Screenshot dan scrcpy
  menampilkan gambar normal. Ini mengarahkan pemeriksaan ke jalur scanout,
  tetapi kedua tangkapan itu tidak memverifikasi isi setiap plane hardware.
- **Baseline D7.3** memakai `common` `01edf3f5566f`, device `43badc2a304a`
  dan vendor `1ae0e195893c`. Perubahan fungsional sejak D7.2 terbatas pada
  `imgsensor.ko`. Belum ada bukti regresi DRM khusus D7.3.

## Bukti log (17 Desember 2026, WIB)

Kronologi mengikuti kutipan log perangkat dari analisis awal di manifest
`388cb44`. Log mentah sesi ini tidak tersedia saat analisis ulang. Poin 1–2
mencakup kejadian pertama yang disertai kerusakan gambar.

1. Pada 10.16.05 HWC meminta 60 Hz dan mencatat
   `IRIS_LOG_SERV: SetActiveConfig: 1080x2436@60` dan
   `setActiveConfigWithConstraints():4925), config:2`, diikuti
   `IRIS_LOG_MTPQ: Call setDispPQBufHandle() failed` dan
   `Binder transaction failure ... error: -13 (Permission denied)`. HWC
   mencatat jeda maksimum sekitar 10,3 dtk lalu 7,4 dtk dalam dua sampel
   `updateFps():4458), (type:1, mode:2) fps:0.266431,dur:11259.96,max:10345.03,min:8.64`
   dan `fps:0.134949,dur:7410.23,max:7410.23,min:7410.23`. Pesan
   `C2IgbaBuffer: Waiting a sync fence failed 110 aidl(1: 1)` muncul 35 kali
   (10.16.02–10.16.25) dan
   `SurfaceFlinger: trackPendingFrame: Too many pending frames` berulang.
2. Pada 10.16.23 HWC meminta kembali `1080x2436@120`; FPS pulih
   (`fps:76.809280,dur:1002.48,max:21.55,min:7.46`) pada 10.16.24. Setelah itu
   kernel mencatat burst
   `[DISP][E]mtk_drm_crtc_check_ovl_status CRTC0 ovl status error:0x5`
   sebanyak 33 kali (10.16.25–10.16.27) disertai dump CMDQ, lalu
   `[DISP][E][IRQ] OVL1_2L: frame underflow! 0 reqs are smi hang, cnt=...`
   dan baris yang sama untuk `OVL3_2L`. Counter naik sekitar 120×/dtk saat
   120 Hz dan sekitar 60×/dtk setelah kernel mencatat perubahan ke 60 Hz pada
   10.16.27 (`mtk_drm_crtc_mode_check++ from 1 to 2`,
   `mtk_panel_ext_param_set set mode=2 FPS from 120 to 60`,
   `drm_invoke_fps_chg_callbacks,new_fps =60`). Underflow berlanjut sampai
   layar dimatikan sekitar 10.18.41, jauh setelah dekode video berhenti.
3. Kejadian kedua sekitar 10.20.14 saat layar dimatikan dan mode 120→144:
   lima `ovl status error:0x5`, lalu
   `mtk_drm_crtc_mode_check++ from 1 to 0`,
   `mtk_panel_ext_param_set set mode=0 FPS from 120 to 144`, `_iris_switch()`,
   dan `iris_lightoff`. Tidak ada underflow berkelanjutan setelah layar mati.

## Pembagian layer di batas dual-pipe

Pada MT6895, jalur utama dimulai dari `OVL1_2L → OVL0 → RDMA0` dan jalur
pasangannya dari `OVL3_2L → OVL1 → RDMA2` (`mtk_drm_drv.c`, tabel
`mt6895_mtk_ddp_main` dan `mt6895_mtk_ddp_dual_main`). Rujukan driver
berikut relatif terhadap `drivers/gpu/drm/mediatek/mediatek_v2/v1/` di
repo device D7.3.

Di `mtk_drm_crtc.c:18061–18238`, `mtk_drm_layer_dispatch_to_dual_pipe()`
menyalin status aktif layer ke kedua sisi. Pada jalur biasa, batas awal
pipe kanan adalah `B = roi_w - right_bg`. Layer menempati interval
`[dst_x, end)` dengan `end = dst_x + width`. Saat `end == B`, tidak ada
piksel di kanan. Kondisi `B > end` gagal mematikan sisi itu, meskipun
perhitungan menghasilkan lebar dan tinggi nol. Sisi kiri sudah menangani
kesetaraan melalui `left_bg <= dst_x`. Perbandingan yang sama ditemukan
pada device 6.18 `a1c44ef086a3`.

`mtk_crtc_dual_layer_config()` mengirim kedua hasil ke driver OVL.
Di `mtk_disp_ovl.c:3030–3072`, `pending->enable` menentukan pemanggilan
`mtk_ovl_layer_on()` yang mengaktifkan RDMA layer. Kasus batas ini
menjelaskan **status aktif yang keliru di kanan**. Masih perlu dijelaskan
mengapa IRQ underflow muncul pada kedua OVL.

### Simulasi awal di host

Uji terisolasi memakai aritmetika kiri dan kanan dari
`mtk_drm_crtc.c:18151–18167` dan `:18217–18238`. Gunakan lebar 1080,
`left_bg = right_bg = 540`, tinggi 320 dan layer aktif. Untuk setiap
pasangan bilangan bulat `0 ≤ dst_x < end ≤ 1080`, bandingkan lebar hasil
dengan panjang irisan layer terhadap `[0, 540)` dan `[540, 1080)`.
Setiap sisi harus aktif hanya jika irisannya memiliki lebar positif.

| Syarat menonaktifkan sisi kanan | Kasus diuji | Status kiri salah | Status kanan salah | Lebar salah |
|---|---:|---:|---:|---:|
| Asli `B > end` | 583.740 | 0 | 540 | 0 |
| Kandidat `B >= end` | 583.740 | 0 | 0 | 0 |

Semua 540 selisih terjadi pada `end = 540`. Misalnya untuk `dst_x = 100`,
akhir 539, 540, dan 541 menghasilkan sisi kanan nonaktif, aktif 0 × 0,
dan aktif 1 × 320 pada kode asli. Kandidat hanya mengubah kasus tengah.

Simulasi awal tidak mencakup scaling, tile overhead, MML, rotasi atau akses
register. Batas aktual harus diambil dari koordinat driver setelah transformasi.
Hindari mematikan semua layer 0 × 0 secara umum. Jalur MML direct link
sengaja memakai ukuran itu untuk `PQ_OUT_SIZE` (`mtk_drm_plane.c:555–556`).

### Implementasi P0 dan uji regresi

Pada device `122cf683e594`, driver v1 menangani tiga posisi layer terhadap
batas kanan. Untuk layer berlebar positif, sisi kanan mati jika `end <= B`.
Jika layer melintasi batas, driver memajukan `src_x` sebesar `B - dst_x`
dan mengambil `end - B` piksel. Layer yang seluruhnya berada di kanan
cukup bergeser ke koordinat lokal. Urutan ini mencegah nilai lebar
unsigned meluap saat layer seluruhnya di kiri. Kasus kesetaraan hanya
berlaku untuk lebar awal positif agar perilaku input `PQ_OUT_SIZE` tetap
sama. Jalur khusus MML yang memakai ROI terpisah tetap kembali lebih awal.

Uji C kedua memakai fungsi `mtk_drm_layer_dispatch_to_dual_pipe()` lengkap
dari baseline dan kandidat, dengan struktur DRM tiruan dan UBSan. Untuk
setiap interval positif di dalam ROI, periksa status aktif, dimensi dan
koordinat sumber serta tujuan sisi kanan. Bandingkan juga sisi kiri dan
seluruh hasil di luar kasus kesetaraan dengan baseline.

| Geometri simulasi | Lebar ROI | Akhir kiri | Awal kanan | Interval | Salah aktif kanan sebelum → sesudah |
|---|---:|---:|---:|---:|---:|
| Tanpa overlap | 1080 | 540 | 540 | 583.740 | 540 → 0 |
| Tile overhead 8 piksel per sisi | 1080 | 548 | 532 | 583.740 | 532 → 0 |
| Scaling dengan ROI sumber ganjil | 721 | 367 | 354 | 260.281 | 354 → 0 |

Seluruh 1.427.761 interval lulus. Delapan kontrol input nol dengan
kombinasi mode racing/direct link, status aktif dan `is_force_mml_scen`
memberi hasil yang sama dengan baseline. Untuk input direct link berlebar
nol, seluruh 1.168.561 pasangan posisi dan batas dari 0 sampai 1080
memberi hasil identik. Uji ini tidak menjalankan hardware OVL, MML atau
CMDQ.

Kompilasi terarah ARM64 pada profil X6871 dengan header MGK 7.3.5
menghasilkan `mtk_drm_crtc.o` dan objek gabungan `mediatek_drm_v1.o`.
Daftar simbol impor dan 62 peringatan kompilasi pada `mtk_drm_crtc.c`
sama dengan D7.3. Pemeriksaan ini belum mencakup modpost atau modul
akhir `.ko`.

Build penuh kandidat P0 pada device `122cf683e594` lulus dengan 502
modul. Dari 502 modul, hanya `mediatek_drm_v1.ko` yang berubah;
`single_boot_dlkm.ko` dibangun ulang bersama Single Boot. String
`[DISP] ovl_split` ada di `mediatek_drm_v1.ko` kandidat dan tidak ada
di D7.3. Single Boot standar + KernelSU dan audit ABI lokal 8/8 lulus
dengan `candidate.stg` `dabdd8e0…` identik D7.3; hash image dan Build ID
ada di [`STATUS.md`](STATUS.md#image-rujukan).

Untuk layer aktif yang berakhir tepat di batas pada MT6895, cari penanda
`[DISP] ovl_split` dengan `R=0x0/0` (lebar × tinggi / aktif). Cocokkan
`seq` (OVL DSI), `comp`, `layer`, `ext`, `mml`, `x`, `w`, `split` dan
`L` dengan frame serta IRQ pertama. Penanda mencatat keputusan konfigurasi
sebelum eksekusi hardware. Frekuensi pesan dibatasi sehingga absennya
baris ini saja tidak cukup untuk mengesampingkan kasus batas.

### Hasil P1

Pada 17 Desember 2026 kandidat P0 diuji di perangkat (Build ID
`9b37f704…`). Gejala rusak layar tetap muncul. Rekaman dmesg dan logcat
menangkap beberapa episode underflow pada OVL1_2L dan OVL3_2L; penanda
`[DISP] ovl_split` tidak pernah muncul.

- **Konteks.** Episode terjadi saat layar diputar ke lanskap untuk video
  YouTube. Logcat mencatat `onDisplayChange fromRotation=0,
  toRotation=1` pada 13.41.31, 14.02.41 dan 14.12.13, lalu rotasi 1↔3
  pada 14.12.23–14.12.36. Underflow muncul 0,05 dtk setelah rotasi
  pertama, 0,54 dtk setelah rotasi kedua, dan 0,36 dtk setelah rotasi
  1→3 pada 14.12.23. Episode berhenti saat komposisi beralih dari jalur
  AFBC + RPO, saat output MML decouple tampil, atau saat layar mati;
  yang terpanjang tercatat sekitar 12 dtk.
- **Frame yang gagal.** Dump CMDQ delapan frame berturut-turut
  (13.41.32) menunjukkan jalur OVL langsung. Frame 0–6 memakai layer
  AFBC: OVL1_2L/OVL3_2L membaca 384 × 1280 dengan crop RSZ 364 × 1280
  per pipe, lalu RSZ memperbesarnya ke 540 × 1920 per pipe pada
  y = 282. OVL0/OVL1 membaca layer AFBC 2436 × 544 (kiri) dan
  2436 × 576 (kanan) yang dipisah 540/540 dengan clip padding.
  `SYSRAM_CFG=0` pada semua frame: sumber DRAM, bukan SRAM MML racing.
  Tidak ada `dl_out` maupun `mml_mode` racing/direct link.
- **Frame yang bersih.** Frame ke-7, setelah job MML rrot selesai,
  memakai output MML decouple linear 2436 × 540, pitch 0x1100 (4352),
  alamat kanan +0x870 (540 × 4), tanpa AFBC dan tanpa RSZ. Underflow
  berhenti tepat pada frame ini. Mode MML yang dipakai adalah decouple
  (mode 3); `flush` adalah `dma_buf_end_cpu_access`, bukan fence, dan
  fence job hanya diekspos ke userspace. Error `mml_dpc_version 0`
  hanya efek DT tanpa MML_PQ/DPC.
- **Verifikasi geometri.** ROI, split, pitch, tile/header AFBC, dan offset
  alamat kedua pipe cocok dengan perhitungan driver. Untuk layer scaling,
  batas split memakai `rsz_param[0/1].in_len` (364 per pipe) dan
  `rsz_src_roi.width` (720), bukan `w/2`; `right_start = 720 - 364 = 356`.
  Layer selebar 720 piksel melintasi batas sehingga sisi kanan memang
  aktif dan syarat P0 tidak terpenuhi. Hasil ini identik dengan kode
  6.18, dan `mtk_disp_ovl.c` 7.3 identik dengan 6.18.
- **Hipotesis.** Underflow pada kedua OVL tahap pertama saat RPO/AFBC
  aktif bersamaan dengan dua layer AFBC di OVL0/OVL1 dan dekode video.
  Perhitungan `qos_bw`/HRT OVL memakai `pending->width × height`
  (364 × 1280) alih-alih output RSZ (540 × 1920); alternatifnya state
  komposisi atau HWC saat ResSwitch. `ovl status error:0x5` adalah bit
  OVL_STA 0 + 2 (FME_UND); `0 reqs are smi hang` belum menyingkirkan
  masalah bandwidth karena `GREQ_LAYER_CNT` hanya dibaca jika bit 13
  aktif.
- **Belum terbukti.** Pengukuran QoS, clock, dan OPP, pembacaan register
  INTSTA/GREQ saat kejadian, serta uji pembanding tanpa RPO/AFBC atau
  dengan 60 Hz tetap belum dilakukan. Langkah berikutnya ada di
  [P3](#urutan-investigasi).

## Interpretasi log dan jalur driver

- **Urutan waktu.** Timeout fence mulai 10.16.02, sebelum permintaan HWC
  pukul 10.16.05. Pesan `0x5` mulai 10.16.25, sebelum `mode_check` 120→60
  yang dikutip pada 10.16.27. Permintaan HWC dan notifikasi FPS tidak
  menentukan waktu selesainya CMDQ. Dua log pembanding dari sesi lain
  memuat total 32 baris `mtk_drm_crtc_mode_check++ from 1 to 2` tanpa
  `ovl status error` atau `frame underflow`. Beban aplikasinya berbeda.
- **Status dan IRQ.** `mtk_drm_crtc_backup_ovl_status()` memilih satu
  komponen per CRTC. `mtk_drm_crtc_check_ovl_status()` menguji bit 0
  salinan `OVL_STA`. IRQ underflow per OVL memakai bit 2 `OVL_INTSTA`
  (`mtk_disp_ovl.c:1197–1218`). Driver membatasi frekuensi pesan IRQ,
  sedangkan counter tetap naik. Nilai `0 reqs are smi hang` belum
  menyingkirkan masalah bandwidth karena driver hanya membaca
  `GREQ_LAYER_CNT` jika bit 13 aktif.
- **Pemulihan.** MT6895 melewati pemeriksaan dan reset GREQ generik di
  `mtk_drm_crtc.c:17859–17885`. Jalur `need_recover` bergantung pada
  `mml_ir_lye`. Callback bisa melakukan dump CRTC dan CMDQ sambil memegang
  lock commit dan CRTC sebelum melepas input fence (`:10886–10957`).
  Ukur dampaknya pada jeda setelah error. Dump belum menjelaskan timeout awal.
- **Timing panel.** Pada 120 dan 60 Hz, `panel-rm69220-vdo-x6871.c`
  memakai pixel clock 368928 kHz, HFP 120 dan data rate 1056. VFP berubah
  dari 64 ke 2584 baris. `mtk_dsi_vdo_timing_change()` sudah menunggu EOF,
  menghentikan video saat `change_fps_by_vfp_send_cmd` aktif, menulis VFP,
  mengirim perintah panel dan memulai kembali video (`mtk_dsi.c:12694–12822`).
  Bandingkan urutan aktual dengan stock sebelum mengadopsi helper donor.
- **Clock.** Log `mmclk=179 pixclk_min=193` pada kedua mode dan `mmclk=213`
  pada 144 Hz menunjukkan permintaan sebelum pemilihan OPP
  (`mtk_dsi.c:12011–12013`, `mtk_disp_pmqos.c:1844–1875`). Frekuensi
  hardware aktual masih perlu diukur.
- **Iris/PQ.** Kegagalan `setDispPQBufHandle()` dan `EACCES` juga dilaporkan
  pada 6.18 dengan Binder C. Periksa izin HWC `mtk_hal_pq` ke `pq_aidl`
  secara terpisah. Kaitannya dengan underflow belum terbukti.

## Perbandingan dengan stock 6.12

Tabel mempertahankan hasil analisis awal `388cb44`. Modul stock 6.12
`mediatek_drm_v1.ko` tidak tersedia untuk diperiksa ulang. Driver
D7.3 sebelum P0 dibangun dari `v1/`; `v1/mtk_disp_ovl.c` identik dengan 6.18 dan
`v1/mtk_drm_crtc.c` hanya berbeda pada rename API
`drm_atomic_state`→`drm_atomic_commit`.

| Mekanisme | Stock 6.12 vs 7.3 (`v1/`) | Sumber donor |
|---|---|---|
| `mtk_dsi_set_mmclk_by_datarate_V2` | Stock 4300 B; memanggil `mtk_drm_get_mmclk` (`last_pixclk`) dan melewati penurunan `mmclk` bila `qos_ctx->mmclk_need_up_now` dan `last_pixclk > pixclk`. 7.3 3252 B; field/flag tidak ada di `v1/mtk_disp_pmqos.h`. | Tanzanite v1 (non-v1 7.3 juga punya) |
| `mtk_dsi_change_vfp` | Stock 2064 B, dipanggil dari `mtk_dsi_io_cmd` dan `mtk_dsi_timing_change`. 7.3 menangani VFP di `mtk_dsi_vdo_timing_change`. | Eron 6.6 (platform MT6835) |
| `mtk_hrt_issue_flag_set` | Stock 92 B; 7.3 tidak ada di v1 (ada di non-v1). | Samsung 6.18 v1 |
| `mtk_drm_mmdvfs_mode_switch` | Stock 660 B; 7.3 tidak ada. | Tanzanite v1 |
| `mtk_dsi_vdo_keep_hs_config` | Stock 916 B; 7.3 punya logika setara inline di `mtk_dsi_config_vdo_timing`. Panel X6871 tidak mengeset `vdo_keep_hs_perline` (default 0), sehingga efeknya sama dengan `mtk_dsi_porch_setting(DSI_HFP)`; call di timing-change berbeda. | Samsung 6.18 v1 |
| `mtk_ovl_report_{hrt,srt}_bw_for_pipe_balance` | Stock 500/508 B, dipanggil dari `mtk_ovl_io_cmd`. 7.3 sudah punya logika setara inline (`SLOW DOWN srt bw`, `IGNORE srt bw`, `__mtk_disp_set_module_{hrt,srt}`), jadi bukan fitur yang hilang. | Tidak ada (refactor stock) |
| `mtk_disp_bw_adjust_resolution` | Stock 120 B; 7.3 tidak ada. | Tidak ada |
| `mtk_drm_vdo_mode_enter/leave_idle_cb`, `mtk_vidle_timer*`, `mtk_dsi_cmdq_poll_v2`, `mtk_dsi_pcd_*` | Tidak ada di 7.3. | Tidak ada |
| `mtk_drm_esd_recover` | Tidak ada di 7.3. | Samsung 6.18, tanzanite, Eron 6.6, Transsion 6.1, MT6896 |

Donor yang diperiksa: OPPO MT6896 6.12, OnePlus MT6895 5.10, Infinix MT6897
6.1, Xiaomi tanzanite (Lineage 24), Eron MT6835 6.6, dan Samsung MT6835 6.18
full. Tidak ada donor yang memuat seluruh mekanisme stock-only; Samsung 6.18
punya platform MT6895 dan v1 paling dekat (keep-HS, hrt_issue, ESD, CMD v2),
tanzanite untuk `mmclk`/`mmdvfs`, dan Eron untuk `change_vfp`.

## Urutan investigasi

1. **P0 — batas dual-pipe.** Selesai diuji: gejala bertahan dan penanda
   `ovl_split` tidak muncul. Lanjut ke P1.
2. **P1 — sumber data OVL.** Selesai untuk reproduksi ini: ROI, split,
   scaling, AFBC, pitch, dan sumber DRAM kedua pipe cocok; frame output
   MML decouple bersih; pemicu ada di jalur OVL langsung AFBC + RPO saat
   rotasi. [Hasil P1](#hasil-p1).
3. **P2 — pemulihan.** Telusuri `mml_ir_lye`, `need_recover`, reset kedua
   pipe, durasi dump dan waktu pelepasan fence sampai layar pulih.
4. **P3 — QoS dan clock.** Berikutnya. Bandingkan HRT/SRT per pipe, OPP
   aktual, `mtk_crtc_update_hrt_state()` dan `mtk_crtc_update_hrt_qos()`
   per frame, termasuk perhitungan `qos_bw` layer RPO. Pisahkan jalur
   awal `mtk_drm_pan_disp_set_hrt_bw()` (stock 2060 B vs 1148 B, stock
   memanggil `mtk_ddp_comp_get_type`) dari pembaruan per frame.
5. **P4 — timing DSI dan Iris.** Korelasikan EOF, penulisan VFP, perintah
   panel, `iris_switch()` dan callback CMDQ. Port perubahan donor hanya
   jika ada perbedaan perilaku yang relevan pada MT6895. Periksa idle/ESD
   bila kegagalan berkaitan dengan masuk idle atau siklus layar.

## Verifikasi perangkat

**Kandidat P0 sudah diuji dan gejala bertahan.** Build `full` lab
`full-lts`, Single Boot standar + KernelSU (`single-p0`), dan
[audit ABI lokal 8/8](BUILD.md) lulus; hash image dan Build ID ada di
[`STATUS.md`](STATUS.md#image-rujukan). Pada uji perangkat 17 Desember
2026 (KernelSU, Build ID `9b37f704…`), rusak layar tetap terjadi saat
video YouTube diputar lanskap; underflow OVL1_2L/OVL3_2L berulang pada
jendela rotasi dan `ovl_split` tidak muncul. [Hasil P1](#hasil-p1)
mengarahkan pemeriksaan berikutnya ke QoS/clock jalur RPO.

| Skenario | Tujuan |
|---|---|
| Video kecil lanskap + komentar, 60 Hz tetap lalu 120 Hz tetap | Uji apakah gejala muncul tanpa pergantian mode. |
| Mode adaptif 60/120/144 Hz, putar/jeda, ubah ukuran, rotasi, PiP dan layar penuh | Pisahkan perubahan batas layer dari perubahan FPS. |
| Ulangi dengan overlay hardware dinonaktifkan sementara, lalu pulihkan | Bandingkan jalur komposisi dan periksa panel langsung bersama screenshot/scrcpy. |
| Matikan dan nyalakan layar, lalu ulangi pemutaran | Periksa pemulihan dan regresi saat pergantian mode. |

Catat waktu kerusakan visual, `ovl status error:0x5`, selisih counter IRQ
per OVL, timeout fence dan jeda `updateFps`. Konfirmasi perbaikan hanya
jika gejala dapat direproduksi pada baseline, hilang pada kandidat dalam
uji berulang, dan tidak muncul underflow, warning atau Oops baru.
