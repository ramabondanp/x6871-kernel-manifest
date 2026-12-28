# Peta Dokumentasi X6871

Indeks semua dokumen di `docs/`, dikelompokkan per tujuan pembaca. Lihat [README utama](../README.md).

- **Lingkungan baru:** [setup 7.3](7.3/build/ci.md#server-sementara)
- **Mengembangkan atau melanjutkan pekerjaan:** [panduan developer 7.3](7.3/README.md)
- **Menelusuri gejala:** [indeks isu 7.3](7.3/TRACKER.md)
- **Memakai profil lama:** [6.18-lts](#arsip-618-archive618), dibekukan

Skrip ada di [indeks alat manifest](../tools/README.md) dan uji tanpa build
kernel di [unit test per fungsi](../tests/README.md). Sebelum commit, jalankan
`python3 tools/check-doc-links.py`. Tautan diperiksa di dokumen aktif dan
arsip. Kelengkapan indeks hanya berlaku untuk dokumen aktif.

## Profil utama 7.3 (`7.3/`)

**Targetnya firmware lengkap 165SP09. Firmware 155 hanya untuk uji boot.** Mulai dari
[pemeriksaan perangkat dan pemulihan](7.3/firmware/165SP09/README.md).

### Status dan rencana

| Tujuan | Dokumen |
|---|---|
| Cek pin sumber dan batas uji | [Status dan matriks subsistem](7.3/STATUS.md) |
| Cari hash, build dan hasil uji lama | [Indeks riwayat](7.3/validation/history/README.md), [build dan boot](7.3/validation/history/builds.md), [uji driver](7.3/validation/history/drivers.md) |
| Telusuri regresi dan syarat lepas patch | [Tracker](7.3/TRACKER.md) |
| Cek prioritas, integrasi dan promosi | [Rencana](7.3/PLAN.md), [M6–M8](7.3/PLAN.md#m6m8--uji-perangkat-dan-stabilisasi) |
| Telusuri commit upstream Linux | [Asal patch dan SHA di fork common](7.3/UPSTREAM.md) |
| Cek merge Linux stable dan konfliknya | [Catatan merge 7.3.7–7.3.11](7.3/LTS-MERGE.md) |

### Build dan verifikasi 7.3

| Tujuan | Dokumen |
|---|---|
| Single Boot KernelSU, audit lokal, build bersih | [Panduan build](7.3/build/README.md) |
| CI, server sementara, ekspor image | [CI dan ekspor](7.3/build/ci.md) |
| Relink, isi paket dan modul KernelSU | [Single Boot](7.3/build/single-boot.md) |
| ABI, fitur, UAPI dan uji host | [Audit](7.3/build/audit.md), [kontrak ABI](7.3/ABI.md) |
| Uji tanpa perangkat | [Memilih metode](7.3/validation/README.md#pengujian-tanpa-perangkat), [QEMU ARM64](7.3/validation/qemu.md), [contoh simulasi](../profiles/7.3/tests/README.md#menulis-uji-regresi), [panduan agen](../.agents/skills/test-without-device/SKILL.md) |
| Pilih uji perangkat | [Pilihan tes](7.3/validation/README.md), [boot dan recovery](7.3/validation/boot.md), [regresi gabungan](7.3/validation/regression.md) |
| Cari skrip. Perbarui pin | [Profil 7.3](../profiles/7.3/README.md), [sumber modul](../profiles/7.3/MODULES.md) |

### Subsistem dan fitur

| Bidang | Dokumen |
|---|---|
| Grafis, sentuhan, kamera, sensor dan audio | [GPU dan GPUEB](7.3/subsystems/gpu.md), [display, DRM dan panel](7.3/subsystems/display.md), [sentuhan dan gestur](7.3/subsystems/touch.md), [kamera, JPEG dan flash](7.3/subsystems/camera.md), [sensorhub](7.3/subsystems/sensor.md), [audio dan headset USB-C](7.3/subsystems/audio.md) |
| Daya | [Pengisian, TCPC dan suspend](7.3/subsystems/charging.md), [thermal dan throttling](7.3/subsystems/thermal.md), [FPSGO dan target FPS game](7.3/subsystems/fpsgo.md) |
| Konektivitas | [Modem, Wi-Fi, Bluetooth dan GPS](7.3/subsystems/connectivity.md) |
| Kernel inti | [Scheduler dan DVFS](7.3/subsystems/scheduler.md), [Rust Binder dan VIP](7.3/subsystems/binder.md), [memori, swap dan SLUB](7.3/subsystems/memory.md) |
| Fitur tambahan | [NoMount](7.3/subsystems/nomount.md), [Droidspaces](7.3/subsystems/droidspaces.md) |
| Build dan recovery | [Kbuild](7.3/subsystems/kbuild.md), [direktori firmware](7.3/subsystems/firmware.md) |

### Migrasi dari 155SP20 ke 165SP09

| Tujuan | Dokumen |
|---|---|
| Ikuti progres. Cek kriteria selesai | [Tahap SP09.0–8](7.3/firmware/165SP09/MIGRATION.md#papan-progres), [syarat uji perangkat](7.3/firmware/165SP09/MIGRATION.md#syarat-uji-perangkat) |
| Nilai perubahan driver | [Analisis per subsistem](7.3/firmware/165SP09/MODULES.md), [indeks 548 modul stock](7.3/firmware/165SP09/MODULE-INDEX.md) |
| Cek perubahan papan | [DTB, DTBO dan pohon gabungan](7.3/firmware/165SP09/DT.md) |
| Cek target paket + firmware sebelum pasang | [Pemeriksaan pra-instalasi](7.3/firmware/165SP09/README.md#pemeriksaan-pra-instalasi) |
| Ulang audit di server lain | [Dump, hash dan sumber driver](7.3/firmware/165SP09/SOURCES.md), [langkah reproduksi](7.3/firmware/165SP09/SOURCES.md#ulangi-komparasi-di-server-lain) |

## Eksperimen mainline (`mainline/`)

- [Linux 7.4 di atas `android-mainline`](mainline/README.md): status uji, asal patch, perbedaan dari 7.3 dan cara memperbarui basis

## Perangkat keras X6871

- [Komponen utama dan kandidat driver](hardware/DEVICES.md)
- [Inventaris node DTB dan DTBO beserta statusnya](hardware/DEVICES-FULL.md)
- [Komponen papan dari overlay stock](hardware/DEVICES-OVERLAY.md)
- [Pemetaan ulang dengan modul build dan firmware stock](hardware/DT-MAPPING.md)
- [Unduhan referensi: donor driver, dump firmware dan basis recovery](hardware/REFERENCES.md)
- [Porting perangkat Transsion MediaTek lain](hardware/PORT.md) dari kernel bawaan 6.12, termasuk [syarat membawa ke 7.3](hardware/PORT.md#membawa-perangkat-ke-73)

## Arsip Historis (`archive/`, read-only)

Pertahankan isi arsip saat reorganisasi. [Aturan dokumentasi](../AGENTS.md#5-dokumentasi-dan-bukti)
hanya mengizinkan perbaikan tujuan tautan rusak. Pemeriksa melewati URL
eksternal. Untuk permalink GitHub, verifikasi berkas dan judul tujuan
pada revisi yang dirujuk.

### Porting 6.12 (frozen / arsip)
> **Catatan reproduksi:** `local_manifest.xml`, `tools/dlkm/`, `tools/recovery-modules.txt`, `tools/modules.load*`, dan cabang `KVER=6.12` pada skrip utama telah dihapus dari `main`; checkout commit `03bc2bf` bila suatu saat perlu mereproduksi build arsip `6.12`.

- [BUILD-AND-FLASH.md](archive/6.12/BUILD-AND-FLASH.md) — panduan build, repack 5-image, flash, rollback. Status terakhir branch `x6871-android16-6.12` saat dibekukan.
- [HANDOFF-HISTORY.md](archive/6.12/HANDOFF-HISTORY.md) — rilis `v1`–`v19-kmi6`, audit gap 20 modul, detail 4 modul fitur, Storage/UFS Opsi A, catatan teknis awal.
- [REPACK-HISTORY.md](archive/6.12/REPACK-HISTORY.md) — repack manual awal (`cfig`/zstd), histori DLKM `v1`–`v19-kmi6`.
- [PLAN.md](archive/6.12/PLAN.md) — rencana porting awal 6.12, kalibrasi kamera/fuel gauge/AW22XXX.
- [PRETEST.md](archive/6.12/PRETEST.md) — log kronologis: analisis statis, RE biner, investigasi boot 6.12.

### Arsip 6.18 (`archive/6.18/`)

> **Catatan reproduksi:** skrip, patch, alat dan tes 6.18 dihapus dari `main` pada 27 Desember 2026. Pakai [commit `257808676f48`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/257808676f48c0ecb1ee1e7bd3e106faeb567581) untuk membangunnya.

- [Status terakhir](archive/6.18/STATUS.md) — image rujukan dan MD5, revisi sumber, cakupan uji subsistem.
- [Panduan build](archive/6.18/BUILD.md) — Single Boot, pembanding r13, repack lima image.
- [Flash dan pemulihan](archive/6.18/FLASH-AND-TEST.md) — rollback, verifikasi boot, checklist regresi.
- [Cara kerja Single Boot](archive/6.18/SINGLE-BOOT.md) — batas ukuran, recovery, urutan muat modul.
- [Diagnosis regresi](archive/6.18/TRACKER.md) — gejala boot dan pemakaian harian.
- [Firmware dan SELinux](archive/6.18/SELINUX.md) — patch kernel, dampak keamanan, policy Android.
- [Riwayat pemetaan driver](archive/6.18/DT-PORT.md) — lampu flash, Iris, tujuh node tanpa pasangan langsung.
- [Riwayat build dan uji](archive/6.18/BUILD-HISTORY.md) — identitas image, matriks subsistem, fase port sampai 6.18.67.
- [Riwayat investigasi](archive/6.18/TRACKER-HISTORY.md#1-ringkasan) — bukti log, diagnosis, commit perbaikan, audit repack.
- [Desain awal Single Boot](archive/6.18/SINGLE-BOOT-PLAN.md) — ukur bootloader, alternatif kemas modul.
- [Pemisahan empat lapisan](archive/6.18/MULTI-DEVICE-PLAN.md) — rancangan + banding X6871, X6886, CL8, CL9.
- [Analisis Iris5](archive/6.18/IRIS-RE.md) — firmware Pixelworks, hook DRM/panel, GPIO, I2C.
- [Analisis SensorHub](archive/6.18/SENSORHUB-RE.md) — firmware SCP, protokol IPI, kecerahan, ALS, CWB.
- [PLAN-INITIAL.md](archive/6.18/PLAN-INITIAL.md) — rencana awal migrasi X6871 ke `android17-6.18-2026-09_r13` (Fase 0–5).
- [BRINGUP-LOG.md](archive/6.18/BRINGUP-LOG.md) — Fase 0–2, uji boot `test1`–`test13`, MIUMPU/APU IOMMU, regresi audio DPCM (sudah ditutup).
- [API-AUDIT.md](archive/6.18/API-AUDIT.md) — audit API Linux 6.13–6.18 pra-bringup, pindai KCFI tracepoint.
- [COMMIT-AUDIT.md](archive/6.18/COMMIT-AUDIT.md) — audit commit awal porting 6.12 + bringup 6.18 (`P0`–`P2` selesai, `P3` ditutup).
- [PMX110-REFERENCE.md](archive/6.18/PMX110-REFERENCE.md) — snapshot `.ko` dump OPPO PMX110 (MediaTek 6.18, Fase 2).
- [SENSORHUB-PLAN.md](archive/6.18/SENSORHUB-PLAN.md) — rencana + penerapan bertahap `sensorhub` Transsion (Tahap 1–3, hardening v10); uji terkini di [STATUS.md](archive/6.18/STATUS.md).
- [TEST-HISTORY.md](archive/6.18/TEST-HISTORY.md) — tabel build lama (`6.18.65`–`6.18.66`), uji terverifikasi 25 November–5 Desember 2026.

### Arsip 7.3 (`archive/7.3/`)

- [Scheduler dan DVFS D9](archive/7.3/SCHED-DVFS-D9.md) — D9.0–D9.5, [audit dan hash D9.6](archive/7.3/SCHED-DVFS-D9.md#integrasi-d96), boot KernelSU, diagnostik governor.
- [Bringup awal M0–M6.2](archive/7.3/BRINGUP-PLAN.md) — kriteria awal, cakupan M3.0–M3.6, rujukan boot + recovery.
- [Riwayat build dan uji sampai P4](archive/7.3/BUILD-HISTORY.md) — hash image, hasil perangkat, benchmark inkremental, matriks pra-D9.
- [Riwayat tracker](archive/7.3/TRACKER-HISTORY.md) — bukti bringup, perubahan modul, migrasi LTS, investigasi kamera.
- [Build satu direktori dan relink M3](archive/7.3/BUILD-RELINK.md) — pengujian awal, paket NoMount dan simulasi server 4 CPU dengan RAM 8 GiB.
- [Build Bazel](archive/7.3/bazel/README.md) — skrip, manifest Repo dan patch yang dipakai sampai 27 Desember 2026, beserta [panduan manual](archive/7.3/bazel/MANUAL.md).
- [Riwayat status pra-fork dan seri swap](archive/7.3/STATUS-HISTORY.md) — hasil sebelum tahap pertama Linux 7.4 dan pengujian seri swap pin AOSP (arsip tertutup).
- [MTK common D4–D8](archive/7.3/MTK-COMMON-D4-D8.md) — peta D1–D8: multimedia, daya, CPUFreq, scheduler, kamera, keputusan Mali.
- [OVL underflow](archive/7.3/OVL-UNDERFLOW.md) — YouTube, offset RPO, dump berulang, sinkron panel sampai P4.
- [AOSP-7.3.2-PLAN.md](archive/7.3/AOSP-7.3.2-PLAN.md) — naik pin AOSP 7.3.2 pasca D1: konflik Rust Binder, dampak ABI, uji regresi pra-D2.
- [AOSP-7.3.2-FOLLOWUP.md](archive/7.3/AOSP-7.3.2-FOLLOWUP.md) — promosi 9 commit pasca-7.3.2 (`3006a2e4ab01`): patch Task Turbo/PELT menyusut, build/audit 8/8, dampak ABI, hasil boot.
- [MTK-COMMON-D1-D3.md](archive/7.3/MTK-COMMON-D1-D3.md) — per commit D1–D3.1: bugfix umum, storage/USB/Type-C, modem/konektivitas, lanjut D3.1.
- [BRINGUP-LOG.md](archive/7.3/BRINGUP-LOG.md) — kronologi bringup, build, verifikasi M1–M6.1 (`12–14 Desember 2026`).
- [BUILD-MILESTONES.md](archive/7.3/BUILD-MILESTONES.md) — build M1–M2, uji subsistem M3.1–M3.6, beku acuan ABI lokal M5.2–M5.3, audit M5.5, banding Gerrit 4468023 PS6.
- [M3.6-AUDIT.md](archive/7.3/M3.6-AUDIT.md) — snapshot audit kesetaraan fitur, registrasi hook, UAPI arm64 M3.6 pra-M4.
- [PORTING-ANALYSIS.md](archive/7.3/PORTING-ANALYSIS.md) — audit pra-bringup migrasi `6.18-lts` → `common-android18-7.3` (`11–13 Desember 2026`).
