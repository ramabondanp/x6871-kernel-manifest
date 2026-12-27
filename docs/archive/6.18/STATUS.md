<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Status Linux 6.18 untuk X6871

> **Dibekukan 27 Desember 2026.** Pengembangan pindah ke [7.3](../../7.3/STATUS.md).
> Skrip dan patch terakhir ada di [commit `257808676f48`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/257808676f48c0ecb1ee1e7bd3e106faeb567581).
> Revisi sumber saat dibekukan adalah common `3a182c7628ca`,
> device `76a8a36255df` dan vendor `3d69d9f1dce5`. Kombinasi ini belum
> dibangun ulang. Image yang pernah diuji memakai revisi di tabel bawah.

**Single Boot KernelSU 6.18.67 lulus boot Android dan akses root pada 10 Desember 2026.**
Varian standar dan TWRP belum diuji pada build ini. Acuan firmware
perangkat adalah [Android 16 / XOS 16.3.0 SP20](../../../README.md#kompatibilitas-perangkat).

[Build stabil](BUILD.md#build) · [Flash dan rollback](FLASH-AND-TEST.md#3-flash-dan-rollback) · [Diagnosis regresi](TRACKER.md)

## Image rujukan

Kedua varian memakai kernel yang sama. Nama berkas dapat dipakai ulang.
Cocokkan MD5 dan revisi pada `.buildinfo` sebelum membandingkan hasil.

- KernelSU memakai `boot-single-6.18-lts-rama982-kernelsu.img`.
- Varian standar memakai `boot-single-6.18-lts-rama982.img`.

| Varian | MD5 image 64 MiB | Bukti perangkat |
|---|---|---|
| KernelSU | `499f94efb6eb05bf9489897a7f0aec8c` | MD5 `boot_a` cocok. Android selesai boot dan `su -c id` mengembalikan `uid=0(root)`. |
| Standar | `fabdfbf341795137446cead5cfa0cf2c` | Belum diuji boot. |

| Komponen | Revisi dalam build rujukan |
|---|---|
| Rilis | `6.18.67-android17-6-g8c68c7fdb2f2-rama982-4k`, KMI 6, halaman 4 KiB |
| Manifest | [`bf33825831f4`](https://github.com/ramabondanp/x6871-kernel-manifest/commit/bf33825831f40171045fbe63cbbb7375ed26f6e8) |
| GKI | `3a182c7628ca` menjadi `8c68c7fdb2f2` setelah [patch SELinux](SELINUX.md#patch-kernel) |
| Modul perangkat | `c1ed0ff6192ab` |
| Modul vendor | `277ebdd3672a` |

[Manifest dasar](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/local_manifest-6.18.xml) mengikuti cabang modul
`x6871-android17-6.18`. [Overlay LTS](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/local_manifest-6.18-lts.xml)
mengunci revisi `common`. Hasil di atas hanya berlaku untuk revisi yang
tercantum di tabel. Sinkronisasi baru bisa mengambil commit modul lain.

**Dampak keamanan.** Pada profil LTS ini, kernel melewati pemeriksaan
SELinux `firmware_load` untuk pembacaan firmware meski policy menolak
akses. Pengecualian ini tetap berlaku saat SELinux `Enforcing`.
Lihat [cakupan dan alternatif policy](SELINUX.md).

## Hasil uji KernelSU

- `sys.boot_completed=1`, `vendor.all.modules.ready=1`, SELinux `Enforcing`
  dan 506 modul termuat. Log yang tersedia mulai detik 53,2 tidak memuat
  Oops, panic, UBSAN, kegagalan KCFI, `Unknown symbol` atau `WARNING: CPU`.
- Layanan kamera mendeteksi lima perangkat. Pengambilan gambar belum diuji.
  Wi-Fi menyala tanpa koneksi dan Bluetooth mati saat pemeriksaan.
  Koneksi Wi-Fi dan Bluetooth pada build ini belum terverifikasi.
- Lihat [bukti TWRP dan konektivitas untuk build terdahulu](#bukti-subsistem).

## Komposisi dan verifikasi

| Jalur | Cakupan uji host | Batas hasil |
|---|---|---|
| [Single Boot LTS](SINGLE-BOOT.md) | Build `user` dan GKI lokal lulus. KMI/ABI ketat **8/8** pada 502 modul. Fase 1 memuat 317 entri dan Fase 2 memuat 16. Kedua image lulus AVB. | Ramdisk standar kosong. Ramdisk KernelSU berukuran 499.069 B. `kernelsu.ko` di ramdisk tidak menyediakan CRC impor yang bisa diperiksa. |
| [Lima image cadangan](BUILD.md#repack-5-image) | KMI/ABI ketat **8/8** pada 488 entri dari `vendor_boot` (221), `vendor_dlkm` (210) dan `odm_dlkm` (57). Kedua DLKM lulus pemeriksaan ukuran dan hashtree AVB. | `system_dlkm` dihitung terpisah. Audit staging ini belum mencakup repack `vendor_boot` dengan OrangeFox dan uji boot set lengkap 6.18.67. |
| [GKI pembanding r13](BUILD.md#pembanding-r13) | Linux 6.18.32, KMI 5, 9.593 simbol ABI. Verifikasi 8/8 pada set pembanding. | Pisahkan semua image, modul dan keluaran build dari LTS. |

Pada Single Boot, `vmlinux.symvers` dan sertifikat X.509 cocok dengan
hasil Kleaf. Audit struktur privat lulus 3/3. Pemindaian KCFI mencatat
90 pasangan tanpa perbedaan, dua nama tanpa pasangan dan satu modul
dengan registrasi privat yang tidak terpindai (`ufs-mediatek-mod.ko`).

## Bukti subsistem

Gunakan hasil terdahulu sebagai pembanding bila gejala muncul.
[Daftar uji regresi](FLASH-AND-TEST.md#5-checklist-regresi)
mencakup pengujian fungsional. Build, audit statis, ABI dan boot tetap
wajib untuk menilai build baru.

| Area | Bukti terakhir yang relevan | Pemeriksaan yang masih terbuka |
|---|---|---|
| Recovery dan radio | Single Boot v2 6.18.66 lulus TWRP, Wi-Fi dan Bluetooth sejak boot awal. | TWRP dan koneksi kedua radio pada image rujukan. |
| Layar dan sentuh | Preload I2C Iris5 v3 pada 6.18.66 lulus reboot tanpa gangguan animasi. Warna separuh layar pernah berubah setelah reboot dari TWRP. | Reboot dari TWRP, MEMC, HDR, peningkatan video XOS dan pemulihan laju sentuh setelah layar bangun. |
| Sensor dan kamera | Uji v3–v8 mencatat 25 sensor, CWB RGB, ALS, proximity, OTP dan data OIS. Uji v10 mencakup penghitung SensorHub, ioctl HWC dan pemantauan status. Foto hitam belum berulang pada uji awal 6 Desember. | Pemulihan NV setelah SCP dimulai ulang, kegagalan registrasi CWB, suspend penuh tanpa USB, fokus dan stabilisasi fisik. Pantau foto hitam berulang. |
| Daya | Pada adaptor PD/PPS 68 W, daya terukur sekitar 22 W pada mode MID dan sekitar 30 W setelah mode diubah. | Identitas adaptor asli dan negosiasi TFCP 45 W belum dikonfirmasi. |
| Stabilitas | Hang 29 November 2026 tidak berulang selama tiga hari pemakaian setelah empat perbaikan scheduler. Perangkat menjalani lebih dari sepuluh reboot TWRP. | Penyebab pasti dan durasi operasi tanpa reboot belum diketahui. Log awal `spmi-mtk-pmif` dan `tc_gauge` masih perlu diperiksa jika muncul gejala. |

Lihat [hasil audio, video, thermal dan APU](BUILD-HISTORY.md#status-subsistem-saat-ini),
[identitas build sebelumnya](BUILD-HISTORY.md#status-uji-terkini--image-rujukan)
dan [riwayat uji awal](TEST-HISTORY.md).
