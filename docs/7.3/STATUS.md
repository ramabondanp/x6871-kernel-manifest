<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Status Linux 7.3 LTS

**Belum ada kandidat terverifikasi pada firmware lengkap 165SP09.**
[Alur pengujian](build/README.md#uji-lokal-dengan-satu-build) ·
[Identitas firmware dan slot](firmware/165SP09/README.md#sebelum-memasang) ·
[Riwayat per paket](validation/history/README.md)

## Pin aktif dan bukti per varian

Pin aktif memuat commit X6871 di atas [Linux stable 7.3.11](LTS-MERGE.md)
yang digabung ke [AOSP 7.3.6 LTS](https://android.googlesource.com/kernel/common/+/eeb97cbfb69f326d2a90a3de6db6b4c7a95b3bf7).
Lihat [build pada pin ini](#build-7311-dengan-console-ramoops-512-kib).
Profil `full`, Single Boot 4 KiB, target `165SP09`.

| Pin | Sumber |
|---|---|
| common | `revision` proyek `common` di [local_manifest-7.3.xml](../../experiment/7.3/local_manifest-7.3.xml) |
| device dan vendor | `commit` dan `vendor_commit` di [full.lock](../../experiment/7.3/full.lock) |
| firmware | [firmware.env](../../experiment/7.3/firmware.env) |

Halaman ini tidak menyalin pin aktif. Tiap build di bawah mencatat commit
yang dipakai. Bila berbeda dari pin, build itu belum mewakili pin aktif.

### Build 7.3.11 dengan console ramoops 512 KiB

Pada 25 Desember 2026, common `0f945c7cc2c8`, device `91c86abe75a2` dan
vendor `01a71ebfb4d3` lulus audit ABI lokal 8/8 untuk kedua varian.
Pemeriksaan struktur privat dan KCFI (M3 91 pasangan, M5 89 pasangan,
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
Pemeriksaan struktur privat dan KCFI (M3 91 pasangan, M5 89 pasangan,
0 mismatch) juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**). Vendor
ini menambah [WLAN-001, WLAN-003 dan BT-001](subsystems/connectivity.md)
di atas build CWB di bawah. Common dan device tidak berubah.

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

### Build 7.3.11 dengan perbaikan CWB

Pada 25 Desember 2026, common `fb8d7fa7873a`, device `91c86abe75a2` dan
vendor `85206132fbab` lulus audit ABI lokal 8/8 untuk kedua varian.
Pemeriksaan struktur privat dan KCFI (M3 91 pasangan, M5 89 pasangan,
0 mismatch) juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**). Device
ini menambah [DISP-011](subsystems/display.md#disp-011) di atas build
patch 7.5 di bawah. Common tidak berubah.

**Varian KernelSU berhasil boot.** Android selesai boot dalam 15,5 detik.
Log kernel 63 detik pertama tidak memuat panic, oops, timeout CMDQ atau
simbol modul yang tidak cocok, dan logcat tidak memuat crash atau ANR.
String versi kernel sama dengan build patch 7.5, jadi log tidak membedakan
kedua paket. Versi firmware tidak tercatat. Varian biasa belum diuji boot.

```text
Boot is finished (15466 ms)
```

**Kecerahan otomatis pada 120 dan 144 Hz belum diuji.** Fitur itu sedang
mati saat log diambil.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `1bb80426a47bc915dc66a0c09c424d51b802e829cb129654687f27b10b1b82ce` | `b614c98c5d21c2b42f452478bc899ac1` |
| Biasa | `53e9c8effd9297ff284321c49d7a57975765a45b11aa2af4c5911796629c8b6d` | `ba00bc02330a715b7159e47d57818114` |

### Build 7.3.11 dengan patch Linux 7.5

Pada 25 Desember 2026, common `fb8d7fa7873a`, device `65c7e58455df` dan
vendor `85206132fbab` lulus audit ABI lokal 8/8 untuk kedua varian.
Pemeriksaan struktur privat dan KCFI (M3 91 pasangan, M5 89 pasangan,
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
| Mali, haptic, LED, Iris5, IncFS | [Bukti awal](../archive/7.3/BUILD-HISTORY.md#status-uji-perangkat--subsistem) | Belum ada verifikasi lengkap pada LTS |
| Stabilitas | Boot D9.6 KernelSU dengan uptime sekitar 8 jam; 0 panic, lockup, BUG atau thermal trip | Suspend/resume, deep sleep dan beban berulang masih terbuka |

## Ringkasan fase M0–M8

- **[M0–M6.2 selesai](../archive/7.3/BRINGUP-PLAN.md)** untuk bringup awal, termasuk boot Android 17.
- **M7 terbuka.** Prioritaskan [kontrol 165SP09](firmware/165SP09/MIGRATION.md#sp092--bangun-kontrol-dan-periksa-boot-awal)
  dan tindak lanjut [regresi](TRACKER.md) saat muncul gejala. Pertahankan
  [integrasi D9](../archive/7.3/SCHED-DVFS-D9.md#integrasi-d96) sebagai acuan scheduler.
- **M8 terbuka.** Stabilitas dan [audit seri final](build/README.md#uji-lokal-dengan-satu-build)
  masih diperlukan. Rilis publik mengikuti [syarat promosi](PLAN.md#promosi-setelah-m8).

Lihat [indeks arsip 7.3](../README.md#arsip-73-archive73) untuk riwayat teknis.

## Fork common

Lihat [pin ketiga repo](#pin-aktif-dan-bukti-per-varian) dan [bukti kompilasi serta ABI SLUB](validation/history/builds.md#build-slub-sebelum-perubahan-gpueb).

[Manifest](../../experiment/7.3/local_manifest-7.3.xml) mengunci fork
`common`. Sebagian besar commit X6871 di dalamnya [berasal dari upstream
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

Perbarui [kedua checkout](build/manual.md#seri-patch-dan-pembaruan-pin)
bersama karena prototipe hook [Rust Binder](subsystems/binder.md)
berubah. Riwayat sebelum pemisahan commit `1837d1f25558` tersedia di cabang
`backup/x6871-android18-7.3-pre-binder-ea657791d7f2` pada fork.

## NoMount

[Build awal `60c3c99a099f`](../archive/7.3/BUILD-RELINK.md#nomount)
memuat `CONFIG_NOMOUNT=y` dan lulus audit lokal 8/8. Pada pin SLUB,
[log boot](validation/history/builds.md#boot-pin-slub) memuat pesan `nomount: boot completed safely.`
Log ini belum membuktikan fungsi aturan, pengecualian UID, pemulihan
setelah reboot atau suspend/resume. Lihat [uji fungsi](subsystems/nomount.md#memakai-di-perangkat)
dan [risiko VFS](subsystems/nomount.md#vfs-001).

## Target 165SP09 dan paket

Target firmware dicatat di
[`firmware.env`](../../experiment/7.3/firmware.env). `.buildinfo` kedua varian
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
