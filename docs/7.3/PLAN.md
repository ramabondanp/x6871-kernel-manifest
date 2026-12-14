<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana Porting X6871 ke Linux 7.3

Diperbarui: 2026-12-14 (UTC)

> **Status terkini:** fase **M0–M6.2 selesai** (Android 17 boot penuh dan
> sentuhan TWRP aktif). Fokus saat ini berada pada **M7–M8** dan syarat
> promosi. Lihat [`STATUS.md`](STATUS.md) untuk hasil uji terkini dan hash
> image rujukan, serta [`TRACKER.md`](TRACKER.md) untuk isu terbuka.

Target eksperimen adalah **Single `boot.img`** di atas firmware stock X6871
SP20 (jalur 5-image 7.3 ditunda). Pertahankan [6.18-lts](../6.18/STATUS.md)
sebagai profil stabil harian dan siapkan image stock untuk pemulihan.

## Keputusan repositori dan cabang

**Disepakati 12 Desember 2026.** Manifest tetap di `main` dengan profil 7.3
terisolasi di [`experiment/7.3/`](../../experiment/7.3/README.md) dan ruang
kerja kernel terpisah dari 6.18.

| Repositori | Jalur stabil (`6.18-lts`) | Jalur eksperimen (`7.3`) |
|---|---|---|
| `x6871-kernel-manifest` | `main`, skrip di root | `main`, profil di `experiment/7.3/` |
| `alps-kernel_device_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `a1c44ef086a3`) |
| `alps-vendor_mediatek_kernel_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `277ebdd3672a`) |
| AOSP `kernel/common` | `android17-6.18-lts` | `android18-7.3` upstream dengan pin SHA, tanpa fork |

Aturan kerja utama:
- Jaga checkout utama `common` tetap bersih; terapkan seri patch integrasi
  ([`common-7.3/series`](../../experiment/7.3/patches/common-7.3/series)) hanya
  pada salinan terisolasi dari revisi terkunci, dan seri pengemasan
  ([`single-boot/series`](../../experiment/7.3/patches/single-boot/series))
  hanya pada tahap Single Boot.
- Commit perubahan driver/modul langsung di repo device atau vendor cabang
  `x6871-android18-7.3` dan kunci revisinya pada [`full.lock`](../../experiment/7.3/full.lock)
  (lihat [`MODULES.md`](../../experiment/7.3/MODULES.md)).
- DTB dan DTBO stock tetap utuh tanpa modifikasi.

## Urutan kerja dan status fase (M0–M8)

Detail kronologi M1–M6.1 tersimpan di [`BRINGUP-LOG.md`](../archive/7.3/BRINGUP-LOG.md)
dan audit pra-bringup di [`PORTING-ANALYSIS.md`](../archive/7.3/PORTING-ANALYSIS.md).

| Tahap | Kriteria selesai | Status |
|---|---|---|
| M0 — Baseline | 52 proyek terkunci lintas repo, workspace 7.3 terpisah dari 6.18 | **Selesai** |
| M1 — GKI | Kleaf membangun GKI arm64 4 KiB (`Image`, `vmlinux`, `Module.symvers`, 90 modul produksi) dan analisis MGK lulus | **Selesai** |
| M2 — Modul minimum | 448 objek driver inti X6871 terkompilasi; daftar modul ditunda dan konsumennya tercatat | **Selesai** |
| M3 — Integrasi `full` | Modul opsional dan hook pulih pada profil `full`, `modpost` & audit fitur M3.6 lulus | **Selesai** |
| M4 — Single Boot | Single `boot.img` eksperimen muat di 64 MiB (`Image` mentah < 115 MiB) dan lulus cek internal satu set build | **Selesai** |
| M5 — Verifikasi ABI | Audit statis selesai, acuan lokal dibekukan, dan verifikasi **8/8 lokal** terulang pada build independen M5.6 | **Selesai (lokal)** |
| M6 — Boot Android | Android 17 boot penuh, TWRP sentuhan aktif, perangkat keras inti terdeteksi | **Selesai (M6.2)** |
| M7 — Hardware inti | Seluruh subsistem inti, fitur M3 runtime, dan regresi terhadap `6.18-lts` terverifikasi | **Terbuka** |
| M8 — Kandidat harian | Uji stabilitas berulang lulus, build independen bersih seri final, dan syarat rilis **8/8 ABI resmi** terpenuhi | **Terbuka** |

## Tahapan M3

Profil `full` memulihkan kesetaraan fitur 6.18-lts di atas Rust Binder sambil
mempertahankan `stock` (acuan AOSP) dan `minimal` (pembanding regresi). Seluruh
sub-tahap M3.0–M3.6 telah selesai dan terdokumentasi di
[`M3.6-AUDIT.md`](../archive/7.3/M3.6-AUDIT.md):

| Tahap | Ringkasan cakupan (selesai) |
|---|---|
| M3.0 — Infrastruktur | Salinan terisolasi `prepare-full.sh` + inventaris fitur awal |
| M3.1 — Scheduler | Ekspor `__sched_proxy_exec`, `__scx_switched_all`, serta 3 hook NOHZ, utilisasi, dan VIP |
| M3.2 — PELT | Kontrol multiplier + notifier PELT (`sizeof(struct rq) == 5.312` byte konsisten) |
| M3.3 — Task Turbo | 4 hook non-Binder (comm, nice, futex, cgroup) + penyisipan waiter rwsem + registrasi kelompok RVH |
| M3.4 — Rust Binder | 7 hook lokal Rust Binder untuk Task Turbo, VIP Engine, dan Hiber + port `TF_DEFER_COMPLETE` (`0x80`) |
| M3.5 — Integrasi | Build penuh GKI + MGK in-tree + 416 modul OOT (`522` modul lulus `modpost` & KCFI) |
| M3.6 — Audit fitur | Paritas 19 pasangan simbol, ABI userspace arm64 (119 ioctl/command), dan 39 tes host inisialisasi/antrean |

## ABI lokal X6871

Kebijakan M5.1–M5.6 berlaku khusus untuk Single Boot X6871 arm64 4 KiB
`notrim` selama AOSP belum membekukan `gki/aarch64/abi.stg` KMI 1 (sekitar
Maret 2027):

- **Acuan beku M5.3:** gabungan `2.886` simbol KMI arm64 + `1.075` simbol
  `vmlinux` X6871 (`3.961` simbol total), dikunci pada
  [`experiment/7.3/abi/x6871/SHA256SUMS`](../../experiment/7.3/abi/x6871/SHA256SUMS).
- **8 gerbang lokal (`audit-m5.sh --local`):** (1) sumber & pin, (2) KMI &
  `vermagic`, (3) ekspor terproteksi & tanda tangan GKI, (4) boot awal &
  recovery, (5) seluruh impor lokal, (6) `stgdiff` & CRC terhadap acuan beku
  `3.961` simbol, (7) penolakan impor `vmlinux` baru di luar daftar lokal, dan
  (8) daftar muat + kecocokan Build ID & DWARF `struct rq` seluruh pemakai
  `runqueues`.
- **Aturan disiplin:** jangan memperbarui acuan otomatis saat verifikasi;
  perubahan acuan memerlukan tinjauan selisih dan commit tersendiri. Gerrit
  4468023 PS6 (6/8) hanya dipakai sebagai pembanding diagnostik terpisah.
- **Syarat rilis:** kelulusan lokal **8/8** membuka pengujian perangkat
  eksperimental (M6–M8), tetapi **rilis publik tetap memerlukan 8/8 ABI resmi
  AOSP** setelah KMI 1 dibekukan dan pin `common` diperbarui.

## M6–M8 — Uji perangkat dan stabilisasi

1. **M6 (selesai di M6.2):** boot Android 17 dan sentuhan TWRP terkonfirmasi
   dengan SHA-256 tercatat di [`STATUS.md`](STATUS.md).
2. **M7 (fokus aktif):**
   - Perbaiki dua peringatan non-fatal workqueue 7.3 (`sensorhub` dan
     `trace_mmstat`; [`TRACKER.md`](TRACKER.md#3-isu-terbuka-non-fatal--reproduksi)).
   - Uji runtime scheduler (CPU pause/resume, NOHZ, kedua konsumen fair & fork,
     migrasi task, EEVDF, proxy execution, multiplier PELT 1/2/4, dan status
     picker VIP).
   - Periksa kapasitas aktual `android_task_vendor_data_size` (`512` byte) di
     `dmesg`, perilaku transaksi Rust Binder (`TF_DEFER_COMPLETE` `0x80`,
     freeze/thaw Hiber), dan instalasi inkremental IncFS.
   - Bandingkan kamera, display/Iris5, GPU Mali, codec video, audio, modem 5G+,
     Wi-Fi, Bluetooth, NFC, GPS, sensor, sidik jari, haptic, LED, dan pengisian
     daya terhadap `6.18-lts` pada firmware SP20 yang sama.
3. **M8 (kandidat harian):**
   - Ulangi reboot, suspend/resume, deep sleep, dan beban GPU/Binder; bandingkan
     suhu serta konsumsi daya dengan `6.18-lts`.
   - Ulangi [build independen bersih](BUILD.md#build-independen-m56) untuk seri
     patch dan commit modul final.
   - Evaluasi pelepasan patch kompatibilitas sementara (`netbpfload` dan SELinux
     `firmware_load`) bila target ROM/policy sudah mendukung.

### Promosi setelah M8

Setelah M7–M8 lulus, **8/8 ABI resmi AOSP** tercapai pada pin KMI 1+, dan
maintainer menyetujui promosi:
1. Integrasikan tooling 7.3 dari `experiment/7.3/` ke struktur utama root
   (`tools/`, `patches/`, `local_manifest-*.xml`).
2. Perbarui panduan pengguna (`README.md`, `docs/guides/`) dan profil default.
3. Putuskan pemeliharaan atau pengarsipan `6.18-lts` secara terpisah.
