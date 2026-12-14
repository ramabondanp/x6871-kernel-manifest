<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Status X6871 di Linux 7.3

**14 Desember 2026 — [M6.2](#boot-pertama-android-dan-sentuhan-twrp-m62) berhasil boot Android 17 dan sentuhan TWRP berfungsi.**
Image Single Boot `7.3.1` lulus **8/8 ABI lokal** (relink inkremental),
masuk penuh ke userspace Android 17 (`5G+`, pengisian daya, sentuhan,
dan sensor terdeteksi), dan sentuhan TWRP aktif. Uji subsistem
menyeluruh M7–M8, build independen bersih untuk seri baru, serta ABI
resmi (**NOT RUN**) masih terbuka.

## Boot pertama Android dan sentuhan TWRP M6.2

Pada uji boot Android awal `7.3.1`, fondasi kernel sudah berjalan
(`single_boot_modload` memuat `316` modul fase 1 dan `17` modul fase 2
tanpa gagal, Rust Binder, FBE `vold`, 51 APEX, Mali `r54p1`, audio,
dan SensorHub), tetapi sistem direboot oleh `init` di tahap `netd1shot`:

```text
NetBpfLoad: /apex/com.android.tethering/bin/netbpfload api:35/37.0/REL/3700 kver:7030001 (64-on-aarch64:4k) libbpf: v1.4 uid:0 rc:01 user:100
NetBpfLoad: Tethering APEX version 372038420
NetBpfLoad: Android V+ only supports LTS kernels.
NetBpfLoad: Unsupported kernel version (7030001).
reboot: Restarting system with command 'netd1shot-fail'
```

Akar masalahnya adalah celah matriks versi di Tethering APEX Android 17
(`372038420`, cabang `android17-qpr2-release`): varian program BPF
`7.3+` (`ingress/stats`, `getsockopt/prog`, `setsockopt/prog` di
`bpf/progs/netd.c`) hanya diaktifkan pada `Android 18 / 27Q2+`,
sedangkan varian `26Q2` (`api:37.0.0=3700`) dibatasi `< 7.3`. Akibatnya
`netbpfload` men-skip ketiga program wajib tersebut lalu `netd1shot`
memanggil `abort()`. Selain itu, policy vendor stock X6871 berbasis
6.12 belum memberi izin SELinux `SYSTEM__FIRMWARE_LOAD` ke domain
`kernel`.

**Paket pengujian M6.2** memakai manifest `aaa7012` dan pin modul M5.6
dengan seri lengkap: 10 patch `common-7.3/series` (termasuk
`firmware-paths.patch` `7341e46` dan `firmware-paths-validation.patch`
`f74a5f2`) serta 3 patch [lapisan Single Boot](../../experiment/7.3/patches/single-boot/README.md)
(`loader.patch`, `netbpfload-uname-compat.patch` `bfbf96a`, dan
`selinux-firmware-load-compat.patch` `aaa7012`). Build memakai GKI
inkremental dan relink Single Boot di atas cache M4 sebelumnya, lalu
diaudit ulang dengan `build-full.sh audit`, `finish.sh`, dan
`audit-m5.sh --local`.

| Pemeriksaan | Hasil M6.2 |
|---|---|
| Image | `boot-single-7.3-experimental-rama982.img`, 67.108.864 byte, header v4, ramdisk luar 0 byte, AVB `NONE` |
| SHA-256 | `3e1d16f0a95621e3d9d2f1c54f029c9de59afa3e0e726a64a290797fbd22ac2e` |
| MD5 | `83fd62dd17a3bc8ca41db769a151117d` |
| Baseline | Manifest `aaa7012`, `common` `f737500ce56a`, device `380ea964fd06`, vendor `57d846709b26` (`dirty=0`) |
| Seri M4 (`M4.sha256`) | `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc` |
| ABI lokal | **8/8**, kode 0. Semua 3.961 simbol identik dengan acuan beku M5.3 (`0` CRC mismatch, `0` non-KMI) |
| ABI resmi | **NOT RUN** (belum ada `abi.stg` resmi pada pin) |
| Modul & audit statis | 502 modul (`166` first-stage, `215` recovery, `316` batch, `17` post-vendor), 90 tanda tangan GKI valid, 12 pemakai `runqueues` cocok, 3/3 struct privat PASS, 90 pasangan langsung KCFI tanpa selisih |
| Tes host | 68/68 tes unit lulus (`0` skipped, termasuk `RealDump` terhadap M5.3) dan `check-firmware.py` PASS |

### Hasil uji perangkat M6.2 (14 Desember 2026)

- **Boot Android 17:** **lulus** hingga userspace penuh (dikonfirmasi
  pengguna beserta tangkapan layar `Device Info HW`:
  `Infinix GT 20 Pro` / `Infinix X6871`, Android `17`, kernel
  `7.3.1-android18-0-gf737500ce56a-dirty-4k #1 SMP PREEMPT Sat Dec 12 05:31:43 UTC 2026`).
- **TWRP:** sentuhan (`gtx8_spi`) **berfungsi** (dikonfirmasi pengguna).
- **Hardware terdeteksi di userspace (`Device Info HW` & status bar):**
  layar sentuh `gtx8_spi (spi2.0)`, akselerometer `lsm6dsvq_acc`,
  giroskop `lsm6dsvq_gyro`, ALS/PS `stk35f62_als` & `Elliptic`,
  magnetometer `mmc5603`, PMIC `mt6375 (i2c 5-0034)` + indikator
  pengisian daya, NFC `nxp,pn544 (i2c 3-0028)`, audio
  `fs15xx (i2c 6-0034, 6-0035)` & `mt6895mt6368`, sidik jari
  `tran_keys`, Wi-Fi `CONSYS_MT6895`, serta indikator seluler **5G+**
  dual SIM.

### Pekerjaan terbuka pasca-M6.2

- **Uji fungsional M7–M8 belum selesai:** verifikasi aktif untuk kamera,
  codec video, playback/panggilan audio, transfer Wi-Fi & Bluetooth,
  GPS, NFC, enroll/unlock sidik jari, haptic, LED AW22127, Iris5,
  suspend/deep sleep, serta uji runtime scheduler/PELT/VIP/IncFS.
- **Peringatan non-fatal workqueue 7.3 dari log boot awal:**
  `sensorhub` (`ipi_comm_init` di `ipi_comm.c` belum menyertakan
  `WQ_PERCPU`/`WQ_UNBOUND`, memicu `WARNING: kernel/workqueue.c:5951`)
  dan `trace_mmstat` (`mmstat_work_handler` masih memakai
  `system_unbound_wq` yang deprecated di 7.3).
- **Reproduksi bersih & rilis:** paket M6.2 memakai relink inkremental;
  ulangi [build independen](BUILD.md#build-independen-m56) dari ruang
  kerja bersih untuk seri `aaa7012` sebelum promosi M7/M8. Rilis tetap
  memerlukan **8/8 ABI resmi**.

## Firmware recovery M6.1

Log recovery memuat kernel `7.3.1-android18-0-gf737500ce56a-dirty-4k`.
Hash image yang berjalan tidak dapat dipastikan dari log. Pada 4,717
detik, probe SPI berhasil dan pengontrol melaporkan PID 9916. Permintaan
`goodix_cfg_group.bin` dan `goodix_firmware.bin` masing-masing gagal
tiga kali dengan `-2`. Pada 5,945 detik, driver keluar sebelum tahap
registrasi input. Permintaan `haptic_ram.bin` juga gagal dengan `-2`.

Parameter `firmware_class.path=/odm/firmware,/vendor/firmware` dibaca
sebagai satu direktori oleh pin 7.3.1. [Patch AOSP dan validasi
lokal](../../experiment/7.3/patches/common-7.3/FIRMWARE-PATHS.md)
memisahkan kedua direktori tanpa mengubah driver atau kebijakan SELinux.
Peringatan tentang izin `firmware_load` belum membuktikan penolakan
akses. Keberadaan firmware saat probe dan izin baca masih perlu
[diperiksa di TWRP](BUILD.md#pemeriksaan-firmware-m61).

**Paket pengujian M6.1** memakai manifest `f74a5f2` dan pin M5.6.
Kbuild melanjutkan kompilasi Single Boot dari cache parsial dengan
seri baru. Audit M3 diulang atas modul yang sudah ada. Modul GKI,
MGK, OOT dan sertifikat GKI digunakan kembali. Pemicu, initramfs
dan image dibangun ulang. Dua CRC KVM nol pada percobaan awal
menghentikan relink. Kompilasi ulang 28 objek di sekitar interupsi
memulihkan CRC kedua ekspor TRBE menjadi `0xd272d446`. Seluruh
`vmlinux.symvers` terurut cocok dengan GKI. Verifier memeriksa ulang
tree M3 setelah rekonstruksi indeks Git dari pin dan seri patch.

| Pemeriksaan | Hasil |
|---|---|
| Image | `boot-single-7.3-experimental-rama982.img`, 67.108.864 byte, header v4, AVB `NONE` |
| SHA-256 | `b04ce6b0a7c1f726b3d8170105d03aa19ed1806eb6fe5425694026140056870d` |
| MD5 | `5cd140bf3eaead1e75f31102bf46d3ec` |
| ABI lokal | 8/8, 3.961 simbol identik dengan M5.3. Dump lengkap identik dengan M5.6 |
| PS6 | 6/8, 1.210 simbol dengan CRC berbeda dan 1.075 nama di luar KMI. Hasil diagnostik sama dengan M5.6 |
| Modul | 502 modul, 30.139 impor berversi, 90 tanda tangan GKI valid, 12 pemakai `runqueues` terverifikasi |
| Recovery | `spi-mt65xx.ko`, `adaptive-ts.ko` dan `gt9916_common.ko` di posisi 107, 210 dan 215 |
| Audit statis | 3/3 pemeriksaan privat dan 90 pasangan langsung KCFI tanpa selisih |
| Tes host | 67 tes lulus. Tes tambahan untuk parameter dan pencarian firmware lulus. Seri lengkap dapat diterapkan dan dilepas |

Build independen M5.6 mendahului perubahan firmware. Sebelum flash,
ulangi [build independen](BUILD.md#build-independen-m56) untuk seri
baru. Uji sentuhan, getar, dan boot Android masih terbuka.

## Build independen M5.6

[Build bersih](BUILD.md#build-independen-m56) menggunakan manifest
`2e0216f`, GKI `f737500ce56a`, device `380ea964fd06`, vendor
`57d846709b26` dan Clang r596125. Seluruh 52 proyek sesuai pin.
Kleaf, MGK, Kbuild dan pengemasan memakai direktori baru. Build GKI
sempat dijeda dan dilanjutkan pada proses yang sama. Manifest, patch,
konfigurasi GKI dan MGK cocok dengan M5.5. Pada konfigurasi relink,
hanya path `CONFIG_INITRAMFS_SOURCE` yang berbeda.

| Bukti | Hasil independen |
|---|---|
| ABI lokal | **8/8**, kode 0. Semua 3.961 simbol cocok dengan acuan M5.3. Perbandingan langsung dengan M5.5 menghasilkan laporan kosong dan kode 0 |
| Seluruh ekspor | 18.014 ekspor, `Module.symvers` dan dump lengkap identik dengan M4. SHA-256 dump `44a8103d26091b14fb52cd43fd884b3bf22fcaaf43f55404b363f5368d7fd551` |
| Modul | 502 modul dan 30.139 impor berversi cocok. Termasuk dependensi, 169 modul boot awal dan 217 recovery. Seluruh 90 tanda tangan GKI valid, 85 modul terproteksi |
| Scheduler | Build ID 12 pemakai `runqueues` sesuai dengan hasil tautan masing-masing. Ukuran `struct rq` 5.312 byte dan delapan offset clock cocok |
| Audit statis | 3/3 pemeriksaan privat, 90 pasangan KCFI langsung tanpa selisih. Dua nama data `charger` sama dengan M5.5. Tujuh RVH dan tiga callback UFS cocok pada pemeriksaan terpisah |
| Regresi | 67 tes host lulus dengan acuan nyata. Jumlah per kategori peringatan Clang pada tahap objek dan daftar peringatan `modpost` saat penautan sama dengan M3.6 |

**Kandidat awal M6 sebelum perbaikan firmware.** Identifikasi paket ini dari SHA-256 karena builder
juga memakai nama dan label eksperimen yang sama untuk paket lama.

| Artefak | Nilai |
|---|---|
| Nama | `boot-single-7.3-experimental-rama982.img` |
| SHA-256 | `506c437a4c0a98182ff7bb2fb6389553af2550783958ec3dde060f3954e489b1` |
| MD5 | `760cfa517e8f2e16197f27a93b46fd48` |
| Ukuran | 67.108.864 byte, header v4, ramdisk luar 0 byte |
| Integritas | Checksum paket, footer dan hash AVB valid. Algoritme vbmeta `NONE` |

ABI terpantau dapat direproduksi. Image berbeda secara biner.
Dibanding M5.5, 411 modul identik byte demi byte. Sertifikat baru
menghasilkan 90 tanda tangan GKI berbeda dengan isi modul identik.
Salinan pemicu `single_boot_dlkm.ko` cocok setelah mengecualikan
catatan Build ID. Pemeriksaan integritas memakai berkas asli.

**Pembanding upstream.** [PS6](#audit-sementara-m5) tetap 6/8,
dengan 1.210 CRC unik berbeda dan 1.075 simbol di luar KMI arm64.
Peringatan tanda bilangan DWARF tetap muncul. ABI resmi **NOT RUN**
karena referensi yang cocok belum tersedia pada pin. Syarat 8/8
resmi berlaku untuk rilis. M6 eksperimental memakai hasil lokal.

## Kandidat M5.5

[Audit kandidat](BUILD.md#audit-kandidat-m55) memakai builder dan
direktori baru untuk relink, staging dan pengemasan. Sumber serta
keluaran GKI dan modul M3.6 dipakai kembali. Revisi device
`380ea964fd06` dan vendor `57d846709b26` bersih. Seri patch dan
implementasi scheduler sama dengan M4. Empat hash acuan M5.3 cocok
sebelum build. Acuan berasal dari arsip M5.2 dan paket M4 terdahulu.

| Pemeriksaan | Hasil kandidat |
|---|---|
| ABI lokal | 8/8, kode 0. STG 3.961 simbol identik byte demi byte dengan M5.3. Tidak ada impor di luar cakupan lokal atau CRC berbeda |
| Modul | 502 modul, 30.139 impor berversi. Tanda tangan 90 modul GKI valid, 85 terproteksi. Termasuk dependensi, boot awal memerlukan 169 modul dan recovery 217 |
| Struktur dan KCFI | 3/3 pemeriksaan privat. 90 pasangan langsung tanpa selisih. Laporan identik dengan M4, termasuk dua nama data `charger`. Tujuh RVH dan tiga callback UFS cocok melalui pemeriksaan terpisah |
| PS6 | 6/8, kode 1. Selisih 1.210 CRC unik dan 1.075 simbol di luar KMI arm64. Peringatan tanda bilangan DWARF tetap muncul |
| Paket | 67.108.864 byte, header v4 dan ramdisk luar kosong. Footer dan hash AVB valid, algoritme vbmeta `NONE`. SHA-256 image `02c502a652b44cda9d9964907b1dddfba31217cdb402ed2cb3ee040cf73c24c6` |

**Scheduler.** Build ID 12 modul pemakai `runqueues` cocok dengan modul
sebelum strip. Ukuran `struct rq` 5.312 byte dan delapan offset clock
cocok antara objek masukan modul dan `core.o` kandidat. Offset
`clock_task_mult` tetap 4.168 byte. Saat idle, DPT memakai clock
berskala, sementara VIP mengukur waktu eksekusi biasa. Uji runtime
masih perlu mencakup idle, migrasi task dan multiplier 1, 2, 4.

Dibanding paket M4 asal, 501 hash modul identik. Salinan
`single_boot_dlkm.ko` cocok setelah mengecualikan catatan Build ID.
Seluruh 67 tes host lulus, termasuk penolakan Build ID yang berbeda
serta offset yang hilang atau bergeser. Lihat [hasil build independen](#build-independen-m56).

## Acuan M5.2

[Arsip M1 dan M4](BUILD.md#periksa-acuan-beku-m52) memakai pin
`f737500ce56a`, Clang r596125 (22.0.2), arm64 4 KiB dan 130 modul
GKI tanpa strip per build. [Daftar SHA-256](../../experiment/7.3/abi-m5.sha256)
mengunci 20 berkas di luar Git, termasuk konfigurasi, manifest dan
identitas patch. Ekstraksi ulang dari ELF yang sama menghasilkan
empat dump identik dengan arsip. Peringatan tanda bilangan DWARF
tetap muncul. Semua CRC cocok dengan `Module.symvers` masing-masing.

| Cakupan | M1 | M4 | Perbedaan |
|---|---:|---:|---|
| Seluruh ekspor | 17.949 | 18.014 | 33 fungsi dan 32 variabel baru, 0 hilang, 247 CRC berubah |
| Daftar arm64 | 2.886 | 2.886 | 4 CRC berubah |

`stgdiff` melaporkan satu perubahan tipe pada kedua cakupan.
Penambahan `clock_task_mult` memperbesar `struct rq` dari 5.248
menjadi 5.312 byte. Perubahan ini diterima sebagai acuan historis
M4 untuk modul yang dikompilasi bersama kernel tersebut.

### Verifikasi ulang M5.2 pada 14 Desember 2026

**Empat dump ABI identik dengan acuan.** Pada manifest `5b273eb`,
ekstraksi ulang M1 memakai ELF tersimpan yang lulus pemeriksaan
checksum. GKI eksperimen, modul dan Single Boot M4 dibangun ulang
dari pin [M4](#single-boot-m4) di direktori baru. STG memakai
`vmlinux` hasil relink dan 130 modul GKI tanpa strip. Kedua cakupan
mereproduksi selisih pada tabel di atas, termasuk perubahan tipe
`rq` dan keempat CRC KMI. Ekspor `vmlinux` tetap cocok setelah relink.

**Pemeriksaan arsip lengkap gagal pada hasil build ulang.** Sebanyak
18 dari 20 SHA-256 cocok (8/8 M1 dan 10/12 M4). Pemeriksa arsip
berhenti pada `m4/.config`. Pemeriksaan semua hash juga menemukan
`m4/.buildinfo`. Konfigurasi memuat path absolut initramfs. Tanpa
arsip asli, belum dapat dipastikan apakah hanya path itu yang berubah.
Untuk `.buildinfo`, empat nilai berikut menjelaskan seluruh selisih
hash terhadap metadata [build awal](#single-boot-m4).

| Nilai build ulang | Hasil |
|---|---|
| Initramfs Zstandard | 25.157.716 byte |
| Image.lz4 | 46.297.122 byte |
| Boot sebelum footer dan padding | 46.305.280 byte |
| MD5 boot final | `bbf0ed77a4211c2c19d01e7354c41a8b` |

Paket eksperimen lulus 16 pemeriksaan checksum internal dan verifikasi
hash AVB dengan vbmeta `NONE`. SHA-256 boot final 64 MiB adalah
`3de4d92dcac7d0db67b1bb5a308be2038faa05dd8534ebd24e8c90c2ca09302e`.
Audit sebelum pengemasan mencocokkan 31.052 impor pada 522 modul.
Staging memeriksa 502 modul tanpa simbol hilang atau CRC yang berbeda.
Seluruh 53 tes host lulus. Acuan beku dipertahankan. Audit PS6 tidak
diulang. Verifikasi lokal 8/8, ABI resmi dan uji perangkat tetap
**NOT RUN**. Jangan flash atau merilis image ini.

### Uji penyebab CRC scheduler

Kompilasi ulang `kernel/sched/core.o` dan `build_policy.o` dengan
flag M4 dan bandingkan hasil `gendwarfksyms --stable`. Kontrol cocok
dengan 178 CRC M4. Pada varian uji, overlay Clang menghapus anggota
`clock_task_mult` di `sched.h` dan mengalihkan kedua akses di `pelt.h`
ke `per_cpu(x6871_clock_task_mult, cpu_of(rq))` dengan deklarasi
`DECLARE_PER_CPU(u64, x6871_clock_task_mult)`. Hanya entri `s#rq`
yang berubah dalam keluaran `--symtypes` kedua objek.

| Simbol KMI | M4 dan kontrol | Varian per CPU dan M1 |
|---|---|---|
| `__traceiter_sched_set_state_tp` | `0x04b1607d` | `0xab851fce` |
| `sched_set_fifo`, `sched_set_fifo_low` | `0xbfe7ab07` | `0xc7417d1a` |
| `wake_up_process` | `0x7a475dd0` | `0x27915fc3` |

Sebanyak 83 CRC kembali ke nilai M1. Seluruh 176 ekspor kedua objek
yang juga tersedia di M1 kini cocok. Dua ekspor baru adalah
`__sched_proxy_exec` dan `__scx_switched_all`. Uji ini menjelaskan
keempat CRC KMI. Dampak pada 164 CRC lainnya belum diuji.

**Keputusan.** Pertahankan implementasi PELT M4. Kompilasi pembanding
`scheduler/fair.o` MediaTek menghasilkan 18 peringatan prototipe yang
sama pada kedua varian. Pemeriksaan `llvm-nm -u` menemukan satu impor
baru pada varian per CPU, yaitu `x6871_clock_task_mult`. Jalur DPT
memerlukan akses ke clock saat idle. Perubahan ini memerlukan
penyimpanan dan antarmuka baca lintas modul, build ulang kernel dan
modul, serta uji idle, migrasi dan perubahan multiplier. Varian uji
hanya dikompilasi sebagai objek terpisah dan tidak masuk image.

## Cakupan lokal M5.3

[Daftar X6871](../../experiment/7.3/abi/x6871/x6871.raw) menambah
**1.075 simbol** pada 2.886 simbol arm64. Hasil penyaringan dump M4
memuat tepat **3.961 simbol**. Seluruh CRC cocok dengan ekspor M4.
[Inventaris](../../experiment/7.3/abi/x6871/consumers.tsv) mencatat
penyedia, CRC kedua build dan nama modul untuk setiap simbol tambahan.

Pengukuran memakai [paket M4 hasil build ulang](#verifikasi-ulang-m52-pada-14-desember-2026).
Pemeriksa membaca 502 modul dari initramfs, mencocokkan hash modul
dan memverifikasi tanda tangan 90 modul GKI. Dari 90 modul itu, 85
terproteksi dan lima modul CoreSight tetap diperiksa sebagai konsumen
biasa. Pengecualian proteksi hanya berlaku untuk penentuan cakupan.
CRC dan penyedia tetap diperiksa untuk semua modul.

| Ekspor tambahan dari vmlinux | Simbol | Pasangan impor | Modul pemakai |
|---|---:|---:|---:|
| CRC sama dengan M1 | 1.023 | 3.033 | 323 |
| CRC berbeda dari M1 | 32 | 103 | 37 |
| Baru di M4 | 20 | 22 | 5 |
| Total unik | 1.075 | 3.158 | 324 |

Satu modul dapat masuk beberapa baris. Dari 1.844 nama di luar daftar
arm64 yang disediakan kernel, 769 hanya dipakai kelompok terproteksi.
Sebanyak 2.415 nama lain disediakan modul dan tetap diperiksa melalui
dependensi antarmodul. Daftar lokal tidak menambahkan ekspor ke kernel.

- Dari 32 simbol dengan CRC berbeda, scheduler memakai 23. Sebanyak
  12 modul memakai `runqueues`, termasuk CPUFreq, Core Control, Task
  Turbo dan VIP Engine. Periksa ulang seluruh pemakai jika layout
  scheduler berubah. Uji per CPU M5.2 belum mengisolasi penyebab
  setiap perubahan CRC.
- Dua puluh ekspor baru mencakup 15 tracepoint, dua static key dan
  tiga fungsi untuk kapasitas task, registrasi RVH dan kueri Binder.
  Lima pemakainya adalah scheduler, CPUFreq, Task Turbo, VIP Engine
  dan Hiber. Hook prioritas Binder dipakai bersama Task Turbo dan VIP.
- Dari 1.075 nama, 706 memakai `EXPORT_SYMBOL_GPL` dan 369 memakai
  `EXPORT_SYMBOL`. Sebanyak 629 nama hanya punya satu pemakai di luar
  kelompok terproteksi. Tinjau ulang kebutuhan itu bila modul berubah.

Dua [ekstraksi M5.3](BUILD.md#reproduksi-m53) dari paket yang sama
menghasilkan empat berkas identik. SHA-256 STG gabungan adalah
`215c7d63260ab3bd2058e0c98e34bf4d659a020a66dc724db663d7e5a6f101d7`.
Seluruh 58 tes host lulus. Perbedaan metadata arsip M5.2 tetap tercatat.
Verifikasi independen dicatat pada [M5.6](#build-independen-m56).

## Verifier lokal M5.4

Dua audit pada paket M4 yang sama menghasilkan laporan terpisah.

- [Kontrol lokal](BUILD.md#verifikasi-lokal-m54) lulus **8/8** (kode 0).
  STG yang diekstrak ulang memuat 3.961 simbol dengan SHA-256
  `215c7d63260ab3bd2058e0c98e34bf4d659a020a66dc724db663d7e5a6f101d7`.
  Nama, CRC dan tipe cocok dengan acuan M5.3. M4 juga membentuk acuan
  itu sehingga hasil ini hanya menguji verifier.
- [Audit PS6](#audit-sementara-m5) tetap **6/8** (kode 1). Pemeriksaan
  6 dan 7 gagal. Daftar tambahan lokal tidak berlaku pada audit PS6.

Seluruh 64 tes host lulus, termasuk penolakan perubahan ukuran
`struct rq` dari 5.312 menjadi 5.320 byte pada STG uji dengan CRC tetap.
Mode lokal juga menolak acuan hilang atau berubah. Kontrol ini hanya mencakup paket M4.

## Audit sementara M5

[Audit M5](BUILD.md#audit-sementara-m5) memakai
[Gerrit 4468023 PS6](https://android-review.googlesource.com/c/kernel/common/+/4468023/6)
untuk arm64 4 KiB. Status masih `NEW`. SHA-256 berkas STG
`f0498e2f97d950ad30931896a57de0df2d85c55fa701c2055029419f682cb072`.
Pemeriksaan berakhir dengan kode 1. Build dan image M4 tidak berubah.

| Pemeriksaan | Hasil | Bukti |
|---|---|---|
| 1. Sumber dan pin | Lulus | Checkout utama bersih. Salinan eksperimen sesuai dengan seri M3 dan patch M4. SHA kedua repo modul cocok dengan `.buildinfo` |
| 2. KMI dan vermagic | Lulus | Seluruh 502 modul cocok persis dengan rilis Android 18 generasi 0, halaman 4 KiB dan flag GKI |
| 3. Ekspor terproteksi | Lulus | 85 dari 90 modul GKI terproteksi, tanpa benturan. Tanda tangan seluruh 90 modul valid |
| 4. Boot awal dan recovery | Lulus | Termasuk dependensi, 169 modul boot awal dan 217 modul recovery memenuhi kebutuhan simbol serta CRC masing-masing |
| 5. Seluruh set lokal | Lulus | 30.139 impor berversi cocok pada set M4 |
| 6. CRC terhadap PS6 | Gagal | 10.556 pasangan modul dan simbol berbeda, mencakup 1.210 simbol unik dan seluruh 502 modul |
| 7. Impor vmlinux di luar KMI | Gagal | 3.158 pasangan pada 324 modul, mencakup 1.075 simbol unik |
| 8. Daftar muat | Lulus | Urutan, fase firmware, pemicu, isi arsip, dependensi dan daftar recovery cocok |

**Mengapa semua modul terdampak.** Setiap modul mengimpor
`module_layout`, termasuk pemicu. CRC lokal `0x667b41e0` sama dengan
M1 dan berbeda dari `0x26446ded` pada PS6. Mengganti modul vendor saja
tidak menyelesaikan perbedaan ini. Jangan menimpa CRC atau mematikan
pemeriksaan versi modul.

**Pengaruh patch lokal.** Dump STG memakai `vmlinux` hasil relink
beserta 130 modul GKI tanpa strip, lalu disaring dengan daftar Kleaf.
Seluruh 2.886 CRC cocok dengan ekspor lokal. Ekstraktor memperingatkan
tentang interpretasi tanda bilangan pada atribut DWARF. Dibandingkan
PS6, `stgdiff` menghasilkan kode 4, satu simbol tambahan, nol
penghapusan dan 2.122 CRC berbeda. Daftar nama dengan CRC berbeda
identik dengan M1. Ada 49 struktur berubah, termasuk 41 perubahan ukuran.

Perbandingan langsung STG M1 dan M4 hanya menunjukkan perubahan tipe
`struct rq` dari 5.248 ke 5.312 byte serta empat perubahan CRC pada
`__traceiter_sched_set_state_tp`, `sched_set_fifo`, `sched_set_fifo_low`
dan `wake_up_process`. Angka empat ini berlaku untuk daftar tersaring.
Selisih seluruh ekspor `notrim` tetap [247 CRC](#integrasi-m35).

**Cakupan impor.** Dari 4.259 nama di luar daftar mentah M4, 1.844
berasal dari vmlinux dan 2.415 dari modul lain. Pemeriksaan 7
mengecualikan konsumen GKI terproteksi sesuai verifier acuan.
Sebanyak 1.055 dari 1.075 nama tersebut sudah diekspor M1. Sisanya
adalah 15 tracepoint yang dipulihkan, dua static key scheduler,
`android_task_vendor_data_size`, `android_rvh_probe_register_batch`
dan `rust_binder_scan_pending`. Ekspor lokal ini perlu ditinjau jika
beralih ke GKI dengan pemangkasan simbol.

**Struktur dan callback.** Audit `vb2_dc_buf`, tujuh struktur yang
dipantau dan 110 header privat lulus. KCFI pada image hasil relink
mencocokkan 90 pasangan langsung. Pemeriksaan terpisah mencocokkan
tujuh RVH dan tiga callback UFS. Dua nama `charger` berasal dari
objek data `tc_charger_device` dan `tc_charger_driver`. MET tidak
masuk arsip. Tinjauan inline PELT menunjukkan `READ_ONCE` membaca
pergeseran 0, 1 atau 2 setelah validasi multiplier. Jalur idle DPT
menggunakan `rq_clock_task_mult` dan VIP tetap memakai `rq_clock_task`.
Makro registrasi RVH memeriksa tipe saat kompilasi. Bukti statis ini
belum menguji penguncian dan perilaku callback saat boot.

## M5.1 — Kebijakan ABI lokal

[Kebijakan M5.1](PLAN.md#abi-lokal-x6871) sudah ditetapkan untuk X6871
`notrim`. Saat M5.1, verifikasi lokal **NOT RUN**. Hasil PS6 tetap **6/8** dan
ABI resmi **NOT RUN**. Uji perangkat belum dibuka.

Penyaringan ulang dump lengkap M4 (18.014 simbol) menghasilkan 2.886
simbol dengan SHA-256 yang sama seperti dump terfilter audit M5
(`b492af562f0fb32b73d0570eb032b77746e6c79eba966c743c10578a5d548c45`).
Ini belum menguji build independen.

## Single Boot M4

[Pengemasan eksperimen](BUILD.md#single-boot-eksperimen-m4) memakai
hasil [integrasi ulang M3.5](#integrasi-m35) dan
[patch Single Boot](../../experiment/7.3/patches/single-boot/README.md).
Rilis, sertifikat dan ekspor `vmlinux` beserta CRC tetap sama.
Repo device `380ea964fd06` dan vendor `57d846709b26` bersih.

| Artefak | Ukuran dalam byte | Batas |
|---|---:|---:|
| Initramfs Zstandard | 25.152.980 | Tertanam di Image |
| Image mentah | 69.861.888 | 115 MiB |
| Image.lz4 | 46.292.171 | Muatan boot |
| Boot v4 sebelum footer dan padding | 46.297.088 | 64 MiB |
| Boot v4 final | 67.108.864 | 64 MiB |

`boot-single-7.3-experimental-rama982.img` memiliki MD5
`bc6a582a57f7482acb60c2c065783b5d` dan SHA-256
`c972c3b13110cc1560c303572e8430c881c99fb99cd9a092ef767d74eec22298`.
Hash AVB SHA-256 lulus dengan algoritme vbmeta `NONE`. Image tidak
ditandatangani dengan kunci produksi. Unpack menghasilkan kernel yang
identik dan ramdisk boot berukuran nol. DTB dan DTBO stock tidak diubah.

- Dari 522 modul M3.5 dan satu pemicu, 21 modul tidak terjangkau
  dikeluarkan. Sebanyak 502 modul lolos pemeriksaan simbol, 30.139
  impor berversi, dependensi, KMI, halaman 4 KiB dan vermagic.
  Seluruh 90 modul GKI cocok byte demi byte dengan sumber dan lulus
  pemeriksaan PKCS#7, termasuk IncFS, ZRAM, zsmalloc, cfg80211 dan mac80211.
- Daftar awal memuat 165 nama dan pemicu. Recovery memuat 215 nama
  tanpa pemicu. Fase pertama memuat 316 modul termasuk IncFS, Task
  Turbo lalu VIP Engine. Fase pasca-vendor memuat 17 modul mulai dari
  cfg80211 dan mac80211. Daftar recovery tumpang tindih dengan boot normal.
- `modules.json` mencatat 8.140 pasangan impor dan modul di luar daftar
  arm64, mencakup 4.259 nama unik pada 460 modul. Hitungan ini juga
  mencakup impor antarmodul. Tinjau penyedianya di M5 bersama
  [selisih STG sementara](#abi-sementara-aosp).
- 45 tes repo lulus. Boot, waktu muat, firmware, perilaku modul stock,
  kapasitas aktual data task dan penggunaan flag Binder 0x80 oleh SP20
  masih perlu [uji perangkat](M3.6.md#uji-perangkat-yang-tersisa).

## Revisi dasar M1 dan M2

[Manifest 7.3](../../experiment/7.3/local_manifest-7.3.xml) dan HEAD
52 proyek cocok setelah sinkronisasi. Cabang default kedua repo modul
tetap 6.18. [Panduan build](BUILD.md#build-gki-dan-analisis-mgk)
menjelaskan cara memperbarui workspace M0 atau M1.

| Komponen | Revisi |
|---|---|
| AOSP | Manifest `738ede0f697c`, common `f737500ce56a` tanpa patch, Kleaf `f52b9bdfe10e` |
| Aturan Motorola | `bazel_common_rules` `945be1eb455a`, `bazel_mgk_rules` `1c28234db362` dengan [patch pada salinan](../../experiment/7.3/patches/) |
| Device | [38 commit M2](https://github.com/ramabondanp/alps-kernel_device_modules/compare/e0161c185154a493feafd8241511d1485cd4aa7d...4a8f0e0df7ebb2d3c06a79e616ff6c21b7f2dad3), dari `e0161c185154` ke `4a8f0e0df7eb` |
| Vendor | [9 commit M2](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/compare/dd8e99dde2bc64efd5fe7f697c9c802156e2e433...39efbfedd3141d3b3f4dd782d815357f86fcfa9b), dari `dd8e99dde2bc` ke `39efbfedd314` |
| Toolchain | Bazel 9.2.0, Clang `r596125`, Rust `1.98.1.p1` dari `linux-musl-x86` |

## ABI sementara AOSP

Pada 13 Desember 2026, [Gerrit 4468023, patch set 6](https://android-review.googlesource.com/c/kernel/common/+/4468023/6)
masih berstatus `NEW` di `android18-7.3`. [Revisi `0df0d0e657e8`](https://android.googlesource.com/kernel/common/+/0df0d0e657e8dacfecae11e4b7d522ec73bb54f0)
mengisi `gki/aarch64/abi.stg` dan mengaktifkan `kmi_enforced` untuk
`kernel_aarch64` (4 KiB). [Versi 16 KiB](https://android-review.googlesource.com/c/kernel/common/+/4468644)
ditinjau terpisah. Revisi 4 KiB memakai Linux 7.3.0. Pin GKI M1
`f737500ce56a` memakai Linux 7.3.1.

Pada [perbandingan dua STG](BUILD.md#bandingkan-abi-sementara-aosp),
`stgdiff` mengembalikan kode **4** (ada perbedaan). Dibandingkan dengan
Gerrit, daftar KMI M1 memuat satu simbol tambahan,
`__ieee80211_create_tpt_led_trigger`. Tidak ada simbol yang hilang.
Laporan mencatat **48 struktur berubah**, termasuk 40 yang ukurannya
berubah. Contohnya, `struct rw_semaphore` bertambah dari 32 ke 40 byte
dengan [tambahan data vendor](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/include/linux/rwsem.h#68).
Ukuran `struct cpufreq_policy` berubah dari 768 ke 792 byte dan
`struct ufs_hba` dari 5.216 ke 5.240 byte.

Ekstraksi STG memberi peringatan tentang tanda bilangan pada sebagian
atribut DWARF. Seluruh **2.886 CRC** di STG lokal yang disaring cocok
dengan `Module.symvers` M1. Tabel berikut membandingkan CRC Gerrit dengan
ekspor M1. Dari 4.617 nama impor kuat (`U` pada `llvm-nm -u`) di 448
objek M2, baris kedua hanya mencakup nama yang diekspor M1. Setiap
nama dihitung sekali.

| Cakupan | Nama unik | CRC sama | CRC berbeda | Di luar STG Gerrit |
|---|---:|---:|---:|---:|
| Simbol STG Gerrit terhadap ekspor GKI M1 | 2.885 | 763 | 2.122 | 0 |
| Impor M2 yang ditemukan dalam ekspor GKI M1 | 2.424 | 424 | 930 | 1.070 |

CRC `module_layout` berubah dari `0x26446ded` di Gerrit ke `0x667b41e0`
di M1. Angka 930 menunjukkan perbedaan CRC antara **dua acuan GKI**
untuk nama yang dipakai M2. Karena objek M2 belum melalui `modpost`,
CRC modul OOT final belum dapat dinilai.

Semua 53 tracepoint Android yang diimpor M2 termasuk dalam 1.070
nama di luar STG. GKI lokal `notrim` mengekspornya. Kedua [static key
scheduler](#bukti-awal-untuk-m3) tetap tidak ada dalam STG maupun
ekspor GKI. Lanjutkan M3 dengan `Module.symvers` dari set build yang
sama. Jalankan verifikasi resmi saat revisi ABI dan GKI yang sesuai
sudah tersedia.

## Hasil M2

Baseline manifest `2ae129a6d750`. Kedua repo modul memakai cabang
`x6871-android18-7.3`. Keempat SHA-256 M1 tetap cocok. Perintah
[`build.sh objects`](BUILD.md#kompilasi-objek-oot-m2) lulus dengan
pin di atas dan empat pekerjaan paralel.

| Pemeriksaan | Hasil |
|---|---|
| Konfigurasi perangkat | Allowlist langsung berubah dari 413 ke 409 target. Kleaf menyiapkan 442 aturan DDK termasuk dependensi, empat konfigurasi khusus (Mali dan GPS) serta `modules_prepare`. Satu target dapat menghasilkan lebih dari satu objek modul. |
| Kompilasi | 448 objek modul ELF64 AArch64 unik di `modules.order`. Kbuild membaca Kbuild dan flag hasil DDK. Peringatan lama tentang prototipe tetap terlihat dengan `-Wno-error=missing-prototypes`, seperti pada profil stabil. |
| Daftar X6871 | Dari 422 nama unik di fase awal, DLKM, fase kedua dan on-demand, 413 punya objek OOT, satu memakai `cfg80211.ko` GKI dan delapan menunggu build in-tree MGK. Inventaris ini belum membuktikan urutan dependensi. |
| Staging | Vendor memuat 205 nama dalam `modules.txt` dan 187 dalam `modules.load`. ODM memuat 54 di kedua daftar. Modul GKI `cfg80211`, `mac80211`, `zram` dan `zsmalloc` keluar dari kedua partisi. Pertahankan `incrementalfs` dari GKI. |
| Pemeriksaan host | 22 tes manifest, lima tes allowlist, layout `vb2_dc_buf`, tujuh struct yang dipantau dan 110 header privat lulus. Pesan 47 commit modul lulus checkpatch. Diff akhir kedua repo modul tanpa error checkpatch, dengan 11 peringatan kode. |
| Batas pengujian | Build objek memakai direktori sumber lokal. Isolasi input setiap aksi DDK, ekspor antar-modul, CRC, tanda tangan dan pemuatan `.ko` perlu dibuktikan terpisah. Kernel 6.18 tidak dibangun ulang. |

### Modul yang ditunda

| Modul | Dampak dan penanganan |
|---|---|
| `hiber` | Empat hook Binder hilang. Profil minimum menunda pelacakan transaksi oleh Hiber dan mempertahankan Rust Binder. |
| `task_turbo` dan `vip_engine` | Tujuh nama hook hilang, termasuk dua yang dipakai bersama. VideoGo dan Loom tidak memasang pengaturan VIP Engine. Jalur afinitas dan prioritas dari scheduler tetap dikompilasi. |
| `mtk-vcodec-sys-api` | Penyedia callback `set_task_priority` bergantung pada VIP Engine. Encoder, decoder dan kode bersama codec tetap dibangun. Uji performa belum dilakukan. |
| `irq_monitor` | Konfigurasi user sudah menonaktifkannya. Patch MGK menghapus dependensi transitif yang hanya akan menghasilkan modul berisi lisensi. Target ini sebelumnya di luar allowlist langsung. |

### Eksperimen awal M3

Pada salinan `common` berbasis `f737500ce56a`, uji kompilasi
`core.o`, `build_policy.o`, `fair.o` dan `vendor_hooks.o` dengan konfigurasi
MGK X6871 lulus. `llvm-nm` menemukan penanda ekspor kedua static key
serta tiga hook untuk NOHZ, utilisasi dan pemilihan task fair.

Pada [M3.1](BUILD.md#uji-scheduler-m31), commit modul `ff2fc9a7afa3`
di atas pin `4a8f0e0df7eb` memulihkan tiga registrasi. Kompilasi `scheduler.o`,
`cpufreq_sugov_ext.o` dan `mtk_core_ctl.o` lulus. Impor tracepoint
cocok dengan ekspor objek GKI dan titik panggil di `fair.o`.
`llvm-nm` juga mengonfirmasi penyedia kedua static key,
`raw_spin_rq_lock_nested`, `__balance_callbacks` dan callback
`hook_cpu_util_cfs_boost`. Kconfig vendor dan prototipe lama masih
menghasilkan peringatan. Registrasi saat boot, interaksi VIP dengan
EEVDF dan proxy execution, serta perilaku NOHZ belum diuji di perangkat.

Pada [M3.2](BUILD.md#uji-pelt-m32), build ulang keempat objek kernel
dan tiga modul di direktori baru lulus pemeriksaan M3.1 dan notifier
PELT. `llvm-dwarfdump` menunjukkan ukuran `struct rq` naik dari 5248
ke 5312 byte. Offset `clock_task` tetap 0x1040, `clock_task_mult` memakai
0x1048 dan `clock_pelt` bergeser ke 0x1050. Ukuran dan offset clock
cocok antara `core.o` dan ketiga objek modul pada masing-masing build.
Ini perubahan layout internal. Kompatibilitas KMI belum terbukti.
Sebanyak 27 tes host lulus. Gearless tetap nonaktif. Perilaku sysctl
dan callback saat runtime belum diuji.

Pada cabang modul `x6871-android18-7.3`, perubahan scheduler
[`ff2fc9a7afa3`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/ff2fc9a7afa39b7bce6a3aca20e80f14f56a9bea)
dan PELT [`e70693010aa7`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/e70693010aa76c11eebd1e1d2c54ef9db9455fed)
tersedia langsung di repo device. [Profil full](../../experiment/7.3/MODULES.md)
memakai checkout bersih pada commit PELT. Build ulang tanpa patch
modul lulus uji simbol dan menghasilkan ukuran serta offset `rq` yang
sama dengan hasil M3.2 sebelumnya. Profil `minimal`
tetap pada `4a8f0e0df7eb`. Pin vendor tetap `39efbfedd314`.

### Task Turbo M3.3

[Uji objek](BUILD.md#uji-task-turbo-m33) memakai commit device
[`04b553a1fdfe`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/04b553a1fdfe090dc2a2aea58deeb6282097bcc2)
dan patch pada salinan GKI. Pin minimum, vendor dan AOSP tidak berubah.
Uji scheduler dan PELT tetap lulus. `llvm-nm` mencocokkan titik panggil,
definisi, ekspor dan impor `task_turbo.o` untuk kelima hook berikut.

| Hook | Titik panggil |
|---|---|
| `android_rvh_set_task_comm` | `__set_task_comm` setelah perubahan nama |
| `android_rvh_set_user_nice` | `set_user_nice` sebelum validasi dan lock runqueue |
| `android_vh_alter_futex_plist_add` | `__futex_queue` sebelum penyisipan bawaan |
| `android_vh_cgroup_set_task` | `__cgroup1_procs_write` setelah percobaan migrasi |
| `android_vh_alter_rwsem_list_add` | Antrean reader dan writer yang sudah berisi waiter |

DWARF menunjukkan ukuran `struct rwsem_waiter` 48 byte dan offset
enam field sama di kedua objek. Demi mempertahankan handoff, waiter
turbo tetap di belakang kepala antrean. Uji runtime untuk kebijakan ini
dan urutan futex masih diperlukan.

Dua kompilasi menghasilkan daftar 81 impor kuat yang sama. Sebanyak
14 nama cocok dengan ekspor tracepoint pada dua objek vendor hooks,
empat dengan scheduler, satu dengan cpufreq dan 61 lainnya dengan
`Module.symvers` M1. Kbuild menghasilkan `__this_module` saat
`modpost`. Perbandingan nama ini belum menguji CRC pada set final.

### Rust Binder M3.4

[Uji objek](BUILD.md#uji-rust-binder-m34) memakai perubahan device
[Task Turbo dan VIP](https://github.com/ramabondanp/alps-kernel_device_modules/commit/5dc1e7300f441f0bc02c7db3d8d293e84d81aebe)
serta [Hiber](https://github.com/ramabondanp/alps-kernel_device_modules/commit/1e48fff6ac1df84e43f9801929edbb6e3cf21701).
Pin `full` maju ke `1e48fff6ac1d`. Pin minimum, vendor dan AOSP tetap.
Seri lima patch berhasil dilepas dan diterapkan ulang pada salinan
`common` dengan hasil tree identik. Konfigurasi MGK memakai
`CONFIG_ANDROID_BINDER_IPC_RUST=y` dengan Binder C nonaktif.

`llvm-nm` mencocokkan panggilan Rust, definisi jembatan C, ekspor
tracepoint dan impor enam objek modul. [Tujuh hook lokal](../../experiment/7.3/patches/common-7.3/RUST-BINDER.md)
menggantikan fungsi callback lama dengan antarmuka berbeda.

| Objek | Simbol yang diperiksa |
|---|---|
| `task_turbo` | Inisialisasi transaksi, pewarisan dan pemulihan prioritas |
| `vip_engine` | Pasangan hook prioritas serta ekspor untuk tiga konsumen |
| `hiber` | Permintaan, balasan, alokasi, status antrean dan fungsi kueri `rust_binder_scan_pending` |
| `videogo` | `enforce_ct_to_vip` |
| `mtk_game` | `vip_loom_select_cfg_apply` |
| `mtk_vcodec_sys_api` | `set_task_priority` |

`CONFIG_MTK_SCHED_FAST_LOAD_TRACKING` nonaktif sehingga jalur
`vip_loom_flt_cfg_apply` belum diuji. Konfigurasi minimum tetap menunda
modul. Uji objek ini belum
membuktikan registrasi hook, pemulihan prioritas atau laporan Hiber
saat berjalan di perangkat.

### Integrasi M3.5

[Build profil full](BUILD.md#integrasi-m35) memakai `common`
`f737500ce56a` dengan [delapan patch](../../experiment/7.3/patches/common-7.3/series).
[Pin device dan vendor](../../experiment/7.3/full.lock) memuat perbaikan
graf X6871, impor namespace IIO, probe ATF, kelas trace xHCI dan
callback FPSGO. Konfigurasi `user` mengaktifkan Task Turbo dan
VIP Engine sebagai modul serta mempertahankan Rust Binder.

Setelah M3.6, uji balik dan penerapan ulang seri cocok dengan indeks
build. SHA-256 daftar checksum seri beserta delapan patch adalah
`e99e5b56659f2a66c51c341a3c41b6652b438195ee3dddd54027c4d30e82e62a`.
Dibandingkan build awal M3.5, hanya ekspor
`android_rvh_probe_register_batch` yang bertambah. Semua CRC lama
tetap sama.

Ketiga target GKI lulus. Rilis `7.3.1-android18-0-gf737500ce56a-dirty-4k`
menghasilkan 90 modul produksi dan 40 KUnit. Urutan `system_dlkm`
sama dengan M1. Hasil `notrim` memuat 18.014 ekspor. Dibandingkan M1
terdapat 65 tambahan, nol penghapusan dan 247 perubahan CRC.
Dari 2.885 simbol STG Gerrit 4468023 PS6, seluruh nama ditemukan,
763 CRC cocok dan 2.122 berbeda. Status Gerrit masih `NEW`.
Verifikasi ABI resmi tetap **NOT RUN**.

| Artefak GKI eksperimen | SHA-256 |
|---|---|
| `Image` | `0b4879ebcfd7d79503de512d07888114b6ad796d575964890bb3823d1881b82c` |
| `vmlinux` | `8cc41771bbbdf8cc3f96e6bc6cda13e688bac4e0af2e86921f4d5f3b38ec6e16` |
| `Module.symvers` | `880f1bd71a21f0cae7355bb4add4aa1237aa2497a089f3e03186cb95212607e2` |
| `system_dlkm.modules.load` | `e548d337fed74034224fa4f78b6d87f778294e2dae0058d5e26237698f657b02` |

DWARF `vmlinux`, scheduler, Core Control dan CPUFreq menunjukkan
ukuran `rq` 5.312 byte serta delapan offset jam yang sama.
`struct mtk_task` berukuran 472 byte. Dengan alokasi 512 byte dari
bootarg stock, tersedia selisih 40 byte. Scheduler memeriksa
[kapasitas aktual](../../experiment/7.3/patches/common-7.3/TASK-VENDOR-SIZE.md)
saat inisialisasi. Nilai saat boot masih harus diuji di perangkat.

Percobaan pertama `modpost` in-tree menemukan sembilan impor
`pinctrl-mt6858` tanpa penyedia di GKI. Overlay X6871 menonaktifkan
driver tersebut dan mempertahankan `CONFIG_PINCTRL_MT6895=m`.

Build akhir memakai device `380ea964fd06`, vendor `57d846709b26`
dan toolchain yang sama dengan M1. SHA-256 konfigurasi GKI adalah
`d5bc183222e9e172619f37b39651085236e2d6ab1e833da80cde26de754e66f6`
dan konfigurasi MGK
`ffeeadcfdcf8647988f714d2b1faa123425f8fb24e61a950c31dbb667259edb3`.

- `modpost` in-tree lulus untuk 150 modul. Sebanyak 446 target DDK
  menghasilkan 452 modul OOT AArch64. Antarvarian terdapat 276
  ekspor ganda. Jangan memuat seluruh varian bersamaan.
- Daftar X6871 memuat 425 nama unik. Profil `full` mengeluarkan
  GT9886 dari daftar vendor karena `gt9886` dan `tui-common` sama-sama
  mengekspor `tpd_enter_tui` dan `tpd_exit_tui`. GT9886 tetap dibangun
  sebagai alternatif. Daftar muat mempertahankan GT9916.
- Penautan ulang 416 modul OOT pilihan lulus `modpost` dengan 72
  peringatan `MODULE_DESCRIPTION`. Bersama 90 modul produksi GKI
  dan 16 tambahan MGK, audit memeriksa 522 modul. Seluruh 31.052
  impor berversi (6.159 unik) cocok. Tidak ada selisih `vermagic`,
  CRC atau dependensi. `depmod -ae -F System.map` menghasilkan 522
  entri tanpa diagnostik. Semua dependensi dalam urutan muat 414
  modul muncul sebelum pemakainya. Task Turbo di posisi 297 dan
  VIP Engine di posisi 298.
- Pemindai KCFI mencocokkan 90 pasangan langsung. Pemeriksaan
  terpisah mencocokkan enam RVH Task Turbo, satu RVH VIP Engine,
  tiga callback UFS dan lima callback MET. Dua nama `charger`
  lainnya berasal dari `tc_charger_device` dan `tc_charger_driver`.
  Registrasi dan eksekusi callback masih perlu diuji di perangkat.

### Bukti awal untuk M3

Pengukuran berikut memakai profil minimum tanpa patch GKI eksperimen.

`llvm-nm -u` menemukan 53 tracepoint Android unik pada delapan objek.
Semuanya ada di `Module.symvers` GKI lokal. Tidak satu pun dari
[15 nama historis](PORTING-ANALYSIS.md#3-gap-kmi-dan-vendor-hook)
masih diimpor. Sebelas hilang bersama modul opsional. Empat lainnya
berasal dari registrasi scheduler yang ditunda, yaitu
`android_rvh_cpu_util_cfs_boost`, `android_rvh_find_new_ilb`,
`android_rvh_replace_next_task_fair` dan `android_vh_sched_pelt_multiplier`.
`vip_init` tetap ada dalam objek scheduler.

- `scheduler` mengimpor `__sched_proxy_exec` dan `cpufreq_sugov_ext`
  mengimpor `__scx_switched_all`. Keduanya tidak ada dalam ekspor GKI.
  `__balance_callbacks` dan `raw_spin_rq_lock_nested` tersedia.
  Masih perlu `modpost` untuk mengetahui seluruh kekurangan impor.
- Bangun `arm_dsu_pmu`, `drm_display_helper`, `drm_dma_helper`,
  `industrialio-triggered-buffer`, `kfifo_buf`, `reboot-mode`,
  `syscon-reboot-mode` dan `thermal-generic-adc` dari `common`
  dengan konfigurasi MGK. Kedelapan nama tercantum di `mgk_modules.bzl`.
- Bandingkan `kernel.release` MGK dari `modules_prepare`
  (`7.3.1-android18-0-4k`) dengan GKI M1
  (`7.3.1-android18-0-gf737500ce56a-4k`). Kleaf melewati beberapa
  proyek di luar root MGK saat menentukan revisi. Periksa asal revisi
  dan `vermagic` pada build final sebelum staging.
- Periksa pemilihan CPU penyeimbang NOHZ saat CPU dijeda, kapasitas
  data task dan perilaku Binder. Audit juga pasangan callback UFS.
  Pada pin ini, pengiriman memerlukan `hba->monitor.enabled`, sedangkan
  callback selesai tetap dipanggil di luar kondisi itu.

## Hasil M1

| Pemeriksaan | Hasil |
|---|---|
| Build GKI | Tiga target lulus, 1.217 aksi dalam 26 menit 59 detik dengan empat pekerjaan paralel. Ulang dengan pin final memakai 1.214 hasil cache dan selesai dalam 33 detik. |
| Konfigurasi | Arm64 4 KiB, KMI 0, Rust, CFI, `MODVERSIONS` dan `MODULE_SIG_ALL` aktif. Build lokal `notrim` dengan `CONFIG_LTO_NONE=y`. |
| Modul | 90 modul produksi sesuai daftar MGK dan `system_dlkm.modules.load`. 40 modul KUnit terpisah. Seluruh 90 tanda tangan produksi diverifikasi dengan OpenSSL CMS dan sertifikat publik dari build yang sama. |
| MGK | Analisis `mgk_64_k73_customer_modules_install.user` lulus. `bazel cquery` mengonfirmasi `//common:pahole`, daftar `base`, header scheduler dan devfreq, lima sumber APU serta satu sumber Mali A16W. |
| Header | `check-private-structs.py` lulus untuk `vb2_dc_buf`, tujuh struct yang dipantau dan 109 header privat. Uji kompilasi terpisah untuk `linux/devfreq-governor.h` menghasilkan objek AArch64. |
| Regresi | 19 tes manifest dan lima tes allowlist perangkat lulus. Jalur 6.18 diuji melalui tes host tanpa membangun ulang kernel 6.18. |
| Ruang | Sekitar 4,6 GiB untuk direktori output GKI dan analisis MGK setelah build. Angka ini belum mencakup puncak pemakaian saat kompilasi OOT atau staging. |

### SHA-256 acuan M3

Checksum berikut sama pada build pertama dan pengulangan dengan cache.
Kunci tanda tangan dibuat saat build. Ukur kembali setiap set build baru.

| Berkas | SHA-256 |
|---|---|
| `Image` | `23e3c80bfa0ffd1bc54f4e81b09df916aeddaf92d9cbebc430a26039c5c05265` |
| `vmlinux` | `30330723543aaee6333a6f4e4f31885078bc33c3ff8f9f626510b2b4271d05c2` |
| `Module.symvers` | `80e8dd7add205c9e06c038c58990fea6ce23f1ffaaa756af7d5522f90cdbdb6a` |
| `system_dlkm.modules.load` | `e548d337fed74034224fa4f78b6d87f778294e2dae0058d5e26237698f657b02` |

### Pembanding historis M1

`Module.symvers` berisi 17.949 ekspor, termasuk `__dynamic_pr_debug`
dan dua tracepoint `rwsem` yang kembali di cabang utama. Seluruh 15
[hook historis yang hilang](PORTING-ANALYSIS.md) tetap tidak ditemukan,
demikian pula `__sched_proxy_exec` dan `__scx_switched_all`. Angka 15
berasal dari impor historis 6.18. Lihat [pengukuran objek M2](#bukti-awal-untuk-m3)
untuk profil terkini. Ekspor pada build lokal `notrim` belum menjamin
keanggotaan dalam daftar ABI resmi.
