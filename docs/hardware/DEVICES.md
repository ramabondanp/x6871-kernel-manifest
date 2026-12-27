<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Perangkat keras Infinix GT 20 Pro (X6871)

Gunakan tabel ini untuk mencari node stock MT6895 dan kandidat driver.
Untuk melihat hasil uji di perangkat, pilih [6.18-lts](../archive/6.18/STATUS.md)
atau [7.3](../7.3/STATUS.md).

| Yang dicari | Rujukan |
|---|---|
| Node DTB dasar dan DTBO beserta statusnya | [Inventaris lengkap per subsistem](DEVICES-FULL.md#indeks-subsistem) |
| Komponen khusus papan X6871 | [62 node overlay](DEVICES-OVERLAY.md) |
| Pemetaan dari modul build tertentu | [Generator dan pemeriksaan hasil](DT-MAPPING.md) |
| Riwayat lampu flash, SensorHub dan node tanpa driver langsung | [Catatan port](../archive/6.18/DT-PORT.md) |

## Perangkat penting

Path berasal dari [firmware SP20](DT-MAPPING.md#acuan-firmware).
`frag@N` menyingkat `/fragment@N/__overlay__`. Periksa
[arti kolom Asal](#ringkasan) saat menelusuri modul gabungan.

| Komponen | Node DT | compatible | Driver / Modul | Asal |
|---|---|---|---|---|
| SoC MediaTek MT6895 | `/` | `mediatek,MT6895` | — | node platform |
| Layar (DRM controller) | `/soc/dispsys_config@14000000` | `mediatek,mt6895-disp` | `mediatek_drm_v1` | source |
| Display IOMMU | `/soc/iommu@1e802000` | `mediatek,mt6895-disp-iommu` | `mtk_iommu` | source |
| Panel CSOT RM69220 144 Hz | `frag@19/panel1@0` | `rm69220,fhdp,dsi,vdo,dsc,csot,csot,144hz,x6871` | `panel_rm69220_vdo_x6871` | source |
| Pixelworks Iris (display IC) | `frag@45/pixelworks@22`, `frag@45/pixelworks@26` | `pixelworks,iris-i2c`, `pixelworks,iris` | `iris_i2c.c` / `iris_i3c.c` | modul `mediatek_drm_v1.ko` |
| Layar sentuh (Goodix GT9916) | `frag@47/touch@0` | `goodix,gt9916` | `gt9916_common` | source |
| Penyimpanan UFS | `/soc/ufshci@112b0000` | `mediatek,mt8183-ufshci` | `drivers/ufs/host/ufs-mediatek.c` | built-in |
| Kontroler MMC (`disabled` di DTB dasar) | `/soc/mmc@11240000` | `mediatek,common-mmc-v2` | `mtk_mmc` | source |
| USB DRD 0 | `/soc/usb0@11201000` | `mediatek,mtu3\|mediatek,mt6895-mtu3` | `mtu3` | source |
| USB DRD 1 | `/soc/usb1@11211000` | `mediatek,mtu3` | `mtu3` | source |
| Kontroler Type-C (TCPC) | `/soc/i2c@11280000/mt6375@34/tcpc` | `mediatek,mt6375-tcpc` | `tcpc_mt6375` | source |
| PMIC utama (MT6375) | `/soc/i2c@11280000/mt6375@34` | `mediatek,mt6375` | `mt6375` | source |
| PMIC sekunder (MT6368) | `/spmi@1c804000/second_pmic@5` | `mediatek,mt6368` | `mtk_spmi_pmic` | source |
| Dual fast-charger Richtek HL7139A | `frag@27/hl7139_master@55`, `frag@28/hl7139_slave_change@55` | `richtek,hl7139a` | `tc_hl7139a` | source |
| Framework pengisian daya | `/charger` | `mediatek,charger` | `drivers/power/supply/mtk_charger.c` | built-in |
| Audio card | `/sound` | `mediatek,mt6895-mt6368-sound` | `mt6895-mt6368` | source |
| Audio codec | `/spmi@1c804000/second_pmic@5/mt6368codec` | `mediatek,mt6368-sound` | `snd_soc_mt6368` | source |
| Amplifier speaker (FourSemi FS15xx) | `frag@5/fs15xx_pa@34`, `frag@5/fs15xx_pa@35` | `foursemi,fs15xx` | `snd_soc_fs1599` | source |
| Co-prosesor sensor (SCP) | `/soc/scp@1c700000` | `mediatek,scp` | `scp` | source |
| ADSP (`disabled` di DTB dasar) | `/soc/adsp-core0@1e020000` | `mediatek,mt6895-adsp_core_0` | `drivers/misc/mediatek/adsp/v2/adsp_driver_v2.c` | built-in |
| WiFi | `/wifi@18000000` | `mediatek,wifi` | `connectivity/wlan/core/gen4m/os/linux/hif/axi/axi.c` | built-in |
| NFC NXP | `frag@9/nfc_nxp@28` | `nxp,pn544` | `nfc_i2c` | source |
| Sensor sidik jari | `frag@13/fingerprint@0` | `tran_fp_legacy` | `tran_fp` | source |
| Kamera sensor0 (utama) | `frag@58/sensor0@10` | `mediatek,imgsensor` | `imgsensor` | source |
| Kamera sensor1 | `frag@59/sensor1@4A` | `mediatek,imgsensor` | `imgsensor` | source |
| Kamera sensor2 | `frag@60/sensor2@10` | `mediatek,imgsensor` | `imgsensor` | source |
| Kamera sensor3 (makro) | `frag@61/sensor3@10` | `mediatek,imgsensor` | `imgsensor` | source |
| EEPROM kamera 0 & 1 | `frag@58/camera_eeprom0@50`, `frag@59/camera_eeprom1@51` | `mediatek,camera_eeprom` | `camera_eeprom_v4l2` | source |
| Autofokus VCM kamera utama | `frag@58/camera_af_main@0C` | `mediatek,aw8601af` | `aw8601af` | source |
| Lampu flash kamera 1 & 2 | `frag@53/ocp81375_v4l2@63`, `frag@53/sgm37864_v4l2@64` | `mediatek,ocp81375_v4l2`, `mediatek,sgm37864_v4l2` | `ocp81375_v4l2`, `sgm37864_v4l2` | source |
| Motor getar (haptic Awinic) | `frag@50/haptic_hv@5A` | `awinic,haptic_hv` | `tran_richtap_haptic_hv` | source |
| LED indikator belakang (AW22XXX) | `frag@25/aw22xxx_led@6a` | `awinic,aw22xxx_led` | `leds-aw22xxx` | source |
| LED core Transsion | `frag@24/tran_led_core` | `tran,led_core` | `tran_led_core` | source |

## Temuan

- **Audio.** DTB dasar menonaktifkan kedua core ADSP. Pertahankan
  [konfigurasi bawaan](../archive/6.18/TRACKER.md#batas-dukungan).
- **Layar.** Dua node Pixelworks Iris memakai
  [modul DRM yang sama](../archive/6.18/IRIS-RE.md).
- **Baterai.** `tc_charger_framework` menyediakan metrik kesehatan
  baterai. `tc,trancare` adalah jalur telemetri.
- **Sensor.** Baris `mediatek,tran_sensor` mencerminkan pemetaan awal.
  Lihat [port SensorHub](../archive/6.18/SENSORHUB-PLAN.md) untuk perubahan berikutnya.

## Ringkasan

Kolom **Driver** dan **Asal** menyimpan hasil pemetaan awal. Alias
`of:` menunjukkan kandidat driver. Pastikan driver benar-benar terikat
dengan memeriksa hasil probe pada perangkat.

| Asal | Cara membaca |
|---|---|
| `source` | Alias modul build cocok atau indeks sumber mengarah ke modul yang tersedia. |
| `modul …` | Hasil penelusuran manual ke modul gabungan. |
| `built-in` | Ada kecocokan di sumber. Konfirmasi cara penautan lewat konfigurasi dan hasil build. |
| `node platform` | Node platform seperti `syscon` atau deklarasi yang ditemukan di DTS/DTSI. |
| `stock` | Indeks sumber mengarah ke modul yang hanya ditemukan di dump. |
| `MISMATCH` | Alias hanya ada di dump atau ada ejaan yang mirip. Periksa `of_match_table` secara manual. |
| `tidak ada` | Tidak ditemukan pasangan langsung. Periksa juga konsumen node dan driver induk. |

## Cara regenerasi

Ikuti [pemetaan DT](DT-MAPPING.md) untuk membandingkan satu build dengan
firmware stock. Pertahankan DTB dan DTBO bawaan.
