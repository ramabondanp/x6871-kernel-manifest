<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Riwayat build dan boot · X6871 7.3

[Indeks riwayat](README.md) · [Uji driver](drivers.md) · [Status pin aktif](../../STATUS.md)

Hasil hanya berlaku pada paket dan pin yang disebut di tiap bagian.

Pada build Kbuild dan Droidspaces, "device dan vendor sama" berarti
device `84a61e72529f` dan vendor `25ed5c2709f4`. [Pengukuran waktu Kbuild](../../subsystems/kbuild.md#pengukuran-optimasi-kbuild)
tersimpan di halaman subsistem.

## Build 7.3.11

### Build 7.3.11 dan uji QEMU ARM64

Build inkremental 27 Desember 2026 pukul 14.15 UTC (21.15 WIB) memakai
manifest `c5120243d854`, common `9a78c7cef555`, device `e5c350ca652f`
dan vendor `7b6e009315b9`. Kernel dasar dipakai ulang. Build dan audit
memerlukan 392 detik. **ABI lokal 8/8** dan pemeriksaan struktur privat
lulus. KCFI cocok pada 93 pasangan modul dan 91 pasangan image. Tujuh
nama modul dan dua nama image tidak memiliki pasangan.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261227-2115-ksu.img` | `e72f03d455597605c2b2bcd273d953c3af65b15ce529b8423940be95d9496885` | `1fcce0477cb8836c0550883848e3dc33` |
| `boot-x6871-rama982-7.3.11-20261227-2115.img` | `fc9749df7f8c6e45e992c36d7fe9075d11312a003dd4cf33cf3fd991ad8d727a` | `d69f2d13c11c988260c930fcb3897188` |

[QEMU ARM64](../README.md#qemu-arm64) 10.0.13 menjalankan `Image`
hasil relink, SHA-256 `334fc3583ff1af27440796960b323f46899dd4922145fb1922d37489397b7cb4`,
rilis `7.3.11-android-g9a78c7cef555-x6871-rama982-4k` dan Build ID
`d4654c21ccb1bde51b9325a55dba0b1db7dbf580`.

- Boot biasa lulus 1/1 (10,60 detik), stres 3/3 (9,14–10,10 detik) dan
  stres dengan KASAN HW Tags sinkron 2/2 (23,65–23,81 detik). Tiap
  putaran stres mencatat 8.192 halaman keluar ke ZRAM. Pemeriksaan
  data, looper Binder, tmpfs dan KUnit `input_core` (4/4) lulus.
- Acuan pukul 16.51 WIB memakai device `e39b00373a3c` dengan common,
  vendor dan bukti relink yang sama. Stres lulus 1/1 (8,33 detik).
  Jumlah dan isi pesan diagnostik yang dibandingkan sama.
- Dua peringatan `debugfs_create_str` mengarah ke
  `drivers/interconnect/debugfs-client.c` baris 165–166. Keduanya
  meminta mode `0600` untuk string yang hanya mendukung baca.
  Pesan X.509 muncul setelah sertifikat dimuat. Daftar sepanjang
  1.328 byte memuat sertifikat DER 1.324 byte dan empat byte nol
  dari perataan `.balign 8` di `certs/system_certificates.S`.
- Kontrol negatif mengenali panic PID 1, timeout satu detik dan
  peringatan dalam mode ketat. Bisect diuji dengan riwayat sintetis.
  Kedua revisi lulus sehingga tidak ada regresi kernel untuk dilacak.

```text
X6871 SWAP pages=8192
# input_core: pass:4 fail:0 skip:0 total:4
X6871 PASS stress
```

**NOT RUN** untuk perbandingan STG, ABI resmi AOSP, GitHub Actions
dan boot kedua varian di X6871. VM memakai PID 1 uji. Pemuatan massal
Single Boot, KernelSU, penerusan tag UX Binder, Android dan fungsi
hardware tetap perlu bukti tersendiri.

### Build 7.3.11 dengan tag UX pada Binder sinkron

Build 27 Desember 2026 pukul 20.44 WIB memakai common `9a78c7cef555`,
device `e5c350ca652f` dan vendor `7b6e009315b9`. Kernel dipakai ulang
dari build hari yang sama karena pin `common` tetap. **ABI lokal lulus
8/8** dan pemeriksaan struktur privat lulus. KCFI cocok pada 93 pasangan
modul, bertambah dua dari callback [Binder sinkron](../../subsystems/binder.md#binder-sinkron-dan-tag-ux).

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `e1915136fb2874dfd4e9e23cc2ae99d9d02685a8bababf0528a79720d5edc9e4` | `71a2cdea9489b78d6d805f9531718ea7` |
| Biasa | `731991f1b4d07a8d214ea0685a802b44079d377740a6adeca7e7e3b80629d8aa` | `5933c590d45382d8c0d6453299d665cc` |

[Uji host dan objek](drivers.md#transsion-ux-pada-binder-sinkron)
lulus. **Belum diuji (NOT RUN)** untuk boot, fungsi di perangkat dan ABI
resmi AOSP.

### Build 7.3.11 dengan batas VFP 40 Hz

Paket uji 26 Desember 2026 pukul 20.13 WIB memakai device `84202fe67d24`,
common `9a78c7cef555` dan vendor `04a43274ab8d`. Kedua varian lulus
ABI lokal 8/8 serta pemeriksaan struktur privat. KCFI memeriksa
91 pasangan M3 dan 89 pasangan M5 tanpa selisih.
**ABI resmi AOSP, boot dan uji fungsi pada perangkat belum dijalankan
(NOT RUN).** Gunakan hasil ekspor hanya untuk uji lokal pada firmware
lengkap 165SP09.

Sumber device hanya berbeda satu baris dari
[build MTU3](#build-7311-dengan-respons-usb-pd-di-mtu3).
Batas VFP dinaikkan agar mode 40 Hz tidak berjalan di sekitar 46 Hz,
[DISP-012](../../subsystems/display.md#disp-012). Uji host panel, fence, MTU3,
TCPC dan kamera lulus.

Dari 504 modul, enam berubah sejak [build NoMount](#build-7311-dengan-perbaikan-nomount)
yang sudah berhasil boot: `mediatek_drm_v1.ko` dari perubahan ini, serta
`mtu3.ko`, `tcpc_class.ko`, `tcpc_mt6375.ko`, `ps5170.ko` dan
`usb_boost.ko` dari perubahan USB PD. Pada uji perangkat, periksa boot,
koneksi USB, pengisian daya dan pergantian 40, 60, 120 dan 144 Hz.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `1e8babb57644377868c6ebe42b50db19cb524dc9a401322c4edb1f0194d9f91c` | `7b10bde56754c3d05492754cf6ecac7d` |
| Biasa | `625311241bf5d7950622ee1b9249efe77a37ca7551e4e9bedd580038e7d37810` | `240ea734e3c269a8f529cff1986d3ade` |

### Build 7.3.11 dengan respons USB PD di MTU3

Paket uji 26 Desember 2026 pukul 19.44 WIB memakai device `18c20d0c685b`,
common `9a78c7cef555` dan vendor `04a43274ab8d`. Kedua varian lulus
ABI lokal 8/8 dan pemeriksaan struktur privat. KCFI memeriksa 91
pasangan M3 dan 89 pasangan M5 tanpa selisih. Tujuh nama tanpa pasangan
di M3 dan dua di M5 sama dengan build lokal pukul 13.21. Dump STG penuh
dan kandidat KMI identik dengan acuan lokal pada common `fb8d7fa7873a`.
**ABI resmi AOSP, boot dan uji fungsi pada perangkat belum dijalankan
(NOT RUN).** Gunakan ekspor hanya untuk uji lokal pada firmware lengkap
165SP09.

Sejak [build NoMount](#build-7311-dengan-perbaikan-nomount),
hanya pin device yang berubah. [MTU3](../../subsystems/charging.md#respons-konfigurasi-usb-saat-kontrak-pd-aktif)
menyesuaikan deskriptor saat kontrak PD aktif. MTU3 dimuat pada urutan 46 sebelum
MT6375 di batch 101 dan recovery 172. Gunakan modul dari paket yang sama.

Emulasi sebagian `mtu3.ko` stock mencakup 256 kasus sintetis dengan satu
konfigurasi high speed. Pada 64 permintaan konfigurasi valid, hasil host
GCC dan Clang cocok dengan nilai stock setelah pengodean daya. Ada 16
respons yang berubah. Tiap kompiler juga lulus 2.050 transfer dan 20.000
siklus pelepasan. Uji host GCC dengan ASan dan UBSan lulus. Uji regresi
TCPC, kamera, USB audio, VideoGo dan SBE lulus.

Emulasi ARM64 `ep0_tx_state` dari `mtu3.ko` paket lulus 348 kasus
dengan FIFO simulasi. Ada 42 perubahan respons sesuai kondisi uji dan
buffer asli tetap utuh. Uji ini menetapkan flag respons secara langsung.
Waktu negosiasi PD pada perangkat belum terukur.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `6b78f9c6b2bb7da22e1b18bd9fd856a759d3ddff19002b92f21edca6eaa3b647` | `195717a751a65f9efd7e2917ace51c65` |
| Biasa | `2c75a8f30781b1ad548ec56e62ffb939d4fb0308d89b6d1e23ec8bd529531439` | `fd01b0dc15348ecda7f7aa9e83ff566d` |

### Build 7.3.11 dengan perbaikan NoMount

Paket uji 26 Desember 2026 pukul 18.07 WIB memakai device `eae173c18958`,
common `9a78c7cef555` dan vendor `04a43274ab8d`. Kedua varian lulus
ABI lokal 8/8 serta pemeriksaan struktur privat. KCFI memeriksa
91 pasangan M3 dan 89 pasangan M5 tanpa selisih.
**ABI resmi AOSP belum diuji (NOT RUN).** Gunakan hasil ekspor hanya
untuk uji lokal pada firmware lengkap 165SP09.

Perubahan sejak [build dengan batas pesan baterai](#build-7311-dengan-batas-pesan-baterai)
hanya enam perbaikan `fs/nomount`, [VFS-001](../../subsystems/nomount.md#vfs-001).
Dump STG penuh dan kandidat KMI identik dengan pin common sebelumnya.
Kompilasi `fs/nomount` tidak menghasilkan peringatan.

**Varian KernelSU berhasil boot** pada 26 Desember 2026. Log kernel detik 6
sampai 67 tidak memuat panic, oops atau `WARNING`, dan logcat tidak memuat
crash atau ANR. Modul tahap 1 dan 2 termuat tanpa gagal. Log mencatat commit
common, bukan hash image yang dipasang. Versi firmware belum terkonfirmasi.
Varian biasa belum diuji boot.

```text
[    7.251825] single_boot_modload: stage1 done: loaded=318 existed=0 failed=0 stashed=17 (24386 KiB, 1948 ms)
[    7.876632] single_boot_modload: stage2 done: loaded=17 existed=0 failed=0 (488 ms)
[   12.641101] [I][1237:1237][zn-daemon64]:Kernel: 7.3.11-android18-0-g9a78c7cef555-x6871-rama982-4k aarch64
[   18.062512] fgauge:[K]FG_DAEMON_CMD_SET_KERNEL_UISOC = 4579 46 GM3:0 old:0 diff=18
[   18.451573] conninfra@(opfunc_pre_cal:692) [pre_cal] driver [BT] calibration success, ret=[0]
[   33.664021] nomount: boot completed safely.
```

| Area | Hasil dalam log |
|---|---|
| Baterai | Daemon mengirim persentase ke kernel, 46% lalu 45%. Pengisian daya belum diuji. |
| Wi-Fi | Tersambung ke jaringan WPA dan menjadi jaringan utama. Kecepatan belum diuji. |
| Bluetooth | Kalibrasi awal berhasil. Bluetooth dalam keadaan mati selama log. |
| NoMount | Metamodule memuat aturan tujuh modul tanpa galat kernel. |
| Suspend dan reboot dari image ini | Belum diuji |

Satu `Call trace` pada detik 18,05 adalah dump diagnostik `conninfra` saat
Bluetooth belum menjawab. Pesan yang sama ada di
[build sebelumnya](#boot-pin-slub).

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `33ac9d264fbffedf6befdd585dcb36d31bceb1f28c3787601ca4f815b0d5df83` | `59c53e524c8fdeefcffcadb2bee8a4b7` |
| Biasa | `37585759480ed11900a3f70590e1e010c5940b8615d285904f5ae8b953e135cd` | `7c8320af9bcd9b4bcd8d5679aeca37db` |

### Build 7.3.11 dengan batas pesan baterai

Paket uji 26 Desember 2026 pukul 16.46 WIB memakai device `eae173c18958`,
common `0f945c7cc2c8` dan vendor `04a43274ab8d`. Kedua varian lulus
ABI lokal 8/8 serta pemeriksaan struktur privat. KCFI memeriksa
91 pasangan M3 dan 89 pasangan M5 tanpa selisih.
**ABI resmi AOSP, boot dan uji fungsi pada perangkat belum dijalankan
(NOT RUN).** Gunakan hasil ekspor hanya untuk uji lokal pada firmware
lengkap 165SP09.

Hanya `mtk_battery_manager.ko` yang berubah sejak
[build dengan kunci pemulihan Wi-Fi](#build-7311-dengan-kunci-pemulihan-wi-fi).
Perubahannya membatasi pesan netlink dari daemon baterai,
[CHG-005](../../subsystems/charging.md#chg-005). Pada uji perangkat, periksa
persentase baterai dan pengisian daya lebih dulu.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `a91e517f735603bc22a31ed0351087b80a62cea8534903a7b5f9f45cfc33e945` | `20ff1d474893a750263f0c9d6e8a8f39` |
| Biasa | `99cb1e3ef29fb8cac4fc98d4e0602fe29d0e95c0a605ca668f00fa1a251a4c8f` | `089df544b505798bba0b602c63a55ce7` |

### Build 7.3.11 dengan kunci pemulihan Wi-Fi

Paket uji 26 Desember 2026 pukul 16.29 WIB memakai device `e6c1522bd233`,
common `0f945c7cc2c8` dan vendor `04a43274ab8d`. Kedua varian lulus
ABI lokal 8/8 serta pemeriksaan struktur privat. KCFI memeriksa
91 pasangan M3 dan 89 pasangan M5 tanpa selisih.
**ABI resmi AOSP, boot dan uji fungsi pada perangkat belum dijalankan
(NOT RUN).** Gunakan hasil ekspor hanya untuk uji lokal pada firmware
lengkap 165SP09.

Perubahan sejak [build dengan perbaikan dari donor Samsung](#build-7311-dengan-perbaikan-dari-donor-samsung):

| Repo | Perubahan | Bukti |
|---|---|---|
| common | [Console ramoops 512 KiB](../boot.md#log-boot-sebelumnya) | Ukuran zona terbaca di perangkat pada [build ramoops](../../STATUS.md#build-7311-dengan-console-ramoops-512-kib) |
| vendor | [WLAN-001](../../subsystems/connectivity.md#wlan-001), [WLAN-003](../../subsystems/connectivity.md#wlan-003) dan [BT-001](../../subsystems/connectivity.md#bt-001) | Lihat tiap isu |
| vendor | Kunci pemulihan Wi-Fi, [WLAN-004](../../subsystems/connectivity.md#wlan-004) | Simulasi host. Jalur ini belum terpicu di perangkat. |

Isi modul belum dibandingkan dengan paket sebelumnya.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `a0529b4918508fe5fbc98727140bba7a49a5e1aa59177a7f1517bbade06fad6c` | `3458abd1f1aef3b1a103390d5f3a2325` |
| Biasa | `d2bfddcc01d64e713e387118df5534cec6d1d1553ed3abadd92c9e8b1ef54c71` | `b8de8b520537205650cac8c2065a1ffc` |

### Build 7.3.11 dengan perbaikan dari donor Samsung

Paket uji 26 Desember 2026 pukul 14.45 WIB memakai device `e6c1522bd233`,
common `fb8d7fa7873a` dan vendor `85206132fbab`. Kedua varian lulus
ABI lokal 8/8 serta pemeriksaan struktur privat. KCFI memeriksa
91 pasangan M3 dan 89 pasangan M5 tanpa selisih.
**ABI resmi AOSP, boot dan uji fungsi pada perangkat belum dijalankan
(NOT RUN).** Gunakan hasil ekspor hanya untuk uji lokal pada firmware
lengkap 165SP09.

Perbandingan modul dengan [donor Samsung MT6835](../../firmware/165SP09/SOURCES.md#donor-samsung)
menghasilkan tiga perbaikan:

| Device | Modul | Perubahan | Stock 165SP09 |
|---|---|---|---|
| `eee382a1ca7f` | `load_track.ko` | Bebaskan dua buffer per CPU saat pemantauan beban dihentikan | Sudah membebaskan keduanya |
| `f5d14953ae9b` | `mt6375-battery.ko` | Batasi indeks dan ukuran data pada enam perintah daemon baterai | Perintah BH dan RL juga tidak memeriksa batas |
| `e6c1522bd233` | `mtu3.ko` | Bebaskan pointer asli setelah membaca nilai `txdeemph` | Bug yang sama ada |

Uji host dengan AddressSanitizer menjalankan fungsi `mtu3` dan empat
perintah baterai dari sumber lama dan baru. Kode lama bocor atau
mengakses memori di luar buffer. Kode baru menolak masukan rusak dan
tetap melayani permintaan sah. Perbaikan `load_track` diperiksa lewat
disassembly dan belum diuji saat berjalan. Uji host USB Audio, VideoGo,
TCPC, kamera dan SBE lulus. Isi modul belum dibandingkan dengan paket
sebelumnya. Panjang pesan netlink baterai masih terbuka di
[CHG-005](../../subsystems/charging.md#chg-005).

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `4a2a13acdad427c42da3c5e7acc69a94b8ce5150a03a50d0b87a49d6b218b59f` | `9dd5e605bc3676f5227db17d0b3cb195` |
| Biasa | `eec6bdafc9d73933a73f58058ae820ec28b2bdef256d54237efa57328df368cf` | `ab098af43ecfcf962ee6bb1dc9aa92ea` |

### Build 7.3.11 dengan perbaikan CWB

Pada 25 Desember 2026, common `fb8d7fa7873a`, device `91c86abe75a2` dan
vendor `85206132fbab` lulus audit ABI lokal 8/8 untuk kedua varian.
Pemeriksaan struktur privat dan KCFI (M3 91 pasangan, M5 89 pasangan,
0 mismatch) juga lulus. ABI resmi AOSP belum diuji (**NOT RUN**). Device
ini menambah [DISP-011](../../subsystems/display.md#disp-011) di atas build
[patch 7.5](../../STATUS.md#build-7311-dengan-patch-linux-75). Common tidak berubah.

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

### Build 7.3.11 tanpa mode dua pita

Pada 25 Desember 2026, common `fb8d7fa7873a`, device `91c86abe75a2` dan
vendor `c30f4a369d7a` lulus audit ABI lokal 8/8 untuk kedua varian. ABI
resmi AOSP belum diuji (**NOT RUN**). Kedua varian tidak tercatat boot.
Commit vendor teratasnya dilepas dari cabang sesuai
[WLAN-002](../../subsystems/connectivity.md#wlan-002).

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `940c4d711c5e78def24e708c7ea6f771ee0354eeab667f349d3389d18f56721f` | `3e724026f768bcf673b67f79d245e347` |
| Biasa | `99a2780e869012931f1c762b6ad5f068a8f1395443a647ee5557e6666d37055c` | `267652761b8d68ffb284ff52add1333e` |

## Build 7.3.6 dengan perbaikan driver

Ketujuh build ini memakai kernel 7.3.6. Urutannya dari yang paling lama,
tiap build memuat perubahan device sebelumnya. Vendor `25ed5c2709f4`
dipakai sampai build pengisian, lalu `85206132fbab` sejak build kamera. Build
terakhir di seri ini, [FPSGO terbuka](../../STATUS.md#build-fpsgo-terbuka),
tetap di halaman status sebagai pembanding 7.3.11.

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
[mengizinkan uji boot pada firmware 155](../../firmware/165SP09/README.md#uji-boot-pada-firmware-155).
Fungsi perangkat di sana dan boot pada target 165SP09 belum diuji.

| Varian | SHA-256 |
|---|---|
| KernelSU | `582fd3e70f3ab9af849f03e9d538478ee8d49a0ca2606935d474a8b9f8a16b51` |
| Biasa | `3fc21dd254da10298330d470369f095755f90c26b51ec2eb4715faa3320e5736` |

### Build penyelarasan display

Pada 24 Desember 2026, device `b04a1f7b6cef` dengan [DISP-010](../../subsystems/display.md#disp-010)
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

Pada 24 Desember 2026, device `710387abf55c` dengan [TOUCH-001](../../subsystems/touch.md#touch-001)
lulus audit ABI lokal 8/8 untuk kedua varian. Pemeriksaan struktur privat
dan KCFI (91 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum diuji
(**NOT RUN**). **Boot dan fungsi perangkat belum diuji.**

| Varian | MD5 | SHA-256 |
|---|---|---|
| KernelSU | `3ac9365f356f32227b5de306b6fb57da` | `53ed51aaaccbf69e440f501e8fef1032750b1a6619d2a05a86ed255f6a7d2ae6` |
| Biasa | `9966dd1962e87a1d0c145007d9f4eee8` | `fee803fc1fb955d180f86f49b50fdbd4f68df26052c1721e4d8067343f647576` |

### Build perbaikan pengisian

Pada 24 Desember 2026, device `9001f8b117b7` dengan [CHG-003](../../subsystems/charging.md#chg-003),
[CHG-004](../../subsystems/charging.md#chg-004) dan perubahan sentuh di atas lulus
audit ABI lokal 8/8 untuk kedua varian. Pemeriksaan struktur privat dan
KCFI (89 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum diuji
(**NOT RUN**). **Boot dan fungsi perangkat belum diuji.**

| Varian | SHA-256 |
|---|---|
| KernelSU | `9b913e89621638f81252fd373f3de60609d7d70dab856f94d0dcb5e11af3cf66` |
| Biasa | `405b6efd627f45caf61797c1e155c0a60a5bd30b85fb042bad6a7de276d197fa` |

### Build perbaikan kamera dan flash

Pada 24 Desember 2026, device `387a702f50fa` dengan [CAM-005](../../subsystems/camera.md#cam-005),
[CAM-006](../../subsystems/camera.md#cam-006) dan [CAM-007](../../subsystems/camera.md#cam-007)
lulus audit ABI lokal 8/8 untuk kedua varian. Pemeriksaan struktur privat
dan KCFI (91 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum
diuji (**NOT RUN**). **Boot dan fungsi perangkat belum diuji.**

| Varian | SHA-256 |
|---|---|
| KernelSU | `3e94c0814f58992624e92bdee45b2a1d010e8d590b822c666ae758b6b1cca6c2` |
| Biasa | `741028804418fd000fe3a66384aca31773864bd4be69725e0d57194ca72a75c8` |

### Build perbaikan alokasi sensor

Pada 24 Desember 2026, device `e69c4165d18d` dengan [SENSOR-001](../../subsystems/sensor.md#sensor-001)
lulus audit ABI lokal 8/8 untuk kedua varian. Pemeriksaan struktur privat
dan KCFI (91 pasangan, 0 mismatch) juga lulus. ABI resmi AOSP belum
diuji (**NOT RUN**). **Boot dan fungsi perangkat belum diuji.**

| Varian | SHA-256 |
|---|---|
| KernelSU | `47862793b750c273a545ca2ce255ced7c8ec501e4b27bbbdf03a46999be2ff5c` |
| Biasa | `8bbb9595cb0966538e20e7da904472946793febfb6d42d36bc6665e4bfd1b04c` |

### Build headset USB-C analog

Pada 24 Desember 2026, device `ec1fa8f71e6c` dengan [AUDIO-001](../../subsystems/audio.md#audio-001)
dan [AUDIO-002](../../subsystems/audio.md#audio-002) lulus audit ABI lokal 8/8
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

**Keputusan pada 25 Desember 2026.** Peringatan ini tidak dikerjakan karena
belum ada dampak yang terasa. Tinjau lagi hanya bila ada fungsi Type-C yang
rusak.

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `05fb5ede6509bc21f987c039af5e043dcc03ff4435491b2932eb5d7771fe6dfa` | `a5f07e17933d00906fd2ff623917b404` |
| Biasa | `1bde03f5510e148f30485501463d04626e8567a9e9ac095e99b7cc9d80f8f3be` | `b79b864a129a0940d45abfbcddba8dcb` |

## Build 7.3.6 sebelum rebase

### Riwayat sebelum rebase

Kedua image M4 64 MiB sebelumnya menggunakan pin lama, empat patch Single Boot
dan kernel `7.3.6-android18-0-g2857b67c4e63-x6871-rama982-4k`.
Jangan flash atau rilis keluaran M4.

### Urutan gamma DRM v1

Paket M4 `20261223-1104` UTC memuat
[urutan gamma 12-bit SP09](../../subsystems/display.md#urutan-gamma-12-bit).
Dibandingkan dengan paket `20261223-0227` pada device `84a61e72529f`,
hanya hash `mediatek_drm_v1.ko` dalam daftar modul yang berubah.
Bagian `.text` hasil kompilasi cocok dengan salinan di ramdisk.
Urutan dan mask CMDQ cocok dengan SP09 pada kedua jalur yang diperiksa.
Uji host gamma, panel, manajemen daya DRM dan present fence lulus.

Kedua varian lulus audit statis dan ABI lokal 8/8. Tidak ada selisih
CRC. Kedua dump STG identik dengan paket sebelumnya. Audit ABI resmi
AOSP, boot dan uji warna di perangkat belum dijalankan.
[DISP-006](../../subsystems/display.md#disp-006) tetap terbuka.

| Salinan ekspor | MD5 | SHA-256 |
|---|---|---|
| `boot-x6871-rama982-7.3.6-20261223-1104.img` | `6cdb378d2682984a3e5939aad741abfd` | `d6139f931a6cff75f8987494a5e8001f089e9d946b7666b1bca6b059db7a1a95` |
| `boot-x6871-rama982-7.3.6-20261223-1104-ksu.img` | `620846b7079a4f56fe06b25e3bea34cc` | `6f924a46faac2daa1ebb8c5e7d4cb595673601a1bb0d2770deaa79681b7d11e8` |

### Audit ELF tahap 4A

Audit ulang paket M4 `20261223-0227` UTC lulus 8/8 lokal tanpa tool STG.
CRC dan penyedia 18.119 ekspor dari `vmlinux` dan 132 modul GKI cocok
dengan `Module.symvers`. Seluruh 3.972 CRC dalam cakupan lokal cocok
dengan hasil [diagnostik STG](../../build/audit.md#diagnostik-stg). Kedua
dump STG identik dengan acuan sebelumnya. SHA-256 image standar dan
KernelSU tetap sama.

Di VM, M5 memerlukan 87,7 dan 52,2 detik pada dua pengujian tanpa STG
serta 285,4 detik dengan diagnostik STG. Ketiganya menggunakan hasil
kompilasi yang sama. Verifikasi tahap ini belum mencakup clean build
GitHub Actions, audit ABI resmi AOSP atau uji boot ulang.

### Integrasi KernelSU pada M4

Pada 20261223-0227 UTC, pengemasan lokal memakai kembali kernel M4
dan membangun ulang KernelSU dari `803701fe8f6f89320c598dad5fdf0525e3700efc`.
[Pemeriksaan layout BTF](../../../archive/7.3/bazel/MANUAL.md#modul-kernelsu) mencocokkan
855 struct dan union bersama. Sebanyak 56 tipe hanya muncul di modul.
M5 memeriksa modul di dalam image. Audit lokal lulus 8/8 dan STG
identik dengan sebelum integrasi. Audit ABI resmi AOSP belum dijalankan.

Pengguna melaporkan bahwa perangkat berhasil boot setelah KernelSU
dibangun ulang dan panic sebelumnya tidak muncul lagi. Nama image dan
firmware perangkat belum dikonfirmasi. Laporan ini berlaku untuk perbaikan
KernelSU 7.3.6 tanpa mengaitkannya dengan hash ekspor tertentu.

| Salinan ekspor | SHA-256 |
|---|---|
| `boot-x6871-rama982-7.3.6-20261223-0227.img` | `3ce6d0fd70854babdb1a5edc72b60aa963051b290a97128adc3a19b6680ccc48` |
| `boot-x6871-rama982-7.3.6-20261223-0227-ksu.img` | `7d09982196412b5ae7cef469e49b338e9978e854ee5386de5ae7aea4f6922eeb` |

### Paket sebelum integrasi KernelSU

| Varian | Paket dan hash image | Audit statis paket dan ABI lokal | ABI resmi | Boot dan fungsi 165SP09 |
|---|---|---|---|---|
| Standar | M4 20261223-0055 UTC, MD5 `13837ea38c117e49893c5e83c9686569` | Lulus, 8/8 lokal | NOT RUN | NOT RUN |
| KernelSU lama | M4 20261223-0055 UTC, MD5 `5d2606595afa7afff69a011c7f57f484` | 8/8 lokal, modul tidak kompatibel | NOT RUN | Panic dilaporkan, firmware belum dikonfirmasi |
| KernelSU repack | M4 20261223-0119 UTC, MD5 `7c75f81fe87da338ecbf5ca924890e3e` | Lulus, 8/8 lokal, STG identik dengan sebelum repack | NOT RUN | NOT RUN |

SHA-256 image standar dan kedua varian KernelSU tercatat di bawah.

- Standar `4bccd9c74f35260e536b6175266e48aba5023d0daccfa6454d636674a5fe4e3d`
- KernelSU lama, jangan gunakan `599428e8ebb45ef3f397561185f1dcc844e40960b526b8243904e3d3101936fc`
- KernelSU repack `13abb7e1dd7df8a21d8a23292d9a2a6ecb3ddafdd44b40911eaeabc022134705`

Pada detik ke-91, modul bawaan 7.3.2 mengalami Oops di
`my_inode_setxattr+0x14c` saat membaca alamat `0x1a`. Modul membaca
`super_block.s_security` pada offset `0xb0`, sedangkan kernel 7.3.6
memakai `0xc8`. Audit ABI lokal tidak memeriksa akses ini.

Repack memakai [KernelSU 32769](https://github.com/ramabondanp/kernelsu/commit/803701fe8f6f89320c598dad5fdf0525e3700efc)
yang dikompilasi ulang dengan header dan konfigurasi Single Boot 7.3.6.
Build memakai salinan `modpost` dengan pemeriksaan ekspor dinonaktifkan
sesuai alur DDK fork. Pemeriksaan `check_symbol` memastikan keberadaan
simbol di `vmlinux` tanpa menjamin kompatibilitas CRC atau layout struktur.
Modul lulus `check_symbol` terhadap `vmlinux`. Disassembly modul dan
kernel menunjukkan offset yang sama, yaitu `0xc8`. Kernel dan `init`
tetap identik.

Build dan audit lokal selesai dalam 3.277 detik. GKI menghasilkan 90 modul
produksi, 42 modul KUnit dan 18.119 simbol ekspor. Paket berisi 503 modul.
Pemeriksaan 22.848 simbol tidak menemukan referensi yang gagal diresolusikan
atau CRC yang berbeda. KCFI cocok untuk 89 pasangan yang diperiksa.
`trans_sched.ko` dan `ufs-mediatek-mod.ko` belum dipindai.

M5.local lulus 8/8 untuk 3.972 simbol pada build ini. Tidak ada simbol
hilang, tambahan, berubah, berbeda CRC atau di luar KMI pada pemeriksaan
lokal. Saat audit dilakukan, ABI resmi AOSP dan boot belum diuji.
Pembanding ABI stock belum tersedia.

Perbandingan `stgdiff` dengan 7.3.5 menunjukkan perubahan pada 34 tipe,
termasuk `struct rq`, `net_device` dan `ufs_hba`. Sebanyak 2.814 simbol
hanya berubah CRC. Empat fungsi baru sesuai dengan perubahan daftar
simbol AOSP, yaitu `__do_once_sleepable_done`, `__do_once_sleepable_start`,
`enable_delayed_work` dan `kfree_skb_list_reason`. Gunakan modul dari
build yang sama dengan kernel. Jangan campur modul 7.3.5 dan 7.3.6.

## Build lokal Kbuild tahap 3B

Build inkremental pada common `4713e9a34986` (7.3.5) memakai empat patch
Single Boot serta pin device dan vendor yang sama.
Kedua image M4 64 MiB memakai kernel `7.3.5-android18-0-g4713e9a34986-x6871-rama982-4k`
dan 503 modul yang sama. Jangan flash atau rilis keluaran M4.

| Varian | Paket dan hash image | Audit statis paket dan ABI lokal | ABI resmi | Boot dan fungsi 165SP09 |
|---|---|---|---|---|
| Standar | M4 20261222-2153 UTC, MD5 `4f7736714b195f56eae65785cf74e11b` | Lulus, 8/8 lokal | NOT RUN | NOT RUN |
| KernelSU | M4 20261222-2153 UTC, MD5 `56dfb03e1db85fb8c0dab973dbae0b60` | Lulus, 8/8 lokal | NOT RUN | NOT RUN |

SHA-256 kedua image tercatat di bawah.

- Standar `9c016368e7ab85e37bbc667843f3239b45a8df23a2e16a205060dbae9a8c698d`
- KernelSU `0dcce99d34ac961e7c175f4ce7c9ed67c3cb6600773f953d31229fde6a8b9439`

Semua 22.839 simbol paket terselesaikan tanpa selisih CRC.
M5 mencakup 3.968 simbol tanpa impor di luar KMI lokal.
`stgdiff` dan SHA-256 dump kandidat identik dengan tahap 3A.
Pemindai KCFI memeriksa 89 pasangan tanpa selisih. Probe pada
`trans_sched.ko` dan `ufs-mediatek-mod.ko` tetap belum terpasangkan.
Pembanding stock untuk pin ini tidak tersedia. Perbandingan Gerrit
PS6, ABI resmi AOSP, boot dan uji perangkat belum dijalankan.

## Build lokal Kbuild tahap 3A

Build lokal 22 Desember 2026 menggunakan common `052e5f7185b7`, pin
device dan vendor yang sama serta empat patch Single Boot. Kedua image M4 memakai kernel
`7.3.5-android18-0-g052e5f7185b7-x6871-rama982-4k` dan 503 modul
yang sama. Jangan flash atau rilis keluaran M4.

| Varian | Paket dan hash image | Audit statis paket dan ABI lokal | ABI resmi | Boot dan fungsi 165SP09 |
|---|---|---|---|---|
| Standar | M4 20261222-1745 UTC, MD5 `187adb8e72e028d8e8058daecb9a8be5` | Lulus, 8/8 lokal | NOT RUN | NOT RUN |
| KernelSU | M4 20261222-1745 UTC, MD5 `27a711a369b84f8e24e27f75cb2f5496` | Lulus, 8/8 lokal | NOT RUN | NOT RUN |

SHA-256 masing-masing image 64 MiB berikut ini.

- Standar `e69bd27c480ecfa3860905374e5c5b0df0ba62e97e8777e24d4c6334f2d67439`
- KernelSU `8f7f8ade6c347263f500e851192bf72702e01cefc99b9be80b422750c227ee23`

Pemeriksaan paket mencakup 22.839 simbol, tanpa simbol yang gagal
diresolusi atau CRC berbeda. Pemindai KCFI mencocokkan 89 pasangan
tanpa selisih. Probe `trans_sched.ko` dan `ufs-mediatek-mod.ko`
belum dapat dipasangkan. Log kompilasi masih memuat peringatan
prototipe dan format. Pembanding stock untuk pin ini tidak tersedia.
Pembandingan Gerrit PS6 dan uji perangkat belum dijalankan.

M5 lokal lulus untuk 3.968 simbol tanpa perubahan CRC atau impor
di luar KMI lokal. Hasil `stgdiff` dan SHA-256 dump kandidat identik
dengan [tahap 1 dan 2](#build-lokal-kbuild-tahap-1-dan-2).
Build dan audit pada VM 4 vCPU memerlukan 3.013 detik, termasuk
1.220 detik untuk GKI, 269 detik persiapan, 1.071 detik modul,
179 detik pengemasan dan 253 detik audit lokal.

## Build CI Droidspaces sebelum integrasi Kbuild

Manifest `6ef257b2acbe`, common `82c5d92de595`, device dan vendor sama.

| Varian | Paket dan hash image | Audit statis paket dan ABI lokal | ABI resmi | Boot dan fungsi 165SP09 |
|---|---|---|---|---|
| Standar | `boot-x6871-rama982-7.3.5-20261222-1300.img`; [hash](#build-droidspaces) | **8/8 lokal** | NOT RUN | Belum terverifikasi |
| KernelSU | `boot-x6871-rama982-7.3.5-20261222-1300-ksu.img`; [hash](#build-droidspaces) | **8/8 lokal** | NOT RUN | Belum terverifikasi |

Build dan audit paket pada pin di atas selesai 22 Desember 2026. Rincian
artefak, hasil audit dan batasnya ada di
[riwayat validasi](#build-droidspaces).

Bukti yang tersedia pada pin device ini mencakup [objek dan simulasi GPUEB](drivers.md#gpu-thermal-dan-scheduler-sp096).
[Build SLUB yang diaudit](#build-slub-sebelum-perubahan-gpueb)
memakai `common` `746297545a17` dan vendor yang sama, tetapi device `912b8ade7cb8`.
[Log boot SLUB](#boot-pin-slub) menunjukkan `sys.boot_completed=1` pada
slot `_a` tanpa hash image terpasang atau bukti firmware target.
[KernelSU yang dicocokkan dengan boot_a](#vintf-android-16-dan-17)
berasal dari uji VINTF Android 16 DSU dan 17 di luar target.

## Build lokal Kbuild tahap 1 dan 2

Acuan build lokal pada 22 Desember 2026, manifest `6ef257b2acbe`,
common `82c5d92de595`, device dan vendor sama, dengan
[dua patch Kbuild](../../../../profiles/7.3/patches/single-boot/README.md#4-optimasi-kbuild-di-lab-73).

| Varian | Paket dan hash image | Audit statis paket dan ABI lokal | ABI resmi | Boot dan fungsi 165SP09 |
|---|---|---|---|---|
| Standar | M4 20261222-1335 UTC, MD5 `5916b728835c907ba7aee5fd4f4b82b4` | Lulus, 8/8 lokal | NOT RUN | NOT RUN |
| KernelSU | M4 20261222-1335 UTC, MD5 `a4a003287a01ae08a5a363cb9fefda83` | Lulus, 8/8 lokal | NOT RUN | NOT RUN |

Kedua image eksperimen memakai kernel dan 503 modul yang sama. Jangan flash
atau rilis keluaran M4. SHA-256 masing-masing image 64 MiB berikut ini.

- Standar `93c1cf828f020b77ce604ef659fb1d8b678d53b3f3b61011d75c950e2c334937`
- KernelSU `34f592cee1675d2c537c2f47ad4dbab6373ed2a30273fe113141b49bfb33493a`

Audit M5 mencakup 3.968 simbol lokal, tanpa CRC berbeda atau impor di
luar KMI lokal. Pemindai KCFI memeriksa 89 pasangan tanpa selisih.
Ia tidak dapat memasangkan probe pada `trans_sched.ko` dan
`ufs-mediatek-mod.ko`. Pembanding stock dan dump STG build sebelumnya
tidak tersedia. Perbandingan lintas build dengan `stgdiff`, Gerrit PS6,
ABI resmi AOSP dan uji perangkat belum dijalankan.

## Build Droidspaces

Build CI Single Boot 4 KiB `full` `notrim` untuk target 165SP09 pada
manifest `6ef257b2acbe` selesai 22 Desember 2026 pukul 13.08 UTC
(mulai 12.15 UTC). Pin: common `82c5d92de595`, device `84a61e72529f`,
vendor `25ed5c2709f4`.

| Verifikasi | Hasil |
|---|---|
| Build kernel dan modul | Release `7.3.5-android18-0-g82c5d92de595-x6871-rama982-4k`; 415 modul dalam urutan dependensi, 503 modul dalam paket; `.buildinfo` mencatat `kernel_dirty_files=0` dan `vendor_dirty_files=0`. Build ID belum dicatat. |
| Audit statis | Struktur privat dan header lulus (7 diperiksa, 0 pelanggaran; 110 entri `ack_headers.bzl`, 0 hilang). KCFI M3: 91 pasangan, 7 nama tidak berpasangan, 0 mismatch; pemindaian KCFI M5: 89 pasangan, 2 nama tidak berpasangan, 0 mismatch. |
| ABI lokal | **8/8 lokal** lulus: `crc 0`, `non_kmi 0`. Tiga simbol (`init_user_ns`, `make_kgid`, `make_kuid`) untuk 6 modul ditambahkan ke [daftar izin](../../ABI.md#abi-lokal-x6871) sebelum audit. ABI resmi AOSP **NOT RUN**. |
| Pembanding STG | Belum dijalankan; runner CI tidak membawa `previous.stg`. Pembanding ekspor GKI stock juga tidak tersedia untuk pin ini. |
| Batas uji | Belum ada boot, uji fungsi atau pemeriksaan pada perangkat dengan firmware 165SP09. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-x6871-rama982-7.3.5-20261222-1300.img` | 67.108.864 | `749abd25e5fad0ad7df3b8b661647345` | `708ffa23b7c6defba6123a16585b6ca726a75f76ffb83e5108d3cb11b83aef22` |
| `boot-x6871-rama982-7.3.5-20261222-1300-ksu.img` | 67.108.864 | `9d47d6ff7fe2a371b8bfafc2da2c38a9` | `9cbbe236d1f27c78a5cef41ba3fa61c2dd3204667dfd60a5af1e972f9f27c6e6` |

## Build SLUB sebelum perubahan GPUEB

Pada `common` `746297545a17`, tahap pertama memuat 15 commit hingga
EEVDF dan tahap 2A menambahkan SLUB. Lihat [urutan pin](../../STATUS.md#fork-common).

| Verifikasi | Hasil |
|---|---|
| Tahap pertama | Kbuild ARM64 dengan `gki_defconfig` berhasil mengompilasi `vmscan.o`, `swapfile.o`, `memcontrol.o`, `page_counter.o`, `shmem.o` dan `fair.o`. Uji host alokator swap lulus dengan dan tanpa reserve. |
| Tahap 2A | Kbuild ARM64 berhasil mengompilasi `mm/slub.o` dan `lib/maple_tree.o`. Checkpatch memberi satu peringatan tentang `data_race()` tanpa komentar pada patch upstream. |
| Kedua tahap | Metadata ACK dan patch-id cocok. Verifikasi pin 52 proyek, penerapan empat patch Single Boot di indeks serta 33 tes manifest dan Single Boot lulus pada tiap tahap. |
| Build SLUB | Alur reuse dengan 32 job selesai dalam 1012 detik. `M3.refresh` memakai lab `3d371e68b635` secara inkremental. |
| ABI SLUB | Audit lokal **8/8**. Daftar CRC dan non-KMI kosong. `stgdiff` identik dengan build sebelumnya. ABI resmi AOSP **NOT RUN**. |

Build SLUB di atas memasangkan [device `912b8ade7cb8`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/912b8ade7cb89c3297c5c367d98a7696337704d4)
dan vendor `25ed5c2709f4`.

## Boot pin SLUB

Log kernel mencakup detik 5,726 hingga 74,907. Rilis yang berjalan
cocok dengan pin SLUB. Android menyelesaikan boot, memproses VINTF
tanpa SIGABRT pada `system_server` dan mengaktifkan swap zram.

```text
[   12.943569] [I][1223:1223][zn-daemon64]:Kernel: 7.3.5-android18-0-g746297545a17-x6871-rama982-4k aarch64
[   32.714176] init: processing action (sys.boot_completed=1) from (/system/etc/init/hw/init.rc:1386)
[   32.907210] nomount: boot completed safely.
[   33.616153] Adding 7614168k swap on /dev/block/zram0.  Priority:-1 extents:1 across:7614168k SS
```

**Firmware slot aktif belum terkonfirmasi.** Log menunjukkan slot `_a`.
Android menimpa ID 155SP20 dengan ID Android 17. Kedua nilai ini
tidak membuktikan [identitas firmware stock 165SP09](../../firmware/165SP09/README.md#identitas-firmware).
Nomor rilis kernel juga tidak mengidentifikasi hash image yang terpasang.

```text
[    8.844467] tkv proc [ro.build.display.id]: [X6871-16.3.0.155SP20(OP008PF001AZ)]
[    8.846250] init: Overriding previous property 'ro.build.display.id':'X6871-16.3.0.155SP20(OP008PF001AZ)' with new value 'X6871-17.0.0.103(IN001PF001AZ)'
[   17.094823] init: processing action (ro.boot.slot_suffix=_a) from (/vendor/etc/init/hw/init.mt6895.rc:1005)
```

Selama rentang ini tidak ditemukan laporan kerusakan SLUB, kegagalan
alokasi halaman, OOM, panic atau Oops. Satu `Call trace` muncul saat
menunggu Bluetooth menyala. Kalibrasi Bluetooth kemudian berhasil.

```text
[   18.117102] conninfra@(opfunc_pre_cal:670) [pre_cal] BT pwr_on callback is not back
[   18.504931] conninfra@(opfunc_pre_cal:692) [pre_cal] driver [BT] calibration success, ret=[0]
```

Log singkat ini belum mengukur performa SLUB atau stabilitas di bawah
tekanan memori. Suspend/resume, reboot paksa dan uji fungsi subsistem
masih perlu diuji pada pin ini.

## Uji relink M3

[Relink dari objek M3](../../../archive/7.3/bazel/MANUAL.md#uji-relink-dari-objek-m3) menjadi alur
bawaan Single Boot. [Uji awal](../../../archive/7.3/BUILD-RELINK.md#uji-relink-m3)
mencakup simulasi Kbuild dan build penuh pada `fe7273286`. Lihat juga
[hasil sebelum seri Linux 7.4 dan riwayat swap](../../../archive/7.3/STATUS-HISTORY.md).

## Satu direktori output

[Iterasi EEVDF ke SLUB](#build-slub-sebelum-perubahan-gpueb) mempertahankan lab M3. Rincian
[pengujian awal satu direktori](../../../archive/7.3/BUILD-RELINK.md#satu-direktori-output)
mencakup pemulihan setelah build terputus dan penolakan output asing.

## Build di server sementara

[Simulasi 4 CPU dan RAM 8 GiB](../../../archive/7.3/BUILD-RELINK.md#build-di-server-sementara)
selesai dalam 6119 detik pada basis AOSP `01edf3f5566f`. Durasi pada
pin SLUB dengan batas sumber daya yang sama belum diukur.

## VINTF Android 16 dan 17

[Bootloop saat verifikasi VINTF](../boot.md#bootloop-vintf-android-16)
pada rilis `7.3.5-android18-0-g01edf3f5566f-x6871-rama982-4k`.
Setelah patch `e6ea571`, kedua sistem mencapai `sys.boot_completed=1`
pada slot `_a`. **Uji ini tidak meluluskan target 165SP09.**

- Android 16 DSU (SDK 36) memproses matriks VINTF dan menerima
  `BOOT_COMPLETED`. PID `system_server` tetap 1782 sampai permintaan
  kembali ke sistem normal. Tidak ada SIGABRT VINTF. Proses `adbd`
  sempat abort saat mengatur konteks SELinux, lalu aktif lagi dengan
  PID 1555. Penyebab kegagalan awal ADB belum diperiksa.
- Android 17 (SDK 37) kembali ke sistem normal dengan PID
  `system_server` 2187. Parameter kompatibilitas aktif. SHA-256
  `boot_a` cocok dengan salinan KernelSU di bawah. Hash partisi
  diperiksa setelah kembali dari DSU.
- `check-preinstall.py --device` menolak ID build
  `X6765-17.0.0.103(IN001PF001AZ)`. Properti perangkat menyebut
  `Infinix-X6871`. Incremental pada `/vendor/build.prop` adalah
  `301550100`, berbeda dari target `301650065`.

Bukti Android 16 DSU dan permintaan reboot dari notifikasi DSU

```text
12-20 22:14:56.858  1782  1930 I system_server: getDeviceCompatibilityMatrix: Successfully processed VINTF information
12-20 22:15:13.024  2788  2788 I extservices: AdServices files cleanup receiver received BOOT_COMPLETED broadcast for user 0
12-20 22:15:38.878  3369  3369 D DynamicSystemInstallationService: onStartCommand(): action=com.android.dynsystem.ACTION_REBOOT_TO_NORMAL
```

Bukti kernel saat boot Android 17

```text
[   27.603498] single_boot: VINTF compat release 7.3.5+android18-0-g01edf3f5566f-x6871-rama982-4k
```

| Pemeriksaan | Hasil |
|---|---|
| Sebelum patch | 14 SIGABRT pada `system_server` dengan target SDK 36 pada pustaka framework. Fingerprint menyebut Android 17. Pada boot pembanding, ADB melaporkan SDK sistem 37, rilis kernel sama dan `sys.boot_completed=1`. Hash kedua image tidak diketahui. |
| Parser | `libkver` Android 16 di `132cba8d2b27` membaca GKI 18 dari rilis asli dan menolak format dengan pemisah `+`. Jalur numerik dari `libvintf` di `2ef218d3586b` menghasilkan `7.3.5` pada simulasi host. |
| [Uji host](https://github.com/ramabondanp/x6871-kernel-manifest/blob/53a2a6e78af2130967f01aa4fbcaad0c9c4f023f/docs/7.3/validation/boot.md#uji-host-vintf) | GCC dan Clang lulus 32 kombinasi sakelar, UID, proses, thread dan rilis pada fungsi M4. Seluruh 149 tes manifest lulus. |
| Basis | [Build tabel swap](../../../archive/7.3/STATUS-HISTORY.md#tabel-swap) lulus 8/8. Hanya `kernel/sys.c` berubah di M4. Pin, seri M3, kunci dan konfigurasi tetap sama kecuali jalur initramfs. Dari 503 modul, hanya `single_boot_dlkm.ko` berbeda. Salinan pembanding identik setelah menghapus informasi debug dan Build ID. |
| Audit | **8/8 lokal**, `stgdiff` identik, CRC cocok, 90 tanda tangan GKI valid. Struktur privat dan header lulus. KCFI memeriksa 90 pasangan tanpa mismatch, dua nama tidak berpasangan. UAPI arm64 cocok dengan 6.18 untuk 119 perintah, 124 layout dan flag Binder. Uji host inisialisasi, penundaan Binder dan pemuatan firmware lulus. |
| Batas uji | [Satu build untuk uji lokal](../../build/README.md#uji-lokal-dengan-satu-build). Build independen dihentikan saat link modul dan tidak dipakai. ABI resmi AOSP **NOT RUN**. Uji fungsi, stabilitas dan pembanding dengan mode dimatikan belum dijalankan. |

Build ID `422939385fd8081e250c9c0ccee1ba7e3c9b0802`. Kedua salinan
ekspor berukuran 64 MiB. Hash ini hanya mengidentifikasi paket VINTF
lama. Ikuti [syarat pemasangan](../../firmware/165SP09/README.md#sebelum-memasang) untuk
kandidat baru.

| Salinan ekspor | Status | MD5 | SHA-256 |
|---|---|---|---|
| `boot-x6871-rama982-7.3.5-20261220-1456.img` | Standar, boot belum diuji | `631a141abf495097f8f005af731d14ce` | `b25e208ce1696a09e6768139c24699a982b54df5c8a3f82a963f48997879b72d` |
| `boot-x6871-rama982-7.3.5-20261220-1456-ksu.img` | KernelSU boot Android 16 DSU dan 17 di luar target | `998c325d87386310c46ab0fb39657c62` | `9ffdaa8ef8eb40db2f19598ccd3f63dac80f2e799408c28668a565356efb7077` |

## Tindak lanjut SP09 sebelum integrasi

- Device `e30c459ff84e` membatalkan registrasi parsial dan melepas listener
  Transsion. `f69b639eff8f` menyiapkan work baterai lebih awal dan membatalkannya
  setelah notifier dilepas. Uji host mencakup delapan kegagalan alokasi,
  dua pemilik, registrasi ulang dan notifikasi terakhir saat cleanup.
- Device `bae3439a6374` menangani error pointer CMDQ di enam jalur kontrol
  display dan memulihkan daya sementara AOD ketika alokasi gagal.
  `dfe6b0d55dd4` menambahkan tahap trace MML sebelum lock commit.
  Perilaku timeout, ESD dan Iris PQ tetap sama.
- Pemeriksaan pra-instalasi mencocokkan ID build lengkap. Uji negatif
  mencakup awalan versi dan model yang berbeda dalam ID build.
- Sebanyak 146 tes unit lulus. Uji host GCC dan Clang lulus untuk TCPC, kamera, DRM PM, panel,
  fence dan JPEG. Pemeriksaan jalur galat CMDQ dan urutan trace bersifat
  statis. Build dan audit ABI lokal sudah dijalankan pada pin ini; boot
  dan fungsi perangkat belum diuji. Hasil audit dan checksum di bawah
  berlaku per pin masing-masing.

## Build TCPC dan trace MML SP09.8

| Pemeriksaan | Hasil |
|---|---|
| Build `full` | Build inkremental lulus dengan release `7.3.5-android18-0-g01edf3f5566f-rama982-4k`, device `dfe6b0d55dd4`, vendor `25ed5c2709f4`. |
| Audit lokal | **8/8 lokal** lulus; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Paket | `SHA256SUMS` lulus untuk kedua varian Single Boot target 165SP09; `.buildinfo` mencatat `kernel_dirty_files=0` dan `vendor_dirty_files=0`. |
| Batas | Boot, uji perangkat dan ABI resmi 8/8 belum dijalankan. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-single-7.3-experimental-rama982.img` | 67.108.864 | `7b87b411f82d5360191d19b256f99fb3` | `2dffe2f42e2a377c0ebae486aa85aaa6e671096e0d89f595f5e76d3c952ca4f4` |
| `boot-single-7.3-experimental-rama982-kernelsu.img` | 67.108.864 | `38d9dfc4a86df0873e7d676d17dcf473` | `677862e783323f29e620b9628a9d48f1b4a6acae763620a285886d3f69179e1c` |
| `Image.lz4` | 46.652.056 | — | `822dda2a0a09042a5f52f9554aadcaf0fe9eff2b754ee5d578d608b2de9d3ac0` |

## Kontrol SP09.2

Kontrol dibangun di lab, work dan audit baru dengan pin device
`e2fb7da0b724`, vendor `25ed5c2709f4`, common `01edf3f5566f`, target
165SP09 dan seri patch yang sama. Tidak ada perubahan perilaku driver
pada kontrol ini.

| Pemeriksaan | Hasil |
|---|---|
| Build `full` | Release `7.3.5-android18-0-g01edf3f5566f-rama982-4k`, 453 objek OOT AArch64 (426 nama unik daftar X6871), 503 modul dalam urutan muat: 165 awal + trigger, 215 recovery, 317 batch dan 17 pasca-vendor. |
| Audit lokal | **8/8 lokal** lulus. Struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Uji host | `check-init`, `check-defer`, `check-firmware`, `check-display` (GCC/Clang), `check-tcpc-camera` (GCC/Clang), `check-fence` dan `check-scheduler` lulus. |
| Paket | `.buildinfo` mencatat target 165SP09, `TARGET-FIRMWARE.txt` ada dan `sha256sum -c SHA256SUMS` lulus. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-single-7.3-experimental-rama982.img` | 67.108.864 | `83c9313191a11af68daa6a00fe227c53` | `2e9fb244a11208fb7dd3c4d4b7cc5747d5bbb1a85b2aea4324392f65ee79ea1b` |
| `boot-single-7.3-experimental-rama982-kernelsu.img` | 67.108.864 | `437fc6f59475d8911e10688cbf7aff01` | `47c7ff7fb0101b91e6b5dd1fb8362453ed99b799dbfd9d66aab632867caafda9` |
| `Image` | 70.324.736 | — | `416ca38d2e4b509ef86e1f29be59b4aa3c97cf4d28690efad6eff52159911899` |
| `Image.lz4` | 46.656.397 | — | `2660b4ebcdae3fcf32ace02032bacbcf24732b071acb97ca1b418a786a6cb822` |

Boot pada 165SP09, audit statis pasca-boot dan kandidat perangkat belum
dijalankan. Image kontrol tetap terisolasi untuk pemeriksaan lokal; jangan
flash atau merilisnya sebagai kandidat terverifikasi.
