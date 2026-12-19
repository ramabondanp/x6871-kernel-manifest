<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana Porting X6871 ke Linux 7.3

[Status fase dan hasil uji](STATUS.md#ringkasan-fase-m0m8) ·
[Scheduler dan DVFS D9](SCHED-DVFS-PLAN.md) · [Panduan build](BUILD.md)

Target eksperimen adalah **Single `boot.img` pada X6871 165SP09**.
Ikuti [rencana migrasi dari 155SP20](SP09-PLAN.md). Pengguna wajib
memperbarui firmware lengkap sebelum memasang kandidat seri ini.
Jalur lima image 7.3 ditunda. Profil [6.18-lts](../6.18/STATUS.md)
tetap terpisah.

## Keputusan repositori dan cabang

**Disepakati 12 Desember 2026.** Manifest tetap di `main` dengan profil 7.3
terisolasi di [`experiment/7.3/`](../../experiment/7.3/README.md) dan ruang
kerja kernel terpisah dari 6.18.

| Repositori | Jalur stabil (`6.18-lts`) | Jalur eksperimen (`7.3`) |
|---|---|---|
| `x6871-kernel-manifest` | `main`, skrip di root | `main`, profil di `experiment/7.3/` |
| `alps-kernel_device_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `a1c44ef086a3`) |
| `alps-vendor_mediatek_kernel_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` (cabang dari `277ebdd3672a`) |
| AOSP `kernel/common` | `android17-6.18-lts` | `android18-7.3-lts` upstream dengan pin SHA, tanpa fork; manifest dasar tetap `common-android18-7.3` |

Pertahankan checkout utama `common` bersih. Terapkan [patch integrasi](../../experiment/7.3/patches/common-7.3/series)
hanya di salinan terisolasi dan [patch pengemasan](../../experiment/7.3/patches/single-boot/series)
saat Single Boot. DTB dan DTBO stock tetap utuh.
[Alur modul](../../experiment/7.3/MODULES.md) mengatur commit dan tree
di [full.lock](../../experiment/7.3/full.lock).

## Kriteria fase M0–M8

| Fase | Kriteria |
|---|---|
| M0–M2 | Kunci 52 proyek. Bangun GKI arm64 4 KiB, verifikasi 90 modul produksi dan kompilasi 448 objek driver inti. |
| M3 | Integrasi profil `full` dengan `modpost` bersih dan audit fitur. |
| M4 | Kemas Single Boot 64 MiB dan verifikasi modul dari satu set build. Isolasi image M4 untuk pemeriksaan lokal. Jangan flash atau merilisnya. |
| M5 | Ulangi delapan pemeriksaan lokal pada build independen. |
| M6 | Catat boot Android 17 pada bringup awal secara terpisah. Untuk seri baru, verifikasi boot pada firmware 165SP09, sentuhan recovery dan deteksi perangkat inti. |
| M7–M8 | Periksa regresi dan stabilitas seri final sebelum menilai promosi. |

Lihat [kronologi M1–M6.1](../archive/7.3/BRINGUP-LOG.md) dan
[audit pra-bringup](../archive/7.3/PORTING-ANALYSIS.md).

## Tahapan M3

Pertahankan Rust Binder dan kesetaraan fitur X6871 dengan 6.18-lts,
termasuk modul opsional dan konsumennya. Catat fitur yang belum pulih
di `full` sebagai pekerjaan M3. Gunakan `minimal` sebagai pembanding dan
jalur cadangan.

[Audit awal profil `full`](../archive/7.3/M3.6-AUDIT.md) mencakup
scheduler, PELT, Task Turbo dan Rust Binder.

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

Gunakan ABI build `full` arm64 4 KiB `notrim` dari pin dan seri patch
yang sedang diuji. Bandingkan `Module.symvers`, `vmlinux.symvers`,
`abi_symbollist.raw` dan STG dari build tersebut. Dump STG lama hanya
digunakan untuk diagnostik.

[Daftar izin lokal](../../experiment/7.3/abi/x6871/x6871.raw) berisi
1.076 simbol impor `vmlinux` di luar KMI, termasuk tiga tracepoint
`android_vh_freq_qos_*` untuk `cpudvfs.ko` sejak D5. Tinjau perubahan
bersama [daftar konsumen](../../experiment/7.3/abi/x6871/consumers.tsv)
dan [checksum](../../experiment/7.3/abi/x6871/SHA256SUMS) dalam commit
terpisah. Jangan membangkitkan daftar izin dari kandidat saat audit.

[Audit lokal](BUILD.md#verifikasi-lokal-m54) harus lulus **8/8**
sebelum uji perangkat eksperimental. Kandidat final M6 juga wajib
lulus audit statis. Ulangi verifikasi pada
[build independen M5.6](BUILD.md#build-independen-m56) dengan kriteria
ABI build aktif.

1. Sumber dan pin cocok.
2. KMI dan `vermagic` konsisten.
3. Ekspor terproteksi dan tanda tangan modul GKI valid.
4. Dependensi boot awal dan recovery lengkap.
5. Penyedia dan CRC semua impor cocok dengan build.
6. STG cocok dengan ekspor aktual, symvers dan cakupan KMI build.
7. Seluruh impor `vmlinux` tercakup KMI build atau daftar izin lokal.
8. Daftar muat, Build ID dan DWARF `struct rq` konsisten untuk pemakai `runqueues`.

Tinjau dan catat selisih `stgdiff` saat pin, konfigurasi atau patch common
berubah. Selisih ini dan pembanding Gerrit 4468023 PS6 bersifat diagnostik.
Rilis publik memerlukan **8/8 ABI resmi AOSP** terhadap `gki/aarch64/abi.stg`
pada cabang, KMI, arsitektur dan ukuran halaman yang sesuai.

## M6–M8 — Uji perangkat dan stabilisasi

Berdasarkan keputusan 16 Desember 2026, gunakan pengujian fungsional
sebagai panduan saat ada gejala. Bedakan hasil build, boot dan fungsi
perangkat. Untuk D9 ikuti [kriteria integrasi](SCHED-DVFS-PLAN.md#integrasi-d96).

- **M7.** Bandingkan fungsi inti dengan stock 165SP09 dan build
  kontrol 7.3 pada firmware yang sama. Periksa [regresi yang diketahui](TRACKER.md) dan
  [cakupan runtime](../archive/7.3/TRACKER-HISTORY.md#4-known-limitation--cakupan-uji-m7m8)
  termasuk scheduler, PELT, VIP, Rust Binder, Hiber dan IncFS.
- **M8.** Uji reboot, suspend/resume, deep sleep dan beban GPU/Binder.
  Bandingkan suhu serta konsumsi daya. Tinjau syarat pelepasan patch
  sementara dan ulangi [build independen bersih](BUILD.md#build-independen-m56)
  untuk seri final.

### Promosi setelah M8

Setelah M7–M8 lulus, **8/8 ABI resmi AOSP** tercapai pada pin KMI 1+, dan
maintainer menyetujui promosi:
1. Integrasikan tooling 7.3 dari `experiment/7.3/` ke struktur utama root
   (`tools/`, `patches/`, `local_manifest-*.xml`).
2. Perbarui panduan pengguna (`README.md`, `docs/guides/`) dan profil default.
3. Putuskan pemeliharaan atau pengarsipan `6.18-lts` secara terpisah.

### Backport ke 6.18-lts

Setelah [evaluasi D1–D8](../archive/7.3/MTK-COMMON-D4-D8.md#kriteria-selesai-dan-keputusan-backport),
build independen dan uji regresi gabungan, nilai kebutuhan, dependensi
dan risiko tiap commit. Bila disetujui, sesuaikan dengan API 6.18 lalu
jalankan build, audit ABI dan uji perangkat 6.18 secara terpisah.
