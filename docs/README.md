# Peta Dokumentasi X6871

Indeks seluruh dokumentasi di `docs/`, dikelompokkan berdasarkan tujuan pembaca. Untuk ringkasan kedua profil (**6.18-lts** stabil dan **7.3** eksperimen) serta langkah cepat memulai, baca [README utama](../README.md).

Pemeriksaan tautan dokumen aktif dan kelengkapan indeks ini:
`python3 tools/check-doc-links.py`.

Pilih skrip di [indeks alat manifest](../tools/README.md). Gunakan
[unit test per fungsi](../tests/README.md) untuk mengujinya tanpa build kernel.

## Profil stabil 6.18-lts

| Tujuan | Dokumen |
|---|---|
| Memilih varian dan mencocokkan image dengan bukti uji | [Status dan MD5](6.18/STATUS.md#image-rujukan) serta [cakupan uji subsistem](6.18/STATUS.md#bukti-subsistem) |
| Memahami batas ukuran, recovery dan pemuatan modul | [Cara kerja Single Boot](6.18/SINGLE-BOOT.md) |
| Menelusuri gejala saat boot atau pemakaian harian | [Diagnosis regresi](6.18/TRACKER.md) |
| Membangun kernel dan mengemas image X6871 | [Single Boot standar atau KernelSU](guides/BUILD.md#build), [pembanding r13](guides/BUILD.md#pembanding-r13) dan [repack lima image](guides/BUILD.md#repack-5-image) |
| Memasang image atau memulihkan perangkat | [Flash dan rollback](guides/FLASH-AND-TEST.md#3-flash-dan-rollback), [verifikasi boot](guides/FLASH-AND-TEST.md#4-verifikasi-boot) dan [diagnosis](guides/FLASH-AND-TEST.md#6-kalau-boot-gagal) |
| Meninjau urutan, dampak dan syarat pelepasan patch | [Indeks patch 6.18](../patches/README.md) |
| Memeriksa kegagalan pemuatan firmware | [Patch kernel, dampak keamanan dan policy SELinux](guides/SELINUX-6.18.md) |
| Menambahkan perangkat Transsion MediaTek dengan kernel bawaan 6.12 | [Audit, porting SoC dan papan, template serta pengujian](guides/PORT.md) |

## Perangkat keras X6871

- [Komponen utama dan kandidat driver](hardware/DEVICES.md)
- [Inventaris node DTB dan DTBO beserta statusnya](hardware/DEVICES-FULL.md)
- [Komponen papan dari overlay stock](hardware/DEVICES-OVERLAY.md)
- [Pemetaan ulang dengan modul build dan firmware stock](hardware/DT-MAPPING.md)

## Eksperimen 7.3 (`7.3/`)

**Kandidat seri baru mewajibkan firmware lengkap 165SP09.** Mulai dengan
[pemeriksaan perangkat dan pemulihan](7.3/sp09/README.md).

### Migrasi dari 155SP20 ke 165SP09

| Tujuan | Dokumen |
|---|---|
| Mengikuti progres dan kriteria selesai | [Tahap SP09.0–8](7.3/sp09/PLAN.md#papan-progres) dan [syarat uji perangkat](7.3/sp09/PLAN.md#syarat-uji-perangkat) |
| Menilai perubahan driver | [Analisis per subsistem](7.3/sp09/MODULES.md) dan [indeks 548 modul stock](7.3/sp09/MODULE-INDEX.md) |
| Memeriksa perubahan papan | [DTB, DTBO dan pohon gabungan](7.3/sp09/DT.md) |
| Memeriksa target paket dan firmware sebelum memasang | [Pemeriksaan pra-instalasi](7.3/sp09/README.md#pemeriksaan-pra-instalasi) |
| Mengulang audit di server lain | [Dump, hash dan sumber driver](7.3/sp09/SOURCES.md) serta [langkah reproduksi](7.3/sp09/SOURCES.md#ulangi-komparasi-di-server-lain) |

### Build dan verifikasi 7.3

| Tujuan | Dokumen |
|---|---|
| Memeriksa scheduler dan perilaku governor | [Audit build](7.3/BUILD.md#pemeriksaan-scheduler-dan-dvfs) dan [diagnosis regresi](7.3/TRACKER.md#scheduler-dan-dvfs) |
| Memasang dan memverifikasi NoMount | [Integrasi, build dan penggunaan](7.3/NOMOUNT.md) |
| Memeriksa pin sumber dan batas uji | [Status dan matriks subsistem](7.3/STATUS.md) |
| Menjalankan Single Boot KernelSU, audit lokal atau build bersih | [Panduan build](7.3/BUILD.md) |
| Menelusuri regresi dan syarat pelepasan patch | [Tracker](7.3/TRACKER.md) |
| Memeriksa kriteria integrasi, ABI dan promosi | [Rencana M3–M8](7.3/PLAN.md) |
| Mencari skrip atau memperbarui pin | [Profil eksperimen](../experiment/7.3/README.md) dan [sumber modul](../experiment/7.3/MODULES.md) |

## Arsip Historis (`archive/`, read-only)

Catatan: arsip tidak diperbarui saat reorganisasi, sehingga tautan di dalamnya
dapat menunjuk path sebelum perubahan. Pemeriksa memvalidasi berkas dan judul bagian (`#heading`) yang dirujuk
dari dokumen aktif, termasuk tujuan di arsip.

### Porting 6.12 (frozen / arsip)
> **Catatan reproduksi:** `local_manifest.xml`, `tools/dlkm/`, `tools/recovery-modules.txt`, `tools/modules.load*`, dan cabang `KVER=6.12` pada skrip utama telah dihapus dari `main`; checkout commit `03bc2bf` bila suatu saat perlu mereproduksi build arsip `6.12`.

- [BUILD-AND-FLASH.md](archive/6.12/BUILD-AND-FLASH.md) — arsip panduan build, repack 5-image, flash, rollback, dan status terakhir branch `x6871-android16-6.12` saat dibekukan.
- [HANDOFF-HISTORY.md](archive/6.12/HANDOFF-HISTORY.md) — riwayat rilis `v1`–`v19-kmi6`, audit gap 20 modul, detail 4 modul fitur, Storage/UFS Opsi A, dan catatan teknis awal.
- [REPACK-HISTORY.md](archive/6.12/REPACK-HISTORY.md) — arsip percobaan repack manual awal (`cfig`/zstd) dan ringkasan histori DLKM `v1`–`v19-kmi6`.
- [PLAN.md](archive/6.12/PLAN.md) — arsip rencana porting awal 6.12 dan catatan kalibrasi kamera/fuel gauge/AW22XXX.
- [PRETEST.md](archive/6.12/PRETEST.md) — log kronologis analisis statis, RE biner, dan investigasi boot 6.12.

### Arsip 6.18 (`archive/6.18/`)

- [Riwayat pemetaan driver](archive/6.18/DT-PORT.md) — lampu flash, Iris dan tujuh node tanpa pasangan langsung.
- [Riwayat build dan uji](archive/6.18/BUILD-HISTORY.md) — identitas image, matriks subsistem dan fase port hingga 6.18.67.
- [Riwayat investigasi](archive/6.18/TRACKER-HISTORY.md#1-ringkasan) — bukti log, diagnosis, commit perbaikan dan audit repack.
- [Desain awal Single Boot](archive/6.18/SINGLE-BOOT-PLAN.md) — pengukuran bootloader dan alternatif pengemasan modul.
- [Pemisahan empat lapisan](archive/6.18/MULTI-DEVICE-PLAN.md) — dasar rancangan dan perbandingan X6871, X6886, CL8 dan CL9.
- [Analisis Iris5](archive/6.18/IRIS-RE.md) — firmware Pixelworks, hook DRM dan panel, GPIO serta I2C.
- [Analisis SensorHub](archive/6.18/SENSORHUB-RE.md) — firmware SCP, protokol IPI, kecerahan, ALS dan CWB.
- [PLAN-INITIAL.md](archive/6.18/PLAN-INITIAL.md) — arsip rencana awal migrasi X6871 ke `android17-6.18-2026-09_r13` (Fase 0–5).
- [BRINGUP-LOG.md](archive/6.18/BRINGUP-LOG.md) — kronologi eksekusi Fase 0–2, uji boot `test1`–`test13`, serta analisa MIUMPU/APU IOMMU dan regresi audio DPCM yang sudah ditutup.
- [API-AUDIT.md](archive/6.18/API-AUDIT.md) — arsip audit perubahan semantik API Linux 6.13–6.18 pra-bringup dan hasil pemindaian KCFI tracepoint.
- [COMMIT-AUDIT.md](archive/6.18/COMMIT-AUDIT.md) — arsip audit statis commit awal porting 6.12 & bringup 6.18 (`P0`–`P2` selesai, `P3` ditutup).
- [PMX110-REFERENCE.md](archive/6.18/PMX110-REFERENCE.md) — snapshot referensi biner modul `.ko` dump OPPO PMX110 (MediaTek 6.18, Fase 2).
- [SENSORHUB-PLAN.md](archive/6.18/SENSORHUB-PLAN.md) — arsip rencana & catatan penerapan bertahap `sensorhub` Transsion (Tahap 1–3, hardening v10); status uji terkini ada di [STATUS.md](6.18/STATUS.md).
- [TEST-HISTORY.md](archive/6.18/TEST-HISTORY.md) — arsip tabel build lama (`6.18.65`–`6.18.66`) dan riwayat uji terverifikasi periode 25 November–5 Desember 2026.

### Arsip 7.3 (`archive/7.3/`)

- [Scheduler dan DVFS D9](archive/7.3/SCHED-DVFS-D9.md) — keputusan D9.0–D9.5, [audit dan hash D9.6](archive/7.3/SCHED-DVFS-D9.md#integrasi-d96), boot KernelSU dan diagnostik governor.
- [Bringup awal M0–M6.2](archive/7.3/BRINGUP-PLAN.md) — kriteria awal, cakupan M3.0–M3.6 dan rujukan boot serta recovery.
- [Riwayat build dan uji sampai P4](archive/7.3/BUILD-HISTORY.md) — hash image, hasil perangkat, benchmark inkremental dan matriks sebelum integrasi D9.
- [Riwayat tracker](archive/7.3/TRACKER-HISTORY.md) — bukti bringup, perubahan modul, migrasi LTS dan investigasi kamera.
- [MTK common D4–D8](archive/7.3/MTK-COMMON-D4-D8.md) — peta D1–D8, audit multimedia, daya, CPUFreq, scheduler, kamera dan keputusan Mali.
- [OVL underflow](archive/7.3/OVL-UNDERFLOW.md) — investigasi YouTube, offset RPO, dump berulang dan sinkronisasi panel hingga P4.
- [AOSP-7.3.2-PLAN.md](archive/7.3/AOSP-7.3.2-PLAN.md) — arsip rencana naik pin AOSP 7.3.2 setelah D1, konflik Rust Binder, dampak ABI, dan uji regresi sebelum D2.
- [AOSP-7.3.2-FOLLOWUP.md](archive/7.3/AOSP-7.3.2-FOLLOWUP.md) — arsip analisis dan promosi 9 commit pasca-7.3.2 (`3006a2e4ab01`): penyusutan patch Task Turbo/PELT, build/audit 8/8, dampak ABI, dan hasil boot.
- [MTK-COMMON-D1-D3.md](archive/7.3/MTK-COMMON-D1-D3.md) — arsip rincian per commit D1–D3.1: bugfix dan driver umum, storage/USB/Type-C, modem/konektivitas, serta tindak lanjut D3.1.
- [BRINGUP-LOG.md](archive/7.3/BRINGUP-LOG.md) — kronologi bringup, hasil build, dan verifikasi milestone M1–M6.1 (`12–14 Desember 2026`).
- [BUILD-MILESTONES.md](archive/7.3/BUILD-MILESTONES.md) — arsip prosedur build M1–M2, uji per subsistem M3.1–M3.6, pembekuan acuan ABI lokal M5.2–M5.3, audit M5.5, dan pembandingan diagnostik Gerrit 4468023 PS6.
- [M3.6-AUDIT.md](archive/7.3/M3.6-AUDIT.md) — snapshot audit kesetaraan fitur, registrasi hook, dan UAPI arm64 M3.6 pra-M4.
- [PORTING-ANALYSIS.md](archive/7.3/PORTING-ANALYSIS.md) — arsip audit pra-bringup migrasi `6.18-lts` → `common-android18-7.3` (`11–13 Desember 2026`).
