<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Status Linux 7.3 LTS

**Belum ada kandidat terverifikasi pada firmware lengkap 165SP09.**
[Alur pengujian](build/README.md#uji-lokal-dengan-satu-build) ·
[Identitas firmware dan slot](firmware/165SP09/README.md#sebelum-memasang) ·
[Riwayat per paket](validation/history/README.md)

## Pin aktif dan bukti per varian

Pin aktif memuat 114 commit X6871 di atas [Linux stable 7.3.11](LTS-MERGE.md)
yang digabung ke [AOSP 7.3.6 LTS](https://android.googlesource.com/kernel/common/+/eeb97cbfb69f326d2a90a3de6db6b4c7a95b3bf7).
Lihat [build pada pin ini](#build-7311-dan-perbaikan-usb).
Cocokkan dengan [XML](../../experiment/7.3/local_manifest-7.3.xml),
[full.lock](../../experiment/7.3/full.lock) dan [firmware.env](../../experiment/7.3/firmware.env).
Profil `full`, Single Boot 4 KiB, target `165SP09`.

| Sumber | Commit |
|---|---|
| common | `e5e1c13eb0d91915588bdf6cee5facd9272062eb` |
| device | `65c7e58455dfc6d5e511dc4d43a202b6f9dee872` |
| vendor | `85206132fbab83bc43ee7cc638a70c467ac4b4f3` |

### Build 7.3.11 dan perbaikan USB

Pada 25 Desember 2026, pin aktif lulus audit ABI lokal 8/8 untuk kedua
varian tanpa peringatan compiler baru. Pemeriksaan struktur privat dan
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

### Build lokal 7.3.6

Perubahan pesan 6B mempertahankan tree setiap commit. Kedua image
di bawah dibuat dari `c692953a6880` sebelum penulisan ulang riwayat.
SHA kernel pada perangkat tetap mengikuti build tersebut.

Pada 24 Desember 2026, build tersebut lulus audit ABI lokal 8/8.
ABI resmi AOSP belum diuji. Worker Single Boot memakai root init saat
mencari daftar, berkas modul dan firmware setelah pemisahan root PID 1.
Varian KernelSU berhasil boot. Tahap pertama memuat 317 modul dan tahap
kedua 17 modul tanpa kegagalan. SurfaceFlinger menginisialisasi firmware
CSF dan memakai Mali-G610 MC6. Varian biasa belum diuji boot.

**Boot ini berlangsung pada firmware 155 menurut laporan pengguna.**
ID build lengkap tidak diketahui. Hasil ini menjadi dasar untuk
[mengizinkan uji boot pada firmware 155](firmware/165SP09/README.md#uji-boot-pada-firmware-155).
Fungsi perangkat di sana dan boot pada target 165SP09 belum diuji.

| Varian | SHA-256 |
|---|---|
| KernelSU | `582fd3e70f3ab9af849f03e9d538478ee8d49a0ca2606935d474a8b9f8a16b51` |
| Biasa | `3fc21dd254da10298330d470369f095755f90c26b51ec2eb4715faa3320e5736` |

### Build penyelarasan display

Pada 24 Desember 2026, device `b04a1f7b6cef` dengan [DISP-010](subsystems/display.md#disp-010)
lulus audit ABI lokal 8/8 untuk kedua varian. Uji host display dan
scheduler juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**).
Pemeriksaan Task Turbo dan scheduler mode `--m2` belum dijalankan.

**Varian KernelSU berhasil boot pada firmware 16.3.0.155SP20.** Tahap
pertama memuat 317 modul dan tahap kedua 17 modul tanpa kegagalan. Log
kernel sampai detik ke-89 mencakup 26 perintah kecerahan, tiga siklus
AOD dan pergantian 60, 120 dan 144 Hz. Tidak ada timeout CMDQ,
underflow OVL atau panic di dalamnya.

```text
single_boot_modload: stage2 done: loaded=17 existed=0 failed=0 (454 ms)
[LCM] panel_set_aod_light_mode level is 76, aod_mapped_level is 62
lcm_setbacklight_cmdq level = 1277, mapped_level = 1036 dimming_status = 100
```

**Komposisi hardware bekerja saat memutar video VP9 720p60 di YouTube.**
Dalam sesi boot yang sama, GPU tidak mengirim satu pun frame selama 4,7
detik pada posisi potret serta 6,4 dan 6,7 detik pada posisi lanskap.
Layer video tetap diperbarui, sekitar 58 fps pada rentang lanskap pertama.

```text
BufferQueueProducer: [FramebufferSurface] queueBuffer: fps=12.49 dur=7207.07 max=6434.48 min=7.09
BufferQueueProducer: [FramebufferSurface] queueBuffer: fps=7.33 dur=7231.48 max=6694.74 min=6.98
```

Pemutaran lanskap hanya sekitar 17 detik tanpa log kernel, sehingga
underflow OVL selama video belum diperiksa. Level kecerahan selain nol
yang terekam pada log kernel hanya 829 sampai 1277. Kecerahan rendah dan
mutu gambar belum diuji. Varian biasa dan boot pada target 165SP09 juga
belum diuji.

| Varian | SHA-256 |
|---|---|
| KernelSU | `8f2f5908a254d1ad29dee2cc2916af4d6ec434ea817a67db2ed547bc33aa1b37` |
| Biasa | `a538ef9216f93deef8e28a42885fa76ac47b239a469f0a59d924a0c7d1ed9b33` |

### Build penyelarasan sentuh

Pada 24 Desember 2026, device `710387abf55c` dengan [TOUCH-001](subsystems/touch.md#touch-001)
lulus audit ABI lokal 8/8 untuk kedua varian. Pemeriksaan struktur privat
dan KCFI (91 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum diuji
(**NOT RUN**). **Boot dan fungsi perangkat belum diuji.**

| Varian | MD5 | SHA-256 |
|---|---|---|
| KernelSU | `3ac9365f356f32227b5de306b6fb57da` | `53ed51aaaccbf69e440f501e8fef1032750b1a6619d2a05a86ed255f6a7d2ae6` |
| Biasa | `9966dd1962e87a1d0c145007d9f4eee8` | `fee803fc1fb955d180f86f49b50fdbd4f68df26052c1721e4d8067343f647576` |

### Build perbaikan pengisian

Pada 24 Desember 2026, device `9001f8b117b7` dengan [CHG-003](subsystems/charging.md#chg-003),
[CHG-004](subsystems/charging.md#chg-004) dan perubahan sentuh di atas lulus
audit ABI lokal 8/8 untuk kedua varian. Pemeriksaan struktur privat dan
KCFI (89 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum diuji
(**NOT RUN**). **Boot dan fungsi perangkat belum diuji.**

| Varian | SHA-256 |
|---|---|
| KernelSU | `9b913e89621638f81252fd373f3de60609d7d70dab856f94d0dcb5e11af3cf66` |
| Biasa | `405b6efd627f45caf61797c1e155c0a60a5bd30b85fb042bad6a7de276d197fa` |

### Build perbaikan kamera dan flash

Pada 24 Desember 2026, device `387a702f50fa` dengan [CAM-005](subsystems/camera.md#cam-005),
[CAM-006](subsystems/camera.md#cam-006) dan [CAM-007](subsystems/camera.md#cam-007)
lulus audit ABI lokal 8/8 untuk kedua varian. Pemeriksaan struktur privat
dan KCFI (91 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum
diuji (**NOT RUN**). **Boot dan fungsi perangkat belum diuji.**

| Varian | SHA-256 |
|---|---|
| KernelSU | `3e94c0814f58992624e92bdee45b2a1d010e8d590b822c666ae758b6b1cca6c2` |
| Biasa | `741028804418fd000fe3a66384aca31773864bd4be69725e0d57194ca72a75c8` |

### Build perbaikan alokasi sensor

Pada 24 Desember 2026, device `e69c4165d18d` dengan [SENSOR-001](subsystems/sensor.md#sensor-001)
lulus audit ABI lokal 8/8 untuk kedua varian. Pemeriksaan struktur privat
dan KCFI (91 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum
diuji (**NOT RUN**). **Boot dan fungsi perangkat belum diuji.**

| Varian | SHA-256 |
|---|---|
| KernelSU | `47862793b750c273a545ca2ce255ced7c8ec501e4b27bbbdf03a46999be2ff5c` |
| Biasa | `8bbb9595cb0966538e20e7da904472946793febfb6d42d36bc6665e4bfd1b04c` |

### Build headset USB-C analog

Pada 24 Desember 2026, device `ec1fa8f71e6c` dengan [AUDIO-001](subsystems/audio.md#audio-001)
dan [AUDIO-002](subsystems/audio.md#audio-002) lulus audit ABI lokal 8/8
untuk kedua varian. Pemeriksaan struktur privat dan KCFI (91 pasangan,
0 mismatch) juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**).

**Varian KernelSU berhasil boot pada firmware 16.3.0.155SP20.**
`tran_audio_typec` termasuk dalam 318 modul tahap pertama. Log tidak
memuat colokan headset, jadi fungsinya belum diuji. Varian biasa belum
diuji boot.

```text
single_boot_modload: stage1 done: loaded=318 existed=0 failed=0 stashed=17 (24374 KiB, 2058 ms)
single_boot_modload: stage2 done: loaded=17 existed=0 failed=0 (404 ms)
```

Log yang sama mencatat satu peringatan di luar audio. `tran_extcon_usb`
gagal membuat `/proc/mtk_typec` karena direktori itu sudah ada, sehingga
`smt_u2_cc_mode` tidak tersedia. Dugaan sementara, pemeriksaan `kern_path()`
di driver tidak melihat `/proc` dari worker Single Boot.

```text
proc_dir_entry '/proc/mtk_typec' already registered
tran-extcon-usb extcon_usb: tran_usb_extcon_procfs_init ret:-12
```

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `05fb5ede6509bc21f987c039af5e043dcc03ff4435491b2932eb5d7771fe6dfa` | `a5f07e17933d00906fd2ff623917b404` |
| Biasa | `1bde03f5510e148f30485501463d04626e8567a9e9ac095e99b7cc9d80f8f3be` | `b79b864a129a0940d45abfbcddba8dcb` |

### Build FPSGO terbuka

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
| Kamera | Pergantian mode dengan AI AF bawaan lulus pada D7.2 | Malam otomatis, Super Malam dan HDR setelah perubahan D7.3 belum dikonfirmasi |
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
`common` dengan 114 commit di atas Linux stable 7.3.11. Sebanyak
[88 commit berasal dari upstream Linux](UPSTREAM.md). Sisanya 25 commit
`ANDROID:` dan satu backport `FROMLIST:` untuk Rust Binder.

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
