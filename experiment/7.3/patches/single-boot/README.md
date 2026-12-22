<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Lapisan Single Boot 7.3

Seri patch pada [series](series) berlaku pada salinan [pin fork M3](../../local_manifest-7.3.xml).
Alur lama menerapkannya di M4. [Relink bawaan](../../../../docs/7.3/build/manual.md#uji-relink-dari-objek-m3)
menerapkan seri di lab M3 sebelum GKI dibangun.

## 1. `loader.patch`

Adaptasi lokal [loader.patch](loader.patch) memakai patch 6.18 untuk
[urutan initramfs](../../../../patches/common-6.18-single-boot-initramfs-last.patch)
(`8ead2b5482e4`) dan [loader](../../../../patches/common-6.18-single-boot-modload.patch)
(`48661dd3029a`) sebagai acuan. Pada 13 Desember 2026 pencarian pesan
`SINGLE_BOOT_LOADER`, `single_boot_dlkm` dan `initramfs-last` di Gerrit
`kernel/common` cabang `android18-7.3` tidak menemukan padanan.

- Dengan loader aktif, kernel membongkar initrd dari bootloader lebih dulu.
  Saat loader mati, urutan asli kernel tetap berlaku. Lapisan bawaan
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
  Proses lain tetap melihat versi numerik 7.3.x. Patch mempertahankan
  `UTS_RELEASE`, `VERMAGIC_STRING`, `.config` dan ekspor simbol KMI.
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

## 4. `vintf-uname-compat.patch`

[Patch lokal](vintf-uname-compat.patch) untuk X6871 di atas
fork M3 dipasang terakhir setelah ketiga patch M4 lainnya.
Memerlukan `CONFIG_SINGLE_BOOT_LOADER` dari `loader.patch`. Pencarian
`libvintf` dan `gkiAndroidReleaseToLevel` di Gerrit `kernel/common`
pada 20 Desember 2026 tidak menemukan padanan. Perubahan
[2903468](https://android-review.googlesource.com/c/platform/system/libvintf/+/2903468)
ada di userspace dan tidak menambah pemetaan Android 18 pada ROM ini.

- [Android 16](https://android.googlesource.com/platform/system/libvintf/+/refs/heads/android16-release/RuntimeInfo.cpp)
  memanggil `LOG(FATAL)` saat memetakan rilis GKI Android 18.
  [Fetcher](https://android.googlesource.com/platform/system/libvintf/+/refs/heads/android16-release/RuntimeInfo-target.cpp)
  dapat memakai versi numerik jika rilis tidak cocok dengan format GKI.
- Pada `newuname`, ubah pemisah pertama `-android18-0-` menjadi
  `+android18-0-` hanya dalam salinan lokal untuk thread `ActivityManager`
  milik `system_server` dengan UID efektif 1000. Semua panggilan thread
  tersebut terkena, termasuk di Android 17. Nama proses dan thread
  hanya memilih format rilis. Pemeriksaan izin tidak berubah.
- `libvintf` dapat mengambil level kernel dari manifest HAL perangkat.
  Periksa hasil kompatibilitas VINTF di kedua ROM. `UTS_RELEASE`,
  `/proc/version`, `vermagic` dan KMI tetap mengikuti build.
- Matikan dengan `single_boot.vintf_uname_compat=0` pada cmdline kernel.
  Lepas patch setelah seluruh ROM target mendukung pemetaan GKI 18
  dan dapat boot dengan mode dimatikan.

Saat mengganti pin, uji penerapan dan pelepasan seluruh `series` serta
periksa ulang lifetime argumen, pembacaan modul, `override_release()`,
hook SELinux `firmware_load`, konfigurasi dan urutan ramdisk sebelum
relink.

## 5. Optimasi Kbuild di lab 7.3

Dua patch terakhir memakai sumber dari
[Linux upstream](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/).
Header masing-masing patch mencatat pin dasar, SHA lengkap, penulis dan
urutan commit. Pencarian judul di Gerrit `kernel/common` cabang
`android18-7.3` pada 22 Desember 2026 tidak menemukan padanan.

1. [kbuild-link.patch](kbuild-link.patch) mengindeks token kallsyms dan
   memakai data biner untuk assembler. Helper ELF mendahului pembacaan
   langsung vmlinux. Filter nama kosong menangani simbol lokal ARM64.
   Perbaikan parser sorttable mendahului penghapusan pengurutan nm.
2. [kbuild-modules.patch](kbuild-modules.patch) menghitung keanggotaan
   objek sekali per direktori dan menyimpan hasil pemeriksaan tujuan
   relokasi per section sumber di modpost. Generator metadata modul
   Android tetap memakai C.

Gunakan relink bawaan untuk mengukur kedua tahap. Dalam mode lama
`--no-reuse-gki`, seri baru diterapkan saat M4 sehingga waktu M3
tidak mengukur optimasi ini. Pisahkan build awal, build tanpa perubahan
dan relink setelah perubahan initramfs. Bandingkan System.map,
objek kallsyms, CRC dan metadata modul. Catat hasil audit di
[status 7.3](../../../../docs/7.3/STATUS.md).

Lepas tiap kelompok saat pin fork sudah memuat perubahan setara.
Jika hanya sebagian masuk, susun ulang dari commit yang tersisa
dengan mempertahankan dependensi dan uji penerapan serta pelepasan seri.

### Tahap 3, belum diterapkan

Uji kering `f803efdb18` setelah kedua patch di atas menemukan satu
konflik di `scripts/mod/modpost.c`. Penggantian `add_header()` harus
memindahkan `scmversion` ke `add_asm_header()` setelah `intree`, hanya
jika `module_scmversion[0]` terisi. Pada build 20261222-1335, semua 132
deskriptor GKI memuat tag itu. Tiga kelompok lainnya tidak memuatnya.
Pertahankan argumen Android `-v`, `get_symbol_flags()` dengan
`KSYM_FLAG_PROTECTED` dan `add_protected_exports()` di jalur
`.vmlinux.export.c`. Build notrim ini tidak menghasilkan baris
`PROTECT_EXPORT` sehingga belum menguji kasus positif tersebut.

Uji terpisah pada salinan `scripts/Makefile.modfinal` memastikan
`87680788b2` dapat diterapkan setelah perubahan Makefile dari
`f803efdb18`. Ukuran kelompok 128 menghasilkan 2, 2, 4 dan 4 kelompok
untuk GKI, in-tree MGK, OOT dan pilihan perangkat. Ukur biaya sub-make
pada empat vCPU dengan jobserver M3 sebelum mengaktifkan batching.

Uji konversi assembly sendiri dahulu. Gunakan offset dari konfigurasi
masing-masing, bandingkan isi dan relokasi `.gnu.linkonce.this_module`,
`.modinfo`, ekspor PREL32, flag simbol, CRC dasar dan versi panjang.
Periksa BTF, KCFI, tanda tangan modul GKI dan ABI M5 sebelum mengukur
batching secara terpisah.
