<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 mainline · Linux 7.4

**Eksperimen untuk menyiapkan modul X6871 bagi Linux 7.4. Profil utama tetap [7.3](../7.3/README.md).**
Firmware target sama, yaitu [165SP09](../7.3/firmware/165SP09/README.md).

## Status

**Uji boot pertama di X6871 gagal pada tahap awal init.** Kernel berjalan sampai
modul ke-17, lalu init memulai ulang ponsel:

```text
[    3.177525][    T1] timer_mediatek: module is already loaded
[    3.178075][    T1] init: Failed to insmod '/lib/modules/timer-mediatek.ko' with args '': Invalid argument
[    3.181289][    T1] init: Failed to load kernel modules
```

Penyebabnya nama modul yang bentrok, lihat [perbaikannya](#perbaikan-yang-wajib-ada).
Kegagalan yang sama terulang saat paket ini dimuat di QEMU, sedangkan paket
7.3 tidak mengalaminya. **Jangan memasang image di bawah.** Uji boot paket
yang diperbaiki **NOT RUN**.

Hasil berikut untuk paket yang gagal tersebut, dikemas 27 Desember 2026
pukul 17.57 UTC (28 Desember pukul 00.57 WIB) memakai common `2d11ea256e90`,
device `a3c571fda693` dan vendor `8542cd463963`.

| Pemeriksaan | Hasil |
|---|---|
| Build kernel dan modul | Lulus, `7.4.0-android-g2d11ea256e90-x6871-rama982-4k` |
| ABI lokal | **8/8** |
| KCFI | 93 pasangan modul dan 91 pasangan image cocok. Tujuh nama di modul dan dua di image tidak memiliki pasangan. |
| Struktur privat dan layout KernelSU | Lulus, 862 layout bersama |
| QEMU ARM64 8.2.2, boot | 1/1 (7,38 detik) |
| QEMU ARM64, [stres](../7.3/validation/README.md#qemu-arm64) | 3/3 (14,50–14,70 detik), tanpa `WARNING` |
| QEMU ARM64, stres dengan KASAN HW Tags sinkron | 1/1 (24,29 detik), tanpa `WARNING` |
| Kontrol `panic` dan `timeout` | Keduanya gagal dengan kode 1 seperti yang diharapkan |
| STG, ABI resmi AOSP, boot dan fungsi di X6871 | **NOT RUN** |

| Ekspor 64 MiB | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.4.0-20261228-0057-ksu.img` | `85b39851cd7682e6fad0efa38fe456516176841bbf5d7139e8778eaf449c6201` | `7dee766130923336b041371cc11d924f` |
| `boot-x6871-rama982-7.4.0-20261228-0057.img` | `224c845b0edf0e17ff78650175a1885eb9f967a612486c1ef99a9c6370656a6d` | `34d65c94adea1a580aec40348fcb3e9f` |

QEMU memakai init uji tanpa Android, KernelSU, pemicu Single Boot atau
hardware MTK. Modul device dan vendor tidak dijalankan di sana. Ikuti
[pemeriksaan sebelum boot](../7.3/validation/boot.md#sebelum-boot) dan siapkan
image pemulihan.

**Dampak ke 7.3.** Commit modul yang sama dibangun dengan common
`9a78c7cef555` memakai `--pin`. ABI lokal 8/8 dan stres QEMU 1/1 lulus.
Pin 7.3 belum diganti. Perubahan UFS, MMC, UART, display dan Mali juga
aktif di 7.3, jadi uji boot 7.3 diperlukan sebelum pinnya dinaikkan.

## Sumber

| Bagian | Sumber |
|---|---|
| Kernel | Fork `common` cabang `x6871-android-mainline`: `android-mainline` [`2b61eb911346`](https://android.googlesource.com/kernel/common/+/2b61eb911346e930d0453e4b405b52f6c17df1f1), lalu merge tag `v7.4` |
| Patch | 70 commit di atas merge. Hook dan perbaikan Android berasal dari `android18-7.3` dan `android17-6.18`, sisanya commit X6871 |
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
   `Change-Id`. Jangan hanya memeriksa hook, karena perbaikan seperti
   `dm-default-key` tidak menyebabkan galat kompilasi.
3. Bandingkan `.config` hasil build dengan profil 7.3.
4. Bandingkan isi fungsi kernel yang diimpor modul, bukan hanya prototipenya.
5. Perbaiki modul dengan satu kode yang dapat dibangun di 7.3 dan 7.4, lalu
   ulangi audit kedua profil.
