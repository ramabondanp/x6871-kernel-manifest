<!-- SPDX-License-Identifier: GPL-2.0-only -->

> **Arsip saat audit D9.5** · Sumber `4847424`. Status dan instruksi di bawah
> berlaku pada saat pencatatan. Lihat [status aktif](../../7.3/STATUS.md)
> dan [pekerjaan scheduler dan DVFS](../../7.3/SCHED-DVFS-PLAN.md).

# Analisis OVL Underflow Video YouTube 7.3

Diperbarui: 2026-12-17 (UTC)

> Referensi teknis untuk video YouTube yang rusak setengah layar pada
> `7.3.5 LTS + D7.3`. Status uji perangkat terkini dan hash image rujukan ada
> di [`STATUS.md`](BUILD-HISTORY.md); isu aktif lain ada di [`TRACKER.md`](TRACKER-HISTORY.md).

## Ringkasan

- **[P4](#p4-sinkronisasi-dsi-dan-perintah-panel)** di device
  `8d6751cb875a` memakai token CABC stock untuk mengatur giliran perubahan
  FPS dan penulisan panel. Boot KernelSU PASS; 96 transisi mode, 1.969
  perintah backlight, siklus layar mati/nyala, dan rotasi YouTube tanpa
  timeout CMDQ, underflow, atau timeout fence. Belum ada bukti bahwa
  hilangnya sinkronisasi ini memicu underflow OVL atau timeout fence
  Codec2. Lihat [hasil uji P4](#hasil-uji-perangkat-p4).
- **[P2](#p2-untuk-dump-berulang-pada-mt6895)** di device `920f055211e4`
  membatasi dump lengkap saat status `0x5` berulang di CRTC0. Semua
  laporan status tetap dicatat. Tujuannya memperpendek waktu tunggu
  commit berikutnya jika underflow kembali terjadi.
- **Perbaikan RPO** di device `8b266e1a8aa9` mengoreksi posisi layer
  sebelum RSZ pada MT6895. P0 menulis posisi keluaran dua kali, di OVL
  masukan dan di layer LC setelah RSZ. Kedua cabang MT6895 pada modul
  stock memakai koordinat lokal di OVL masukan. Lihat
  [bukti CMDQ dan pembanding stock](#offset-rpo-pada-mt6895).
- **Hasil awal RPO** di device `8b266e1a8aa9` (KernelSU, Build ID
  `bcdfc7f2…`): boot PASS dan video lanskap dilaporkan normal. Log
  perangkat tidak mencatat `ovl status error:0x5` maupun
  `frame underflow` selama jendela log yang tersedia. Uji berulang dan
  skenario FPS tetap belum dicatat. Lihat
  [hasil uji perangkat](#hasil-uji-perangkat-rpo).
- **P0** di device `122cf683e594` memperbaiki kasus batas dual-pipe
  tetapi gejala bertahan. [P1](#hasil-p1) menemukan underflow saat
  rotasi ke lanskap pada komposisi langsung AFBC + RPO. Dimensi, split,
  pitch dan alamat AFBC sesuai, namun pemeriksaan awal melewatkan
  offset layer relatif terhadap ROI masukan.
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
menjelaskan **status aktif yang keliru di kanan**. Underflow kedua OVL
pada video lanskap terkait [offset RPO](#offset-rpo-pada-mt6895).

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
ada di [`STATUS.md`](BUILD-HISTORY.md#image-rujukan).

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
- **Hipotesis awal.** Underflow pada kedua OVL tahap pertama saat RPO/AFBC
  aktif bersamaan dengan dua layer AFBC di OVL0/OVL1 dan dekode video.
  Perhitungan SRT `qos_bw` OVL memakai `pending->width × height`
  (364 × 1280) alih-alih output RSZ (540 × 1920); alternatifnya state
  komposisi atau HWC saat ResSwitch. `ovl status error:0x5` adalah bit
  OVL_STA 0 + 2 (FME_UND); `0 reqs are smi hang` belum menyingkirkan
  masalah bandwidth karena `GREQ_LAYER_CNT` hanya dibaca jika bit 13
  aktif.
- **Belum terbukti.** Pengukuran QoS, clock, dan OPP, pembacaan register
  INTSTA/GREQ saat kejadian, serta uji pembanding tanpa RPO/AFBC atau
  dengan 60 Hz tetap belum dilakukan. Temuan lanjutan ada di
  [analisis offset RPO](#offset-rpo-pada-mt6895).

## Offset RPO pada MT6895

Pada P0 (Build ID `9b37f704…`), dua episode di detik kernel 7170–7177
menghasilkan 198 pesan `ovl status error:0x5`. Untuk setiap dump CMDQ,
ambil penulisan terakhir ke ROI dan offset tiap pipe. Dari 198 dump,
196 memakai RSZ dan semuanya menulis posisi yang sama sebelum dan
sesudah scaler. Dua dump lain kembali ke ROI 540 × 2436, offset nol
dan tanpa penulisan offset LC. Dump diambil dari callback sehingga
status yang dibaca bisa berasal dari frame sebelumnya.

| Dump | Posisi kiri / kanan di OVL masukan dan LC | Ukuran LC kiri / kanan |
|---:|---|---|
| 99 | (131,99) / (0,99) | 409 × 1457 / 410 × 1457 |
| 97 | (130,979) / (0,979) | 410 × 1457 / 409 × 1457 |

Pada kedua episode, layer setelah clip memenuhi ROI masukan 364 × 1280
per pipe. Satu-satunya posisi yang muat adalah (0,0). Pada episode
kedua, posisi y=979 membuat batas bawah mencapai 2259 di ROI setinggi
1280. Koordinat hasil split benar, lalu driver menggantinya saat mengisi
`pending.offset`. Contoh baris dari episode kedua:

```text
[ 7174.080034] [DISP]plane_l (0,0) (0,0), (364,1280) exdma_comp=OVL1_2L, blender_comp=AAL0
[ 7174.080058] [DISP]plane_r (356,0) (0,0), (364,1280) exdma_comp=OVL3_2L, blender_comp=AAL0
[ 7174.093907] [DISP][E][IRQ] OVL3_2L: frame underflow! 0 reqs are smi hang, cnt=14753
[ 7174.093918] [DISP][E][IRQ] OVL1_2L: frame underflow! 0 reqs are smi hang, cnt=14753
[ 7174.096114] [DISP]ovl_en=1,layer_en(1,0,0,0),bg(364x1280)
[ 7174.096130] [DISP]phy_L0:(130,979,384x1280)
[ 7174.104265] [CMDQ]<0>(0)[cmdq]   0xef9fc5f8 0x9000228e03d30082 [Write] addr 0x1400228c = 0x03d30082
[ 7174.104392] [CMDQ]<0>(0)[cmdq]   0xef9fc760 0x9000228e03d30000 [Write] addr 0x1440228c = 0x03d30000
[ 7174.104527] [CMDQ]<0>(0)[cmdq]   0xef9fc8d8 0x9000403e03d30000 [Write] addr 0x1440403c = 0x03d30000
[ 7174.104663] [CMDQ]<0>(0)[cmdq]   0xef9fca48 0x9000403e03d30082 [Write] addr 0x1400403c = 0x03d30082
```

### Jalur kode dan pembanding stock

1. `mtk_drm_plane.c` menghitung `dst_x/y` relatif terhadap
   `rsz_src_roi` dan sudah mengecualikan MT6895 saat memilih offset
   keluaran RSZ. Pada P0, `mtk_drm_layer_dispatch_to_dual_pipe()`
   menimpa offset di kedua sisi bila `MTK_DISP_RSZ_LAYER` aktif.
2. `mtk_ovl_layer_config()` menulis offset ini ke `OVL_L0_OFFSET`
   (+0x03c) sebelum RSZ. `mtk_ovl_addon_rsz_config()` sudah menulis
   tujuan ke `OVL_LC_OFFSET` (+0x28c) pada OVL0/OVL1 setelah RSZ.
3. `llvm-objdump` pada `mediatek_drm_v1.ko` stock 6.12 (SHA-256
   `548cce2292b0899b9dca5d8a92efddb2499c0bb14ca812e05518cdde88a9614f`)
   menunjukkan perbandingan dengan `0x6895` pada kedua sisi fungsi
   dispatch. Cabang `0x742dc → 0x7431c` dan `0x74594 → 0x745d8`
   melewati pengisian ROI dan offset keluaran RSZ.
4. Kandidat mengikuti kedua cabang stock. Koordinat lokal dihitung
   per pipe, termasuk untuk layer yang hanya mengisi sebagian ROI.
   Split P0, jalur khusus MML dan penempatan LC tetap sama.

Uji C dengan UBSan membandingkan fungsi dispatch P0 dan kandidat
menggunakan struktur tiruan. Sebanyak 259.560 interval positif dalam
lebar 720 diuji pada tujuh konfigurasi (tiga offset RSZ, tanpa flag
RSZ, SoC lain, MML racing dan direct link). Seluruh 1.816.920 kasus
lulus. Pada dua contoh di atas dan posisi (0,282) dari P1, kedua
offset masukan menjadi nol. Uji ini tidak menjalankan hardware.

### Batas hipotesis QoS

Pada awal kedua episode, permintaan HRT berubah ke 2612 dari arah
berbeda. Counter IRQ masing-masing OVL naik 120 dalam sekitar satu
detik. Permintaan SRT OVL1_2L turun menjadi 159 sebelum faktor 133%.
Angka ini memakai luas sumber. Di jalur normal dengan `crtc->state`,
`temp_peak_bw` memakai resolusi mode penuh. MT6895 tidak mengaktifkan
`respective_ostdl` sehingga `__mtk_disp_set_module_hrt()` mengirim
`MTK_MMQOS_MAX_BW` untuk permintaan positif. Belum ada dasar menaikkan
bandwidth atau clock. Frekuensi hardware saat IRQ belum terukur.

```text
[ 7170.641898] [DISP]mtk_crtc_update_hrt_state bw=2612, last_hrt_req=3918, overlap=800
[ 7170.649643] [DISP]ovl:32 FINAL DOWN srt bw:450->159
[ 7170.649898] [DISP]set CRTC 0 HRT bw 2612 2612
[ 7173.602087] [DISP]set CRTC 0 HRT bw 1306 1306
[ 7174.079776] [DISP]set CRTC 0 HRT bw 2612 2612
[ 7174.085985] [DISP]ovl:32 FINAL DOWN srt bw:450->159
```

### Hasil uji perangkat RPO

Pada 17 Desember 2026, image RPO KernelSU (`35363ba8…`) terpasang di
device `8b266e1a8aa9` (Build ID `bcdfc7f2…`; SHA-256 `boot_a` cocok
dengan image). Pengguna melaporkan video lanskap normal. Rotasi ke
lanskap dan pemutaran video YouTube tercatat di log perangkat:

```text
12-17 16:11:00.821  3095  3322 D dc.compatiblemode.panel: onDisplayChange fromRotation=0, toRotation=1
12-17 16:11:05.593  1721  4355 D DecodeSessionCloudReporter: ... video_codec_name=c2.mtk.vp9.decoder ... video_res=1280x720 video_frame_rate=60 ...
```

Pemeriksaan log perangkat sepanjang boot dan sesi uji (jendela log
tersedia 532–744 dtk) menemukan **0** `ovl status error:0x5` dan **0**
`frame underflow`. Logcat tetap mencatat beberapa
`SurfaceFlinger: trackPendingFrame: Too many pending frames` dan satu
jeda `max:1078 ms` saat transisi rotasi/awal video, tanpa diikuti error
OVL. Error `mtk_disp_esd_check_switch invalid ESD context` dan warning
`page allocation failure` tetap muncul dan bukan bagian OVL.

Uji ini belum mengulang skenario video kecil + komentar pada 60 Hz dan
120 Hz tetap, PiP, layar penuh, atau siklus layar mati/nyala. Kriteria
konfirmasi tetap mengikuti [verifikasi perangkat](#verifikasi-perangkat).

## P2 untuk dump berulang pada MT6895

Pada P0, `_ddp_cmdq_cb()` memanggil `mtk_drm_crtc_check_ovl_status()`
sambil memegang lock commit dan CRTC. Setiap status `0x5` memicu dump
trace hardware, analisis dan dump CRTC, serta dump paket CMDQ. Input
fence baru dilepas sesudahnya. Pada jalur VDO yang diperiksa, present
fence sudah bisa dilepas sebelum callback mengambil kedua lock.

### Pengukuran sebelum P2

Pada detik kernel 7170–7177, setiap dump berlangsung lebih lama
daripada satu periode frame 120 Hz (8,33 ms). Berikut contoh saat
commit berikutnya masuk selama dump:

```text
[ 7170.657676] [DISP][E]mtk_drm_crtc_check_ovl_status CRTC0 ovl status error:0x5
[ 7170.658040] [DISP]CM_LOCK:mtk_atomic_commit[42144] +
[ 7170.669486] [CMDQ]<0>(0)[cmdq]   0xfd1ffd90 0x1000000000000001 [Jump ] jump relative offset 0xffffffffc0000008
[ 7170.669546] [DISP]CM_ULOCK:_ddp_cmdq_cb[42143] -
[ 7170.669551] [DISP]mtk_atomic_commit step1,pm_status :1
```

| Rentang waktu | Sampel | Median | Maksimum |
|---|---:|---:|---:|
| Error OVL sampai baris CMDQ terakhir | 198 | 29,109 ms | 40,369 ms |
| `CM_LOCK` sampai `CM_ULOCK` callback dengan error | 198 | 29,347 ms | 40,629 ms |
| Callback tanpa error, penanda sama | 148 | 0,125 ms | 2,411 ms |
| `CM_LOCK` commit sampai `step1`, mulai saat dump | 196 | 28,852 ms | 40,032 ms |
| Commit lainnya, penanda sama | 150 | 0,010 ms | 1,683 ms |

`CM_LOCK` dicetak sebelum `mutex_lock()`, `step1` setelah lock didapat
dan `CM_ULOCK` sesudah pelepasan. Selisih waktu mencakup biaya log dan
penjadwalan. Angka ini tidak mengukur durasi fence secara langsung
dan tidak menjelaskan timeout yang mendahului error pertama.

### Batas perubahan dan uji host

Device `920f055211e4` memakai `DEFINE_RATELIMIT_STATE` khusus CRTC0
MT6895 dengan interval `HZ` dan satu dump lengkap per interval.
Dump pertama tetap berjalan. Error kedua yang muncul dalam interval
yang sama tetap dilaporkan meskipun ada frame bersih di antaranya.
Status dengan bit tambahan, CRTC lain, SoC lain dan timeout CMDQ
tidak memakai batas ini. Penanda MMP, pesan error, pemanggilan
`mtk_dprec_snapshot()` dan nilai balik status tetap sama.

P2 tidak mengubah counter IRQ, pelepasan fence atau reset. Pada jalur
langsung AFBC + RPO, `mml_ir_lye` tidak menunjukkan layer MML racing
untuk `need_recover`. MT6895 tetap melewati reset GREQ generik.
Tidak ada perubahan QoS, clock, DSI atau Iris.

Uji C dengan UBSan menjalankan fungsi pemeriksa status sebelum dan
sesudah P2 bersama implementasi `___ratelimit()` dari `common`
`01edf3f5566f`. Uji satu thread ini memakai tiruan register, lock,
operasi atomik dan fungsi dump. Waktu kejadian P0 dikonversi ke
`jiffies` dengan `CONFIG_HZ=250`.

- Dari 198 error, kedua versi melaporkan 198 status. Jumlah dump
  lengkap turun dari 198 menjadi 6 pada simulasi.
- Aliran sintetis 60, 120 dan 144 error/detik selama 10 detik
  masing-masing menghasilkan 10 dump lengkap.
- Kontrol mencakup seluruh nilai status 16 bit, CRTC dan SoC lain,
  jalur mini dump, daya mati, batas interval dan pembalikan `jiffies`.

Bila error muncul kembali, cocokkan pesan status dengan dump pertama
dan dump berikutnya. Ukur ulang jeda commit dengan penanda yang sama.
Uji host belum mengukur latensi perangkat setelah P2.

## P4 Sinkronisasi DSI dan perintah panel

### Token CABC pada MT6895

Pada P2 (`920f055211e4`), driver meminta `disp_token_vdo_cabc_eof0`
untuk mode video. Nama ini tidak ada dalam 23 event di
`dispsys_config@14000000`, baik pada DTB stock SP20 maupun FDT yang
dibaca lewat ADB pada P2. Isi `gce-event-names`, `gce-events` dan
`gce-client-names` identik. Keduanya menyediakan `disp_dsi0_eof` (313)
dan satu token CABC untuk CRTC0, `disp_token_cabc_eof0` (644).

`cmdq_dev_get_event()` mengembalikan indeks negatif bila nama tidak
ditemukan. Setelah konversi ke `u16`, nilainya melebihi batas
`CMDQ_EVENT_MAX` (0x3ff). Di `mtk-cmdq-helper-ext.c`, `cmdq_pkt_wfe()`
dan `cmdq_pkt_set_event()` mengembalikan `-EINVAL` sebelum menambahkan
instruksi. Paket tetap dapat dikirim tanpa operasi token. Jalur ini
dipakai saat `lcm_setbacklight_cmdq()` mengirim perintah melalui
`mipi_dsi_dcs_write_gce()` dalam mode video.

```text
[ 7141.364180] [DISP]mtk_drm_setbacklight cfg_flag = 1,level=946
[ 7141.364231] lcm_setbacklight_cmdq level = 946, mapped_level = 812 dimming_status = 1
```

Disassembly `mediatek_drm_v1.ko` stock SP20 dengan `llvm-objdump -dr`
menunjukkan urutan yang sama untuk HFP di `mtk_dsi_timing_change()`
dan VFP dengan perintah panel di `mtk_dsi_change_vfp()`.
`mtk_use_cabc_event()` memakai slot CABC di offset `0x99c` dengan
operasi 0 (tunggu dan hapus) dan 3 (set). Donor Samsung 6.18 v1 juga
mengapit penghentian dan pemicuan ulang video dengan kedua operasi itu.

| Tahap | P2 | Stock dan P4 pada CRTC0 MT6895 |
|---|---|---|
| Sesudah menunggu EOF DSI | Langsung hentikan VDO | Ambil token CABC, lalu hentikan VDO |
| Saat VDO berhenti | Tulis porch dan dua perintah panel | Tulis porch dan dua perintah panel |
| Sesudah memulai VDO dan menghapus EOF | HFP tanpa set, VFP mencoba set event yang tidak ada sebelum trigger | Picu mutex dan DSI, lalu kembalikan token |

P4 memilih nama CABC yang tersedia saat inisialisasi dan saat CRTC
memuat ulang event. `mtk_crtc_clear_wait_event()` menginisialisasi
token saat trigger loop dimulai. Perubahan FPS mengambil token bersama
hanya pada jalur yang menghentikan video untuk mengirim perintah.
`mtk_dsi_ddic_handler_write_by_gce()` juga harus mengembalikan token
setelah penulisan LP. Operasi tunggu kedua di akhir cabang itu akan
menunggu token yang sudah diambil paket yang sama. DTB dan DTBO tetap.

### Korelasi perubahan FPS dan Iris

Pada RM69220, 60 ↔ 120 Hz memakai cabang VFP. Transisi yang melibatkan
144 Hz memakai cabang HFP dan turut menulis VFP. Nilai dari
`switch_mode_*hz` dan `ext_params_*hz` di modul panel stock SP20
(MD5 `b6e140201f7966ffa5bff532ddd46031`) cocok dengan driver X6871.

| Tujuan | HFP (piksel) | VFP (baris) | Perintah panel |
|---|---:|---:|---|
| 60 Hz | 120 | 2584 | `FE 00`, `2F 06` |
| 120 Hz | 120 | 64 | `FE 00`, `2F 05` |
| 144 Hz | 24 | 40 | `FE 00`, `2F 00` |

Log terperinci P0 mencatat 17 transisi dengan dua perintah DCS pendek,
VFP sesuai tujuan, `_iris_switch()` kembali 0 dan callback CMDQ.
`mtk_dsi.c` identik pada P0 dan P2. Selang dari log pemilihan cabang
hingga masuk callback berkisar 3,850–24,604 ms untuk 11 transisi VFP
dan 2,306–24,498 ms untuk 6 transisi HFP. Berikut contoh 120 → 60 Hz.

```text
[ 7120.061410] [DISP]mtk_dsi_vdo_timing_change, change VFP
[ 7120.061469] [DISP]mtk_dsi_porch_setting set DSI0: DSI_VFP to 2584
[ 7120.061528] [DISP]set cmdqaddr 0x00000d00, val:0x00001500, cmdqsize 0x00000001
[ 7120.061562] [DISP]set cmdqaddr 0x00000d00, val:0x00001500, cmdqsize 0x00000001
[ 7120.061862] IRIS_LOG I _iris_switch(), return 0, total cost '1 us'
[ 7120.065260] [DISP]mtk_dsi_dy_fps_cmdq_cb vdo mode fps change done
```

Selang waktu di atas mencakup penyusunan paket dan penjadwalan callback.
Waktu eksekusi EOF, isi payload di kabel dan saat frame tampil di
panel belum diukur. Stock memanggil `iris_switch()` sebelum memasukkan
perintah panel. Jalur 7.3 memanggilnya setelah `cmdq_pkt_flush_threaded()`
tanpa menunggu callback. Firmware X6871 hanya memuat satu timing.
`_iris_generate_switch_case()` memilih `ABYP_TO_ABYP` dan
`_iris_switch(NULL, ...)` memperbarui TE tanpa mengirim perintah panel.
P4 mempertahankan posisi panggilan Iris.

```text
[   16.041195] IRIS_LOG I _iris_init_param(), panel timing num: 1, special timing switch case num: 0, 2nd timing num: 0
[   17.668101] IRIS_LOG I iris_get_cont_type_with_timing_switch(), switch case: ABYP_TO_ABYP, rate: 120, v: 2436
```

Ketiga mode panel menonaktifkan `esd_check_enable`. Inisialisasi
melewati alokasi konteks ESD. Saat CRTC dinyalakan atau dimatikan,
`mtk_disp_esd_check_switch()` dapat mencatat `invalid ESD context`
dan langsung kembali. Tidak ditemukan kegagalan pemulihan ESD yang
berkaitan dengan perubahan FPS.

### Uji host P4

Simulasi ASan dan UBSan memakai fungsi perubahan timing dari P2 dan P4,
tabel perintah panel serta pencatat operasi CMDQ di host. Masing-masing
versi lulus 32 kasus yang mencakup enam arah perubahan FPS, kontrol
CRTC dan SoC lain, serta VFP tanpa perintah panel. Pada P4 keenam arah
di CRTC0 MT6895 mengambil token sesudah EOF dan mengembalikannya
sesudah trigger. Pengujian terpisah untuk backlight, penulisan VM dan
LP menghasilkan satu pasangan tunggu dan set per transaksi.

Model dua antrean menguji semua urutan penyisipan satu perintah
backlight di antara operasi perubahan FPS. Pada P2 model mengizinkan
penulisan selama VDO berhenti. P4 mencegahnya tanpa membuat kedua
antrean saling menunggu. Jalur backlight biasa dan perubahan FPS
memakai klien yang sama (`CLIENT_DSI_CFG`). Simulasi ini menguji
aturan token bila ada klien lain yang mengakses panel. Belum ada
rekaman benturan di perangkat. Lihat [status uji](BUILD-HISTORY.md#image-rujukan).

### Hasil uji perangkat P4

Pada 17 Desember 2026, image KernelSU P4 terpasang di perangkat: SHA-256
partisi `boot_a` `48aecb47…` dan Build ID `bdffb4c9…` cocok dengan
[image rujukan](BUILD-HISTORY.md#image-rujukan). Android selesai boot dan
`mediatek_drm_v1` aktif. Log kernel dikumpulkan lintas sesi; setelah
duplikasi antar-snapshot dihapus, tercatat 96 pemeriksaan perubahan mode
pada detik 17,8–1.148,6. Seluruhnya memakai `timing@0` dan
`_iris_switch()` kembali 0.

Sebanyak 1.969 perintah `lcm_setbacklight_cmdq` tercatat. Sebanyak 611
di antaranya berada dalam ±2 detik sebuah transisi mode, termasuk
pengujian kecerahan 20 ↔ 250 yang berjalan bersamaan dengan perubahan
FPS 60 ↔ 120. Tidak ada timeout CMDQ, `ovl status error`,
`frame underflow`, atau timeout fence Codec2 pada logcat yang diambil.

Dua siklus tombol daya (detik 277 dan 444) mematikan lalu menyalakan
panel kembali. Empat pesan `invalid ESD context` muncul tepat pada
siklus itu, sesuai mode panel tanpa `esd_check_enable`. Rotasi YouTube
tercatat 1 → 0 → 3 → 0 → 3 tanpa error OVL atau CMDQ. Satu baris
`C2MtkVdec onError` (`err 1`) muncul saat instance dekoder AV1 ditutup,
tanpa timeout fence. Enam `page allocation failure` order 0 tersebar
sepanjang boot (detik 73–861). Belum diuji: varian standar, perubahan
kecerahan bersamaan dengan transisi 144 Hz, dan pemeriksaan visual panel
sesudah siklus layar.

```text
[  277.176850] panel_ext_lcm_power_set status=0
[  277.188940] [DISP][E]mtk_disp_esd_check_switch:784 invalid ESD context, crtc id:0
[  278.190859] panel_ext_lcm_power_set status=1
[  290.753900] [DISP]mtk_drm_crtc_mode_check++ from 2 to 1
[  290.754045] mtk_panel_ext_param_set set mode=1 FPS from 60 to 120
[  290.754256] IRIS_LOG I _iris_switch(), return 0, total cost '1 us'
12-17 20:58:39.631 D/dc.compatiblemode.panel( 3160): onDisplayChange fromRotation=0, toRotation=3
```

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
  Lihat [pengukuran P2](#pengukuran-sebelum-p2).
- **Timing panel.** Pada 120 dan 60 Hz, `panel-rm69220-vdo-x6871.c`
  memakai pixel clock 368928 kHz, HFP 120 dan data rate 1056. VFP berubah
  dari 64 ke 2584 baris. `mtk_dsi_vdo_timing_change()` sudah menunggu EOF,
  menghentikan video saat `change_fps_by_vfp_send_cmd` aktif, menulis VFP,
  mengirim perintah panel dan memulai kembali video.
  Lihat [perbandingan dengan stock](#token-cabc-pada-mt6895).
- **Clock.** Log `mmclk=179 pixclk_min=193` pada kedua mode dan `mmclk=213`
  pada 144 Hz menunjukkan permintaan sebelum pemilihan OPP
  (`mtk_dsi.c:12011–12013`, `mtk_disp_pmqos.c:1844–1875`). Frekuensi
  hardware aktual masih perlu diukur.
- **Iris/PQ.** Kegagalan `setDispPQBufHandle()` dan `EACCES` juga dilaporkan
  pada 6.18 dengan Binder C. Periksa izin HWC `mtk_hal_pq` ke `pq_aidl`
  secara terpisah. Kaitannya dengan underflow belum terbukti.

## Perbandingan dengan stock 6.12

Tabel mempertahankan hasil analisis awal `388cb44`. Pemeriksaan ulang
modul stock 6.12 untuk offset ada di [atas](#offset-rpo-pada-mt6895). Driver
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
3. **P2 — pemulihan.** [Batasi dump berulang](#p2-untuk-dump-berulang-pada-mt6895)
   tanpa mengubah reset. Ukur dampaknya jika error muncul kembali.
4. **P3 — QoS dan clock.** Jika gejala bertahan setelah koreksi offset,
   bandingkan HRT/SRT per pipe, OPP
   aktual, `mtk_crtc_update_hrt_state()` dan `mtk_crtc_update_hrt_qos()`
   per frame, termasuk perhitungan `qos_bw` layer RPO. Pisahkan jalur
   awal `mtk_drm_pan_disp_set_hrt_bw()` (stock 2060 B vs 1148 B, stock
   memanggil `mtk_ddp_comp_get_type`) dari pembaruan per frame.
5. **P4 — timing DSI dan Iris.** [Sinkronisasi CABC](#p4-sinkronisasi-dsi-dan-perintah-panel)
   dipulihkan di driver. Uji perubahan FPS bersamaan dengan kecerahan
   dan setelah layar kembali menyala.

## Verifikasi perangkat

Hasil awal RPO: boot PASS dan video lanskap normal tanpa
`ovl status error:0x5` atau `frame underflow` (lihat
[hasil uji RPO](#hasil-uji-perangkat-rpo)). Skema berikut tetap dipakai
untuk uji berulang dan regresi:

Ulangi rotasi lanskap ke kedua arah dengan kandidat RPO. Periksa
panel langsung dan cocokkan Build ID dengan [status](BUILD-HISTORY.md#image-rujukan).
Bila dump CMDQ tersedia untuk geometri yang sama, periksa bahwa
`OVL_L0_OFFSET` kedua pipe nol dan posisi keluaran tetap ada di LC.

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
