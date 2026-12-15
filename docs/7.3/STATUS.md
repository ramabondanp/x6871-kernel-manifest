<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Status X6871 di Linux 7.3

Diperbarui: 2026-12-15 (UTC)

> Dokumen ini adalah **sumber tunggal status uji perangkat terkini, matriks
> subsistem, dan hash image rujukan** untuk port eksperimen X6871 di Linux 7.3.

- Analisis akar masalah, bukti log, patch kompatibilitas sementara, dan *known limitation*: [`TRACKER.md`](TRACKER.md)
- Panduan build, pengemasan Single Boot, dan verifikasi lokal 8/8: [`BUILD.md`](BUILD.md)
- Rencana fase M0–M8, kebijakan ABI lokal, dan syarat promosi: [`PLAN.md`](PLAN.md)
- Arsip kronologi bringup M1–M6.1: [`BRINGUP-LOG.md`](../archive/7.3/BRINGUP-LOG.md)
- Arsip prosedur milestone M1–M5.5 & PS6: [`BUILD-MILESTONES.md`](../archive/7.3/BUILD-MILESTONES.md)
- Arsip audit fitur M3.6 & analisis porting awal: [`M3.6-AUDIT.md`](../archive/7.3/M3.6-AUDIT.md), [`PORTING-ANALYSIS.md`](../archive/7.3/PORTING-ANALYSIS.md)

## Ringkasan Terkini (7.3.2 Aktif · M6.2+ · Pasca-D3 di Modul)

**Pin aktif utama 7.3 berada di AOSP `7.3.2` (`3859d07ba248`), sudah boot penuh Android 17 di Infinix GT 20 Pro pada baseline D1 (`715adc54251f`), dan tahap D2 (9 commit atomik UFS/RPMB, Type-C PD/MT6375, MTU3, xHCI, I2C, RTC, Clock — `28368a3`..`e18bd02fd975`) serta D3 (FM `own_lock`, ConnSCP retry bound, RPC/CCMNI IMS flag — device `9c41382`..`21be439`, vendor `08408dc`) selesai di modul dan lulus build penuh + **8/8 ABI lokal** dengan kriteria aktif pada 15 Desember 2026 (kandidat D2/D3 belum diuji boot di perangkat).**
Kriteria ABI lokal aktif memakai ABI build `full` terbaru pada pin + seri patch aktif (tanpa dump STG beku penuh) dengan allowlist `x6871.raw` yang ditinjau; lihat [`PLAN.md`](PLAN.md#abi-lokal-x6871). Audit lokal D2/D3 juga lulus `3/3` private struct dan `0` mismatch KCFI; dump STG D3 identik dengan D2.
Pada uji perangkat `7.3.2` pasca-D1 (14–15 Desember 2026), seluruh perangkat keras utama terdeteksi aktif di `Device Info HW` (Wi-Fi tersambung, dual SIM, layar sentuh `gtx8_spi`, PMIC `mt6375`, audio `fs15xx`/`mt6895mt6368`, NFC `nxp,pn544`, sidik jari `tran_keys`, dan seluruh sensor `lsm6dsvq`/`stk35f62_als`/`Elliptic`/`mmc5603`).

**Item utama yang masih terbuka:**
- Uji boot dan fungsional perangkat untuk kandidat terbaru **7.3.2 + D3** (`21be439`/`08408dc`, belum diuji boot di perangkat — fokus lock FM saat timeout + tune/RDS/volume, batas retry ConnSCP, dan klasifikasi antrean CCMNI/IMS, plus regresi D2: I/O UFS/RPMB, pengisian PD/MT6375, OTG/gadget MTU3/xHCI, I2C, alarm RTC, dan suspend/resume `clkchk`).
- Uji fungsional aktif M7–M8 pada `7.3.2` (kamera, video, panggilan audio, transfer Wi-Fi/BT, GPS, NFC, sidik jari, haptic, LED, Iris5, suspend/deep sleep, sentuhan TWRP ulang di 7.3.2, fungsi root KernelSU 7.3.2, konfirmasi `dmesg` bersih untuk perbaikan workqueue/D1/D2/D3, dan runtime scheduler/PELT/VIP/IncFS).
- Pengulangan [build independen bersih](BUILD.md#build-independen-m56) pada pin `7.3.2` dengan kriteria ABI lokal aktif (ABI build `full` + allowlist `x6871.raw`) sebelum promosi M7/M8.
- **ABI resmi AOSP (`8/8` KMI 1): `NOT RUN`** — pin `common` `3859d07ba248` (`7.3.2`) masih KMI 0 tanpa `gki/aarch64/abi.stg` resmi (menunggu pembekuan KMI 1 AOSP, sekitar Maret 2027).

## Image Rujukan

Identifikasi paket selalu menggunakan **SHA-256** karena builder eksperimen
memakai nama berkas yang sama lintas iterasi.

| Atribut | Kandidat Terbaru: 7.3.2 + D3 (Belum Uji Boot) | Teruji Boot: 7.3.2 + D1 (Android 17 PASS) | Arsip Kontrol: 7.3.1 M6.2 (Boot & TWRP PASS) |
|---|---|---|---|
| Image | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) | `boot-single-7.3-experimental-rama982.img` (standar) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU `32769`, 64 MiB, header v4, AVB `NONE`) | `boot-single-7.3-experimental-rama982.img` (64 MiB, header v4, AVB `NONE`) |
| SHA-256 | Base: `c023c39c882998f8a1da844678d7911311f0b1d83af9a01ca611bc7bbba18020` · KernelSU: `188d67ff5ae88b145a48ea9fb38fb6126afd885e3f9f1ecd41ae2699e0695c70` | Base: `3236f96b3ba524e6f45b843dd90142620d9efc2dbd5f3f39743481a8fbb6e7e1` · KernelSU: `61edf13f765d4632d307d0263298441a741ece25ef4bc57def90fbcc6a4d6cd2` | `3e1d16f0a95621e3d9d2f1c54f029c9de59afa3e0e726a64a290797fbd22ac2e` |
| MD5 | Base: `1095f15a7e4b40a72f19ad6604d8d178` · KernelSU: `5c66e1fb8c8a2c5e298f64b5aada655b` | Base: `df5a6aa94edcc5a9b4b233adf8b78586` · KernelSU: `8f0e14d8627873309fee293a7c7c2d0d` | `83fd62dd17a3bc8ca41db769a151117d` |
| Kernel release | `7.3.2-android18-0-g3859d07ba248-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) | `7.3.2-android18-0-g3859d07ba248-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) | `7.3.1-android18-0-gf737500ce56a-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) |
| Baseline revisi | `common` `3859d07ba248`, device `21be439108fb`, vendor `08408dc02803` (`dirty=0`) | Manifest `9537a20`, `common` `3859d07ba248`, device `715adc54251f`, vendor `373c51c28a58` (`dirty=0`) | Manifest `aaa7012`, `common` `f737500ce56a`, device `380ea964fd06`, vendor `57d846709b26` (`dirty=0`) |
| Seri patch | 10 [`common-7.3`](../../experiment/7.3/patches/common-7.3/series) + 3 [`single-boot`](../../experiment/7.3/patches/single-boot/series) (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) | 10 `common-7.3` + 3 `single-boot` (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) | 10 `common-7.3` + 3 `single-boot` (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) |
| ABI lokal | **8/8 PASS** (kriteria ABI build `full` aktif: `18.060` ekspor STG konsisten, `3.961` cakupan lokal = `2.888` KMI + `1.073` X6871, `0` CRC mismatch, `0` non-KMI; dump `candidate.stg` identik dengan D2) | **8/8 PASS** (kriteria M5.3 saat audit: `3.961` simbol = `2.888` KMI + `1.073` X6871, `0` CRC mismatch, `0` non-KMI) | **8/8 PASS** (kriteria M5.3 saat audit: `3.961` simbol = `2.886` KMI + `1.075` X6871, `0` CRC mismatch, `0` non-KMI) |
| ABI resmi | **NOT RUN** (belum ada `gki/aarch64/abi.stg` KMI 1 resmi) | **NOT RUN** (belum ada `gki/aarch64/abi.stg` KMI 1 resmi) | **NOT RUN** (pembanding diagnostik Gerrit 4468023 PS6: 6/8) |
| Modul & audit statis | `502` modul (`166` first-stage, `215` recovery, `316` fase 1, `17` fase 2; `452` objek OOT, `416` runtime), `90` sig GKI, `3/3` struct privat, `97` KCFI (`0` mismatch), `72/72` unit test | `502` modul (`166` first-stage, `215` recovery, `316` fase 1, `17` fase 2; `22.789` simbol, `0` unresolved), `90` sig GKI, `12` `runqueues` (`5.312` B), `3/3` struct privat, `90` KCFI | `502` modul (`166` first-stage, `215` recovery, `316` fase 1, `17` fase 2), `90` sig GKI, `12` `runqueues` (`5.312` B), `3/3` struct privat, `90` KCFI |
| Uji perangkat | **Belum diuji boot di perangkat** (`device_test=NOT RUN`) | **Boot Android 17 PASS** (15 Desember 2026 WIB; detail di bawah; TWRP & uji fungsional aktif M7 terbuka) | **Boot Android 17 + sentuhan TWRP PASS** (14 Desember 2026) |
| Metode build | Build penuh `full-d3` + `single-d3` dari direktori terpisah (`46.641.152` B base / `47.153.152` B KernelSU unpadded, `JOBS=24`) dengan kriteria ABI lokal aktif | Build penuh `stock` + `full-732` + `single-732` (`46.391.296` B unpadded) dari direktori terpisah | GKI inkremental + relink Single Boot di atas cache M4 |

Arsip kandidat tanpa uji boot: **7.3.2 + D2** (`e18bd02fd975` device,
`373c51c28a58` vendor) — SHA-256 base `ca13fb5f…`, KernelSU `3e15fa03…`;
MD5 base `a5137cc6…`, KernelSU `e0447162…`; `46.612.480` B base /
`47.124.480` B KernelSU unpadded.

## Status Uji Perangkat & Subsistem

Pengujian perangkat terbaru (15 Desember 2026 WIB / 14 Desember 2026 UTC)
dijalankan di **Infinix GT 20 Pro (`Infinix X6871`, Android 17)** memakai
image aktif `7.3.2-android18-0-g3859d07ba248-dirty-4k` di atas.

| Subsistem / Komponen | Status | Bukti / Catatan |
|---|---|---|
| Boot Android 17 | **PASS (7.3.2)** | Masuk userspace penuh (`7.3.2-android18-0-g3859d07ba248-dirty-4k #1 SMP PREEMPT Mon Dec 14 16:34:29 UTC 2026`, `Device Info HW`) dengan modul pasca-D1 (`715adc54251f` + `373c51c28a58`) |
| TWRP & sentuhan recovery | **PASS di 7.3.1 (re-uji 7.3.2 terbuka)** | Sentuhan `gtx8_spi` terbukti aktif di M6.2 (`7.3.1`) dengan patch `firmware_class.path` yang sama (`7341e46`, `f74a5f2`); perlu konfirmasi ulang di 7.3.2 |
| Layar sentuh (`gtx8_spi`) | **Terdeteksi (7.3.2)** | Terbaca di `Device Info HW` (`gtx8_spi (spi2.0)`) dan berfungsi di Android 17; uji report rate / gesture M7 terbuka |
| SensorHub & sensor | **Terdeteksi (7.3.2)** | `lsm6dsvq_acc`, `lsm6dsvq_gyro`, `stk35f62_als`, `Elliptic`, `mmc5603` aktif di `Device Info HW`; konfirmasi `dmesg` bebas warning workqueue menunggu M7 ([`TRACKER.md`](TRACKER.md#31-alloc_workqueue-tanpa-wq_percpuwq_unbound-warning-kernelworkqueuec5951)) |
| Daya & pengisian (`mt6375`) | **Terdeteksi (7.3.2)** | PMIC `mt6375 (i2c 5-0034)` (`USE PMIC`) aktif di `Device Info HW`; uji fast charge & thermal M7 terbuka |
| Seluler / Modem | **Terdeteksi (7.3.2)** | Indikator dual SIM aktif di status bar (`7.3.2`); uji panggilan & data seluler M7 terbuka |
| Wi-Fi (`CONSYS_MT6895`) | **Tersambung (7.3.2)** | `CONSYS_MT6895` terdeteksi dan ikon Wi-Fi tersambung di status bar; uji throughput & Bluetooth M7 terbuka |
| Audio (`fs15xx`, `mt6895mt6368`) | **Terdeteksi (7.3.2)** | Speaker `fs15xx (i2c 6-0034, i2c 6-0035)` & suara `mt6895mt6368` terdeteksi; uji playback/mikrofon/panggilan M7 terbuka |
| NFC (`nxp,pn544`) | **Terdeteksi (7.3.2)** | Terdeteksi di `i2c 3-0028`; uji tap/emulasi kartu M7 terbuka |
| Sidik jari (`tran_keys`) | **Terdeteksi (7.3.2)** | Perangkat terdeteksi di `Device Info HW`; uji enroll/unlock M7 terbuka |
| Kamera, codec video, Mali GPU | **Belum diuji aktif** | Mali `r54p1` terinisialisasi saat boot; uji foto/rekam video/playback/game M7 terbuka |
| Haptic, LED AW22127, GPS, Iris5 | **Belum diuji aktif** | Uji fungsional M7 belum dijalankan |
| Scheduler, PELT, VIP, IncFS | **Belum diuji runtime** | Audit statis & host lulus (termasuk `notify_poll` Rust Binder); uji CPU pause/NOHZ/migrasi, `TF_DEFER_COMPLETE`, kapasitas 512 B, dan instalasi IncFS M7–M8 terbuka |
| Stabilitas & suspend/resume | **Belum diuji** | Uji deep sleep, reboot berulang, suhu, dan daya M8 terbuka |

## Ringkasan Fase M0–M8

Detail lengkap hasil M1–M6.1 tersimpan di [`BRINGUP-LOG.md`](../archive/7.3/BRINGUP-LOG.md).

| Fase | Status | Ringkasan |
|---|---|---|
| M0 — Baseline | **Selesai (diperbarui ke 7.3.2)** | 52 proyek terkunci (`common` `3859d07ba248`, Kleaf `f52b9bdfe10e`, Clang `r596125`, Rust `1.98.1.p1`), ruang kerja terpisah dari 6.18 |
| M1 — GKI & MGK | **Selesai** | 3 target GKI arm64 4 KiB (`90` modul produksi + `40` KUnit; `17.995` ekspor di 7.3.2) dan analisis MGK lulus |
| M2 — Modul minimum | **Selesai** | 448 objek OOT dikompilasi; daftar modul ditunda beserta konsumennya tercatat |
| M3 — Integrasi `full` | **Selesai** | Scheduler, PELT, Task Turbo, VIP Engine, Rust Binder (7 hook + `TF_DEFER_COMPLETE` adaptasi `notify_poll`), Hiber, dan adaptor codec pulih; `522` modul lulus `modpost` & audit fitur M3.6 |
| M4 — Single Boot | **Selesai** | Image Single Boot 64 MiB (`502` modul, `90` tanda tangan GKI PKCS#7 valid, DTB/DTBO stock utuh; varian standar + KernelSU `32769`) |
| M5 — Verifikasi ABI lokal | **Selesai (lokal 7.3.2)** | Audit M5.3 `7.3.2` (`3.961` simbol = `2.888` KMI + `1.073` X6871, `df3fdcc`) lulus **8/8 lokal** dengan kriteria saat itu. Kriteria aktif (ABI build `full` terbaru + allowlist `x6871.raw`) juga lulus **8/8 lokal** pada build 7.3.2 + D2 dan D3 (15 Desember 2026); build independen bersih M5.6 pada 7.3.2 terbuka; ABI resmi **NOT RUN** |
| M6 — Boot pertama & TWRP | **Selesai (M6.2 · 7.3.2 boot)** | Patch firmware recovery (M6.1) + kompatibilitas `netbpfload` & SELinux `firmware_load` (M6.2); Android 17 boot penuh pada `7.3.2` + D1 (`3859d07ba248`) |
| M7 — Hardware inti | **Terbuka** | Verifikasi aktif seluruh subsistem, re-uji TWRP/KernelSU di 7.3.2, dan regresi terhadap `6.18-lts` |
| M8 — Kandidat harian | **Terbuka** | Uji stabilitas berulang, build independen bersih seri final, dan syarat **8/8 ABI resmi** untuk rilis |

## Perintah Kerja Cepat

Jalankan dari root workspace 7.3 dengan `MANIFEST_ROOT` menunjuk ke checkout manifest:

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
# 1. Tes unit manifest (dari $MANIFEST_ROOT)
python3 -B -m unittest discover -s tests

# 2. Verifikasi firmware multi-path pada salinan common
python3 "$profil/tests/check-firmware.py" ../full-73/common

# 3. Verifikasi lokal 8/8 pada hasil build Single Boot
"$profil/tools/audit-m5.sh" --local ../full-73 ../single-73 ../audit-local-73
# Saat pin/konfigurasi/seri patch common berubah, tambahkan dump STG sebelumnya:
# "$profil/tools/audit-m5.sh" --local ../full-73 ../single-73 ../audit-local-73 ../audit-lama/candidate.stg
```

Lihat [`BUILD.md`](BUILD.md) untuk alur lengkap sinkronisasi, build `full`, pengemasan Single Boot, dan build independen bersih.
