<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 mainline · Linux 7.4

**Eksperimen untuk menyiapkan modul X6871 bagi Linux 7.4. Profil utama tetap [7.3](../7.3/README.md).**
Firmware target sama, yaitu [165SP09](../7.3/firmware/165SP09/README.md).

## Status

**Boot sampai Android di X6871 dan SoC sudah mencapai
[tidur dalam](#suspend)** dengan paket 28 Desember 2026 pukul 08.08 WIB.
Paket pukul 10.35 WIB dan [build QEMU pukul 11.35 WIB](#uji-qemu-mainline)
**belum diuji di HP**. Keduanya memakai sumber yang sama,
common `55336ee3ff94`, device `b8b4fa8220d7` dan vendor `3e532cfb8ee7`.
Bedanya hanya [perbaikan buffer kamera](../7.3/subsystems/camera.md#cam-008).

**Jangan pasang paket 31 Desember pukul 08.40 WIB.** Paket ini
[bootloop di dua X6871](../7.3/subsystems/display.md#disp-014).

Device `a4678168c46b` memperbaiki [transfer I2C parsial dan
status Iris5](../7.3/subsystems/display.md#uji-kegagalan-iris5-di-linux-74).
Empat objek ARM64 berhasil dikompilasi. Uji display host serta injeksi
kegagalan di QEMU x86_64 Linux 7.4 dengan KASAN dan lockdep serta KCSAN
ketat lulus.

Paket 1 Januari 2027 pukul **14.37 WIB** memakai pin aktif. Dibanding paket
14.14, device `d22913bd9598` mengirim [perintah keluar bypass
Iris](../7.3/subsystems/display.md#disp-016) di akhir frame seperti stock.
ABI lokal 8/8 serta uji host display, scheduler dan Task Turbo lulus. Di
QEMU 8.2.2, boot, stres dan modul (438 dimuat, 59 gagal sesuai rencana)
lulus masing-masing 1/1. Di HP, kernel boot dan penguji melaporkan garis
saat frame gen dinyalakan tidak muncul lagi. STG dan ABI resmi AOSP
**NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20270101-1437.img` | `852a163eea96f51cf5adbc6545829781f3138e8aaa5c72ebb6f87a23515bb769` | `700da5c0ae6db555a89887e941c61a78` |
| `boot-x6871-rama982-7.4.0-20270101-1437-ksu.img` | `1df12442a3d62ba8a50bf2918d6b1a8cc4a941235eaf0f6f3073ddd04ecfa146` | `0cf9954864385a770ca161198f3d667a` |

Paket 1 Januari 2027 pukul 14.14 WIB memakai pin sebelumnya. Dibanding paket
09.48, device `75720a3f7b2b` mengirim [perintah Iris di mode video](../7.3/subsystems/display.md#disp-016)
lewat antrean DSI seperti stock. ABI lokal 8/8 serta uji host display,
scheduler dan Task Turbo lulus. Di QEMU 8.2.2, boot, stres dan modul (438
dimuat, 59 gagal sesuai rencana) lulus masing-masing 1/1. Boot dan fungsi
di HP, STG dan ABI resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20270101-1414.img` | `944dd73bebbd926d630a7bcf73e413a3de1b14601df32a2535e9024548e6d092` | `66d145ae7c46f8f5e0371d5f2361fab1` |
| `boot-x6871-rama982-7.4.0-20270101-1414-ksu.img` | `4c0f97992e2143bf5cd936e913d25c6cc4093ca47aaba861640d9421cef7b8a7` | `c23d5970509eb1ba5971076251261e2c` |

Paket 1 Januari 2027 pukul 09.48 WIB memakai pin sebelumnya. Dibanding paket
09.12, device `4e5e9cd2b1c0` memperbaiki [jeda CPU](../7.3/subsystems/scheduler.md#sched-006)
dan vendor `e1531e559bf0` membatasi [ukuran buffer kamera](../7.3/subsystems/camera.md#cam-009).
ABI lokal 8/8 serta uji host GPU, display, scheduler, Task Turbo, jeda CPU
dan kamera lulus. Di QEMU 8.2.2, boot, stres dan modul (438 dimuat, 59
gagal sesuai rencana) lulus masing-masing 1/1. Boot dan fungsi di HP, STG
dan ABI resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20270101-0948.img` | `4a6ef7a13d9c0db29943196d7914992ba085bd85f02cdc52d03939f0c9bc15b2` | `876dec023e7e6afe084ed2b25baf86a6` |
| `boot-x6871-rama982-7.4.0-20270101-0948-ksu.img` | `4aa614f418174e49cf22df2a8df21b687e810da40dc7f08a89b75d3e74fe382c` | `5be528811e8f0699ba7e5c21fb36a4e4` |

Pin yang sama juga berhasil dibangun dari nol di [container Ubuntu 24.04
kosong](../7.3/build/ci.md#pemakaian-disk) dengan audit lokal 8/8. CRC simbol
`vmlinux` identik dengan paket di atas. Tanpa tanda tangan, 502 dari 503
modul juga identik. `single_boot_dlkm.ko` hanya berbeda pada build ID.
Kunci tanda tangan dibuat acak, sehingga hash image berbeda. Image dari
container tidak diuji di HP.

Paket 1 Januari 2027 pukul 09.12 WIB memakai pin sebelumnya. Vendor
`da143ecde716` menambah [tujuh perbaikan Mali CSF](../7.3/subsystems/gpu.md#gpu-004).
Varian KernelSU **boot normal** di X6871 dengan Android 17. SHA-256 partisi
`boot_a` cocok dengan ekspor. Kamera dibuka dan ditutup dua kali tanpa
error. Log yang tersisa tidak memuat fault atau reset Mali. Awal `dmesg`
sampai detik 203 sudah tertimpa.

Saat kamera aktif muncul peringatan [jam antrean scheduler](../7.3/subsystems/scheduler.md#sched-006)
dan [ukuran buffer kamera](../7.3/subsystems/camera.md#cam-009). Keduanya
di luar perubahan GPU.

ABI lokal 8/8, scheduler, Task Turbo dan uji host display lulus. Di QEMU
8.2.2, boot, stres dan modul (438 dimuat, 59 gagal sesuai rencana) lulus
masing-masing 1/1. Game, video terlindungi, frame gen, HDR, STG dan ABI
resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20270101-0912.img` | `06ec5dcd7f1e61a8225f219d9b846b871812b44c4b2dc51010df14ff03ae7ab6` | `c6e18dbbd99470efd73a19f8b439845f` |
| `boot-x6871-rama982-7.4.0-20270101-0912-ksu.img` | `8111e1092ffdddccf3f02da2aa49ddbd2a383a2ae8449cc8c0185ba425fa5e98` | `dfde9e31d4554d832d149531a34eb023` |

Paket 31 Desember 2026 pukul **21.08 WIB** memakai pin sebelumnya. Device
`230259f33cde` meneruskan [kegagalan pengiriman Iris5](../7.3/subsystems/display.md#uji-kegagalan-iris5-di-linux-74)
dan mempertahankan flush sinkron. Common `55336ee3ff94` dan vendor
`3e532cfb8ee7` tetap sama. Audit ABI lokal 8/8, scheduler, Task Turbo dan
uji host display lulus. Pemindaian KCFI paket memeriksa 91 pasangan tanpa
ketidakcocokan. Dua nama tidak berpasangan.

QEMU ARM64 10.0.13 lulus delapan skenario. Boot, stres, scheduler
(16/16), suspend (3/3), churn (8/8) dan kselftest lulus tanpa peringatan.
Uji modul dan loader masing-masing memuat 438 modul dengan 59 kegagalan
sesuai acuan. Keduanya mencatat peringatan `__queue_work` saat memuat
`gt9916_common.ko`. Modul `mediatek_drm_v1.ko` berhasil dimuat.

Di QEMU x86_64, uji Iris5 lulus dengan KASAN dan lockdep serta dengan
KCSAN ketat. KCSAN melaporkan satu race di `watchdog_check_skew` sebelum
modul uji dimuat. Boot ulang dengan initramfs yang sama lulus tanpa
laporan race. Boot di HP, garis saat frame gen, HDR, STG dan ABI resmi
AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261231-2108.img` | `c4ad02a2da83cebf0272e5d187bde99523f1b93068090b3cee03014ad0f2fb1d` | `fff51dd9543e43d2d2045ff5212bfee1` |
| `boot-x6871-rama982-7.4.0-20261231-2108-ksu.img` | `323be9a8bcdfea8d0a46f55d33995d86234a7cf6f00205f23ba56cd89b38586e` | `0ceac22f8204781a9426bc894bf734aa` |

Paket 31 Desember 2026 pukul 20.01 WIB memakai pin sebelumnya. Device
`504133f2c150` mengubah cara perintah Iris5 dikirim untuk mengatasi
[garis sesaat saat frame gen dinyalakan](../7.3/subsystems/display.md#disp-016).
ABI lokal 8/8, KCFI, scheduler, Task Turbo dan uji host display lulus. Di
QEMU 8.2.2, boot, stres dan modul (438 dimuat, 59 gagal sesuai rencana)
lulus masing-masing 1/1. Boot dan fungsi di HP, HDR, STG dan ABI resmi AOSP
**NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261231-2001.img` | `b0b05704177c2bd3d475e1d8d0f0415d3d61fb97eecf05095ae2db8ad7078f31` | `9389c8ba64b3c600c02ce9ec8d2b79e8` |
| `boot-x6871-rama982-7.4.0-20261231-2001-ksu.img` | `237753b50bfcabf500a20b0aafb4d27265d40750de5cbd335275c8e1c76051e9` | `6e4e7e3d5d34b0f6d691835f0efea3e0` |

Paket 31 Desember 2026 pukul 18.27 WIB memakai device
`3ef4329f22e7` yang menjalankan [frame gen Iris5](../7.3/subsystems/display.md#disp-016).
Seorang penguji memakai varian KernelSU di ROM port. Frame gen **jalan** di
Genshin Impact, tetapi garis masih muncul sesaat ketika dinyalakan. ABI
lokal 8/8, KCFI, scheduler, Task Turbo dan uji host display lulus. Di QEMU
8.2.2, boot, stres dan modul (438 dimuat, 59 gagal sesuai rencana) lulus
masing-masing 1/1. HDR, STG dan ABI resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261231-1827.img` | `87873c0f30ab5c18328c09f392fe2e486bcecba663cd56a08334f435b41e863b` | `1c118fb296484e4679a2d446e94c6835` |
| `boot-x6871-rama982-7.4.0-20261231-1827-ksu.img` | `74c1e19c9f4f38f132010a69efaa458374ab4680e0faf865862c222291e76674` | `976c1d2fc2bd5ae6e49a8cafb52d2448` |

Paket 31 Desember 2026 pukul 14.31 WIB memakai device
`a52f980d360c` yang memperbaiki [layar abu-abu saat Iris5 aktif](../7.3/subsystems/display.md#disp-015).
Varian KernelSU **boot normal** di X6871 dan layar normal pada 120 dan 60 Hz
dengan Iris5 aktif. ABI lokal 8/8, KCFI, scheduler, Task Turbo dan uji host
display lulus. Di QEMU 8.2.2, boot, stres dan modul (438 dimuat, 59 gagal
sesuai rencana) lulus masing-masing 1/1. MEMC, HDR, STG dan ABI resmi
AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261231-1431.img` | `91295b179a86b7db76ce0e56b462b4abb3d18a555a597e68947adcf279eca572` | `2ce99512840f99bcfd9b81409a80d483` |
| `boot-x6871-rama982-7.4.0-20261231-1431-ksu.img` | `6a0b8885f4064f333ebc426ef3667579f51739faed210e3b5b695b13caa92676` | `2a185cfc175cbad6f896836dff60e6a9` |

Paket 31 Desember 2026 pukul 11.09 WIB memakai device
`992568255e70` yang menerima [permintaan HBM pada kecerahan 0](../7.3/subsystems/display.md#disp-014),
selebihnya sama dengan paket 10.20. ABI lokal 8/8, KCFI, scheduler, Task Turbo
dan uji host display lulus. Di QEMU 8.2.2, boot, stres dan modul (438 dimuat,
59 gagal sesuai rencana) lulus masing-masing 1/1. Di ROM port, sidik jari dari
layar mati berfungsi dengan image di bawah. Tanggal patch boot diganti ke
[2099-12-31](../7.3/build/single-boot.md#tanggal-patch-boot) setelah pengemasan
dan diverifikasi `avbtool`, isi lainnya sama. Uji QEMU berjalan sebelum
penggantian itu. STG dan ABI resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261231-1109-ksu-pl2099.img` | `d21cbdecec31376aa0822406afa31be24ddebd97db17e0be581348d2bc7c4f8a` | `d3e44f0e9bda578d61f6ccc2b2657246` |

Paket 31 Desember 2026 pukul 10.20 WIB memakai device `ae80ffb7336e`. Isinya memuat [node HBM panel](../7.3/subsystems/display.md#disp-014)
dan tanggal patch boot stock. [Catatan tanggal](../7.3/build/single-boot.md#tanggal-patch-boot).
ABI lokal 8/8, KCFI, scheduler, Task Turbo dan uji host display lulus.
Di QEMU 8.2.2, boot, stres dan modul (438 dimuat, 59 gagal sesuai rencana)
lulus masing-masing 1/1. Varian KernelSU dilaporkan **boot normal** di
X6871 dengan firmware 165SP09. HBM dan sidik jari di HP, STG dan ABI
resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261231-1020.img` | `0682cf60c8cb0e9822b5df213cd030364604e89536e98c224b438c361c614447` | `1022ab60eaa087a2214a22328995f0b6` |
| `boot-x6871-rama982-7.4.0-20261231-1020-ksu.img` | `031a6059228ca2c2e67da6abe04100879fe148fd3c261e1ee938cb3c824f67c3` | `1d259f5affc6164ddebd00156491b70b` |

Paket 31 Desember 2026 pukul 09.33 WIB memakai versi node sebelumnya. Device
`10b64e5b218b` menambah [node HBM ala stock](../7.3/subsystems/display.md#disp-014)
di atas isi sumber paket 30 Desember pukul 20.49. ABI lokal 8/8, KCFI,
scheduler, Task Turbo dan uji host display lulus. Di QEMU 8.2.2, boot,
stres dan modul (438 dimuat, 59 gagal sesuai rencana) lulus masing-masing
1/1. Varian KernelSU boot di XOS, tetapi SystemUI
[crash 4 kali pada boot pertama](../7.3/subsystems/display.md#disp-014). Sidik jari
bawaan dan node HBM berfungsi. STG dan ABI resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261231-0933.img` | `95e9900820b787a992512807209b81ed1ff950f947a4e2b01a9e2030b10ea8d4` | `1c153c6e07c94423172f1d022a40891e` |
| `boot-x6871-rama982-7.4.0-20261231-0933-ksu.img` | `b1dff8f42a2b18df3b0cc60dd6c786aa5a64deeb0a6a6f32d91a981c65539825` | `9273803b972f3c57d3969bbe0064270e` |

Paket 31 Desember 2026 pukul 08.40 WIB memakai device
`396ddbd0e8e1` dan hanya menambah [node HBM panel](../7.3/subsystems/display.md#disp-014).
Common dan vendor tetap sama. ABI lokal 8/8, KCFI, scheduler, Task Turbo
dan uji host display lulus. Di QEMU 8.2.2, boot, stres dan modul (438
dimuat, 59 gagal sesuai rencana) lulus masing-masing 1/1. HBM dan
sidik jari di HP, STG dan ABI resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261231-0840.img` | `f96dd634375e128a60771f14c36ef2b00293a839c3b5a2012dc174066ccaf752` | `487049160e45b96f1bf419b6be2d50d0` |
| `boot-x6871-rama982-7.4.0-20261231-0840-ksu.img` | `22a1fc6eec6bbf6c125654efa10fbba429015bab471cd7d2235981dedc70342b` | `ead5a46b7c9d7729edb43dcf14b02da9` |

Paket 30 Desember 2026 pukul 20.49 WIB memakai device
`3e84accf50b3` untuk [tugas yang menjadi UX tanpa enqueue](../7.3/validation/history/drivers.md#tugas-yang-menjadi-ux-tanpa-enqueue)
dan layout `rwsem_waiter` 7.4. Common dan vendor tetap sama. ABI lokal
8/8, KCFI, scheduler dan Task Turbo lulus. Di QEMU 8.2.2, boot, stres
dan modul (438 dimuat, 59 gagal sesuai rencana) lulus masing-masing 1/1.
**Boot normal di X6871** dengan varian KernelSU. Log kernel detik 30–224
tidak memuat `WARNING`, `BUG` atau oops, dan logcat tidak memuat crash
atau ANR. Launcher melewatkan 157 frame, SystemUI nol. Nilai `pulled`
tidak dicatat dan satu log belum cukup untuk menilai pemindahan UX.
Uji fungsi, STG dan ABI resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261230-2049.img` | `2ea7179989bc4293fa554572114263a09dcbc5f48dd073ecd4d3848f477ba231` | `40ad6575229601de750ad62bc89f8102` |
| `boot-x6871-rama982-7.4.0-20261230-2049-ksu.img` | `c88226f6111582f549bf1f110bec4a1aabce8c1a1c05c8f72673de075d9166e3` | `18241b6400574a49ddcba8163b9ddf1d` |

Paket 30 Desember 2026 pukul 13.37 WIB memakai device
`d86e3cf62f11` untuk [tag UX pada tugas yang sudah mengantre](#tag-ux-pada-tugas-yang-sudah-mengantre).
Common dan vendor tetap sama. ABI lokal 8/8 lulus. Pemeriksaan tambahan
Task Turbo menemukan [selisih layout](#tag-ux-pada-tugas-yang-sudah-mengantre).
Boot dan uji fungsi di HP, STG dan ABI resmi AOSP **NOT RUN**.

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261230-1337.img` | `719b16a18d51be613c957e3033ada81dac84bd45d6a4671acd1fc8a51c6541ed` | `a92c7559fd4533f5f38819551fbc6b17` |
| `boot-x6871-rama982-7.4.0-20261230-1337-ksu.img` | `278b173cebb067daf02b7a66c044a9683e3fb5a53cc8123aa864cf91c840ae68` | `96371eea01391a4a2689cde6bd6458ee` |

Paket 29 Desember 2026 pukul 22.27 WIB memakai device `2951e3be3364` dan
hanya menambah [pengurangan kunci sia-sia](../7.3/validation/history/drivers.md#pengurangan-kunci-sia-sia)
pada pemindahan UX. ABI lokal 8/8 dan KCFI lulus. Di QEMU 8.2.2, boot, stres
dan muat modul (438 dimuat, 59 gagal sesuai rencana) lulus masing-masing 1/1.
Boot di HP **NOT RUN**. SHA-256 ekspornya:

| Varian | SHA-256 |
|---|---|
| KernelSU | `a240a32def39bf352db1ebdc66fc5ba47a23b5f1d9e0efe40190e51918e93afb` |
| Standar | `84cca76807e9721b2627e7b6ab6474c41da80793088ad71b75480c99b9f3b0ea` |

Paket 29 Desember 2026 pukul 17.50 WIB memakai device `84492894fb76` dan menambah [perbaikan pemindahan tugas
UX](../7.3/validation/history/drivers.md#sakelar-pemindahan-ux). ABI lokal
8/8 lulus. Di QEMU 8.2.2, boot, stres dan muat modul (438 dimuat, 59 gagal
sesuai rencana) lulus masing-masing 1/1. Boot di HP **NOT RUN**.

Paket pukul 11.41 WIB memakai device `5251954bd8e8` dan hanya menambah
[pemindahan tugas UX](../7.3/subsystems/scheduler.md#sched-005). ABI lokal
8/8 lulus. Di QEMU 8.2.2, boot, stres dan muat modul (438 dimuat, 59 gagal
sesuai rencana) lulus masing-masing 1/1. Di HP, 7.4 dengan pemindahan UX
boot sampai Android. Tidak ada panic, Oops, kegagalan CFI atau underflow
layar pada detik 8,7–117,3. [Manfaatnya](../7.3/subsystems/scheduler.md#sched-005)
belum terbukti. Hash partisi `boot` tidak dicocokkan.

Paket pukul 15.52 WIB memakai device `422a50a34b2f` dan hanya menambah [penyelarasan governor](../7.3/subsystems/scheduler.md#sched-004).
ABI lokal 8/8 dan KCFI lulus. Di QEMU 8.2.2, stres 1/1 (15,31 detik) dan
muat modul 1/1 (438 dimuat, 59 gagal sesuai rencana) juga lulus. Pengguna
melaporkan paket ini **boot di HP** dengan KernelSU, tetapi
ada [underflow layar di awal boot](../7.3/subsystems/display.md#disp-013).

| Pemeriksaan | Hasil |
|---|---|
| Build kernel dan modul | Lulus, `7.4.0-android-mainline-g55336ee3ff94-x6871-rama982-4k` |
| ABI lokal | **8/8** |
| QEMU ARM64 10.0.13, paket 11.35 WIB | [16/16 boot dan dua kontrol negatif sesuai harapan](#uji-qemu-mainline) |
| QEMU ARM64 8.2.2, boot paket 10.35 WIB | 1/1 (8,71 detik) |
| QEMU ARM64, [stres](../7.3/validation/qemu.md#stress) | 3/3 pada paket 10.35 WIB (15,07–16,47 detik). Hingga saat itu 157/158, dengan satu [panic akibat bug QEMU](../7.3/validation/qemu.md#bug-setm-di-qemu-lama). |
| QEMU ARM64, stres dengan KASAN HW Tags sinkron, paket 10.35 WIB | 1/1 (27,31 detik), tanpa `WARNING` |
| QEMU ARM64, [muat modul paket](#muat-modul-paket-di-qemu) 10.35 WIB | 438 dari 497 berhasil, 59 gagal sesuai rencana karena DT dan hardware MTK tidak ada. Sama dengan 7.3. |
| [Status PSI dengan proxy execution](../../profiles/7.3/tests/scheduler/check-psi-proxy.py), paket 08.08 WIB | 5/5 konsisten |
| [Domain daya menganggur](../../profiles/7.3/tests/power/check-genpd-idle.py), paket 08.08 WIB | Mati dengan flag baru. Tetap menyala tanpa flag, di 7.3 dan 7.4. |
| Boot paket 15.52 WIB di X6871 | **Boot sampai Android dengan gangguan layar.** Underflow tercatat pada detik 12,1–52,1 ([DISP-013](../7.3/subsystems/display.md#disp-013)). Dari 17 percobaan `s2idle`, 3 batal. Tidak ada panic, Oops atau kegagalan CFI pada detik 11,9–121,3. Hash partisi `boot` tidak dicocokkan. |
| Boot paket 10.35 dan 11.35 WIB di X6871 | **NOT RUN** |
| Boot paket 08.08 WIB di X6871 | Berjalan sedikitnya 300 detik. Dmesg lengkap belum diperiksa. |
| Suspend paket 08.08 WIB di X6871 | 30 berhasil, 9 gagal. [Tidur dalam tercapai](#suspend) pada 12 dari 29 siklus SPM. |
| Uji fungsi, STG dan ABI resmi AOSP | **NOT RUN** |

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261229-1750-ksu.img` | `90a4c56b51390ebd7e80255bb4a66b59de37541df5efe9ab0309ebd95ffa486c` | `9cbe36edbedaa918a537dad2483f69d2` |
| `boot-x6871-rama982-7.4.0-20261229-1750.img` | `9fac0f20b3f15d98924265a2b1be8abcd30e9b969d43019944090330faf43923` | `5a6af99fd6a431e19ee46003ba7e210b` |
| `boot-x6871-rama982-7.4.0-20261229-1141-ksu.img` | `fa514f2cd94dd062857aecc7f5a36fb0a0bed7f883d39e9f7d18f170d8d90d17` | `6c7f4e74c1ec7419cb9bd1e219c4a5fb` |
| `boot-x6871-rama982-7.4.0-20261229-1141.img` | `2c7292c33c8de3d6ce7177b060886f731470c1c757559a03a2038769fd81654b` | `0b42f6c83190549c824f6324f2d97236` |
| `boot-x6871-rama982-7.4.0-20261228-1552-ksu.img` | `e8499401def50c309c735ecd58b404bd3f6d90bc84f4fef182c3e66765dbbc17` | `4f34255c3eb8391ba22d29862549f41e` |
| `boot-x6871-rama982-7.4.0-20261228-1552.img` | `205a83058031e5bcd76fb952c02fe27f9c5e8361db952cc44d8f3fa84ccf2996` | `fc34fefad8dbfc8e2b8baa97e9a230a3` |
| `boot-x6871-rama982-7.4.0-20261228-1135-ksu.img` | `067c5c64c4836d0eeca3e079ef89047111bddf6e7a3f507b093d395c42498d27` | `26dc3d739b10f242612a337a74007013` |
| `boot-x6871-rama982-7.4.0-20261228-1135.img` | `57a2ed4bca7fbf028ac1cd2dce3172e9697983b67a3c3cd612d33e73f1d1758b` | `deade9763ff6e18ac363cf0256215c82` |
| `boot-x6871-rama982-7.4.0-20261228-1035-ksu.img` | `ca40b7ab6fbc94f843e329e8124b53b4d64d6927aeac415622b27b3944090d8f` | `49c3ffa72166966b3e73c4db14fdd8ec` |
| `boot-x6871-rama982-7.4.0-20261228-1035.img` | `88a152294b72dadca74595c4dfce17e497f6a4abbd4ea6c26975ebd6aa5de479` | `10e12b802081a8b876a1259444732dfa` |
| `boot-x6871-rama982-7.4.0-20261228-0808-ksu.img` | `b409fa8139d4d5b52e81e3f864cb508bbb0f809dda4360725e73ea57a5396a2a` | `35b7433cfd334292f285da556bdc8bc3` |
| `boot-x6871-rama982-7.4.0-20261228-0808.img` | `be279aebda139d7f834183233cc2c62c3f50b5964baecb572bc081306870ad5f` | `255e684a217f9ccf259642ecfefcf4ad` |
| `boot-x6871-rama982-7.4.0-20261228-0702-ksu.img` | `49e3f1558518f08f0dc4370a95263d518183f400cfb10401695efd5257bf184e` | `225b227f379f33dab27cadce75f9991c` |
| `boot-x6871-rama982-7.4.0-20261228-0702.img` | `598b8d1c8c154a92a164d90aac39fc46bb272df01c6babf8c18de70c1030f209` | `4ecbfed5509cb9714bd0793c1e6c14c5` |

Paket 07.02 WIB tetap menjadi cadangan. Domain daya di paket itu tidak
pernah mati, jadi pakai untuk membandingkan bila layar, video, kamera atau
audio bermasalah.

### Tag UX pada tugas yang sudah mengantre

Pada device `2951e3be3364`, CPU lain melewati antrean bila tugas A yang
sedang berjalan tercatat sebagai satu-satunya tugas UX. Saat HAL memberi
tag UX kepada tugas B yang sudah menunggu di antrean itu, B tetap luput
dari pemindaian. Device `d86e3cf62f11` memeriksa ulang tugas setelah
`SET_TARGET` atau `SET_PID` berhasil. Pemeriksaan memakai kunci antrean
tugas setelah melepas `ux_lock`. Jalur tick dan newidle tetap sama.

- [Uji host](../../profiles/mainline/README.md#uji-tag-ux-pada-tugas-yang-sudah-mengantre)
  dengan GCC dan Clang gagal pada pin lama dan lulus pada `d86e3cf62f11`.
  Kedua ioctl membuat B bisa dipilih tanpa masuk antrean lagi. Tiap
  compiler juga lulus 38.822 perbandingan kebijakan dengan modul stock
  165SP09 dan 746.496 kasus antrean.
- [Uji konkurensi di QEMU x86_64](../../profiles/7.3/tests/scheduler/check-trans-sched-vm.sh)
  selama 30 detik per varian memakai Linux 7.4 dan CFI aktif. KASAN
  dengan lockdep mencatat 59.183 panggilan, KCSAN ketat 109.189.
  Keduanya lulus dengan `bad=0`. KCSAN melaporkan satu race di inti
  kernel antara `copy_process` dan `run_posix_cpu_timers` tanpa
  `trans_sched` pada kedua jejak panggilan. Lihat [analisisnya](#race-kcsan-di-inti-kernel).
  VM memakai kode UX dan pemilihan tugas asli dengan kebijakan migrasi
  MTK yang disimulasikan. Dampak pada latensi di X6871 belum diukur.
- Paket ARM64 lulus pemeriksaan struktur privat dan KCFI (91 pasangan,
  dua nama tanpa pasangan, nol ketidakcocokan). Layout `rq` cocok pada
  13 konsumen termasuk `trans_sched.ko`. Semua 62 impor modul ini dari
  `vmlinux` cocok dengan CRC kernel. Dua impor tambahan untuk penguncian,
  `_task_rq_lock` dan `_raw_spin_unlock_irqrestore`, sudah ada di daftar izin.

Di QEMU ARM64 10.0.13, delapan mode lulus masing-masing 1/1. Boot,
stres, scheduler (16/16), suspend (3/3), churn (8/8) dan kedua
`kselftest` rseq selesai tanpa peringatan. Pada mode `modules`, 438
modul dimuat dan 59 gagal sesuai rencana. Mode `loader` juga selesai
dengan jumlah yang sama setelah kedua tahap pemuatan. Tanpa
`adpf_register_callback`, `scheduler.ko` gagal dimuat sehingga
`trans_sched.ko` kehilangan dua simbol dari modul itu. Uji ARM64 ini
belum menjalankan kode UX. Peringatan `__queue_work` muncul saat
memuat `gt9916_common.ko`.

[Pemeriksaan Task Turbo](../../profiles/7.3/tests/scheduler/check-task-turbo.sh)
gagal pada perbandingan lengkap `rwsem_waiter`. Deklarasi modul masih
memuat `donor_wakeup` di offset `0x29`, sedangkan kernel 7.4 tidak
memilikinya. Ukuran keduanya 48 byte. Offset `list` dan `task` yang
diakses callback sama, yaitu `0x00` dan `0x10`. Kode Task Turbo tidak
berubah sejak device `2951e3be3364`. Device `3e84accf50b3` hanya
menyertakan anggota itu sebelum Linux 7.4, sehingga pemeriksaan lulus di
kedua profil.

### Race KCSAN di inti kernel

**Tidak perlu patch.** Laporan `copy_process` dan `run_posix_cpu_timers`
tidak muncul lagi pada lima run VM berikutnya, sehingga jejak aslinya
belum dibandingkan. Satu run menangkap pembaca yang sama dengan penulis
lain.

```text
BUG: KCSAN: data-race in ns_capable_common / run_posix_cpu_timers
read-write to 0xff11000000282d2c of 4 bytes by task 1 on cpu 1:
```

Tick menyela tugas di CPU yang sama lalu membaca `current->flags` untuk
memeriksa `PF_EXITING`. Penulisnya hanya tugas itu sendiri dan mengubah
bit lain, yaitu `PF_SUPERPRIV`. `copy_process()` juga mengubah
`current->flags` untuk menghapus `PF_NPROC_EXCEEDED`. Dari sumbernya,
laporan pertama paling mungkin berpola sama.

`trans_sched` muncul sebagai pembaca `flags` tugas yang sedang keluar.
Bacaannya memakai `READ_ONCE()` dan hanya memeriksa `PF_EXITING`. Nilai
lama hanya menunda penolakan tag sampai pemeriksaan berikutnya.

### Uji QEMU mainline

Build lokal 28 Desember 2026 pukul 11.35 WIB lulus audit ABI lokal 8/8.
[Runner](../../profiles/mainline/README.md#uji-qemu-arm64) memakai `Image`
dengan SHA-256 `11db580eaaf441b6ae71ed51a6b0908ec31a73de8c9ca030c0f7c2c84dd96940`
dan Build ID `12d6b8b8ca79689e67202b44a766184c9f239630`.
QEMU 10.0.13 menjalankan ARM64 `virt` lewat TCG, 2 vCPU dan RAM 2 GiB
dengan `--strict-warnings`. Kolom KASAN memakai `--debug` (HW Tags sinkron).

| Mode | Boot biasa | Boot KASAN | Hasil |
|---|---|---|---|
| `boot` | 1/1 | — | PID 1 dan rilis sesuai |
| `stress` | 3/3 | 1/1 | 8.192 halaman swap dan 5/5 kasus KUnit per boot |
| `sched` | 3 × 16 dan 1 × 256 putaran | 1 × 16 putaran | 320 putaran, 1.920 proses dan 61.440 migrasi terverifikasi |
| `kselftest` | 3/3 | 1/1 | 6/6 kasus rseq per boot. Dua pengulangan memakai laporan pertama sebagai acuan |
| `suspend` | 1/1 | 1/1 | 3 siklus per boot, seluruhnya bangun lewat RTC PL031 |

Tidak ada `WARNING` atau panic tak terduga selama 16 boot (6,90–34,27 detik).
Tiap boot mencatat satu pesan sertifikat. Dua baris berikut berasal dari boot biasa
dan uji suspend tanpa KASAN.

```text
[    2.013169][    T1] Problem parsing in-kernel X.509 certificate list
[   15.552378][    T1] Resume caused by IRQ 15, rtc-pl031
```

Dua kontrol negatif terpisah keluar dengan kode 1. Mode `panic` mengenali
`Attempted to kill init!` dan mode `sched --timeout 1` melaporkan `timeout`
dengan 0/16 putaran. Pengujian ini memakai init khusus dan suspend virtual.
Boot Android, KernelSU di HP, tidur dalam SoC, perbandingan GKI stock
(pin tidak tersedia), STG dan ABI resmi **NOT RUN**.

### Uji ulang tanpa MOPS

Runner mematikan MOPS setelah [bug `SETM` QEMU 8.2.2](../7.3/validation/qemu.md#bug-setm-di-qemu-lama)
ditemukan. Dengan QEMU yang sama, paket 10.35 WIB dan 7.3 lulus:

| Mode | 7.4 | 7.3 |
|---|---|---|
| `churn`, satu boot | 128/128 putaran (722 detik) | 128/128 putaran (773 detik) |
| `churn` dengan KASAN | 16/16 putaran | 16/16 putaran |
| `stress` | 3/3 boot | 3/3 boot |
| `sched`, `suspend`, `kselftest` | Masing-masing 1/1 boot | Masing-masing 1/1 boot |

Kolom 7.3 memakai paket 28 Desember 2026 pukul 09.53 WIB. Tidak ada
`WARNING` di 7.4. Di 7.3 hanya ada dua peringatan acuan per boot.

### Muat modul paket di QEMU

[Mode `modules`](../7.3/validation/qemu.md#modules) memuat seluruh modul
paket, termasuk dua daftar DLKM Single Boot. QEMU 8.2.2, tanpa oops dan
tanpa hasil di luar rencana.

| Paket | Dimuat | Gagal sesuai rencana | Boot biasa | KASAN |
|---|---|---|---|---|
| 7.4, 10.35 WIB | 438 | 59 | 4/4 | 1/1 |
| 7.3, 09.53 WIB | 439 | 59 | 3/3 | 1/1 |

Selisih satu modul adalah `timer-mediatek.ko` yang dilepas dari 7.4.

**Kontrol negatif mengulang kegagalan boot pertama.** `timer-mediatek.ko`
dari build 7.4 disisipkan kembali di akhir daftar. Uji menolaknya dengan
galat yang sama seperti di HP.

```text
[   28.884857][    T1] timer_mediatek: module is already loaded
[   28.915244][    T1] X6871 MODULE timer-mediatek.ko errno=22
```

**Pemuat Single Boot di kernel juga lulus.**
[Mode `loader`](../7.3/validation/qemu.md#loader) menjalankan
`single_boot_dlkm.ko` dari paket yang sama, 3/3 boot biasa dan 1/1 KASAN
di tiap profil. Semua kegagalan sesuai rencana dan sama di 7.3 dan 7.4.

| Tahap | Dimuat | Gagal sesuai rencana |
|---|---|---|
| `modules.load` lewat PID 1 | 165 (7.3: 166) | 1 |
| Fase 1 | 264 | 50 |
| Fase 2, setelah `switch_root` | 9 | 8 |

Fase 2 tetap menunggu saat `/vendor/firmware` masih di tmpfs dan mulai
setelah filesystem lain dipasang.

```text
[   29.268296][    T1] X6871 VENDOR mount
[   29.296318][   T78] single_boot_modload: stage2 starting after 4035 ms (/vendor/firmware ready, sb=0x63677270)
[   30.847536][   T78] single_boot_modload: stage2 done: loaded=9 existed=0 failed=8 (1551 ms)
```

### Riwayat uji boot

**Uji keempat berhasil.** Pengguna melaporkan paket pukul 07.02 WIB boot
normal. Rilis kernel tidak tercantum di log.

- Dmesg mencakup detik 196,85–524,67. Tidak ada panic, oops, `WARNING`,
  kegagalan CFI atau pesan PSI. Logcat tidak memuat crash atau ANR.
- Pesan PSI sebelumnya muncul pada detik 44 dan bagian awal itu sudah
  tertimpa. Bukti perbaikannya masih dari QEMU.
- Pengisian daya berjalan. Wakeup source `type_c_port0`
  aktif sepanjang log, jadi suspend diuji terpisah [di bawah](#suspend).
- `lmkd` tidak menemukan tracepoint `android_vendor_lmk`. Tracepoint itu
  juga tidak ada di common 7.3.

**Uji ketiga berhasil.** Paket pukul 06.15 WIB dari common `368d8e24a473`
(KernelSU SHA-256 `3fa762eb078f…`, standar `18dc67889fff…`) mencapai layar
utama. Rilis kernel di aplikasi cocok dengan paket itu.

- Dmesg mencakup detik 8,46–83,56. Tidak ada panic, oops, `WARNING` atau
  kegagalan CFI. Logcat tidak memuat crash atau ANR.
- ZRAM aktif dengan swap 7.613.944 KiB. MemFusion gagal seperti di
  [7.3](../7.3/STATUS.md).
- Baterai terisi, `healthd` melaporkan 5.000 mAh. Aplikasi pemantau
  menampilkan 1.000 mAh dan SELinux menolak aksesnya ke data baterai.
  VoLTE dan 5G tampil di status bar.
- Tiga [program BPF](#program-bpf-yang-gagal-dimuat) gagal dimuat.
- Satu galat PSI baru muncul. QEMU mengulangnya dengan nilai yang sama dan
  paket terbaru [memperbaikinya](#perbaikan-yang-wajib-ada).

```text
[   44.356637] psi: inconsistent task state! task=97:kswapd0 cpu=6 psi_flags=1c clear=a set=0
```

Uji fungsi menyeluruh, deep sleep dan pemakaian lama **NOT RUN**.

**Uji kedua mencapai Android, lalu macet di animasi boot.** Paket pukul
05.54 WIB (KernelSU SHA-256 `32f07ccdd591…`, standar `a38e81a47a1a…`)
menjalankan modul, layar dan SurfaceFlinger. `system_server` dua kali
berhenti karena ashmem hanya-baca tidak dapat dipetakan. Aplikasi lain
gagal mulai dengan sebab yang sama. Jangan memasangnya.

```text
am_crash: [2220,0,system_server,-1,java.lang.IllegalStateException,The Typeface is not fully initialized.,Typeface.java,238,0]
Binder  : java.lang.RuntimeException: Failed to mmap shared memory: Invalid argument
```

QEMU mengulang galat `EINVAL` pada paket itu dan tidak pada 7.3. Pemetaan
privat ashmem di paket yang sama berakhir dengan `SIGBUS`. Keduanya lulus
pada paket baru dan kini diperiksa oleh [uji stres](../7.3/validation/qemu.md#stress).

**Uji boot pertama gagal.** Paket pukul 00.57 WIB (KernelSU SHA-256
`85b39851cd76…`, standar `224c845b0edf…`) berhenti di tahap awal init.
Jangan memasangnya.

```text
[    3.177525][    T1] timer_mediatek: module is already loaded
[    3.178075][    T1] init: Failed to insmod '/lib/modules/timer-mediatek.ko' with args '': Invalid argument
[    3.181289][    T1] init: Failed to load kernel modules
```

Kegagalan itu terulang di QEMU dan tidak terjadi pada paket 7.3. Penyebab
dan penanganannya ada di [daftar perbaikan](#perbaikan-yang-wajib-ada).
Modul `aee_hangdet` tidak lagi menampilkan status `mtk-clkevt` di log
diagnostiknya karena timer bawaan terdaftar sebelum modul itu dimuat.

QEMU memakai init uji tanpa Android, KernelSU atau hardware MTK. Modul device dan vendor hanya [diuji muat](#muat-modul-paket-di-qemu)
di sana. Ikuti
[pemeriksaan sebelum boot](../7.3/validation/boot.md#sebelum-boot) dan siapkan
image pemulihan.

**Dampak ke 7.3.** Pin 7.3 kini memakai commit modul yang sama. Perubahan
UFS, MMC, UART, display dan Mali juga aktif di sana. Hasilnya ada di
[status 7.3](../7.3/STATUS.md#build-7311-dengan-perbaikan-tidur-dalam).

## Suspend

**SoC sudah mencapai tidur dalam sejak domain daya yang menganggur dapat
mati.** Saat jaringan diam, 26M mati 97–99% pada tiga dari empat tidur
terpanjang terakhir. Dengan data seluler aktif waktunya jauh lebih singkat.

| Pengamatan saat layar mati | 07.02 WIB | 08.08 WIB |
|---|---|---|
| Siklus SPM | 79 (414 detik) | 29 (146 detik) |
| Siklus yang mematikan 26M dan Vcore (`debug_flag 0x110003ff`) | 0 | 12 |
| `26M_off_pct` | Selalu 0 | Lebih dari 0 pada 9 siklus, tertinggi 55 |
| Peringatan `pll: … not closed` | 237 | 0 |
| Domain layar, MDP, codec, kamera, ISP dan audio | Selalu menyala | Mati. `disp` menyala di satu cuplikan saat layar aktif. |
| Bangun dengan sumber `AP2AP_PEER` (`dpmaif`) | 50 siklus | 26 siklus |

```text
[  112.866324] [name:spm&][SPM] suspend wake up by  R12_AP2AP_PEER_WAKEUPEVENT_B, … debug_flag = 0x110003ff 0x2001e06f, … 26M_off_pct = 55
```

- Rata-rata berbobot 26M mati sekitar 6% dari waktu tidur. Semua siklus
  masih mencatat permintaan modem (`req_sta_4 = 0x1f`), tetapi register itu
  dibaca setelah bangun sehingga belum membuktikan penahannya.
- `mm_infra` dan `mm_proc_dormant` tetap `on` di semua cuplikan itu.

**Uji kedua pada paket yang sama.** Log mencakup pemakaian biasa, lalu mode
pesawat dengan hotspot menyala menurut pengguna.

| Pengamatan | Sebelum mode pesawat | Mode pesawat dan hotspot |
|---|---|---|
| Siklus SPM | 12 (76 detik) | 47 (15 detik) |
| `26M_off_pct` | Tertinggi 74, rata-rata berbobot 21 | 0 |
| Pembangun utama | Data modem | `R12_CONN2AP_SPM_WAKEUP_B`, 46 siklus |
| Permintaan modem (`req_sta_4`) | `0x1f` pada 11 siklus | `0x0` di semua siklus |

- Hotspot membuat Wi-Fi terus aktif, sehingga bangun tiap ±0,3 detik dan
  26M yang tetap menyala sesuai harapan. Fase ini tidak menunjukkan bug
  kernel dan tidak dapat dipakai menilai tidur dalam.
- `mm_infra` dan VCP mati pada 3 dari 12 cuplikan, jadi keduanya tidak
  tertahan permanen.

**Uji ketiga pada paket yang sama.** Empat siklus terakhir, tanpa permintaan
modem (`req_sta_4 = 0x0`). Pengguna tidak menyebutkan keadaan Wi-Fi dan
Bluetooth. Semuanya dibangunkan `R12_EINT_EVENT_B`.

| Lama tidur | `26M_off_pct` | `debug_flag` | `req` |
|---|---|---|---|
| 58,9 detik | **97** | `0x110000ff` | `0x6360000` |
| 7,7 detik | **99** | `0x110000ff` | `0x6360000` |
| 26,7 detik | 0 | `0x10000000` | `0x6360430` |
| 34,9 detik | **98** | `0x110003ff` | `0x4360000` |

- Rata-rata berbobot 26M mati 77% dari 128 detik. Vcore hanya mati pada
  siklus terakhir. Pada dua siklus pertama subsistem konektivitas masih
  meminta Vcore (`CONN_VCORE_REQ`).
- Pada siklus 26,7 detik, `req` memuat `F26M`, `INFRA` dan `VRF18` dari
  perangkat lunak, dan `GCE` meminta DRAM. Penahannya belum diketahui. Baris
  `suspend warning: CG:` di dmesg dapat menunjukkannya bila terulang.
- Sebelumnya konektivitas masih menahan 26M selama satu tidur 42,4 detik
  (`CONN_SRCCLKENA`).

### Penyebab dan perbaikan

Pada paket 07.02 WIB ada 104 suspend berhasil dan 24 gagal.
`26M_off_pct` tetap 0 di seluruh 79 siklus SPM.

**Penyebab: domain daya MTK tidak pernah dimatikan.** Dua belas cuplikan
saat layar mati menunjukkan `disp`, `mdp0/1`, `ven0/1`, `vde0/1`,
`cam_vcore`, `isp_vcore`, `dp_tx` dan `mm_infra` selalu `on`. Pada sebagian
besar domain itu semua perangkatnya sudah `suspended`. Clock domain tersebut
menahan `univpll` dan `mmpll`.

- `mtk-scpsys` menyalakan hampir semua domain saat boot, lalu mengandalkan
  kernel mematikan yang menganggur.
- Kernel sekarang menahan domain yang menyala sejak boot sampai semua
  perangkat di DT punya driver. Syarat itu tidak pernah terpenuhi di X6871.
  Aturan ini ada di 7.3 dan 7.4, tetapi tidak di `android16-6.12`.
- Driver kini memasang `GENPD_FLAG_NO_STAY_ON` agar domain dapat mati
  begitu tidak dipakai.

**Yang belum diuji.** Domain ini sebelumnya tidak pernah mati, sehingga
driver yang memakai register tanpa menyalakan domainnya baru terlihat
sekarang. Video, kamera, audio dan deteksi suara **NOT RUN** di paket ini.

## Program BPF yang gagal dimuat

| Program | Penyebab | Status |
|---|---|---|
| `fuseMedia` | FUSE BPF tidak ada di 7.4 | Diketahui |
| `tranKeyTask` | `tp_sched_process_free` membaca `pid` di offset 24, padahal format baru menaruhnya di 12 | Terulang di 7.3 dan 7.4 |
| `appPrefetch` | CO-RE menolak field `folio.flags`, `page.index` dan `dentry.d_u.d_alias` yang tipenya atau letaknya berubah | Terulang di 7.3 dan 7.4 |

Berkas Android 17 asli dari HP dimuat dengan libbpf di QEMU. Hasil 7.3 dan
7.4 sama, jadi keduanya bukan regresi merge 7.4.

```text
[   14.059312] BpfLoader-rs: Error when loading /system/etc/bpf/tranKeyTask.bpf: Failed to attach prog tp_sched_process_free: failed to attach BPF program
[   14.231277] BpfLoader-rs: Error when loading /system/etc/bpf/appPrefetch.bpf: Invalid argument (os error 22)
```

- **`tranKeyTask`:** `perf_event_set_bpf_prog()` menolak dengan `EACCES`
  karena field terakhir berakhir di 20. Salinan yang offsetnya diubah ke 12
  terpasang penuh, 4 dari 4 program, di kedua kernel. `libtrankeytask` di HP
  belum diuji dengan salinan itu.
- **`appPrefetch`:** program ini dibuat untuk tata letak kernel 6.12.
  Mengoreksi `folio.flags` saja masih berhenti di `d_alias`. Berkasnya perlu
  dibangun ulang oleh pembuat firmware.
- **Jangan mengembalikan format lama di kernel.** `tranCputimeInState`
  punya varian `_v2` yang membaca offset 12 dan sekarang berjalan. Format
  tracepoint dan `folio.flags` baru juga ada di `android17-6.18`, sedangkan
  perubahan `d_alias` datang sesudahnya.

## Sumber

| Bagian | Sumber |
|---|---|
| Kernel | Fork `common` cabang `x6871-android-mainline`: `android-mainline` [`2b61eb911346`](https://android.googlesource.com/kernel/common/+/2b61eb911346e930d0453e4b405b52f6c17df1f1), lalu merge tag `v7.4` |
| Patch | 73 commit di atas merge. Hook dan perbaikan Android berasal dari `android18-7.3` dan `android17-6.18`, sisanya commit X6871 |
| Modul | Repo device dan vendor yang sama dengan 7.3. Perbedaan API ditangani dengan `LINUX_VERSION_CODE`. |

Patch `UPSTREAM`, `BACKPORT` dan `FROMGIT` dari 7.3 tidak dibawa. Isinya
sudah ada di 7.4 atau akan datang lewat merge upstream. pKVM dan Gunyah
juga tidak dibawa karena firmware X6871 tidak mendukungnya.

Tiga commit hook AOSP memuat hash asal yang tidak valid pada baris
`cherry picked from` (`db4307c8667c…`, `616412c9b516…`, `5e06e2da1824…`).
Baris itu dipertahankan apa adanya seperti di `android18-7.3`.

## Perbaikan yang wajib ada

Tanpa patch berikut kernel tetap terkompilasi, tetapi perilakunya salah.

| Masalah di 7.4 | Penanganan |
|---|---|
| Cache metadata f2fs memindahkan blok terenkripsi melewati `dm-default-key`, sehingga isi berkas di `/data` rusak | Patch AOSP `ANDROID: fix up dm-default-key on new metadata cache` |
| `CONFIG_CMDLINE` diabaikan bila bootloader mengirim cmdline, termasuk opsi `bootconfig` | Patch AOSP `CONFIG_CMDLINE_EXTEND` |
| `rlimit_nice()` di Rust Binder memicu `BUG` pada `RLIM_INFINITY` | Patch AOSP `ANDROID: rust: fix overflow in rlimit_nice()` |
| `gki_defconfig` mengaktifkan `PROVE_LOCKING` | Dimatikan di fork. Opsi lain disamakan dengan 7.3 |
| `drm_panel_add()` mendaftarkan panel sebagai bridge, sehingga konektor DSI tidak dibuat | Driver DSI mendahulukan panel |
| `drm_mode_config_reset()` tidak lagi memanggil `.reset` plane dan CRTC | Driver memakai `atomic_create_state` |
| `timer-mediatek` bawaan menjadi platform driver dan memakai nama `/sys/module/timer_mediatek`, sehingga modul vendor ditolak dan init memulai ulang ponsel | Daftar modul profil ini melepas `timer-mediatek.ko`. Driver bawaan menangani `systimer` yang sama. |
| Pemeriksaan `mmap()` baru menolak ashmem yang izin tulisnya sudah dicabut, sehingga font sistem gagal dimuat dan `system_server` berhenti | Fork mengecualikan ashmem dari pemeriksaan itu. `mprotect()` untuk menulis tetap ditolak. |
| Pemetaan privat ashmem tidak lagi dianggap memori anonim dan memicu `SIGBUS` | Fork mempertahankannya sebagai memori anonim |
| `VM_IO` tanpa `VM_PFNMAP` ditolak, termasuk halaman pelacak Mali | Driver Mali memasang `VM_PFNMAP`. Tidak ada driver aktif lain yang terdampak menurut audit sumber. |
| Proxy execution menghapus penanda tunggu memori saat tugas tidur, sehingga angka PSI yang dibaca `lmkd` salah | Patch `FROMLIST: sched/psi: Preserve sleep-persistent PSI flags on off-CPU sleeping dequeues` dari `android18-7.3` |
| Domain daya yang menyala sejak boot tidak boleh mati sebelum semua perangkat punya driver, sehingga SoC tidak mencapai tidur dalam. Berlaku juga di 7.3. | `mtk-scpsys` memasang `GENPD_FLAG_NO_STAY_ON` |
| `select_fallback_rq()` mengambil lock runqueue yang sudah dipegang `core_pause` | Modul memanggil `__select_fallback_rq()` |

## Perbedaan fitur dari 7.3

| Fitur | Keadaan |
|---|---|
| Proxy execution versi Android | Tidak ada. Kernel memakai versi upstream. |
| FUSE BPF | Tidak ada. MediaProvider memakai jalur FUSE biasa. |
| `bpf_fd_loader`, TCP ROCCET sebagai bawaan | Tidak ada. Kongesti bawaan `cubic`. |
| KMI AOSP | Tidak ada. Semua impor `vmlinux` dibatasi [daftar izin X6871](#daftar-izin-impor). |

## Daftar izin impor

[Daftar izin](../../profiles/mainline/abi/x6871/x6871.raw) berisi 2.514 simbol.
Dasarnya impor modul pada paket 7.3 yang lulus audit 8/8, bukan kandidat
7.4. Perubahan berikut diterapkan setelah ditinjau.

| Tidak dipakai lagi | Pengganti atau alasan |
|---|---|
| `mmc_alloc_host`, `mmc_free_host` | `devm_mmc_alloc_host` |
| `select_fallback_rq` | `__select_fallback_rq` |
| `snd_soc_add_component_controls` | `snd_soc_component_add_controls` |
| `snd_soc_register_component_d` | `snd_soc_register_component` |
| `arp_tbl`, `clear_page`, `serial8250_get_port` | Modul memakai API lain yang sudah diizinkan |
| `clockevents_config_and_register`, `timer_of_init` | Hanya dipakai `timer-mediatek.ko`, yang tidak dimuat di 7.4 |

Simbol baru lainnya berasal dari fungsi inline yang menjadi ekspor
(`current_is_kswapd`, `snd_soc_component_to_dapm`), helper DRM
(`drm_atomic_helper_reset_crtc`) dan driver CoreSight upstream
(`perf_event_itrace_started`).

## Memperbarui basis

1. Merge tag Linux atau `android-mainline` terbaru ke cabang fork.
2. Cari patch `ANDROID:` di `android18-7.3` yang belum ada menurut
   `Change-Id`. Periksa juga patch `FROMLIST:`. Jangan hanya memeriksa
   hook, karena perbaikan seperti `dm-default-key` dan PSI tidak
   menyebabkan galat kompilasi.
3. Bandingkan `.config` hasil build dengan profil 7.3.
4. Bandingkan isi fungsi kernel yang diimpor modul, bukan hanya prototipenya.
5. Perbaiki modul dengan satu kode yang dapat dibangun di 7.3 dan 7.4, lalu
   ulangi audit kedua profil.
