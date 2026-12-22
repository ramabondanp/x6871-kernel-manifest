<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Roadmap X6871 7.3

[Status per varian](STATUS.md) · [Isu](TRACKER.md) · [Migrasi firmware](firmware/165SP09/MIGRATION.md#papan-progres)

## Urutan kerja

Nomor **M** menandai tahap integrasi kernel, **D** menandai seri
perubahan driver dan **SP09** menandai pekerjaan khusus firmware.
Lihat [bringup M0–M6.2](../archive/7.3/BRINGUP-PLAN.md),
[evaluasi D1–D8](../archive/7.3/MTK-COMMON-D4-D8.md) dan
[modernisasi D9](../archive/7.3/SCHED-DVFS-D9.md).
Keberhasilan bringup sebelumnya tidak menggantikan kontrol firmware baru.

| Urutan | Pekerjaan | Syarat melanjutkan |
|---|---|---|
| 1 · SP09.0–2 | Konfirmasi firmware, slot dan kontrol. Cocokkan [pin dan paket](STATUS.md#pin-aktif-dan-bukti-per-varian). | Bukti stock lengkap, kontrol [lolos audit dan boot](firmware/165SP09/MIGRATION.md#sp092--bangun-kontrol-dan-periksa-boot-awal). Simpan hash per varian. |
| 2 · SP09.3–4 | Isolasi [suspend TCPC](subsystems/charging.md#chg-001) dan [PM DRM](subsystems/display.md#disp-002). | Jalur galat dan pemulihan teruji. Tahan kandidat bila boot, keselamatan pengisian atau fungsi inti terganggu. |
| 3 · SP09.5–7 | Periksa [JPEG](subsystems/camera.md#cam-002), [GPUEB](subsystems/gpu.md#gpu-001), [thermal](subsystems/thermal.md#therm-001), [D9](subsystems/scheduler.md#sched-002) dan [daftar muat](firmware/165SP09/MODULES.md#keputusan-integrasi-sp097). | Kaitkan tiap keputusan dengan bukti. Uji regresi fungsional saat ada gejala. |
| 4 · SP09.8 | Ulangi [audit paket final](firmware/165SP09/MIGRATION.md#syarat-uji-perangkat) dan [boot](validation/boot.md). | Catat status tiap varian. Tinjau regresi dan patch sementara sebelum promosi. |

Jika pin berpindah, unduh acuan yang sama dan ulangi pemeriksaan
terdampak. Gunakan [kontrol historis](validation/history.md#kontrol-sp092)
untuk mengisolasi perubahan. Pertahankan perbedaan antara hasil host,
boot dan fungsi.

## M6–M8 — Uji perangkat dan stabilisasi

Berdasarkan keputusan 16 Desember 2026, gunakan pengujian fungsional
sebagai panduan saat ada gejala. Bedakan hasil build, boot dan fungsi
perangkat.

- **M6.** Verifikasi boot pada firmware 165SP09, sentuhan recovery dan
  deteksi perangkat inti.
- **M7.** Bandingkan fungsi inti dengan stock 165SP09 dan build
  kontrol 7.3 pada firmware yang sama. Periksa [regresi yang diketahui](TRACKER.md) dan
  [cakupan runtime](../archive/7.3/TRACKER-HISTORY.md#4-known-limitation--cakupan-uji-m7m8)
  termasuk scheduler, PELT, VIP, Rust Binder, Hiber dan IncFS.
- **M8.** Uji reboot, suspend/resume, deep sleep dan beban GPU/Binder.
  Bandingkan suhu serta konsumsi daya. Tinjau syarat pelepasan patch
  sementara dan periksa hasil audit seri final.

### Promosi setelah M8

Setelah M7–M8 lulus, **8/8 ABI resmi AOSP** tercapai pada pin KMI 1+, dan
maintainer menyetujui promosi, lakukan langkah berikut.

1. Integrasikan tooling 7.3 dari `experiment/7.3/` ke struktur utama root
   (`tools/`, `patches/`, `local_manifest-*.xml`).
2. Perbarui panduan pengguna (`README.md`, `docs/guides/`) dan profil default.
3. Putuskan pemeliharaan atau pengarsipan `6.18-lts` secara terpisah.

### Backport ke 6.18-lts

Setelah [evaluasi D1–D8](../archive/7.3/MTK-COMMON-D4-D8.md#kriteria-selesai-dan-keputusan-backport),
audit kandidat dan uji regresi gabungan, nilai kebutuhan, dependensi
dan risiko tiap commit. Bila disetujui, sesuaikan dengan API 6.18 lalu
jalankan build, audit ABI dan uji perangkat 6.18 secara terpisah.
