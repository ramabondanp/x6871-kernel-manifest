<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Diagnosis regresi X6871 pada Linux 6.18

Mulai dari [identitas image dan cakupan uji](STATUS.md#image-rujukan).
Catat varian, hash partisi aktif, revisi modul, pemicu dan waktu kejadian
sebelum membandingkan log. Gunakan [checklist regresi](../guides/FLASH-AND-TEST.md#5-checklist-regresi)
saat ada gejala yang bisa diamati.

## Boot dan pemuatan modul

| Gejala | Pemeriksaan pertama |
|---|---|
| Boot berhenti setelah ganti kernel | Cocokkan set image dan generasi KMI. Periksa [modul pertama yang gagal](../guides/FLASH-AND-TEST.md#ketika-modul-gagal-dimuat), `vermagic`, CRC dan tanda tangan. |
| Recovery kehilangan sentuh atau getar | Bandingkan hasil ekspansi `modules.load.recovery` dengan staging. Pastikan modul Goodix dan haptic tersedia beserta dependensinya. Recovery tidak menjalankan pemicu DLKM. |
| Wi-Fi atau Bluetooth baru bekerja setelah reboot | Periksa [waktu mulai Fase 2](SINGLE-BOOT.md#urutan-pemuatan-modul), mount `/vendor`, pembacaan `conninfra.cfg` dan [denial firmware](../guides/SELINUX-6.18.md#gejala). |
| Ponsel boot tetapi ada modul yang hilang | Periksa urutan daftar muat setelah ekspansi, isi `modules.dep` dan jumlah modul yang gagal di tiap fase. Cocokkan dengan [komposisi build](STATUS.md#komposisi-dan-verifikasi). |

### Hang tanpa panic

Pada 29 November 2026 sistem berhenti setelah 39 menit 22 detik.
Reset manual terjadi sebelum batas waktu `hang_detect`. Bukti yang ada
belum memastikan penyebabnya.

Jika gejala berulang, ikuti [pengambilan bukti sebelum reset](../guides/FLASH-AND-TEST.md#kalau-sistem-hang-tanpa-panic).
Catat waktu `HANG_KICK` terakhir, alasan reboot dan kondisi saat hang.
[Analisis scheduler dan Task Turbo](../archive/6.18/TRACKER-HISTORY.md#510-stabilitas-hang-senyap-29-november-2026)
mencakup urutan kunci rwsem, `sched_delayed`, referensi VIP dan
migrasi task saat penghentian CPU.

## Layar, sensor dan kamera

| Gejala | Bukti yang membedakan penyebab |
|---|---|
| Separuh layar berubah warna | Catat sisi layar, boot dari TWRP atau Android dan efek satu siklus layar mati/nyala. Periksa [reset panel dan kedua jalur C3D](../archive/6.18/TRACKER-HISTORY.md#59-display-c3d-dual-pipe-layar-setengah-hijaubiru-intermiten). |
| Gangguan singkat pada animasi boot | Cocokkan urutan preload I2C, mode ABYP, timeout CMDQ dan log HAL dengan [analisis Iris5](../archive/6.18/IRIS-RE.md). |
| Laju sentuh turun setelah layar bangun | Bandingkan interval `SYN_REPORT` dan nilai `report_rate_switch` sebelum dan sesudah resume. Lihat [pengukuran Goodix](../archive/6.18/TRACKER-HISTORY.md#58-touch-gt9916_common--adaptive-ts--dynamic-report-rate-tppolldrv-dan-charger-anti-noise). |
| ALS berubah saat layar mati atau AOD | Cocokkan kecerahan, kanal RGB di `/proc/rgb_screeninfo` dan penghitung CWB. Lihat [kontrak SensorHub dan SCP](../archive/6.18/SENSORHUB-RE.md). |
| Kalibrasi hilang setelah SCP dimulai ulang | Bandingkan `nv_store` dan `nv_restore` di `/proc/tran_sensor_stats`. Konfirmasi pemulihan blok NV di log dan periksa `/proc/hf_manager_stats`. [Bukti SensorHub](../archive/6.18/TRACKER-HISTORY.md#511-sensorhub-transsion--hasil-uji-live-dan-gap-porting) mencakup juga proximity dan OIS. |
| Hasil foto sesekali hitam | Ambil `dmesg` dan `logcat` segera setelah pemotretan. Bedakan kegagalan sensor `s5khm6sx` dari sinkronisasi buffer [MML sebelum pemrosesan akhir](../archive/6.18/TRACKER-HISTORY.md#515-foto-post-processing-intermiten-hitam-s5khm6sx_mipi_raw--mtk-mml). |

## Pengisian daya

- **TFCP 45 W.** Konfirmasi model adaptor dan kabel, lalu periksa handshake
  RFC serta jenis USB. [Urutan negosiasi TFCP](../archive/6.18/TRACKER-HISTORY.md#513-supercharge-tfcprfc-45w-gagal-terdeteksi--pengisian-lambat)
  berbeda dari PD/PPS.
- **PD/PPS.** Catat suhu papan, `chg_speed`, batas arus dan mode layanan
  pengisian. Periksa [pemilihan tabel thermal oleh mode MID](../archive/6.18/TRACKER-HISTORY.md#514-pengisian-pdpps-adaptor-68-w-terbatas-22-w-chg_speed-mid)
  sebelum menilai daya. Pertahankan batas thermal bawaan.

## Layanan dan kebijakan vendor

### tranhalconfig

Jika `TranFwkHalClient` terus melaporkan `No Binder` dan `audit_lost`
meningkat, periksa layanan `vendor.transsion.hardware.tranhalconfig`,
label layanan dan izin `find` milik `system_server`. Audit ulang setelah
layanan dapat ditemukan karena sebagian denial bisa hilang dari log.
[Kasus ini](../archive/6.18/TRACKER-HISTORY.md#55-tranhalconfig--userspacesepolicy)
terpisah dari [izin kernel untuk membaca firmware](../guides/SELINUX-6.18.md).

### Batas dukungan

| Area | Keputusan dan syarat peninjauan |
|---|---|
| [ADSP](../archive/6.18/TRACKER-HISTORY.md#4-adsp-stock-dtb-disabled-dt-tree-tidak-dipakai) | DTB bawaan menonaktifkan core ADSP. Pertahankan keadaan ini. Periksa [peta perangkat](../hardware/DEVICES.md#perangkat-penting) bila firmware berubah. |
| [Wrapper FPSGO dan trans_sched](../archive/6.18/TRACKER-HISTORY.md#56-fpsgotrans_schedmsync2--module-stock-yang-belum-ada-di-618) | Sumber wrapper bawaan belum tersedia. Bedakan wrapper tersebut dari modul MTK yang sudah dikemas. |
| [TEE dan Widevine](../archive/6.18/TRACKER-HISTORY.md#57-teewidevine--bukan-isu-kernel-dipengaruhi-modul-teesimulator) | Log terdahulu dipengaruhi `TEESimulator`. Reproduksi tanpa modul root tersebut sebelum menyimpulkan ada regresi kernel. |

## Repack lima image

Pada [audit profil DLKM](../archive/6.18/TRACKER-HISTORY.md#517-audit-manifest-patch-dan-profil-x6871),
`elliptic-ultrasound.ko` menerima mode `0644` dan label `vendor_file`
dari aturan bawaan. Fingerprint AVB `odm_dlkm` mengikuti vendor dan
berbeda dari `etc/build.prop` ODM. Jika ada gejala, periksa metadata
image yang dipasang dan log AVB sebelum mengubah template.

Lihat [audit skrip staging](../archive/6.18/TRACKER-HISTORY.md#516-audit-skrip-build-dan-repack-x6871)
untuk masalah urutan muat dan metadata repack. [Riwayat investigasi](../archive/6.18/TRACKER-HISTORY.md#1-ringkasan)
menyimpan bukti crash, video, thermal, audio dan perbaikan lain.
