# Peta Dokumentasi X6871

Indeks seluruh dokumentasi di `docs/`, dikelompokkan berdasarkan tujuan pembaca. Untuk ringkasan kedua profil (**6.18-lts** stabil dan **7.3** eksperimen) serta langkah cepat memulai, baca [README utama](../README.md).

Pemeriksaan tautan dokumen aktif dan kelengkapan indeks ini:
`python3 tools/check-doc-links.py`.

## Panduan Operasional (`guides/`)

- [BUILD.md](guides/BUILD.md) — lingkungan workspace `6.18`, overlay konfigurasi berlapis, perintah build `6.18-lts` (jalur utama single `boot.img`), profil pembanding `r13`, repack 5-image legacy (`vendor_boot`/DLKM + patch zstd `Android_boot_image_editor`), serta aturan keras build.
- [PORT.md](guides/PORT.md) — panduan umum bringup & porting perangkat Transsion MediaTek ber-kernel bawaan `6.12` ke tree `6.18` (Jalur A SoC eksisting & Jalur B SoC baru, kontrak 4 lapis, playbook bertahap dengan *exit gate* untuk AI agent & pengguna, serta template siap pakai).
- [FLASH-AND-TEST.md](guides/FLASH-AND-TEST.md) — komposisi artefak single `boot.img` (utama) & 5-image legacy `6.18-lts`, prosedur flash & rollback, checklist subsistem, dan debugging `modules.dep`.
- [SELINUX-6.18.md](guides/SELINUX-6.18.md) — patch kompatibilitas kernel `firmware_load` otomatis untuk profil `6.18-lts`, plus prosedur patch policy untuk kernel 6.18 lain.

## Referensi Hardware (`hardware/`)

- [DEVICES.md](hardware/DEVICES.md) — pemetaan lengkap node DTBO + base DTB stock ke driver/modul X6871.
- [DEVICES-OVERLAY.md](hardware/DEVICES-OVERLAY.md) — tabel ringkas node spesifik X6871 yang hanya berasal dari overlay DTBO.

## Pengembangan Aktif 6.18 (`6.18/`)

- [STATUS.md](6.18/STATUS.md) — sumber tunggal status uji terkini, MD5 build rujukan, checklist item terbuka, status subsistem & fase, komposisi modul single-boot dan 5-image, verifier 8 gerbang, dan perintah cepat 6.18.
- [TRACKER.md](6.18/TRACKER.md) — analisis akar masalah, bukti log, commit fix, dan *known limitation* pada port 6.18.
- [SENSORHUB-RE.md](6.18/SENSORHUB-RE.md) — hasil analisis *reverse engineering* `sensorhub` Transsion (`mediatek,tran_sensor`), firmware SCP (`scp.img`), ekstensi `hf_manager`/`leds-mtk`, CWB `mediatek_drm_v1`, dan kelayakan porting X6871.
- [IRIS-RE.md](6.18/IRIS-RE.md) — hasil analisis *reverse engineering* Pixelworks Iris5 (`X5 Turbo`, `0x6935`), DTBO `fragment@19`/`45`, firmware `pxlw-rm69220*.fw`/`iris5*.fw`, DRM ioctl `0x40106498` (`0x58`), dan rencana penerapan bertahap X6871.
- [SINGLE-BOOT-PLAN.md](6.18/SINGLE-BOOT-PLAN.md) — arsitektur & panduan profil utama single `boot.img` (`6.18-lts`: metode standar built-in `initramfs_last`, loader 2-fase in-kernel, paritas kunci signing `system_dlkm`, dan analisis batas `preloader`/`lk` X6871).
- [MULTI-DEVICE-PLAN.md](6.18/MULTI-DEVICE-PLAN.md) — rancangan final pemisahan arsitektur 4 lapis (`MTK Base` / `MTK SoC` / `Transsion Common` / `Device`) untuk portabilitas perangkat Transsion lain (divalidasi terhadap pembanding `Infinix X6886` / `MT6789`).

## Eksperimen 7.3 (`7.3/`)

**Mulai dari [scheduler dan DVFS D9](7.3/SCHED-DVFS-PLAN.md#papan-progres)** untuk mengikuti perubahan `sugov_ext` dan EAS+ pada MT6895.

| Tujuan | Dokumen |
|---|---|
| Menyiapkan kandidat gabungan dan memeriksa perilaku governor | [Integrasi D9.6](7.3/SCHED-DVFS-PLAN.md#integrasi-d96) |
| Membandingkan pin sumber dengan image terakhir yang diuji | [Status, hash dan matriks subsistem](7.3/STATUS.md) |
| Menjalankan Single Boot KernelSU, audit lokal atau build bersih | [Panduan build](7.3/BUILD.md) |
| Menelusuri regresi dan syarat pelepasan patch | [Tracker](7.3/TRACKER.md) |
| Memeriksa kriteria fase, ABI dan promosi | [Rencana M0–M8](7.3/PLAN.md) |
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
- [PLAN-INITIAL.md](archive/6.18/PLAN-INITIAL.md) — arsip rencana awal migrasi X6871 ke `android17-6.18-2026-09_r13` (Fase 0–5).
- [BRINGUP-LOG.md](archive/6.18/BRINGUP-LOG.md) — kronologi eksekusi Fase 0–2, uji boot `test1`–`test13`, serta analisa MIUMPU/APU IOMMU dan regresi audio DPCM yang sudah ditutup.
- [API-AUDIT.md](archive/6.18/API-AUDIT.md) — arsip audit perubahan semantik API Linux 6.13–6.18 pra-bringup dan hasil pemindaian KCFI tracepoint.
- [COMMIT-AUDIT.md](archive/6.18/COMMIT-AUDIT.md) — arsip audit statis commit awal porting 6.12 & bringup 6.18 (`P0`–`P2` selesai, `P3` ditutup).
- [PMX110-REFERENCE.md](archive/6.18/PMX110-REFERENCE.md) — snapshot referensi biner modul `.ko` dump OPPO PMX110 (MediaTek 6.18, Fase 2).
- [SENSORHUB-PLAN.md](archive/6.18/SENSORHUB-PLAN.md) — arsip rencana & catatan penerapan bertahap `sensorhub` Transsion (Tahap 1–3, hardening v10); status uji terkini ada di [STATUS.md](6.18/STATUS.md).
- [TEST-HISTORY.md](archive/6.18/TEST-HISTORY.md) — arsip tabel build lama (`6.18.65`–`6.18.66`) dan riwayat uji terverifikasi periode 25 November–5 Desember 2026.

### Arsip 7.3 (`archive/7.3/`)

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
