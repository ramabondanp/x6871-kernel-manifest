<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Indeks 548 modul stock X6871 pada 165SP09

[Migrasi](README.md) · [Analisis per subsistem](MODULES.md) · [Cakupan dan ABI](MODULES.md#cakupan-dan-abi) · [Dump stock](SOURCES.md#dump-stock-per-rilis)

Cari nama berkas dengan akhiran `.ko` atau pilih kelompok perubahan
terhadap 155SP20.

| Perubahan | Modul |
|---|---:|
| [Modul baru](#modul-baru) | 2 |
| [Byte kode berbeda](#byte-kode-berbeda) | 264 |
| [Kode sama dengan perubahan data atau alias](#kode-sama-dengan-perubahan-data-atau-alias) | 10 |
| [Kode sama tanpa indikasi perubahan data yang diperiksa](#kode-sama-tanpa-indikasi-perubahan-data-yang-diperiksa) | 272 |

## Cara membaca tabel

Setiap baris mewakili satu nama internal dengan nama berkas stock.
Kolom partisi memuat semua lokasi salinan. Kategori menunjukkan hasil
perbandingan ELF AArch64. Kehadiran berkas belum membuktikan modul
dimuat atau probe berhasil.

| Kode | Partisi |
|---|---|
| B | `vendor_boot` |
| V | `vendor_dlkm` |
| O | `odm_dlkm` |
| S | `system_dlkm` |

- **Fungsi** dan **objek** menghitung nama simbol yang muncul, hilang,
  berubah ukuran atau berbeda byte sebelum relokasi. Kelompokkan nama
  berulang dan normalkan akhiran numerik `.llvm`. Hanya sebagian objek
  bernama diperiksa. Abaikan `__llvm_fs_discriminator__`.
- **Δ byte** adalah selisih total ukuran seksi executable SP09 terhadap
  SP20. Nilai nol juga bisa terjadi saat isi berubah dengan panjang sama.
- **CRC** menghitung simbol impor dengan CRC berbeda per modul.
  Satu simbol dapat dihitung di banyak baris. Tanda — berarti modul baru.
- Pemeriksaan teks mencari rangkaian karakter cetak minimal enam karakter
  pada seksi data. Data biner dapat terbaca sebagai teks. Untuk `kheaders`,
  perubahan menyangkut arsip yang tertanam.

Untuk mengulang pemeriksaan, mulai dengan [inventaris dan contoh disassembly](SOURCES.md#ulangi-komparasi-di-server-lain).
Bandingkan seksi `SHF_EXECINSTR`, simbol `STT_FUNC` dan `STT_OBJECT`,
`.modinfo`, `__version_ext_names` dan `__version_ext_crcs` atau `__versions`. Konfirmasi
jalur panggilan dengan `llvm-objdump -dr` dan cocokkan dengan DT
gabungan sebelum memilih perubahan untuk port.

## Modul baru

| Berkas | Partisi | Fungsi | Δ byte | Objek | CRC |
|---|---|---:|---:|---:|---:|
| `exynos-hvm.ko` | S | — | — | — | — |
| `rm69220_fhdp_dsi_vdo_dsc_csot_csot_144hz_x6861.ko` | B | — | — | — | — |

## Byte kode berbeda

| Berkas | Partisi | Fungsi | Δ byte | Objek | CRC |
|---|---|---:|---:|---:|---:|
| `6lowpan.ko` | S | 11 | -336 | 2 | 11 |
| `8021q.ko` | S | 6 | 168 | 0 | 63 |
| `9pnet.ko` | S | 39 | 0 | 0 | 28 |
| `9pnet_fd.ko` | S | 12 | -284 | 0 | 17 |
| `adaptive-ts.ko` | O | 39 | -908 | 0 | 57 |
| `adsp.ko` | V | 5 | 448 | 0 | 30 |
| `aee_aed.ko` | B | 29 | 188 | 0 | 38 |
| `aee_hangdet.ko` | B | 4 | 244 | 1 | 20 |
| `apu_top.ko` | V | 14 | 652 | 2 | 125 |
| `apusys.ko` | V | 61 | 3272 | 1 | 189 |
| `aqc111.ko` | S | 13 | 0 | 0 | 45 |
| `asix.ko` | S | 9 | 12 | 0 | 71 |
| `atf_logger.ko` | V | 7 | -160 | 0 | 13 |
| `audio_ipi.ko` | V | 8 | 76 | 0 | 6 |
| `ax88179_178a.ko` | S | 8 | -4 | 0 | 49 |
| `blocktag.ko` | B | 10 | 1352 | 0 | 30 |
| `bluetooth.ko` | S | 992 | 13480 | 4 | 107 |
| `bootprof.ko` | B | 2 | 112 | 0 | 14 |
| `bsd_comp.ko` | S | 4 | 56 | 0 | 5 |
| `bt_drv_6895.ko` | V | 33 | 264 | 1 | 59 |
| `btbcm.ko` | S | 11 | -108 | 0 | 9 |
| `btif_drv.ko` | V | 2 | 60 | 0 | 19 |
| `btqca.ko` | S | 7 | -8 | 0 | 11 |
| `btsdio.ko` | S | 7 | 0 | 0 | 28 |
| `cache-parity.ko` | B | 1 | -4 | 0 | 21 |
| `camera_dpe_isp70.ko` | V | 13 | -528 | 0 | 58 |
| `camera_eeprom_v4l2.ko` | V | 23 | 7676 | 9 | 15 |
| `can-bcm.ko` | S | 17 | -688 | 0 | 42 |
| `can-dev.ko` | S | 13 | -132 | 3 | 37 |
| `can-gw.ko` | S | 4 | -32 | 0 | 21 |
| `can-raw.ko` | S | 12 | 1860 | 0 | 33 |
| `can.ko` | S | 4 | 0 | 0 | 33 |
| `ccci_dpmaif.ko` | V | 44 | -8 | 0 | 47 |
| `ccci_md_all.ko` | V | 17 | 3464 | 0 | 65 |
| `ccci_util_lib.ko` | V | 14 | -496 | 0 | 18 |
| `ccmni.ko` | V | 3 | 112 | 0 | 31 |
| `cctrng.ko` | S | 8 | -40 | 0 | 21 |
| `cdc-acm.ko` | S | 14 | -264 | 0 | 55 |
| `cdc_ncm.ko` | S | 8 | 64 | 0 | 49 |
| `cfg80211.ko` | V | 99 | 224 | 0 | 84 |
| `chipsemi_chsc5xxx_old.ko` | O | 54 | -2800 | 0 | 54 |
| `clkbuf.ko` | B | 8 | 192 | 0 | 19 |
| `connfem.ko` | V | 5 | 1832 | 0 | 41 |
| `conninfra.ko` | V | 54 | -20 | 1 | 86 |
| `connscp.ko` | V | 5 | 156 | 0 | 20 |
| `cpudvfs.ko` | V | 1 | 112 | 0 | 35 |
| `cpufreq_sugov_ext.ko` | V | 10 | -604 | 0 | 66 |
| `cpuqos_v3.ko` | V | 3 | 112 | 0 | 39 |
| `device-apc-common.ko` | B | 1 | 112 | 0 | 6 |
| `drm_display_helper.ko` | B | 39 | 8944 | 7 | 37 |
| `dw9784ois.ko` | O | 9 | 68 | 0 | 24 |
| `elliptic-ultrasound.ko` | V | 5 | 224 | 0 | 23 |
| `ffa_v11.ko` | B | 2 | 4 | 1 | 18 |
| `fhctl.ko` | V | 1 | 112 | 1 | 20 |
| `flashlight.ko` | O, V | 4 | -56 | 2 | 21 |
| `fmradio_drv_connac2x.ko` | V | 8 | 172 | 3 | 30 |
| `focaltech_ft3683g.ko` | O | 12 | 1464 | 0 | 59 |
| `fpsgo.ko` | V | 25 | 272 | 0 | 1 |
| `ftdi_sio.ko` | S | 13 | 112 | 1 | 27 |
| `ged.ko` | V | 4 | 672 | 1 | 72 |
| `gnss.ko` | S | 1 | 116 | 0 | 15 |
| `gps_drv_dl_v050.ko` | V | 11 | 564 | 0 | 36 |
| `gps_pwr.ko` | V | 1 | 112 | 0 | 10 |
| `gps_scp.ko` | V | 2 | 224 | 0 | 10 |
| `gt9886.ko` | V | 8 | 108 | 0 | 55 |
| `gt9896s.ko` | V | 1 | 0 | 0 | 48 |
| `gt9916_common.ko` | O | 20 | 1216 | 0 | 73 |
| `gz_irq_mod.ko` | V | 5 | 128 | 0 | 17 |
| `gz_log_mod.ko` | V | 2 | 116 | 0 | 20 |
| `gz_main_mod.ko` | V | 4 | -92 | 0 | 30 |
| `gz_trusty_mod.ko` | V | 1 | 40 | 0 | 23 |
| `gzvm.ko` | S | 21 | 1052 | 2 | 42 |
| `hci_uart.ko` | S | 50 | -104 | 0 | 112 |
| `hf_manager.ko` | V | 7 | -836 | 0 | 23 |
| `hiber.ko` | O | 4 | 224 | 0 | 13 |
| `hidp.ko` | S | 16 | 2012 | 0 | 55 |
| `ieee802154.ko` | S | 48 | -32 | 1 | 51 |
| `ieee802154_6lowpan.ko` | S | 11 | -448 | 0 | 43 |
| `ieee802154_socket.ko` | S | 7 | 468 | 0 | 49 |
| `ili7838e_fhdp_dsi_cmd_dsc_tm_tm_120hz_cl9.ko` | B | 2 | 0 | 1 | 35 |
| `imgsensor.ko` | O, V | 49 | 46712 | 76 | 71 |
| `isee.ko` | B | 21 | 3456 | 0 | 42 |
| `jpeg-driver.ko` | V | 35 | 816 | 3 | 48 |
| `l2tp_core.ko` | S | 9 | 0 | 0 | 41 |
| `l2tp_ppp.ko` | S | 16 | 768 | 0 | 56 |
| `leds-aw22xxx.ko` | O, B | 1 | 0 | 0 | 36 |
| `leds-mtk.ko` | B | 1 | 0 | 0 | 13 |
| `log_store.ko` | B | 2 | 224 | 0 | 22 |
| `low_latency_sched.ko` | B | 53 | 448 | 0 | 108 |
| `mac80211.ko` | V | 145 | 732 | 1 | 164 |
| `mac802154.ko` | S | 21 | 232 | 0 | 66 |
| `macsec.ko` | S | 48 | 556 | 0 | 57 |
| `main2af.ko` | O | 24 | 3256 | 8 | 27 |
| `main3af.ko` | O | 9 | 528 | 0 | 26 |
| `mainaf.ko` | O | 47 | 6216 | 7 | 27 |
| `mali_kbase_mt6895_a16w.ko` | V | 120 | 1184 | 5 | 199 |
| `mcDrvModule.ko` | B | 9 | 580 | 0 | 54 |
| `mcupm.ko` | V | 1 | 112 | 0 | 17 |
| `md_cooling_all.ko` | V | 2 | 112 | 0 | 20 |
| `mddp.ko` | V | 4 | 60 | 1 | 27 |
| `mdp_drv_mt6895.ko` | B | 30 | 2344 | 0 | 103 |
| `mediatek_drm_v1.ko` | B | 1259 | 6876 | 125 | 370 |
| `met.ko` | V | 9 | 172 | 7 | 56 |
| `mkp.ko` | B | 8 | 648 | 0 | 25 |
| `mmprofile.ko` | B | 10 | 1960 | 0 | 12 |
| `monitor_hang.ko` | B | 3 | 224 | 1 | 28 |
| `mrdump.ko` | B | 3 | 48 | 0 | 23 |
| `mt6375-battery.ko` | O, B | 1 | 0 | 0 | 61 |
| `mt6895-mt6368.ko` | V | 2 | 224 | 0 | 34 |
| `mtk-btcvsd.ko` | V | 4 | 24 | 0 | 25 |
| `mtk-cam-isp.ko` | V | 12 | 440 | 5 | 188 |
| `mtk-cmdq-drv-ext.ko` | B | 86 | -1196 | 2 | 64 |
| `mtk-dvfsrc-helper.ko` | B | 6 | 448 | 0 | 41 |
| `mtk-lpm-legacy.ko` | V | 1 | 112 | 0 | 34 |
| `mtk-mmc-dbg.ko` | B | 4 | 140 | 0 | 12 |
| `mtk-mmc-mod.ko` | B | 12 | 784 | 0 | 102 |
| `mtk-mmdvfs-debug-v3.ko` | B | 4 | -4 | 0 | 31 |
| `mtk-mml.ko` | B | 14 | -5452 | 8 | 200 |
| `mtk-scp-audiocommon.ko` | V | 4 | 340 | 0 | 16 |
| `mtk-soc-offload-common.ko` | V | 2 | 224 | 0 | 17 |
| `mtk-swpm-legacy.ko` | V | 1 | 112 | 0 | 10 |
| `mtk-vcodec-dec.ko` | V | 6 | 112 | 0 | 138 |
| `mtk-vmm-spm.ko` | B | 14 | -20 | 0 | 13 |
| `mtk-vow.ko` | V | 11 | -1632 | 0 | 16 |
| `mtk_aie_71.ko` | V | 6 | 36 | 0 | 95 |
| `mtk_battery_manager.ko` | O, B | 1 | 0 | 0 | 30 |
| `mtk_ccd_remoteproc.ko` | V | 4 | -204 | 0 | 44 |
| `mtk_ccuv.ko` | V | 1 | 224 | 0 | 53 |
| `mtk_cm_mgr_legacy_v1.ko` | V | 1 | -4 | 0 | 15 |
| `mtk_core_ctl.ko` | V | 1 | 112 | 0 | 41 |
| `mtk_disp_sec.ko` | V | 1 | 0 | 0 | 27 |
| `mtk_fpsgo_v8.ko` | V | 3 | 0 | 0 | 42 |
| `mtk_gpu_qos.ko` | V | 1 | 112 | 0 | 12 |
| `mtk_gpueb.ko` | V | 5 | 448 | 0 | 29 |
| `mtk_gpufreq_wrapper.ko` | V | 8 | 344 | 0 | 21 |
| `mtk_hcp_isp71.ko` | V | 4 | 688 | 0 | 41 |
| `mtk_heap_debug.ko` | V | 28 | -3236 | 8 | 37 |
| `mtk_imgsys_isp71.ko` | V | 3 | 92 | 0 | 141 |
| `mtk_ioctl_powerhal.ko` | V | 4 | 224 | 0 | 7 |
| `mtk_ioctl_touch_boost.ko` | V | 1 | 224 | 0 | 7 |
| `mtk_iommu.ko` | B | 13 | 72 | 0 | 53 |
| `mtk_irtx_pwm.ko` | B | 1 | 112 | 0 | 23 |
| `mtk_low_battery_throttling.ko` | V | 5 | -4 | 0 | 35 |
| `mtk_mdpm.ko` | V | 1 | 112 | 0 | 14 |
| `mtk_pbm.ko` | V | 4 | 112 | 0 | 19 |
| `mtk_peak_power_budget.ko` | V | 41 | 116 | 0 | 44 |
| `mtk_perf_ioctl.ko` | V | 9 | 224 | 0 | 7 |
| `mtk_printk_ctrl.ko` | B | 1 | 112 | 0 | 10 |
| `mtk_sbe.ko` | V | 2 | -12 | 0 | 33 |
| `mtk_sbe_ioctl.ko` | V | 3 | 224 | 0 | 7 |
| `mtk_tinysys_ipi.ko` | B, V | 2 | 144 | 0 | 5 |
| `mtu3.ko` | B | 17 | 96 | 0 | 119 |
| `mux_switch.ko` | B | 2 | 112 | 0 | 22 |
| `netfs.ko` | S | 36 | 692 | 0 | 83 |
| `nfc.ko` | S | 35 | 1804 | 0 | 69 |
| `nfc_i2c.ko` | O, B | 3 | 336 | 0 | 25 |
| `pages_prefilter.ko` | O | 9 | 224 | 0 | 20 |
| `pca_tfcp_ta.ko` | O, B | 5 | -164 | 0 | 28 |
| `pd_dbg_info.ko` | O, B | 2 | 120 | 0 | 2 |
| `pda_drv_mt6895.ko` | V | 7 | 84 | 0 | 34 |
| `phy-mtk-xsphy.ko` | B | 35 | 112 | 0 | 47 |
| `pinctrl-mtk-common-v2_debug.ko` | B | 1 | 112 | 0 | 20 |
| `pmic_temp.ko` | V | 1 | 96 | 4 | 17 |
| `powerhal_cpu_ctrl.ko` | V | 3 | 112 | 0 | 18 |
| `ppp_deflate.ko` | S | 1 | 16 | 0 | 5 |
| `ppp_generic.ko` | S | 31 | 4188 | 0 | 47 |
| `ppp_mppe.ko` | S | 5 | 0 | 0 | 9 |
| `pppox.ko` | S | 1 | 176 | 0 | 8 |
| `pps_core.ko` | S | 14 | 964 | 0 | 15 |
| `pptp.ko` | S | 4 | 344 | 0 | 39 |
| `priority_allocate.ko` | O | 4 | 560 | 0 | 23 |
| `ptp.ko` | S | 8 | 1512 | 1 | 25 |
| `pwrseq-core.ko` | S | 8 | -52 | 1 | 28 |
| `r8152.ko` | S | 123 | 280 | 0 | 77 |
| `rfcomm.ko` | S | 22 | 1744 | 0 | 96 |
| `rfkill.ko` | S | 14 | 400 | 0 | 19 |
| `rpmb-mtk.ko` | B | 8 | 856 | 0 | 35 |
| `rt5133-regulator.ko` | B | 1 | -4 | 0 | 32 |
| `rt6160-regulator.ko` | B | 2 | 0 | 0 | 26 |
| `rt_pd_manager.ko` | O, B | 4 | -68 | 0 | 38 |
| `rtc-mt6685.ko` | B | 3 | 112 | 0 | 31 |
| `rtl8150.ko` | S | 10 | -336 | 0 | 36 |
| `rust_binder.ko` | S | 894 | 44676 | 248 | 92 |
| `scheduler.ko` | V | 14 | 540 | 0 | 79 |
| `scp.ko` | V | 18 | 800 | 0 | 60 |
| `sec.ko` | B, V | 2 | 224 | 0 | 23 |
| `sensorhub.ko` | V | 8 | 328 | 0 | 30 |
| `slbc_mt6895.ko` | B | 2 | 112 | 0 | 21 |
| `slcan.ko` | S | 3 | 112 | 1 | 26 |
| `slhc.ko` | S | 1 | 0 | 0 | 3 |
| `snd-soc-audiodsp-common.ko` | V | 1 | 112 | 0 | 37 |
| `snd-soc-aw87xxx.ko` | V | 4 | 352 | 0 | 28 |
| `snd-soc-fs1599.ko` | V | 6 | 492 | 0 | 31 |
| `snd-soc-fs1894.ko` | V | 4 | 568 | 0 | 41 |
| `snd-soc-mt6368.ko` | V | 8 | 172 | 0 | 37 |
| `snd-soc-mt6895-afe.ko` | V | 1 | -4 | 0 | 77 |
| `snd-soc-mtk-common.ko` | V | 7 | 624 | 0 | 47 |
| `snd-soc-mtk-scp-ultra.ko` | V | 5 | 560 | 0 | 34 |
| `snd-soc-oca72xxx.ko` | V | 2 | -8 | 0 | 22 |
| `sspm_v3.ko` | V | 1 | 112 | 0 | 15 |
| `sub2af.ko` | O | 7 | 304 | 0 | 26 |
| `subaf.ko` | O | 20 | 2152 | 0 | 26 |
| `system_heap.ko` | B | 7 | 96 | 0 | 51 |
| `tc_charger_framework.ko` | O, B | 36 | 1420 | 24 | 109 |
| `tc_chg_type_det.ko` | O, B | 9 | -524 | 0 | 32 |
| `tc_gauge.ko` | O, B | 2 | -32 | 0 | 22 |
| `tc_otg_ctrl.ko` | O, B | 3 | 112 | 0 | 32 |
| `tc_pd_adapter.ko` | O, B | 4 | 12 | 0 | 27 |
| `tc_pd_algo.ko` | O, B | 1 | 0 | 0 | 21 |
| `tc_pep50.ko` | O, B | 3 | 88 | 2 | 66 |
| `tc_trancare.ko` | O, B | 7 | 1804 | 1 | 13 |
| `tcpc_class.ko` | O, B | 427 | 2236 | 32 | 47 |
| `tcpc_mt6375.ko` | O, B | 55 | 20 | 0 | 44 |
| `teeperf.ko` | B | 3 | 112 | 0 | 14 |
| `thd.ko` | B, V | 7 | 440 | 1 | 25 |
| `thermal_interface.ko` | V | 8 | 112 | 0 | 38 |
| `tipc.ko` | S | 215 | -400 | 0 | 111 |
| `tkv.ko` | B | 2 | 112 | 0 | 9 |
| `tkv_recovery.ko` | B | 2 | 112 | 0 | 9 |
| `tls.ko` | S | 27 | 2052 | 0 | 80 |
| `tnek.ko` | B, V | 2 | 224 | 0 | 5 |
| `touch_boost.ko` | V | 12 | 112 | 0 | 27 |
| `tran-led-core.ko` | O, B | 3 | -184 | 0 | 22 |
| `tran-proc-bootdevice-mod.ko` | B | 3 | 112 | 0 | 20 |
| `tran-ufshcd-core.ko` | B | 208 | 476 | 8 | 177 |
| `tran_audio_typec.ko` | O | 11 | 544 | 0 | 25 |
| `tran_block.ko` | B | 170 | 3684 | 5 | 267 |
| `tran_charge_transfer.ko` | O, B | 1 | 0 | 0 | 16 |
| `tran_fp.ko` | B | 5 | 336 | 0 | 82 |
| `tran_key_bigdata.ko` | O, B | 1 | 112 | 0 | 11 |
| `tran_mm_collect.ko` | O | 17 | 448 | 0 | 35 |
| `tran_mmc_block.ko` | B | 41 | 516 | 1 | 98 |
| `tran_perf_util.ko` | O | 2 | 92 | 0 | 19 |
| `tran_rhi.ko` | B | 1 | 112 | 0 | 10 |
| `tran_richtap_haptic_hv.ko` | O | 5 | 60 | 0 | 37 |
| `tran_scsi_mod.ko` | B | 58 | 968 | 3 | 138 |
| `tran_sd_mod.ko` | B | 22 | -68 | 2 | 43 |
| `tran_zram.ko` | O | 12 | 1272 | 3 | 76 |
| `trans_sched.ko` | O | 11 | 1784 | 0 | 59 |
| `transsion_tranlog.ko` | B, V | 7 | 708 | 0 | 10 |
| `ts_scp_common.ko` | V | 1 | 112 | 1 | 18 |
| `ufs-mediatek-dbg.ko` | B | 6 | 256 | 0 | 21 |
| `ufs-mediatek-mod.ko` | B | 32 | -120 | 0 | 147 |
| `usbmon.ko` | S | 17 | 2748 | 1 | 20 |
| `usbnet.ko` | S | 22 | 464 | 0 | 53 |
| `usbserial.ko` | S | 8 | -140 | 1 | 61 |
| `vcp.ko` | V | 2 | 76 | 0 | 53 |
| `vcpu_stall_detector.ko` | S | 4 | 0 | 0 | 9 |
| `vdec-fmt.ko` | V | 4 | 1008 | 0 | 63 |
| `videogo.ko` | V | 2 | 224 | 0 | 24 |
| `vip_engine.ko` | V | 1 | 0 | 0 | 41 |
| `virtio_balloon.ko` | S | 15 | -64 | 0 | 35 |
| `virtio_blk.ko` | S | 18 | -192 | 0 | 48 |
| `virtio_console.ko` | S | 27 | 224 | 0 | 54 |
| `virtio_pci.ko` | S | 11 | 0 | 0 | 80 |
| `virtio_pci_legacy_dev.ko` | S | 10 | 0 | 0 | 8 |
| `virtio_pci_modern_dev.ko` | S | 20 | 0 | 0 | 14 |
| `vmw_vsock_virtio_transport.ko` | S | 8 | 0 | 0 | 57 |
| `widevine_driver.ko` | V | 1 | 224 | 0 | 15 |
| `wlan_drv_gen4m_6895.ko` | V | 401 | 4084 | 58 | 166 |
| `wmt_chrdev_wifi_connac2.ko` | V | 1 | 112 | 0 | 13 |
| `wwan.ko` | S | 7 | 768 | 0 | 40 |
| `xhci-mtk-hcd-v2.ko` | B | 47 | 224 | 0 | 117 |
| `zsmalloc.ko` | S | 8 | -164 | 0 | 20 |

## Kode sama dengan perubahan data atau alias

| Berkas | Partisi | Fungsi | Δ byte | Objek | CRC |
|---|---|---:|---:|---:|---:|
| `connadp.ko` | V | 0 | 0 | 1 | 22 |
| `i2c-mt65xx.ko` | B | 0 | 0 | 4 | 28 |
| `kheaders.ko` | S | 0 | 0 | 0 | 4 |
| `mtk-dvfsrc.ko` | B | 0 | 0 | 2 | 29 |
| `mtk-spmi-pmic-adc.ko` | B | 0 | 0 | 0 | 23 |
| `mtk-spmi-pmic.ko` | B | 0 | 0 | 2 | 25 |
| `mtk-swpm-dbg-v6895.ko` | V | 0 | 0 | 1 | 14 |
| `rm69220_fhdp_dsi_vdo_dsc_csot_csot_144hz_cl8.ko` | B | 0 | 0 | 3 | 34 |
| `rm69220_fhdp_dsi_vdo_dsc_csot_csot_144hz_x6871.ko` | B | 0 | 0 | 3 | 37 |
| `tc_hl7139a.ko` | O, B | 0 | 0 | 1 | 29 |

## Kode sama tanpa indikasi perubahan data yang diperiksa

| Berkas | Partisi | Fungsi | Δ byte | Objek | CRC |
|---|---|---:|---:|---:|---:|
| `8250_mtk.ko` | B | 0 | 0 | 0 | 51 |
| `adsp-v2.ko` | V | 0 | 0 | 0 | 31 |
| `aee_rs.ko` | B | 0 | 0 | 0 | 3 |
| `ak7316.ko` | V | 0 | 0 | 0 | 19 |
| `ak7375c.ko` | V | 0 | 0 | 0 | 19 |
| `ak7377a.ko` | V | 0 | 0 | 0 | 19 |
| `arm_dsu_pmu.ko` | B, V | 0 | 0 | 0 | 18 |
| `aw36515.ko` | O | 0 | 0 | 0 | 13 |
| `aw36515_v4l2.ko` | V | 0 | 0 | 0 | 32 |
| `aw8601af.ko` | V | 0 | 0 | 0 | 19 |
| `backlight_cooling.ko` | V | 0 | 0 | 0 | 9 |
| `board_temp.ko` | V | 0 | 0 | 0 | 15 |
| `bu64253gwz.ko` | V | 0 | 0 | 0 | 19 |
| `c2k_usb.ko` | V | 0 | 0 | 0 | 21 |
| `c2k_usb_f_via_atc.ko` | V | 0 | 0 | 0 | 5 |
| `c2k_usb_f_via_ets.ko` | V | 0 | 0 | 0 | 5 |
| `c2k_usb_f_via_modem.ko` | V | 0 | 0 | 0 | 5 |
| `camera_af_media.ko` | V | 0 | 0 | 0 | 20 |
| `ccci_auxadc.ko` | V | 0 | 0 | 0 | 6 |
| `ccci_ccif.ko` | V | 0 | 0 | 0 | 16 |
| `ccci_fsm_scp.ko` | V | 0 | 0 | 0 | 17 |
| `ccd_rpmsg.ko` | V | 0 | 0 | 0 | 13 |
| `ccidvfs.ko` | V | 0 | 0 | 0 | 4 |
| `cdc_eem.ko` | S | 0 | 0 | 0 | 22 |
| `cdc_ether.ko` | S | 0 | 0 | 0 | 27 |
| `clk-bringup.ko` | B | 0 | 0 | 0 | 8 |
| `clk-chk-mt6895.ko` | B | 0 | 0 | 0 | 4 |
| `clk-common.ko` | B | 0 | 0 | 0 | 47 |
| `clk-dbg-mt6895.ko` | B | 0 | 0 | 0 | 3 |
| `clk-disable-unused.ko` | V | 0 | 0 | 0 | 10 |
| `clk-fmeter-mt6895.ko` | B | 0 | 0 | 0 | 8 |
| `clk-mt6895-adsp.ko` | B | 0 | 0 | 0 | 6 |
| `clk-mt6895-bus.ko` | B | 0 | 0 | 0 | 6 |
| `clk-mt6895-cam.ko` | B | 0 | 0 | 0 | 7 |
| `clk-mt6895-ccu.ko` | B | 0 | 0 | 0 | 6 |
| `clk-mt6895-img.ko` | B | 0 | 0 | 0 | 7 |
| `clk-mt6895-mdpsys.ko` | B | 0 | 0 | 0 | 6 |
| `clk-mt6895-mmsys.ko` | B | 0 | 0 | 0 | 7 |
| `clk-mt6895-peri.ko` | B | 0 | 0 | 0 | 7 |
| `clk-mt6895-vcodec.ko` | B | 0 | 0 | 0 | 7 |
| `clk-mt6895.ko` | B | 0 | 0 | 0 | 14 |
| `cmdq-platform-mt6895.ko` | B | 0 | 0 | 0 | 2 |
| `cmdq-sec-drv.ko` | V | 0 | 0 | 0 | 42 |
| `cmdq_helper_inf.ko` | B | 0 | 0 | 0 | 1 |
| `cqhci.ko` | B | 0 | 0 | 0 | 16 |
| `dbg_error_flag.ko` | B | 0 | 0 | 0 | 12 |
| `dbgtop-drm.ko` | B | 0 | 0 | 0 | 6 |
| `device-apc-mt6895.ko` | B | 0 | 0 | 0 | 7 |
| `drm_dma_helper.ko` | B | 0 | 0 | 0 | 25 |
| `dw9800k.ko` | V | 0 | 0 | 0 | 19 |
| `dw9800w.ko` | V | 0 | 0 | 0 | 19 |
| `emi-mpu-hook-v1.ko` | B, V | 0 | 0 | 0 | 1 |
| `emi-mpu-v2.ko` | B | 0 | 0 | 0 | 12 |
| `emi-mpu.ko` | B | 0 | 0 | 0 | 15 |
| `emi-slb.ko` | B | 0 | 0 | 0 | 12 |
| `emi.ko` | B | 0 | 0 | 0 | 16 |
| `extdev_io_class.ko` | B | 0 | 0 | 0 | 20 |
| `frs.ko` | V | 0 | 0 | 0 | 10 |
| `game.ko` | V | 0 | 0 | 0 | 3 |
| `gt9764.ko` | V | 0 | 0 | 0 | 20 |
| `gt9772a.ko` | V | 0 | 0 | 0 | 20 |
| `gt9772b.ko` | V | 0 | 0 | 0 | 20 |
| `gz_ipc_mod.ko` | V | 0 | 0 | 0 | 28 |
| `gz_tz_system.ko` | V | 0 | 0 | 0 | 21 |
| `gz_virtio_mod.ko` | V | 0 | 0 | 0 | 29 |
| `imgsensor-glue.ko` | V | 0 | 0 | 0 | 3 |
| `industrialio-triggered-buffer.ko` | B | 0 | 0 | 0 | 8 |
| `iommu_debug.ko` | B | 0 | 0 | 0 | 20 |
| `iommu_gz.ko` | V | 0 | 0 | 0 | 1 |
| `iommu_secure.ko` | B | 0 | 0 | 0 | 3 |
| `iommu_test.ko` | V | 0 | 0 | 0 | 1 |
| `irq-dbg.ko` | B | 0 | 0 | 0 | 9 |
| `kfifo_buf.ko` | B | 0 | 0 | 0 | 8 |
| `last_bus.ko` | B | 0 | 0 | 0 | 10 |
| `lc898229.ko` | V | 0 | 0 | 0 | 20 |
| `leds-mtk-disp.ko` | B | 0 | 0 | 0 | 10 |
| `leds-mtk-pwm.ko` | B | 0 | 0 | 0 | 11 |
| `libarc4.ko` | S | 0 | 0 | 0 | 1 |
| `lm3644.ko` | V | 0 | 0 | 0 | 22 |
| `load_track.ko` | V | 0 | 0 | 0 | 3 |
| `mali_mgm_mt6895_a16w.ko` | V | 0 | 0 | 0 | 27 |
| `mali_prot_alloc_mt6895_a16w.ko` | V | 0 | 0 | 0 | 14 |
| `mediatek-cpufreq-hw.ko` | B | 0 | 0 | 0 | 22 |
| `met_backlight_api.ko` | V | 0 | 0 | 0 | 1 |
| `met_emi_api.ko` | V | 0 | 0 | 0 | 4 |
| `met_gpu_adv_api.ko` | V | 0 | 0 | 0 | 1 |
| `met_gpu_api.ko` | V | 0 | 0 | 0 | 1 |
| `met_ipi_api.ko` | V | 0 | 0 | 0 | 6 |
| `met_mcupm_api.ko` | V | 0 | 0 | 0 | 1 |
| `met_scmi_api.ko` | V | 0 | 0 | 0 | 6 |
| `met_sspm_api.ko` | V | 0 | 0 | 0 | 4 |
| `met_vcore_api.ko` | V | 0 | 0 | 0 | 1 |
| `mii.ko` | S | 0 | 0 | 0 | 4 |
| `mm-fake-engine.ko` | B | 0 | 0 | 0 | 6 |
| `mm-monitor-platform-mt6895.ko` | B | 0 | 0 | 0 | 1 |
| `mmqos-common.ko` | B | 0 | 0 | 0 | 76 |
| `mmqos-mt6895.ko` | B | 0 | 0 | 0 | 5 |
| `mmqos_wrapper.ko` | B | 0 | 0 | 0 | 7 |
| `mt6315-regulator.ko` | B | 0 | 0 | 0 | 22 |
| `mt6363-regulator.ko` | B | 0 | 0 | 0 | 28 |
| `mt6368-accdet.ko` | V | 0 | 0 | 0 | 39 |
| `mt6368-regulator.ko` | B | 0 | 0 | 0 | 28 |
| `mt6375-adc.ko` | B | 0 | 0 | 0 | 20 |
| `mt6375-auxadc.ko` | B | 0 | 0 | 0 | 44 |
| `mt6375-charger.ko` | O, B | 0 | 0 | 0 | 53 |
| `mt6375.ko` | B | 0 | 0 | 0 | 25 |
| `mt6685-audclk.ko` | B | 0 | 0 | 0 | 8 |
| `mt6685-core.ko` | B | 0 | 0 | 0 | 5 |
| `mt6895_dcm.ko` | B | 0 | 0 | 0 | 3 |
| `mtk-afe-external.ko` | B | 0 | 0 | 0 | 1 |
| `mtk-cam-plat-mt6895.ko` | V | 0 | 0 | 0 | 1 |
| `mtk-cam-plat-util.ko` | V | 0 | 0 | 0 | 1 |
| `mtk-composite.ko` | V | 0 | 0 | 0 | 21 |
| `mtk-cqdma.ko` | V | 0 | 0 | 0 | 32 |
| `mtk-dvfsrc-devfreq.ko` | B | 0 | 0 | 0 | 14 |
| `mtk-dvfsrc-regulator.ko` | B | 0 | 0 | 0 | 11 |
| `mtk-dvfsrc-start.ko` | V | 0 | 0 | 0 | 5 |
| `mtk-emi.ko` | B | 0 | 0 | 0 | 16 |
| `mtk-icc-core.ko` | B | 0 | 0 | 0 | 30 |
| `mtk-ipesys-me.ko` | V | 0 | 0 | 0 | 14 |
| `mtk-kpd.ko` | O, B | 0 | 0 | 0 | 16 |
| `mtk-lpm-dbg-common-v1-legacy.ko` | V | 0 | 0 | 0 | 28 |
| `mtk-lpm-dbg-mt6895-legacy.ko` | V | 0 | 0 | 0 | 4 |
| `mtk-lpm-plat-v1-legacy.ko` | V | 0 | 0 | 0 | 9 |
| `mtk-mbox-mailbox.ko` | B | 0 | 0 | 0 | 16 |
| `mtk-mbox.ko` | B, V | 0 | 0 | 0 | 15 |
| `mtk-mm-monitor-controller.ko` | B | 0 | 0 | 0 | 34 |
| `mtk-mmdebug-vcp-stub.ko` | B | 0 | 0 | 0 | 1 |
| `mtk-mmdvfs-debug.ko` | B | 0 | 0 | 0 | 1 |
| `mtk-mmdvfs-ftrace.ko` | B | 0 | 0 | 0 | 10 |
| `mtk-mmdvfs-v3.ko` | B | 0 | 0 | 0 | 41 |
| `mtk-mmdvfs.ko` | B | 0 | 0 | 0 | 26 |
| `mtk-mminfra-debug.ko` | B | 0 | 0 | 0 | 25 |
| `mtk-mminfra-imax.ko` | B | 0 | 0 | 0 | 18 |
| `mtk-mminfra-util.ko` | B | 0 | 0 | 0 | 6 |
| `mtk-mml-mt6895.ko` | B | 0 | 0 | 0 | 5 |
| `mtk-pm-domain-disable-unused.ko` | V | 0 | 0 | 0 | 4 |
| `mtk-pmic-keys.ko` | B | 0 | 0 | 0 | 27 |
| `mtk-pmic-wrap.ko` | B | 0 | 0 | 0 | 19 |
| `mtk-pwm.ko` | B | 0 | 0 | 0 | 15 |
| `mtk-scp-ultra.ko` | V | 0 | 0 | 0 | 3 |
| `mtk-scp-vow.ko` | V | 0 | 0 | 0 | 1 |
| `mtk-scpsys-bringup.ko` | B | 0 | 0 | 0 | 9 |
| `mtk-scpsys-mt6895.ko` | B | 0 | 0 | 0 | 8 |
| `mtk-scpsys.ko` | B | 0 | 0 | 0 | 29 |
| `mtk-smi-dbg.ko` | B | 0 | 0 | 0 | 42 |
| `mtk-smi.ko` | B | 0 | 0 | 0 | 33 |
| `mtk-socinfo.ko` | B | 0 | 0 | 0 | 6 |
| `mtk-sp-spk-amp.ko` | V | 0 | 0 | 0 | 10 |
| `mtk-spmi-pmic-debug.ko` | B | 0 | 0 | 0 | 13 |
| `mtk-ssc-dbg-v2.ko` | V | 0 | 0 | 0 | 4 |
| `mtk-ssc.ko` | V | 0 | 0 | 0 | 10 |
| `mtk-swpm-dbg-common-v1-legacy.ko` | V | 0 | 0 | 0 | 1 |
| `mtk-swpm-perf-arm-pmu-legacy.ko` | B | 0 | 0 | 0 | 7 |
| `mtk-uart-apdma.ko` | B | 0 | 0 | 0 | 28 |
| `mtk-vcodec-common.ko` | V | 0 | 0 | 0 | 35 |
| `mtk-vcodec-enc.ko` | V | 0 | 0 | 0 | 136 |
| `mtk-vcodec-sys-api.ko` | V | 0 | 0 | 0 | 3 |
| `mtk-vmm-isp71-regulator.ko` | V | 0 | 0 | 0 | 43 |
| `mtk_apu_power_throttling.ko` | V | 0 | 0 | 0 | 9 |
| `mtk_battery_oc_throttling.ko` | V | 0 | 0 | 0 | 24 |
| `mtk_bp_thl.ko` | V | 0 | 0 | 0 | 18 |
| `mtk_cm_ipi_legacy_v1.ko` | V | 0 | 0 | 0 | 3 |
| `mtk_cm_mgr_mt6895.ko` | V | 0 | 0 | 0 | 27 |
| `mtk_cpu_power_throttling.ko` | V | 0 | 0 | 0 | 30 |
| `mtk_dcm.ko` | B | 0 | 0 | 0 | 5 |
| `mtk_disp_notify.ko` | B | 0 | 0 | 0 | 1 |
| `mtk_dramc.ko` | B | 0 | 0 | 0 | 10 |
| `mtk_dynamic_loading_throttling.ko` | V | 0 | 0 | 0 | 27 |
| `mtk_game.ko` | V | 0 | 0 | 0 | 34 |
| `mtk_gpu_hal.ko` | V | 0 | 0 | 0 | 3 |
| `mtk_gpu_power_throttling.ko` | V | 0 | 0 | 0 | 21 |
| `mtk_gpufreq_mt6895.ko` | V | 0 | 0 | 0 | 14 |
| `mtk_imgsys_cmdq_isp71.ko` | V | 0 | 0 | 0 | 53 |
| `mtk_imgsys_v4l2.ko` | V | 0 | 0 | 0 | 18 |
| `mtk_iommu_util.ko` | B | 0 | 0 | 0 | 4 |
| `mtk_jpeg.ko` | V | 0 | 0 | 0 | 100 |
| `mtk_md_power_throttling.ko` | V | 0 | 0 | 0 | 8 |
| `mtk_panel_ext.ko` | B | 0 | 0 | 0 | 2 |
| `mtk_perf_common.ko` | V | 0 | 0 | 0 | 31 |
| `mtk_qos.ko` | V | 0 | 0 | 0 | 14 |
| `mtk_rpmsg_mbox.ko` | B, V | 0 | 0 | 0 | 4 |
| `mtk_sec_heap.ko` | V | 0 | 0 | 0 | 32 |
| `mtk_slbc.ko` | B | 0 | 0 | 0 | 1 |
| `mtk_sync.ko` | B | 0 | 0 | 0 | 6 |
| `mtk_u_ether.ko` | V | 0 | 0 | 0 | 25 |
| `mtk_usb_f_rndis.ko` | V | 0 | 0 | 0 | 46 |
| `mtk_wdt.ko` | B | 0 | 0 | 0 | 16 |
| `nhc_dest.ko` | S | 0 | 0 | 0 | 3 |
| `nhc_fragment.ko` | S | 0 | 0 | 0 | 3 |
| `nhc_hop.ko` | S | 0 | 0 | 0 | 3 |
| `nhc_ipv6.ko` | S | 0 | 0 | 0 | 3 |
| `nhc_mobility.ko` | S | 0 | 0 | 0 | 3 |
| `nhc_routing.ko` | S | 0 | 0 | 0 | 3 |
| `nhc_udp.ko` | S | 0 | 0 | 0 | 7 |
| `nvmem-mt635x-efuse.ko` | B | 0 | 0 | 0 | 21 |
| `nvmem_mtk-devinfo.ko` | B | 0 | 0 | 0 | 7 |
| `ocp81375_v4l2.ko` | V | 0 | 0 | 0 | 32 |
| `open-dice.ko` | S | 0 | 0 | 0 | 12 |
| `pd-chk-mt6895.ko` | B | 0 | 0 | 0 | 5 |
| `perf_common_v.ko` | V | 0 | 0 | 0 | 1 |
| `phy-mtk-ufs.ko` | B | 0 | 0 | 0 | 14 |
| `pinctrl-mt6895.ko` | B | 0 | 0 | 0 | 8 |
| `pinctrl-mtk-v2.ko` | B | 0 | 0 | 0 | 47 |
| `pmic_lbat_service.ko` | B | 0 | 0 | 0 | 20 |
| `pmic_lvsys_notify.ko` | B | 0 | 0 | 0 | 17 |
| `pmsr.ko` | V | 0 | 0 | 0 | 7 |
| `ps5170.ko` | B | 0 | 0 | 0 | 26 |
| `ptp_kvm.ko` | S | 0 | 0 | 0 | 3 |
| `pwm-mtk-disp.ko` | B | 0 | 0 | 0 | 13 |
| `r8153_ecm.ko` | S | 0 | 0 | 0 | 14 |
| `reboot-mode.ko` | B, V | 0 | 0 | 0 | 8 |
| `regulator-vibrator.ko` | B | 0 | 0 | 0 | 14 |
| `reset-ti-syscon.ko` | B | 0 | 0 | 0 | 11 |
| `rpmb.ko` | B | 0 | 0 | 0 | 12 |
| `rps_perf.ko` | V | 0 | 0 | 0 | 1 |
| `rt4831a_drv.ko` | B | 0 | 0 | 0 | 10 |
| `sd_tray.ko` | B | 0 | 0 | 0 | 10 |
| `sec-rng.ko` | B | 0 | 0 | 0 | 9 |
| `sgm37864_v4l2.ko` | V | 0 | 0 | 0 | 32 |
| `slbc_ipi.ko` | B | 0 | 0 | 0 | 3 |
| `slbc_trace.ko` | B | 0 | 0 | 0 | 3 |
| `soc_temp_lvts.ko` | V | 0 | 0 | 0 | 15 |
| `spi-mt65xx.ko` | B | 0 | 0 | 0 | 36 |
| `splitswitch-gpio.ko` | V | 0 | 0 | 0 | 9 |
| `spmi-mtk-mpu.ko` | B, V | 0 | 0 | 0 | 9 |
| `spmi-mtk-pmif.ko` | B | 0 | 0 | 0 | 38 |
| `syscon-reboot-mode.ko` | B, V | 0 | 0 | 0 | 9 |
| `task_turbo_v.ko` | V | 0 | 0 | 0 | 3 |
| `tc_adapter_class.ko` | O, B | 0 | 0 | 0 | 9 |
| `tc_algorithm_class.ko` | O, B | 0 | 0 | 0 | 9 |
| `tc_ambient_temp_det.ko` | O, B | 0 | 0 | 0 | 15 |
| `tc_audio.ko` | O, B | 0 | 0 | 0 | 14 |
| `tc_auto_test.ko` | O, B | 0 | 0 | 0 | 25 |
| `tc_charger_class.ko` | O, B | 0 | 0 | 0 | 10 |
| `tc_common_class.ko` | O, B | 0 | 0 | 0 | 9 |
| `tc_hvdcp20_algo.ko` | O, B | 0 | 0 | 0 | 16 |
| `tc_lcd_notify.ko` | O, B | 0 | 0 | 0 | 7 |
| `tc_misc_intf.ko` | O, B | 0 | 0 | 0 | 34 |
| `tc_pe20_algo.ko` | O, B | 0 | 0 | 0 | 19 |
| `tc_phy_insert_det.ko` | O, B | 0 | 0 | 0 | 14 |
| `tc_pid_chg_algo.ko` | O, B | 0 | 0 | 0 | 16 |
| `tc_pmic.ko` | O, B | 0 | 0 | 0 | 12 |
| `tc_port_corrosion_prevention.ko` | O, B | 0 | 0 | 0 | 7 |
| `tc_ta_class.ko` | O, B | 0 | 0 | 0 | 8 |
| `tc_tc30_algo.ko` | O, B | 0 | 0 | 0 | 16 |
| `tc_tcpc.ko` | O, B | 0 | 0 | 0 | 13 |
| `tc_temp_forecast.ko` | O, B | 0 | 0 | 0 | 12 |
| `tc_tfcp_ta.ko` | O, B | 0 | 0 | 0 | 17 |
| `tc_water_detect.ko` | O, B | 0 | 0 | 0 | 28 |
| `tcpci_late_sync.ko` | O, B | 0 | 0 | 0 | 4 |
| `thermal-generic-adc.ko` | V | 0 | 0 | 0 | 15 |
| `thermal_trace.ko` | V | 0 | 0 | 0 | 16 |
| `timer-mediatek.ko` | B | 0 | 0 | 0 | 15 |
| `tinysys-scmi.ko` | B | 0 | 0 | 0 | 9 |
| `tipc_diag.ko` | S | 0 | 0 | 0 | 10 |
| `trace_mmstat.ko` | V | 0 | 0 | 0 | 25 |
| `tran-ufshcd-pltfrm.ko` | B | 0 | 0 | 0 | 29 |
| `tran_audio_control.ko` | V | 0 | 0 | 0 | 13 |
| `tran_expand_key.ko` | B | 0 | 0 | 0 | 1 |
| `tran_extcon_usb.ko` | O, B | 0 | 0 | 0 | 29 |
| `tran_health_sched.ko` | O | 0 | 0 | 0 | 24 |
| `tran_ldo.ko` | O, B | 0 | 0 | 0 | 24 |
| `tran_usb_ctrl.ko` | O, B | 0 | 0 | 0 | 32 |
| `trusted_mem.ko` | V | 0 | 0 | 0 | 22 |
| `tui-common.ko` | V | 0 | 0 | 0 | 1 |
| `uload_ind.ko` | V | 0 | 0 | 0 | 18 |
| `usb_boost.ko` | B | 0 | 0 | 0 | 20 |
| `usb_dp_selector.ko` | B | 0 | 0 | 0 | 15 |
| `usb_meta.ko` | B | 0 | 0 | 0 | 34 |
| `vcan.ko` | S | 0 | 0 | 0 | 12 |
| `vcp_status.ko` | B | 0 | 0 | 0 | 1 |
