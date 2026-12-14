<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Lapisan Single Boot 7.3

Seri patch pada [series](series) berlaku hanya pada salinan pengemasan
`common` di `f737500ce56a` setelah [seri M3](../common-7.3/series).

## 1. `loader.patch`

Adaptasi lokal [loader.patch](loader.patch) memakai patch 6.18 untuk
[urutan initramfs](../../../../patches/common-6.18-single-boot-initramfs-last.patch)
(`8ead2b5482e4`) dan [loader](../../../../patches/common-6.18-single-boot-modload.patch)
(`48661dd3029a`) sebagai acuan. Pada 13 Desember 2026 pencarian pesan
`SINGLE_BOOT_LOADER`, `single_boot_dlkm` dan `initramfs-last` di Gerrit
`kernel/common` cabang `android18-7.3` tidak menemukan padanan.

- Kernel membongkar initrd dari bootloader lebih dulu. Lapisan bawaan
  hanya mengisi `/lib/modules`. Keduanya berlangsung di dalam
  `scoped_with_init_fs()` sebelum `security_initramfs_populated()`.
  Pengemasan mempertahankan `CONFIG_INITRAMFS_FORCE=n` dan DTB/DTBO stock.
- Setelah `single_boot_dlkm` berhasil, worker pertama memuat modul
  tanpa kebutuhan firmware dan menyimpan modul fase kedua di memori.
  Worker kedua menunggu direktori firmware vendor. Pembacaan berkas
  modul memakai `kernel_read_file_from_path` dengan `READING_MODULE`.
  `load_module` memeriksa tanda tangan dan mengambil alih buffer.
  Buffer yang belum diserahkan dibebaskan saat timeout atau gagal
  membuat worker kedua.
- Hanya jalur internal yang mengisi `info->kargs`. Loader menggandakan
  string untuk `parse_args`. Variabel lokal `args` di 7.3 dibebaskan
  dan diatur ke NULL setelah parsing. Jalur galat memakai cleanup native.
  Pemanggil tetap memiliki string asal. Kegagalan pemuatan modul stock
  tetap dilaporkan ke userspace.
- Loader tidak menonaktifkan pemeriksaan SELinux sendiri; kompatibilitas
  `firmware_load` untuk policy vendor stock X6871 dipisahkan pada
  [§3](#3-selinux-firmware-load-compatpatch). Periksa kegagalan modul
  stock, kesiapan firmware dan batas waktu kedua worker saat M6. Rilis
  memakai `localversion` dari Kleaf tanpa suffix baru agar cocok persis
  dengan modul M3.6.

Lepas perubahan urutan jika platform sudah menempatkan lapisan modul
terakhir. Lepas loader dan trigger bersama ketika init stock dapat
menyediakan kedua fase dari set modul yang sama.

## 2. `netbpfload-uname-compat.patch`

Adaptasi lokal [netbpfload-uname-compat.patch](netbpfload-uname-compat.patch)
diterapkan setelah `loader.patch` (bergantung pada
`CONFIG_SINGLE_BOOT_LOADER` di `kernel/module/Kconfig`). Tidak ada
padanan Gerrit di `kernel/common` cabang `android18-7.3` karena ini
kompatibilitas transisi untuk booting kernel `7.3` di userspace
Android 17 (`26Q2`, `api:37.0.0=3700`).

- **Alasan:** Tethering APEX Android 17 (`372038420`, cabang
  `android17-qpr2-release`) hanya mengaktifkan varian program BPF `7.3+`
  (`ingress/stats`, `getsockopt/prog`, `setsockopt/prog` di
  `bpf/progs/netd.c`) pada `Android 18 / 27Q2+`, sedangkan varian
  `26Q2` dibatasi `< 7.3`. Akibatnya `netbpfload` men-skip ketiga
  program tersebut lalu `netd1shot` memanggil `abort()` dan memicu
  `reboot: Restarting system with command 'netd1shot-fail'`.
- **Perilaku:** di `kernel/sys.c` (`override_release()`), ketika
  `CONFIG_SINGLE_BOOT_LOADER=y`, hanya proses `euid == 0`
  (`GLOBAL_ROOT_UID`) dengan `comm` `"netbpfload"` atau `"netd"` yang
  menerima prefix rilis `6.18.255` (dengan suffix `UTS_RELEASE` asli).
  Seluruh proses lain (`init`, `bpfloader`, `uprobestatsbpfload`,
  `system_server`, `/proc/version`, `ro.kernel.version`) tetap melihat
  `7.3.1`. Tidak mengubah `UTS_RELEASE`, `VERMAGIC_STRING`, `.config`,
  maupun ekspor simbol KMI.
- **Kontrol cmdline:** aktif secara default saat
  `CONFIG_SINGLE_BOOT_LOADER=y`; dapat dimatikan tanpa rebuild lewat
  `single_boot.netbpf_uname_compat=0`.
- **Kondisi pelepasan:** hapus dari `series` saat perangkat beralih ke
  ROM Android 18 (`27Q2`) atau ketika Tethering APEX mendukung
  kombinasi `(26Q2 × 7.3)`.

## 3. `selinux-firmware-load-compat.patch`

Port dari
[common-6.18-selinux-firmware-load-compat.patch](../../../../patches/common-6.18-selinux-firmware-load-compat.patch)
(`15b092a2c7fb`, lihat panduan [SELINUX-6.18.md](../../../../docs/guides/SELINUX-6.18.md)),
diterapkan setelah `loader.patch` (bergantung pada
`CONFIG_SINGLE_BOOT_LOADER`). Tidak ada padanan Gerrit di `kernel/common`
cabang `android18-7.3` karena ini kompatibilitas untuk policy vendor
stock X6871 yang belum memberi izin `firmware_load` ke domain `kernel`.

- **Alasan:** kernel `6.18+`/`7.3` menegakkan izin SELinux
  `SYSTEM__FIRMWARE_LOAD` pada pembacaan firmware langsung
  (`READING_FIRMWARE`) maupun fallback (`LOADING_FIRMWARE`). Pada policy
  vendor stock X6871 (basis 6.12), firmware seperti `mali_csffw.bin`,
  `conninfra.cfg`, dan `haptic_ram.bin` ditolak dengan `-13` (`-EACCES`)
  ketika SELinux enforcing aktif.
- **Perilaku:** di `security/selinux/hooks.c`, ketika
  `CONFIG_SINGLE_BOOT_LOADER=y`, pemeriksaan `SYSTEM__FIRMWARE_LOAD`
  pada `selinux_kernel_read_file()` dan `selinux_kernel_load_data()`
  dilewati. Pemeriksaan modul, policy, kexec, dan sertifikat tetap
  aktif. Tidak mengubah `.config` maupun ekspor simbol KMI.
- **Kondisi pelepasan:** hapus dari `series` ketika `vendor_sepolicy.cil`
  dan `vendor_file_contexts` perangkat sudah memberi izin `firmware_load`
  yang sesuai untuk domain `kernel`.

Saat mengganti pin, uji penerapan dan pelepasan seluruh `series` serta
periksa ulang lifetime argumen, pembacaan modul, `override_release()`,
hook SELinux `firmware_load`, konfigurasi dan urutan ramdisk sebelum
relink.
