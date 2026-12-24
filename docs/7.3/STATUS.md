<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Status Linux 7.3 LTS

**Belum ada kandidat terverifikasi pada firmware lengkap 165SP09.**
[Alur pengujian](build/README.md#uji-lokal-dengan-satu-build) ·
[Identitas firmware dan slot](firmware/165SP09/README.md#sebelum-memasang) ·
[Riwayat per paket](validation/history.md)

## Pin aktif dan bukti per varian

Pin aktif memuat 118 commit fork di atas
[AOSP 7.3.6 LTS](https://android.googlesource.com/kernel/common/+/eeb97cbfb69f326d2a90a3de6db6b4c7a95b3bf7).
Lihat [build dan audit lokal 7.3.6](#build-lokal-736).
Cocokkan dengan [XML](../../experiment/7.3/local_manifest-7.3.xml),
[full.lock](../../experiment/7.3/full.lock) dan [firmware.env](../../experiment/7.3/firmware.env).
Profil `full`, Single Boot 4 KiB, target `165SP09`.

| Sumber | Commit |
|---|---|
| common | `c51ab42e2e1886c7702f733794020f449f8cf03c` |
| device | `16fc9777565d92c6f8ee1ad8dc9a6e415a5ff668` |
| vendor | `25ed5c2709f4e1380b91b96d5c87ef4aff09b96d` |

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

| Varian | SHA-256 |
|---|---|
| KernelSU | `582fd3e70f3ab9af849f03e9d538478ee8d49a0ca2606935d474a8b9f8a16b51` |
| Biasa | `3fc21dd254da10298330d470369f095755f90c26b51ec2eb4715faa3320e5736` |

#### Riwayat sebelum rebase

Kedua image M4 64 MiB sebelumnya menggunakan pin lama, empat patch Single Boot
dan kernel `7.3.6-android18-0-g2857b67c4e63-x6871-rama982-4k`.
Jangan flash atau rilis keluaran M4.

#### Urutan gamma DRM v1

Paket M4 `20261223-1104` UTC memuat
[urutan gamma 12-bit SP09](subsystems/display.md#urutan-gamma-12-bit).
Dibandingkan dengan paket `20261223-0227` pada device `84a61e72529f`,
hanya hash `mediatek_drm_v1.ko` dalam daftar modul yang berubah.
Bagian `.text` hasil kompilasi cocok dengan salinan di ramdisk.
Urutan dan mask CMDQ cocok dengan SP09 pada kedua jalur yang diperiksa.
Uji host gamma, panel, manajemen daya DRM dan present fence lulus.

Kedua varian lulus audit statis dan ABI lokal 8/8. Tidak ada selisih
CRC. Kedua dump STG identik dengan paket sebelumnya. Audit ABI resmi
AOSP, boot dan uji warna di perangkat belum dijalankan.
[DISP-006](subsystems/display.md#disp-006) tetap terbuka.

| Salinan ekspor | MD5 | SHA-256 |
|---|---|---|
| `boot-x6871-rama982-7.3.6-20261223-1104.img` | `6cdb378d2682984a3e5939aad741abfd` | `d6139f931a6cff75f8987494a5e8001f089e9d946b7666b1bca6b059db7a1a95` |
| `boot-x6871-rama982-7.3.6-20261223-1104-ksu.img` | `620846b7079a4f56fe06b25e3bea34cc` | `6f924a46faac2daa1ebb8c5e7d4cb595673601a1bb0d2770deaa79681b7d11e8` |

#### Audit ELF tahap 4A

Audit ulang paket M4 `20261223-0227` UTC lulus 8/8 lokal tanpa tool STG.
CRC dan penyedia 18.119 ekspor dari `vmlinux` dan 132 modul GKI cocok
dengan `Module.symvers`. Seluruh 3.972 CRC dalam cakupan lokal cocok
dengan hasil [diagnostik STG](build/audit.md#diagnostik-stg). Kedua
dump STG identik dengan acuan sebelumnya. SHA-256 image standar dan
KernelSU tetap sama.

Di VM, M5 memerlukan 87,7 dan 52,2 detik pada dua pengujian tanpa STG
serta 285,4 detik dengan diagnostik STG. Ketiganya menggunakan hasil
kompilasi yang sama. Verifikasi tahap ini belum mencakup clean build
GitHub Actions, audit ABI resmi AOSP atau uji boot ulang.

#### Integrasi KernelSU pada M4

Pada 20261223-0227 UTC, pengemasan lokal memakai kembali kernel M4
dan membangun ulang KernelSU dari `803701fe8f6f89320c598dad5fdf0525e3700efc`.
[Pemeriksaan layout BTF](build/manual.md#modul-kernelsu) mencocokkan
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

#### Paket sebelum integrasi KernelSU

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

### Build lokal Kbuild tahap 3B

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

#### Finalisasi modul per kelompok

[Perubahan Kbuild](../../experiment/7.3/patches/single-boot/README.md#tahap-3b-di-fork-common)
membagi GKI, in-tree MGK, OOT dan pilihan perangkat masing-masing
menjadi 2, 2, 4 dan 4 kelompok. Pada dua tahap eksternal, indeks awal
sub-make yang teramati adalah 1, 129, 257 dan 385. Uji terpisah
juga mencakup daftar kosong dan batas 127–129 serta 256–257 entri.

Dibandingkan dengan [tahap 3A](#build-lokal-kbuild-tahap-3a), keempat
daftar `modules.order`, tabel symvers dan `.vmlinux.export.c` identik.
Setelah normalisasi hash pin pada metadata, 1.154 deskriptor dan
39.594 relokasi cocok. Sebagian modul masuk ke lebih dari satu daftar.
Build dan audit lokal pada VM 4 vCPU memerlukan 1.984 detik dengan
cache GKI dari tahap 3A. Durasi total tidak dapat dipakai untuk
mengukur dampak pembagian kelompok karena isi cache berbeda.

Uji terpisah memakai GNU Make 4.3 dengan empat pekerjaan, 453 objek
OOT yang sama, Clang r596125 dan LLD. Versi 3A dan 3B dijalankan
bergantian pada satu direktori. Pembuatan BTF dikecualikan dari uji
waktu ini. Objek bersama sudah tersedia. Hasil SHA-256 semua
`*.mod.o` dan `*.ko` pada uji terpisah identik di kedua versi.

| Operasi | Median 3A | Median 3B |
|---|---:|---:|
| Perakitan ulang deskriptor dan linking, 3 putaran | 6,784 dtk | 6,791 dtk |
| Pemeriksaan tanpa perubahan, 15 putaran | 63,51 ms | 31,11 ms |

Biaya pemeriksaan tanpa perubahan turun sekitar 51%. Selisih
waktu perakitan dan linking masih dalam variasi antarputaran.

### Build lokal Kbuild tahap 3A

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

#### Perbandingan dengan tahap 1 dan 2

Pengujian pertama menemukan deskriptor C lama pada dua kelompok
eksternal meski audit lokal lulus. Setelah perbaikan persiapan
modpost, semua perintah kompilasi deskriptor membaca `*.mod.S`.
Keempat kelompok mencakup sebagian modul yang sama.

| Kelompok | Deskriptor | Relokasi yang cocok |
|---|---:|---:|
| GKI | 132 | 3.403 |
| In-tree MGK | 152 | 4.303 |
| OOT | 453 | 16.835 |
| Pilihan perangkat | 417 | 15.053 |

Perbandingan `*.mod.o` dan `*.ko` menormalkan hash pin dalam
`scmversion` dan `vermagic`, lalu mencocokkan relokasi berdasarkan
tujuan. Isi dan tata letak `.modinfo`, `.gnu.linkonce.this_module`,
tabel ekspor PREL32, flag, CRC dasar dan versi panjang cocok.
Tabel symvers dan `.vmlinux.export.c` identik. Semua 132 modul GKI
memuat `scmversion` dan semua kelompok mempertahankan bagian BTF
di `*.ko`. Berkas ELF berbeda, antara lain karena deskriptor assembly
tidak menyertakan `.note.gnu.property`. Verifier GKI memeriksa trailer
tanda tangan pada 90 modul produksi.

Pada uji terpisah dengan daftar proteksi `mm/zsmalloc`, kedua versi
modpost menghasilkan 14 baris `PROTECT_EXPORT` yang sama. Setelah
satu simbol dikecualikan, semua 1.079 flag ekspor modul GKI cocok
dan 1.078 memiliki bit proteksi.

Median tiga putaran kompilasi serial 132 deskriptor GKI dengan Clang
r596125 turun dari 62,22 ke 2,62 detik CPU. Uji ini memakai argumen
compiler dari Kbuild, keluaran terpisah dan prioritas rendah selama
build modul eksternal. Uji tidak mencakup make, fixdep atau linking.
Total ukuran `*.mod.o.cmd` untuk empat kelompok turun dari 78.350.220
ke 889.650 byte. Waktu build penuh belum dibandingkan dalam kondisi
cache dan beban VM yang sama.

### Build CI Droidspaces sebelum integrasi Kbuild

Manifest `6ef257b2acbe`, common `82c5d92de595`, device dan vendor sama.

| Varian | Paket dan hash image | Audit statis paket dan ABI lokal | ABI resmi | Boot dan fungsi 165SP09 |
|---|---|---|---|---|
| Standar | `boot-x6871-rama982-7.3.5-20261222-1300.img`; [hash](validation/history.md#build-droidspaces) | **8/8 lokal** | NOT RUN | Belum terverifikasi |
| KernelSU | `boot-x6871-rama982-7.3.5-20261222-1300-ksu.img`; [hash](validation/history.md#build-droidspaces) | **8/8 lokal** | NOT RUN | Belum terverifikasi |

Build dan audit paket pada pin di atas selesai 22 Desember 2026. Rincian
artefak, hasil audit dan batasnya ada di
[riwayat validasi](validation/history.md#build-droidspaces).

Bukti yang tersedia pada pin device ini mencakup [objek dan simulasi GPUEB](#gpu-thermal-dan-scheduler-sp096).
[Build SLUB yang diaudit](validation/history.md#build-slub-sebelum-perubahan-gpueb)
memakai `common` `746297545a17` dan vendor yang sama, tetapi device `912b8ade7cb8`.
[Log boot SLUB](validation/history.md#boot-pin-slub) menunjukkan `sys.boot_completed=1` pada
slot `_a` tanpa hash image terpasang atau bukti firmware target.
[KernelSU yang dicocokkan dengan boot_a](validation/history.md#vintf-android-16-dan-17)
berasal dari uji VINTF Android 16 DSU dan 17 di luar target.

### Build lokal Kbuild tahap 1 dan 2

Acuan build lokal pada 22 Desember 2026, manifest `6ef257b2acbe`,
common `82c5d92de595`, device dan vendor sama, dengan
[dua patch Kbuild](../../experiment/7.3/patches/single-boot/README.md#5-optimasi-kbuild-di-lab-73).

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

### Pengukuran Kbuild tahap 1 dan 2

Pada VM 4 vCPU, RAM 32 GiB, Android Clang r596125, Zstd 19 dan reuse
GKI aktif, M3 GKI memerlukan 1.347 detik, persiapan 273 detik, modul
1.268 detik, M4 209 detik dan M5 lokal 852 detik termasuk pembuatan
alat STG. Build dilanjutkan dari cache setelah perbaikan jalur pustaka
host. Belum ada pengukuran build penuh tanpa patch pada VM yang sama.
Log modul memuat peringatan prototipe dan format yang belum dibandingkan
dengan build sebelumnya.

Median lima putaran setelah satu pemanasan, dengan alat lama dan baru
bergantian pada masukan build yang sama. Waktu dalam detik.

| Operasi | Sebelum | Sesudah |
|---|---:|---:|
| System.map dan perakitan kallsyms, pass kedua | 4,7525 | 1,2166 |
| modpost GKI, 132 modul | 0,6165 | 0,3570 |
| modpost in-tree MGK, 152 modul | 0,1463 | 0,1143 |
| modpost OOT, 453 modul | 0,7416 | 0,4284 |
| modpost pilihan perangkat, 417 modul | 0,5808 | 0,3622 |

System.map (164.680 baris) dan objek kallsyms uji identik. Objek
Kbuild cocok setelah penghapusan informasi debug pada salinan pembanding.
Seluruh 1.154 deskriptor C pada empat pemanggilan, tabel symvers dan
`.vmlinux.export.c` cocok dengan build. Tahap OOT dan pilihan perangkat
memproses sebagian modul yang sama. Uji modpost mengisolasi cache
relokasi dan tidak mengukur percepatan evaluasi Makefile.

## Memilih bukti

| Area | Rekaman dan batas | Investigasi |
|---|---|---|
| GPU dan thermal | [SP09.6](#gpu-thermal-dan-scheduler-sp096) | [GPUEB](subsystems/gpu.md#gpu-001), [PowerHAL](subsystems/gpu.md#gpu-002), [thermal](subsystems/thermal.md#therm-001) |
| Pengisian dan suspend | [TCPC](#tcpc-dan-pengisian-sp093), [tindak lanjut](validation/history.md#tindak-lanjut-sp09-sebelum-integrasi) | [MT6375](subsystems/charging.md#chg-001) |
| Display | [DRM PM](#penantian-daya-drm-sp094), [fence](#present-fence-drm-v1), [panel](#panel-rm69220), [AOD](validation/history.md#riwayat-aod) | [DRM dan panel](subsystems/display.md) |
| Kamera | [JPEG dan flash](#jpeg-kamera-dan-flash-sp095), [suhu](#mt6375-dan-suhu-kamera) | [Sensor dan pemrosesan](subsystems/camera.md) |
| Penjadwalan | [Transsion UX](#transsion-ux) | [Scheduler](subsystems/scheduler.md), [Binder](subsystems/binder.md) |
| Memori dan VFS | [Fork](#fork-common), [NoMount](#nomount) | [Swap dan SLUB](subsystems/memory.md), [risiko VFS](subsystems/nomount.md#batas-dan-risiko) |
| Boot dan konektivitas | [Metadata](#target-165sp09-dan-paket), [kontrol](validation/history.md#kontrol-sp092), [integrasi parsial](validation/history.md#build-tcpc-dan-trace-mml-sp098), [SP09.7](#boot-penyimpanan-dan-konektivitas-sp097) | [Daftar muat](firmware/165SP09/MODULES.md#keputusan-integrasi-sp097) |

Baca [cakupan perangkat terdahulu](#status-uji-perangkat-dan-subsistem)
sebelum membandingkan gejala. Setiap hasil di bawah berlaku pada pin
yang disebut di bagian itu. Keterangan pengujian yang belum dijalankan
mengacu pada saat rekaman dibuat.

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

Lihat [pin ketiga repo](#pin-aktif-dan-bukti-per-varian) dan [bukti kompilasi serta ABI SLUB](validation/history.md#build-slub-sebelum-perubahan-gpueb).

[Manifest](../../experiment/7.3/local_manifest-7.3.xml) mengunci
[common `c51ab42e2e18`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c51ab42e2e1886c7702f733794020f449f8cf03c),
yaitu 118 commit di atas AOSP 7.3.6. Sebanyak
[92 commit berasal dari upstream Linux](UPSTREAM.md). Sisanya 25 commit
`ANDROID:` dan satu backport `FROMLIST:` untuk Rust Binder.

Tabel berikut menunjukkan urutan penerapan sejak pin `5243e95424c5`,
yang sudah memuat tabel swap dan TCP ROCCET. SIS_UTIL tetap ditunda.
Untuk mengisolasi regresi, bandingkan dua pin berurutan pada firmware
dan beban yang sama.

Kolom pin menunjukkan commit terakhir tiap seri pada tiga riwayat fork.
SHA berubah karena rebase ke 7.3.6 dan penulisan ulang pesan commit.
Hasil pengujian lama tetap berlaku untuk pin asal. Riwayat sebelum
rebase tersimpan pada cabang
`backup/x6871-android18-7.3-pre-7.3.6-4713e9a34986`.

| Pin 7.3.5 | Rebase awal 7.3.6 | Pin aktif | Tambahan | Fokus uji perangkat |
|---|---|---|---|---|
| `04973fcfabaf` | `d9f0a14550ab` | `3f78b4a83d19` | 7 MGLRU | Reclaim, refault dan tekanan memori |
| `8a338a95dc92` | `40b003bc83ad` | `ffc7e39c4e7d` | 4 swap folio besar | Pemecahan folio saat zram penuh atau kuota swap terbatas |
| `3d371e68b635` | `7fd1b3b5e456` | `6f42b0a173b7` | 4 EEVDF | Latensi wakeup, frame saat scroll dan konsumsi daya |
| `746297545a17` | `a31fb1bd7ab4` | [Sudah di LTS](UPSTREAM.md#slub) | 1 [SLUB](https://github.com/torvalds/linux/commit/1b87ea06a34b213e45e3e0c4effd5043f15046ed) | Latensi `mmap` dan penggunaan memori slab |
| `82c5d92de595` | `daddb2f4d753` | `4298eea9e9d5` | 2 [Droidspaces](DROIDSPACES.md): kABI SYSVIPC dan opsi GKI | Namespace, devtmpfs, NAT dan jaringan container |
| `5015984990f2` | `2ae21add2d27` | `0cf405bee3fe` | 7 optimasi dan perbaikan linking, 2 perubahan untuk modul | Kallsyms, modpost, metadata dan CRC modul |
| `052e5f7185b7` | `0b73a390245b` | `39847a529ee0` | 1 perubahan modpost dari C ke assembly | Pemuatan modul, versi simbol dan metadata Android |
| `4713e9a34986` | `2857b67c4e63` | `d6bffe34a735` | 1 perubahan finalisasi modul per kelompok | Kelengkapan dan pemuatan modul |
| — | — | `c51ab42e2e18` | 63 commit [memori](UPSTREAM.md#memori) dan [blok](UPSTREAM.md#blok), terutama MGLRU-FG | Reclaim, refault dan tekanan memori |

Perbarui [kedua checkout](build/manual.md#seri-patch-dan-pembaruan-pin)
bersama karena prototipe hook [Rust Binder](subsystems/binder.md)
berubah. Riwayat sebelum pemisahan commit `1837d1f25558` tersedia di cabang
`backup/x6871-android18-7.3-pre-binder-ea657791d7f2` pada fork.

## NoMount

[Build awal `60c3c99a099f`](../archive/7.3/BUILD-RELINK.md#nomount)
memuat `CONFIG_NOMOUNT=y` dan lulus audit lokal 8/8. Pada pin SLUB,
[log boot](validation/history.md#boot-pin-slub) memuat pesan `nomount: boot completed safely.`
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
| [Pemeriksaan pra-instalasi](firmware/165SP09/README.md#pemeriksaan-pra-instalasi) | Bukti dump SP09 lolos; dump SP20 ditolak. Unit test mencakup SP09 cocok, SP20, versi kosong, model salah, kode OP belum diverifikasi, partisi campuran, slot tidak cocok, mode `--device` baca-saja, dan kegagalan adb. Build tidak memanggil pemeriksaan ini. |
| Audit acuan uji host | Tabel, hash, offset dan relokasi SP09 di [audit acuan](firmware/165SP09/SOURCES.md#audit-acuan-uji-host) cocok untuk `check-display.py` dan `display.c`. Harness `tcpc-camera.c` memakai ID dan 56 nilai tabel timer SP09; perbedaan perilaku port dan stock dicatat. |
| Batas | Pemeriksaan perangkat aktual dan boot pada 165SP09 belum dijalankan. Verifikasi paket dan pra-instalasi tidak membuktikan firmware ponsel; pemasangan manual lewat fastboot tidak menjalankan pemeriksaan host. |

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
| Batas | Lihat [bagian TCPC yang belum diport](subsystems/charging.md#chg-002). Uji perangkat USB data, PD, OTG, cabut-pasang dan suspend/resume belum dijalankan. |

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

Lihat [build dan audit lokal pin aktif](#build-lokal-736).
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
| Selisih modul stock | [Keputusan integrasi SP09.7](firmware/165SP09/MODULES.md#keputusan-integrasi-sp097) mencakup fork storage 6.12, telemetri Transsion, wrapper `fpsgo`/`game`/`task_turbo_v`, `exynos-hvm`, panel X6861/CL8/CL9 dan modul GKI lama. Modul padanan port memakai common 7.3 dan daftar GKI 7.3. |
| UFS | DT memakai `mediatek,mt8183-ufshci`, `disable-mcq`, `rtff-mtcmos`; PM QoS dan quirk `THGJFJT1E45BATP` tersedia di common 7.3. Fork storage stock tidak dimasukkan. |
| Firmware SOC7 | DT memilih `flavor-bin = "b"` sehingga varian Wi-Fi/Bluetooth/MCU `1b_1` dipakai. Firmware lengkap 165SP09 tetap wajib. |
| Batas | Model UFS aktual, transfer Wi-Fi/Bluetooth/GPS, panggilan/IMS dan konsumen modul GKI baru belum diuji perangkat. `exynos-hvm` dan panel X6861/CL8/CL9 sengaja dilewati. |

## Present fence DRM v1

Lihat [temuan pada jalur CMDQ](subsystems/display.md#disp-001) dan
[panduan simulasi serta rekaman](subsystems/display.md#uji-present-fence-drm-v1).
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
Lihat [cakupan port](subsystems/scheduler.md#sched-001) dan
[cara mengulang simulasi](subsystems/scheduler.md#simulasi-transsion-ux).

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
| [MT6375](subsystems/charging.md#chg-001) | Pada simulasi alarm langsung kedaluwarsa, fungsi lama melewatkan event dan menyisakan penghitung 1 dengan hasil suspend −16. Fungsi baru menangani 1.000 event PE_IDLE dan mengembalikan penghitung ke nol. Event dan transaksi aktif tetap menahan suspend. |
| [Suhu kamera](subsystems/camera.md#cam-001) | Konversi 256 kode sesuai SP20. Uji mencakup kamera nonaktif, bus SCP, kunci sibuk, transfer pendek, kegagalan I²C serta kedua varian runtime PM. |
| [Uji host](validation/regression.md#uji-host-mt6375-dan-suhu-kamera) | Lulus dengan GCC, Clang, ASan dan UBSan. Uji menyimulasikan alarm, perangkat dan konkurensi. |
| Integrasi sumber | Lab baru lulus persiapan 52 proyek, pemasangan dan pelepasan seri common, pemeriksaan struktur privat dan header, uji panel serta model swap. |
| Batas uji | Belum ada build kernel atau modul, pemeriksaan KCFI, ABI lokal 8/8, ABI resmi, boot atau uji perangkat pada pin ini. Dampak pada suspend dan data suhu fisik belum terukur. |

## Panel RM69220

Device `e2fb7da0b724` memulihkan kecerahan setelah inisialisasi penuh.
Lihat [urutan perintah dan risiko kilatan](subsystems/display.md#disp-007).

- Emulasi ARM64 modul panel 165SP09 dengan Unicorn mengonfirmasi
  perilaku `0x51` pada 256 urutan di empat mode layar.
- Simulasi terpisah dengan GCC, Clang serta GCC dengan ASan dan UBSan
  lulus untuk 40.984 kasus per konfigurasi. Cakupannya 5.120 level
  normal dan tiga kode AOD pada empat mode, dengan dan tanpa galat
  inisialisasi. Pemeriksaan struktur privat, header dan 127 tes
  manifest lulus.
- [Kontrol SP09.2](validation/history.md#kontrol-sp092) kemudian memakai pin device yang
  sama untuk build penuh, pemeriksaan KCFI dan audit ABI lokal. Boot
  165SP09 dan pengukuran keluaran Iris, kilatan saat bangun serta
  glitch saat pengisian daya belum diverifikasi.

## Rujukan hasil terdahulu

Buka [riwayat validasi](validation/history.md) atau pilih rekaman tertentu.

### Boot pin SLUB

Lihat [riwayat uji dan identitas paket](validation/history.md#boot-pin-slub).

### Uji relink M3

Lihat [riwayat uji dan identitas paket](validation/history.md#uji-relink-m3).

### Satu direktori output

Lihat [riwayat uji dan identitas paket](validation/history.md#satu-direktori-output).

### Build di server sementara

Lihat [riwayat uji dan identitas paket](validation/history.md#build-di-server-sementara).

### VINTF Android 16 dan 17

Lihat [riwayat uji dan identitas paket](validation/history.md#vintf-android-16-dan-17).

### Tindak lanjut SP09 sebelum integrasi

Lihat [riwayat uji dan identitas paket](validation/history.md#tindak-lanjut-sp09-sebelum-integrasi).

### Build TCPC dan trace MML SP09.8

Lihat [riwayat uji dan identitas paket](validation/history.md#build-tcpc-dan-trace-mml-sp098).

### Kontrol SP09.2

Lihat [riwayat uji dan identitas paket](validation/history.md#kontrol-sp092).

### Mode awal dan dimming

Lihat [riwayat uji dan identitas paket](validation/history.md#mode-awal-dan-dimming).

### Riwayat AOD

Lihat [riwayat uji dan identitas paket](validation/history.md#riwayat-aod).
