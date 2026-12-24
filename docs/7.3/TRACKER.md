<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Isu dan batas verifikasi 7.3

[Prioritas dan dependensi](PLAN.md) · [Matriks uji](validation/README.md) · [Tahap isu](README.md#memelihara-isu)

Periksa [status kandidat](STATUS.md) dan [bukti uji sebelumnya](STATUS.md#status-uji-perangkat-dan-subsistem)
sebelum menelusuri gejala. [Riwayat teknis](../archive/7.3/TRACKER-HISTORY.md)
menyimpan kutipan log, commit perbaikan dan keputusan sebelumnya.

| ID | Gejala atau keputusan |
|---|---|
| [GPU-001](subsystems/gpu.md#gpu-001) | Offset tabel limiter dan frekuensi rata-rata STACK |
| [GPU-002](subsystems/gpu.md#gpu-002) | Respons -1 saat PowerHAL meminta boost |
| [GPU-003](subsystems/gpu.md#gpu-003) | Mali CSF dan pelacakan memori |
| [THERM-001](subsystems/thermal.md#therm-001) | Throttling GPU otomatis saat baterai panas |
| [DISP-001](subsystems/display.md#disp-001) | Present fence DRM v1 |
| [DISP-002](subsystems/display.md#disp-002) | Penantian daya DRM dan submit MML |
| [DISP-003](subsystems/display.md#disp-003) | AOD gelap dan layar sulit dibangunkan |
| [DISP-004](subsystems/display.md#disp-004) | AOD terlalu redup |
| [DISP-005](subsystems/display.md#disp-005) | Garis atau gambar bergeser saat pengisian |
| [DISP-006](subsystems/display.md#disp-006) | Warna hijau saat redup atau batas warna di tengah |
| [DISP-007](subsystems/display.md#disp-007) | Inisialisasi panel, dimming dan pemulihan kecerahan |
| [DISP-008](subsystems/display.md#disp-008) | Video lanskap dan underflow OVL |
| [DISP-009](subsystems/display.md#disp-009) | Timeout fence Codec2 |
| [CAM-001](subsystems/camera.md#cam-001) | Pembacaan suhu S5KHM6SX |
| [CAM-002](subsystems/camera.md#cam-002) | Pemulihan resource JPEG |
| [CAM-003](subsystems/camera.md#cam-003) | Hang saat pergantian mode |
| [CAM-004](subsystems/camera.md#cam-004) | Foto malam hitam setelah pemrosesan |
| [CHG-001](subsystems/charging.md#chg-001) | Penolakan suspend oleh MT6375 |
| [CHG-002](subsystems/charging.md#chg-002) | Kontrak USB-PD, PE5 dan pelepasan TCPC |
| [SCHED-001](subsystems/scheduler.md#sched-001) | Transsion UX dan SET_TARGET |
| [SCHED-002](subsystems/scheduler.md#sched-002) | D9, respons governor dan migrasi task |
| [BINDER-001](subsystems/binder.md#binder-001) | Pewarisan dan pelepasan tag sementara |
| [MEM-001](subsystems/memory.md#mem-001) | Kegagalan alokasi tabel swap |
| [MEM-002](subsystems/memory.md#mem-002) | MGLRU, folio besar dan SLUB |
| [BOOT-001](validation/boot.md#boot-001) | Bootloop VINTF Android 16 |
| [BOOT-002](validation/boot.md#boot-002) | Sentuhan atau haptic recovery |
| [VFS-001](subsystems/nomount.md#vfs-001) | Risiko lookup, reboot dan teardown NoMount |
| [WQ-001](validation/regression.md#wq-001) | Peringatan workqueue |
| [PM-001](validation/regression.md#pm-001) | Daya dan alokasi saat probe kamera |

## Audit modul SP09.6–7

Audit lanjutan menemukan perbedaan layout GPUEB. Lihat
[status verifikasi](validation/history/drivers.md#gpu-thermal-dan-scheduler-sp096) sebelum
menilai pembatasan GPU di perangkat.

- [Keputusan GPU](subsystems/gpu.md#gpu-001), [thermal](subsystems/thermal.md#therm-001) dan [scheduler](subsystems/scheduler.md#sched-002)
- [Penyimpanan dan urutan pemuatan](firmware/165SP09/MODULES.md#penyimpanan-dan-urutan-pemuatan), [konektivitas](firmware/165SP09/MODULES.md#konektivitas-dan-modul-lain) dan [batas uji](validation/history/drivers.md#boot-penyimpanan-dan-konektivitas-sp097)

## Regresi lain yang perlu dipantau

Untuk [workqueue](validation/regression.md#wq-001) dan [daya](validation/regression.md#pm-001), catat waktu,
proses, beban dan jalur pemicu. Untuk masalah recovery, lihat
[pemeriksaan input dan firmware](validation/boot.md#boot-002).

## Bootloop VINTF Android 16

Lihat [Diagnosis VINTF](validation/boot.md#boot-001).

## Patch kompatibilitas sementara

Tinjau empat integrasi pertama bersama pengelola [Single Boot](../../experiment/7.3/patches/single-boot/README.md).
Untuk Kbuild, periksa [pin fork](STATUS.md#fork-common) dan hasil uji
pelepasan di [kbuild.md](subsystems/kbuild.md). Simpan bukti regresi
per varian di [status](STATUS.md).

| Patch | Cakupan dan syarat pelepasan |
|---|---|
| [Loader dan trigger](../../experiment/7.3/patches/single-boot/README.md#1-loaderpatch) | Lepas perubahan urutan initramfs saat platform menempatkan lapisan modul terakhir. Lepas loader dan trigger bersama saat init stock dapat memuat kedua fase dari set modul yang sama. |
| [netbpfload](../../experiment/7.3/patches/single-boot/netbpfload-uname-compat.patch) | Android 17 menolak kombinasi versi Tethering APEX dan kernel. Penyesuaian `uname` terbatas pada `netbpfload` dan `netd` dengan euid 0. Lepas ketika ROM Android 18 (27Q2+) atau APEX mendukung 7.3. |
| [SELinux firmware](../../experiment/7.3/patches/single-boot/selinux-firmware-load-compat.patch) | Pengecualian Single Boot terbatas pada pemuatan firmware. Lepas ketika policy dan konteks vendor mengizinkan `firmware_load` saat enforcing. |
| [VINTF](validation/boot.md#bootloop-vintf-android-16) | Lepas penyesuaian `uname` untuk `ActivityManager` setelah semua ROM target mendukung pemetaan GKI 18 dan berhasil boot dengan `single_boot.vintf_uname_compat=0`. |
| [Kbuild](subsystems/kbuild.md) | Tinjau serialisasi `scripts_unifdef` setiap kali pin common berubah. Ikuti syarat pelepasan di [kbuild.md](subsystems/kbuild.md). |

[Catatan bringup M6](../archive/7.3/TRACKER-HISTORY.md#2-blocker-bringup-yang-sudah-diselesaikan-m61m62)
memuat penyebab kegagalan boot dan pemuatan firmware. Untuk pengujian
lebih luas gunakan [checklist M7–M8](../archive/7.3/TRACKER-HISTORY.md#4-known-limitation--cakupan-uji-m7m8)
dan [kriteria promosi](PLAN.md#promosi-setelah-m8).

## Rujukan menurut judul lama

Kedua judul berikut dipertahankan untuk tautan dari arsip. Gunakan ID pada
[indeks isu](#x6871--isu-dan-batas-verifikasi-73) untuk laporan baru.

### Alokasi tabel swap

[Memori, swap dan SLUB · MEM-001](subsystems/memory.md#mem-001)

### Scheduler dan DVFS

[Scheduler dan DVFS · SCHED-002](subsystems/scheduler.md#sched-002)
