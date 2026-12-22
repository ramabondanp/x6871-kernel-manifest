<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Analisis dan Promosi AOSP 7.3.2 Pasca-`3859d07ba248`

> **Arsip historis (*read-only*):** analisis dan promosi ini sudah selesai;
> untuk status terkini, lihat [`STATUS.md`](../../7.3/STATUS.md) dan
> [`TRACKER.md`](../../7.3/TRACKER.md).

15 Desember 2026 · **Dipromosikan sebagai pin aktif `3006a2e4ab01` (commit `c56c966`) setelah build penuh, audit lokal 8/8, dan boot PASS (konfirmasi pengguna).**

> Dokumen ini menindaklanjuti [AOSP-7.3.2-PLAN.md](AOSP-7.3.2-PLAN.md)
> yang sudah selesai dan dipromosikan. Pembaruan ini tetap berada di cabang
> `android18-7.3` dan masih Linux `7.3.2`; bukan migrasi ke `7.3.3`/`7.3.4`.

`kernel/common` cabang `android18-7.3` bergerak dari `3859d07ba248` ke
`3006a2e4ab01` dengan **9 commit**, **27 file**, `+3.118`/`-4` baris. Sebagian
besar perubahan adalah driver BPF FD loader baru beserta selftest-nya. Tiga
perubahan Task Turbo yang sebelumnya dipelihara lokal sudah masuk upstream,
sehingga `task-turbo.patch` menyusut. Tidak ada perubahan layout struct inti,
perubahan UAPI Binder, atau penambahan ekspor di luar dua tracepoint yang
sudah disediakan patch lokal. Build penuh dan audit mengonfirmasi ekspor/CRC
identik dengan D3.1, `candidate.stg` identik (`2ed14af…`), dan **8/8 ABI lokal**
PASS; boot dinyatakan PASS oleh pengguna dengan rincian log belum dilampirkan.

## Revisi yang dibandingkan

| Komponen | Sebelum | Aktif setelah promosi |
|---|---|---|
| `kernel/common` (`android18-7.3`) | `3859d07ba248` | `3006a2e4ab01` |
| Linux / KMI | `7.3.2` / KMI 0 | `7.3.2` / KMI 0 |
| `kernel/manifest` (`common-android18-7.3`) | `738ede0f697c` | `738ede0f697c` (tetap) |
| [Superproject](https://android.googlesource.com/kernel/superproject/+/a298285e9690a33b5c457a3576f5c4e26761bda6) | `470fcf4b0177` | `a298285e9690` |
| Profil modul [`full.lock`](../../../experiment/7.3/full.lock) | device `4c3b74d`, vendor `edd0f40` | sama |
| ABI resmi AOSP (`gki/aarch64/abi.stg`) | **NOT RUN** | **NOT RUN** (tetap belum tersedia) |

Manifest dasar tidak berubah, sehingga 52 pin proyek dan toolchain tetap.
Yang bergerak hanya `common`; superproject mengikuti commit yang sama.
Cabang `android18-7.3-lts` adalah kanal terpisah dan pada saat analisis berada
di Linux `7.3.4` (`a86b9b16a103`); cabang itu tidak dipakai profil ini dan tidak
dicampur tanpa rencana migrasi tersendiri.

## Daftar commit kandidat

| # | Commit | Subjek | Area | Ukuran |
|---|---|---|---|---|
| 1 | `916740c91ed0` | `ANDROID: GKI: Enable AES-CCM and AES-GCM KUnit tests` | KUnit/config | 5 file, `+10` |
| 2 | `321d0be0f65e` | `ANDROID: bpf: introduce bpf_fd_loader driver` | BPF FD loader | 11 file, `+1.174` |
| 3 | `3a8312e8d823` | `ANDROID: selinux: use kernel sid for kernel-initiated bpf calls` | SELinux/BPF | 1 file, `+3/-3` |
| 4 | `7e0b29b81e9b` | `ANDROID: bpf: add selftest for bpf_fd_loader driver` | selftest BPF | 2 file, `+1.220` |
| 5 | `9cdbde0f44cf` | `ANDROID: bpf: test bpf_fd_loader with real light skeleton` | selftest BPF | 5 file, `+681/-8` |
| 6 | `d429a4adcb14` | `ANDROID: vendor_hooks: Add a hook for set_task_comm` | hook sched | 3 file, `+7` |
| 7 | `63bc20b5922d` | `ANDROID: futex: Add vendor hook for wait queue` | hook futex | 3 file, `+29/-1` |
| 8 | `436e52177b91` | `ANDROID: Expose futex header for vendor hooks` | DDK header | 1 file, `+1` |
| 9 | `3006a2e4ab01` | `FROMLIST: kbuild: serialize scripts after scripts_unifdef` | kbuild | 1 file, `+1` |

Rentang lengkap:
[`3859d07ba248..3006a2e4ab01`](https://android.googlesource.com/kernel/common/+log/3859d07ba248c7b8bb6f26391665fed28b5983d6..3006a2e4ab01222795c44a08fed0eb360fe67918).

Kelompok perubahan:

| Kelompok | Commit | File | Baris |
|---|---|---|---|
| BPF FD loader, selftest, SELinux | 2–5 | 17 | `+3.070/-3` |
| KUnit AES-CCM/AES-GCM | 1 | 5 | `+10` |
| Hook sched/futex | 6–8 | 7 | `+37/-1` |
| Kbuild `scripts_unifdef` | 9 | 1 | `+1` |

Jumlah file per kelompok dapat tumpang tindih; total unik tetap 27 file.

## Analisis perubahan

### BPF FD loader dan SELinux

`CONFIG_ANDROID_BPF_FD_LOADER=y` menambahkan driver Rust built-in
`/dev/android_bpf_loader`. Driver menerima ELF BPF light skeleton lewat
`ANDROID_BPF_FD_LOADER_IOCTL_RECEIVE_FD`, memeriksa kepemilikan eksklusif file
descriptor pemanggil, memuat program/map lewat `kern_sys_bpf()`, lalu
menjalankannya. Izin yang diperlukan `CAP_BPF` + `CAP_PERFMON` atau
`CAP_SYS_ADMIN`. Header UAPI baru adalah
`include/uapi/linux/android/bpf_fd_loader.h` dengan magic ioctl `0xBF`.

Perubahan SELinux hanya berlaku saat `uattr.is_kernel` benar:
`selinux_bpf()` mengembalikan sukses lebih awal dan `selinux_bpf_map_create()`/
`selinux_bpf_prog_load()` memakai `SECINITSID_KERNEL` sebagai source SID.
Userspace `sys_bpf()` biasa tetap memakai `current_sid()`. Policy Android yang
memakai jalur ini nanti perlu aturan `allow kernel <domain>:bpf { map_create
prog_load };`.

Jalur aktif X6871:

- Driver bersifat built-in sehingga ikut dikompilasi dan didaftarkan saat boot,
  termasuk pembuatan node perangkat. Tidak ada konsumen
  `android_bpf_loader`/`bpf_fd_loader` di repo modul device maupun vendor X6871.
- `CONFIG_BPF_PRELOAD` tidak aktif di `gki_defconfig`; satu-satunya kemunculan
  `BPF_PROG_TYPE_SYSCALL` di sisi X6871 adalah daftar enumerator ABI, bukan
  pemanggil.
- Dengan demikian tidak ada jalur boot X6871 yang memanggil driver atau
  perubahan SELinux tersebut. Permukaan serangan baru tetap ada (ioctl
  privileged), sehingga build, ukuran `Image`, dan uji boot harus memastikan
  registrasi perangkat tidak menimbulkan error.

### Hook Task Turbo yang naik ke upstream

Upstream kini menyediakan bagian yang sebelumnya ditambahkan
`task-turbo.patch`:

| Bagian lokal | Commit upstream | Status |
|---|---|---|
| Deklarasi/ekspor `android_rvh_set_task_comm` dan panggilan di `__set_task_comm` | `d429a4adcb14` | Sudah dilepas dari patch lokal |
| `include/trace/hooks/futex.h`, `__futex_queue()`, ekspor `android_vh_alter_futex_plist_add` | `63bc20b5922d` | Sudah dilepas dari patch lokal |
| Header `kernel/futex/futex.h` untuk DDK di `BUILD.bazel` | `436e52177b91` | Sudah dilepas dari patch lokal |

Yang tetap lokal hanya `android_rvh_set_user_nice` (deklarasi, panggilan di
`set_user_nice()`, ekspor) dan `android_vh_cgroup_set_task` (deklarasi,
panggilan di `__cgroup1_procs_write()`, ekspor). Hook upstream ditempatkan
setelah `android_vh_task_cmdline_prio_restore`; deklarasi
`android_rvh_set_user_nice` tetap diletakkan dekat `*_set_user_nice_locked`.

Hasilnya, `task-turbo.patch` menyusut dari **10 file, `+52/-1`** menjadi
**6 file, `+15`** dan sudah diperbarui di commit `c56c966`. `task_turbo.ko`
tidak berubah; kelima hook yang diimpornya tetap tersedia (dua sekarang dari
upstream), dan `rvh-batch.patch` tetap diperlukan untuk registrasi kelompok.
[TASK-TURBO.md](../../../experiment/7.3/patches/common-7.3/task-turbo/TASK-TURBO.md) sudah
diselaraskan.

### PELT, KUnit, dan kbuild

- **PELT:** kode `pelt/multiplier.patch` tidak berubah. Hanya konteks
  `include/trace/hooks/sched.h` yang bergeser karena upstream menambahkan
  `android_rvh_set_task_comm`; deklarasi `android_vh_sched_pelt_multiplier`
  ditempatkan setelah hook baru tersebut.
- **KUnit:** dua modul uji baru (`aes_ccm_kunit.ko`, `aes_gcm_kunit.ko`)
  didaftarkan. Jumlah modul produksi GKI tetap **90**; daftar KUnit naik
  **40 → 42**. KUnit tidak masuk `modules.json`/Single Boot. `verify-gki.py`
  membaca daftar dari `bazel/modules_private.bzl`, jadi tidak perlu daftar
  manual baru.
- **Kbuild:** `Makefile` hanya menambah `scripts: scripts_unifdef` saat
  `CONFIG_HEADERS_INSTALL`. Ini memperbaiki urutan build, bukan perilaku
  runtime.

## Kompatibilitas seri patch lokal

Diuji pada salinan terpisah `3006a2e4ab01`, lalu dipromosikan dan dibangun
penuh:

| Patch `common-7.3` | Hasil pada kandidat | Keterangan |
|---|---|---|
| `scheduler/0001-static-keys.patch` | Lulus | — |
| `scheduler/0002-vendor-hooks.patch` | Lulus | — |
| `pelt/multiplier.patch` | Perlu adaptasi konteks | 1 hunk `sched.h`; kode sama |
| `task-turbo.patch` | Perlu adaptasi | 5 bagian sudah upstream; sisakan nice + cgroup |
| `rust-binder.patch` | Lulus | — |
| `task-vendor-size.patch` | Lulus | — |
| `rvh-batch.patch` | Lulus | — |
| `binder-defer-complete.patch` | Lulus | — |
| `firmware-paths.patch` | Lulus | — |
| `firmware-paths-validation.patch` | Lulus | — |

Tiga patch `single-boot` (`loader`, `netbpfload-uname-compat`,
`selinux-firmware-load-compat`) juga lolos `git apply --check --index` di atas
seri `common-7.3` yang sudah disesuaikan. Perubahan SELinux upstream tidak
memindahkan konteks yang dipakai patch firmware.

Simulasi dan verifikasi yang dijalankan:

- 10/10 patch `common-7.3` versi adaptasi diterapkan dengan
  `git apply --index`; `git diff --cached --check` bersih; pelepasan 10/10
  mengembalikan tree persis ke `3006a2e4ab01`; penerapan ulang juga bersih.
- `check-firmware.py`, `check-init.py` (`30` kegagalan tahap, `6` RVH penuh,
  `2` sukses, `1` RVH bersama), dan `check-defer.py` lulus.
- `72/72` unit test manifest lulus.
- Build penuh lab `full-p73` + Single Boot `single-p73`: GKI `90` produksi +
  `42` KUnit, `18.060` ekspor, `502` modul (`0` unresolved, `0` CRC mismatch),
  `3/3` private struct, `97` KCFI `0` mismatch, `struct rq` 5.312 B.
- `audit-m5.sh --local` **8/8 PASS**; `candidate.stg` `2ed14af…` identik dengan
  D3.1; diagnostik `stgdiff` identik; `0` CRC mismatch, `0` non-KMI.
- `verify-m5.py` kini mengambil daftar modul GKI dari `verify-gki.py`
  (menggantikan konstanta `130`) sehingga perubahan KUnit `40 → 42` tertangani.
- Boot kandidat PASS menurut konfirmasi pengguna; rincian log `dmesg` belum
  dilampirkan.
- **Belum dijalankan:** `compare-uapi.py` (workspace 6.18 tidak tersedia),
  `check-task-turbo.sh`, dan verifikasi rincian log boot. Pemeriksaan header
  menunjukkan `binder.h` tidak berubah dan hanya ada satu file UAPI baru.

## Dampak ABI, modul, dan image

- **Ekspor:** rentang ini hanya menambah dua
  `EXPORT_TRACEPOINT_SYMBOL_GPL` (`android_rvh_set_task_comm` dan
  `android_vh_alter_futex_plist_add`). Keduanya sudah diekspor oleh build
  D3.1 melalui `task-turbo.patch`. Build penuh mengonfirmasi **18.060** ekspor;
  `Module.symvers` dan `vmlinux.symvers` identik dengan D3.1 (`0` simbol
  ditambah/dihapus, `0` CRC berubah). Tidak ada `EXPORT_SYMBOL` baru.
- **Layout/ABI:** tidak ada perubahan pada `include/linux`, `arch/arm64/include`,
  atau `arch/x86/include`; satu-satunya perubahan UAPI adalah header baru
  `bpf_fd_loader.h`. `include/uapi/linux/android/binder.h` tidak berubah.
  Audit mengonfirmasi `candidate.stg` (`2ed14af…`) identik dengan D3.1;
  `stgdiff` identik; `0` CRC mismatch dan `0` non-KMI.
- **Modul:** `90` produksi GKI tetap; KUnit `40 → 42`; paket Single Boot
  terverifikasi `502` modul (`452` objek OOT, `416` runtime) karena modul KUnit
  tidak dikemas. `full.lock` dan commit modul tidak berubah. Semua modul OOT
  ditautkan ulang karena release kernel berubah menjadi
  `7.3.2-android18-0-g3006a2e4ab01-dirty-4k`.
- **Image:** `Image`/boot unpadded tetap `46.641.152` B (standar) dan
  `47.153.152` B (KernelSU), sama dengan D3.1 dan di bawah batas `67.108.864` B
  (64 MiB); tersisa sekitar 19 MB. `Image` GKI mentah `44.896.768` B.
- **Build:** karena `gki_defconfig` berubah (`CONFIG_ANDROID_BPF_FD_LOADER=y`,
  dua KUnit test, dan `modules_private.bzl`), GKI dibangun ulang di lab `full`
  baru (`full-p73`); iterasi modul saja tidak cukup.
- **KernelSU:** tidak ada perubahan source yang diperlukan; `kernelsu.ko`
  existing lolos `check_symbol` terhadap `vmlinux` baru (semua impor ada).
  Ramdisk existing (`bbd39805…`) dipakai tanpa rebuild dan tanpa commit di
  repo KernelSU.

## Risiko dan batas verifikasi

| Area | Dampak ke X6871 | Status |
|---|---|---|
| Dua hook sched/futex | Sudah dipakai `task_turbo.ko` di D3.1; perilaku sama | Build + audit + boot PASS (konfirmasi pengguna); rincian log belum |
| BPF FD loader + SELinux | Built-in, tetapi tidak ada pemanggil X6871; hanya privileged | Build + audit + boot PASS (konfirmasi pengguna); rincian log belum |
| KUnit AES | Modul uji, tidak dikemas | Terverifikasi `90` produksi + `42` KUnit |
| Kbuild `scripts_unifdef` | Hanya saat `CONFIG_HEADERS_INSTALL` | Tidak ada dampak runtime |
| STG/ABI | Identik dengan D3.1 | **Terverifikasi**: `candidate.stg` dan `stgdiff` identik |
| Boot dan fungsi | Jalur aktif tidak berubah | **Boot PASS** (konfirmasi pengguna); uji fungsional tetap ditunda |

Kandidat sudah melewati build penuh, audit 8/8, dan boot PASS (konfirmasi
pengguna). Rincian log `dmesg` belum dilampirkan; `compare-uapi.py`,
`check-task-turbo.sh`, build independen M5.6, dan ABI resmi masih terbuka.

## Hasil promosi

1. **Pin dipromosikan** ke `3006a2e4ab01` lewat commit `c56c966`: pin
   `local_manifest-7.3.xml`/`verify-m5.py`, adaptasi patch PELT/Task Turbo,
   perbaikan deteksi daftar modul GKI, dan pembaruan `TASK-TURBO.md`.
   Workspace `common` sudah di pin tersebut.
2. **Image aktif** `7.3.2 + D3.1 + pin 3006a2e4ab01` terdaftar di
   [`STATUS.md`](BUILD-HISTORY.md#image-rujukan); modul D3.1 (`4c3b74d`/`edd0f40`)
   tidak berubah.
3. **KernelSU** tidak memerlukan perubahan atau commit; ramdisk existing tetap
   dipakai. KernelSU tetap `32769`.
4. **Tidak dicampur** dengan `android18-7.3-lts` (7.3.4). Build independen
   bersih M5.6 pada pin baru, rincian log boot, uji fungsional M7–M8, dan ABI
   resmi **NOT RUN** tetap terbuka.

Jika rincian log boot menunjukkan masalah, catat di [TRACKER.md](../../7.3/TRACKER.md);
promosi ini tidak mengubah status uji fungsional yang ditunda.
