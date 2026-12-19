<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Bringup awal X6871 di Linux 7.3 · M0–M6.2

> **Arsip** · Kriteria dan cakupan awal dari manifest `fcdc11563ba9`.
> Jumlah modul dan hasil pengujian di bawah berlaku untuk fase awal.
> Untuk seri 165SP09, lihat [rencana aktif](../../7.3/PLAN.md) dan
> [status uji](../../7.3/STATUS.md).

## Kriteria bringup

| Fase | Kriteria |
|---|---|
| M0–M2 | Kunci 52 proyek. Bangun GKI arm64 4 KiB, verifikasi 90 modul produksi dan kompilasi 448 objek driver inti. |
| M3 | Integrasi profil `full` dengan `modpost` bersih dan audit fitur. |
| M4 | Kemas Single Boot 64 MiB dan verifikasi modul dari satu set build. Isolasi image M4 untuk pemeriksaan lokal. Jangan flash atau merilisnya. |
| M5 | Ulangi delapan pemeriksaan lokal pada build independen. |
| M6 | Boot Android 17, pemeriksaan firmware recovery dan deteksi perangkat inti. |

Lihat [audit pra-bringup](PORTING-ANALYSIS.md), [prosedur M1–M5](BUILD-MILESTONES.md)
dan [hasil per fase](BUILD-HISTORY.md#ringkasan-fase-m0m8).
M5.6 tetap diperlukan untuk kandidat final. Hasil audit lokal satu
build tidak mencakup verifikasi independen atau ABI resmi.

## Tahapan M3

| Tahap | Ringkasan cakupan (selesai) |
|---|---|
| M3.0 — Infrastruktur | Salinan terisolasi `prepare-full.sh` + inventaris fitur awal |
| M3.1 — Scheduler | Ekspor `__sched_proxy_exec`, `__scx_switched_all`, serta 3 hook NOHZ, utilisasi, dan VIP |
| M3.2 — PELT | Kontrol multiplier + notifier PELT (`sizeof(struct rq) == 5.312` byte konsisten) |
| M3.3 — Task Turbo | 4 hook non-Binder (comm, nice, futex, cgroup) + penyisipan waiter rwsem + registrasi kelompok RVH |
| M3.4 — Rust Binder | 7 hook lokal Rust Binder untuk Task Turbo, VIP Engine, dan Hiber + port `TF_DEFER_COMPLETE` (`0x80`) |
| M3.5 — Integrasi | Build penuh GKI + MGK in-tree + 416 modul OOT (`522` modul lulus `modpost` & KCFI) |
| M3.6 — Audit fitur | Paritas 19 pasangan simbol, ABI userspace arm64 (119 ioctl/command), dan 39 tes host inisialisasi/antrean |

Rincian tersedia pada [uji per subsistem](BUILD-MILESTONES.md#uji-per-subsistem-m31m36)
dan [audit fitur M3.6](M3.6-AUDIT.md).

## Boot dan recovery M6

[Kronologi M1–M6.1](BRINGUP-LOG.md) mencatat pemeriksaan firmware
recovery. [Riwayat M6.1–M6.2](TRACKER-HISTORY.md#2-blocker-bringup-yang-sudah-diselesaikan-m61m62)
menjelaskan hambatan boot dan pemuatan firmware. Syarat pelepasan
[patch kompatibilitas](../../7.3/TRACKER.md#patch-kompatibilitas-sementara)
tetap dipantau pada profil aktif.
