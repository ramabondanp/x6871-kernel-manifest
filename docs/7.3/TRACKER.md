<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Isu dan batas verifikasi 7.3

[Prioritas dan dependensi](PLAN.md) · [Matriks uji](validation/README.md) · [Tahap isu](README.md#memelihara-isu)

Periksa [status kandidat](STATUS.md) dan [bukti uji sebelumnya](STATUS.md#status-uji-perangkat-dan-subsistem)
sebelum menelusuri gejala. [Riwayat teknis](../archive/7.3/TRACKER-HISTORY.md)
menyimpan kutipan log, commit perbaikan dan keputusan sebelumnya.
Kolom tahap mengikuti halaman isu. Arti tiap tahap ada di
[panduan developer](README.md#memelihara-isu).

| ID | Tahap | Gejala atau keputusan |
|---|---|---|
| [GPU-001](subsystems/gpu.md#gpu-001) | Diterapkan | Offset tabel limiter dan frekuensi rata-rata STACK |
| [GPU-002](subsystems/gpu.md#gpu-002) | Dipantau | Respons -1 saat PowerHAL meminta boost |
| [GPU-003](subsystems/gpu.md#gpu-003) | Dipantau | Mali CSF dan pelacakan memori |
| [GPU-004](subsystems/gpu.md#gpu-004) | Diterapkan (bukti host) | Perbaikan Mali CSF dari ARM r56p0 |
| [THERM-001](subsystems/thermal.md#therm-001) | Diselidiki | Throttling GPU otomatis saat baterai panas |
| [THERM-002](subsystems/thermal.md#therm-002) | Diterapkan (bukti host) | Zona `apu2` membaca sensor yang salah |
| [FPSGO-001](subsystems/fpsgo.md#fpsgo-001) | Dipantau | CPU tidak diatur per frame saat bermain game |
| [FPSGO-002](subsystems/fpsgo.md#fpsgo-002) | Dipantau | Target FPS mengikuti layar, bukan setelan game |
| [VGO-001](validation/regression.md#vgo-001) | Diterapkan | Batas laju adaptif untuk mode hemat daya VideoGo |
| [DISP-001](subsystems/display.md#disp-001) | Diselidiki | Present fence DRM v1 |
| [DISP-002](subsystems/display.md#disp-002) | Diterapkan | Penantian daya DRM dan submit MML |
| [DISP-003](subsystems/display.md#disp-003) | Diterapkan | AOD gelap dan layar sulit dibangunkan |
| [DISP-004](subsystems/display.md#disp-004) | Diterapkan | AOD terlalu redup |
| [DISP-005](subsystems/display.md#disp-005) | Diselidiki | Garis atau gambar bergeser saat pengisian |
| [DISP-006](subsystems/display.md#disp-006) | Terbuka | Warna hijau saat redup atau batas warna di tengah |
| [DISP-007](subsystems/display.md#disp-007) | Diterapkan | Inisialisasi panel, dimming dan pemulihan kecerahan |
| [DISP-008](subsystems/display.md#disp-008) | Dipantau | Video lanskap dan underflow OVL |
| [DISP-009](subsystems/display.md#disp-009) | Diselidiki | Timeout fence Codec2 |
| [DISP-010](subsystems/display.md#disp-010) | Diterapkan | Selisih DRM v1 terhadap modul stock 165SP09 |
| [DISP-011](subsystems/display.md#disp-011) | Diterapkan | Pembacaan layar untuk sensor cahaya terlalu sering |
| [DISP-012](subsystems/display.md#disp-012) | Selesai | Mode 40 Hz berjalan di sekitar 46 Hz |
| [DISP-013](subsystems/display.md#disp-013) | Diselidiki | Underflow layar di awal boot |
| [DISP-014](subsystems/display.md#disp-014) | Diterapkan | Node HBM untuk sidik jari di ROM AOSP |
| [DISP-015](subsystems/display.md#disp-015) | Selesai | Layar abu-abu saat Iris5 aktif |
| [DISP-016](subsystems/display.md#disp-016) | Dipantau | Frame gen (MEMC) Iris5 tidak pernah jalan |
| [TOUCH-001](subsystems/touch.md#touch-001) | Diterapkan | Selisih driver sentuh terhadap modul stock 165SP09 |
| [CAM-001](subsystems/camera.md#cam-001) | Diterapkan | Pembacaan suhu S5KHM6SX |
| [CAM-002](subsystems/camera.md#cam-002) | Diterapkan | Pemulihan resource JPEG |
| [CAM-003](subsystems/camera.md#cam-003) | Dipantau | Hang saat pergantian mode |
| [CAM-004](subsystems/camera.md#cam-004) | Selesai | Foto malam hitam setelah pemrosesan |
| [CAM-005](subsystems/camera.md#cam-005) | Diterapkan | Eksposur panjang S5KHM6SX terpotong |
| [CAM-006](subsystems/camera.md#cam-006) | Diterapkan | Setelan sensor berbeda dari stock |
| [CAM-007](subsystems/camera.md#cam-007) | Diterapkan | Arus senter tidak mengikuti stock |
| [CAM-008](subsystems/camera.md#cam-008) | Selesai | Buffer kamera dilepas dua kali saat stream berhenti |
| [CAM-009](subsystems/camera.md#cam-009) | Diterapkan (bukti host) | Ukuran gambar melebihi buffer saat buffer disiapkan |
| [SENSOR-001](subsystems/sensor.md#sensor-001) | Diterapkan | Kegagalan alokasi memori di driver sensor |
| [SENSOR-002](subsystems/sensor.md#sensor-002) | Dipantau | Sensor cahaya terbaca 0 karena kalibrasi kosong |
| [AUDIO-001](subsystems/audio.md#audio-001) | Diterapkan | Headset USB-C analog tidak terdeteksi |
| [AUDIO-002](subsystems/audio.md#audio-002) | Diterapkan | Bit daya DAC tertinggal setelah earpiece dimatikan |
| [AUDIO-003](subsystems/audio.md#audio-003) | Diterapkan | Laju rekam dan pemulihan transfer kontrol USB Audio |
| [MD-001](subsystems/connectivity.md#md-001) | Diterapkan | Permintaan bandwidth DRAM modem saat uplink tinggi |
| [WLAN-001](subsystems/connectivity.md#wlan-001) | Diterapkan | Penerimaan paket Wi-Fi tidak memakai NAPI threaded |
| [WLAN-002](subsystems/connectivity.md#wlan-002) | Ditunda | Mode dua pita Wi-Fi berbeda dari stock |
| [WLAN-003](subsystems/connectivity.md#wlan-003) | Diterapkan | Memori NAPI tidak dilepas saat driver Wi-Fi dilepas |
| [WLAN-004](subsystems/connectivity.md#wlan-004) | Diterapkan | Pemulihan Wi-Fi tanpa semaphore conninfra |
| [BT-001](subsystems/connectivity.md#bt-001) | Diterapkan | Pemulihan Bluetooth tanpa semaphore conninfra |
| [CHG-001](subsystems/charging.md#chg-001) | Diterapkan | Penolakan suspend oleh MT6375 |
| [CHG-002](subsystems/charging.md#chg-002) | Diterapkan | Kontrak USB-PD, PE5 dan pelepasan TCPC |
| [CHG-003](subsystems/charging.md#chg-003) | Diterapkan | Pemadaman setelah charger dicabut saat ponsel mati |
| [CHG-004](subsystems/charging.md#chg-004) | Diterapkan | Bypass charging tetap mengisi baterai |
| [CHG-005](subsystems/charging.md#chg-005) | Diterapkan (bukti host) | Panjang pesan netlink baterai tidak diperiksa |
| [CHG-006](subsystems/charging.md#chg-006) | Diterapkan (bukti host) | Data belum tersimpan saat daya dimatikan karena baterai habis |
| [SCHED-001](subsystems/scheduler.md#sched-001) | Diterapkan (bukti host) | Transsion UX dan SET_TARGET |
| [SCHED-005](subsystems/scheduler.md#sched-005) | Diterapkan (manfaat belum terbukti) | Pemindahan tugas UX yang mengantre |
| [SCHED-004](subsystems/scheduler.md#sched-004) | Diterapkan (bukti host) | Kesetaraan `sugov_ext` dan wakeup sinkron dengan schedutil |
| [SCHED-003](subsystems/scheduler.md#sched-003) | Diterapkan | Ambang beban saat scroll dan permintaan CPU SBE |
| [SCHED-002](subsystems/scheduler.md#sched-002) | Dipantau | D9, respons governor dan migrasi task |
| [SCHED-006](subsystems/scheduler.md#sched-006) | Diterapkan (bukti host) | Jam antrean dianggap basi saat CPU dijeda |
| [BINDER-001](subsystems/binder.md#binder-001) | Diterapkan (bukti host) | Pewarisan dan pelepasan tag sementara |
| [MEM-001](subsystems/memory.md#mem-001) | Dipantau | Kegagalan alokasi tabel swap |
| [MEM-002](subsystems/memory.md#mem-002) | Dipantau | MGLRU, folio besar dan SLUB |
| [BOOT-001](validation/boot.md#boot-001) | Dipantau | Bootloop VINTF Android 16 |
| [BOOT-002](validation/boot.md#boot-002) | Dipantau | Sentuhan atau haptic recovery |
| [BOOT-003](validation/boot.md#boot-003) | Dipantau | HP tersendat setelah boot |
| [VFS-001](subsystems/nomount.md#vfs-001) | Diterapkan (bukti host) | Risiko lookup, reboot dan teardown NoMount |
| [WQ-001](validation/regression.md#wq-001) | Dipantau | Peringatan workqueue |
| [PM-001](validation/regression.md#pm-001) | Dipantau | Daya dan alokasi saat probe kamera |
| [PM-002](validation/regression.md#pm-002) | Diterapkan (bukti host) | SoC tidak mencapai tidur dalam saat suspend |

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

Tinjau tiga integrasi pertama bersama pengelola [Single Boot](../../profiles/7.3/patches/single-boot/README.md).
Untuk Kbuild, periksa [pin fork](STATUS.md#fork-common) dan hasil uji
pelepasan di [kbuild.md](subsystems/kbuild.md). Simpan bukti regresi
per varian di [status](STATUS.md).

| Patch | Cakupan dan syarat pelepasan |
|---|---|
| [Loader dan trigger](../../profiles/7.3/patches/single-boot/README.md#1-loaderpatch) | Lepas perubahan urutan initramfs saat platform menempatkan lapisan modul terakhir. Lepas loader dan trigger bersama saat init stock dapat memuat kedua fase dari set modul yang sama. |
| [netbpfload](../../profiles/7.3/patches/single-boot/netbpfload-uname-compat.patch) | Android 17 menolak kombinasi versi Tethering APEX dan kernel. Penyesuaian `uname` terbatas pada `netbpfload` dan `netd` dengan euid 0. Lepas ketika ROM Android 18 (27Q2+) atau APEX mendukung 7.3. |
| [SELinux firmware](../../profiles/7.3/patches/single-boot/selinux-firmware-load-compat.patch) | Pengecualian Single Boot terbatas pada pemuatan firmware. Lepas ketika policy dan konteks vendor mengizinkan `firmware_load` saat enforcing. |
| [Kbuild](subsystems/kbuild.md) | Tinjau serialisasi `scripts_unifdef` setiap kali pin common berubah. Ikuti syarat pelepasan di [kbuild.md](subsystems/kbuild.md). |

[Catatan bringup M6](../archive/7.3/TRACKER-HISTORY.md#2-blocker-bringup-yang-sudah-diselesaikan-m61m62)
memuat penyebab kegagalan boot dan pemuatan firmware. Untuk pengujian
lebih luas gunakan [checklist M7–M8](../archive/7.3/TRACKER-HISTORY.md#4-known-limitation--cakupan-uji-m7m8)
dan [kriteria promosi](PLAN.md#menjadikan-73-profil-utama).

## Rujukan menurut judul lama

Kedua judul berikut dipertahankan untuk tautan dari arsip. Gunakan ID pada
[indeks isu](#x6871--isu-dan-batas-verifikasi-73) untuk laporan baru.

### Alokasi tabel swap

[Memori, swap dan SLUB · MEM-001](subsystems/memory.md#mem-001)

### Scheduler dan DVFS

[Scheduler dan DVFS · SCHED-002](subsystems/scheduler.md#sched-002)
