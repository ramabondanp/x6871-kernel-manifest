<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Inventaris node X6871

[Komponen utama](DEVICES.md) · [Overlay saja](DEVICES-OVERLAY.md) · [Buat tabel baru](DT-MAPPING.md)

Path, `compatible` dan status dicocokkan dengan [dump SP20](DT-MAPPING.md#acuan-firmware).
Dari 916 node DTB dasar, 904 berstatus `okay` atau `ok`. Sepuluh berstatus
`disabled`, satu `disable` dan satu `enable`. Kolom status mempertahankan
ejaan firmware. Semua 62 node overlay lolos filter status pada fragmennya.
Tabel ini memuat seluruh 978 node, termasuk yang tidak lolos filter.

**Driver dan Asal** mempertahankan pemetaan awal port 6.12 beserta koreksi
manual Iris. Baca [arti kolom](DEVICES.md#ringkasan) dan
[catatan port](../archive/6.18/DT-PORT.md) sebelum menilai selisih driver.
Untuk memeriksa build lain, buat tabel terpisah dari modul build tersebut.

## Indeks subsistem

[Storage / UFS / MMC](#storage--ufs--mmc) · [USB / Type-C / Charging](#usb--type-c--charging) · [Display / Touch / LED](#display--touch--led)

[Kamera / Flash](#kamera--flash) · [Audio](#audio) · [Connectivity (WiFi/BT/GPS/NFC/FM)](#connectivity-wifibtgpsnfcfm)

[Sensor (IMU/ALSPS/MAG/BARO)](#sensor-imualspsmagbaro) · [Fingerprint / Secure / TrustZone](#fingerprint--secure--trustzone) · [PMIC / Regulator / Thermal](#pmic--regulator--thermal)

[Power / PM / Clock / Debug](#power--pm--clock--debug) · [Modem / Jaringan seluler](#modem--jaringan-seluler) · [Lain-lain](#lain-lain)

### Storage / UFS / MMC

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/disable_unused/disable-unused-clk-ufs_ao_config` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-ufs_pdn_cfg` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/soc/mmc@11240000` | `mediatek,common-mmc-v2` | `mtk_mmc` | source | `disabled` |
| `/soc/mmc@11242000` | `mediatek,common-mmc-v2` | `mtk_mmc` | source | `disabled` |
| `/soc/syscon@112b8000` | `mediatek,mt6895-ufs_ao_config\|syscon\|simple-mfd` | — | node platform | `okay` |
| `/soc/syscon@112bc000` | `mediatek,mt6895-ufs_pdn_cfg\|syscon\|simple-mfd` | — | node platform | `okay` |
| `/soc/ufshci@112b0000` | `mediatek,mt8183-ufshci` | `kernel-6.12/drivers/ufs/host/ufs-mediatek.c` | built-in | `okay` |

### USB / Type-C / Charging

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/battery-manager` | `mediatek,battery manager` | `mtk_battery_manager` | source | `okay` |
| `/charger` | `mediatek,charger` | `drivers/power/supply/mtk_charger.c` | built-in | `okay` |
| `/charger-cooler` | `mediatek,mt6375-charger-cooler` | `drivers/thermal/mediatek/charger_cooling.c` | built-in | `okay` |
| `/disable_unused/disable-unused-pd-adsp_infra` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-pd-adsp_top_dormant` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-pd-audio` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-pd-disp` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-pd-disp1` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-pd-mdp0` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-pd-mdp1` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-pd-mm_infra` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-pd-mm_proc_dormant` | `mediatek,scpsys-disable-unused` | `mtk_pm_domain_disable_unused` | source | `okay` |
| `/extcon_usb` | `mediatek,extcon-usb` | `drivers/misc/mediatek/extcon/extcon-mtk-usb.c` | built-in | `okay` |
| `/extcon_usb1` | `mediatek,extcon-usb` | `drivers/misc/mediatek/extcon/extcon-mtk-usb.c` | built-in | `okay` |
| `/lk-charger` | `mediatek,lk_charger` | — | node platform | `okay` |
| `/low-battery-throttling` | `mediatek,low_battery_throttling` | `mtk_low_battery_throttling` | source | `okay` |
| `/pd-adapter` | `mediatek,pd_adapter` | `drivers/power/supply/mtk_pd_adapter.c` | built-in | `okay` |
| `/pdc` | `mediatek,charger,pd` | `drivers/power/supply/mtk_pd.c` | built-in | `okay` |
| `/pe` | `mediatek,charger,pe` | `drivers/power/supply/mtk_pe.c` | built-in | `okay` |
| `/pe2` | `mediatek,charger,pe2` | `drivers/power/supply/mtk_pe2.c` | built-in | `okay` |
| `/pe45` | `mediatek,charger,pe45` | `drivers/power/supply/mtk_pe4_5.c` | built-in | `okay` |
| `/pe5` | `mediatek,charger,pe5` | `drivers/power/supply/mtk_pe5.c` | built-in | `okay` |
| `/soc/rt-pd-manager` | `mediatek,rt-pd-manager` | `rt_pd_manager` | source | `okay` |
| `/soc/i2c@11280000/mt6375@34/chg` | `mediatek,mt6375-chg` | `mt6375_charger` | source | `okay` |
| `/soc/i2c@11280000/mt6375@34/mtk-gauge` | `mediatek,mt6375-gauge` | `mt6375_battery` | source | `okay` |
| `/soc/i2c@11280000/mt6375@34/mtk_battery_oc_throttling` | `mediatek,mt6375-battery_oc_throttling` | `mtk_battery_oc_throttling` | source | `okay` |
| `/soc/i2c@11280000/mt6375@34/tcpc` | `mediatek,mt6375-tcpc` | `tcpc_mt6375` | source | `okay` |
| `/soc/smi-pd-cam-main` | `mediatek,smi-pd` | `mtk-smi` | source | `okay` |
| `/soc/smi-pd-cam-mraw` | `mediatek,smi-pd` | `mtk-smi` | source | `okay` |
| `/soc/smi-pd-cam-suba` | `mediatek,smi-pd` | `mtk-smi` | source | `okay` |
| `/soc/smi-pd-cam-subb` | `mediatek,smi-pd` | `mtk-smi` | source | `okay` |
| `/soc/smi-pd-cam-subc` | `mediatek,smi-pd` | `mtk-smi` | source | `okay` |
| `/soc/smi-pd-dip1` | `mediatek,smi-pd` | `mtk-smi` | source | `okay` |
| `/soc/smi-pd-ipe` | `mediatek,smi-pd` | `mtk-smi` | source | `okay` |
| `/soc/smi-pd-isp-main` | `mediatek,smi-pd` | `mtk-smi` | source | `okay` |
| `/soc/syscon@11201000` | `mediatek,mt6895-ssusb_device\|syscon` | — | node platform | `okay` |
| `/soc/syscon@11203e00` | `mediatek,mt6895-ssusb_sifslv_ippc\|syscon` | — | node platform | `okay` |
| `/soc/syscon@11213e00` | `mediatek,mt6895-ssusb_sifslv_ippc_p1\|syscon` | — | node platform | `okay` |
| `/soc/typec_mux_switch` | `mediatek,typec_mux_switch` | `mux_switch` | source | `okay` |
| `/soc/usb-boost-manager` | `mediatek,usb-boost\|mediatek,mt6895-usb-boost` | `usb_boost` | source | `okay` |
| `/soc/usb-meta` | `mediatek,usb-meta` | `usb_meta` | source | `okay` |
| `/soc/usb-phy` | `mediatek,fpga-u3phy` | `drivers/phy/mediatek/phy-mtk-fpgaphy.c` | built-in | `disabled` |
| `/soc/usb-phy0@11e40000` | `mediatek,xsphy` | `phy_mtk_xsphy` | source | `okay` |
| `/soc/usb-phy1@11e30000` | `mediatek,xsphy` | `phy_mtk_xsphy` | source | `okay` |
| `/soc/usb0@11201000` | `mediatek,mtu3\|mediatek,mt6895-mtu3` | `mtu3` | source | `okay` |
| `/soc/usb0@11201000/xhci0@11200000` | `mediatek,mtk-xhci` | `xhci_mtk_hcd_v2` | source | `okay` |
| `/soc/usb1@11211000` | `mediatek,mtu3` | `mtu3` | source | `okay` |
| `/soc/usb1@11211000/xhci1@11210000` | `mediatek,mtk-xhci-p1` | `xhci_mtk_hcd_v2` | source | `okay` |
| `/soc/usb_dp_selector@10005600` | `mediatek,usb_dp_selector` | `usb_dp_selector` | source | `okay` |
| `frag@1/sliptswitch_gpio_audioswitch` | `transsion,sliptswitch-gpio-audioswitch` | `splitswitch-gpio` | source | `okay` |
| `frag@22` | `transsion,extcon-usb` | `tran_extcon_usb` | source | `okay` |
| `frag@29/usb_control` | `transsion, usb_control` | `tran_usb_ctrl` | source | `okay` |
| `frag@37/pid_chg` | `tc,pid_chg_algo` | `tc_pid_chg_algo` | source | `okay` |
| `frag@37/tc_30` | `transsion,tc30_charger` | `tc_tc30_algo` | source | `okay` |
| `frag@37/tc_chgtype` | `tc_chgtype` | `tc_chg_type_det` | source | `okay` |
| `frag@37/tc_gauge` | `tc_gauge` | `tc_gauge` | source | `okay` |
| `frag@37/tc_hvdcp20` | `transsion,hvdcp20_charger` | `tc_hvdcp20_algo` | source | `okay` |
| `frag@37/tc_pd` | `transsion,pd_charger` | `tc_pd_algo` | source | `okay` |
| `frag@37/tc_pe2` | `transsion,pe20_charger` | `tc_pe20_algo` | source | `okay` |
| `frag@37/tc_tcpc` | `tc_tcpc` | `tc_tcpc` | source | `okay` |
| `frag@37/tran_otg` | `tran,otg_fun` | `tc_otg_ctrl` | source | `okay` |
| `frag@38` | `tc,charger` | `tc_charger_framework` | source | `okay` |
| `frag@43` | `mediatek,lk_charger` | — | node platform | `okay` |

### Display / Touch / LED

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/backlight-cooler` | `mediatek,backlight-cooler` | `backlight_cooling` | source | `okay` |
| `/soc/disp_aal@1400d000` | `mediatek,disp_aal0\|mediatek,mt6895-disp-aal` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_aal@1440d000` | `mediatek,disp_aal1\|mediatek,mt6895-disp-aal` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_c3d@14008000` | `mediatek,disp_c3d0\|mediatek,mt6895-disp-c3d` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_c3d@14408000` | `mediatek,disp_c3d1\|mediatek,mt6895-disp-c3d` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ccorr@1400a000` | `mediatek,disp_ccorr0\|mediatek,mt6895-disp-ccorr` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ccorr@1400b000` | `mediatek,disp_ccorr0\|mediatek,mt6895-disp-ccorr` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ccorr@1440a000` | `mediatek,disp_ccorr2\|mediatek,mt6895-disp-ccorr` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ccorr@1440b000` | `mediatek,disp_ccorr3\|mediatek,mt6895-disp-ccorr` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_chist@14011000` | `mediatek,disp_chist0\|mediatek,mt6895-disp-chist` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_chist@14012000` | `mediatek,disp_chist1\|mediatek,mt6895-disp-chist` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_chist@14411000` | `mediatek,disp_chist2\|mediatek,mt6895-disp-chist` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_chist@14412000` | `mediatek,disp_chist3\|mediatek,mt6895-disp-chist` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_cm@14013000` | `mediatek,disp_cm0\|mediatek,mt6895-disp-cm` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_cm@14413000` | `mediatek,disp_cm1\|mediatek,mt6895-disp-cm` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_color@14009000` | `mediatek,disp_color0\|mediatek,mt6895-disp-color` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_color@14409000` | `mediatek,disp_color1\|mediatek,mt6895-disp-color` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_dither@14010000` | `mediatek,disp_dither0\|mediatek,mt6895-disp-dither` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_dither@14410000` | `mediatek,disp_dither1\|mediatek,mt6895-disp-dither` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_dp_intf0@1441d000` | `mediatek,dp_intf\|mediatek,mt6895-dp-intf` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_dsc1_wrap@14415000` | `mediatek,disp_dsc1_wrap\|mediatek,mt6895-disp-dsc` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_dsc_wrap@14015000` | `mediatek,disp_dsc_wrap\|mediatek,mt6895-disp-dsc` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_gamma@1400e000` | `mediatek,disp_gamma0\|mediatek,mt6895-disp-gamma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_gamma@1440e000` | `mediatek,disp_gamma1\|mediatek,mt6895-disp-gamma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_mdp_aal@1400c000` | `mediatek,disp_mdp_aal0\|mediatek,mt6895-dmdp-aal` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_mdp_aal@1440c000` | `mediatek,disp_mdp_aal1\|mediatek,mt6895-dmdp-aal` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_merge@14016000` | `mediatek,disp_merge0\|mediatek,mt6895-disp-merge` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_merge@14416000` | `mediatek,disp_merge1\|mediatek,mt6895-disp-merge` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_mutex@14001000` | `mediatek,disp_mutex0\|mediatek,mt6895-disp-mutex` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ovl@14002000` | `mediatek,disp_ovl0\|mediatek,mt6895-disp-ovl` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ovl@14003000` | `mediatek,disp_ovl0_2l\|mediatek,mt6895-disp-ovl` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ovl@14004000` | `mediatek,disp_ovl1_2l\|mediatek,mt6895-disp-ovl` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ovl@14402000` | `mediatek,disp_ovl1\|mediatek,mt6895-disp-ovl` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ovl@14403000` | `mediatek,disp_ovl2_2l\|mediatek,mt6895-disp-ovl` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ovl@14404000` | `mediatek,disp_ovl3_2l\|mediatek,mt6895-disp-ovl` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_postmask0@1400f000` | `mediatek,disp_postmask0\|mediatek,mt6895-disp-postmask` | `drivers/gpu/drm/mediatek/mediatek_v2/mtk_disp_postmask.c` | built-in | `okay` |
| `/soc/disp_postmask0@1440f000` | `mediatek,disp_postmask1\|mediatek,mt6895-disp-postmask` | `drivers/gpu/drm/mediatek/mediatek_v2/mtk_disp_postmask.c` | built-in | `okay` |
| `/soc/disp_pwm0@1100e000` | `mediatek,disp_pwm0\|mediatek,mt6895-disp-pwm0` | `pwm_mtk_disp` | source | `okay` |
| `/soc/disp_rdma@14006000` | `mediatek,disp_rdma0\|mediatek,mt6895-disp-rdma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_rdma@1401c000` | `mediatek,disp_rdma1\|mediatek,mt6895-disp-rdma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_rdma@14406000` | `mediatek,disp_rdma2\|mediatek,mt6895-disp-rdma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_rdma@1441c000` | `mediatek,disp_rdma3\|mediatek,mt6895-disp-rdma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_rsz0@14005000` | `mediatek,disp_rsz0\|mediatek,mt6895-disp-rsz` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_rsz0@14405000` | `mediatek,disp_rsz1\|mediatek,mt6895-disp-rsz` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_spr@14014000` | `mediatek,disp_spr0\|mediatek,mt6895-disp-SPR` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_spr@14414000` | `mediatek,disp_spr1\|mediatek,mt6895-disp-SPR` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_tdshp@14007000` | `mediatek,disp_tdshp0\|mediatek,mt6895-disp-tdshp` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_tdshp@14407000` | `mediatek,disp_tdshp1\|mediatek,mt6895-disp-tdshp` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_ufbc_wdma0@14419000` | `mediatek,disp_ufbc_wdma0` | — | node platform | `okay` |
| `/soc/disp_wdma0@14018000` | `mediatek,disp_wdma0\|mediatek,mt6895-disp-wdma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_wdma0@14418000` | `mediatek,disp_wdma2\|mediatek,mt6895-disp-wdma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_wdma1@1401f000` | `mediatek,disp_wdma1\|mediatek,mt6895-disp-wdma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/disp_wdma1@1441f000` | `mediatek,disp_wdma3\|mediatek,mt6895-disp-wdma` | `mediatek_drm_v1` | source | `okay` |
| `/soc/dispsys_config@14000000` | `mediatek,mt6895-disp` | `mediatek_drm_v1` | source | `okay` |
| `/drm_wv` | `mediatek,drm_wv` | `widevine_driver` | source | `okay` |
| `/soc/dsi@14017000` | `mediatek,dsi0\|mediatek,mt6895-dsi` | `drivers/gpu/drm/mediatek/mediatek_v2/mtk_dsi.c` | built-in | `okay` |
| `/soc/dsi_te` | `mediatek, dsi_te-eint` | — | node platform | `disabled` |
| `/soc/gateic@0` | `mediatek,mtk-drm-gateic-drv` | — | node platform | `okay` |
| `/soc/inlinerot@14020000` | `mediatek,inlinerot\|mediatek,mt6895-disp-inlinerotate` | `mediatek_drm_v1` | source | `okay` |
| `/soc/inlinerot@14420000` | `mediatek,inlinerot\|mediatek,mt6895-disp-inlinerotate` | `mediatek_drm_v1` | source | `okay` |
| `/soc/mipi_tx_config@11f70000` | `mediatek,mipi_tx_config0\|mediatek,mt6895-mipi-tx` | `drivers/gpu/drm/mediatek/mediatek_v2/mtk_mipi_tx.c` | built-in | `okay` |
| `/soc/disp_sec` | `mediatek,disp_sec` | `drivers/gpu/drm/mediatek/mediatek_v2/mtk_disp_sec.c` | built-in | `okay` |
| `/soc/drm@1000d000` | `mediatek,dbgtop-drm` | `dbgtop-drm` | source | `okay` |
| `/soc/iommu@1e802000` | `mediatek,mt6895-disp-iommu` | `mtk_iommu` | source | `okay` |
| `/soc/iommu@1e803000` | `mediatek,common-disp-iommu-bank1` | `iommu_secure` | source | `okay` |
| `/soc/iommu@1e804000` | `mediatek,common-disp-iommu-bank2` | `iommu_secure` | source | `okay` |
| `/soc/iommu@1e805000` | `mediatek,common-disp-iommu-bank3` | `iommu_secure` | source | `okay` |
| `/soc/iommu@1e806000` | `mediatek,common-disp-iommu-bank4` | `iommu_secure` | source | `okay` |
| `/soc/irtx_pwm` | `mediatek,irtx-pwm` | `drivers/misc/mediatek/irtx/mtk_irtx_pwm.c` | built-in | `okay` |
| `/soc/opp-table-disp0` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/soc/opp-table-disp1` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/soc/pwm@11008000` | `mediatek,pwm` | `drivers/misc/mediatek/pwm/mtk_pwm.c` | built-in | `okay` |
| `/soc/smi-disp-comm@1e801000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon` | — | node platform | `okay` |
| `/soc/smi-infra-disp-subcomm0@1e809000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-infra-disp-subcomm1@1e80a000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/touch` | `mediatek,touch` | `adaptive-ts` | source | `okay` |
| `frag@1/led@6` | `mediatek,lcd-backlight` | — | node platform | `okay` |
| `frag@19/panel1@0` | `rm69220,fhdp,dsi,vdo,dsc,csot,csot,144hz,x6871` | `panel_rm69220_vdo_x6871` | source | `okay` |
| `frag@2` | `mediatek,disp-leds` | `leds_mtk_disp` | source | `okay` |
| `frag@24/tran_led_core` | `tran,led_core` | `tran_led_core` | source | `okay` |
| `frag@25/aw22xxx_led@6a` | `awinic,aw22xxx_led` | `leds-aw22xxx` | source | `okay` |
| `frag@47/touch@0` | `goodix,gt9916` | `gt9916_common` | source | `ok` |

### Kamera / Flash

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/soc/cam_raw_a@1a030000` | `mediatek,cam-raw` | `mtk_cam_isp` | source | `okay` |
| `/soc/cam_raw_b@1a070000` | `mediatek,cam-raw` | `mtk_cam_isp` | source | `okay` |
| `/soc/cam_raw_c@1a0b0000` | `mediatek,cam-raw` | `mtk_cam_isp` | source | `okay` |
| `/soc/cam_yuv_a@1a050000` | `mediatek,cam-yuv` | `mtk_cam_isp` | source | `okay` |
| `/soc/cam_yuv_b@1a090000` | `mediatek,cam-yuv` | `mtk_cam_isp` | source | `okay` |
| `/soc/cam_yuv_c@1a0d0000` | `mediatek,cam-yuv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camera-fsync-ccu` | `mediatek,camera-fsync-ccu` | — | node platform | `okay` |
| `/soc/camera_camsys_ccu` | `mediatek,camera_camsys_ccu` | — | node platform | `okay` |
| `/soc/camera_imgsys_ccu` | `mediatek,camera_imgsys_ccu` | — | node platform | `okay` |
| `/soc/camisp@1a000000` | `mediatek,camisp` | `mtk_cam_isp` | source | `okay` |
| `/soc/camisp_l13` | `mediatek,camisp-larb` | `mtkcam/camsys/isp8/cam/mtk_cam-larb.c` | built-in | `okay` |
| `/soc/camisp_l14` | `mediatek,camisp-larb` | `mtkcam/camsys/isp8/cam/mtk_cam-larb.c` | built-in | `okay` |
| `/soc/camisp_l25` | `mediatek,camisp-larb` | `mtkcam/camsys/isp8/cam/mtk_cam-larb.c` | built-in | `okay` |
| `/soc/camisp_l26` | `mediatek,camisp-larb` | `mtkcam/camsys/isp8/cam/mtk_cam-larb.c` | built-in | `okay` |
| `/soc/camsv10@1a181000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv11@1a182000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv12@1a183000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv13@1a184000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv14@1a185000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv15@1a186000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv16@1a187000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv1@1a110000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv2@1a111000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv3@1a112000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv4@1a113000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv5@1a114000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv6@1a115000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv7@1a116000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv8@1a117000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/soc/camsv9@1a180000` | `mediatek,camsv` | `mtk_cam_isp` | source | `okay` |
| `/disable_unused/disable-unused-clk-cam_main_r1a` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-camsys_mraw` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-camsys_rawa` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-camsys_rawb` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-camsys_rawc` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-camsys_yuva` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-camsys_yuvb` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-camsys_yuvc` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-dip_nr_dip1` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-dip_top_dip1` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-imgsys_main` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-wpe1_dip1` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-wpe2_dip1` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-wpe3_dip1` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/flashlight_core` | `mediatek,flashlight_core` | `flashlight` | source | `okay` |
| `/soc/imgsys-cmdq@15002000` | `mediatek,imgsys-cmdq` | `mtk_imgsys_cmdq_isp71` | source | `okay` |
| `/soc/imgsys_fw@15000000` | `mediatek,imgsys-isp71` | `mtk_imgsys_isp71` | source | `okay` |
| `/soc/mraw1@1a130000` | `mediatek,mraw` | `mtk_cam_isp` | source | `okay` |
| `/soc/mraw2@1a140000` | `mediatek,mraw` | `mtk_cam_isp` | source | `okay` |
| `/soc/mraw3@1a150000` | `mediatek,mraw` | `mtk_cam_isp` | source | `okay` |
| `/soc/mraw4@1a160000` | `mediatek,mraw` | `mtk_cam_isp` | source | `okay` |
| `/opp-table-cam` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/soc/seninf_top@1a010000` | `mediatek,seninf-core` | `mtk_cam_isp` | source | `okay` |
| `/soc/pda@1a100000` | `mediatek,camera-pda` | `pda_drv_mt6895` | source | `okay` |
| `/soc/syscon@15000000` | `mediatek,mt6895-imgsys_main\|syscon` | — | node platform | `okay` |
| `/soc/syscon@15110000` | `mediatek,mt6895-dip_top_dip1\|syscon` | — | node platform | `okay` |
| `/soc/syscon@15130000` | `mediatek,mt6895-dip_nr_dip1\|syscon` | — | node platform | `okay` |
| `/soc/syscon@15220000` | `mediatek,mt6895-wpe1_dip1\|syscon` | — | node platform | `okay` |
| `/soc/syscon@15520000` | `mediatek,mt6895-wpe2_dip1\|syscon` | — | node platform | `okay` |
| `/soc/syscon@15620000` | `mediatek,mt6895-wpe3_dip1\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1a000000` | `mediatek,mt6895-cam_main_r1a\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1a04f000` | `mediatek,mt6895-camsys_rawa\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1a06f000` | `mediatek,mt6895-camsys_yuva\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1a08f000` | `mediatek,mt6895-camsys_rawb\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1a0af000` | `mediatek,mt6895-camsys_yuvb\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1a0cf000` | `mediatek,mt6895-camsys_rawc\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1a0ef000` | `mediatek,mt6895-camsys_yuvc\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1a170000` | `mediatek,mt6895-camsys_mraw\|syscon` | — | node platform | `okay` |
| `frag@51/seninf_csi_port_0` | `mediatek,seninf` | `mtk_cam_isp` | source | `okay` |
| `frag@51/seninf_csi_port_1` | `mediatek,seninf` | `mtk_cam_isp` | source | `okay` |
| `frag@51/seninf_csi_port_2` | `mediatek,seninf` | `mtk_cam_isp` | source | `okay` |
| `frag@51/seninf_csi_port_3` | `mediatek,seninf` | `mtk_cam_isp` | source | `okay` |
| `frag@58/camera_af_main@0C` | `mediatek,aw8601af` | `aw8601af` | source | `okay` |
| `frag@58/camera_eeprom0@50` | `mediatek,camera_eeprom` | `camera_eeprom_v4l2` | source | `okay` |
| `frag@58/sensor0@10` | `mediatek,imgsensor` | `imgsensor` | source | `okay` |
| `frag@59/camera_eeprom1@51` | `mediatek,camera_eeprom` | `camera_eeprom_v4l2` | source | `okay` |
| `frag@59/sensor1@4A` | `mediatek,imgsensor` | `imgsensor` | source | `okay` |
| `frag@60/sensor2@10` | `mediatek,imgsensor` | `imgsensor` | source | `okay` |
| `frag@61/sensor3@10` | `mediatek,imgsensor` | `imgsensor` | source | `okay` |

### Audio

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/atf_logger` | `mediatek,tfa_debug` | `atf_logger` | source | `okay` |
| `/audio_sram@1e102000` | `mediatek,audio_sram` | — | node platform | `okay` |
| `/mt6895-afe-pcm@1e100000` | `mediatek,mt6895-sound` | `snd_soc_mt6895_afe` | source | `okay` |
| `/mtk-btcvsd-snd@18830000` | `mediatek,mtk-btcvsd-snd` | `mtk_btcvsd` | source | `okay` |
| `/snd-audio-dsp` | `mediatek,snd-audio-dsp` | `snd_soc_audiodsp_common` | source | `okay` |
| `/snd-scp-ultra` | `mediatek,snd-scp-ultra` | `snd_soc_mtk_scp_ultra` | source | `okay` |
| `/soc/adsp-core0@1e020000` | `mediatek,mt6895-adsp_core_0` | `drivers/misc/mediatek/adsp/v2/adsp_driver_v2.c` | built-in | `disabled` |
| `/soc/adsp-core1@1e090000` | `mediatek,mt6895-adsp_core_1` | `drivers/misc/mediatek/adsp/v2/adsp_driver_v2.c` | built-in | `disabled` |
| `/soc/adspsys@1e000000` | `mediatek,mt6895-adspsys` | `drivers/misc/mediatek/adsp/v2/adsp_driver_v2.c` | built-in | `disabled` |
| `/sound` | `mediatek,mt6895-mt6368-sound` | `mt6895-mt6368` | source | `okay` |
| `/spmi@1c804000/second_pmic@5/accdet` | `mediatek,mt6368-accdet` | `mt6368-accdet` | source | `okay` |
| `/spmi@1c804000/second_pmic@5/mt6368codec` | `mediatek,mt6368-sound` | `snd_soc_mt6368` | source | `okay` |
| `/soc/vdec@16000000` | `mediatek,vcodec-dec` | `mtk_vcodec_dec` | source | `okay` |
| `/soc/venc@17020000` | `mediatek,vcodec-enc` | `mtk_vcodec_enc` | source | `okay` |
| `frag@1/tran_audio_controller` | `tran-audio-controller` | `tran_audio_control` | source | `okay` |
| `frag@5/fs15xx_pa@34` | `foursemi,fs15xx` | `snd_soc_fs1599` | source | `okay` |
| `frag@5/fs15xx_pa@35` | `foursemi,fs15xx` | `snd_soc_fs1599` | source | `okay` |

### Connectivity (WiFi/BT/GPS/NFC/FM)

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/connfem@18000000` | `mediatek,mt6895-connfem` | — | node platform | `okay` |
| `/connscp` | `mediatek,mt6895-conn_scp` | `connscp` | source | `okay` |
| `/consys@18000000` | `mediatek,mt6895-consys` | `connectivity/conninfra/conn_drv/connv2/platform/consys_hw_plat_data.c` | built-in | `okay` |
| `/soc/gps@18c00000` | `mediatek,mt6895-gps` | — | node platform | `okay` |
| `/soc/interconnect` | `mediatek,mt6895-mmqos` | `mmqos_mt6895` | source | `okay` |
| `/spmi@1c804000/mt6685_mfd/mt6685_consys` | `mediatek,mt6685-consys` | `mt6685-core` | source | `okay` |
| `/spmi@1c804000/pmic@4/mt6363-consys` | `mediatek,mt6363-consys` | `drivers/mfd/mtk-spmi-pmic.c` | built-in | `okay` |
| `/spmi@1c804000/second_pmic@5/mt6368-consys` | `mediatek,mt6368-consys` | `drivers/mfd/mtk-spmi-pmic.c` | built-in | `okay` |
| `/wifi@18000000` | `mediatek,wifi` | `connectivity/wlan/core/gen4m/os/linux/hif/axi/axi.c` | built-in | `okay` |
| `frag@9/nfc_nxp@28` | `nxp,pn544` | `nfc_i2c` | source | `okay` |

### Sensor (IMU/ALSPS/MAG/BARO)

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/soc/tran_sensor_cust` | `mediatek,tran_sensor` | — | tidak ada | `okay` |

### Fingerprint / Secure / TrustZone

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/fpsgo` | `mediatek,fpsgo` | `drivers/misc/mediatek/performance/fpsgo_v3/fbt/platform/fbt_cpu_platform.c` | built-in | `okay` |
| `/hwrng` | `arm,sec-rng` | `sec_rng` | source | `okay` |
| `/nebula/nebula-gz-log` | `android,nebula-gz-log-v1` | — | node platform | `okay` |
| `/soc/dmaheap_test0` | `mediatek, mtk_dmabufheap, iommu0` | — | node platform | `okay` |
| `/soc/dmaheap_test1` | `mediatek, mtk_dmabufheap, iommu1` | — | node platform | `okay` |
| `/soc/fingerprint` | `mediatek,goodix-fp` | — | node platform | `okay` |
| `/soc/iommu-test-ktf1` | `mediatek,mm-iommu-test-ktf1` | — | node platform | `okay` |
| `/soc/iommu@19010000` | `mediatek,mt6895-apu-iommu0` | `mtk_iommu` | source | `okay` |
| `/soc/iommu@19011000` | `mediatek,common-apu-iommu0-bank1` | `iommu_secure` | source | `okay` |
| `/soc/iommu@19012000` | `mediatek,common-apu-iommu0-bank2` | `iommu_secure` | source | `okay` |
| `/soc/iommu@19013000` | `mediatek,common-apu-iommu0-bank3` | `iommu_secure` | source | `okay` |
| `/soc/iommu@19014000` | `mediatek,common-apu-iommu0-bank4` | `iommu_secure` | source | `okay` |
| `/soc/iommu@19015000` | `mediatek,mt6895-apu-iommu1` | `mtk_iommu` | source | `okay` |
| `/soc/iommu@19016000` | `mediatek,common-apu-iommu1-bank1` | `iommu_secure` | source | `okay` |
| `/soc/iommu@19017000` | `mediatek,common-apu-iommu1-bank2` | `iommu_secure` | source | `okay` |
| `/soc/iommu@19018000` | `mediatek,common-apu-iommu1-bank3` | `iommu_secure` | source | `okay` |
| `/soc/iommu@19019000` | `mediatek,common-apu-iommu1-bank4` | `iommu_secure` | source | `okay` |
| `/soc/iommu@1e810000` | `mediatek,mt6895-mdp-iommu` | `mtk_iommu` | source | `okay` |
| `/soc/iommu@1e811000` | `mediatek,common-mdp-iommu-bank1` | `iommu_secure` | source | `okay` |
| `/soc/iommu@1e812000` | `mediatek,common-mdp-iommu-bank2` | `iommu_secure` | source | `okay` |
| `/soc/iommu@1e813000` | `mediatek,common-mdp-iommu-bank3` | `iommu_secure` | source | `okay` |
| `/soc/iommu@1e814000` | `mediatek,common-mdp-iommu-bank4` | `iommu_secure` | source | `okay` |
| `/soc/iommu_test` | `mediatek,ktf-iommu-test` | — | node platform | `okay` |
| `/soc/mtk_iommu_debug` | `mediatek,mt6895-iommu-debug` | `iommu_debug` | source | `okay` |
| `/soc/mtk_iommu_test0` | `mediatek,iommu-test-dom0` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test1` | `mediatek,iommu-test-dom1` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test2` | `mediatek,iommu-test-dom2` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test3` | `mediatek,iommu-test-dom3` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test4` | `mediatek,iommu-test-dom4` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test5` | `mediatek,iommu-test-dom5` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test6` | `mediatek,iommu-test-dom6` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test7` | `mediatek,iommu-test-dom7` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test8` | `mediatek,iommu-test-dom8` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test9` | `mediatek,iommu-test-dom9` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test_dmaheap_ccu0` | `mediatek,dmaheap-sec-ccu0` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test_dmaheap_normal` | `mediatek,dmaheap-normal` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test_dmaheap_normal_region` | `mediatek,dmaheap-sec-normal-region` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test_dmaheap_pa` | `mediatek,dmaheap-sec-pa` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test_dmaheap_up` | `mediatek,dmaheap-sec-up` | `iommu_test` | source | `okay` |
| `/soc/mtk_iommu_test_dmaheap_vdec` | `mediatek,dmaheap-sec-vdec` | `iommu_test` | source | `okay` |
| `/soc/mtkheap-page-prot` | `mediatek,dmaheap-mtk-sec-page` | `mtk_sec_heap` | source | `okay` |
| `/soc/mtkheap-page-svp` | `mediatek,dmaheap-mtk-sec-page` | `mtk_sec_heap` | source | `ok` |
| `/soc/mtkheap-page-wfd` | `mediatek,dmaheap-mtk-sec-page` | `mtk_sec_heap` | source | `ok` |
| `/soc/mtkheap-region-prot` | `mediatek,dmaheap-mtk-sec-region` | `mtk_sec_heap` | source | `okay` |
| `/soc/mtkheap-region-svp` | `mediatek,dmaheap-mtk-sec-region` | `mtk_sec_heap` | source | `ok` |
| `/soc/mtkheap-region-wfd` | `mediatek,dmaheap-mtk-sec-region` | `mtk_sec_heap` | source | `ok` |
| `/spmi@1c804000/mtee_svp` | `medaitek,svp` | — | node platform | `okay` |
| `/spmi@1c804000/mtee_svp/MTEE` | `mediatek,mtk_svp_on_mtee_support` | — | tidak ada | `okay` |
| `/spmi@1c804000/mtee_svp/SecureVideoPath` | `mediatek,mtk_sec_video_path_support` | — | tidak ada | `okay` |
| `/teeperf` | `mediatek,teeperf` | — | node platform | `okay` |
| `/trusty` | `android,trusty-smc-v1` | `gz_trusty_mod` | source | `okay` |
| `/trusty/mtee` | `mediatek,trusty-mtee-v1` | `gz_main_mod` | source | `okay` |
| `/trusty/trusty-gz-log` | `android,trusty-gz-log-v1` | `gz_log_mod` | source | `okay` |
| `/trusty/trusty-irq` | `android,trusty-irq-v1` | `gz_irq_mod` | source | `okay` |
| `/trusty/trusty-virtio` | `android,trusty-virtio-v1` | `gz_virtio_mod` | source | `okay` |
| `/trusty/tz-system` | `mediatek,trusty-tz` | `gz_tz_system` | source | `okay` |
| `/soc/vcp-iommu-sec` | `mediatek,vcp-io-sec` | `drivers/misc/mediatek/vcp/rv/vcp_helper.c` | built-in | `okay` |
| `/soc/vcp-iommu-vdec` | `mediatek,vcp-io-vdec` | `drivers/misc/mediatek/vcp/rv/vcp_helper.c` | built-in | `okay` |
| `/soc/vcp-iommu-venc` | `mediatek,vcp-io-venc` | `drivers/misc/mediatek/vcp/rv/vcp_helper.c` | built-in | `okay` |
| `/soc/vcp-iommu-work` | `mediatek,vcp-io-work` | `drivers/misc/mediatek/vcp/rv/vcp_helper.c` | built-in | `okay` |
| `/soc/vcp_iommu_ube_core` | `mediatek,vcp-io-ube-core` | `drivers/misc/mediatek/vcp/rv/vcp_helper.c` | built-in | `okay` |
| `/soc/vcp_iommu_ube_lat` | `mediatek,vcp-io-ube-lat` | `drivers/misc/mediatek/vcp/rv/vcp_helper.c` | built-in | `okay` |
| `/soc/vcu_iommu_venc` | `mediatek,vcu-io-venc` | `drivers/media/platform/mtk-vcu/mtk_vcu.c` | built-in | `okay` |
| `frag@13/fingerprint@0` | `tran_fp_legacy` | `tran_fp` | source | `okay` |

### PMIC / Regulator / Thermal

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/mt6363_temp` | `mediatek,mt6363-pmic-temp` | `pmic_temp` | source | `okay` |
| `/mt6368_temp` | `mediatek,mt6368-pmic-temp` | `pmic_temp` | source | `okay` |
| `/odm/rt5133-gpio1` | `regulator-fixed` | `kernel-6.12/drivers/regulator/fixed.c` | built-in | `okay` |
| `/odm/rt5133-gpio2` | `regulator-fixed` | `kernel-6.12/drivers/regulator/fixed.c` | built-in | `okay` |
| `/odm/rt5133-gpio3` | `regulator-fixed` | `kernel-6.12/drivers/regulator/fixed.c` | built-in | `okay` |
| `/pmic-oc-debug` | `mediatek,mt6895-oc-debug` | `drivers/misc/mediatek/pmic_protect/mtk-pmic-oc-debug.c` | built-in | `okay` |
| `/soc/i2c@11280000/mt6375@34` | `mediatek,mt6375` | `mt6375` | source | `okay` |
| `/soc/i2c@11280000/mt6375@34/adc` | `mediatek,mt6375-adc` | `mt6375_adc` | source | `okay` |
| `/soc/i2c@11280000/mt6375@34/auxadc` | `mediatek,pmic-auxadc\|mediatek,mt6375-auxadc` | `mt6375_auxadc` | source | `okay` |
| `/soc/i2c@11280000/mt6375@34/dbg` | `mediatek,mt6375-dbg` | `drivers/misc/mediatek/subpmic/subpmic-dbg.c` | built-in | `okay` |
| `/soc/i2c@11280000/mt6375@34/lbat_service` | `mediatek,mt6375-lbat-service` | `pmic_lbat_service` | source | `okay` |
| `/soc/i2c@11280000/rt5133@18` | `richtek,rt5133` | `rt5133_regulator` | source | `ok` |
| `/soc/md-auxadc` | `mediatek,md_auxadc` | `ccci_auxadc` | source | `okay` |
| `/soc/regulator-vibrator` | `regulator-vibrator` | `regulator-vibrator` | source | `okay` |
| `/spmi@1c804000/mt6319@6` | `mediatek,mt6319` | `mtk_spmi_pmic` | source | `okay` |
| `/spmi@1c804000/mt6319@6/extbuck_debug` | `mediatek,spmi-pmic-debug` | `mtk_spmi_pmic_debug` | source | `okay` |
| `/spmi@1c804000/mt6319@6/mt6319-6-regulator` | `mediatek,mt6315_6-regulator` | `mt6315_regulator` | source | `okay` |
| `/spmi@1c804000/mt6319@7` | `mediatek,mt6319` | `mtk_spmi_pmic` | source | `okay` |
| `/spmi@1c804000/mt6319@7/extbuck_debug` | `mediatek,spmi-pmic-debug` | `mtk_spmi_pmic_debug` | source | `okay` |
| `/spmi@1c804000/mt6319@7/mt6319-7-regulator` | `mediatek,mt6315_7-regulator` | `mt6315_regulator` | source | `okay` |
| `/spmi@1c804000/mt6685_mfd` | `mediatek,mt6685` | `mt6685_core` | source | `okay` |
| `/spmi@1c804000/mt6685_mfd/mt6685-audclk` | `mediatek,mt6685-audclk` | `mt6685-audclk`, `mt6685-core` | source | `okay` |
| `/spmi@1c804000/mt6685_mfd/mt6685-clkbuf` | `mediatek,mt6685-clkbuf` | `mt6685-core` | source | `okay` |
| `/spmi@1c804000/mt6685_mfd/mt6685_clock_buffer` | `mediatek,clock_buffer` | `drivers/mfd/mtk-spmi-pmic.c` | built-in | `okay` |
| `/spmi@1c804000/mt6685_mfd/mt6685_rtc` | `mediatek,mt6685-rtc` | `rtc_mt6685` | source | `okay` |
| `/spmi@1c804000/pmic@4` | `mediatek,mt6363` | `mtk_spmi_pmic` | source | `okay` |
| `/spmi@1c804000/pmic@4/mt6363-auxadc` | `mediatek,mt6363-auxadc` | `mtk_spmi_pmic_adc` | source | `okay` |
| `/spmi@1c804000/pmic@4/mt6363-efuse` | `mediatek,mt6363-efuse` | `nvmem-mt635x-efuse` | source | `okay` |
| `/spmi@1c804000/pmic@4/mt6363-pinctrl` | `mediatek,mt6363-pinctrl` | `drivers/pinctrl/mediatek/pinctrl-mt6363.c` | built-in | `okay` |
| `/spmi@1c804000/pmic@4/mt6363keys` | `mediatek,mt6363-keys` | `mtk_pmic_keys` | source | `okay` |
| `/spmi@1c804000/pmic@4/mtk-spmi-pmic-debug` | `mediatek,spmi-pmic-debug` | `mtk_spmi_pmic_debug` | source | `okay` |
| `/spmi@1c804000/pmic@4/mtk_dynamic_loading_throttling` | `mediatek,mt6363-dynamic_loading_throttling` | `mtk_dynamic_loading_throttling` | source | `okay` |
| `/spmi@1c804000/pmic@4/regulators` | `mediatek,mt6363-regulator` | `drivers/mfd/mtk-spmi-pmic.c` | built-in | `okay` |
| `/spmi@1c804000/second_pmic@5` | `mediatek,mt6368` | `mtk_spmi_pmic` | source | `okay` |
| `/spmi@1c804000/second_pmic@5/mt6368-auxadc` | `mediatek,mt6368-auxadc` | `mtk_spmi_pmic_adc` | source | `okay` |
| `/spmi@1c804000/second_pmic@5/mt6368-efuse` | `mediatek,mt6368-efuse` | `nvmem-mt635x-efuse` | source | `okay` |
| `/spmi@1c804000/second_pmic@5/mtk-spmi-pmic-debug` | `mediatek,spmi-pmic-debug` | `mtk_spmi_pmic_debug` | source | `okay` |
| `/spmi@1c804000/second_pmic@5/regulators` | `mediatek,mt6368-regulator` | `drivers/mfd/mtk-spmi-pmic.c` | built-in | `okay` |
| `/thermal-ntc1` | `mediatek,mt6685-tia-ntc` | `board_temp` | source | `okay` |
| `/thermal-ntc2` | `mediatek,mt6685-tia-ntc` | `board_temp` | source | `okay` |
| `/thermal-ntc3` | `mediatek,mt6685-tia-ntc` | `board_temp` | source | `okay` |
| `frag@37/tc_pmic` | `tc_pmic` | `tc_pmic` | source | `okay` |
| `frag@5/tran_ldo@28` | `tran,tran_ldo` | `tran_ldo` | source | `okay` |
| `frag@6/LDOEN6` | `regulator-fixed` | `kernel-6.12/drivers/regulator/fixed.c` | built-in | `okay` |
| `frag@63/tran_ldo@28` | `tran,tran_ldo` | `tran_ldo` | source | `okay` |
| `frag@64/gpioldo_iovdd` | `regulator-fixed` | `kernel-6.12/drivers/regulator/fixed.c` | built-in | `okay` |
| `frag@64/ldoid7en` | `regulator-fixed` | `kernel-6.12/drivers/regulator/fixed.c` | built-in | `okay` |
| `frag@64/vs2pmu` | `regulator-fixed` | `kernel-6.12/drivers/regulator/fixed.c` | built-in | `okay` |

### Power / PM / Clock / Debug

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/clk_ao` | `simple-bus` | — | node platform | `okay` |
| `/clkchk` | `mediatek,mt6895-clkchk` | `drivers/clk/mediatek/clkchk-mt6895.c` | built-in | `okay` |
| `/clkitg` | `simple-bus` | — | node platform | `okay` |
| `/clkitg/bring-up` | `mediatek,clk-bring-up` | `clk-bringup` | source | `okay` |
| `/clocks/clk13m` | `fixed-clock` | `kernel-6.12/drivers/clk/clk-fixed-rate.c` | built-in | `okay` |
| `/clocks/clk26m` | `fixed-clock` | `kernel-6.12/drivers/clk/clk-fixed-rate.c` | built-in | `okay` |
| `/clocks/clk32k` | `fixed-clock` | `kernel-6.12/drivers/clk/clk-fixed-rate.c` | built-in | `okay` |
| `/clocks/ulposc` | `fixed-clock` | `kernel-6.12/drivers/clk/clk-fixed-rate.c` | built-in | `okay` |
| `/cpu_power_throttling` | `mediatek,cpu-power-throttling` | `mtk_cpu_power_throttling` | source | `okay` |
| `/disable_unused/disable-unused-clk-afe` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-apmixedsys` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-apupll1_pll_ctrl` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-apupll_pll_ctrl` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-ccu` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-imp_iic_wrap_c` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-imp_iic_wrap_s` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-imp_iic_wrap_w` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-infracfg_ao` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-ipesys` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-mdpsys` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-mdpsys1` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-mminfra_config` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-mmsys0` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-mmsys1` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-npupll_pll_ctrl` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-pericfg_ao` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-topckgen` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-vdec_gcon_base` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-vdec_soc_gcon_base` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-vencsys` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/disable_unused/disable-unused-clk-vencsys_c1` | `mediatek,clk-disable-unused` | `clk_disable_unused` | source | `okay` |
| `/efuse@11f10000` | `mediatek,devinfo` | `nvmem_mtk_devinfo` | source | `okay` |
| `/gpu-power-throttling` | `mediatek,gpu-power-throttling` | `mtk_gpu_power_throttling` | source | `okay` |
| `/gpufreq` | `mediatek,gpufreq` | `mtk_gpufreq_mt6895` | source | `okay` |
| `/gpufreq_wrapper` | `mediatek,gpufreq_wrapper` | `mtk_gpufreq_wrapper` | source | `okay` |
| `/ktf-clkmgr-test` | `mediatek,ktf-clkmgr-test` | — | node platform | `okay` |
| `/mali@13000000` | `mediatek,mali\|arm,mali-valhall` | `mali_kbase_mt6895_a16w` | source | `okay` |
| `/mcupm@c540000` | `mediatek,mcupm` | `mcupm` | source | `okay` |
| `/md_power_throttling` | `mediatek,md-power-throttling` | `mtk_md_power_throttling` | source | `okay` |
| `/soc/mmdvfs-debug` | `mediatek,mmdvfs-debug` | `drivers/misc/mediatek/mmdvfs/mtk-mmdvfs-debug-v3.c` | built-in | `okay` |
| `/mtk_lpm/cpupm-sysram@0011b000` | `mediatek,cpupm-sysram` | — | node platform | `okay` |
| `/mtk_lpm/lpm_sysram@0011b500` | `mediatek,lpm-sysram` | — | node platform | `okay` |
| `/peak-power-budget@117780` | `mediatek,peak_power_budget` | `mtk_peak_power_budget` | source | `disable` |
| `/soc/scp-dvfs` | `mediatek,scp-dvfs` | `scp` | source | `okay` |
| `/soc/scp@1c700000` | `mediatek,scp` | `scp` | source | `okay` |
| `/soc/scp_clk_ctrl@1c721000` | `mediatek,scp_clk_ctrl\|syscon` | — | node platform | `okay` |
| `/soc/scp_gpio@10005000` | `mediatek,scp_gpio\|syscon` | — | node platform | `okay` |
| `/soc/mminfra-debug@0x1e827000` | `mediatek,mminfra-debug` | `drivers/misc/mediatek/mminfra/mtk-mminfra-debug.c` | built-in | `okay` |
| `/soc/ccci-scp` | `mediatek,ccci_md_scp` | `ccci_fsm_scp` | source | `okay` |
| `/soc/ccu_rproc1@1b180000` | `mediatek,ccu_rproc1` | `mtk_ccuv` | source | `okay` |
| `/soc/ccu_rproc@1b080000` | `mediatek,ccu_rproc` | `mtk_ccuv` | source | `okay` |
| `/soc/clock-buffer-ctrl` | `mediatek,mt6895-clkbuf` | `clkbuf` | source | `okay` |
| `/soc/cpuhvfs@00114400` | `mediatek,cpufreq-hybrid` | — | node platform | `okay` |
| `/soc/g3d_gpueb@13c40000` | `mediatek,g3d_gpueb` | — | node platform | `okay` |
| `/soc/g3d_gpueb@13c60200` | `mediatek,g3d_gpueb` | — | node platform | `okay` |
| `/soc/g3d_gpueb@13c60300` | `mediatek,g3d_gpueb` | — | node platform | `okay` |
| `/soc/g3d_gpueb@13c60400` | `mediatek,g3d_gpueb` | — | node platform | `okay` |
| `/soc/g3d_gpueb@13c60800` | `mediatek,g3d_gpueb` | — | node platform | `okay` |
| `/soc/g3d_gpueb@13c62000` | `mediatek,g3d_gpueb` | — | node platform | `okay` |
| `/soc/gpu_fdvfs@00112000` | `mediatek,gpu_fdvfs` | — | node platform | `okay` |
| `/soc/gpueb@13c00000` | `mediatek,gpueb` | `mtk_gpueb` | source | `okay` |
| `/soc/mminfra_debug_ctl@1e825000` | `mediatek,mminfra_debug_ctl` | — | node platform | `okay` |
| `/soc/performance-controller@0011bc00` | `mediatek,cpufreq-hw` | `mediatek-cpufreq-hw` | source | `okay` |
| `/soc/power-controller@1c001000` | `mediatek,mt6895-scpsys\|syscon` | — | node platform | `okay` |
| `/soc/scp_infra@10001000` | `mediatek,scpinfra` | `scp` | source | `okay` |
| `/soc/sleep_sram@1001e000` | `mediatek,sleep_sram` | — | node platform | `okay` |
| `/soc/sleep_sram@1001f000` | `mediatek,sleep_sram` | — | node platform | `okay` |
| `/soc/sleep_sram@10020000` | `mediatek,sleep_sram` | — | node platform | `okay` |
| `/soc/sleep_sram@10021000` | `mediatek,sleep_sram` | — | node platform | `okay` |
| `/soc/smi-sysram-comm@1e80b000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon` | — | node platform | `okay` |
| `/soc/smi-sysram-subcomm2@1e80c000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-sysram-subcomm3@1e80d000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-sysram-subcomm4@1e80e000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/sramrom@10214000` | `mediatek,sramrom` | — | node platform | `okay` |
| `/soc/srclken-rc@1c00d000` | `mediatek,srclken-rc` | — | node platform | `okay` |
| `/soc/syscon@13f91000` | `mediatek,mt6895-gpu_eb_rpc_bus\|syscon` | — | node platform | `okay` |
| `/soc/syscon@13fa0800` | `mediatek,mt6895-gpuebpll_pll_ctrl\|syscon` | — | node platform | `okay` |
| `/soc/syscon@13fa0c00` | `mediatek,mt6895-mfgscpll_pll_ctrl\|syscon` | — | node platform | `okay` |
| `/sspm@1C340000` | `mediatek,sspm` | `sspm_v3` | source | `okay` |
| `/ssram1@1C350000` | `mmio-sram_1` | — | node platform | `okay` |
| `/ssram1@1C350000/tiny_mbox@0` | `arm,scmi-shmem` | — | node platform | `okay` |
| `/ssram2@1C360000` | `mmio-sram_2` | — | node platform | `okay` |
| `/ssram2@1C360000/tiny_mbox@1` | `arm,scmi-shmem` | — | node platform | `okay` |
| `/syscon@50000000` | `mediatek,ktf-clkmgr-clk\|syscon` | — | node platform | `okay` |

### Modem / Jaringan seluler

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/soc/cmdq-test` | `mediatek,cmdq-test` | `drivers/misc/mediatek/cmdq/mailbox/cmdq-test.c` | built-in | `okay` |
| `/disable_unused` | `simple-bus` | — | node platform | `okay` |
| `/soc/hre_top_mdpsys@1f817000` | `mediatek,hre_top_mdpsys` | — | node platform | `okay` |
| `/soc/ktf-cmdq-test` | `mediatek,ktf-cmdq-test` | — | node platform | `okay` |
| `/soc/ktf-mmdvfs-test` | `mediatek,ktf-mmdvfs-test` | — | node platform | `okay` |
| `/md-cooler` | `mediatek,mt6298-md-cooler` | `md_cooling_all` | source | `okay` |
| `/soc/mdp-aal@1f007000` | `mediatek,mdp_aal0` | — | node platform | `okay` |
| `/soc/mdp-aal@1f008000` | `mediatek,mdp_aal1` | — | node platform | `okay` |
| `/soc/mdp-color@1f00d000` | `mediatek,mdp_color0` | — | node platform | `okay` |
| `/soc/mdp-color@1f00e000` | `mediatek,mdp_color1` | — | node platform | `okay` |
| `/soc/mdp-fg@1f011000` | `mediatek,mdp_fg0` | — | node platform | `okay` |
| `/soc/mdp-fg@1f012000` | `mediatek,mdp_fg1` | — | node platform | `okay` |
| `/soc/mdp-hdr@1f005000` | `mediatek,mdp_hdr0` | — | node platform | `okay` |
| `/soc/mdp-hdr@1f006000` | `mediatek,mdp_hdr1` | — | node platform | `okay` |
| `/soc/mdp-mutex@1f001000` | `mediatek,mdp_mutex0` | — | node platform | `okay` |
| `/soc/mdp-rdma@1f003000` | `mediatek,mdp_rdma0` | — | node platform | `okay` |
| `/soc/mdp-rdma@1f004000` | `mediatek,mdp_rdma1` | — | node platform | `okay` |
| `/soc/mdp-rsz@1f009000` | `mediatek,mdp_rsz0` | — | node platform | `okay` |
| `/soc/mdp-rsz@1f00a000` | `mediatek,mdp_rsz1` | — | node platform | `okay` |
| `/soc/mdp-tdshp@1f00b000` | `mediatek,mdp_tdshp0` | — | node platform | `okay` |
| `/soc/mdp-tdshp@1f00c000` | `mediatek,mdp_tdshp1` | — | node platform | `okay` |
| `/soc/mdp-wrot@1f00f000` | `mediatek,mdp_wrot0` | — | node platform | `okay` |
| `/soc/mdp-wrot@1f010000` | `mediatek,mdp_wrot1` | — | node platform | `okay` |
| `/soc/mdp@1f000000` | `mediatek,mdp` | `drivers/misc/mediatek/mdp/mdp_driver.c` | built-in | `okay` |
| `/mdpm` | `mediatek,mt6895-mdpm` | `mtk_mdpm` | source | `okay` |
| `/soc/mdpsys-config@1f000000` | `mediatek,mdpsys_config` | `drivers/misc/mediatek/mdp/mdp_ioctl_ex.c` | built-in | `okay` |
| `/soc/mmdvfs` | `mediatek,mmdvfs` | `mtk-mmdvfs` | source | `okay` |
| `/odm` | `simple-bus` | — | node platform | `okay` |
| `/reserved-memory/ccci-dpmaif-cache-memory` | `mediatek,dpmaif-resv-cache-mem` | — | node platform | `okay` |
| `/reserved-memory/ccci-dpmaif-nocache-memory` | `mediatek,dpmaif-resv-nocache-mem` | — | node platform | `okay` |
| `/soc` | `simple-bus` | — | node platform | `okay` |
| `/soc/ap_ccif0@10209000` | `mediatek,ap_ccif0` | — | node platform | `okay` |
| `/soc/ap_ccif1@1020b000` | `mediatek,ap_ccif1` | — | node platform | `okay` |
| `/soc/ap_ccif2@1023c000` | `mediatek,ap_ccif2` | — | node platform | `okay` |
| `/soc/ap_ccif3@1023e000` | `mediatek,ap_ccif3` | — | node platform | `okay` |
| `/soc/ap_ccif4@1024c000` | `mediatek,ap_ccif4` | — | node platform | `okay` |
| `/soc/ap_ccif5@1025c000` | `mediatek,ap_ccif5` | — | node platform | `okay` |
| `/soc/apusys_rv/apu_mdw_rpmsg` | `mediatek,apu-mdw-rpmsg-v2` | `drivers/misc/mediatek/apusys/midware/2.0/mdw_drv.c` | built-in | `okay` |
| `/soc/apusys_rv/mdla_rx_rpmsg` | `mediatek,mdla-rx-rpmsg` | `drivers/misc/mediatek/apusys/mdla/utilities/mdla_ipi.c` | built-in | `okay` |
| `/soc/apusys_rv/mdla_tx_rpmsg` | `mediatek,mdla-tx-rpmsg` | `drivers/misc/mediatek/apusys/mdla/utilities/mdla_ipi.c` | built-in | `okay` |
| `/soc/ccifdriver@10209000` | `mediatek,ccci_ccif` | `ccci_ccif` | source | `okay` |
| `/soc/dbg_mdsys1@0d100000` | `mediatek,dbg_mdsys1` | — | node platform | `okay` |
| `/soc/devapc_ao_md@10019000` | `mediatek,devapc_ao_md` | — | node platform | `okay` |
| `/soc/dpmaif@10014000` | `mediatek,dpmaif` | `ccci_dpmaif` | source | `okay` |
| `/soc/infra_dpmaif@1022c000` | `mediatek,infra_dpmaif` | — | node platform | `okay` |
| `/soc/infra_dpmaif@1022d000` | `mediatek,infra_dpmaif` | — | node platform | `okay` |
| `/soc/infra_dpmaif@1022e000` | `mediatek,infra_dpmaif` | — | node platform | `okay` |
| `/soc/infra_dpmaif@1022f000` | `mediatek,infra_dpmaif` | — | node platform | `okay` |
| `/soc/infra_md@1021d000` | `mediatek,infra_md` | — | node platform | `okay` |
| `/soc/md2md_md1_ccif0@10211000` | `mediatek,md2md_md1_ccif0` | — | node platform | `okay` |
| `/soc/md2md_md2_ccif0@10213000` | `mediatek,md2md_md2_ccif0` | — | node platform | `okay` |
| `/soc/md_ccif0@1020a000` | `mediatek,md_ccif0` | — | node platform | `okay` |
| `/soc/md_ccif1@1020c000` | `mediatek,md_ccif1` | — | node platform | `okay` |
| `/soc/md_ccif2@1023d000` | `mediatek,md_ccif2` | — | node platform | `okay` |
| `/soc/md_ccif3@1023f000` | `mediatek,md_ccif3` | — | node platform | `okay` |
| `/soc/md_ccif4@1024d000` | `mediatek,md_ccif4` | — | node platform | `okay` |
| `/soc/md_ccif5@1025d000` | `mediatek,md_ccif5` | — | node platform | `okay` |
| `/soc/mdcldmain@1021c000` | `mediatek,mdcldmain` | — | node platform | `okay` |
| `/soc/mddriver` | `mediatek,mddriver` | `drivers/misc/mediatek/eccci/fsm/md_sys1_platform.c` | built-in | `okay` |
| `/soc/mdla` | `mediatek, mdla-rv` | `apusys` | source | `okay` |
| `/soc/mdp_rsi0@1e815000` | `mediatek,mdp_rsi0` | — | node platform | `okay` |
| `/soc/mdp_rsi1@1e816000` | `mediatek,mdp_rsi1` | — | node platform | `okay` |
| `/soc/modem_temp_share@10018000` | `mediatek,modem_temp_share` | — | node platform | `okay` |
| `/soc/opp-table-mdp0` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/soc/opp-table-mdp1` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/soc/radio_md_cfg` | `mediatek,radio_md_cfg` | — | node platform | `okay` |
| `/soc/sleep_reg_md@1000f000` | `mediatek,sleep_reg_md` | — | node platform | `okay` |
| `/soc/smi-mdp-comm@1e80f000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon` | — | node platform | `okay` |
| `/soc/smi-mdp-subcomm4@1e817000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-mdp-subcomm5@1e818000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi_mdp_m0_rsi_regs@1e815000` | `mediatek,smi-rsi` | — | node platform | `okay` |
| `/soc/smi_mdp_m1_rsi_regs@1e816000` | `mediatek,smi-rsi` | — | node platform | `okay` |
| `/soc/syscon@10001000` | `mediatek,mt6895-infracfg_ao\|syscon\|simple-mfd` | — | node platform | `okay` |
| `/soc/watchdog@1c007000` | `mediatek,mt6895-wdt\|mediatek,mt6589-wdt\|syscon\|simple-mfd` | — | node platform | `okay` |
| `/soc/syscon@1f000000` | `mediatek,mt6895-mdpsys\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1f800000` | `mediatek,mt6895-mdpsys1\|syscon` | — | node platform | `okay` |
| `/vmmdbg` | `mediatek,vmm_dbg` | — | node platform | `okay` |
| `frag@73` | `mediatek,md1_sim1_hot_plug_eint-eint` | — | tidak ada | `okay` |

### Lain-lain

| Node | compatible | Driver | Asal | Status |
|---|---|---|---|---|
| `/` | `mediatek,MT6895` | — | node platform | `okay` |
| `/soc/aie@15310000` | `mediatek,mt8195-aie\|mediatek,aie-hw3.0` | `mtk_aie_71` | source | `okay` |
| `/apu_top_3` | `mt6895,apu_top_3` | `drivers/misc/mediatek/apusys/power/3.0/aputop_drv.c` | built-in | `okay` |
| `/bp_thl` | `mediatek,mtk-bp-thl` | `mtk_bp_thl` | source | `okay` |
| `/bt@18000000` | `mediatek,bt` | — | node platform | `okay` |
| `/btif@1100c000` | `mediatek,btif` | `btif_drv` | source | `okay` |
| `/cm_mgr@0c530000` | `mediatek,mt6895-cm_mgr` | `mtk_cm_mgr_mt6895` | source | `okay` |
| `/cpus/cpu@000` | `arm,cortex-a55` | — | node platform | `okay` |
| `/cpus/cpu@001` | `arm,cortex-a55` | — | node platform | `okay` |
| `/cpus/cpu@002` | `arm,cortex-a55` | — | node platform | `okay` |
| `/cpus/cpu@003` | `arm,cortex-a55` | — | node platform | `okay` |
| `/cpus/cpu@100` | `arm,cortex-a78` | — | node platform | `okay` |
| `/cpus/cpu@101` | `arm,cortex-a78` | — | node platform | `okay` |
| `/cpus/cpu@102` | `arm,cortex-a78` | — | node platform | `okay` |
| `/cpus/cpu@200` | `arm,cortex-a78` | — | node platform | `okay` |
| `/cpus/idle-states/clusteroff_b` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/cpus/idle-states/clusteroff_l` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/cpus/idle-states/cpuoff_b` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/cpus/idle-states/cpuoff_l` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/cpus/idle-states/mcusysoff` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/cpus/idle-states/s2idle` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/cpus/idle-states/system_bus` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/cpus/idle-states/system_mem` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/cpus/idle-states/system_pll` | `arm,idle-state` | `kernel-6.12/drivers/cpuidle/cpuidle-arm.c` | built-in | `okay` |
| `/soc/dp-tx@14800000` | `mediatek,mt6895-dp_tx\|mediatek,dp_tx` | `drivers/gpu/drm/mediatek/mediatek_v2/mtk_dp.c` | built-in | `okay` |
| `/dsu-pmu-0` | `arm,dsu-pmu` | `arm_dsu_pmu` | source | `okay` |
| `/soc/dvp@15300800` | `mediatek,dvp` | `mtkcam/mtk-dpe/isp_8/camera_dpe.c` | built-in | `okay` |
| `/soc/dvs@15300000` | `mediatek,dvs` | `mtkcam/mtk-dpe/isp_8/camera_dpe.c` | built-in | `okay` |
| `/firmware/scmi` | `arm,scmi` | `kernel-6.12/drivers/firmware/arm_scmi/transports/mailbox.c` | built-in | `okay` |
| `/fm@18000000` | `mediatek,fm` | — | node platform | `okay` |
| `/soc/gce-mbox-m-sec@1e990000` | `mediatek,mailbox-gce-sec` | `cmdq-sec-drv` | source | `okay` |
| `/soc/gce-mbox-sec@1e980000` | `mediatek,mailbox-gce-sec` | `cmdq-sec-drv` | source | `okay` |
| `/soc/gce@1e980000` | `mediatek,mt6895-gce` | `mtk-cmdq-drv-ext` | source | `okay` |
| `/soc/gce@1e990000` | `mediatek,mt6895-gce` | `mtk-cmdq-drv-ext` | source | `okay` |
| `/ged` | `mediatek,ged` | `%s u0=%u u1=%u u2=%u u3=%u u4=%u u5=%u u6=%u u7=%u t0=%u t1=%u t2=%u t3=%u t4=%u t5=%u t6=%u t7=%u` | source | `okay` |
| `/soc/hcp@0` | `mediatek,hcp71` | `mtk_hcp_isp71` | source | `okay` |
| `/hypervisor` | `mediatek,geniezone-hyp\|mediatek,geniezone` | `kernel-6.12/drivers/virt/geniezone/gzvm_main.c` | built-in | `disabled` |
| `/interrupt-controller` | `arm,gic-v3` | — | node platform | `okay` |
| `/soc/ipesys_me@15320000` | `mediatek,ipesys-me` | `mtk_ipesys_me` | source | `okay` |
| `/ispdvfs` | `mediatek,ispdvfs` | `mtk-vmm-isp71-regulator` | source | `okay` |
| `/soc/jpgdec0@17040000` | `mediatek,jpgdec` | `jpeg-driver` | source | `okay` |
| `/soc/jpgenc@17030000` | `mediatek,mtk-jpgenc` | `mtk_jpeg` | source | `okay` |
| `/soc/jpgenc@17830000` | `mediatek,mtk-jpgenc_c1` | `mtk_jpeg` | source | `okay` |
| `/lastbus` | `mediatek,lastbus` | `last_bus` | source | `okay` |
| `/lvts@10315000` | `mediatek,mt6895-lvts` | `soc_temp_lvts` | source | `okay` |
| `/soc/mbist@17060000` | `mediatek,mbist` | — | node platform | `okay` |
| `/soc/mbist@17860000` | `mediatek,mbist` | — | node platform | `okay` |
| `/memory-ssmr-features` | `mediatek,memory-ssmr-features` | — | node platform | `okay` |
| `/met/met-emi` | `mediatek,met_emi` | — | node platform | `okay` |
| `/met/met-res-ram` | `mediatek,met_res_ram` | — | node platform | `okay` |
| `/soc/mml-aal0@1f807000` | `mediatek,mt6895-mml_aal0` | `mtk_mml` | source | `okay` |
| `/soc/mml-aal1@1f808000` | `mediatek,mt6895-mml_aal1` | `mtk_mml` | source | `okay` |
| `/soc/mml-ait` | `mediatek,mml-ait` | — | node platform | `okay` |
| `/soc/mml-color0@1f80d000` | `mediatek,mt6895-mml_color\|mediatek,mml-tuning-mml_color` | `mtk_mml` | source | `okay` |
| `/soc/mml-color1@1f80e000` | `mediatek,mt6895-mml_color\|mediatek,mml-tuning-mml_color` | `mtk_mml` | source | `okay` |
| `/soc/mml-hdr0@1f805000` | `mediatek,mt6895-mml_hdr` | `mtk_mml` | source | `okay` |
| `/soc/mml-hdr1@1f806000` | `mediatek,mt6895-mml_hdr` | `mtk_mml` | source | `okay` |
| `/soc/mml-mutex0@1f801000` | `mediatek,mt6895-mml_mutex` | `mtk_mml` | source | `okay` |
| `/soc/mml-rdma0@1f803000` | `mediatek,mt6895-mml_rdma0` | `mtk_mml` | source | `okay` |
| `/soc/mml-rdma1@1f804000` | `mediatek,mt6895-mml_rdma1` | `mtk_mml` | source | `okay` |
| `/soc/mml-rsz0@1f809000` | `mediatek,mt6895-mml_rsz0` | `mtk_mml` | source | `okay` |
| `/soc/mml-rsz1@1f80a000` | `mediatek,mt6895-mml_rsz1` | `mtk_mml` | source | `okay` |
| `/soc/mml-rsz2@1f813000` | `mediatek,mt6895-mml_rsz2` | `mtk_mml` | source | `okay` |
| `/soc/mml-rsz3@1f814000` | `mediatek,mt6895-mml_rsz3` | `mtk_mml` | source | `okay` |
| `/soc/mml-tdshp0@1f80b000` | `mediatek,mt6895-mml_tdshp\|mediatek,mml-tuning-mml_tdshp` | `mtk_mml` | source | `okay` |
| `/soc/mml-tdshp1@1f80c000` | `mediatek,mt6895-mml_tdshp\|mediatek,mml-tuning-mml_tdshp` | `mtk_mml` | source | `okay` |
| `/soc/mml-test` | `mediatek,mml-test` | `drivers/gpu/drm/mediatek/mml/mtk-mml-test.c` | built-in | `okay` |
| `/soc/mml-wrot0@1f80f000` | `mediatek,mt6895-mml_wrot` | `mtk_mml` | source | `okay` |
| `/soc/mml-wrot1@1f810000` | `mediatek,mt6895-mml_wrot` | `mtk_mml` | source | `okay` |
| `/soc/mml-wrot2@1f815000` | `mediatek,mt6895-mml_wrot` | `mtk_mml` | source | `okay` |
| `/soc/mml-wrot3@1f816000` | `mediatek,mt6895-mml_wrot` | `mtk_mml` | source | `okay` |
| `/soc/mmlsys-config@1f800000` | `mediatek,mt6895-mml` | `mtk_mml` | source | `okay` |
| `/mobicore` | `trustonic,mobicore` | — | node platform | `okay` |
| `/soc/mrdump_ext_rst` | `mediatek, mrdump_ext_rst-eint` | — | node platform | `okay` |
| `/mt-soc-offload-common` | `mediatek,mt-soc-offload-common` | `mtk_soc_offload_common` | source | `okay` |
| `/mtk-ctd` | `mediatek,mtk_ctd` | `drivers/power/supply/mtk_chg_type_det.c` | built-in | `okay` |
| `/mtk_composite_v4l2_1` | `mediatek,mtk_composite_v4l2_1` | `mtk_composite` | source | `okay` |
| `/mtk_composite_v4l2_2` | `mediatek,mtk_composite_v4l2_2` | `camera_af_media` | source | `okay` |
| `/mtk_lpm` | `mediatek,mtk-lpm` | `mtk_lpm_dbg_common_v1_legacy` | source | `okay` |
| `/mtk_lpm/mcusys-ctrl@0c53a000` | `mediatek,mcusys-ctrl` | — | node platform | `okay` |
| `/nebula` | `android,nebula-smc-v1` | `gz_trusty_mod` | source | `okay` |
| `/nebula-log` | `android,nebula-log-v1` | — | node platform | `disabled` |
| `/nebula/nebula-irq` | `android,nebula-irq-v1` | `gz_irq_mod` | source | `okay` |
| `/nebula/nebula-virtio` | `android,nebula-virtio-v1` | `gz_virtio_mod` | source | `okay` |
| `/opp-table-ccu` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/opp-table-img` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/opp-table-ipe` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/opp-table0` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/pbm` | `mediatek,pbm` | `mtk_pbm` | source | `okay` |
| `/pdchk` | `mediatek,mt6895-pdchk` | `drivers/clk/mediatek/mtk-pd-chk-mt6895.c` | built-in | `okay` |
| `/pmu` | `arm,armv8-pmuv3` | `kernel-6.12/drivers/perf/arm_pmuv3.c` | built-in | `okay` |
| `/protected-memory-allocator` | `arm,protected-memory-allocator` | `mali_prot_alloc_mt6895_a16w` | source | `okay` |
| `/psci` | `arm,psci-1.0` | `kernel-6.12/drivers/firmware/psci/psci.c` | built-in | `okay` |
| `/qos@0011bb00` | `mediatek,mt6893-qos` | `mtk_qos` | source | `okay` |
| `/soc/remoteproc_ccd@1a030000` | `mediatek,ccd` | `mtk_ccd_remoteproc` | source | `okay` |
| `/reserved-memory/reserve-memory-vcp_share` | `mediatek,reserve-memory-vcp_share` | — | node platform | `okay` |
| `/reserved-memory/ssheap-reserved-cma_memory` | `shared-dma-pool` | `kernel-6.12/drivers/of/of_reserved_mem.c` | built-in | `okay` |
| `/reserved-memory/ssmr-reserved-cma_memory` | `shared-dma-pool` | `kernel-6.12/drivers/of/of_reserved_mem.c` | built-in | `okay` |
| `/sleep@1C001000` | `mediatek,sleep` | `drivers/misc/mediatek/spm/plat_k68/mtk_spm.c` | built-in | `okay` |
| `/soc/smi-larb2@1f002000` | `mediatek,smi_larb2\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb3@1f802000` | `mediatek,smi_larb3\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-test` | `mediatek,smi-testcase` | — | node platform | `okay` |
| `/soc/aes_top0@10016000` | `mediatek,aes_top0` | — | node platform | `okay` |
| `/soc/apcldmain@1021f000` | `mediatek,apcldmain` | — | node platform | `okay` |
| `/soc/apcldmain_ao@10014000` | `mediatek,apcldmain_ao` | — | node platform | `okay` |
| `/soc/apcldmamisc@1021b800` | `mediatek,apcldmamisc` | — | node platform | `okay` |
| `/soc/apcldmamisc@1021bc00` | `mediatek,apcldmamisc` | — | node platform | `okay` |
| `/soc/apcldmamisc_ao@10014800` | `mediatek,apcldmamisc_ao` | — | node platform | `okay` |
| `/soc/apcldmamisc_ao@10014c00` | `mediatek,apcldmamisc_ao` | — | node platform | `okay` |
| `/soc/apcldmaout@1021b400` | `mediatek,apcldmaout` | — | node platform | `okay` |
| `/soc/apcldmaout_ao@10014400` | `mediatek,apcldmaout_ao` | — | node platform | `okay` |
| `/soc/apdma@10220000` | `mediatek,apdma` | — | node platform | `okay` |
| `/soc/apirq@11e50000` | `mediatek,mt6983-eint` | — | node platform | `okay` |
| `/soc/apusys_hw_logger` | `mediatek,apusys_hw_logger` | `drivers/misc/mediatek/apusys/hw_logger/hw_logger.c` | built-in | `okay` |
| `/soc/apusys_reviser@1903c000` | `mediatek, rv-reviser` | `apusys` | source | `okay` |
| `/soc/apusys_rv` | `mediatek,mt6895-apusys_rv` | `drivers/misc/mediatek/apusys/apusys_rv/apu_rproc.c` | built-in | `okay` |
| `/soc/apusys_rv/apu_ctrl` | `mediatek,apu-ctrl-rpmsg` | — | node platform | `okay` |
| `/soc/apusys_rv/apu_edma` | `mediatek,apu-edma-rpmsg` | `drivers/misc/mediatek/apusys/edma/edma_rv.c` | built-in | `okay` |
| `/soc/apusys_rv/apu_mnoc` | `mediatek,apu-mnoc-rpmsg` | `drivers/misc/mediatek/apusys/mnoc/1.5/common/mnoc_rv.c` | built-in | `okay` |
| `/soc/apusys_rv/apu_reviser` | `mediatek,apu-reviser-rpmsg` | `drivers/misc/mediatek/apusys/apu_mem/reviser/2.0/common/reviser_drv.c` | built-in | `okay` |
| `/soc/apusys_rv/apu_top_rpmsg` | `mediatek,aputop-rpmsg` | `drivers/misc/mediatek/apusys/power/3.0/aputop_rpmsg.c` | built-in | `okay` |
| `/soc/apusys_rv/mvpu_rx_rpmsg` | `mediatek,mvpu-rx-rpmsg` | `drivers/misc/mediatek/apusys/mvpu/platform/v2/2.0/mvpu20_ipi.c` | built-in | `okay` |
| `/soc/apusys_rv/mvpu_tx_rpmsg` | `mediatek,mvpu-tx-rpmsg` | `drivers/misc/mediatek/apusys/mvpu/platform/v2/2.0/mvpu20_ipi.c` | built-in | `okay` |
| `/soc/bpi_bsi_slv0@1021e000` | `mediatek,bpi_bsi_slv0` | — | node platform | `okay` |
| `/soc/bpi_bsi_slv1@1021f000` | `mediatek,bpi_bsi_slv1` | — | node platform | `okay` |
| `/soc/bpi_bsi_slv2@10225000` | `mediatek,bpi_bsi_slv2` | — | node platform | `okay` |
| `/soc/bus_dbg@10208000` | `mediatek,bus_dbg` | — | node platform | `okay` |
| `/soc/bus_parity` | `mediatek,bus-parity` | `drivers/misc/mediatek/sda/bus-parity.c` | built-in | `okay` |
| `/soc/bus_tracer@0d040000` | `mediatek,bus_tracer-v1` | `drivers/misc/mediatek/sda/bus-parity.c` | built-in | `okay` |
| `/soc/cache-parity` | `mediatek,mt6873-cache-parity` | `cache-parity` | source | `okay` |
| `/soc/cq_dma@10212000` | `mediatek,cqdma` | `mtk_cqdma` | source | `okay` |
| `/soc/dbg_cti@0d020000` | `mediatek,dbg_cti` | — | node platform | `okay` |
| `/soc/dbg_dem@0d0a0000` | `mediatek,dbg_dem` | — | node platform | `okay` |
| `/soc/dbg_etr@0d030000` | `mediatek,dbg_etr` | — | node platform | `okay` |
| `/soc/dbg_tracker2@10218000` | `mediatek,dbg_tracker2` | — | node platform | `okay` |
| `/soc/dcm@10001000` | `mediatek,mt6895-dcm` | — | node platform | `okay` |
| `/soc/devapc@10207000` | `mediatek,mt6895-devapc` | `device-apc-mt6895` | source | `okay` |
| `/soc/devapc_ao_infra_peri@1000e000` | `mediatek,devapc_ao_infra_peri` | — | node platform | `okay` |
| `/soc/devapc_ao_infra_peri@10022000` | `mediatek,devapc_ao_infra_peri` | — | node platform | `okay` |
| `/soc/devapc_ao_infra_peri@10023000` | `mediatek,devapc_ao_infra_peri` | — | node platform | `okay` |
| `/soc/devapc_ao_infra_peri@10024000` | `mediatek,devapc_ao_infra_peri` | — | node platform | `okay` |
| `/soc/devapc_ao_infra_peri@10025000` | `mediatek,devapc_ao_infra_peri` | — | node platform | `okay` |
| `/soc/devapc_ao_mm@1001c000` | `mediatek,devapc_ao_mm` | — | node platform | `okay` |
| `/soc/devapc_mpu_ao@10015000` | `mediatek,devapc_mpu_ao` | — | node platform | `okay` |
| `/soc/dfd-mcu@c530000` | `mediatek,dfd_mcu` | — | node platform | `okay` |
| `/soc/dfd@0c600000` | `mediatek,dfd` | — | node platform | `okay` |
| `/soc/dfd@13d00000` | `mediatek,dfd` | — | node platform | `okay` |
| `/soc/dfd@13e00000` | `mediatek,dfd` | — | node platform | `okay` |
| `/soc/dma-controller@11300800` | `mediatek,mt6779-uart-dma` | `mtk_uart_apdma` | source | `okay` |
| `/soc/dramc@10230000` | `mediatek,mt6895-dramc\|mediatek,common-dramc` | `mtk_dramc` | source | `okay` |
| `/soc/dramc_ch0_rsv@10236000` | `mediatek,dramc_ch0_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch0_rsv@10238000` | `mediatek,dramc_ch0_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch0_rsv@1023a000` | `mediatek,dramc_ch0_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch0_top0@10230000` | `mediatek,dramc_ch0_top0` | — | node platform | `okay` |
| `/soc/dramc_ch0_top1@10232000` | `mediatek,dramc_ch0_top1` | — | node platform | `okay` |
| `/soc/dramc_ch0_top2@10234000` | `mediatek,dramc_ch0_top2` | — | node platform | `okay` |
| `/soc/dramc_ch0_top3@10235000` | `mediatek,dramc_ch0_top3` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10246000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10248000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@1024a000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10256000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10258000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@1025a000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10266000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10268000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@1026a000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10900000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10940000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10a00000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10a40000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10b00000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10b40000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10c00000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_rsv@10c40000` | `mediatek,dramc_ch1_rsv` | — | node platform | `okay` |
| `/soc/dramc_ch1_top0@10240000` | `mediatek,dramc_ch1_top0` | — | node platform | `okay` |
| `/soc/dramc_ch1_top0@10250000` | `mediatek,dramc_ch1_top0` | — | node platform | `okay` |
| `/soc/dramc_ch1_top0@10260000` | `mediatek,dramc_ch1_top0` | — | node platform | `okay` |
| `/soc/dramc_ch1_top1@10242000` | `mediatek,dramc_ch1_top1` | — | node platform | `okay` |
| `/soc/dramc_ch1_top1@10252000` | `mediatek,dramc_ch1_top1` | — | node platform | `okay` |
| `/soc/dramc_ch1_top1@10262000` | `mediatek,dramc_ch1_top1` | — | node platform | `okay` |
| `/soc/dramc_ch1_top2@10244000` | `mediatek,dramc_ch1_top2` | — | node platform | `okay` |
| `/soc/dramc_ch1_top2@10254000` | `mediatek,dramc_ch1_top2` | — | node platform | `okay` |
| `/soc/dramc_ch1_top2@10264000` | `mediatek,dramc_ch1_top2` | — | node platform | `okay` |
| `/soc/dramc_ch1_top3@10245000` | `mediatek,dramc_ch1_top3` | — | node platform | `okay` |
| `/soc/dramc_ch1_top3@10255000` | `mediatek,dramc_ch1_top3` | — | node platform | `okay` |
| `/soc/dramc_ch1_top3@10265000` | `mediatek,dramc_ch1_top3` | — | node platform | `okay` |
| `/soc/dvfsrc@1c00f000` | `mediatek,mt6895-dvfsrc` | `mtk_dvfsrc_regulator`, `mtk_emi` | source | `okay` |
| `/soc/dvfsrc@1c00f000/dvfsrc-helper` | `mediatek,dvfsrc-helper` | `mtk-dvfsrc-helper` | source | `okay` |
| `/soc/dvfsrc@1c00f000/dvfsrc-met` | `mediatek,dvfsrc-met` | `drivers/misc/mediatek/dvfsrc/dvfsrc-met.c` | built-in | `okay` |
| `/soc/dxcc_sec@10210000` | `mediatek,dxcc_sec` | — | node platform | `okay` |
| `/soc/eas-info` | `mediatek,eas-info` | — | node platform | `okay` |
| `/soc/emi-fake-eng@1026c000` | `mediatek,emi-fake-engine` | `drivers/memory/mediatek/mtk-emi-fake-eng.c` | built-in | `okay` |
| `/soc/emicen@10219000` | `mediatek,mt6877-emicen\|mediatek,common-emicen` | `drivers/memory/mediatek/emicen.c` | built-in | `okay` |
| `/soc/emichn@10235000` | `mediatek,mt6877-emichn\|mediatek,common-emichn` | — | node platform | `okay` |
| `/soc/emiisu` | `mediatek,mt6983-emiisu\|mediatek,common-emiisu` | `drivers/memory/mediatek/emiisu.c` | built-in | `okay` |
| `/soc/emimpu@10226000` | `mediatek,mt6983-emimpu` | `emi_mpu_v2` | source | `okay` |
| `/soc/emislb@10342000` | `mediatek,common-emislb` | `emi_slb` | source | `okay` |
| `/soc/fhctl@1000ce00` | `mediatek,mt6895-fhctl` | `drivers/clk/mediatek/clk-fhctl.c` | built-in | `okay` |
| `/soc/g3d_brisket@13bfee00` | `mediatek,g3d_brisket` | — | node platform | `okay` |
| `/soc/g3d_config@13f90000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fa0000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fa0400` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fa0800` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fa0c00` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fb6000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fb7000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fb9c00` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fbb000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fbd000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fbf000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fca000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fcb000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fcc000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fcd000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fce000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fcf000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fd9000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fda000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fdd000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fde000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_config@13fdf000` | `mediatek,g3d_config` | — | node platform | `okay` |
| `/soc/g3d_dvfs@13fbc000` | `mediatek,g3d_dvfs` | — | node platform | `okay` |
| `/soc/g3d_mpu@13bff000` | `mediatek,g3d_mpu` | — | node platform | `okay` |
| `/soc/gic500@0c000000` | `mediatek,gic500` | — | node platform | `okay` |
| `/soc/gic_cpu@0c400000` | `mediatek,gic_cpu` | — | node platform | `okay` |
| `/soc/gpio` | `mediatek,gpio_usage_mapping` | — | node platform | `okay` |
| `/soc/gpio@10005000` | `mediatek,gpio` | — | node platform | `okay` |
| `/soc/i2c@11280000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11280000/rt6160@75` | `richtek,rt6160` | `rt6160_regulator` | source | `okay` |
| `/soc/i2c@11280000/rt6160@75/dbg` | `richtek,rt6160-dbg` | `drivers/misc/mediatek/subpmic/subpmic-dbg.c` | built-in | `okay` |
| `/soc/i2c@11281000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11281000/gate_ic@11` | `mediatek,gate-ic-i2c` | `rt4831a_drv` | source | `okay` |
| `/soc/i2c@11281000/ps5170@28` | `parade,ps5170` | `ps5170` | source | `disabled` |
| `/soc/i2c@11d00000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11d01000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11d02000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11d03000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11d04000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11d05000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11d06000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/i2c@11f40000` | `mediatek,mt6983-i2c` | `i2c_mt65xx` | source | `okay` |
| `/soc/infra_bcrm@10215000` | `mediatek,infra_bcrm` | — | node platform | `okay` |
| `/soc/infra_device_mpu@1021a000` | `mediatek,infra_device_mpu` | — | node platform | `okay` |
| `/soc/infra_device_mpu@1021b000` | `mediatek,infra_device_mpu` | — | node platform | `okay` |
| `/soc/infra_device_mpu@1021d000` | `mediatek,infra_device_mpu` | — | node platform | `okay` |
| `/soc/infra_device_mpu@1021e000` | `mediatek,infra_device_mpu` | — | node platform | `okay` |
| `/soc/infra_device_mpu@10225000` | `mediatek,infra_device_mpu` | — | node platform | `okay` |
| `/soc/infra_mbist@1020d000` | `mediatek,infra_mbist` | — | node platform | `okay` |
| `/soc/infracfg@1020e000` | `mediatek,infracfg` | — | node platform | `okay` |
| `/soc/infracfg_ao@10001000` | `mediatek,infracfg_ao` | `scp` | source | `okay` |
| `/soc/infracfg_ao_mem@10002000` | `mediatek,infracfg_ao_mem` | — | node platform | `okay` |
| `/soc/infracfg_ao_mem@10270000` | `mediatek,infracfg_ao_mem` | — | node platform | `okay` |
| `/soc/infracfg_mem@1021c000` | `mediatek,infracfg_mem` | — | node platform | `okay` |
| `/soc/iocfg_bl@11d10000` | `mediatek,iocfg_bl` | — | node platform | `okay` |
| `/soc/iocfg_bm@11d30000` | `mediatek,iocfg_bm` | — | node platform | `okay` |
| `/soc/iocfg_br@11d40000` | `mediatek,iocfg_br` | — | node platform | `okay` |
| `/soc/iocfg_brr@11d50000` | `mediatek,iocfg_brr` | — | node platform | `okay` |
| `/soc/iocfg_lb@11d60000` | `mediatek,iocfg_lb` | — | node platform | `okay` |
| `/soc/iocfg_lm@11e10000` | `mediatek,iocfg_lm` | — | node platform | `okay` |
| `/soc/iocfg_lt@11f30000` | `mediatek,iocfg_lt` | — | node platform | `okay` |
| `/soc/iocfg_rm@11c20000` | `mediatek,iocfg_rm` | — | node platform | `okay` |
| `/soc/iocfg_rmm@11c40000` | `mediatek,iocfg_rmm` | — | node platform | `okay` |
| `/soc/iocfg_rt@11c30000` | `mediatek,iocfg_rt` | — | node platform | `okay` |
| `/soc/iocfg_rtt@11ea0000` | `mediatek,iocfg_rtt` | — | node platform | `okay` |
| `/soc/iocfg_tl@11f20000` | `mediatek,iocfg_tl` | — | node platform | `okay` |
| `/soc/iocfg_tr@11eb0000` | `mediatek,iocfg_tr` | — | node platform | `okay` |
| `/soc/kp@1c00e000` | `mediatek,kp` | `mtk-kpd` | source | `okay` |
| `/soc/lkg@00114400` | `mediatek,mtk-lkg` | `drivers/misc/mediatek/sched/mtk_energy_model/v1/static_power.c` | built-in | `okay` |
| `/soc/masp@1c009000` | `mediatek,masp` | `sec` | source | `okay` |
| `/soc/mbist_ao@10013000` | `mediatek,mbist_ao` | — | node platform | `okay` |
| `/soc/mcucfg@10200000` | `mediatek,mcucfg` | — | node platform | `okay` |
| `/soc/mcucfg@10201000` | `mediatek,mcucfg` | — | node platform | `okay` |
| `/soc/mcucfg@10202000` | `mediatek,mcucfg` | — | node platform | `okay` |
| `/soc/mcucfg@10203000` | `mediatek,mcucfg` | — | node platform | `okay` |
| `/soc/miu_kp@10350000` | `mediatek,common-miukp` | — | node platform | `okay` |
| `/soc/miu_mpu@10352000` | `mediatek,common-miumpu` | — | node platform | `okay` |
| `/soc/mm_m0_rsi@1e807000` | `mediatek,mm_m0_rsi` | — | node platform | `okay` |
| `/soc/mm_m1_rsi@1e808000` | `mediatek,mm_m1_rsi` | — | node platform | `okay` |
| `/soc/mm_vpu_m0_sub_common@1025e000` | `mediatek,mm_vpu_m0_sub_common` | — | node platform | `okay` |
| `/soc/mm_vpu_m0_sub_common@10309000` | `mediatek,mm_vpu_m0_sub_common` | — | node platform | `okay` |
| `/soc/mm_vpu_m1_sub_common@1025f000` | `mediatek,mm_vpu_m1_sub_common` | — | node platform | `okay` |
| `/soc/mm_vpu_m1_sub_common@1030a000` | `mediatek,mm_vpu_m1_sub_common` | — | node platform | `okay` |
| `/soc/mm_vpu_m1_sub_common@1030b000` | `mediatek,mm_vpu_m1_sub_common` | — | node platform | `okay` |
| `/soc/mm_vpu_m1_sub_common@1030c000` | `mediatek,mm_vpu_m1_sub_common` | — | node platform | `okay` |
| `/soc/mm_vpu_m1_sub_common@1030d000` | `mediatek,mm_vpu_m1_sub_common` | — | node platform | `okay` |
| `/soc/mminfra_bcrm_ao@1e824000` | `mediatek,mminfra_bcrm_ao` | — | node platform | `okay` |
| `/soc/mminfra_bcrm_pdn@1e827000` | `mediatek,mminfra_bcrm_pdn` | — | node platform | `okay` |
| `/soc/mminfra_config@1e800000` | `mediatek,mminfra_config` | — | node platform | `okay` |
| `/soc/mminfra_devapc_ao@1e820000` | `mediatek,mminfra_devapc_ao` | — | node platform | `okay` |
| `/soc/mminfra_devapc_pdn@1e826000` | `mediatek,mminfra_devapc_pdn` | — | node platform | `okay` |
| `/soc/mmqos-wrapper` | `mediatek,mt6895-mmqos-wrapper` | `mmqos_wrapper` | source | `okay` |
| `/soc/mtk_apu_mem_code` | `mediatek, apu_mem_code` | `drivers/misc/mediatek/apusys/apu_mem/apu_sysmem_drv.c` | built-in | `okay` |
| `/soc/mtk_apu_mem_data` | `mediatek, apu_mem_data` | `drivers/misc/mediatek/apusys/apu_mem/apu_sysmem_drv.c` | built-in | `okay` |
| `/soc/mtk_ssc@1c01f000` | `mediatek,ssc` | `mtk-ssc` | source | `okay` |
| `/soc/mtkfb@0` | `mediatek,mtkfb` | — | node platform | `okay` |
| `/soc/mvpu` | `mediatek, mt6895-mvpu` | `apusys` | source | `okay` |
| `/soc/opp-table-mminfra` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/soc/opp-table-vdec` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/soc/opp-table-venc` | `operating-points-v2` | `kernel-6.12/drivers/of/platform.c` | built-in | `okay` |
| `/soc/peri_ptp_therm@10315000` | `mediatek,peri_ptp_therm` | — | node platform | `okay` |
| `/soc/peri_ptp_therm@10316000` | `mediatek,peri_ptp_therm` | — | node platform | `okay` |
| `/soc/pericfg@10003000` | `mediatek,pericfg` | `drivers/clk/mediatek/clk-mt6768.c` | built-in | `okay` |
| `/soc/pinctrl` | `mediatek,mt6895-pinctrl` | `pinctrl-mt6895` | source | `okay` |
| `/soc/security_ao@1c00b000` | `mediatek,security_ao` | `sec` | source | `okay` |
| `/soc/sej@1000a000` | `mediatek,sej` | — | node platform | `okay` |
| `/soc/serial@11001000` | `mediatek,mt6577-uart` | `8250_mtk` | source | `okay` |
| `/soc/serial@11002000` | `mediatek,mt6577-uart` | `8250_mtk` | source | `okay` |
| `/soc/slbc@00113c00` | `mediatek,mtk-slbc` | `drivers/misc/mediatek/slbc/slbc_mt6893.c` | built-in | `enable` |
| `/soc/smi-5x1-sub-comm0@1a005000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-5x1-sub-comm1@1a007000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-8x1-sub-comm0@1a006000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-dbg` | `mediatek,mtk-smi-dbg` | `mtk-smi-dbg` | source | `okay` |
| `/soc/smi-img-sub-comm0@15002000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-img-sub-comm1@15003000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-larb0@14021000` | `mediatek,smi_larb0\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb10@15120000` | `mediatek,smi_larb10\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb11@15230000` | `mediatek,smi_larb11\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb12@15340000` | `mediatek,smi_larb12\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb13@1a001000` | `mediatek,smi_larb13\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb14@1a002000` | `mediatek,smi_larb14\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb15@15140000` | `mediatek,smi_larb15\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb16@1a008000` | `mediatek,smi_larb16\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb17@1a009000` | `mediatek,smi_larb17\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb18@15004000` | `mediatek,smi_larb18\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb19@1b201000` | `mediatek,smi_larb19\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb1@14022000` | `mediatek,smi_larb1\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb20@14421000` | `mediatek,smi_larb20\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb21@14422000` | `mediatek,smi_larb21\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb22@15530000` | `mediatek,smi_larb22\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb23@15630000` | `mediatek,smi_larb23\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb25@1a003000` | `mediatek,smi_larb25\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb26@1a004000` | `mediatek,smi_larb26\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb27@1a00a000` | `mediatek,smi_larb27\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb28@1a00c000` | `mediatek,smi_larb28\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb29@1a00b000` | `mediatek,smi_larb29\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb30@1a00d000` | `mediatek,smi_larb28\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb4@1602e000` | `mediatek,vdec\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb5@1600d000` | `mediatek,vdec\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb6@16009000` | `mediatek,vdec\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb7@17010000` | `mediatek,smi_larb7\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb8@17810000` | `mediatek,smi_larb8\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-larb9@15001000` | `mediatek,smi_larb9\|mediatek,mt6895-smi-larb\|mediatek,smi-larb` | `mtk-smi` | source | `okay` |
| `/soc/smi-sub-comm0@14023000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi-sub-comm1@14423000` | `mediatek,mt6895-smi-common\|mediatek,smi-common\|syscon\|mediatek,smi-sub-common` | — | node platform | `okay` |
| `/soc/smi_mm_m0_rsi_regs@1e807000` | `mediatek,smi-rsi` | — | node platform | `okay` |
| `/soc/smi_mm_m1_rsi_regs@1e808000` | `mediatek,smi-rsi` | — | node platform | `okay` |
| `/soc/spi0@11010000` | `mediatek,mt6983-spi` | `spi_mt65xx` | source | `okay` |
| `/soc/spi1@11011000` | `mediatek,mt6983-spi` | `spi_mt65xx` | source | `okay` |
| `/soc/spi2@11012000` | `mediatek,mt6983-spi` | `spi_mt65xx` | source | `okay` |
| `/soc/spi3@11013000` | `mediatek,mt6983-spi` | `spi_mt65xx` | source | `okay` |
| `/soc/spi4@11014000` | `mediatek,mt6983-spi` | `spi_mt65xx` | source | `okay` |
| `/soc/spi5@11015000` | `mediatek,mt6983-spi` | `spi_mt65xx` | source | `okay` |
| `/soc/spi6@11016000` | `mediatek,mt6983-spi` | `spi_mt65xx` | source | `okay` |
| `/soc/spi7@11017000` | `mediatek,mt6983-spi` | `spi_mt65xx` | source | `okay` |
| `/soc/sub_infra_bcrm@10216000` | `mediatek,sub_infra_bcrm` | — | node platform | `okay` |
| `/soc/swpm` | `mediatek,mtk-swpm` | — | node platform | `okay` |
| `/soc/sys_cirq@10204000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10312000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10313000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10314000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10350000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10351000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10352000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10354000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10355000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/sys_cirq@10356000` | `mediatek,sys_cirq` | — | node platform | `okay` |
| `/soc/syscon@10000000` | `mediatek,mt6895-topckgen\|syscon` | — | node platform | `okay` |
| `/soc/syscon@10001000/reset-controller` | `ti,syscon-reset` | `reset_ti_syscon` | source | `okay` |
| `/soc/syscon@1000c000` | `mediatek,mt6895-apmixedsys\|syscon` | — | node platform | `okay` |
| `/soc/syscon@10270000` | `mediatek,mt6985-nemi_bus\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1030e000` | `mediatek,mt6985-semi_bus\|syscon` | — | node platform | `okay` |
| `/soc/syscon@10320000` | `mediatek,mt6895-hwv\|syscon` | — | node platform | `okay` |
| `/soc/syscon@11036000` | `mediatek,mt6895-pericfg_ao\|syscon` | — | node platform | `okay` |
| `/soc/syscon@11282000` | `mediatek,mt6895-imp_iic_wrap_c\|syscon` | — | node platform | `okay` |
| `/soc/syscon@112b8000/reset-controller` | `ti,syscon-reset` | `reset_ti_syscon` | source | `okay` |
| `/soc/syscon@112bc000/reset-controller` | `ti,syscon-reset` | `reset_ti_syscon` | source | `okay` |
| `/soc/syscon@11d07000` | `mediatek,mt6895-imp_iic_wrap_s\|syscon` | — | node platform | `okay` |
| `/soc/syscon@11f41000` | `mediatek,mt6895-imp_iic_wrap_w\|syscon` | — | node platform | `okay` |
| `/soc/syscon@13fa0000` | `mediatek,mt6895-mfgpll_pll_ctrl\|syscon` | — | node platform | `okay` |
| `/soc/syscon@13fbf000` | `mediatek,mt6895-mfg\|syscon` | — | node platform | `okay` |
| `/soc/syscon@14000000` | `mediatek,mt6895-mmsys0\|syscon` | — | node platform | `okay` |
| `/soc/syscon@14400000` | `mediatek,mt6895-mmsys1\|syscon` | — | node platform | `okay` |
| `/soc/syscon@15330000` | `mediatek,mt6895-ipesys\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1600f000` | `mediatek,mt6895-vdec_soc_gcon_base\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1602f000` | `mediatek,mt6895-vdec_gcon_base\|syscon` | — | node platform | `okay` |
| `/soc/syscon@17000000` | `mediatek,mt6895-vencsys\|syscon` | — | node platform | `okay` |
| `/soc/syscon@17800000` | `mediatek,mt6895-vencsys_c1\|syscon` | — | node platform | `okay` |
| `/soc/syscon@190f3000` | `mediatek,mt6895-apupll_pll_ctrl\|syscon` | — | node platform | `okay` |
| `/soc/syscon@190f3400` | `mediatek,mt6895-npupll_pll_ctrl\|syscon` | — | node platform | `okay` |
| `/soc/syscon@190f3800` | `mediatek,mt6895-apupll1_pll_ctrl\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1b200000` | `mediatek,mt6895-ccu\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1c00c000` | `mediatek,mt6895-vlpcfg_bus\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1c013000` | `mediatek,mt6895-vlp_cksys\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1e100000` | `mediatek,mt6895-afe\|syscon` | — | node platform | `okay` |
| `/soc/syscon@1e800000` | `mediatek,mt6895-mminfra_config\|syscon` | — | node platform | `okay` |
| `/soc/systimer@1c011000` | `mediatek,mt6895-timer\|mediatek,mt6765-timer` | `drivers/clocksource/timer-mediatek.c` | built-in | `okay` |
| `/soc/topckgen_ao@1001b000` | `mediatek,topckgen_ao` | — | node platform | `okay` |
| `/soc/topmisc@10011000` | `mediatek,topmisc` | — | node platform | `okay` |
| `/soc/trng@1020f000` | `mediatek,trng` | — | node platform | `okay` |
| `/soc/videogo` | `mediatek,videogo` | `videogo` | source | `okay` |
| `/soc/watchdog@1c007000/reboot-mode` | `syscon-reboot-mode` | `syscon_reboot_mode` | source | `okay` |
| `/speech-usip-mem` | `mediatek,speech-usip-mem` | `sound/soc/mediatek/common/mtk-usip.c` | built-in | `okay` |
| `/spmi@1c804000` | `mediatek,mt6895-spmi` | `spmi_mtk_pmif` | source | `okay` |
| `/spmi_pmif_mpu@1c804900` | `mediatek,mt6895-spmi_pmif_mpu` | `spmi_mtk_mpu` | source | `okay` |
| `/spmtwam@1c001000` | `mediatek,spmtwam` | — | node platform | `okay` |
| `/ssheap` | `mediatek,trusted_mem_ssheap` | `trusted_mem` | source | `okay` |
| `/ssmr` | `mediatek,trusted_mem` | `trusted_mem` | source | `okay` |
| `/therm_intf@00114000` | `mediatek,therm_intf` | `thermal_interface` | source | `okay` |
| `/timer` | `arm,armv8-timer` | `kernel-6.12/drivers/clocksource/arm_arch_timer.c` | built-in | `okay` |
| `/tinysys_mbox@1C351000` | `mediatek,tinysys_mbox` | `mtk-mbox-mailbox` | source | `okay` |
| `/utos` | `microtrust,utos` | `drivers/tee/teei/510/tz_driver/teei_client_main.c` | built-in | `okay` |
| `/utos_tester` | `microtrust,tester-v1` | `isee` | source | `okay` |
| `/soc/vcp@1ec00000` | `mediatek,vcp` | `drivers/misc/mediatek/vcp/rv/vcp_helper.c` | built-in | `okay` |
| `/soc/vcu@16000000` | `mediatek-vcu` | `drivers/media/platform/mtk-vcu/mtk_vcu.c` | built-in | `okay` |
| `/soc/vdec-fmt@16005000` | `mediatek-vdec-fmt` | `vdec-fmt` | source | `okay` |
| `/soc/vdec@1600d000` | `mediatek,vdec` | — | node platform | `okay` |
| `/soc/vdec@1600f000` | `mediatek,vdec` | — | node platform | `okay` |
| `/soc/vdec@1600f800` | `mediatek,vdec` | — | node platform | `okay` |
| `/soc/vdec@16020000` | `mediatek,vdec` | — | node platform | `okay` |
| `/soc/vdec@1602e000` | `mediatek,vdec` | — | node platform | `okay` |
| `/soc/vdec@1602f000` | `mediatek,vdec` | — | node platform | `okay` |
| `/soc/vdec@1602f800` | `mediatek,vdec` | — | node platform | `okay` |
| `/soc/vdec_gcon@16010000` | `mediatek,vdec_gcon` | `mtk_vcodec_dec` | source | `okay` |
| `/soc/venc@17820000` | `mediatek,venc` | — | node platform | `okay` |
| `/soc/venc_gcon@17000000` | `mediatek,venc_gcon` | `mtk_vcodec_enc` | source | `okay` |
| `/soc/venc_gcon@17800000` | `mediatek,venc_gcon` | `mtk_vcodec_enc` | source | `okay` |
| `/vmmspm` | `mediatek,vmm_spm` | `drivers/misc/mediatek/vmm_spm/mtk-vmm-spm.c` | built-in | `okay` |
| `frag@27/hl7139_master@55` | `richtek,hl7139a` | `tc_hl7139a` | source | `okay` |
| `frag@28/hl7139_slave_change@55` | `richtek,hl7139a` | `tc_hl7139a` | source | `okay` |
| `frag@31` | `tc_pe5` | — | tidak ada | `okay` |
| `frag@32/pca_tfcp_ta` | `tc,pca_tfcp_ta` | `pca_tfcp_ta` | source | `okay` |
| `frag@32/tc_pd_adapter` | `tc,pd_adapter` | `tc_pd_adapter` | source | `okay` |
| `frag@33/tfcp_ta@1b` | `tc,tfcp_ta` | `tc_tfcp_ta` | source | `okay` |
| `frag@37/ambient_detect` | `tc,ambient_detect` | `tc_ambient_temp_det` | source | `okay` |
| `frag@37/tc_adapter_control` | `transsion, adapter_control` | — | tidak ada | `okay` |
| `frag@37/tc_auto_test` | `tc,auto_test` | `tc_auto_test` | source | `okay` |
| `frag@37/tc_lcd` | `tc,lcd` | `tc_lcd_notify` | source | `okay` |
| `frag@37/tc_misc` | `tc,misc_intf` | `tc_misc_intf` | source | `okay` |
| `frag@37/tc_trancare` | `tc,trancare` | — | tidak ada | `okay` |
| `frag@37/temp_forecast` | `tc,temp_forecast` | `tc_temp_forecast` | source | `okay` |
| `frag@45/pixelworks@22` | `pixelworks,iris-i2c` | `drivers/gpu/drm/mediatek/mediatek_v2/v1/iris_i2c.c` | modul `mediatek_drm_v1.ko` | `ok` |
| `frag@45/pixelworks@26` | `pixelworks,iris` | `drivers/gpu/drm/mediatek/mediatek_v2/v1/iris_i3c.c` | modul `mediatek_drm_v1.ko` | `ok` |
| `frag@50/haptic_hv@5A` | `awinic,haptic_hv` | `tran_richtap_haptic_hv` | source | `okay` |
| `frag@53/ocp81375_v4l2@63` | `mediatek,ocp81375_v4l2` | `ocp81375_v4l2` | source | `okay` |
| `frag@53/sgm37864_v4l2@64` | `mediatek,sgm37864_v4l2` | `sgm37864_v4l2` | source | `okay` |
