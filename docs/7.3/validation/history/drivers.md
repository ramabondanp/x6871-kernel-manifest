<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Riwayat uji driver · X6871 7.3

[Indeks riwayat](README.md) · [Build dan boot](builds.md) · [Status pin aktif](../../STATUS.md)

Hasil hanya berlaku pada revisi device dan vendor yang disebut di tiap
bagian. Uji host tidak membuktikan perilaku di perangkat.

## TCPC dan pengisian SP09.3

Device `0dbc39ad6060` mempertahankan `explicit_contract` setelah
Source_Capabilities baru, membersihkan work, notifier baterai, thread,
workqueue dan wakeup TCPC sebelum `device_unregister`, serta melepas semua
port yang telah diakuisisi `rt_pd_manager_remove_helper`.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | **8/8 lokal** lulus untuk pin ini; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Uji host TCPC | `check-tcpc-lifecycle.py` lulus untuk GCC dan Clang: kontrak PD, cleanup idempoten, dan pelepasan parsial `rt_pd_manager`. `check-tcpc-camera.py` lulus untuk GCC dan Clang dengan tabel timer SP09. |
| DT dan PE5 | Verifikasi statis DT gabungan SP09 dan source: `dpm-caps` aktif, source PDO 5 V 0,5/2 A, policy `0x21`, tanpa flag FOD/DP lama; PE5 membaca 425/1200/45 dan sembilan baris FFC menghasilkan 425 mA pada rasio 2:1. Tidak ada perubahan DT atau source pengisian. |
| Batas | Lihat [bagian TCPC yang belum diport](../../subsystems/charging.md#chg-002). Uji perangkat USB data, PD, OTG, cabut-pasang dan suspend/resume belum dijalankan. |

## Penantian daya DRM SP09.4

Device `e0b0dd249788` membatasi penantian `kernel_pm` tiga jalur DRM ke
10 detik, membatalkan commit sebelum akses register saat domain masih
suspend, melacak wakelock per CRTC, dan menggagalkan submit MML sebelum
alokasi. `drm_atomic_helper_unprepare_planes` masuk daftar izin lokal
lewat commit terpisah.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | Pemeriksaan lokal diulang pada pin ini dengan daftar izin baru dan lulus **8/8 lokal**; struktur privat, header, dan KCFI lulus. ABI resmi **NOT RUN**. |
| Uji host DRM | `check-drm-pm.py` lulus untuk GCC dan Clang: resume normal, terlambat, timeout, sinyal dan shutdown. `check-fence.py` lulus 12.288 frame dengan callback ganda, FIFO dan guard fence. |
| MML dan papan | Alias `mml_color0`/`mml_tdshp0`, jalur error CMDQ, dan kepemilikan hasil MML cocok dengan stock SP09. Panel `144hz_x6871` dan Goodix GT9916 dipertahankan; ukuran `ext_params` port berbeda dari stock dan tidak dicampur. |
| Batas | Penantian flush MML tanpa batas, jalur AOD di luar tiga fungsi, dan `poll_power_cnt` negatif tetap seperti stock/port. Uji perangkat dan pengukuran hang/glitch belum dijalankan. |

## JPEG, kamera dan flash SP09.5

Device `9ed2ae2f2889` memisahkan teardown core hybrid dan pelepasan
resource non-devm untuk JPEG, hanya melepas notifier/proc/IRQ yang
terdaftar, serta membersihkan probe gagal lewat satu jalur. Resource devm
tetap dikelola device core dan model IRQ probe-owned dipertahankan.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | **8/8 lokal** lulus untuk pin ini; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Uji host JPEG | `check-jpeg.py` lulus pada GCC dan Clang: probe gagal pada setiap tahap, shutdown saat core aktif, remove berulang, urutan teardown dan pelepasan resource, serta objek devm tidak dilepas. |
| Kamera, flash, CCU | DT `camera0` dan register suhu `0x013a` cocok dengan source; indeks flash SGM37864 SP09 cocok dengan DT setelah konversi; jalur CCU aman memakai `lib3a.ccu_dummy` dan SMC. Tidak ada perubahan source/DT. |
| Batas | Remove saat decode aktif, shutdown dan probe ulang di perangkat belum diuji. Referensi device larb masih disimpan seperti source lama. |

## GPU, thermal, dan scheduler SP09.6

Perbaikan GPUEB menyelaraskan tabel limiter dan frekuensi rata-rata
STACK dengan [firmware SP09](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/firmware/gpueb.img).
Kompilasi tiga objek wrapper ARM64 lulus dengan opsi ABI Transsion aktif
dan nonaktif. Pada konfigurasi aktif, 84 offset tabel limiter dan 50
offset status cocok dengan modul stock. Simulasi membaca 14 entri limiter
lulus. Pemeriksaan struktur privat dan header juga lulus.

Lihat [build dan audit lokal 7.3.6](builds.md#build-lokal-736).
ABI resmi, boot dan uji throttling GPU di perangkat belum diverifikasi.
Hasil audit awal SP09 tetap tercatat di bawah.

| Pemeriksaan | Hasil |
|---|---|
| Mali dan memtrack | `kbase_mmu_sync_pgd_cpu` ada di source; migrasi halaman dimatikan untuk kernel ≥6.18; CSF port lebih baru. `mtk_heap_debug` port memuat kprobe dan penanda EGL untuk memtrack. |
| Thermal | Empat profil `GameThermalEngineTypeList.xml` SP09 memakai jendela PCB 10 s, sampel 3 s dan callback 6 s; `thermal_policy_20/21` ada di firmware. Tidak ada perubahan zona atau batas proteksi di kernel. |
| Scheduler dan DVFS | `cpufreq_sugov_ext` memanggil `pd_util2freq` seperti SP09; integrasi D9 dipertahankan. `check-scheduler.sh` lulus untuk simbol scheduler, EAS+, CPUFreq dan layout `rq`. |
| Batas | Uji perangkat untuk GPU/firmware `mali_csffw.bin` SP09, `ged`/fault, TYPE thermal aktif, suhu PCB/frame/clock, memtrack dan kprobe belum dijalankan. |

## Boot, penyimpanan, dan konektivitas SP09.7

| Pemeriksaan | Hasil |
|---|---|
| Daftar muat | 503 modul di staging profil `full`; `modules.dep`, closure `modules.load`/recovery/batch/post-vendor dan `verify-single-boot.py` lulus. Tidak ada penyedia RPMB, UFS, blocktag, cqhci atau `mtk-mmc` yang hilang. |
| Selisih modul stock | [Keputusan integrasi SP09.7](../../firmware/165SP09/MODULES.md#keputusan-integrasi-sp097) mencakup fork storage 6.12, telemetri Transsion, wrapper `fpsgo`/`game`/`task_turbo_v`, `exynos-hvm`, panel X6861/CL8/CL9 dan modul GKI lama. Modul padanan port memakai common 7.3 dan daftar GKI 7.3. |
| UFS | DT memakai `mediatek,mt8183-ufshci`, `disable-mcq`, `rtff-mtcmos`; PM QoS dan quirk `THGJFJT1E45BATP` tersedia di common 7.3. Fork storage stock tidak dimasukkan. |
| Firmware SOC7 | DT memilih `flavor-bin = "b"` sehingga varian Wi-Fi/Bluetooth/MCU `1b_1` dipakai. Firmware lengkap 165SP09 tetap wajib. |
| Batas | Model UFS aktual, transfer Wi-Fi/Bluetooth/GPS, panggilan/IMS dan konsumen modul GKI baru belum diuji perangkat. `exynos-hvm` dan panel X6861/CL8/CL9 sengaja dilewati. |

## MT6375 dan suhu kamera

Pengujian berikut memakai device `dba60751dcc4` dan vendor `25ed5c2709f4`.

| Pemeriksaan | Hasil |
|---|---|
| [MT6375](../../subsystems/charging.md#chg-001) | Pada simulasi alarm langsung kedaluwarsa, fungsi lama melewatkan event dan menyisakan penghitung 1 dengan hasil suspend −16. Fungsi baru menangani 1.000 event PE_IDLE dan mengembalikan penghitung ke nol. Event dan transaksi aktif tetap menahan suspend. |
| [Suhu kamera](../../subsystems/camera.md#cam-001) | Konversi 256 kode sesuai SP20. Uji mencakup kamera nonaktif, bus SCP, kunci sibuk, transfer pendek, kegagalan I²C serta kedua varian runtime PM. |
| [Uji host](../regression.md#uji-host-mt6375-dan-suhu-kamera) | Lulus dengan GCC, Clang, ASan dan UBSan. Uji menyimulasikan alarm, perangkat dan konkurensi. |
| Integrasi sumber | Lab baru lulus persiapan 52 proyek, pemasangan dan pelepasan seri common, pemeriksaan struktur privat dan header, uji panel serta model swap. |
| Batas uji | Belum ada build kernel atau modul, pemeriksaan KCFI, ABI lokal 8/8, ABI resmi, boot atau uji perangkat pada pin ini. Dampak pada suspend dan data suhu fisik belum terukur. |

## Transsion UX

Hasil berikut memakai device `d611e334f727`.

Profil `full` memuat `trans_sched.ko` setelah `scheduler.ko`.
Lihat [cakupan port](../../subsystems/scheduler.md#sched-001) dan
[cara mengulang simulasi](../../subsystems/scheduler.md#simulasi-transsion-ux).

| Pemeriksaan | Hasil |
|---|---|
| Kebijakan UX | GCC dan Clang masing-masing cocok dalam 8.582 perbandingan per firmware dengan blok ARM64 stock 165SP09 dan 155SP20. Termasuk perubahan penanda, batas UID dan pemilihan tag penerima. |
| Driver di host | ASan dan UBSan lulus untuk 10 ioctl, VIP, proxy, pemakaian ulang PID dan 65 permintaan `SET_TARGET` yang sebelumnya gagal pada 23 TID. Simulasi mengulang urutan permintaan gagal dengan TID pengganti, tanpa meniru seluruh sesi HAL. |
| Binder di host | Callback diuji langsung untuk pengiriman, penerimaan, pelepasan, tag eksplisit, anggaran CPU, kegagalan alokasi dan transaksi lama setelah perubahan mode. RCU disimulasikan secara sinkron. |
| Objek ARM64 terpisah | Rust Binder, `ux.o`, `sched_main.o` dan `vip.o` dikompilasi di lab tanpa peringatan baru. ID KCFI pemanggil dan callback satu arah cocok (`0xe65b3a35`). CRC tracepoint lokal `0x57962c48`. |
| Integrasi sumber | `prepare-full.sh` memverifikasi pin 52 proyek, menerapkan dan melepas 16 patch pada salinan bersih. Kelima berkas Binder cocok dengan sumber objek lab. Pemeriksaan struktur privat, header dan 127 tes manifest lulus. |
| Batas uji | Build penuh, audit statis modul hasil link, STG, ABI lokal 8/8, ABI resmi, boot dan uji HAL di perangkat belum dijalankan. Konkurensi, latensi, daya dan suhu belum diukur. |

## Transsion UX pada Binder sinkron

Hasil berikut memakai device `e5c350ca652f`. Lihat
[aturan dan selisih yang tersisa](../../subsystems/binder.md#binder-sinkron-dan-tag-ux).

| Pemeriksaan | Hasil |
|---|---|
| Kebijakan | GCC dan Clang cocok dalam 38.822 perbandingan per firmware dengan stock 165SP09 dan 155SP20. Sebanyak 30.240 di antaranya menjalankan `binder_set_ux_share` sampai panggilan ke `set_ux_share`. |
| Driver di host | ASan dan UBSan lulus untuk panggilan bertingkat dan balik, batas tiga tingkat, anggaran CPU, tag HAL sebelum dan selama transaksi, keluar thread, pemakaian ulang task, mode nonaktif, kegagalan alokasi dan pemanggil RT. |
| Uji mutasi | Tiga kesalahan sengaja pada batas tingkat, batas RT dan aturan scene terdeteksi. |
| Hasil build | Uji Binder, scheduler, Task Turbo dan struktur privat lulus. KCFI kedua callback cocok (`0x7627264f` dan `0x0d7fd9b9`). Tidak ada peringatan baru pada modul Transsion, Task Turbo dan VIP. |
| Konkurensi di VM | QEMU x86_64 dengan 4 vCPU, 30 detik per kernel. Kernel KASAN menjalankan 575.768 panggilan dan kernel KCSAN 497.218 panggilan, termasuk panggilan bertingkat, thread yang keluar dan pelepasan modul saat beban berjalan. Tidak ada laporan. |
| Mutasi di VM | Mengganti `kfree_rcu` dengan `kfree` memicu use-after-free di `ux_dequeue`. Melepas kunci di `ux_sync_end` memicu pembebasan ganda dan data race. Keduanya tertangkap. |
| Batas uji | VM memakai x86_64, bukan ARM64, tanpa Rust Binder, runqueue dan VIP. Boot, latensi frame, daya dan suhu di perangkat NOT RUN. |

## Transsion UX, pemindahan tugas

Hasil berikut memakai device `5251954bd8e8`. Lihat
[perilaku dan bagian yang belum tersedia](../../subsystems/scheduler.md#sched-005).

| Pemeriksaan | Hasil |
|---|---|
| Waktu tunggu di VM | Tugas UX di belakang tugas realtime 40 ms menunggu rata-rata 39,5–40,9 ms tanpa pemindahan dan 5,5–6,8 ms dengan pemindahan. Tiap angka berasal dari 40 putaran. |
| Konkurensi di VM | QEMU x86_64 dengan 4 vCPU, 20 detik beban acak per kernel dengan pelepasan modul. Terjadi 862 pemindahan pada kernel KASAN dan 800 pada kernel KCSAN. Tidak ada laporan. |
| Uji mutasi | Melepas syarat kapasitas CPU terdeteksi pada kedua kernel, dengan 596 dan 561 pelanggaran arah. |
| Kebijakan di host | GCC dan Clang cocok dalam 38.822 perbandingan dengan stock 165SP09. Permintaan `0x7ff` sampai ke bagian pemindahan. |
| KCFI ARM64 | Hash pemanggil dan callback cocok, `0x04df3c7d` untuk newidle dan `0xb8090f92` untuk tick. Keduanya sama dengan stock. |
| Hasil build | 7.3 dan 7.4 lulus ABI lokal 8/8. Paket 7.3 lulus boot, stres dan muat modul di QEMU ARM64 dengan 439 modul dimuat dan 59 gagal sesuai rencana. |
| Batas uji | `scheduler.ko` tidak bisa dimuat di QEMU ARM64, sehingga jalur ini hanya berjalan di VM x86_64 dengan model aturan migrasi MTK. Boot, kelancaran, daya dan suhu di perangkat **NOT RUN**. |

### Pengurangan pembacaan prioritas dan pelepasan modul

Uji cabang `work-ux-balance` membandingkan device `5251954bd8e8` dengan
`0be43fb3420f`. Gunakan [uji antrean](../../subsystems/scheduler.md#uji-antrean-ux-di-host)
dengan kedua tree. GCC dan Clang menghasilkan angka yang sama.

| Skenario host | Panggilan `trans_ux_priority()` sebelumnya | Sesudah |
|---|---:|---:|
| Delapan enqueue berturut-turut, tugas pertama bertag UX | 8 | 1 |
| Pencarian lokal, 373.248 kasus | 2.612.736 | 466.688 |
| Pemilihan migrasi, 373.248 kasus | 2.612.736 | 2.053.376 |

Pada semua kasus, keberadaan tugas UX lokal, pilihan migrasi dan tanda
CPU sesuai dengan versi lama. Tidak ada kasus dengan tambahan pembacaan.
Uji memakai enam keadaan untuk masing-masing dari enam calon, dua pilihan
donor dan empat kombinasi tag. Distribusi ini sintetis. Jumlah panggilan
tidak mengukur waktu CPU, latensi frame, suhu atau daya.

Di QEMU x86_64, uji lama dengan KASAN menghasilkan `bad=66` selama
20 detik. Dalam pengulangan diagnostik 35 detik (`bad=26`), pembaca
scheduler masih melihat prioritas UX ketika hook penyelesaian Binder
sudah dilepas. Catatan pertama dari modul uji:

```text
[   40.134854] UX tag self=7 release=0 inherit=0 oneway=0
```

[Simulasi host](../../subsystems/scheduler.md#simulasi-transsion-ux)
memeriksa prioritas dua penerima saat hook sinkron dan satu arah dilepas.
Versi lama gagal. Setelah `ux_enable(0)` dipindah ke depan pelepasan hook,
GCC dan Clang lulus dengan ASan dan UBSan, termasuk 38.822 perbandingan
kebijakan per compiler dengan stock 165SP09. Pengulangan diagnostik
35 detik pada KASAN mencatat empat pemuatan ulang dan `bad=0`.
Kegagalan ini terjadi saat modul dilepas. Belum ada bukti bahwa X6871
melepas modul tersebut saat dipakai sehari-hari.

[Uji konkurensi](../../subsystems/scheduler.md#uji-konkurensi-ux-di-vm)
selama 20 detik per kernel memakai QEMU x86_64 10.0.13 dengan 4 vCPU.
Kedua kernel memuat ulang modul sekali dan mencatat `bad=0`.

| Kernel | Panggilan | Pemindahan saat idle | Pemindahan saat tick |
|---|---:|---:|---:|
| KASAN dan lockdep | 70.653 | 77 | 302 |
| KCSAN | 70.478 | 75 | 181 |

Kedua VM lulus pemeriksaan waktu tunggu dengan pemindahan mati dan hidup.
Log memuat kesalahan inisialisasi ACPI saat boot seperti pada versi
sebelumnya. Beban host berubah selama uji. Angka waktu VM tidak dipakai
untuk membandingkan performa kedua revisi.

### Sakelar pemindahan UX

Device `84492894fb76` menulis sakelar `balance` dengan `WRITE_ONCE()`.
Pada `0be43fb3420f`, KCSAN menemukan benturan saat sakelar diubah:

```text
BUG: KCSAN: data-race in kstrtobool / ux_enqueue [trans_sched]
BUG: KCSAN: data-race in kstrtobool / ux_tick [trans_sched]
```

Akibat terburuknya satu keputusan penjadwal memakai nilai sebelumnya.
Belum ada gejala di HP yang terkait.

| Uji KCSAN | Sebelum | Sesudah |
|---|---|---|
| Sakelar jarang diubah, 25 dan 60 detik | 1 dari 2 menemukan benturan | 0 dari 1 |
| Sakelar terus diubah, 25–40 detik | 1 dari 3 menemukan benturan | 0 dari 5 |

Kemunculannya bergantung pada waktu, jadi hasil nol saja bukan bukti.
Perbaikannya didukung oleh penulisan dan pembacaan yang kini sama-sama
bertanda. Pada commit akhir, KASAN dan KCSAN 40 detik lulus dengan `bad=0`.

Uji ini juga melaporkan `do_exit` dan `exit_signals` terhadap
`ux_snapshot`. Kernel inti menulis `PF_EXITING` tanpa penanda, sedangkan
modul hanya memakainya sebagai petunjuk. Skrip mengecualikan pasangan itu.

### Pengurangan kunci sia-sia

Tanda CPU tetap menyala selama tugas UX berjalan karena tugas itu bisa
tergeser tanpa enqueue baru. Pada `84492894fb76`, setiap CPU yang akan
menganggur mengunci antrean itu walaupun hanya ada tugas biasa yang
menunggu. Device `331a0e906294` mencatat tugas yang sedang berjalan dan
melewati CPU itu sampai tugasnya berganti atau ada enqueue UX.

Uji di QEMU x86_64 8.2.2 dengan 4 vCPU menjalankan satu tugas UX di depan
satu tugas biasa selama 20 putaran, masing-masing 15 ms.

| Kernel | Device | CPU 2 selesai tidur | Kunci antrean CPU lain | Tugas UX tergeser yang dipindah |
|---|---|---:|---:|---:|
| KASAN | `84492894fb76` | 1.282 | 1.330 | 20 dari 20 |
| KASAN | `2951e3be3364` | 1.442 | 33 | 20 dari 20 |
| KCSAN | `84492894fb76` | 752 | 757 | 19 dari 20 |
| KCSAN | `2951e3be3364` | 840 | 17 | 20 dari 20 |

Uji antrean di host gagal pada versi lama dan lulus pada versi baru
dengan GCC dan Clang. Pilihan migrasi, tanda CPU dan jumlah pembacaan
prioritas sama pada 746.496 kasus.

Satu putaran pada `331a0e906294` menemukan benturan pada tanda CPU, yang
sejak awal dibaca tanpa kunci sebagai petunjuk:

```text
BUG: KCSAN: data-race in ux_pick [trans_sched] / ux_tick [trans_sched]
```

Device `2951e3be3364` menandai pembacaan itu dan memakai salinan tanda
CPU. Uji 30 detik lulus dua kali di kedua kernel dengan `bad=0`. Putaran
kedua mencatat 27 kunci (KASAN) dan 22 kunci (KCSAN).

Jumlah kunci di VM tidak mengukur daya, suhu atau kelancaran X6871.
Dampaknya di HP **NOT RUN**.

### Tag UX pada tugas yang sudah mengantre

Pengurangan kunci pada `331a0e906294` membawa bug. Bila HAL memberi tag
UX kepada tugas yang sudah mengantre di belakang satu tugas UX yang
berjalan, CPU lain melewatinya sampai tugas yang berjalan berganti.
Device `d86e3cf62f11` memeriksa ulang tugas itu setelah `SET_PID` atau
`SET_TARGET` berhasil. Belum ada gejala di HP yang terkait.

| Pemeriksaan | Hasil |
|---|---|
| Host, GCC dan Clang | Tugas bisa dipilih tanpa enqueue ulang lewat kedua ioctl. Kontrol pada pin lama ada di [catatan mainline](../../../mainline/README.md#tag-ux-pada-tugas-yang-sudah-mengantre). |
| QEMU x86_64 8.2.2 dengan kernel 7.3, 30 detik | KASAN dan KCSAN lulus dengan `bad=0`. Kunci antrean CPU lain tetap sedikit, 54 dari 1.464 kali idle (KASAN) dan 19 dari 960 (KCSAN). Beban VM tidak memicu tag yang terlambat secara khusus. |

### Tugas yang menjadi UX tanpa enqueue

Sejak `5251954bd8e8`, tanda CPU hanya menyala saat tugas UX masuk
antrean. Lima keadaan berikut membuat tugas layak dipindah tanpa enqueue,
sehingga CPU lain tidak mencarinya. Ketiga commit perbaikannya diuji
terpisah di host dengan GCC. Commit akhir juga lulus dengan Clang.

| Keadaan | `d86e3cf62f11` | Perbaikan |
|---|---|---|
| HAL menyalakan bit `0x200` | Terlewat | `2ca54b0f89eb` |
| Sakelar `balance` dinyalakan | Terlewat | `2ca54b0f89eb` |
| Scene menambah jatah waktu tugas yang menunggu | Terlewat | `11ac87d39a89` |
| Penerima Binder sinkron tergeser | Terlewat | `97a0fbf18c7a` |
| Penerima Binder satu arah tergeser | Terlewat | `97a0fbf18c7a` |

Rust Binder memanggil hook pewarisan dari thread penerima yang sedang
berjalan. Thread itu masuk antrean sebelum memiliki tag. Panggilan tanpa
pengirim UX tidak menambah kunci.

Uji VM memberi tag lewat Binder saat penerima berjalan di CPU 0, lalu
menggesernya dengan tugas realtime. Kolom ditarik hanya menghitung modul
UX, sedangkan kernel uji juga punya penyeimbang sendiri.

| Kernel 7.3, 20 putaran | `d86e3cf62f11` pindah | Ditarik modul | `3e84accf50b3` pindah | Ditarik modul |
|---|---:|---:|---:|---:|
| KASAN dan lockdep | 13 | 0 | 20 | 20 |
| KCSAN | 10 | 1 | 20 | 20 |

Kunci antrean CPU lain tetap sedikit, 63 dari 1.292 kali idle (KASAN) dan
50 dari 1.241 (KCSAN). `bad=0` pada semua putaran. VM memanggil hook
Binder langsung tanpa Rust Binder. Dampak pada kelancaran X6871 **NOT RUN**.

## Frame, daya dan regresi SP09

Port dibandingkan dengan modul stock 165SP09 pada device `4c00478a9fd8`.

| Area | Temuan | Keputusan |
|---|---|---|
| Ioctl FPSGO `0x40206701` | Dari 3.047 ELF, hanya `mtk_perf_ioctl.ko` yang memuatnya. Semua pustaka yang membuka `perf_ioctl` memakai perintah lain yang sudah didukung. | Tidak ditambahkan |
| Tabel OPP dan limiter GPU | `mtk_gpufreq_mt6895` dan wrapper sama dengan stock | Tetap |
| `ged_dvfs_update_platform_step_size` | Tidak ada pemanggil di Mali stock | Tidak ditambahkan |
| Penundaan batas daya saat boot | Properti `bootup-*` dan `limit-freq-bootmode` tidak ada di DT | Tidak aktif di X6871 |
| Masukan sensor LVTS | AP1 membaca TS6_1, bukan TS6_2 | [THERM-002](../../subsystems/thermal.md#therm-002) |
| Pematian saat baterai habis | Tidak menunggu sinkronisasi | [CHG-006](../../subsystems/charging.md#chg-006) |
| Uevent `TOO_HOT` | `tranhbm.jar` tidak mengamati tanpa `ro.vendor.tran.hbm.thermal-patch` | [Tetap dilewati](../../firmware/165SP09/MODULES.md) |

ELF 32-bit hanya diperiksa dengan mencari konstanta. Pustaka terkompresi
di dalam APK tidak termasuk.

Regresi pada lab yang sama lulus 38 dari 38 pemeriksaan. Enam belas uji
dijalankan dengan GCC dan Clang, sedangkan enam lainnya sekali. Cakupannya:

- layar, fence dan penantian daya DRM
- TCPC, MTU3, kamera, JPEG dan USB Audio
- VideoGo, DPMAIF, LVTS dan pematian baterai
- SBE, inisialisasi VIP, Transsion UX dan Rust Binder
- NoMount serta pemilihan berkas firmware

ABI lokal juga memastikan daftar muat, urutan dependensi boot dan recovery
serta penyedia simbol lengkap. **UFS, Wi-Fi, Bluetooth, modem, suhu, daya
dan waktu frame di perangkat NOT RUN.**

## Present fence DRM v1

Lihat [temuan pada jalur CMDQ](../../subsystems/display.md#disp-001) dan
[panduan simulasi serta rekaman](../../subsystems/display.md#uji-present-fence-drm-v1).
Device `ea9ac25ddfd1` mempertahankan prioritas worker dan urutan pelepasan fence.

| Pemeriksaan | Hasil |
|---|---|
| Antrean host | GCC dan Clang lulus. Enam thread produsen mengirim 24.576 callback untuk 12.288 frame pada tiga CRTC simulasi. Setiap frame menghasilkan satu entri dan satu permintaan wakeup. Urutan FIFO, indeks tidak valid dan kegagalan alokasi diuji. |
| Sanitizer | 50 putaran GCC dengan ASan dan UBSan lulus. Pengunci host memakai pthread. IRQ, waitqueue kernel dan waktu penyelesaian hardware tidak disimulasikan. |
| Integrasi | Lab baru memverifikasi 52 proyek, kedua pin modul dan pemasangan, pelepasan serta pemasangan ulang 16 patch common. Uji panel dan antrean lulus di lab. Pemeriksaan struktur privat, header dan 127 tes manifest lulus. |
| Perfetto | Konfigurasi 15 detik lolos parser protobuf. Trace Processor membaca field event sintetis melalui SQL panduan. |
| Batas | Belum ada build kernel atau modul, audit artefak, KCFI, ABI lokal 8/8, ABI resmi, boot atau rekaman perangkat setelah perubahan. Dampak pada jank dan transisi daya belum terukur. |

## Panel RM69220

Device `e2fb7da0b724` memulihkan kecerahan setelah inisialisasi penuh.
Lihat [urutan perintah dan risiko kilatan](../../subsystems/display.md#disp-007).

- Emulasi ARM64 modul panel 165SP09 dengan Unicorn mengonfirmasi
  perilaku `0x51` pada 256 urutan di empat mode layar.
- Simulasi terpisah dengan GCC, Clang serta GCC dengan ASan dan UBSan
  lulus untuk 40.984 kasus per konfigurasi. Cakupannya 5.120 level
  normal dan tiga kode AOD pada empat mode, dengan dan tanpa galat
  inisialisasi. Pemeriksaan struktur privat, header dan 127 tes
  manifest lulus.
- [Kontrol SP09.2](builds.md#kontrol-sp092) kemudian memakai pin device yang
  sama untuk build penuh, pemeriksaan KCFI dan audit ABI lokal. Boot
  165SP09 dan pengukuran keluaran Iris, kilatan saat bangun serta
  glitch saat pengisian daya belum diverifikasi.

## Mode awal dan dimming

Pada device `f6ac8a4c6c9f`, [seri inisialisasi panel](../../subsystems/display.md#disp-007)
menyediakan nama panel dan kontrol dimming untuk Android serta memilih
mode awal. [Pergeseran gambar saat pengisian](../../subsystems/display.md#disp-005)
dan [warna hijau saat redup](../../subsystems/display.md#disp-006) belum
terverifikasi pada revisi ini.

| Pemeriksaan | Hasil pada `f6ac8a4c6c9f` |
|---|---|
| [Simulasi panel](../../subsystems/display.md#uji-host-panel-rm69220) | GCC, Clang, ASan dan UBSan lulus. Uji mencakup 5.120 level, AOD, FOD, urutan bangun, sysfs, notifikasi dan pemilihan mode awal. Hash 126 entri dan 504 pasangan alpha cocok dengan SP09. |
| Permintaan saat pengiriman | Simulasi menyisipkan permintaan baru saat mengirim perintah dimming. Permintaan tetap tersedia pada pembaruan berikutnya. Uji ini tidak menjalankan dua thread kernel. |
| Regresi | 124 tes manifest serta pemeriksaan struktur privat dan header lulus. |
| Batas uji | Belum ada build kernel atau modul, audit KCFI dan ABI, boot atau pengukuran pada perangkat untuk pin ini. |

## Riwayat AOD

Device `aae55a8d79be` memulihkan [kecerahan khusus AOD](../../subsystems/display.md#disp-004).
Uji host GCC, Clang, ASan dan UBSan lulus untuk format sysfs SP20
`lcm_doze_backlight:3;5;7;27;`, kegagalan pendaftaran dan pemilihan
callback. Pada simulasi bangun lebih awal, CRTC sudah keluar doze
sementara DSI masih dalam doze. Urutan aktual dan kecerahan fisik belum
diukur pada perangkat.

Perbaikan sebelumnya masuk pada device `381cd3a9ec01`. Perubahan sejak
`f98ab99b6b96` memulihkan pengiriman kecerahan lewat jalur LED saat
doze. Urutan daya, RDIS, pengaturan Iris dan kurva kecerahan tetap.

Pengujian callback di host mereproduksi [regresi AOD dan saat bangun](../../subsystems/display.md#disp-003).
Tabel menunjukkan kode DCS `0x51` untuk input AOD 12 dan input bangun 1062.

| Revisi device | AOD | Bangun sebelum keluar doze | Bangun setelah keluar doze |
|---|---:|---:|---:|
| `e81d080fd843`, `d55340632481`, `27404ca58ddd` | 10 | 911 | 911 |
| `179af7855857`, `f98ab99b6b96` | Tidak dikirim | Tidak dikirim | 862 |
| `381cd3a9ec01` | 13 | 862 | 862 |
| `aae55a8d79be` | 62 | 862 | 862 |

| Pemeriksaan | Hasil pada revisi panel `aae55a8d79be` |
|---|---|
| Persiapan | `prepare-full.sh` lulus di lab baru. Pin 52 proyek cocok, commit dan tree modul sesuai, seri common dapat dipasang dan dilepas. |
| [Uji panel di host](../../subsystems/display.md#uji-host-panel-rm69220) | Lulus untuk kedua urutan saat bangun, termasuk bangun setelah FOD, 5.120 input kecerahan dan alpha FOD, ambang AOD, peredupan, simulasi regulator dan RDIS. Hash 126 entri inisialisasi serta 504 pasangan alpha cocok dengan SP20. Urutan DSI dan Iris diperiksa di sumber. |
| [Paralelisme M3](https://github.com/ramabondanp/x6871-kernel-manifest/blob/56c09e0a18aaf2e939ac8ee4a17e9ff363b637fb/docs/7.3/build/README.md#paralelisme-m3) | Uji host dengan simulasi Kbuild mencakup pembagian job, urutan tahap, kegagalan, audit terpisah dan kompatibilitas lab sebelumnya. Durasi build kernel belum diukur. |
| Regresi | Seluruh 124 tes manifest lulus, termasuk 88 tes profil 7.3. Uji host Binder, firmware dan inisialisasi serta pemeriksaan struktur privat dan header lulus. |
| Integrasi | Build kernel dan modul, audit artefak, KCFI, ABI lokal 8/8, ABI resmi, boot dan pengujian perangkat belum dijalankan. |

Uji host tidak mengukur tegangan atau respons layar. Penyebab
[garis dan gambar bergerak](../../subsystems/display.md#disp-005) masih
terbuka. Sebelum perubahan swap, pengguna melaporkan AOD kembali normal
dan gangguan gambar belum berulang. Log 7.3.5 mencatat enam kali masuk
doze dengan level 12 dipetakan ke 13, autentikasi FOD dan layar kembali
`ON`. Hash image dan revisi modul perangkat belum dicocokkan.
