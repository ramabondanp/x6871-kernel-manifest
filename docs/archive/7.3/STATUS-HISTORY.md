<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Riwayat status 7.3 sebelum fork dan seri swap historis

Dokumen ini adalah arsip tertutup (baca-saja sesuai `AGENTS.md` §5).
Isinya dipindahkan dari [STATUS.md](../../7.3/STATUS.md) fase pra-fork:
hasil sebelum tahap pertama Linux 7.4 dan pengujian seri swap pada pin
AOSP `01edf3f5566f`. Pin, hash dan batas uji historis dipertahankan apa
adanya untuk penelusuran; jangan memperbaruinya. Status aktif ada di
[STATUS.md](../../7.3/STATUS.md).

### Hasil sebelum tahap pertama Linux 7.4

- **165 tes host** dan verifikasi pin 52 proyek lulus.
- Kompilasi objek ARM64 Rust Binder, Task Turbo, VIP Engine, Hiber dan
  Transsion UX lulus. Sembilan pasangan KCFI cocok. Delapan CRC simbol
  cocok dengan daftar lokal. VIP Engine menghasilkan 29 peringatan
  `missing-prototypes` yang juga muncul pada pin sebelumnya.
- Empat patch Single Boot dapat dipasang dan dilepas di indeks Git.
  Kleaf menghasilkan `-g79b7874e361f-x6871-rama982` pada checkout bersih.
  Seri ROCCET `79b7874` identik isi dan tree dengan pendahulunya
  `fe7273286` (patch-id sama); hanya metadata ACK/UPSTREAM yang dibenahi.
- Simulasi [hook PELT](../../../experiment/7.3/patches/common-7.3/pelt/README.md)
  memakai `ea657791d7f2`. Uji host swap dan simulasi pemeriksaan sumber M5
  memakai `da8659d6663e`.
- Build penuh pada pin `fe7273286` selesai (1254 dtk, 32 job, alur reuse
  bawaan): M3/M4/M5 semua rc=0, audit lokal **8/8**, CRC dan non-KMI
  kosong, `stgdiff` identik dengan build pin sebelumnya. `CONFIG_TCP_CONG_ROCCET=y`
  aktif. Boot pin `fe7273286` dan ABI resmi belum diuji. Hasil boot
  VINTF di bawah berasal dari build sebelumnya.

## Tabel swap

> **Historis (pra-fork).** Bagian ini mencatat pengujian seri swap pada
> pin AOSP `01edf3f5566f` sebelum migrasi fork. Mekanisme penerapan
> patch yang dijelaskan di bawah tidak lagi dipakai build aktif.

[Perubahan pada allocator](../../7.3/TRACKER.md#alokasi-tabel-swap) memakai pin
common `01edf3f5566f` dengan seri baru. [Alur build](../../7.3/BUILD.md#uji-host-tabel-swap)
mengganti lab dan work jika seri lama masih digunakan.

| Pemeriksaan | Hasil |
|---|---|
| Persiapan | `prepare-full.sh` memverifikasi 52 proyek dan kedua pin modul, memasang, melepas dan memasang ulang seri di lab baru. |
| Kompilasi | Kbuild mengompilasi `mm/swapfile.o` ARM64 dengan konfigurasi X6871, halaman 4 KiB, THP swap dan memcg aktif. |
| Model host | GCC, Clang serta GCC dengan ASan dan UBSan lulus dengan dan tanpa cadangan. Saat alokasi biasa gagal pada reclaim, cadangan memenuhi permintaan tanpa retry. Uji juga mencakup pool kosong, kegagalan inisialisasi, pelepasan melalui callback RCU dan konflik kepemilikan cluster. |
| Build dan audit | Build penuh profil `full` di lab dan work baru lulus dengan release `7.3.5-android18-0-g01edf3f5566f-x6871-rama982-4k`, device `dfe6b0d55dd4`, vendor `25ed5c2709f4`. Audit lokal **8/8 lokal** lulus; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| ABI lama | `stgdiff` terhadap `candidate.stg` build sebelum perubahan akhiran rilis identik; tidak ada perubahan graph tipe atau simbol. |
| Paket | `SHA256SUMS` lulus untuk kedua varian Single Boot target 165SP09; `.buildinfo` mencatat `kernel_dirty_files=0` dan `vendor_dirty_files=0`. |
| Batas uji | Alokasi, pool, penguncian dan RCU disimulasikan. Uji perangkat, ABI resmi 8/8, boot, frekuensi kegagalan dan latensi reclaim belum diuji untuk seri ini. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-single-7.3-experimental-rama982.img` | 67.108.864 | `e81a3000c4cfa6e879159c252eed75b4` | `60602e1d250410be14979a3d31a9058c55004897d98bccea1a9a7ce4d3a5377b` |
| `boot-single-7.3-experimental-rama982-kernelsu.img` | 67.108.864 | `bb941fa9e7216c7548b8836aa2b2f356` | `8a6097ec80f1a292057d9c5a1bd88056244d9289d6a09fb404eb8748d055ae2d` |
| `Image.lz4` | 46.659.416 | — | `2641d4adcb3d2506abf1a347a03537bb35038794242de2372c608e3378d9e0db` |

