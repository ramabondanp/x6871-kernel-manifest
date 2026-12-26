<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Sumber dan langkah audit stock X6871 untuk 165SP09

Untuk mengulang [audit SP09](MIGRATION.md#sp090--kunci-acuan), pilih
[pasangan per subsistem](#pasangan-per-subsistem) atau ikuti
[langkah di server baru](#ulangi-komparasi-di-server-lain).
Tautan sumber memakai SHA commit agar perbandingan tetap sama
setelah cabang bergerak. SP20 hanya untuk menelusuri perubahan.
Target kandidat 7.3 adalah [firmware lengkap 165SP09](README.md#sebelum-memasang).

| Langkah | Acuan | Hasil |
|---|---|---|
| [Ambil kedua revisi](#ulangi-komparasi-di-server-lain) | [Dump per rilis](#dump-stock-per-rilis) | [Jumlah berkas dan ABI](MODULES.md#cakupan-dan-abi) |
| [Gabungkan DTB dan DTBO](#gabungkan-dtb-dan-dtbo) | [SHA-256 image dan entri FDT](#sha-256-dtb-dan-dtbo) | [Perubahan setelah overlay](DT.md#sebelas-path-yang-berubah-setelah-overlay) |
| [Periksa modul TCPC](#periksa-modul-tcpc) | [Sumber kernel dan driver](#sumber-kernel-dan-driver) | [USB-C dan Power Delivery](MODULES.md#usb-c-power-delivery-dan-pengisian) |

## Dump stock per rilis

| Bahan | 155SP20 · OP008PF001AZ | 165SP09 · OP007PF001AZ |
|---|---|---|
| Repositori GitLab | [4a74bdd85d3f](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1) | [e0501d9ba721](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310) |
| Identitas akhir | [build.prop](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/tr_manifest/build.prop) | [build.prop](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/tr_manifest/build.prop) |
| Tabel DTB dalam vendor_boot | [dtb.img](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/dtb.img) | [dtb.img](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/dtb.img) |
| Partisi overlay | [dtbo.img](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/dtbo.img) | [dtbo.img](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/dtbo.img) |
| DTS dasar | [MT6895](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_bootdts/01_dtbdump_MT6895.dts) | [MT6895](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_bootdts/01_dtbdump_MT6895.dts) |
| DTS overlay | [fragment@0](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/dtbodts/01_dtbdump_fragment@0.dts) | [fragment@0](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/dtbodts/01_dtbdump_fragment@0.dts) |
| Modul boot awal | [vendor_boot](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules) | [vendor_boot](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules) |
| Modul sistem | [system_dlkm](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/system_dlkm/lib/modules) | [system_dlkm](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310/system_dlkm/lib/modules) |
| Modul vendor | [vendor_dlkm](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_dlkm/lib/modules) | [vendor_dlkm](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_dlkm/lib/modules) |
| Modul ODM | [odm_dlkm](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/odm_dlkm/lib/modules) | [odm_dlkm](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310/odm_dlkm/lib/modules) |
| Urutan boot | [modules.load](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/modules.load) | [modules.load](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/modules.load) |
| Urutan recovery | [modules.load.recovery](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/modules.load.recovery) | [modules.load.recovery](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/modules.load.recovery) |
| Firmware GPU dan radio | [vendor/firmware](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor/firmware) | [vendor/firmware](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310/vendor/firmware) |
| Konfigurasi flash | [TranFlashConfig.json](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/odm/etc/vconfig/camera/jsonparams/TranFlashConfig.json) | [TranFlashConfig.json](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/odm/etc/vconfig/camera/jsonparams/TranFlashConfig.json) |
| Kebijakan game | [GameThermalEngineTypeList.xml](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor/etc/vconfig/thermalEngine/GameThermalEngineTypeList.xml) | [GameThermalEngineTypeList.xml](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor/etc/vconfig/thermalEngine/GameThermalEngineTypeList.xml) |
| Kebijakan suhu | [thermal](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor/etc/thermal) | [thermal](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310/vendor/etc/thermal) |

Untuk [pemeriksaan SHA-256](#sha-256-dtb-dan-dtbo), gunakan kedua
image dari kolom yang sama. Berkas `01_dtbdump_*.dtb` dalam kedua dump
memuat byte tambahan sesudah struktur FDT. Gunakan DTS untuk penelusuran
cepat dan biner gabungan untuk memeriksa properti yang diterima driver.

## SHA-256 DTB dan DTBO

### Image lengkap 165SP09

Identitas SHA-256 berikut mencakup **berkas lengkap** dalam dump.
`vendor_boot/dtb.img` adalah tabel DT di dalam vendor_boot. Hash ini
tidak berlaku untuk seluruh partisi vendor_boot atau FDT setelah ekstraksi.

| Berkas | Byte | SHA-256 |
|---|---:|---|
| `vendor_boot/dtb.img` | 336930 | `4e8b1a351931595e4d38229859193cb83651d7fa1ce2012a257b6ab315501ab7` |
| `dtbo.img` | 8388608 | `c9de634f687bef28757f7ff4bdf5ce90db26ae88d2302352c31ac321c30b8f47` |

### Entri FDT setelah ekstraksi

Bandingkan ukuran dan hash sebelum menerapkan overlay. Gunakan
[prosedur ekstraksi](#gabungkan-dtb-dan-dtbo) untuk kedua rilis.

| Rilis | Payload | Byte | SHA-256 |
|---|---|---:|---|
| SP20 | DTB | 337252 | `17117bf87a9e9a357601e28e6700f97b6804d42239f024f441dd5e0c8273c3e9` |
| SP20 | DTBO | 94253 | `534711b45d1a18a7e62f01e35104ee6d625595296570492d729807975de8ea34` |
| SP09 | DTB | 336866 | `e94dc07e1f030d3ef89d3308323e61cd5687080566f9d204872e6de52eb7909c` |
| SP09 | DTBO | 94219 | `910bc80db58ecd78918c487ac308c4ab7661240defdf59fc8483d5674df781d0` |

## Sumber kernel dan driver

Acuan sebelum migrasi adalah [manifest c1fb0340118a](https://github.com/ramabondanp/x6871-kernel-manifest/tree/c1fb0340118acb096c65c468647767e38fa874da),
[full.lock](https://github.com/ramabondanp/x6871-kernel-manifest/blob/c1fb0340118acb096c65c468647767e38fa874da/experiment/7.3/full.lock) dan
[manifest AOSP](https://github.com/ramabondanp/x6871-kernel-manifest/blob/c1fb0340118acb096c65c468647767e38fa874da/experiment/7.3/local_manifest-7.3.xml).
Untuk build baru, gunakan [pin fork X6871](../../../../experiment/7.3/local_manifest-7.3.xml)
dan [pin modul](../../../../experiment/7.3/full.lock)
dan catat revisi yang sedang dibandingkan.

| Sumber | Revisi awal | Peran |
|---|---|---|
| AOSP kernel/common | [01edf3f5566f](https://android.googlesource.com/kernel/common/+/01edf3f5566fbf2637ea7d5b2cf0252f756fa0cf/) | Android 18, Linux 7.3.5 LTS sebelum patch integrasi |
| Modul device | [aae55a8d79be](https://github.com/ramabondanp/alps-kernel_device_modules/tree/aae55a8d79be1e01d930fac5bf3d18a5538ac036) | Driver MT6895 dan Transsion |
| Modul vendor | [25ed5c2709f4](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/tree/25ed5c2709f4e1380b91b96d5c87ef4aff09b96d) | Kamera, Mali dan konektivitas |
| Samsung MT6835 | [aef3e66c196f](https://github.com/ramabondanp/samsung-mt6835-kernel-6.18/tree/aef3e66c196f2d8367c1c05834bcc1c1904cf490) | Donor 6.18, repo publik |

### Pasangan per subsistem

Kolom stock menunjuk berkas yang sama di kedua revisi. Gunakan
`readelf` dan `llvm-objdump -dr` untuk mencocokkan simbol, relokasi dan
pemanggil dengan source. Periksa jalur aktif pada X6871 sebelum mengambil
perubahan donor. Jangan menyimpulkan perilaku stock dari source port.

| Tahap | Modul stock | SP20 | SP09 | Source pembanding 7.3 |
|---|---|---|---|---|
| [SP09.3](MIGRATION.md#sp093--tcpc-usb-pd-dan-pengisian-daya) | `tcpc_class.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/tcpc_class.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/tcpc_class.ko) | [Core](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/typec/tcpc/tcpci_core.c) · [PD](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/typec/tcpc/pd_core.c) · [Timer](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/typec/tcpc/tcpci_timer.c) |
| [SP09.3](MIGRATION.md#sp093--tcpc-usb-pd-dan-pengisian-daya) | `tcpc_mt6375.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/tcpc_mt6375.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/tcpc_mt6375.ko) | [MT6375](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/typec/tcpc/tcpc_mt6375.c) · [RT PD](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/typec/tcpc/rt_pd_manager.c) |
| [SP09.3](MIGRATION.md#sp093--tcpc-usb-pd-dan-pengisian-daya) | `tc_pep50.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/odm_dlkm/lib/modules/tc_pep50.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/odm_dlkm/lib/modules/tc_pep50.ko) | [PE5](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/power/supply/transsion/tc_pe5.c) · [PPS](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/power/supply/transsion/tc_pe5_pps_intf.c) |
| [SP09.3](MIGRATION.md#sp093--tcpc-usb-pd-dan-pengisian-daya) | `tc_charger_framework.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/odm_dlkm/lib/modules/tc_charger_framework.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/odm_dlkm/lib/modules/tc_charger_framework.ko) | [Charger](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/power/supply/transsion/tc_charger.c) · [Type](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/power/supply/transsion/tc_chg_type_det.c) |
| [SP09.4](MIGRATION.md#sp094--drm-daya-panel-dan-mml) | `mediatek_drm_v1.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/mediatek_drm_v1.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/mediatek_drm_v1.ko) | [Commit](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/gpu/drm/mediatek/mediatek_v2/v1/mtk_drm_drv.c) · [CRTC](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/gpu/drm/mediatek/mediatek_v2/v1/mtk_drm_crtc.c) · [GEM](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/gpu/drm/mediatek/mediatek_v2/v1/mtk_drm_gem.c) · [PQ](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/gpu/drm/mediatek/mediatek_v2/v1/mtk_disp_pq_helper.c) |
| [SP09.4](MIGRATION.md#sp094--drm-daya-panel-dan-mml) | RM69220 X6871 | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/rm69220_fhdp_dsi_vdo_dsc_csot_csot_144hz_x6871.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/rm69220_fhdp_dsi_vdo_dsc_csot_csot_144hz_x6871.ko) | [Panel X6871](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/gpu/drm/panel/panel-rm69220-vdo-x6871.c) · [DSI](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/gpu/drm/mediatek/mediatek_v2/v1/mtk_dsi.c) |
| [SP09.4](MIGRATION.md#sp094--drm-daya-panel-dan-mml) | `mtk-cmdq-drv-ext.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/mtk-cmdq-drv-ext.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/mtk-cmdq-drv-ext.ko) | [Mailbox](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/cmdq/mailbox/mtk-cmdq-mailbox-ext.c) |
| [SP09.4](MIGRATION.md#sp094--drm-daya-panel-dan-mml) | `mtk-mml.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/mtk-mml.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/mtk-mml.ko) | [MML PQ](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/gpu/drm/mediatek/mml/mtk-mml-pq-core.c) |
| [SP09.5](MIGRATION.md#sp095--jpeg-kamera-dan-flash) | `jpeg-driver.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_dlkm/lib/modules/jpeg-driver.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_dlkm/lib/modules/jpeg-driver.ko) | [JPEG](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/jpeg/jpeg_drv.c) |
| [SP09.5](MIGRATION.md#sp095--jpeg-kamera-dan-flash) | `imgsensor.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_dlkm/lib/modules/imgsensor.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_dlkm/lib/modules/imgsensor.ko) | [Adaptor](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/blob/25ed5c2709f4e1380b91b96d5c87ef4aff09b96d/mtkcam/imgsensor/src-v4l2/adaptor-drv.c) · [S5KHM6SX](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/blob/25ed5c2709f4e1380b91b96d5c87ef4aff09b96d/mtkcam/imgsensor/src-v4l2/common/s5khm6sx_mipi_raw/s5khm6sxmipiraw_Sensor.c) |
| [SP09.5](MIGRATION.md#sp095--jpeg-kamera-dan-flash) | `sgm37864_v4l2.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_dlkm/lib/modules/sgm37864_v4l2.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_dlkm/lib/modules/sgm37864_v4l2.ko) | [Flash](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/flashlight/v4l2/sgm37864.c) · [Index](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/flashlight/flashlight-core.c) |
| [SP09.5](MIGRATION.md#sp095--jpeg-kamera-dan-flash) | `mtk_ccuv.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_dlkm/lib/modules/mtk_ccuv.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_dlkm/lib/modules/mtk_ccuv.ko) | [CCU](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/remoteproc/mtk_ccu_common.h) |
| [SP09.6](MIGRATION.md#sp096--gpu-thermal-dan-scheduler) | `mali_kbase_mt6895_a16w.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_dlkm/lib/modules/mali_kbase_mt6895_a16w.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_dlkm/lib/modules/mali_kbase_mt6895_a16w.ko) | [MMU](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/blob/25ed5c2709f4e1380b91b96d5c87ef4aff09b96d/gpu/gpu_mali/mali_avalon/a16w/drivers/gpu/arm/midgard/mmu/mali_kbase_mmu.c) · [CSF](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/blob/25ed5c2709f4e1380b91b96d5c87ef4aff09b96d/gpu/gpu_mali/mali_avalon/a16w/drivers/gpu/arm/midgard/csf/mali_kbase_csf_firmware.c) |
| [SP09.6](MIGRATION.md#sp096--gpu-thermal-dan-scheduler) | `cpufreq_sugov_ext.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_dlkm/lib/modules/cpufreq_sugov_ext.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_dlkm/lib/modules/cpufreq_sugov_ext.ko) | [OPP](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/misc/mediatek/sched/sugov/nonlinear_opp_cap.c) · [D9](../../../archive/7.3/SCHED-DVFS-D9.md#acuan-kode) |
| [SP09.7](MIGRATION.md#sp097--boot-awal-penyimpanan-dan-konektivitas) | `tran-ufshcd-core.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/tran-ufshcd-core.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/tran-ufshcd-core.ko) | [UFS](https://android.googlesource.com/kernel/common/+/01edf3f5566fbf2637ea7d5b2cf0252f756fa0cf/drivers/ufs/core/ufshcd.c) · [MCQ](https://android.googlesource.com/kernel/common/+/01edf3f5566fbf2637ea7d5b2cf0252f756fa0cf/drivers/ufs/core/ufs-mcq.c) |
| [SP09.7](MIGRATION.md#sp097--boot-awal-penyimpanan-dan-konektivitas) | `ufs-mediatek-mod.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_boot/ramdisk/lib/modules/ufs-mediatek-mod.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/ufs-mediatek-mod.ko) | [MTK UFS](https://github.com/ramabondanp/alps-kernel_device_modules/blob/aae55a8d79be1e01d930fac5bf3d18a5538ac036/drivers/ufs/ufs-mediatek.c) |
| [SP09.7](MIGRATION.md#sp097--boot-awal-penyimpanan-dan-konektivitas) | `wlan_drv_gen4m_6895.ko` | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_dlkm/lib/modules/wlan_drv_gen4m_6895.ko) | [ELF](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_dlkm/lib/modules/wlan_drv_gen4m_6895.ko) | [WLAN](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/blob/25ed5c2709f4e1380b91b96d5c87ef4aff09b96d/connectivity/wlan/core/gen4m/common/wlan_oid.c) |

### Donor Samsung

Periksa [catatan TCPC 2.0.34_MTK](https://github.com/ramabondanp/samsung-mt6835-kernel-6.18/blob/aef3e66c196f2d8367c1c05834bcc1c1904cf490/kernel/kernel_device_modules-6.18/drivers/misc/mediatek/typec/tcpc/tcpci_core.c#L1027),
[pemilihan PDO](https://github.com/ramabondanp/samsung-mt6835-kernel-6.18/blob/aef3e66c196f2d8367c1c05834bcc1c1904cf490/kernel/kernel_device_modules-6.18/drivers/misc/mediatek/typec/tcpc/pd_dpm_pdo_select.c) dan
[MT6375](https://github.com/ramabondanp/samsung-mt6835-kernel-6.18/blob/aef3e66c196f2d8367c1c05834bcc1c1904cf490/kernel/kernel_device_modules-6.18/drivers/misc/mediatek/typec/tcpc/tcpc_mt6375.c) di direktori `tcpc`.
Varian `tcpc_aw` memakai versi lain. Untuk pembanding tambahan lihat
[DRM v1](https://github.com/ramabondanp/samsung-mt6835-kernel-6.18/tree/aef3e66c196f2d8367c1c05834bcc1c1904cf490/kernel/kernel_device_modules-6.18/drivers/gpu/drm/mediatek/mediatek_v2/v1) dan
[JPEG](https://github.com/ramabondanp/samsung-mt6835-kernel-6.18/blob/aef3e66c196f2d8367c1c05834bcc1c1904cf490/kernel/kernel_device_modules-6.18/drivers/misc/mediatek/jpeg/jpeg_drv.c).
Akses donor hanya diperlukan untuk meninjau source tersebut.

### Audit acuan uji host

Acuan di [`check-display.py`](../../../../experiment/7.3/tests/display/check-display.py),
[`display.c`](../../../../experiment/7.3/tests/display/display.c),
[`check-tcpc-camera.py`](../../../../experiment/7.3/tests/integration/check-tcpc-camera.py)
dan [`tcpc-camera.c`](../../../../experiment/7.3/tests/integration/tcpc-camera.c) diperiksa
ulang terhadap modul stock SP09 memakai `readelf` dan `llvm-objdump`.

| Acuan | Bukti modul stock SP09 | Keputusan |
|---|---|---|
| Tabel inisialisasi RM69220 | `lcm_initialization_setting` di `.data+0x3e0`, 16.128 byte (126×128); SHA-256 `6bea1bea67fdbff032368e8d4cdbb9d585ac464bc8061770fc59529ad58d5de0` | Cocok |
| Tabel alpha RM69220 | `brightness_mapped_to_alpha` di `.rodata+0x3b0` (256×8) dan `brightness_mapped_to_alpha_low_light` di `.rodata+0xbb0` (248×8), ujung `0x1370`; SHA-256 `21d8a148911acedd5774ff38d3638506c781fb883113b0b811552d5a8c2ef023` | Cocok |
| Kecerahan dan AOD | `lcm_setbacklight_cmdq` `.text+0x1084`: `w9=0xce6` (3302), konstanta `0x00100d0a989bfebf`, `+0xd`, clamp 5119; `panel_hbm_set_cmdq` `.text+0x1a40` memakai `min(x,4095)*255*0x100101>>32`, ambang 248 dan 3316 (`0x7f1f`); `panel_set_aod_light_mode` `.text+0x1598` memetakan 99/100/299/300 ke `0x3e/0x57/0x158` | Cocok |
| Daya panel dan RDIS | `panel_ext_lcm_power_set` `.text+0x1df8` memakai 1.254.000 dan 3.000.000; `tran_ldo.ko` memakai LDO id 4 dan 0x33, register 2 | Cocok |
| `tcpc_timer_desc` | `tcpc_class.ko` `.rodata+0x4818`, 56×u32; `PD_TIMER_SENDER_RESPONSE=7` (25.000 µs), `PD_TIMER_VDM_RESPONSE=16` (24.000 µs), `PD_PE_TIMER_END_ID=TYPEC_RT_TIMER_START_ID=38`, `TYPEC_RT_TIMER_LOW_POWER_MODE=43` (500.000 µs), `TYPEC_RT_TIMER_PE_IDLE=44` (0), `TYPEC_TIMER_START_ID=50`, `PD_TIMER_NR=56` | Harness memakai ID dan 56 nilai tabel SP09 |
| Suspend dan timer TCPC | `tcpm_check_suspend_pending` `.text+0xdf80` mengembalikan `-EBUSY` untuk `suspend_pending`, `pending_event`, atau timer aktif; `tcpc_disable_timer` `.text+0x9de4` mengurangi penghitung bila timer dibatalkan | Cocok dengan uji port |
| Penantian daya DRM | `mediatek_drm_v1.ko`: `schedule_timeout` 10 detik (2.500 jiffies; `0x9c4`) di `mtk_atomic_commit`, `mtk_drm_crtc_wk_lock` dan `mtk_drm_ioctl_mml_gem_submit`; log `kernel_pm wait timeout (10s)`; stock tetap mengambil wakelock dan melanjutkan commit | Port memakai penantian berbatas 10 detik dan berhenti saat domain masih suspend |
| Thermal kamera | `imgsensor.ko` `imgsensor_tz_ops` `.rodata+0x14750`, relokasi `.rodata+0x14758` ke `.text+0xb580`; `imgsensor_probe` `.text+0x8bb0` memanggil `devm_thermal_of_zone_register(dev, 0, ctx, &imgsensor_tz_ops)` setelah cek `ops->get_temp`; S5KHM6SX `ops` `.data+0x40960`, `ops+0x48` ke `.text+0x55998` (176 byte, identik dengan `.text+0x5412c` SP20) | Simbol dan relokasi cocok |

Perbedaan yang dicatat:

- Pada `tcpc_class.ko` SP09, `tcpc_enable_timer` tidak memanggil
  `tcpc_timer_expired` setelah `alarm_start_relative`. Fallback alarm
  kedaluwarsa langsung adalah perbaikan port 7.3 yang diuji lewat jalur
  VDM 24.000 µs dikurangi I/O.
- Pada `imgsensor.ko` SP09, `adaptor_i2c_rd_u8` hanya menolak `ret<0`,
  `s5khm6sx_get_temp` tidak memeriksa nilai kembali I²C, dan
  `imgsensor_get_temp` tidak memakai mutex atau runtime PM serta selalu
  mengembalikan 0. Uji host mempertahankan harapan source port 7.3 untuk
  mutex, runtime PM dan galat I²C; perilaku itu tidak diklaim sebagai stock SP09.

### Kontrak PD pada EP0

`vendor_boot/ramdisk/lib/modules/mtu3.ko` memiliki SHA-256
`aebda3ce2efe7bf2969df839302db8a79ee229294994f2d73803d9cacd7a4e35`.
Pada `mtu3_ep0_isr`, offset terhadap `.text` menunjukkan urutan berikut.

| Offset | Perilaku stock |
|---|---|
| `0x44dc–0x4504` | Periksa permintaan deskriptor konfigurasi dan cari `type_c_port0`. |
| `0x47f4–0x4808` | Log memuat `pe_ready` dan `explicit_contract`. Cabang memakai `explicit_contract`. |
| `0x4988–0x4a10` | Pilih konfigurasi, simpan `bmAttributes` dan `MaxPower`, pasang bit 0x40 dan nolkan daya. |
| `0x45a0`, `0x4a2c–0x4a34` | Setelah callback setup atau bila callback tidak tersedia, pulihkan kedua nilai. |

DT gabungan memilih high speed untuk `/soc/usb0@11201000`.
`vendor/etc/init/hw/init.mt6895.usb.rc` menetapkan `MaxPower` 500 mA
(baris 37 dan 103) dan `sys.usb.controller` ke `11201000.usb0` (52 dan 107).
Saat membandingkan respons, gunakan satuan 2 mA per unit `bMaxPower`
untuk high speed. Nilai deskriptor tidak mengukur arus aktual.

### Bandwidth modem DPMAIF

SHA-256 `vendor_dlkm/lib/modules/ccci_dpmaif.ko` stock
`4c4f866ed60ab7f1003b1fe2a4d7cef6978641441826d4f78e44f76a26936ab1`.

- Pada DT gabungan, `/soc/dpmaif@10014000` memilih `net-spd-ver=5`
  dan `icc-mdspd-bw`, dari NETSYS (36) ke DDR EMI (0). Kedua
  `required-opps` mengarah ke nilai `opp-peak-KBps` 40.800.000 dan
  35.200.000. Nilai itu menyatakan bandwidth DRAM.
- Tabel `s_ul_dvfs_tbl_v5` memuat dua entri 64 byte. Pada ambang
  450.000.000 bit/detik, level DRAM adalah 1. Ketiga entri
  `s_dl_dvfs_tbl_v5` memakai level -1.
- Pada `mtk_ccci_qos_dram_update`, relokasi `.text+0x186a0` dan
  `+0x186e4` memanggil `dvfsrc_get_required_opp_peak_bw` dengan indeks
  0 dan 1. Hasilnya diteruskan sebagai argumen ketiga `icc_set_bw`
  pada `+0x186b4` dan `+0x186f8`. Jalur pelepasan di `+0x186d0`
  meneruskan nol.

## Ulangi komparasi di server lain

Siapkan Bash, Git, Python 3, `sha256sum`, `dtc`, `fdtoverlay` dan `diff`.
Contoh TCPC juga memerlukan `readelf` dan `llvm-objdump` untuk AArch64.
Pilih direktori kerja baru di luar checkout manifest. Contoh mengambil
metadata Git dan blob yang dibaca saja. Gunakan akses GitLab yang sesuai
jika server meminta autentikasi.

Ambil berkas dump lewat Git. GitLab membatasi unduhan `/-/raw/` dan dapat
membalas HTTP 429 dengan jeda satu jam setelah beberapa berkas. Untuk
banyak modul, gunakan sparse checkout agar blob terambil sekaligus.
Seluruh modul dan DTS SP09 memakai sekitar 150 MB.

```bash
set -euo pipefail
base=https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871
ambil_dump() {
    local id=$1 url=$2 sha=$3
    git clone --filter=blob:none --depth=1 --no-checkout "$url" "$id"
    if ! git -C "$id" rev-parse --verify --quiet "$sha^{commit}" >/dev/null; then
        git -C "$id" fetch --depth=1 origin "$sha"
    fi
    git -C "$id" ls-tree -r --name-only "$sha" | grep -E '\.ko$' > "$id.modules"
    git -C "$id" show "$sha:vendor_boot/dtb.img" > "$id.dtb.img"
    git -C "$id" show "$sha:dtbo.img" > "$id.dtbo.img"
    sha256sum "$id.dtb.img" "$id.dtbo.img"
}
ambil_dump SP20 "${base}_old.git" 4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1
ambil_dump SP09 "$base.git" e0501d9ba7213807b83b3f5963156d49d2792310
wc -l SP20.modules SP09.modules
diff -u SP20.modules SP09.modules || test "$?" -eq 1
```

Untuk mengambil seluruh modul dan DTS SP09 ke direktori kerja:

```bash
git -C SP09 sparse-checkout set --no-cone '/*_dlkm/lib/modules/' \
    '/vendor_boot/ramdisk/lib/modules/' '/vendor_bootdts/' '/dtbodts/'
git -C SP09 checkout --detach e0501d9ba7213807b83b3f5963156d49d2792310
```

Hasil acuan berisi 608 path SP20 dan 610 path SP09. Cocokkan hash SP09
dengan [hash image lengkap](#image-lengkap-165sp09). Hentikan bila berbeda.

### Gabungkan DTB dan DTBO

Lanjutkan di direktori yang sama untuk membandingkan
[perubahan setelah overlay](DT.md#sebelas-path-yang-berubah-setelah-overlay).

```bash
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
from struct import unpack_from

for tag in ("SP20", "SP09"):
    for kind in ("dtb", "dtbo"):
        path = Path(f"{tag}.{kind}.img")
        buf = path.read_bytes()
        magic, total, _, _, count, off, _, version = unpack_from(">8I", buf)
        if (magic, count, version) != (0xd7b7ab1e, 1, 0):
            raise ValueError(path)
        size, start = unpack_from(">II", buf, off)
        if start + size > total or total > len(buf):
            raise ValueError(path)
        if unpack_from(">II", buf, start) != (0xd00dfeed, size):
            raise ValueError(path)
        path.with_suffix("").write_bytes(buf[start:start + size])
PY
for id in SP20 SP09; do
    fdtoverlay -i "$id.dtb" -o "$id.merged" "$id.dtbo"
    dtc -s -I dtb -O dts -o "$id.dts" "$id.merged"
done
diff -u SP20.dts SP09.dts > merged.diff || test "$?" -eq 1
```

Baca `merged.diff` untuk melihat perubahan setelah penerapan overlay.
Kedua dump menghasilkan peringatan `dtc`, termasuk tentang GPIO.
Bandingkan dengan keluaran rilis lain sebelum menilai regresi.

### Periksa modul TCPC

Untuk mengambil satu modul, gunakan SHA dan path pada tautan ELF.
Contoh berikut memeriksa kedua versi TCPC tanpa memuat modul.

```bash
set -euo pipefail
ko=vendor_boot/ramdisk/lib/modules/tcpc_class.ko
git -C SP20 show "4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1:$ko" > SP20.ko
git -C SP09 show "e0501d9ba7213807b83b3f5963156d49d2792310:$ko" > SP09.ko
for id in SP20 SP09; do
    readelf -p .modinfo "$id.ko" | grep -E ' (version|vermagic)='
    llvm-objdump -dr "$id.ko" > "$id.asm"
done
```

Acuan TCPC adalah `2.0.32_MTK` untuk SP20 dan `2.0.34_MTK` untuk SP09.
Simpan hasil ekstraksi, disassembly dan diff di luar repo.
