<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Unduhan referensi X6871

Donor dan dump simpan di luar repo. Cek perilaku bawaan pakai DTB, DTBO, modul stock.
Untuk firmware target 7.3, lihat [dump 165SP09](../7.3/firmware/165SP09/SOURCES.md).

| Sumber | Untuk apa | Catatan |
|---|---|---|
| [Repo modul OPPO Reno12 (MT6896)](https://github.com/oppo-source/android_kernel_modules_oppo_mt6896/tree/oppo/mt6896_b_16.0_reno12), branch `oppo/mt6896_b_16.0_reno12` | Donor driver dan media | Modul donor sudah di repo modul vendor. Build tidak butuh clone terpisah. |
| [Kernel OnePlus Ace (MT6895, 5.10)](https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895/tree/oneplus/mt6895_v_15.0.0_ace), branch `oneplus/mt6895_v_15.0.0_ace` | Donor driver Pixelworks Iris5 (`iris_*.c/.h`). Referensi hook DRM v1 | Acuan porting CMD-mode. Kode terkait di `mediatek_v2/v1/`. |
| [Tarball MT6897 Infinix](https://d1wd32b69guoqm.cloudfront.net/opensource/android15_kernel_modules_and_devicetree_mt6897.tar.gz) dari [Infinix Open Source Center](https://opensource.dev.infinixmobility.com/) | Donor driver Transsion 6.1 | Referensi porting saja. Bukan dasar build. |
| [Dump OPPO PMX110](https://gitlab.com/rama-firmware-dumps/oppo/PMX110) | Pembanding biner modul MediaTek 6.18 | Lihat [analisis modul PMX110](../archive/6.18/PMX110-REFERENCE.md). |
| [Dump firmware stock X6871](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1), branch `X6871-16.3.0.155SP20(OP008PF001AZ)` | Image bawaan, modul `.ko` stock, DTB/DTBO stock | Rollback: pakai firmware bawaan cocok perangkat dan versi sebelumnya. |
| [OrangeFox X6871 k6.18](https://github.com/transsion-custom-recovery-6-12/twrp-device_infinix_Infinix-X6871/releases/download/fox-16.0-k6.18-20261128/OrangeFox-X6871-k6.18-xos16.3.0.155.img) | Base `vendor_boot` 6.18 (jalur 5-image legacy) | Rilis `fox-16.0-k6.18-20261128`, 64 MiB. SHA-256 `3d194830507f4d350caf99f2181aaf4a303dff13271c0082cda67670e6edaa8c`, MD5 `6503f225505f24bb18cd9453ae1abca4`. Policy TWRP beda dari [SELinux Android](../archive/6.18/SELINUX.md). |
