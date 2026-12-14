<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana pembaruan MTK common X6871 di Linux 7.3

Keputusan 14 Desember 2026 · **D1–D6 belum dimulai**

Semua perubahan dari donor Samsung MT6835 dikembangkan dan diuji **di 7.3
terlebih dahulu**. Selama D1–D6, cabang stabil 6.18-lts hanya menjadi
pembanding. Setelah seluruh tahap selesai, kita bisa mempertimbangkan
backport per perubahan. Tidak ada backport otomatis.

**Langkah pertama** adalah menguji perilaku pembacaan procfs LPM pada
X6871 sebelum mengubah iterator. Pisahkan uji baterai dan audio dari uji
LPM agar dampak setiap perubahan bisa ditelusuri.

## Peta kerja

D1–D6 mengelompokkan pekerjaan donor untuk mendukung
[M7–M8](PLAN.md). Setiap tahap
dapat selesai dengan keputusan mempertahankan implementasi lokal.

| Tahap | Fokus | Bukti yang menentukan keputusan |
|---|---|---|
| [D1](#d1-perbaikan-driver-umum) | LPM, baterai, Audio IPI, SensorHub | Perilaku yang dikoreksi bisa ditunjukkan pada jalur X6871 |
| [D2](#d2-konektivitas) | Conninfra, Bluetooth, GPS, WLAN | Koneksi, transfer dan pemulihan setelah suspend tetap berfungsi |
| [D3](#d3-daya-dan-performa) | ADSP, GPUEB, FPSGO, CPUFreq | Manfaat terukur tanpa regresi latensi, daya atau suhu |
| [D4](#d4-scheduler-task-turbo-dan-vip) | Scheduler, Task Turbo, VIP | Kebijakan punya pemakai nyata dan lolos uji scheduler serta Binder |
| [D5](#d5-display-video-dan-kamera) | DRM, MML, VCodec, kamera | Fungsi panel, Iris5, kamera dan codec terjaga |
| [D6](#d6-evaluasi-mali-a17) | Mali A17 | Ada bukti kompatibilitas dengan firmware dan driver ruang pengguna |

## Acuan perbandingan

| Komponen | Revisi awal |
|---|---|
| Donor privat Samsung A15x, MT6835, Linux 6.18.21 | `ramabondanp/samsung-mt6835-kernel-6.18` di `aef3e66c196f` |
| Manifest dan GKI 7.3 | `77338c0edafb` dan `f737500ce56a` |
| Device dan vendor 7.3 | `e93d6f1d083c` dan `373c51c28a58` |
| Device dan vendor 6.18 | `a1c44ef086a3` dan `277ebdd3672a` |

Bandingkan `kernel/kernel_device_modules-6.18/` dan
`vendor/mediatek/kernel_modules/` donor dengan kedua repo modul lokal.
Gunakan [full.lock](../../experiment/7.3/full.lock) untuk menetapkan revisi
aktual sebelum setiap tahap. Pertahankan DTB/DTBO, firmware SP20, antarmuka
ruang pengguna dan perilaku stock X6871 sebagai acuan.

Dari 2.121 file C yang terpetakan ke 403 modul OOT pada build awal 7.3,
1.016 memiliki isi sama di kedua cabang lokal dan berbeda dari donor.
Mulai pemeriksaan dari kelompok ini. Untuk 151 file yang berbeda di ketiga
versi, pisahkan perubahan MTK, penyesuaian Transsion dan adaptasi API 7.3.
Periksa juga header, konfigurasi, pemanggil dan jalur runtime. File yang
ikut dikompilasi belum tentu dipakai pada perangkat.

## D1 Perbaikan driver umum

| Urutan | Kandidat | Perubahan yang ditinjau dan uji penerimaan |
|---|---|---|
| 1 | `mtk-lpm-legacy.ko` · `mtk_lp_sysfs_procfs.c` | Periksa kemajuan posisi pada `.next` terakhir. Bandingkan pembacaan pendek, EOF, seek dan pembacaan ulang sesudah resume. Pertahankan isi node. |
| 2 | `mt6375-battery.ko` · `mtk_battery_coulomb_service.c` | Evaluasi pembacaan ulang coulomb setelah callback melepas dan mengambil mutex. Bandingkan ambang kedua arah, interrupt, SOC dan arus selama pengisian, pelepasan beban dan resume. Pertahankan kalibrasi Transsion. |
| 3 | `audio_ipi.ko` · `audio_ipi_dma.c` | Uji perhitungan indeks dan ruang ring buffer saat kosong, penuh, melingkar dan tersisa satu frame. Pertahankan layout memori DSP. Uji rekam, putar, panggilan dan pergantian rute audio. |
| 4 | `sensorhub.ko` · `ready.c` | Tinjau pemindahan reset SCP ke luar spinlock. Pastikan ACK atau STOP yang tiba setelah keputusan pemulihan tidak menyebabkan reset yang sudah tidak diperlukan. Uji timeout, resume dan OIS. |
| 5 | `sensorhub.ko` · `sensor_list.c` | Pastikan node SCP stock mengaktifkan `scp-dram-region` dan pemanggil memakai daftar v2 sebelum menilai pengelolaan buffer. Jika hanya v1 yang aktif, catat dan lewati. |

Pertahankan `tran_sensor.c`, ID sensor Transsion, pelacakan ACK dan
perubahan workqueue 7.3 pada SensorHub serta `trace_mmstat`.

## D2 Konektivitas

1. Mulai dari `conninfra.ko`. Lima dari 35 path donor bernama MT6895
   berbeda. Pisahkan perbaikan diagnostik `mt6895_consys_reg.c` dari
   perubahan tipe hasil remap EMI di `mt6895_pos*`. Periksa typedef
   `emi_mng.h`, seluruh implementasi yang ditautkan dan KCFI bersama.
2. Uji Bluetooth dan GPS secara terpisah, lalu uji pemakaian bersamaan
   dengan Wi-Fi. Periksa pairing, streaming audio, waktu memperoleh posisi
   dan koneksi kembali setelah suspend.
3. Tinjau WLAN Gen4m terakhir. Dari 180 sumber lokal terpetakan, 139
   berbeda dari donor pada kedua cabang lokal dan dua tidak memiliki
   padanan path donor. Pertahankan NVRAM, firmware dan HAL X6871. Bandingkan
   asosiasi, transfer dua arah, hotspot, P2P dan WoWLAN.

## D3 Daya dan performa

- **ADSP dan GPUEB.** Cocokkan jumlah core dan urutan reset ADSP sebelum
  mengubah syarat sinkronisasi waktu. Untuk GPUEB, periksa pemanggil
  `gpueb_timesync_update` pada platform aktif. Pisahkan perubahan penguncian
  dari perubahan tipe hasil init. Uji resume audio dan beban GPU berulang.
- **FPSGO.** Bandingkan distribusi waktu frame dan wakeup pada beban sama.
  Periksa urutan kerja lintas CPU sebelum mengganti single-thread workqueue.
  Nilai `max_active = 1` saja tidak menjamin serialisasi global.
- **CPUFreq dan DVFS.** Verifikasi satuan frekuensi, tabel OPP dan dependensi
  firmware. Bandingkan respons beban, daya idle, suhu dan throttling.
  Pertahankan binding DT dan batas daya stock.

## D4 Scheduler, Task Turbo dan VIP

Dari 47 nama registrasi hook langsung pada direktori scheduler donor, 45
ditemukan di ekspor tracepoint 7.3 awal. Periksa prototipe, konteks lock,
urutan pemanggilan dan konfigurasi sebelum mengadopsi kebijakan baru.

| Hook yang berbeda | Keputusan awal |
|---|---|
| `android_rvh_update_deadline` | Donor memakai `mtk_scenario_policy/src/camera_policy.c`. Tinjau bila pemicu kebijakan kamera tersedia dan ada bukti masalah latensi. Ukur dampak terhadap EEVDF dan preemption. |
| `android_vh_dump_throttled_rt_tasks` | Lewati selama `CONFIG_RT_GROUP_SCHED` nonaktif. |

Evaluasi `sched_hook_ctrl`, `sched_knob_ctrl`, HAL dan `gear_hint` beserta
konsumen masing-masing. Pertahankan hook Rust Binder, urutan registrasi
dan cleanup Task Turbo serta VIP lokal. Jalankan uji M7 untuk CPU pause,
NOHZ, migrasi, PELT 1/2/4, VIP, transaksi Binder dan freeze/thaw.
Jika perlu mengubah GKI, periksa AOSP Gerrit dan ikuti
[aturan seri patch](BUILD.md#seri-patch-dan-pembaruan-pin).

## D5 Display, video dan kamera

Pisahkan perubahan framebuffer dan fence DRM dari perubahan MML, codec
dan framework kamera. Pertahankan jalur DDP, panel, Iris5, sensor,
EEPROM dan kalibrasi X6871. Uji perubahan refresh rate, layar mati/nyala,
pemutaran dan perekaman video, pergantian kamera, fokus dan OIS.
Verifikasi kompatibilitas ioctl dengan HAL stock sebelum menerima perubahan.

## D6 Evaluasi Mali A17

Header CSF lokal `a16w` menyatakan UK API 1.38, sedangkan donor `a17`
menyatakan 1.39. Pertahankan A16w selama kompatibilitas ioctl, firmware
CSF dan blob ruang pengguna belum terbukti. Jika bukti memadai, uji A17
dalam build 7.3 terpisah dengan beban grafis, suspend/resume dan pemantauan
suhu. Menutup D6 dengan mempertahankan A16w adalah hasil yang sah.

## Kriteria selesai dan keputusan backport

1. **Sebelum port**, catat pin, pemanggil aktif, kondisi pemicu, hasil
   pembanding dan cara mengulang uji. Gunakan varian Single Boot dan
   firmware yang sama. Pisahkan satu perubahan perilaku per commit.
2. **Untuk setiap checkpoint yang mengubah kode**, ikuti
   [alur modul](../../experiment/7.3/MODULES.md), perbarui pin dan tree,
   lalu periksa build full, modpost, dependensi, CRC, layout, KCFI serta
   paket boot dan recovery. Wajib lulus
   [ABI lokal 8/8](BUILD.md#verifikasi-lokal-m54) sebelum uji perangkat.
   Jangan mengubah acuan ABI untuk meloloskan kandidat.
3. **Setelah uji**, catat bukti dan alasan keputusan di
   [TRACKER.md](TRACKER.md) serta hasil perangkat di [STATUS.md](STATUS.md).
   Terima hanya perubahan yang manfaatnya terbukti tanpa regresi. Batalkan
   perubahan yang gagal. Kandidat yang menunggu bukti tetap terbuka sampai
   ada keputusan eksplisit untuk menerima atau melewatinya.
4. **Sesudah semua D1–D6 ditutup**, ulangi
   [build independen bersih](BUILD.md#build-independen-m56) untuk seri
   akhir dan verifikasi regresi gabungan. Ikuti [PLAN.md](PLAN.md) untuk
   syarat stabilisasi dan rilis publik.
5. **Baru setelah itu**, pertimbangkan backport ke 6.18-lts. Pilih per
   commit berdasarkan kebutuhan nyata pada cabang stabil, dependensi dan
   risiko. Jika disetujui, adaptasikan terhadap API 6.18 dan jalankan
   build, audit ABI dan uji perangkat 6.18 secara terpisah.
