<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Status Linux 7.3 LTS

**Fokus saat ini · [Scheduler dan DVFS D9](SCHED-DVFS-PLAN.md#papan-progres)**

D9.1–D9.4 sudah masuk repo device. Audit D9.5 mempertahankan afinitas
cluster MTK dan siklus governor `sugov_ext`. Langkah berikutnya adalah
[build gabungan D9.6](BUILD.md#iterasi-single-boot-kernelsu-73).
**Image terakhir yang diuji di perangkat masih P4.**

## Kandidat D9

| Komponen | Sumber atau hasil |
|---|---|
| Kernel | 7.3.5 LTS, arm64 4 KiB, KMI 0 · [pin common](../../experiment/7.3/local_manifest-7.3.xml) `01edf3f5566f` |
| [Pin modul](../../experiment/7.3/full.lock) | device `e81d080fd843` · vendor `1ae0e195893c` |
| Uji host | D9.4 lulus 23.409 kombinasi clamp. D9.5 memodelkan 255 mask CPU. Topologi aktual belum diukur di perangkat. |
| Build gabungan dan ABI lokal | Menunggu D9.6 |
| Boot dan performa | Belum diuji pada D9. Belum ada pengukuran perbandingan performa. |
| ABI resmi AOSP | **NOT RUN**. Pin ini belum menyediakan `gki/aarch64/abi.stg` resmi. |

### Setelah build D9.6

1. Cocokkan `.buildinfo` dengan sumber di atas dan periksa `SHA256SUMS`
   untuk kedua varian. Catat Build ID, hasil audit, serta selisih terhadap P4.
2. Setelah **8/8 ABI lokal** lulus, catat hasil integrasi kode di
   [progres D9](SCHED-DVFS-PLAN.md#integrasi-d96). Pisahkan hasil host
   dari hasil boot.
3. Bila diuji di perangkat, cocokkan hash partisi aktif dan Build ID,
   lalu catat boot, respons saat menggulir dan perpindahan aplikasi.
   Gunakan [diagnostik](SCHED-DVFS-PLAN.md#diagnostik-opsional) jika ada gejala.

## Image rujukan

**P4 · KernelSU · boot PASS pada 17 Desember 2026.** SHA-256 `boot_a`
dan Build ID cocok. Varian standar belum diuji di perangkat.
Kedua image Single Boot memakai header v4 dan berukuran 64 MiB.

| Identitas P4 | Nilai |
|---|---|
| Sumber | common `01edf3f5566f` · device `8d6751cb875a` · vendor `1ae0e195893c` |
| Rilis | `7.3.5-android18-0-g01edf3f5566f-dirty-4k` |
| Build ID | `bdffb4c912c84a23ec9e24af4a7ffbce02f15edb` |
| KernelSU SHA-256 | `48aecb478d8cd8ac237ea1c2aa5533a5cf490da7361b57b09a92acdceacc9225` |
| Standar SHA-256 | `ced5221267b4df7c7eadf1c6f289660d5923aed099efc5b1b255be866d8b2d99` |
| KernelSU / standar MD5 | `70b33c98c5b535defee44a916e325da4` / `c19f9345843dc85b546f5545bffa4873` |
| ABI lokal | **8/8 PASS**, 0 CRC berbeda, 0 impor non-KMI di luar daftar yang diizinkan |
| Reproduksi | Build independen M5.6 belum dilakukan untuk P4 |

Nama berkas dipakai ulang. Identifikasi paket dengan SHA-256.
[Bukti P4 dan paket terdahulu](../archive/7.3/BUILD-HISTORY.md#image-rujukan)
mencakup dua build P0 yang berbeda untuk uji layar dan pengukuran waktu build.

## Status uji perangkat dan subsistem

Setiap baris menyebut versi yang benar-benar diuji. Hasil versi lama
tidak memastikan perilaku kandidat D9.

| Subsistem | Bukti terakhir | Batas verifikasi |
|---|---|---|
| Scheduler, PELT, Task Turbo, VIP | Boot D6 lulus | Perilaku runtime D9 belum diuji |
| Panel dan video | P4 melalui siklus layar, kecerahan, transisi 60↔120 Hz dan rotasi YouTube tanpa timeout CMDQ, underflow OVL atau timeout fence | Kecerahan saat transisi 144 Hz dan pemeriksaan visual setelah layar menyala belum dicatat |
| Kamera | Pergantian mode dengan AI AF bawaan lulus pada D7.2 | Malam otomatis, Super Malam dan HDR setelah perubahan D7.3 belum dikonfirmasi |
| TWRP dan sentuhan | Sentuhan recovery lulus pada 7.3.1, sentuhan Android berfungsi pada 7.3.2 | Perlu uji ulang recovery pada LTS |
| Konektivitas | Wi-Fi tersambung di 7.3.2, data CCMNI tercatat pada D3 | Transfer, panggilan, IMS, Bluetooth dan GPS belum diuji menyeluruh |
| Sensor, audio, pengisian, NFC dan sidik jari | Perangkat terdeteksi pada 7.3.2 | Uji fungsi pada LTS masih terbuka |
| Mali, haptic, LED, Iris5, IncFS | [Bukti awal](../archive/7.3/BUILD-HISTORY.md#status-uji-perangkat--subsistem) | Belum ada verifikasi lengkap pada LTS |
| Stabilitas | Boot P4 terkonfirmasi | Suspend/resume, deep sleep dan beban berulang masih terbuka |

## Ringkasan fase M0–M8

- **M0–M6.2 selesai** untuk bringup awal, termasuk boot Android 17.
- **M7 terbuka.** Prioritaskan D9 dan tindak lanjut [regresi](TRACKER.md)
  saat muncul gejala. Checklist fungsional tersedia untuk pengujian terarah.
- **M8 terbuka.** Stabilitas dan [build independen seri final](BUILD.md#build-independen-m56)
  masih diperlukan. Rilis publik mengikuti [syarat promosi](PLAN.md#promosi-setelah-m8).

Lihat [indeks arsip 7.3](../README.md#arsip-73-archive73) untuk riwayat teknis.
