<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Riwayat validasi X6871 7.3

[Kandidat aktif](../STATUS.md) · [Keputusan repositori](../PLAN.md) · [Arsip bringup](../../archive/7.3/BRINGUP-PLAN.md)

Gunakan urutan pin, varian, slot dan hash untuk memilih pembanding.
Tiap rekaman memiliki cakupan sendiri. Pengujian build terdahulu tidak
meluluskan penggantian `common` atau modul di kemudian hari.

| Rekaman | Bagian |
|---|---|
| Build 7.3.6 | [Sebelum rebase](#build-736-sebelum-rebase) |
| Build Kbuild 7.3.5 | [Tahap 3B](#build-lokal-kbuild-tahap-3b), [tahap 3A](#build-lokal-kbuild-tahap-3a), [tahap 1 dan 2](#build-lokal-kbuild-tahap-1-dan-2) |
| Build dan boot lain | [Droidspaces](#build-droidspaces), [SLUB](#build-slub-sebelum-perubahan-gpueb), [boot SLUB](#boot-pin-slub), [VINTF](#vintf-android-16-dan-17), [SP09.8](#build-tcpc-dan-trace-mml-sp098), [kontrol SP09.2](#kontrol-sp092) |
| Daya dan kamera | [TCPC SP09.3](#tcpc-dan-pengisian-sp093), [JPEG SP09.5](#jpeg-kamera-dan-flash-sp095), [MT6375 dan suhu](#mt6375-dan-suhu-kamera) |
| Display | [DRM SP09.4](#penantian-daya-drm-sp094), [present fence](#present-fence-drm-v1), [panel](#panel-rm69220), [mode awal](#mode-awal-dan-dimming), [AOD](#riwayat-aod) |
| GPU, scheduler dan boot | [SP09.6](#gpu-thermal-dan-scheduler-sp096), [Transsion UX](#transsion-ux), [SP09.7](#boot-penyimpanan-dan-konektivitas-sp097) |

Pada build Kbuild dan Droidspaces, "device dan vendor sama" berarti
device `84a61e72529f` dan vendor `25ed5c2709f4`. [Pengukuran waktu Kbuild](../subsystems/kbuild.md#pengukuran-optimasi-kbuild)
tersimpan di halaman subsistem.

## Build 7.3.6 sebelum rebase

### Riwayat sebelum rebase

Kedua image M4 64 MiB sebelumnya menggunakan pin lama, empat patch Single Boot
dan kernel `7.3.6-android18-0-g2857b67c4e63-x6871-rama982-4k`.
Jangan flash atau rilis keluaran M4.

### Urutan gamma DRM v1

Paket M4 `20261223-1104` UTC memuat
[urutan gamma 12-bit SP09](../subsystems/display.md#urutan-gamma-12-bit).
Dibandingkan dengan paket `20261223-0227` pada device `84a61e72529f`,
hanya hash `mediatek_drm_v1.ko` dalam daftar modul yang berubah.
Bagian `.text` hasil kompilasi cocok dengan salinan di ramdisk.
Urutan dan mask CMDQ cocok dengan SP09 pada kedua jalur yang diperiksa.
Uji host gamma, panel, manajemen daya DRM dan present fence lulus.

Kedua varian lulus audit statis dan ABI lokal 8/8. Tidak ada selisih
CRC. Kedua dump STG identik dengan paket sebelumnya. Audit ABI resmi
AOSP, boot dan uji warna di perangkat belum dijalankan.
[DISP-006](../subsystems/display.md#disp-006) tetap terbuka.

| Salinan ekspor | MD5 | SHA-256 |
|---|---|---|
| `boot-x6871-rama982-7.3.6-20261223-1104.img` | `6cdb378d2682984a3e5939aad741abfd` | `d6139f931a6cff75f8987494a5e8001f089e9d946b7666b1bca6b059db7a1a95` |
| `boot-x6871-rama982-7.3.6-20261223-1104-ksu.img` | `620846b7079a4f56fe06b25e3bea34cc` | `6f924a46faac2daa1ebb8c5e7d4cb595673601a1bb0d2770deaa79681b7d11e8` |

### Audit ELF tahap 4A

Audit ulang paket M4 `20261223-0227` UTC lulus 8/8 lokal tanpa tool STG.
CRC dan penyedia 18.119 ekspor dari `vmlinux` dan 132 modul GKI cocok
dengan `Module.symvers`. Seluruh 3.972 CRC dalam cakupan lokal cocok
dengan hasil [diagnostik STG](../build/audit.md#diagnostik-stg). Kedua
dump STG identik dengan acuan sebelumnya. SHA-256 image standar dan
KernelSU tetap sama.

Di VM, M5 memerlukan 87,7 dan 52,2 detik pada dua pengujian tanpa STG
serta 285,4 detik dengan diagnostik STG. Ketiganya menggunakan hasil
kompilasi yang sama. Verifikasi tahap ini belum mencakup clean build
GitHub Actions, audit ABI resmi AOSP atau uji boot ulang.

### Integrasi KernelSU pada M4

Pada 20261223-0227 UTC, pengemasan lokal memakai kembali kernel M4
dan membangun ulang KernelSU dari `803701fe8f6f89320c598dad5fdf0525e3700efc`.
[Pemeriksaan layout BTF](../build/manual.md#modul-kernelsu) mencocokkan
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

Bukti yang tersedia pada pin device ini mencakup [objek dan simulasi GPUEB](#gpu-thermal-dan-scheduler-sp096).
[Build SLUB yang diaudit](#build-slub-sebelum-perubahan-gpueb)
memakai `common` `746297545a17` dan vendor yang sama, tetapi device `912b8ade7cb8`.
[Log boot SLUB](#boot-pin-slub) menunjukkan `sys.boot_completed=1` pada
slot `_a` tanpa hash image terpasang atau bukti firmware target.
[KernelSU yang dicocokkan dengan boot_a](#vintf-android-16-dan-17)
berasal dari uji VINTF Android 16 DSU dan 17 di luar target.

## Build lokal Kbuild tahap 1 dan 2

Acuan build lokal pada 22 Desember 2026, manifest `6ef257b2acbe`,
common `82c5d92de595`, device dan vendor sama, dengan
[dua patch Kbuild](../../../experiment/7.3/patches/single-boot/README.md#5-optimasi-kbuild-di-lab-73).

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
| ABI lokal | **8/8 lokal** lulus: `crc 0`, `non_kmi 0`. Tiga simbol (`init_user_ns`, `make_kgid`, `make_kuid`) untuk 6 modul ditambahkan ke [daftar izin](../ABI.md#abi-lokal-x6871) sebelum audit. ABI resmi AOSP **NOT RUN**. |
| Pembanding STG | Belum dijalankan; runner CI tidak membawa `previous.stg`. Pembanding ekspor GKI stock juga tidak tersedia untuk pin ini. |
| Batas uji | Belum ada boot, uji fungsi atau pemeriksaan pada perangkat dengan firmware 165SP09. |

| Artefak | Byte | MD5 | SHA-256 |
|---|---:|---|---|
| `boot-x6871-rama982-7.3.5-20261222-1300.img` | 67.108.864 | `749abd25e5fad0ad7df3b8b661647345` | `708ffa23b7c6defba6123a16585b6ca726a75f76ffb83e5108d3cb11b83aef22` |
| `boot-x6871-rama982-7.3.5-20261222-1300-ksu.img` | 67.108.864 | `9d47d6ff7fe2a371b8bfafc2da2c38a9` | `9cbbe236d1f27c78a5cef41ba3fa61c2dd3204667dfd60a5af1e972f9f27c6e6` |

## Build SLUB sebelum perubahan GPUEB

Pada `common` `746297545a17`, tahap pertama memuat 15 commit hingga
EEVDF dan tahap 2A menambahkan SLUB. Lihat [urutan pin](../STATUS.md#fork-common).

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
tidak membuktikan [identitas firmware stock 165SP09](../firmware/165SP09/README.md#identitas-firmware).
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

[Relink dari objek M3](../build/manual.md#uji-relink-dari-objek-m3) menjadi alur
bawaan Single Boot. [Uji awal](../../archive/7.3/BUILD-RELINK.md#uji-relink-m3)
mencakup simulasi Kbuild dan build penuh pada `fe7273286`. Lihat juga
[hasil sebelum seri Linux 7.4 dan riwayat swap](../../archive/7.3/STATUS-HISTORY.md).

## Satu direktori output

[Iterasi EEVDF ke SLUB](#build-slub-sebelum-perubahan-gpueb) mempertahankan lab M3. Rincian
[pengujian awal satu direktori](../../archive/7.3/BUILD-RELINK.md#satu-direktori-output)
mencakup pemulihan setelah build terputus dan penolakan output asing.

## Build di server sementara

[Simulasi 4 CPU dan RAM 8 GiB](../../archive/7.3/BUILD-RELINK.md#build-di-server-sementara)
selesai dalam 6119 detik pada basis AOSP `01edf3f5566f`. Durasi pada
pin SLUB dengan batas sumber daya yang sama belum diukur.

## VINTF Android 16 dan 17

[Bootloop saat verifikasi VINTF](boot.md#bootloop-vintf-android-16)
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
| [Uji host](boot.md#uji-host-vintf) | GCC dan Clang lulus 32 kombinasi sakelar, UID, proses, thread dan rilis pada fungsi M4. Seluruh 149 tes manifest lulus. |
| Basis | [Build tabel swap](../../archive/7.3/STATUS-HISTORY.md#tabel-swap) lulus 8/8. Hanya `kernel/sys.c` berubah di M4. Pin, seri M3, kunci dan konfigurasi tetap sama kecuali jalur initramfs. Dari 503 modul, hanya `single_boot_dlkm.ko` berbeda. Salinan pembanding identik setelah menghapus informasi debug dan Build ID. |
| Audit | **8/8 lokal**, `stgdiff` identik, CRC cocok, 90 tanda tangan GKI valid. Struktur privat dan header lulus. KCFI memeriksa 90 pasangan tanpa mismatch, dua nama tidak berpasangan. UAPI arm64 cocok dengan 6.18 untuk 119 perintah, 124 layout dan flag Binder. Uji host inisialisasi, penundaan Binder dan pemuatan firmware lulus. |
| Batas uji | [Satu build untuk uji lokal](../build/README.md#uji-lokal-dengan-satu-build). Build independen dihentikan saat link modul dan tidak dipakai. ABI resmi AOSP **NOT RUN**. Uji fungsi, stabilitas dan pembanding dengan mode dimatikan belum dijalankan. |

Build ID `422939385fd8081e250c9c0ccee1ba7e3c9b0802`. Kedua salinan
ekspor berukuran 64 MiB. Hash ini hanya mengidentifikasi paket VINTF
lama. Ikuti [syarat pemasangan](../firmware/165SP09/README.md#sebelum-memasang) untuk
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

## Mode awal dan dimming

Pada device `f6ac8a4c6c9f`, [seri inisialisasi panel](../subsystems/display.md#disp-007)
menyediakan nama panel dan kontrol dimming untuk Android serta memilih
mode awal. [Pergeseran gambar saat pengisian](../subsystems/display.md#disp-005)
dan [warna hijau saat redup](../subsystems/display.md#disp-006) belum
terverifikasi pada revisi ini.

| Pemeriksaan | Hasil pada `f6ac8a4c6c9f` |
|---|---|
| [Simulasi panel](../subsystems/display.md#uji-host-panel-rm69220) | GCC, Clang, ASan dan UBSan lulus. Uji mencakup 5.120 level, AOD, FOD, urutan bangun, sysfs, notifikasi dan pemilihan mode awal. Hash 126 entri dan 504 pasangan alpha cocok dengan SP09. |
| Permintaan saat pengiriman | Simulasi menyisipkan permintaan baru saat mengirim perintah dimming. Permintaan tetap tersedia pada pembaruan berikutnya. Uji ini tidak menjalankan dua thread kernel. |
| Regresi | 124 tes manifest serta pemeriksaan struktur privat dan header lulus. |
| Batas uji | Belum ada build kernel atau modul, audit KCFI dan ABI, boot atau pengukuran pada perangkat untuk pin ini. |

## Riwayat AOD

Device `aae55a8d79be` memulihkan [kecerahan khusus AOD](../subsystems/display.md#disp-004).
Uji host GCC, Clang, ASan dan UBSan lulus untuk format sysfs SP20
`lcm_doze_backlight:3;5;7;27;`, kegagalan pendaftaran dan pemilihan
callback. Pada simulasi bangun lebih awal, CRTC sudah keluar doze
sementara DSI masih dalam doze. Urutan aktual dan kecerahan fisik belum
diukur pada perangkat.

Perbaikan sebelumnya masuk pada device `381cd3a9ec01`. Perubahan sejak
`f98ab99b6b96` memulihkan pengiriman kecerahan lewat jalur LED saat
doze. Urutan daya, RDIS, pengaturan Iris dan kurva kecerahan tetap.

Pengujian callback di host mereproduksi [regresi AOD dan saat bangun](../subsystems/display.md#disp-003).
Tabel menunjukkan kode DCS `0x51` untuk input AOD 12 dan input bangun 1062.

| Revisi device | AOD | Bangun sebelum keluar doze | Bangun setelah keluar doze |
|---|---:|---:|---:|
| `e81d080fd843`, `d55340632481`, `27404ca58ddd` | 10 | 911 | 911 |
| `179af7855857`, `f98ab99b6b96` | Tidak dikirim | Tidak dikirim | 862 |
| `381cd3a9ec01` | 13 | 862 | 862 |
| `aae55a8d79be` | 62 | 862 | 862 |

| Pemeriksaan | Hasil pada revisi panel `aae55a8d79be` |
|---|---|
| Persiapan | `prepare-full.sh` lulus di lab baru. Pin 52 proyek cocok, commit dan tree modul sesuai, seri common dapat dipasang dan dilepas. |
| [Uji panel di host](../subsystems/display.md#uji-host-panel-rm69220) | Lulus untuk kedua urutan saat bangun, termasuk bangun setelah FOD, 5.120 input kecerahan dan alpha FOD, ambang AOD, peredupan, simulasi regulator dan RDIS. Hash 126 entri inisialisasi serta 504 pasangan alpha cocok dengan SP20. Urutan DSI dan Iris diperiksa di sumber. |
| [Paralelisme M3](../build/README.md#paralelisme-m3) | Uji host dengan simulasi Kbuild mencakup pembagian job, urutan tahap, kegagalan, audit terpisah dan kompatibilitas lab sebelumnya. Durasi build kernel belum diukur. |
| Regresi | Seluruh 124 tes manifest lulus, termasuk 88 tes profil 7.3. Uji host Binder, firmware dan inisialisasi serta pemeriksaan struktur privat dan header lulus. |
| Integrasi | Build kernel dan modul, audit artefak, KCFI, ABI lokal 8/8, ABI resmi, boot dan pengujian perangkat belum dijalankan. |

Uji host tidak mengukur tegangan atau respons layar. Penyebab
[garis dan gambar bergerak](../subsystems/display.md#disp-005) masih
terbuka. Sebelum perubahan swap, pengguna melaporkan AOD kembali normal
dan gangguan gambar belum berulang. Log 7.3.5 mencatat enam kali masuk
doze dengan level 12 dipetakan ke 13, autentikasi FOD dan layar kembali
`ON`. Hash image dan revisi modul perangkat belum dicocokkan.

## TCPC dan pengisian SP09.3

Device `0dbc39ad6060` mempertahankan `explicit_contract` setelah
Source_Capabilities baru, membersihkan work, notifier baterai, thread,
workqueue dan wakeup TCPC sebelum `device_unregister`, serta melepas semua
port yang telah diakuisisi `rt_pd_manager_remove_helper`.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | **8/8 lokal** lulus untuk pin ini; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Uji host TCPC | `check-tcpc-lifecycle.py` lulus untuk GCC dan Clang: kontrak PD, cleanup idempoten, dan pelepasan parsial `rt_pd_manager`. `check-tcpc-camera.py` lulus untuk GCC dan Clang dengan tabel timer SP09. |
| DT dan PE5 | Verifikasi statis DT gabungan SP09 dan source: `dpm-caps` aktif, source PDO 5 V 0,5/2 A, policy `0x21`, tanpa flag FOD/DP lama; PE5 membaca 425/1200/45 dan sembilan baris FFC menghasilkan 425 mA pada rasio 2:1. Tidak ada perubahan DT atau source pengisian. |
| Batas | Lihat [bagian TCPC yang belum diport](../subsystems/charging.md#chg-002). Uji perangkat USB data, PD, OTG, cabut-pasang dan suspend/resume belum dijalankan. |

## Penantian daya DRM SP09.4

Device `e0b0dd249788` membatasi penantian `kernel_pm` tiga jalur DRM ke
10 detik, membatalkan commit sebelum akses register saat domain masih
suspend, melacak wakelock per CRTC, dan menggagalkan submit MML sebelum
alokasi. `drm_atomic_helper_unprepare_planes` masuk daftar izin lokal
lewat commit terpisah.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | Pemeriksaan lokal diulang pada pin ini dengan daftar izin baru dan lulus **8/8 lokal**; struktur privat, header, dan KCFI lulus. ABI resmi **NOT RUN**. |
| Uji host DRM | `check-drm-pm.py` lulus untuk GCC dan Clang: resume normal, terlambat, timeout, sinyal dan shutdown. `check-fence.py` lulus 12.288 frame dengan callback ganda, FIFO dan guard fence. |
| MML dan papan | Alias `mml_color0`/`mml_tdshp0`, jalur error CMDQ, dan kepemilikan hasil MML cocok dengan stock SP09. Panel `144hz_x6871` dan Goodix GT9916 dipertahankan; ukuran `ext_params` port berbeda dari stock dan tidak dicampur. |
| Batas | Penantian flush MML tanpa batas, jalur AOD di luar tiga fungsi, dan `poll_power_cnt` negatif tetap seperti stock/port. Uji perangkat dan pengukuran hang/glitch belum dijalankan. |

## JPEG, kamera dan flash SP09.5

Device `9ed2ae2f2889` memisahkan teardown core hybrid dan pelepasan
resource non-devm untuk JPEG, hanya melepas notifier/proc/IRQ yang
terdaftar, serta membersihkan probe gagal lewat satu jalur. Resource devm
tetap dikelola device core dan model IRQ probe-owned dipertahankan.

| Pemeriksaan | Hasil |
|---|---|
| Audit lokal | **8/8 lokal** lulus untuk pin ini; struktur privat, header, dan KCFI (90 pasangan, 0 mismatch) lulus. ABI resmi **NOT RUN**. |
| Uji host JPEG | `check-jpeg.py` lulus pada GCC dan Clang: probe gagal pada setiap tahap, shutdown saat core aktif, remove berulang, urutan teardown dan pelepasan resource, serta objek devm tidak dilepas. |
| Kamera, flash, CCU | DT `camera0` dan register suhu `0x013a` cocok dengan source; indeks flash SGM37864 SP09 cocok dengan DT setelah konversi; jalur CCU aman memakai `lib3a.ccu_dummy` dan SMC. Tidak ada perubahan source/DT. |
| Batas | Remove saat decode aktif, shutdown dan probe ulang di perangkat belum diuji. Referensi device larb masih disimpan seperti source lama. |

## GPU, thermal, dan scheduler SP09.6

Perbaikan GPUEB menyelaraskan tabel limiter dan frekuensi rata-rata
STACK dengan [firmware SP09](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/firmware/gpueb.img).
Kompilasi tiga objek wrapper ARM64 lulus dengan opsi ABI Transsion aktif
dan nonaktif. Pada konfigurasi aktif, 84 offset tabel limiter dan 50
offset status cocok dengan modul stock. Simulasi membaca 14 entri limiter
lulus. Pemeriksaan struktur privat dan header juga lulus.

Lihat [build dan audit lokal pin aktif](../STATUS.md#build-lokal-736).
ABI resmi, boot dan uji throttling GPU di perangkat belum diverifikasi.
Hasil audit awal SP09 tetap tercatat di bawah.

| Pemeriksaan | Hasil |
|---|---|
| Mali dan memtrack | `kbase_mmu_sync_pgd_cpu` ada di source; migrasi halaman dimatikan untuk kernel ≥6.18; CSF port lebih baru. `mtk_heap_debug` port memuat kprobe dan penanda EGL untuk memtrack. |
| Thermal | Empat profil `GameThermalEngineTypeList.xml` SP09 memakai jendela PCB 10 s, sampel 3 s dan callback 6 s; `thermal_policy_20/21` ada di firmware. Tidak ada perubahan zona atau batas proteksi di kernel. |
| Scheduler dan DVFS | `cpufreq_sugov_ext` memanggil `pd_util2freq` seperti SP09; integrasi D9 dipertahankan. `check-scheduler.sh` lulus untuk simbol scheduler, EAS+, CPUFreq dan layout `rq`. |
| Batas | Uji perangkat untuk GPU/firmware `mali_csffw.bin` SP09, `ged`/fault, TYPE thermal aktif, suhu PCB/frame/clock, memtrack dan kprobe belum dijalankan. |

## Boot, penyimpanan, dan konektivitas SP09.7

| Pemeriksaan | Hasil |
|---|---|
| Daftar muat | 503 modul di staging profil `full`; `modules.dep`, closure `modules.load`/recovery/batch/post-vendor dan `verify-single-boot.py` lulus. Tidak ada penyedia RPMB, UFS, blocktag, cqhci atau `mtk-mmc` yang hilang. |
| Selisih modul stock | [Keputusan integrasi SP09.7](../firmware/165SP09/MODULES.md#keputusan-integrasi-sp097) mencakup fork storage 6.12, telemetri Transsion, wrapper `fpsgo`/`game`/`task_turbo_v`, `exynos-hvm`, panel X6861/CL8/CL9 dan modul GKI lama. Modul padanan port memakai common 7.3 dan daftar GKI 7.3. |
| UFS | DT memakai `mediatek,mt8183-ufshci`, `disable-mcq`, `rtff-mtcmos`; PM QoS dan quirk `THGJFJT1E45BATP` tersedia di common 7.3. Fork storage stock tidak dimasukkan. |
| Firmware SOC7 | DT memilih `flavor-bin = "b"` sehingga varian Wi-Fi/Bluetooth/MCU `1b_1` dipakai. Firmware lengkap 165SP09 tetap wajib. |
| Batas | Model UFS aktual, transfer Wi-Fi/Bluetooth/GPS, panggilan/IMS dan konsumen modul GKI baru belum diuji perangkat. `exynos-hvm` dan panel X6861/CL8/CL9 sengaja dilewati. |

## Present fence DRM v1

Lihat [temuan pada jalur CMDQ](../subsystems/display.md#disp-001) dan
[panduan simulasi serta rekaman](../subsystems/display.md#uji-present-fence-drm-v1).
Device `ea9ac25ddfd1` mempertahankan prioritas worker dan urutan pelepasan fence.

| Pemeriksaan | Hasil |
|---|---|
| Antrean host | GCC dan Clang lulus. Enam thread produsen mengirim 24.576 callback untuk 12.288 frame pada tiga CRTC simulasi. Setiap frame menghasilkan satu entri dan satu permintaan wakeup. Urutan FIFO, indeks tidak valid dan kegagalan alokasi diuji. |
| Sanitizer | 50 putaran GCC dengan ASan dan UBSan lulus. Pengunci host memakai pthread. IRQ, waitqueue kernel dan waktu penyelesaian hardware tidak disimulasikan. |
| Integrasi | Lab baru memverifikasi 52 proyek, kedua pin modul dan pemasangan, pelepasan serta pemasangan ulang 16 patch common. Uji panel dan antrean lulus di lab. Pemeriksaan struktur privat, header dan 127 tes manifest lulus. |
| Perfetto | Konfigurasi 15 detik lolos parser protobuf. Trace Processor membaca field event sintetis melalui SQL panduan. |
| Batas | Belum ada build kernel atau modul, audit artefak, KCFI, ABI lokal 8/8, ABI resmi, boot atau rekaman perangkat setelah perubahan. Dampak pada jank dan transisi daya belum terukur. |

## Transsion UX

Hasil berikut memakai device `d611e334f727`.

Profil `full` memuat `trans_sched.ko` setelah `scheduler.ko`.
Lihat [cakupan port](../subsystems/scheduler.md#sched-001) dan
[cara mengulang simulasi](../subsystems/scheduler.md#simulasi-transsion-ux).

| Pemeriksaan | Hasil |
|---|---|
| Kebijakan UX | GCC dan Clang masing-masing cocok dalam 8.582 perbandingan per firmware dengan blok ARM64 stock 165SP09 dan 155SP20. Termasuk perubahan penanda, batas UID dan pemilihan tag penerima. |
| Driver di host | ASan dan UBSan lulus untuk 10 ioctl, VIP, proxy, pemakaian ulang PID dan 65 permintaan `SET_TARGET` yang sebelumnya gagal pada 23 TID. Simulasi mengulang urutan permintaan gagal dengan TID pengganti, tanpa meniru seluruh sesi HAL. |
| Binder di host | Callback diuji langsung untuk pengiriman, penerimaan, pelepasan, tag eksplisit, anggaran CPU, kegagalan alokasi dan transaksi lama setelah perubahan mode. RCU disimulasikan secara sinkron. |
| Objek ARM64 terpisah | Rust Binder, `ux.o`, `sched_main.o` dan `vip.o` dikompilasi di lab tanpa peringatan baru. ID KCFI pemanggil dan callback satu arah cocok (`0xe65b3a35`). CRC tracepoint lokal `0x57962c48`. |
| Integrasi sumber | `prepare-full.sh` memverifikasi pin 52 proyek, menerapkan dan melepas 16 patch pada salinan bersih. Kelima berkas Binder cocok dengan sumber objek lab. Pemeriksaan struktur privat, header dan 127 tes manifest lulus. |
| Batas uji | Build penuh, audit statis modul hasil link, STG, ABI lokal 8/8, ABI resmi, boot dan uji HAL di perangkat belum dijalankan. Konkurensi, latensi, daya dan suhu belum diukur. |

## MT6375 dan suhu kamera

Pengujian berikut memakai device `dba60751dcc4` dan vendor `25ed5c2709f4`.

| Pemeriksaan | Hasil |
|---|---|
| [MT6375](../subsystems/charging.md#chg-001) | Pada simulasi alarm langsung kedaluwarsa, fungsi lama melewatkan event dan menyisakan penghitung 1 dengan hasil suspend −16. Fungsi baru menangani 1.000 event PE_IDLE dan mengembalikan penghitung ke nol. Event dan transaksi aktif tetap menahan suspend. |
| [Suhu kamera](../subsystems/camera.md#cam-001) | Konversi 256 kode sesuai SP20. Uji mencakup kamera nonaktif, bus SCP, kunci sibuk, transfer pendek, kegagalan I²C serta kedua varian runtime PM. |
| [Uji host](regression.md#uji-host-mt6375-dan-suhu-kamera) | Lulus dengan GCC, Clang, ASan dan UBSan. Uji menyimulasikan alarm, perangkat dan konkurensi. |
| Integrasi sumber | Lab baru lulus persiapan 52 proyek, pemasangan dan pelepasan seri common, pemeriksaan struktur privat dan header, uji panel serta model swap. |
| Batas uji | Belum ada build kernel atau modul, pemeriksaan KCFI, ABI lokal 8/8, ABI resmi, boot atau uji perangkat pada pin ini. Dampak pada suspend dan data suhu fisik belum terukur. |

## Panel RM69220

Device `e2fb7da0b724` memulihkan kecerahan setelah inisialisasi penuh.
Lihat [urutan perintah dan risiko kilatan](../subsystems/display.md#disp-007).

- Emulasi ARM64 modul panel 165SP09 dengan Unicorn mengonfirmasi
  perilaku `0x51` pada 256 urutan di empat mode layar.
- Simulasi terpisah dengan GCC, Clang serta GCC dengan ASan dan UBSan
  lulus untuk 40.984 kasus per konfigurasi. Cakupannya 5.120 level
  normal dan tiga kode AOD pada empat mode, dengan dan tanpa galat
  inisialisasi. Pemeriksaan struktur privat, header dan 127 tes
  manifest lulus.
- [Kontrol SP09.2](#kontrol-sp092) kemudian memakai pin device yang
  sama untuk build penuh, pemeriksaan KCFI dan audit ABI lokal. Boot
  165SP09 dan pengukuran keluaran Iris, kilatan saat bangun serta
  glitch saat pengisian daya belum diverifikasi.
