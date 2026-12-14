<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Status X6871 di Linux 7.3

Diperbarui: 2026-12-14 (UTC)

> Dokumen ini adalah **sumber tunggal status uji perangkat terkini, matriks
> subsistem, dan hash image rujukan** untuk port eksperimen X6871 di Linux 7.3.

- Analisis akar masalah, bukti log, patch kompatibilitas sementara, dan *known limitation*: [`TRACKER.md`](TRACKER.md)
- Panduan build, pengemasan Single Boot, dan verifikasi lokal 8/8: [`BUILD.md`](BUILD.md)
- Rencana fase M0–M8, kebijakan ABI lokal, dan syarat promosi: [`PLAN.md`](PLAN.md)
- Arsip kronologi bringup M1–M6.1: [`BRINGUP-LOG.md`](../archive/7.3/BRINGUP-LOG.md)
- Arsip prosedur milestone M1–M5.5 & PS6: [`BUILD-MILESTONES.md`](../archive/7.3/BUILD-MILESTONES.md)
- Arsip audit fitur M3.6 & analisis porting awal: [`M3.6-AUDIT.md`](../archive/7.3/M3.6-AUDIT.md), [`PORTING-ANALYSIS.md`](../archive/7.3/PORTING-ANALYSIS.md)

## Ringkasan Terkini (M6.2)

**Boot pertama Android 17 dan sentuhan TWRP berhasil (14 Desember 2026).**
Image Single Boot `7.3.1` (`aaa7012`, relink inkremental di atas cache M4,
lulus **8/8 ABI lokal**) masuk penuh ke userspace Android 17 dengan deteksi
perangkat keras utama aktif (`5G+`, pengisian daya, sentuhan, audio, NFC,
Wi-Fi, sidik jari, dan sensor) serta sentuhan TWRP (`gtx8_spi`) berfungsi.

**Item utama yang masih terbuka:**
- Uji fungsional aktif M7–M8 (kamera, video, panggilan audio, transfer Wi-Fi/BT, GPS, NFC, sidik jari, haptic, LED, Iris5, suspend/deep sleep, dan runtime scheduler/PELT/VIP/IncFS).
- Uji boot perangkat untuk kandidat pasca-audit modul + batch D1a (`d005194d1949` + `373c51c28a58`, sudah **8/8 ABI lokal PASS**) guna mengonfirmasi hilangnya peringatan workqueue `sensorhub`/`trace_mmstat` serta stabilitas 15 perbaikan D1a ([`TRACKER.md`](TRACKER.md#3-isu-audit-modul--reproduksi), [`MTK-COMMON-PLAN.md`](MTK-COMMON-PLAN.md#d1a-bugfix-terverifikasi-prioritas-tinggi-modul-aktif-x6871)).
- Pengulangan [build independen bersih](BUILD.md#build-independen-m56) sebelum promosi M7/M8.
- **ABI resmi AOSP (`8/8` KMI 1): `NOT RUN`** — pin `common` `f737500ce56a` masih KMI 0 tanpa `gki/aarch64/abi.stg` resmi (menunggu pembekuan KMI 1 AOSP, sekitar Maret 2027).

## Image Rujukan

Identifikasi paket selalu menggunakan **SHA-256** karena builder eksperimen
memakai nama berkas yang sama lintas iterasi.

| Atribut | M6.2 (Teruji Boot Perangkat) | Kandidat D1a (Belum Uji Boot) |
|---|---|---|
| Image | `boot-single-7.3-experimental-rama982.img` (64 MiB, header v4, AVB `NONE`) | `boot-single-7.3-experimental-rama982.img` (base) & `boot-single-7.3-experimental-rama982-kernelsu.img` (KernelSU, 64 MiB, header v4, AVB `NONE`) |
| SHA-256 | `3e1d16f0a95621e3d9d2f1c54f029c9de59afa3e0e726a64a290797fbd22ac2e` | Base: `e1ead6c1e6f3e64934bbbf53fb8c2bf226ca4b0272ec6687f6015af92e33c9d1` · KernelSU: `5d4e10a0a566964fd114455faf5fcce5e13b16f8840f52c5ca092e29aa810392` |
| MD5 | `83fd62dd17a3bc8ca41db769a151117d` | Base: `9ffea3724ab880b8a6cc73ba98fddd3a` · KernelSU: `9964e0fc4ccbd59791cd192834936ba9` |
| Kernel release | `7.3.1-android18-0-gf737500ce56a-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) | `7.3.1-android18-0-gf737500ce56a-dirty-4k` (arm64 4 KiB, `notrim`, KMI 0) |
| Baseline revisi | Manifest `aaa7012`, `common` `f737500ce56a`, device `380ea964fd06`, vendor `57d846709b26` (`dirty=0`) | `common` `f737500ce56a`, device `d005194d1949`, vendor `373c51c28a58` (`dirty=0`) |
| Seri patch | 10 [`common-7.3`](../../experiment/7.3/patches/common-7.3/series) + 3 [`single-boot`](../../experiment/7.3/patches/single-boot/series) (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) | Sama (`M4.sha256`: `d5904d8faef0d7a1d76c867d0a5a6d714ea3517636593bcf1b39be6cc5a3f7bc`) |
| ABI lokal | **8/8 PASS** (`3.961` simbol M5.3, `0` CRC mismatch, `0` non-KMI) | **8/8 PASS** (`3.961` simbol M5.3, `0` CRC mismatch, `0` non-KMI) |
| ABI resmi | **NOT RUN** (pembanding diagnostik Gerrit 4468023 PS6: 6/8) | **NOT RUN** (pembanding diagnostik Gerrit 4468023 PS6: 6/8) |
| Modul & audit statis | `502` modul (`166` first-stage, `215` recovery, `316` fase 1, `17` fase 2), `90` sig GKI, `12` `runqueues` (`5.312` B), `3/3` struct privat, `90` KCFI | `502` modul (`22.743` simbol, `0` unresolved), `90` sig GKI, `12` `runqueues` (`5.312` B), `3/3` struct privat, `90` KCFI |
| Uji perangkat | **Boot Android 17 + sentuhan TWRP PASS** (14 Desember 2026) | **Belum diuji di perangkat** (build & audit lokal saja) |
| Metode build | GKI inkremental + relink Single Boot di atas cache M4 | Rebuild inkremental modul OOT + repack Single Boot (`base` + KernelSU) di atas GKI M4 (build independen bersih belum diulang) |

## Status Uji Perangkat & Subsistem

Pengujian perangkat pada 14 Desember 2026 dijalankan di **Infinix GT 20 Pro
(`Infinix X6871`, Android 17)** memakai image M6.2 di atas.

| Subsistem / Komponen | Status | Bukti / Catatan |
|---|---|---|
| Boot Android 17 | **PASS** | Masuk userspace penuh (`7.3.1-android18-0-gf737500ce56a-dirty-4k`); `single_boot_modload` memuat `316` modul fase 1 + `17` fase 2 (`0` gagal), Rust Binder, FBE `vold`, 51 APEX |
| TWRP & sentuhan recovery | **PASS** | Sentuhan `gtx8_spi` aktif setelah patch `firmware_class.path` multi-direktori (`7341e46`, `f74a5f2`) |
| Layar sentuh (`gtx8_spi`) | **Terdeteksi** | Terbaca di `Device Info HW` (`spi2.0`) dan berfungsi di Android + TWRP; uji report rate / gesture M7 terbuka |
| SensorHub & sensor | **Terdeteksi** | `lsm6dsvq_acc`, `lsm6dsvq_gyro`, `stk35f62_als`, `Elliptic`, `mmc5603` aktif; perbaikan workqueue `ipi_comm_init` menunggu uji boot ([`TRACKER.md`](TRACKER.md#31-alloc_workqueue-tanpa-wq_percpuwq_unbound-warning-kernelworkqueuec5951)) |
| Daya & pengisian (`mt6375`) | **Terdeteksi** | PMIC `mt6375 (i2c 5-0034)` dan indikator pengisian daya aktif; uji fast charge & thermal M7 terbuka |
| Seluler / Modem | **Terdeteksi** | Indikator **5G+** dual SIM aktif di status bar; uji panggilan & data seluler M7 terbuka |
| Wi-Fi (`CONSYS_MT6895`) | **Terdeteksi** | Perangkat Wi-Fi terdeteksi; uji koneksi/throughput & Bluetooth M7 terbuka |
| Audio (`fs15xx`, `mt6895mt6368`) | **Terdeteksi** | Speaker `fs15xx (i2c 6-0034, 6-0035)` & codec terdeteksi; uji playback/mikrofon/panggilan M7 terbuka |
| NFC (`nxp,pn544`) | **Terdeteksi** | Terdeteksi di `i2c 3-0028`; uji tap/emulasi kartu M7 terbuka |
| Sidik jari (`tran_keys`) | **Terdeteksi** | Perangkat terdeteksi; uji enroll/unlock M7 terbuka |
| Kamera, codec video, Mali GPU | **Belum diuji aktif** | Mali `r54p1` terinisialisasi saat boot; uji foto/rekam video/playback/game M7 terbuka |
| Haptic, LED AW22127, GPS, Iris5 | **Belum diuji aktif** | Uji fungsional M7 belum dijalankan |
| Scheduler, PELT, VIP, IncFS | **Belum diuji runtime** | Audit statis & host lulus; uji CPU pause/NOHZ/migrasi, `TF_DEFER_COMPLETE`, kapasitas 512 B, dan instalasi IncFS M7–M8 terbuka |
| Stabilitas & suspend/resume | **Belum diuji** | Uji deep sleep, reboot berulang, suhu, dan daya M8 terbuka |

## Ringkasan Fase M0–M8

Detail lengkap hasil M1–M6.1 tersimpan di [`BRINGUP-LOG.md`](../archive/7.3/BRINGUP-LOG.md).

| Fase | Status | Ringkasan |
|---|---|---|
| M0 — Baseline | **Selesai** | 52 proyek terkunci (`common` `f737500ce56a`, Kleaf `f52b9bdfe10e`, Clang `r596125`, Rust `1.98.1.p1`), ruang kerja terpisah dari 6.18 |
| M1 — GKI & MGK | **Selesai** | 3 target GKI arm64 4 KiB (`90` modul produksi + `40` KUnit) dan analisis MGK lulus |
| M2 — Modul minimum | **Selesai** | 448 objek OOT dikompilasi; daftar modul ditunda beserta konsumennya tercatat |
| M3 — Integrasi `full` | **Selesai** | Scheduler, PELT, Task Turbo, VIP Engine, Rust Binder (7 hook + `TF_DEFER_COMPLETE`), Hiber, dan adaptor codec pulih; `522` modul lulus `modpost` & audit fitur M3.6 |
| M4 — Single Boot | **Selesai** | Image Single Boot 64 MiB (`502` modul, `90` tanda tangan GKI PKCS#7 valid, DTB/DTBO stock utuh) |
| M5 — Verifikasi ABI lokal | **Selesai (lokal)** | Acuan M5.2–M5.3 (`3.961` simbol) dibekukan; kandidat M5.5 dan build independen M5.6 lulus **8/8 lokal**. ABI resmi **NOT RUN** |
| M6 — Boot pertama & TWRP | **Selesai (M6.2)** | Patch firmware recovery (M6.1) + kompatibilitas `netbpfload` & SELinux `firmware_load` (M6.2); Android 17 boot dan sentuhan TWRP berfungsi |
| M7 — Hardware inti | **Terbuka** | Verifikasi aktif seluruh subsistem dan regresi terhadap `6.18-lts` |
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
"$profil/tools/audit-m5.sh" --local ../full-73 ../single-73 \
    "$M53_REFERENCE" ../audit-local-73
```

Lihat [`BUILD.md`](BUILD.md) untuk alur lengkap sinkronisasi, build `full`, pengemasan Single Boot, dan build independen bersih.
