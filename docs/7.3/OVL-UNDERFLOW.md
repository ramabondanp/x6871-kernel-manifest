<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Analisis OVL Underflow Video YouTube 7.3

Diperbarui: 2026-12-17 (UTC)

> Referensi teknis untuk video YouTube yang rusak setengah layar pada
> `7.3.5 LTS + D7.3`. Status uji perangkat terkini dan hash image rujukan ada
> di [`STATUS.md`](STATUS.md); isu aktif lain ada di [`TRACKER.md`](TRACKER.md).

## Ringkasan

- **Status:** **Terbuka.** Akar masalah dipetakan dari log dan perbandingan
  modul stock 6.12; belum ada patch atau kandidat perbaikan yang diuji.
- **Kandidat terdampak:** `7.3.5 LTS + D7.3`, Build ID
  `a9753b8a61fb462aa482f05e7f4245a7d7b0ae60`, kernel
  `7.3.5-android18-0-g01edf3f5566f-dirty-4k`, Android
  `X6871-17.0.0.101(OP001PF001AZ)` (17 Desember 2026).
- **Gejala:** video YouTube rusak setengah layar saat ditampilkan kecil di
  mode lanskap dengan overlay komentar di samping. Screenshot dan scrcpy
  menampilkan gambar normal, sehingga buffer hasil komposisi tidak rusak.
  Perangkat terhubung lewat adb dan log diambil langsung dari perangkat.

## Bukti log (17 Desember 2026, WIB)

Dua kejadian teramati; kejadian pertama memuat korupsi yang dilaporkan.

1. Transisi mode 120→60 Hz. Pada 10.16.05 HWC mencatat
   `IRIS_LOG_SERV: SetActiveConfig: 1080x2436@60` dan
   `setActiveConfigWithConstraints():4925), config:2`, diikuti
   `IRIS_LOG_MTPQ: Call setDispPQBufHandle() failed` dan
   `Binder transaction failure ... error: -13 (Permission denied)`. HWC
   berhenti mengirim frame selama sekitar 10,3 dtk lalu 7,4 dtk:
   `updateFps():4458), (type:1, mode:2) fps:0.266431,dur:11259.96,max:10345.03,min:8.64`
   dan `fps:0.134949,dur:7410.23,max:7410.23,min:7410.23`. Sebelumnya,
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
   120 Hz dan sekitar 60×/dtk setelah kernel menerapkan mode 60 Hz pada
   10.16.27 (`mtk_drm_crtc_mode_check++ from 1 to 2`,
   `mtk_panel_ext_param_set set mode=2 FPS from 120 to 60`,
   `drm_invoke_fps_chg_callbacks,new_fps =60`). Underflow berlanjut sampai
   layar dimatikan sekitar 10.18.41; dekode video sudah berhenti jauh lebih
   awal, sehingga OVL tetap underflow meski tidak ada frame baru dari
   aplikasi.
3. Kejadian kedua sekitar 10.20.14 saat layar dimatikan dan mode 120→144:
   lima `ovl status error:0x5`, lalu
   `mtk_drm_crtc_mode_check++ from 1 to 0`,
   `mtk_panel_ext_param_set set mode=0 FPS from 120 to 144`, `_iris_switch()`,
   dan `iris_lightoff`. Tidak ada underflow berkelanjutan setelah layar mati.

## Kesimpulan sementara

Underflow terjadi pada pipa `OVL1_2L` dan `OVL3_2L`, yaitu jalur pembacaan
data scanout; buffer komposisi (screenshot/scrcpy) tetap normal. Gejala dimulai
setelah transisi 120→60 Hz yang tertunda dan HWC stall, lalu bertahan sampai
layar mati. `mmclk` tidak berubah saat 120→60 (`mmclk=179 pixclk_min=193`
pada kedua mode; 144 Hz memakai `213`), jadi penurunan `mmclk` bukan
satu-satunya penyebab. Kegagalan `setDispPQBufHandle()`/`EACCES` pada mode
switch juga dilaporkan terjadi pada 6.18 dengan binder C; ini masalah
vendor/SELinux (HWC `mtk_hal_pq` ke service `pq_aidl`), bukan regresi Rust
Binder/7.3, dan belum terbukti sebagai pemicu underflow.

## Perbandingan dengan stock 6.12

Modul `mediatek_drm_v1.ko` stock 6.12 dibandingkan dengan build 7.3. Driver
7.3 dibangun dari `v1/`; `v1/mtk_disp_ovl.c` identik dengan 6.18 dan
`v1/mtk_drm_crtc.c` hanya berbeda pada rename API
`drm_atomic_state`→`drm_atomic_commit`. Perbedaan fungsional yang relevan:

| Mekanisme | Stock 6.12 vs 7.3 (`v1/`) | Sumber donor |
|---|---|---|
| `mtk_dsi_set_mmclk_by_datarate_V2` | Stock 4300 B; memanggil `mtk_drm_get_mmclk` (`last_pixclk`) dan melewati penurunan `mmclk` bila `qos_ctx->mmclk_need_up_now` dan `last_pixclk > pixclk`. 7.3 3252 B; field/flag tidak ada di `v1/mtk_disp_pmqos.h`. | Tanzanite v1 (non-v1 7.3 juga punya) |
| `mtk_dsi_change_vfp` | Stock 2064 B; dipanggil dari `mtk_dsi_io_cmd` dan `mtk_dsi_timing_change`. 7.3 tidak ada. | Eron 6.6 (platform MT6835) |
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

## Peta root fix

1. **P0 — paritas transisi timing/FPS DSI.** Port `mtk_dsi_change_vfp` dari
   Eron 6.6 (sesuaikan platform MT6835→MT6895) dan sambungkan ke
   `mtk_dsi_io_cmd` serta `mtk_dsi_timing_change` seperti stock; samakan
   `mtk_dsi_vdo_timing_change` dengan Samsung 6.18; tambahkan
   `mtk_hrt_issue_flag_set` (Samsung 6.18 v1). Uji reproduksi video kecil +
   komentar.
2. **P1 — clock/QoS transisi.** Port `mmclk_need_up_now`/`last_pixclk` dan
   `mtk_drm_mmdvfs_mode_switch` dari tanzanite v1,
   `mtk_drm_mmdvfs_enable_vcp` dari Samsung 6.18, lalu reverse-engineer
   `mtk_disp_bw_adjust_resolution` dan jalur `update hrt bw` dari stock.
3. **P2 — paritas HRT/SRT/OVL.** Bandingkan semantik
   `mtk_drm_pan_disp_set_hrt_bw` (stock 2060 B vs 1148 B; stock memanggil
   `mtk_ddp_comp_get_type`) dan call-site `mtk_ovl_update_hrt_usage`; jangan
   port `mtk_ovl_report_*` sebelum delta semantik jelas karena logika intinya
   sudah inline.
4. **P3 — idle/ESD.** `mtk_drm_vdo_mode_enter/leave_idle_cb`,
   `mtk_vidle_timer*`, dan `mtk_drm_esd_recover` bila P0–P2 belum menutup
   gejala.

## Verifikasi

Reproduksi: YouTube lanskap, video kecil + overlay komentar, putar/jeda dan
ganti mode; pantau `ovl status error:0x5`, `frame underflow`, dan jeda
`updateFps` HWC. Setelah kandidat: build penuh + Single Boot + **8/8 ABI
lokal**, uji video penuh, rotasi, layar mati/nyala, 60/120/144 Hz,
screenshot/scrcpy, tanpa warning/Oops baru. Status: belum ada perubahan kode;
pengujian perbaikan belum dilakukan.
