<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Status Linux 7.3 LTS

**Belum ada kandidat terverifikasi pada firmware lengkap 165SP09.**
[Alur pengujian](build/README.md#uji-lokal-dengan-satu-build) ·
[Identitas firmware dan slot](firmware/165SP09/README.md#sebelum-memasang) ·
[Riwayat per paket](validation/history/README.md)

## Pin aktif dan bukti per varian

Pin aktif memuat commit X6871 di atas [Linux stable 7.3.11](LTS-MERGE.md)
yang digabung ke [AOSP 7.3.6 LTS](https://android.googlesource.com/kernel/common/+/eeb97cbfb69f326d2a90a3de6db6b4c7a95b3bf7).
[Build 1 Januari pukul 15.51 WIB](#build-7311-dengan-perbaikan-iris5-mali-dan-jeda-cpu)
memakai pin aktif dan lulus uji kernel di QEMU, tetapi **belum diuji di HP**.
[Build pukul 09.53 WIB](#build-7311-dengan-perbaikan-buffer-kamera) dengan pin
device sebelumnya **sudah boot di HP dengan Android 17**. KernelSU dari [build pukul 18.12 WIB](#build-7311-dan-boot-kernelsu-di-android-17)
dengan pin device sebelumnya berhasil boot di Android 17 dengan jejak
firmware 155SP20.
Profil `full`, Single Boot 4 KiB, target `165SP09`.

| Pin | Sumber |
|---|---|
| common, device dan vendor | `common_commit`, `commit` dan `vendor_commit` di [full.lock](../../profiles/7.3/full.lock) |
| LLVM dan Rust | [toolchain.lock](../../profiles/7.3/toolchain.lock) |
| firmware | [firmware.env](../../profiles/7.3/firmware.env) |

Halaman ini tidak menyalin pin aktif. Tiap build di bawah mencatat commit
yang dipakai. Bila berbeda dari pin, build itu belum mewakili pin aktif.

### Build 7.3.11 dengan perbaikan Iris5, Mali dan jeda CPU

Paket 1 Januari 2027 pukul 15.51 WIB memakai common `9a78c7cef555`,
device `d22913bd9598` dan vendor `e1531e559bf0`. Tanggal patch boot
2099-12-31. Perubahan driver dari paket 20.45:

| Bagian | Isi |
|---|---|
| Layar | [Node HBM ala stock](subsystems/display.md#disp-014), [layar abu-abu](subsystems/display.md#disp-015) dan [frame gen](subsystems/display.md#disp-016) Iris5 |
| CPU | [Permintaan pengosongan CPU](subsystems/scheduler.md#sched-006) |
| GPU | [Tujuh perbaikan Mali CSF](subsystems/gpu.md#gpu-004) |
| Kamera | [Batas ukuran buffer](subsystems/camera.md#cam-009) |

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20270101-1551-ksu.img` | `fd677ebd8cb7a5baab728d9990adcd5cfc0adadc722fd49b96ad4e5d3bcfd6d3` | `2e843b97659377f9150fe3116df6d8c9` |
| `boot-x6871-rama982-7.3.11-20270101-1551.img` | `b8b4ff3c4bb693ff1ba11e398d73ed5432c358c005c4cc67ea8ee74fc5eca236` | `5b98a28ac19aae3efcec9782c604016e` |

- ABI lokal **8/8**. Uji host display, scheduler, Task Turbo, jeda CPU,
  Mali dan kamera lulus.
- QEMU ARM64 8.2.2 lulus boot, stres dan uji modul masing-masing 1/1
  (439 modul dimuat, 59 gagal sesuai rencana). Peringatannya sama dengan
  build sebelumnya.
- Device dan vendor yang sama boot di HP pada [paket 7.4 pukul
  14.37](../mainline/README.md#status).
- **NOT RUN** untuk boot dan fungsi 7.3 di X6871, STG dan ABI resmi AOSP.

### Build 7.3.11 dengan node HBM panel

**Jangan dipasang.** Paket 7.4 dengan patch yang sama [bootloop di dua X6871](subsystems/display.md#disp-014).
Versi barunya ada di [build 15.51](#build-7311-dengan-perbaikan-iris5-mali-dan-jeda-cpu).

Paket 31 Desember 2026 pukul 08.35 WIB memakai common `9a78c7cef555`,
device `396ddbd0e8e1` dan vendor `3e532cfb8ee7`. Satu-satunya perubahan
dari paket 20.45 adalah [node HBM untuk sidik jari di ROM AOSP](subsystems/display.md#disp-014).

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261231-0835-ksu.img` | `97721401686a50ceee30ab9a3bfe7eb9604ee4b1441f8d82b6ea047cb3aef85b` | `6a5a7864986bcd3b507d618e01f479ea` |
| `boot-x6871-rama982-7.3.11-20261231-0835.img` | `87a1f782b1dcc3a0ddcd633440ffec25819716f3184b5a9d2d850a0a8540d833` | `3f56eb7ba13dbc17644aeeff4ced47d8` |

- ABI lokal **8/8**, struktur privat, KCFI, scheduler dan Task Turbo
  lulus. Daftar izin tidak berubah.
- Uji host display lulus, termasuk permintaan HBM yang bertahan antarframe,
  layar mati dan CRTC lain.
- QEMU ARM64 8.2.2 lulus boot, stres dan uji modul masing-masing 1/1
  (439 modul dimuat, 59 gagal sesuai rencana). QEMU tidak punya panel ini.
- **NOT RUN** untuk boot, HBM dan sidik jari di X6871, STG dan ABI resmi
  AOSP.

### Build 7.3.11 dengan pemeriksaan ulang antrean UX

Paket 30 Desember 2026 pukul 20.45 WIB memakai common `9a78c7cef555`,
device `3e84accf50b3` dan vendor `3e532cfb8ee7`. Perubahan dari paket
15.28 adalah [pemeriksaan ulang antrean](validation/history/drivers.md#tugas-yang-menjadi-ux-tanpa-enqueue) saat tugas menjadi UX lewat
Binder, sakelar atau scene. Penyesuaian `rwsem_waiter` di device hanya
berlaku untuk Linux 7.4.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261230-2045-ksu.img` | `8f5e867a7a1a58fd3fe5280533e09619f7db1ce02971500c4443a713e1c047a1` | `095f76715384c5ae480e8782fda57606` |
| `boot-x6871-rama982-7.3.11-20261230-2045.img` | `566cf8adc69ab38111b56e7a4adf3b55755748eb5417c72210db53d9b93a357d` | `c8eb40e117f7b77028a529d47a8b8c50` |

- ABI lokal **8/8**, struktur privat, scheduler dan Task Turbo lulus.
  KCFI cocok untuk 91 pasangan, dua nama tanpa pasangan. Daftar izin
  tidak berubah.
- QEMU ARM64 8.2.2 lulus boot, stres dan uji modul masing-masing 1/1
  (439 modul dimuat, 59 gagal sesuai rencana). Uji ini tidak menjalankan
  jalur pemindahan UX.
- **NOT RUN** untuk boot dan fungsi di X6871, STG dan ABI resmi AOSP.

### Build 7.3.11 dengan pemeriksaan ulang tag UX

Paket 30 Desember 2026 pukul 15.28 WIB memakai common `9a78c7cef555`,
device `d86e3cf62f11` dan vendor `3e532cfb8ee7`. Satu-satunya perubahan
dari paket 22.22 adalah [pemeriksaan ulang tugas yang sudah mengantre](validation/history/drivers.md#tag-ux-pada-tugas-yang-sudah-mengantre)
setelah HAL mengubah tag UX. **Gunakan paket 20.45 WIB sebagai gantinya.**
Paket ini masih [melewatkan penerima Binder dan perubahan sakelar](validation/history/drivers.md#tugas-yang-menjadi-ux-tanpa-enqueue).

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261230-1528-ksu.img` | `11a92488e36de0b914494754ac6b7c5d9be6a36e4ed3afbbbd8b9fcb304f3d5f` | `1535790d4e5a7b97e15d849992b2b4f3` |
| `boot-x6871-rama982-7.3.11-20261230-1528.img` | `2dcabecf4be89c583319798c941808f8c77442a0c834ca65922c93376900a976` | `c303fdb282854fd546fa5bd108935f92` |

- ABI lokal **8/8**, struktur privat dan pemeriksaan scheduler lulus.
  KCFI cocok untuk 91 pasangan, dua nama tanpa pasangan.
- `trans_sched.ko` kini juga mengimpor `_task_rq_lock`, yang sudah dipakai
  `mtk_game.ko`. Daftar izin tidak berubah.
- QEMU ARM64 8.2.2 lulus boot, stres dan uji modul masing-masing 1/1
  (439 modul dimuat, 59 gagal sesuai rencana). Uji ini tidak menjalankan
  jalur pemindahan UX.
- **NOT RUN** untuk boot dan fungsi di X6871, STG dan ABI resmi AOSP.

### Build 7.3.11 dengan pengurangan kunci UX

Paket 29 Desember 2026 pukul 22.22 WIB memakai common `9a78c7cef555`,
device `2951e3be3364` dan vendor `3e532cfb8ee7`. Satu-satunya perubahan
dari paket 21.40 adalah [pengurangan kunci sia-sia](validation/history/drivers.md#pengurangan-kunci-sia-sia)
pada pemindahan UX. **Gunakan paket 20.45 WIB sebagai gantinya.** Paket
ini dapat [melewatkan tugas yang diberi tag saat mengantre](validation/history/drivers.md#tag-ux-pada-tugas-yang-sudah-mengantre).

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261229-2222-ksu.img` | `e9a5dd0e81942b83d7114e3adc5a51f10999a3f569a18a7e7d5dba68f8fa6ad0` | `b8bab0c4fd6cdefb6b401bfe54cc58a6` |
| `boot-x6871-rama982-7.3.11-20261229-2222.img` | `a1b55482fc17db9175dde721841a23bc4228de3f0aa9e0da4bf10ee8274b3f6e` | `94b361243411cdad95cb458ac118326d` |

- ABI lokal **8/8** dan struktur privat lulus. KCFI cocok untuk 91
  pasangan, dua nama tanpa pasangan.
- QEMU ARM64 8.2.2 lulus boot, stres dan uji modul masing-masing 1/1
  (439 modul dimuat, 59 gagal sesuai rencana). Uji ini tidak menjalankan
  jalur pemindahan UX.
- **NOT RUN** untuk boot dan fungsi di X6871, STG dan ABI resmi AOSP.

### Build 7.3.11 dengan pemindahan UX

Paket 29 Desember 2026 pukul 21.40 WIB memakai common `9a78c7cef555`,
device `84492894fb76` dan vendor `3e532cfb8ee7`. Paket ini membawa
[pemindahan tugas UX](subsystems/scheduler.md#sched-005)
beserta [perbaikan sakelarnya](validation/history/drivers.md#sakelar-pemindahan-ux).

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261229-2140-ksu.img` | `99efdc28a932b8cdfa0d9b016fc1614f0af1d843bf9767e458c4091ed5239e38` | `fbaff6e714c919f0be39a27875b74d84` |
| `boot-x6871-rama982-7.3.11-20261229-2140.img` | `a5fa71b2497144db413134587f532051a412529175d4a67996d14b3c9820ad47` | `def322edf74c516133abb9811b9dc39a` |

- ABI lokal **8/8** dan struktur privat lulus. Impor modul dan CRC tidak
  berbeda. KCFI cocok untuk 91 pasangan, dua nama tanpa pasangan.
- QEMU ARM64 8.2.2 lulus boot, stres dan uji modul masing-masing 1/1
  (439 modul dimuat, 59 gagal sesuai rencana). Hanya ada
  [dua peringatan yang sudah dikenal](validation/qemu.md) di awal boot.
  Uji ini tidak menjalankan jalur pemindahan UX.
- **NOT RUN** untuk boot dan fungsi di X6871, STG dan ABI resmi AOSP.

### Percobaan 7.3.11 dengan pemeriksaan antrean UX yang lebih singkat

Build 29 Desember 2026 pukul 17.04 WIB memakai common `9a78c7cef555`,
vendor `3e532cfb8ee7` dan device `0be43fb3420f`. Untuk mengulang, gunakan [pin uji](build/README.md#uji-commit-tanpa-mengubah-pin)
berikut dari `ws`:

```bash
"$profil/build.sh" --pin device=0be43fb3420fabebf31363c69babc5d6392f9d76
```

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261229-1704.img` | `5f65730ba1e1be4593a84d2115e8fb9824ba8247c6d679536edc1f43933aabc6` | `d3ade94fd7167eaaa8969909f8503f0a` |
| `boot-x6871-rama982-7.3.11-20261229-1704-ksu.img` | `0c553ed337afd2b09c0200382264e200d0842bd860de0710abb5cfc657e23b37` | `5df6d1a5bfc17380d80aa031483630ee` |

- Device `3c9d54da4a31` mengurangi pembacaan prioritas. Device
  `0be43fb3420f` menghapus prioritas warisan sebelum melepas hook Binder.
  Lihat [uji host dan VM x86_64](validation/history/drivers.md#pengurangan-pembacaan-prioritas-dan-pelepasan-modul).
- ABI lokal **8/8**, struktur privat dan pemeriksaan scheduler lulus.
  Verifikasi 504 modul tidak menemukan simbol hilang atau CRC berbeda.
  KCFI cocok untuk 91 pasangan pada paket akhir, dua nama tanpa pasangan.
- QEMU ARM64 10.0.13 lulus boot, stres, scheduler 16/16, kselftest rseq
  6/6 dan uji modul. Ada 439 modul dimuat dan 59 gagal sesuai rencana,
  termasuk `scheduler.ko` dan `trans_sched.ko`. Uji ARM64 tidak menjalankan
  jalur pemindahan UX.
- **Belum diuji** di X6871 untuk kedua varian. Dampak pada frame, daya
  dan suhu belum diketahui. STG dan ABI resmi AOSP belum dijalankan.

### Percobaan 7.3.11 dengan pemindahan tugas UX

Paket 29 Desember 2026 pukul 11.32 WIB memakai common `9a78c7cef555`,
device `5251954bd8e8` dan vendor `3e532cfb8ee7`. **ABI lokal 8/8** lulus.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261229-1132-ksu.img` | `52eaaf9e4feafe31c4edfb532d147269c74179ed3682ae902c6d162025543f02` | `7bdf863642693f414e151b847882762f` |
| `boot-x6871-rama982-7.3.11-20261229-1132.img` | `890b0dada59df69d22048d992c6664296b7e0a45a35fce0be18d0f06a281b7f4` | `f873319bb05578b6299fe97809164d6b` |

- Satu-satunya perubahan dari paket 15.48 adalah
  [SCHED-005](subsystems/scheduler.md#sched-005).
- Lihat [hasil uji](validation/history/drivers.md#transsion-ux-pemindahan-tugas).
- **NOT RUN** untuk boot dan fungsi di X6871, STG dan ABI resmi AOSP.

### Build 7.3.11 dengan penyelarasan governor

Paket 28 Desember 2026 pukul 15.48 WIB memakai common `9a78c7cef555`,
device `422a50a34b2f` dan vendor `3e532cfb8ee7`. **ABI lokal 8/8** dan
pemeriksaan struktur privat lulus. KCFI cocok pada 93 pasangan modul.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261228-1548-ksu.img` | `95ed3af0e38aa54255b611925d7f4e447fb5d819ba2b11c75bb1e31f590f59f8` | `3ad0991f80ac7732e3edce4e4bffe4e0` |
| `boot-x6871-rama982-7.3.11-20261228-1548.img` | `1c2de0f83ea0a946ab8f2284dee869dff9d7af893a2a5f4df604c39fce842864` | `0bac27e80f6b4d4c8c328061b7ad47d1` |

- Satu-satunya perubahan dari paket 09.53 adalah tiga perbaikan
  `sugov_ext` dan wakeup sinkron ([SCHED-004](subsystems/scheduler.md#sched-004)).
- QEMU ARM64 8.2.2: stres 1/1 (15,37 detik) dan muat modul 1/1 dengan
  439 modul dimuat dan 59 gagal sesuai rencana. QEMU tidak menjalankan
  governor `sugov_ext` pada CPUFreq MTK.
- **NOT RUN** untuk boot dan fungsi di X6871, STG dan ABI resmi AOSP.

### Build 7.3.11 dengan perbaikan buffer kamera

Paket 28 Desember 2026 pukul 09.53 WIB memakai common `9a78c7cef555`,
device `b8b4fa8220d7` dan vendor `3e532cfb8ee7`. **ABI lokal 8/8** lulus.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261228-0953-ksu.img` | `205662e3a79c3019620b14e755280023bb8a183b4c3df4281aea235301124e6d` | `abef3bf29f4b1f9b9bef95b3e0b85543` |
| `boot-x6871-rama982-7.3.11-20261228-0953.img` | `65b54eb8817917d24bf0bb81fb4046fa442d23baedee12f962eb415183dcd330` | `0a4a64fa1b76d0abfd3bebdfe2d9a753` |

- Satu-satunya perubahan dari paket 09.05 adalah pelepasan buffer
  `mtk_ccd` ([CAM-008](subsystems/camera.md#cam-008)).
- QEMU ARM64 8.2.2: stres 3/3 (14,70–14,81 detik) dan stres KASAN HW Tags
  sinkron 1/1 (24,59 detik). QEMU tidak menjalankan driver kamera.
- **Image KernelSU berhasil boot di X6871** dengan Android 17. SHA-256
  partisi `boot_a` cocok dengan tabel. Tidak ada panic, Oops atau
  kegagalan CFI pada dmesg boot yang diperiksa.
- Foto belakang dan depan, pindah kamera serta video 1080p 30 fps selama
  11 detik berhasil. Berkasnya terbaca normal. Pelepasan buffer seimbang
  dan DMA-BUF kembali turun ([CAM-008](subsystems/camera.md#cam-008)).
- Pindah kamera saat merekam berhasil, dengan jeda gambar 1,1 detik saat
  berpindah. Kamera belakang merekam 30 fps dan kamera depan 60 fps.
- Mode 40, 60, 120 dan 144 Hz berjalan sesuai laju
  ([DISP-012](subsystems/display.md#disp-012)). Lima siklus layar dengan
  tombol daya lulus.
- Sensor gerak, magnet dan cahaya memberi data. Interrupt audio bertambah
  saat video diputar, tetapi suaranya tidak diperiksa.
- **NOT RUN** untuk image tanpa KernelSU, telepon, headset, pengisian daya,
  sidik jari, suspend saat jaringan diam, STG dan ABI resmi AOSP.

### Build 7.3.11 dengan perbaikan tidur dalam

Paket 28 Desember 2026 pukul 09.05 WIB memakai common `9a78c7cef555`,
device `b8b4fa8220d7` dan vendor `b8ae83074f0f`. **ABI lokal 8/8** dan
pemeriksaan struktur privat lulus. KCFI cocok pada 93 pasangan modul.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261228-0905-ksu.img` | `443a53f7c6bb72fb54a0e9f0a63ea5557ecabbd288dcc2057d459aa16cd2d871` | `9a885a8cf26784eeeea761da98cac248` |
| `boot-x6871-rama982-7.3.11-20261228-0905.img` | `bb9acdd89cc6aaf2f367ae6448b972cff6dd3dea8a6cde2debb36291568538c1` | `b80beede789a9e9dd43b7173c68b1600` |

- Domain daya MTK yang menganggur kini dapat mati ([PM-002](validation/regression.md#pm-002)).
  Perbaikan yang sama membuat SoC mencapai tidur dalam di [Linux 7.4](../mainline/README.md#suspend).
- Pin ini juga membawa 14 commit device dan 5 commit vendor untuk
  mendukung Linux 7.4. Sebagian mengubah UFS, MMC, UART, display, scheduler
  dan Mali di 7.3. Modul yang sama sudah boot di HP dengan kernel 7.4.
- QEMU ARM64 8.2.2: stres 3/3 (14,90–18,03 detik) dan stres KASAN HW Tags
  sinkron 1/1 (27,21 detik), tanpa peringatan baru. Status PSI 5/5
  konsisten dan domain menganggur mati.
- **Boot di X6871 berhasil** menurut laporan pengguna. Rilis di log cocok,
  `7.3.11-android-g9a78c7cef555-x6871-rama982-4k`. Dmesg detik 6,76–73,20
  tidak memuat panic, oops, `BUG` atau kegagalan CFI. Logcat 57 detik tidak
  memuat crash aplikasi atau ANR.
- Satu `Call trace` pada detik 18,37 berasal dari dump diagnostik conninfra
  saat menunggu Bluetooth menyala, bukan crash.
- **Suspend berjalan, tidur dalam belum terbukti di 7.3.** Wi-Fi dan data
  modem aktif selama uji. Rinciannya ada di [PM-002](validation/regression.md#pm-002).
- **NOT RUN** untuk suspend saat jaringan diam, uji fungsi di kernel 7.3,
  STG dan ABI resmi AOSP.

### Build 7.3.11 dan uji stres ARM64

Build inkremental 27 Desember 2026 pukul 14.31 UTC (21.31 WIB) memakai
manifest `1723a41b8f44`, common `9a78c7cef555`, device `4c00478a9fd8`
dan vendor `7b6e009315b9`. Build dan audit selesai dalam 336 detik.
**ABI lokal 8/8** dan pemeriksaan struktur privat lulus. KCFI cocok
pada 93 pasangan modul dan 91 pasangan image. Tujuh nama di modul
dan dua di image tidak memiliki pasangan.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261227-2131-ksu.img` | `0cdf71d7fe9c1d84bb999ad1da12ab841081a93d4020a3d1ff8917a18fa1dca3` | `1ea0d4c262f4b448c09bd591ffdb8f21` |
| `boot-x6871-rama982-7.3.11-20261227-2131.img` | `859dcf2fb72b5c1c3919f88fb072f18f129bd34af65b12c4829dde7c1b393df7` | `b442df568a12c7819e5d294b623138a8` |

[QEMU ARM64](validation/qemu.md) 10.0.13 menjalankan `Image`
`55051e2c1137841dccaef7570a60406f4126224594a6e6eef730dc9d086e20c8`,
rilis `7.3.11-android-g9a78c7cef555-x6871-rama982-4k` dan Build ID
`0dd7c33b09619435e747dc6980feba84baec3ae2`. Stres lulus 1/1 (9,17 detik)
dan stres dengan KASAN HW Tags sinkron lulus 1/1 (22,37 detik).
Keduanya mencatat 8.192 halaman keluar ke ZRAM, Binder dan tmpfs
lulus, serta KUnit `input_core` 4/4. Dua peringatan interconnect dan
pesan X.509 sama dengan [acuan pukul 21.15 WIB](validation/history/builds.md#build-7311-dan-uji-qemu-arm64).

**Uji ulang dengan skrip `9f247c9e0809`** pada `Image` yang sama lulus
3/3 dalam mode stres (11,67–11,85 detik) dan 2/2 dengan KASAN HW Tags
sinkron (31,53–48,02 detik). Tidak ada peringatan baru. Setiap putaran
mencatat hasil berikut.

- Rust Binder mengirim 16 transaksi sinkron dan 16 transaksi satu arah.
  Klien menerima `BR_DEAD_REPLY` ketika server berhenti sebelum membalas.
- Dengan MGLRU aktif, cgroup berbatas 16 MiB mencatat `pgscan` 3.143
  dan 12.869.632 byte swap. Data tetap utuh. Hanya anak `vm-oom` dalam
  cgroup 8 MiB tanpa swap yang dihentikan oleh OOM killer.
- ZRAM dan zsmalloc berhasil dimuat dan dilepas dua kali. Kernel menolak
  pelepasan penyedia saat masih dipakai. Pemulihan setelah `ENOMEM` dan
  `EIO` lulus, termasuk pemeriksaan isi halaman sebelum dan sesudah
  penulisan ulang. KUnit `input_core` lulus 4/4.

Dari 504 modul hanya `soc_temp_lvts.ko` dan `mtk_low_battery_throttling.ko`
yang berbeda dari acuan. Di host, GCC dan Clang mendeteksi pemilihan
sensor dan urutan pematian yang salah pada revisi lama. Keduanya lulus
pada revisi ini dan 25 sensor cocok dengan stock 165SP09.

**NOT RUN** untuk STG, ABI resmi AOSP, GitHub Actions, boot dan fungsi
kedua varian di X6871. VM memakai init uji tanpa menjalankan Android,
pemicu Single Boot atau KernelSU.

### Build 7.3.11 dengan perbaikan sensor APU2 dan pematian baterai

Build 27 Desember 2026 pukul 21.19 WIB memakai common `9a78c7cef555`,
device `4c00478a9fd8` dan vendor `7b6e009315b9`. **ABI lokal lulus 8/8**,
begitu pula pemeriksaan struktur privat. KCFI cocok pada 93 pasangan
modul dan 91 pasangan image. Sejak
[build sebelumnya](validation/history/builds.md#build-7311-dengan-tag-ux-pada-binder-sinkron)
sumber hanya berubah pada `soc_temp_lvts` ([THERM-002](subsystems/thermal.md#therm-002))
dan `mtk_low_battery_throttling` ([CHG-006](subsystems/charging.md#chg-006)).

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `230694c476067c1f28817c6ea37b7cf1f5b03086fcea31d2c4312e8cf635b345` | `ce14eff468e79c0f81c57a2ead873f29` |
| Biasa | `d95f791143c5ccdcf124bae42c190f9c66b7a2d573ef9dc785fc884843727b33` | `bac5a3aa3090f858294587ba0d501f05` |

[Uji host](validation/history/drivers.md#frame-daya-dan-regresi-sp09)
lulus. **Belum diuji (NOT RUN)** untuk boot, fungsi di perangkat dan ABI
resmi AOSP.

### Build 7.3.11 dan boot KernelSU di Android 17

Build bersih 27 Desember 2026 pukul 18.12 WIB memakai manifest
`bc3008a33bf8`, common `9a78c7cef555`, device `e39b00373a3c` dan vendor
`7b6e009315b9`. Build dan audit memerlukan 2.195 detik. Kedua varian
lulus ABI lokal 8/8 dan pemeriksaan struktur privat. KCFI tidak menemukan
selisih pada 91 pasangan modul dan 89 pasangan image. Tujuh nama di
modul dan dua di image tidak memiliki pasangan.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `0285472f1b94aaf522bb9f6f61064a9ca7b688245d90d9d752d4ee558d476335` | `2ebacc2fe42742a0ea1b814ea6ac99f1` |
| Biasa | `06ff2038ae192d6b27c6c2e737fe5c6d825f6a6c321d1242e2b4afdf6777d801` | `634994a147078acc0948c8f67282e7cb` |

Pengguna melaporkan boot KernelSU. Versi kernel dan Build ID modul
`bt_drv_6895` serta `conninfra` yang aktif cocok dengan paket. Hash image
di perangkat belum dibaca. Sistem melaporkan Android 17. Sebelum properti
ditimpa, log menunjukkan `155SP20` dan revisi vendor `301550100`.
Hasil ini hanya untuk [diagnosis pada seri 155](firmware/165SP09/README.md#uji-boot-pada-firmware-155).

```text
[   24.281742] KernelSU: Crowning manager: uid=10352
[   35.352082] init: processing action (sys.boot_completed=1) from (/system/etc/init/hw/init.rc:1386)
[   35.525125] KernelSU: on_boot_completed!
```

- Dmesg mencakup detik 7,78–105,45 tanpa panic, oops atau kegagalan CFI.
  PID `system_server` tetap sampai akhir logcat.
- Ada 362 penolakan atas 146 nama modul karena ukuran `struct module`
  berbeda. Init masih mencoba memuat [modul bawaan 6.12](firmware/165SP09/MODULES.md)
  dari vendor. Misalnya, salinan `bt_drv_6895.ko` di vendor ditolak,
  tetapi driver 7.3 aktif. Setelah jejak tunggu Bluetooth pada detik
  18,34, kalibrasi Bluetooth dan Wi-Fi berhasil.
- ZRAM aktif dengan swap 7.613.688 KiB. Penyiapan penyimpanan tambahan
  MemFusion gagal dan layanan `memfusion` keluar dengan status 1.
- Dalam 28 sampel, `healthd` melaporkan `fc=5000000` (5.000 mAh).
  Aplikasi menampilkan 1.000 mAh. Penyebab selisih belum diketahui.

**Belum diuji (NOT RUN)** untuk paket ini meliputi boot varian biasa,
firmware lengkap 165SP09, uji fungsi menyeluruh dan ABI resmi AOSP.

### Build 7.3.11 dengan pemeriksaan paket

Build bersih 27 Desember 2026 pukul 16.51 WIB memakai manifest
`0a76af8fab89` dan pin yang sama dengan [build pukul 14.53 WIB](#build-7311-setelah-penataan-skrip).
Kedua varian berukuran 64 MiB. Build dan audit memerlukan 2.812 detik
pada 4 vCPU. **ABI lokal lulus 8/8.** ABI resmi AOSP, diagnostik STG,
boot dan uji fungsi kedua varian belum dijalankan (NOT RUN).

- Pemeriksaan 504 modul dan 22.998 simbol tidak menemukan simbol yang
  hilang atau CRC yang berbeda. Ketiga pemeriksaan struktur privat dan
  header lulus. KernelSU cocok pada 861 layout bersama.
- KCFI tidak menemukan selisih pada 91 pasangan modul dan 89 pasangan
  image. Pada image, dua entri `charger` tidak memiliki pasangan.
  Pemindai tidak dapat memasangkan probe di `trans_sched.ko` dan
  `ufs-mediatek-mod.ko`.
- Pada salinan paket, pemeriksaan awal menolak `SHA256SUMS` yang hanya
  memuat baris pertama dan menerima kembali daftar lengkap. Uji regresi
  memastikan laporan audit sebelumnya tetap tersimpan saat daftar ditolak.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `aac7a5d5098699c54c7d11b4be0a8bc024700c6ebc11e000983b10935178ef66` | `7f19b8a7c5faedabb5d5bb759a65c0e9` |
| Biasa | `a4d0966e9b8575f2437bfc24a2b8948c19d77376e38aaafa0fb7d657aa0ef096` | `ef3aa98e44a618991daafb7a158f8fb7` |

### Build 7.3.11 setelah penataan skrip

Paket uji 27 Desember 2026 pukul 14.53 WIB dibangun dari nol dengan
[build.sh](build/README.md#tahap-build) yang baru. Pin dan toolchain sama
dengan [paket pukul 13.20 WIB](#build-7311-dengan-nama-rilis--android).
**Boot dan uji fungsi kedua varian belum dijalankan (NOT RUN).** ABI resmi
AOSP juga **NOT RUN**.

| Pemeriksaan | Hasil |
|---|---|
| ABI lokal | 8/8, tanpa selisih CRC |
| KCFI | 91 pasangan modul dan 89 pasangan image, tanpa selisih |
| Konfigurasi, ekspor, CRC dan urutan muat | Sama dengan build inkremental sebelum penataan |
| Isi 504 modul di luar tanda tangan | Identik per byte. Kunci sementara dibuat ulang pada build dari nol. |
| Uji host | 20 skrip lulus. Kebijakan `mtk_sbe.ko` dan `trans_sched.ko` cocok dengan stock 165SP09. |
| Waktu | 1.558 detik: kernel 693, modul 671, image 119, audit 35 |

Build ulang dari sumber yang sama kini menghasilkan `boot.img` dan
`boot-ksu.img` yang identik per byte selama kunci di `lab` tidak berganti.
Sebelumnya waktu berkas di initramfs dan ID build `kernelsu.ko` selalu berubah.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `427ce194599a7ea771579cdd1f5209550aaef6498eb33c616d3884ace3d00232` | `1786f97da48899bb2f6e241885fe01a9` |
| Biasa | `9e1f9005b235827ad152dcd98e413cac6c4fff37c7e294aaabc5b6e09c9711db` | `e287a3484f50fd2ce1aad8f271473c8f` |

### Build 7.3.11 dengan nama rilis -android

Paket uji 27 Desember 2026 pukul 13.20 WIB memakai pin yang sama dengan
[build Kbuild pertama](#build-7311-dengan-kbuild-tanpa-bazel). Nama rilis dan
timestamp kernelnya berubah, dan [patch VINTF](validation/boot.md#boot-001)
sudah dilepas.

```text
Linux version 7.3.11-android-g9a78c7cef555-x6871-rama982-4k
#1 SMP PREEMPT Sat Dec 26 17:48:39 WIB 2026
```

Kedua varian lulus ABI lokal 8/8. Konfigurasi, ekspor, CRC impor dan urutan
muat sama persis dengan paket pukul 12.54 WIB yang masih memakai nama
`android18-0`.

**Varian KernelSU boot normal di Android 17 pada 27 Desember 2026.**

```text
[   24.256820] KernelSU: Crowning manager: uid=10352
[   35.793781] init: processing action (sys.boot_completed=1) from (/system/etc/init/hw/init.rc:1386)
[   36.219100] KernelSU: on_boot_completed!
```

- Tanpa patch VINTF, `system_server` mulai sekali dan PID-nya tetap sampai
  akhir logcat, sekitar 2 menit. Tidak ada `LOG(FATAL)` dari `libvintf`.
- Dmesg yang tersimpan mulai dari detik ke-18,8. Bagian itu tidak memuat
  panic, oops atau kegagalan CFI. Log tahap pemuatan modul sudah tertimpa.
- PE5 aktif saat baterai 7%. Arus masuk dibatasi 1.200 mA oleh batas daya
  sistem. Batas dari adaptor 1.600 mA, yaitu 80% dari tawaran PPS yang
  dihitung sekitar 2 A. Suhu baterai 43–44 °C.
- Belum diuji (**NOT RUN**): Android 16, varian biasa, suspend, kamera,
  pengisian sampai penuh, pemakaian lama dan ABI resmi AOSP.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `702ac15e89a7a4e6e6969cb68c71ae912f4d5c49705530e41eefbce66d9a4e8b` | `6ecb5922e8f1a5d3157463a541b237bf` |
| Biasa | `487e75ce24a2b394edee1a9614eda3ad6c6d8e60cf93f0ff1787cc364c93886d` | `0def9ad4b37a57ca2f9f1f031e4a8e4b` |

Paket pukul 12.54 WIB dipakai sebagai pembanding dan juga belum diuji boot.
SHA-256 varian KernelSU `096b145117a10408ef3e3ae7e22d4ae8236f5cc8ed65698acf20aaa160b871a3`
dan varian biasa `66e22b5abad6ea1f83adc49754876db125f96226e66d9fca2ba7a5b58702344a`.

**Build inkremental.** Nama rilis diganti lalu dikembalikan pada output yang
sama untuk menguji [aturan build ulang](build/README.md#iterasi-berikutnya).
Semua modul, `Image` dan `vmlinux` sebelum relink identik per byte dengan
build penuh. Image akhir hanya berbeda pada waktu berkas di initramfs.

| Tahap | Build penuh | Ganti nama rilis |
|---|---:|---:|
| Kernel | 696 detik | 62 detik |
| Modul | 676 detik | 134 detik |
| Total | 1.578 detik | 342 detik |

### Build 7.3.11 dengan Kbuild tanpa Bazel

Paket uji 27 Desember 2026 pukul 12.08 WIB memakai device `e39b00373a3c`,
common `9a78c7cef555` dan vendor `7b6e009315b9`. Ini paket pertama dari
[alur Kbuild](build/README.md) dengan LLVM 23.1.8 dan Rust 1.100.1. Kedua
varian lulus ABI lokal 8/8 dan pemeriksaan struktur privat. KCFI memeriksa
91 pasangan modul dan 89 pasangan image tanpa selisih.
**ABI resmi AOSP, boot dan uji fungsi pada perangkat belum dijalankan
(NOT RUN).**

Dibandingkan dengan [image yang sudah boot](#boot-kernelsu-dengan-llvm-23),
konfigurasi, ekspor dan CRC kernel sama. Daftar 418 modul dan urutan muatnya
juga sama. Sepuluh commit modul menghapus variabel yang tidak dibaca dan
kode mati. Satu-satunya perubahan ekspor adalah `cm_mgr_set_pdev`, yang
dihapus bersama pemanggilnya di `mtk_cm_mgr_mt6895.ko`.

Kompilasi modul masih memuat 4.406 peringatan `missing-prototypes` dan
92 peringatan format dari kode vendor lama. Jumlah peringatan format sama
dengan build sebelumnya. Uji host scheduler, Task Turbo, Rust Binder dan
NoMount lulus.

| Build di 4 vCPU, RAM 14 GiB | Waktu |
|---|---:|
| Dari nol | sekitar 30 menit |
| Semua modul device dan vendor dikompilasi ulang, kernel tetap | 718 detik |
| Tanpa perubahan | 155 detik |

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `69f1ddb65bc4f4eccc8930f5cf431cc1f72d661e4d747267b18f786c5e0afaef` | `1fab27dad5e8b139ed06277a79c44a98` |
| Biasa | `7e51ca3cb56c5b23f8a17b522992625f0f219a1d93b1446565c3aa96c6f56542` | `12d99fed620d7680f5e4a77b7ddd9691` |

### Boot KernelSU dengan LLVM 23

**Image KernelSU 27 Desember 2026 pukul 10.46 WIB boot normal di perangkat.**
Paket ini dibangun dengan Kbuild langsung dan LLVM 23.1.8, memakai device
`111cacb3043f`, common `9a78c7cef555` dan vendor `04a43274ab8d`. Kedua varian
lulus ABI lokal 8/8.

```text
[    5.993119] single_boot_modload: stage1 done: loaded=318 existed=0 failed=0 stashed=17 (24382 KiB, 1995 ms)
[    6.608390] single_boot_modload: stage2 done: loaded=17 existed=0 failed=0 (452 ms)
[   35.131606] init: processing action (sys.boot_completed=1) from (/system/etc/init/hw/init.rc:1386)
```

Dmesg yang tersimpan mulai dari detik ke-5,6 dan tidak memuat panic, oops
atau kegagalan CFI. Logcat tidak memuat crash. KernelSU aktif dan zram
terpasang.

- Properti di log menyebut `16.3.0.155SP20` dan `17.0.0.103`. Firmware
  lengkap 165SP09 **belum terkonfirmasi**.
- Suspend, deep sleep, kamera, pengisian daya dan pemakaian lama belum
  diuji pada image ini. Varian biasa belum diuji boot (**NOT RUN**).

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `c41e1998b3f95573ca02142498e3dc02ec7760d146a27bb18f96cc7910d9995f` | `befeaaac08e022d93c9022c0d5857f0e` |
| Biasa | `b58c0b21a01798002e77b87ca82f8632293777c51dec082a4d5812943057b4d8` | `ff5319860d3d1a4aef1e57849d9d45a9` |

### Build 7.3.11 dengan bandwidth modem

Paket uji 27 Desember 2026 pukul 01.36 WIB memakai device `111cacb3043f`,
common `9a78c7cef555` dan vendor `04a43274ab8d`. Kedua varian lulus
ABI lokal 8/8 dan pemeriksaan struktur privat. KCFI memeriksa 91
pasangan modul dan 89 pasangan image tanpa selisih. Tujuh nama tanpa pasangan
di modul dan dua di image sama dengan build MTU3.
**ABI resmi AOSP, boot dan uji fungsi pada perangkat belum dijalankan
(NOT RUN).** Gunakan paket hanya untuk uji lokal pada firmware lengkap
165SP09.

Sejak [build dengan batas VFP 40 Hz](validation/history/builds.md#build-7311-dengan-batas-vfp-40-hz),
hanya pin device yang berubah. [MD-001](subsystems/connectivity.md#md-001)
memulihkan permintaan bandwidth DRAM modem. Pada boot normal,
`mtk-dvfsrc.ko` dan `mtk-emi.ko` dimuat pada baris 66 dan 68 sebelum
`ccci_dpmaif.ko` di baris 213 daftar batch. Recovery tidak memuat modem ini.

Dibandingkan dengan [build MTU3](validation/history/builds.md#build-7311-dengan-respons-usb-pd-di-mtu3),
keempat daftar muat tetap sama. Dari 504 modul, hanya
`ccci_dpmaif.ko` yang berubah pada bagian kode. Modul layar
`mediatek_drm_v1.ko` berubah pada `.rodata` dan ID build. Pada `mtk-dvfsrc.ko`,
`mtk-dvfsrc-helper.ko` dan `thermal_interface.ko`, hanya bagian
`.note.gnu.build-id` yang berbeda.

Emulasi ARM64 fungsi permintaan bandwidth pada modul paket cocok dengan
stock dalam 648 rangkaian uji. Modul modem dari build MTU3 berbeda pada 160
rangkaian. Pembacaan OPP dan panggilan ICC disimulasikan. Uji host GCC
dan Clang lulus untuk modem, panel, fence, MTU3, TCPC, SBE dan VideoGo.
Pada perangkat, periksa boot, uplink, pelepasan saat idle, resume,
pengisian daya, USB dan pergantian mode layar termasuk 40 Hz.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `823ec4e7b26291bc48462b39d481842c9dae6ed0bc7a89d39c75e780b9a6fc8c` | `582e76babf7d2657771478a652bdc971` |
| Biasa | `1beb86b10891e54e0f575f47695f10d6ea0c1653f3f60c5c4f7bddd8c23ce563` | `65653d18ca30647ce00dadca45270096` |

### Build 7.3.11 dengan klasifikasi scroll SBE

Paket uji 26 Desember 2026 pukul 13.21 WIB memakai device `cef8efa8c38c`,
common `fb8d7fa7873a` dan vendor `85206132fbab`. Kedua varian lulus
ABI lokal 8/8 serta pemeriksaan struktur privat. KCFI memeriksa
91 pasangan modul dan 89 pasangan image tanpa selisih.
**ABI resmi AOSP, boot dan uji fungsi pada perangkat belum dijalankan
(NOT RUN).** Gunakan hasil ekspor hanya untuk uji lokal pada firmware
lengkap 165SP09.

Dari 504 modul, hanya `mtk_sbe.ko` yang berubah sejak
[build USB Audio dan SBE](#build-7311-dengan-usb-audio-dan-sbe).
Uji [klasifikasi SBE](subsystems/scheduler.md#sched-003) menemukan
334 selisih terhadap stock pada kode lama dari 1.276 kasus sintetis
akhir scroll. Hasil port baru dengan GCC dan Clang serta emulasi
instruksi ARM64 modul kemasan cocok pada seluruh kasus. Uji awal
frame juga cocok pada 10.896 kasus per compiler. Uji host USB Audio,
VideoGo, TCPC dan kamera lulus. Dampak pada stutter, suhu dan konsumsi
daya masih perlu diukur pada perangkat.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `c50c44a0e4368cf695e843ea5482bb9cefa06ed27832ddd48d7b1f79b71b0f01` | `2387f59c32c071c6baea9ebda538d653` |
| Biasa | `3dc8d1e6afb14422dd899ec21f5c0431ca4382847cb1e604b88730a98d599172` | `3446f504a64371f877a93c98266bc332` |

### Build 7.3.11 dengan USB Audio dan SBE

Paket uji 26 Desember 2026 pukul 13.02 WIB memakai device `b4dbfe681814`,
common `fb8d7fa7873a` dan vendor `85206132fbab`. Kedua varian lulus
ABI lokal 8/8 dan pemeriksaan struktur privat. KCFI memeriksa 91
pasangan modul dan 89 pasangan image tanpa selisih.
**ABI resmi AOSP serta boot dan uji fungsi pada perangkat belum
dijalankan (NOT RUN).** Gunakan kedua varian hanya untuk uji lokal
pada firmware lengkap 165SP09.

Dibandingkan dengan [build VideoGo](#build-7311-dengan-ambang-videogo),
empat dari 504 modul berubah. Kode berubah di `xhci-mtk-hcd-v2.ko`
dan `mtk_sbe.ko`. Pada `mtk_core_ctl.ko` dan
`mtk_cpu_power_throttling.ko`, hanya bagian `.note.gnu.build-id` yang
berbeda. TCPC dan VideoGo tetap identik.

Uji host [USB Audio](subsystems/audio.md#audio-003) dan
[SBE](subsystems/scheduler.md#sched-003) lulus dengan GCC dan Clang.
Emulasi cabang AArch64 stock cocok dengan keputusan ambang puncak
pada 10.896 kombinasi SBE per compiler. Pemeriksaan terpisah pada
stock mencakup 1.024 kombinasi batas rekam dan 106 kombinasi waktu
serta jenis penyelesaian USB. Pemulihan USB fisik dan perubahan
kelancaran scroll belum terukur.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `e2deaced25688d726f292b60f5a25ca5e8ed5e7fe2683d4209109af2587e2f2f` | `17a6927f502b24665e39831516254bb0` |
| Biasa | `297ace01ef6b744780c8b72abe6915e97de0dcf669a650696ed51e2d774e9ccd` | `606d9000a6612d8c4b4dbdf3242eb639` |

### Build 7.3.11 dengan ambang VideoGo

Paket uji 26 Desember 2026 pukul 11.35 WIB memakai device `8339af0b2a9f`,
common `fb8d7fa7873a` dan vendor `85206132fbab`. Kedua varian lulus
ABI lokal 8/8 dan pemeriksaan struktur privat. KCFI tidak menemukan
selisih pada 91 pasangan modul dan 89 pasangan image.
**ABI resmi AOSP dan uji boot kedua varian belum dijalankan (NOT RUN).**
Gunakan paket ini hanya untuk uji lokal pada firmware lengkap 165SP09.

Dibandingkan dengan [build TCPC](#build-7311-dengan-deteksi-charger-sebelum-attach-pd),
hanya `videogo.ko` yang berubah dari 504 modul. Deklarasi ioctl, event
codec dan simbol impor VideoGo tetap sama. Emulasi cabang AArch64
untuk 1.445 nilai laju menemukan 1.368 perbedaan pada pembaruan laju
di build sebelumnya. Pada paket ini semua keputusan yang diuji cocok
dengan stock saat sesi dibuka, diperbarui dan ditutup setelah pembaruan.

[Uji host VGO-001](validation/regression.md#vgo-001) lulus dengan GCC
dan Clang. Pengaruh pada daya, kelancaran video dan pemakaian Loom
oleh firmware masih perlu diperiksa di perangkat.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `cd942b4aaa6adf2a3642e6ea0f0b2109cbff131602a804ab972c2acfdfe7f238` | `61b1a7ba69375eb512158a8b0f936e4b` |
| Biasa | `2cab7dc8cd5330476cc85a6ac8783aa172386dcfeb5ca610abd56b222e707b55` | `a377f14fa54237dce4b35ed1b6f1c21f` |

### Build 7.3.11 dengan deteksi charger sebelum attach PD

Build pin uji 26 Desember 2026 memakai device `163be6f42004`, common
`fb8d7fa7873a` dan vendor `85206132fbab`. Hasil ABI lokal kedua varian
8/8. Pemeriksaan struktur privat lulus. KCFI memeriksa 91 pasangan modul
dan 89 pasangan image tanpa selisih. Perbandingan `stgdiff` dengan device
`e81e8c015b4f` menunjukkan tipe ABI lokal yang identik.
**ABI resmi AOSP dan uji boot kedua
varian belum dijalankan (NOT RUN).** Gunakan kedua paket hanya untuk
uji lokal pada firmware lengkap 165SP09.

Dibandingkan dengan [build sebelumnya](#build-7311-dengan-uji-415-target-x6871),
delapan dari 504 modul berubah. Tiga modul implementasi adalah
`tcpc_class`, `tc_adapter_class` dan `pca_tfcp_ta`. Lima konsumen TCPC
yang ikut berubah adalah `rt_pd_manager`, `tc_pd_adapter`, `tc_tcpc`,
`tcpc_mt6375` dan `tran_audio_typec`. Gunakan modul dari satu build.

[Uji host](validation/regression.md#uji-host-mt6375-dan-suhu-kamera)
lulus dengan GCC dan Clang. Uji tambahan memakai 55 timer build ini
dan 288 kombinasi masukan dari emulasi cabang SP09. Sebanyak 276
keputusan sama. Dua belas perbedaan berasal dari simulasi penghitung 255
dengan deteksi TFCP belum selesai. Jalur normal 7.3 membatasi tunggu
pada pemeriksaan ke-40. Lihat [CHG-002](subsystems/charging.md#chg-002)
untuk batas dan uji perangkat.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `03276826ca7643841a347a63a6b79684bccde1eb100a53b010ec0abe38eb8dff` | `2fed730043a7a29c11776c6d7f33c06a` |
| Biasa | `d2ce47b4d06bf9f9f479bc4e34256c017d20c1fc1a7ed8088880418d14fc6664` | `74bbd7e172574a1befa9a7e634b8f2ca` |

### Build 7.3.11 dengan uji 415 target X6871

Pada 25 Desember 2026, common `fb8d7fa7873a`, device `e81e8c015b4f` dan
vendor `85206132fbab` lulus audit ABI lokal 8/8 untuk kedua varian.
Pemeriksaan struktur privat dan KCFI lulus tanpa selisih pada 91 pasangan
modul dan 89 pasangan image. ABI resmi AOSP dan uji boot kedua varian belum
dijalankan (**NOT RUN**).

Perubahan sejak [build CWB](validation/history/builds.md#build-7311-dengan-perbaikan-cwb)
hanya menyentuh tes host. Kelima tes allowlist lulus. Varian `user`,
`userdebug` dan `eng` masing-masing memilih 415 target, termasuk
`trans_sched` dan `tran_audio_typec`. SHA-256 setiap modul dari 504 berkas
`.ko` dalam ramdisk sama dengan build pembanding lokal pada device
`91c86abe75a2`. Perbandingan `stgdiff` dengan build tersebut juga
menunjukkan tipe ABI lokal yang identik.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `8cc09bab307f8ce12da044b8507b1a0cddeed2215a2c7ae451484e184ce87c93` | `8a1dd6d81b7f5d79e607493817f5befb` |
| Biasa | `f798ea164d0e8f0c48a07acae31ea449e6cd966cc2ee47fd2fc8f4d7433668f3` | `62765b28be399902d7929ec03fb98afa` |

### Build 7.3.11 dengan console ramoops 512 KiB

Pada 25 Desember 2026, common `0f945c7cc2c8`, device `91c86abe75a2` dan
vendor `01a71ebfb4d3` lulus audit ABI lokal 8/8 untuk kedua varian.
Pemeriksaan struktur privat dan KCFI (modul 91 pasangan, image 89 pasangan,
0 mismatch) juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**). Common ini menambah
[console ramoops 512 KiB](validation/boot.md#log-boot-sebelumnya) di atas
build konektivitas di bawah. Device dan vendor tidak berubah.
[Tinjauan STG](build/audit.md#diagnostik-stg) terhadap build ulang dengan
common `fb8d7fa7873a` menghasilkan dump yang identik.

**Kernel berhasil boot dengan ukuran zona baru.** Varian yang dipasang dan
versi firmware tidak tercatat.

```text
/sys/module/ramoops/parameters/console_size:524288
/sys/module/ramoops/parameters/pmsg_size:262144
/sys/module/ramoops/parameters/mem_size:917504
```

**Isi console setelah reboot belum diperiksa**, jadi log 512 KiB yang
bertahan belum terbukti. Log kernel dan logcat lengkap juga belum ditinjau.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `fedfc67ee38b22a4b07be401b6efd5e4e94b21cf1dd34ed31f16da9525ff8144` | `13d790dac2ade8aed14f7c6f633d86ee` |
| Biasa | `77ab025242d093c06bdb13d6939cfb5098076887be61ba6c3adba4e7fa5d4483` | `12d5d249cce219457c3c37612d576ca3` |

### Build 7.3.11 dengan penyelarasan konektivitas

Pada 25 Desember 2026, common `fb8d7fa7873a`, device `91c86abe75a2` dan
vendor `01a71ebfb4d3` lulus audit ABI lokal 8/8 untuk kedua varian.
Pemeriksaan struktur privat dan KCFI (modul 91 pasangan, image 89 pasangan,
0 mismatch) juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**). Vendor
ini menambah [WLAN-001, WLAN-003 dan BT-001](subsystems/connectivity.md)
di atas
[build CWB](validation/history/builds.md#build-7311-dengan-perbaikan-cwb). Common dan device tidak berubah.

**Varian KernelSU berhasil boot.** Log kernel detik 17 sampai 217 tidak
memuat panic, oops atau call trace, dan logcat tidak memuat crash atau ANR.
Wi-Fi dimatikan dan dinyalakan empat kali tanpa crash, dan pemindaian
memakai dua pita. Awal log kernel terpotong. Versi firmware tidak tercatat.
Varian biasa belum diuji boot.

```text
Scan=Status:NORMAL,DBDC:ENABLE,Time:576
```

**Wi-Fi belum tersambung ke jaringan dalam log ini**, sehingga penerimaan
paket lewat NAPI belum terbukti. Kecepatan, hotspot dan Bluetooth juga
belum diuji.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `e2425fc0cc6b1376fa848f152447650f6dda1fc6c025fced0543ec2e99314659` | `ef4f72f1e04fbaabf8f1282ae6d951f4` |
| Biasa | `85bf41e21eb9171134ccd1c9e06aa9c86fa2ee2e4c21cf32bda033f2cbcf16dd` | `6a843de5bf83a29cbcec512fb0f630f7` |

[Build sebelumnya dengan mode dua pita mati](validation/history/builds.md#build-7311-tanpa-mode-dua-pita)
tidak dipakai lagi.

### Build 7.3.11 dengan patch Linux 7.5

Pada 25 Desember 2026, common `fb8d7fa7873a`, device `65c7e58455df` dan
vendor `85206132fbab` lulus audit ABI lokal 8/8 untuk kedua varian.
Pemeriksaan struktur privat dan KCFI (modul 91 pasangan, image 89 pasangan,
0 mismatch) juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**). Common ini menambah sembilan
patch untuk [memori](UPSTREAM.md#reclaim-dan-tekanan-memori),
[MGLRU](UPSTREAM.md#mglru), [zram](UPSTREAM.md#zram) dan
[sistem berkas](UPSTREAM.md#sistem-berkas) di atas build USB di bawah.

**Varian KernelSU berhasil boot.** Android selesai boot dalam 16,9 detik.
Log kernel 96 detik pertama tidak memuat panic, oops, timeout CMDQ atau
error UFS, dan logcat tidak memuat crash atau ANR. Log dari ponsel hanya
mencatat commit common, bukan paket yang dipasang. Versi firmware tidak
tercatat. Varian biasa belum diuji boot.

```text
Boot is finished (16906 ms)
```

**Fungsi USB dan perilaku saat RAM penuh belum diuji.** Bila ada
regresi, bandingkan dengan build USB di bawah yang tidak memuat patch 7.5.

[Tinjauan STG](build/audit.md#diagnostik-stg) terhadap build 7.3.11 tanpa patch ini tidak
menemukan simbol yang hilang atau perubahan tanda tangan fungsi.

| Temuan STG | Dampak |
|---|---|
| `struct swap_io_ctx` membesar dari 16 ke 32 byte | Hanya dipakai di dalam `common` |
| CRC `shmem_file_setup` dan `shmem_truncate_range` berubah | Dipakai driver Mali. Modul dan boot image wajib berasal dari satu build |

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `d2b2bcec7c6ae7758a9199a8372119b4bb9156427be648ae4f1a3743219958bc` | `cc8c88f3c0cda3009407ddbd3fb8469f` |
| Biasa | `3352cee397f301f05208edc94f53fd984d5275b3662a5c12353b890888d37b12` | `837a651f046f4c81a0fa5717f6b3b094` |

### Build 7.3.11 dan perbaikan USB

Pada 25 Desember 2026, common `e5e1c13eb0d9`, device `65c7e58455df` dan
vendor `85206132fbab` lulus audit ABI lokal 8/8 untuk kedua varian tanpa
peringatan compiler baru. Pemeriksaan struktur privat dan
KCFI (89 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum diuji
(**NOT RUN**).

**Boot dan fungsi USB dengan image ini belum diuji.** Build 7.3.11
sebelumnya memakai common yang sama tanpa
[empat perbaikan USB](LTS-MERGE.md#salinan-driver-usb-dan-ufs) dan
[berhasil boot](LTS-MERGE.md#hasil-uji-7311) pada varian KernelSU.
Pemakaian harian belum diuji. Bila ada regresi, bandingkan dengan
[build 7.3.6 terakhir](#build-fpsgo-terbuka). Pin common lama tersimpan di
`backup/x6871-android18-7.3-pre-7.3.11-c51ab42e2e18`.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `2f792b3cb0989153bf7dee714b44fa757c6775bdaa7d01bca1b6840264a5eae8` | `c162fc6d36722ff8d1c875c3f1d6ca72` |
| Biasa | `85d60b840d3c9cfcdb169a4bcbb812f8688ee57a9e77a7225e080cf69c5e84e1` | `cf77cd688b72117bf09189953180ba83` |

### Build FPSGO terbuka

Ini build 7.3.6 terakhir dan pembanding untuk 7.3.11. Build sebelumnya ada
di [riwayat perbaikan driver](validation/history/builds.md#build-736-dengan-perbaikan-driver).

Pada 24 Desember 2026, device `c2996bf0f0d3` dengan [FPSGO-001](subsystems/fpsgo.md#fpsgo-001)
dan [FPSGO-002](subsystems/fpsgo.md#fpsgo-002) lulus audit ABI lokal 8/8
untuk kedua varian. Pemeriksaan struktur privat dan KCFI (91 pasangan,
0 mismatch) juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**).

**Varian KernelSU berhasil boot dan kedua fitur bekerja di Genshin
Impact.** Lihat [hasil pengukuran](subsystems/fpsgo.md#hasil-uji-perangkat).
Versi firmware tidak dicatat ulang pada uji ini. Dampak pada suhu dan
game lain belum diuji. Varian biasa belum diuji boot.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `e1b1f31da68d2aad6e82cbcbf7dbd54eec5f2316f0d09dd32621f52a0910fa42` | `bcccba9f12297e23e5527e4c7cd9d347` |
| Biasa | `a2819f27a60c36aa4b6afbe2b6053c42e046593d0dd1a274a6d08a9c8062c86d` | `3f7b808e1a1d375c3c7564a694d36f39` |

## Memilih bukti

| Area | Rekaman dan batas | Investigasi |
|---|---|---|
| GPU dan thermal | [SP09.6](validation/history/drivers.md#gpu-thermal-dan-scheduler-sp096) | [GPUEB](subsystems/gpu.md#gpu-001), [PowerHAL](subsystems/gpu.md#gpu-002), [thermal](subsystems/thermal.md#therm-001), [FPSGO](subsystems/fpsgo.md) |
| Pengisian dan suspend | [TCPC](validation/history/drivers.md#tcpc-dan-pengisian-sp093), [tindak lanjut](validation/history/builds.md#tindak-lanjut-sp09-sebelum-integrasi) | [MT6375](subsystems/charging.md#chg-001) |
| Display | [DRM PM](validation/history/drivers.md#penantian-daya-drm-sp094), [fence](validation/history/drivers.md#present-fence-drm-v1), [panel](validation/history/drivers.md#panel-rm69220), [AOD](validation/history/drivers.md#riwayat-aod) | [DRM dan panel](subsystems/display.md) |
| Kamera | [JPEG dan flash](validation/history/drivers.md#jpeg-kamera-dan-flash-sp095), [suhu](validation/history/drivers.md#mt6375-dan-suhu-kamera) | [Sensor dan pemrosesan](subsystems/camera.md) |
| Penjadwalan | [Transsion UX](validation/history/drivers.md#transsion-ux) | [Scheduler](subsystems/scheduler.md), [Binder](subsystems/binder.md) |
| Memori dan VFS | [Fork](#fork-common), [NoMount](#nomount) | [Swap dan SLUB](subsystems/memory.md), [risiko VFS](subsystems/nomount.md#batas-dan-risiko) |
| Boot dan konektivitas | [Metadata](#target-165sp09-dan-paket), [kontrol](validation/history/builds.md#kontrol-sp092), [integrasi parsial](validation/history/builds.md#build-tcpc-dan-trace-mml-sp098), [SP09.7](validation/history/drivers.md#boot-penyimpanan-dan-konektivitas-sp097) | [Daftar muat](firmware/165SP09/MODULES.md#keputusan-integrasi-sp097) |

Baca [cakupan perangkat terdahulu](#status-uji-perangkat-dan-subsistem)
sebelum membandingkan gejala. Setiap rekaman di [riwayat validasi](validation/history/README.md)
berlaku pada pin yang disebut di bagian itu. Keterangan pengujian yang
belum dijalankan mengacu pada saat rekaman dibuat.

## Status uji perangkat dan subsistem

**Belum ada hasil perangkat dengan firmware lengkap 165SP09 yang
terkonfirmasi.** Tabel ini mencatat
bukti terakhir per subsistem dan batasnya untuk uji regresi. Identifikasi
paket lama dengan SHA-256 karena nama berkas dipakai ulang. Lihat
[image D9.6 dan hasil boot](../archive/7.3/SCHED-DVFS-D9.md#image-d96)
serta [P4 dan paket terdahulu](../archive/7.3/BUILD-HISTORY.md#image-rujukan).

| Subsistem | Bukti terakhir | Batas verifikasi |
|---|---|---|
| Scheduler, PELT, Task Turbo, VIP | Boot dan UI D9.6 KernelSU lulus; policy 0/4/7 `sugov_ext`, frekuensi merespons beban, scroll dan app switch tanpa ANR | Perilaku runtime D9.1–D9.4 belum diukur terarah; belum ada pembanding performa |
| Panel dan video | P4 melalui siklus layar, kecerahan, transisi 60↔120 Hz dan rotasi YouTube tanpa timeout CMDQ, underflow OVL atau timeout fence | Kecerahan saat transisi 144 Hz dan pemeriksaan visual setelah layar menyala belum dicatat |
| Kamera | Pergantian mode dengan AI AF bawaan lulus pada D7.2. [Foto malam](subsystems/camera.md#cam-004) dilaporkan aman pada 25 Desember 2026 | Tidak ada log atau berkas foto dari uji foto malam |
| TWRP dan sentuhan | Sentuhan recovery lulus pada 7.3.1, sentuhan Android berfungsi pada 7.3.2 | Perlu uji ulang recovery pada LTS |
| Konektivitas | Wi-Fi tersambung di 7.3.2, data CCMNI tercatat pada D3 | Transfer, panggilan, IMS, Bluetooth dan GPS belum diuji menyeluruh |
| Sensor, audio, pengisian, NFC dan sidik jari | Perangkat terdeteksi pada 7.3.2 | Uji fungsi pada LTS masih terbuka |
| Iris5 | [Layar normal saat aktif](subsystems/display.md#disp-015) pada paket 7.4 | 7.3, MEMC dan HDR belum diuji |
| Mali, haptic, LED, IncFS | [Bukti awal](../archive/7.3/BUILD-HISTORY.md#status-uji-perangkat--subsistem) | Belum ada verifikasi lengkap pada LTS |
| Stabilitas | Boot D9.6 KernelSU dengan uptime sekitar 8 jam; 0 panic, lockup, BUG atau thermal trip | Suspend/resume, deep sleep dan beban berulang masih terbuka |

## Ringkasan fase M0–M8

- **[M0–M6.2 selesai](../archive/7.3/BRINGUP-PLAN.md)** untuk bringup awal, termasuk boot Android 17.
- **M7 terbuka.** Prioritaskan [kontrol 165SP09](firmware/165SP09/MIGRATION.md#sp092--bangun-kontrol-dan-periksa-boot-awal)
  dan tindak lanjut [regresi](TRACKER.md) saat muncul gejala. Pertahankan
  [integrasi D9](../archive/7.3/SCHED-DVFS-D9.md#integrasi-d96) sebagai acuan scheduler.
- **M8 terbuka.** Stabilitas dan [audit seri final](build/README.md#uji-lokal-dengan-satu-build)
  masih diperlukan. Rilis publik mengikuti [syarat rilis](ABI.md#syarat-rilis-publik).

Lihat [indeks arsip 7.3](../README.md#arsip-73-archive73) untuk riwayat teknis.

## Fork common

Lihat [pin ketiga repo](#pin-aktif-dan-bukti-per-varian) dan [bukti kompilasi serta ABI SLUB](validation/history/builds.md#build-slub-sebelum-perubahan-gpueb).

[full.lock](../../profiles/7.3/full.lock) mengunci fork `common`. Sebagian besar commit X6871 di dalamnya [berasal dari upstream
Linux](UPSTREAM.md). Sisanya commit `ANDROID:` dan satu backport `FROMLIST:`
untuk Rust Binder.

Tabel berikut menunjukkan urutan seri di atas tabel swap dan TCP ROCCET.
SIS_UTIL tetap ditunda. Untuk mengisolasi regresi, bandingkan ujung dua
seri berurutan pada firmware dan beban yang sama. Cari commit tiap seri
di fork dengan [hash upstream](UPSTREAM.md) atau subjeknya karena hash
fork berubah setiap rebase. Hasil pengujian lama tetap berlaku untuk pin
asal, yang tersimpan di cabang `backup/x6871-android18-7.3-*`.

| Tambahan | Fokus uji perangkat |
|---|---|
| 7 MGLRU | Reclaim, refault dan tekanan memori |
| 4 swap folio besar | Pemecahan folio saat zram penuh atau kuota swap terbatas |
| 4 EEVDF | Latensi wakeup, frame saat scroll dan konsumsi daya |
| 1 [SLUB](https://github.com/torvalds/linux/commit/1b87ea06a34b213e45e3e0c4effd5043f15046ed), [sudah di LTS](UPSTREAM.md#slub) | Latensi `mmap` dan penggunaan memori slab |
| 2 [Droidspaces](subsystems/droidspaces.md): kABI SYSVIPC dan opsi GKI | Namespace, devtmpfs, NAT dan jaringan container |
| 7 optimasi dan perbaikan linking, 2 perubahan untuk modul | Kallsyms, modpost, metadata dan CRC modul |
| 1 perubahan modpost dari C ke assembly | Pemuatan modul, versi simbol dan metadata Android |
| 1 perubahan finalisasi modul per kelompok | Kelengkapan dan pemuatan modul |
| 63 commit [memori](UPSTREAM.md#memori) dan [blok](UPSTREAM.md#blok), terutama MGLRU-FG | Reclaim, refault dan tekanan memori |
| 9 patch 7.5 untuk [reclaim](UPSTREAM.md#reclaim-dan-tekanan-memori), zram, epoll dan FUSE | Pindah aplikasi saat RAM penuh, proses yang ditutup lmkd dan tekanan memori |
| 1 [console ramoops 512 KiB](validation/boot.md#log-boot-sebelumnya) | Isi `console-ramoops-0` dan `pmsg-ramoops-0` setelah reboot |

Perbarui [pin common dan modul](../../profiles/7.3/MODULES.md)
bersama karena prototipe hook [Rust Binder](subsystems/binder.md)
berubah. Riwayat sebelum pemisahan commit `1837d1f25558` tersedia di cabang
`backup/x6871-android18-7.3-pre-binder-ea657791d7f2` pada fork.

## NoMount

[Build awal `60c3c99a099f`](../archive/7.3/BUILD-RELINK.md#nomount)
memuat `CONFIG_NOMOUNT=y` dan lulus audit lokal 8/8. Pada pin SLUB,
[log boot](validation/history/builds.md#boot-pin-slub) memuat pesan `nomount: boot completed safely.`
Log ini belum membuktikan fungsi aturan di perangkat, pemulihan
setelah reboot atau suspend/resume. Aturan, pengecualian UID dan pelepasan
saat shutdown baru diuji [di VM](subsystems/nomount.md#vfs-001). Lihat [uji fungsi](subsystems/nomount.md#memakai-di-perangkat)
dan [risiko VFS](subsystems/nomount.md#vfs-001).

## Target 165SP09 dan paket

Target firmware dicatat di
[`firmware.env`](../../profiles/7.3/firmware.env). `.buildinfo` kedua varian
Single Boot memuat `device`, `product`, `model`, `firmware_target=165SP09`,
`firmware_build`, `firmware_op`, dan `firmware_incremental`; paket juga
memuat `TARGET-FIRMWARE.txt`. Verifier paket menolak metadata target hilang,
perangkat salah, dan target berbeda.

| Pemeriksaan | Hasil |
|---|---|
| Pemeriksaan paket | Unit test lulus untuk metadata lengkap, kedua varian, field target hilang, perangkat/model salah, target SP20 atau OP lain, catatan distribusi hilang, dan profil tidak konsisten. |
| [Pemeriksaan pra-instalasi](firmware/165SP09/README.md#pemeriksaan-pra-instalasi) | Bukti dump SP09 lolos. Unit test mencakup SP09 cocok, 155 lulus terbatas, versi lain, versi kosong, model salah, kode OP belum diverifikasi, partisi campuran, slot tidak cocok, mode `--device` baca-saja, dan kegagalan adb. Build tidak memanggil pemeriksaan ini. |
| Audit acuan uji host | Tabel, hash, offset dan relokasi SP09 di [audit acuan](firmware/165SP09/SOURCES.md#audit-acuan-uji-host) cocok untuk `check-display.py` dan `display.c`. Harness `tcpc-camera.c` memakai ID dan 56 nilai tabel timer SP09; perbedaan perilaku port dan stock dicatat. |
| Batas | Pemeriksaan perangkat aktual dan boot pada 165SP09 belum dijalankan. Verifikasi paket dan pra-instalasi tidak membuktikan firmware ponsel; pemasangan manual lewat fastboot tidak menjalankan pemeriksaan host. |
