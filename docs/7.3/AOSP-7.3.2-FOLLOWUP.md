<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Analisis Pembaruan AOSP 7.3.2 Pasca-`3859d07ba248`

15 Desember 2026 · **Analisis selesai; pin aktif tetap `3859d07ba248`; kandidat `3006a2e4ab01` belum dibangun atau dipromosikan.**

> Dokumen ini menindaklanjuti [AOSP-7.3.2-PLAN.md](AOSP-7.3.2-PLAN.md)
> yang sudah selesai dan dipromosikan. Pembaruan ini tetap berada di cabang
> `android18-7.3` dan masih Linux `7.3.2`; bukan migrasi ke `7.3.3`/`7.3.4`.

`kernel/common` cabang `android18-7.3` bergerak dari `3859d07ba248` ke
`3006a2e4ab01` dengan **9 commit**, **27 file**, `+3.118`/`-4` baris. Sebagian
besar perubahan adalah driver BPF FD loader baru beserta selftest-nya. Tiga
perubahan Task Turbo yang sebelumnya dipelihara lokal sudah masuk upstream,
sehingga `task-turbo.patch` dapat menyusut. Tidak ada perubahan layout struct
inti, perubahan UAPI Binder, atau penambahan ekspor di luar dua tracepoint yang
sudah disediakan patch lokal.

## Revisi yang dibandingkan

| Komponen | Pin aktif | Kandidat |
|---|---|---|
| `kernel/common` (`android18-7.3`) | `3859d07ba248` | `3006a2e4ab01` |
| Linux / KMI | `7.3.2` / KMI 0 | `7.3.2` / KMI 0 |
| `kernel/manifest` (`common-android18-7.3`) | `738ede0f697c` | `738ede0f697c` (tetap) |
| [Superproject](https://android.googlesource.com/kernel/superproject/+/a298285e9690a33b5c457a3576f5c4e26761bda6) | `470fcf4b0177` | `a298285e9690` |
| Profil modul [`full.lock`](../../experiment/7.3/full.lock) | device `4c3b74d`, vendor `edd0f40` | sama |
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

| Bagian lokal | Commit upstream | Tindakan saat promosi |
|---|---|---|
| Deklarasi/ekspor `android_rvh_set_task_comm` dan panggilan di `__set_task_comm` | `d429a4adcb14` | Lepas dari patch lokal |
| `include/trace/hooks/futex.h`, `__futex_queue()`, ekspor `android_vh_alter_futex_plist_add` | `63bc20b5922d` | Lepas dari patch lokal |
| Header `kernel/futex/futex.h` untuk DDK di `BUILD.bazel` | `436e52177b91` | Lepas dari patch lokal |

Yang tetap lokal hanya `android_rvh_set_user_nice` (deklarasi, panggilan di
`set_user_nice()`, ekspor) dan `android_vh_cgroup_set_task` (deklarasi,
panggilan di `__cgroup1_procs_write()`, ekspor). Hook upstream ditempatkan
setelah `android_vh_task_cmdline_prio_restore`; deklarasi
`android_rvh_set_user_nice` tetap diletakkan dekat `*_set_user_nice_locked`.

Hasilnya, `task-turbo.patch` menyusut dari **10 file, `+52/-1`** menjadi
**6 file, `+15`**. `task_turbo.ko` tidak berubah; kelima hook yang diimpornya
tetap tersedia (dua sekarang dari upstream), dan `rvh-batch.patch` tetap
diperlukan untuk registrasi kelompok. [TASK-TURBO.md](../../experiment/7.3/patches/common-7.3/TASK-TURBO.md)
akan diperbarui saat pin dipromosikan.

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

Diuji pada salinan terpisah `3006a2e4ab01` dengan pin aktif tidak diubah:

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

Simulasi yang dijalankan:

- 10/10 patch `common-7.3` versi adaptasi diterapkan dengan
  `git apply --index`; `git diff --cached --check` bersih; pelepasan 10/10
  mengembalikan tree persis ke `3006a2e4ab01`; penerapan ulang juga bersih.
- `check-firmware.py`, `check-init.py` (`30` kegagalan tahap, `6` RVH penuh,
  `2` sukses, `1` RVH bersama), dan `check-defer.py` lulus.
- `72/72` unit test manifest lulus.
- **Belum dijalankan:** build penuh, `audit-m5.sh --local` 8/8, `compare-uapi.py`
  (workspace 6.18 tidak tersedia), `check-task-turbo.sh`, dan uji boot.
  Pemeriksaan header menunjukkan `binder.h` tidak berubah dan hanya ada satu
  file UAPI baru.

## Dampak ABI, modul, dan image

- **Ekspor:** rentang ini hanya menambah dua
  `EXPORT_TRACEPOINT_SYMBOL_GPL` (`android_rvh_set_task_comm` dan
  `android_vh_alter_futex_plist_add`). Keduanya sudah diekspor oleh build
  D3.1 melalui `task-turbo.patch`, sehingga setelah duplikat dilepas himpunan
  ekspor diperkirakan tetap **18.060**. Tidak ada `EXPORT_SYMBOL` baru.
- **Layout/ABI:** tidak ada perubahan pada `include/linux`, `arch/arm64/include`,
  atau `arch/x86/include`; satu-satunya perubahan UAPI adalah header baru
  `bpf_fd_loader.h`. `include/uapi/linux/android/binder.h` tidak berubah.
  `candidate.stg` harus dibandingkan dengan dump D3.1 (`2ed14af…`) saat build;
  selisih di luar dua tracepoint tersebut adalah gate untuk berhenti.
- **Modul:** `90` produksi GKI tetap; KUnit `40 → 42`; paket Single Boot
  diperkirakan tetap `502` modul (`452` objek OOT, `416` runtime) karena modul
  KUnit tidak dikemas. `full.lock` dan commit modul tidak berubah. Semua modul
  OOT tetap harus ditautkan ulang karena release kernel berubah menjadi
  `7.3.2-android18-0-g3006a2e4ab01-dirty-4k`.
- **Image:** baseline D3.1 memiliki `Image`/boot unpadded `46.641.152` B
  (standar) dan `47.153.152` B (KernelSU) di bawah batas `67.108.864` B
  (64 MiB), jadi tersisa sekitar 19 MB. Driver Rust built-in baru menambah
  ukuran; nilainya harus diukur pada build kandidat, bukan diperkirakan.
- **Build:** perubahan `gki_defconfig` (`CONFIG_ANDROID_BPF_FD_LOADER=y`, dua
  KUnit test, dan `modules_private.bzl`) mengharuskan **GKI dibangun ulang**.
  Iterasi modul saja (`refresh-full-modules.sh`) tidak cukup. Diperlukan lab
  `full` baru dari pin kandidat, bukan memakai ulang lab D3.1.
- **KernelSU:** ramdisk membawa `kernelsu.ko` untuk release pin lama. Saat
  promosi, `kernelsu.ko` dan `ramdisk/kernelsu-ramdisk-7.3.lz4` beserta
  checksum-nya harus dibangun/diperbarui untuk release baru, seperti pada
  promosi 7.3.2 sebelumnya. `M3.sha256`/`M4.sha256`, `verify-m5.py` (`PIN`),
  dan `full.lock` tidak boleh diperbarui sebelum langkah verifikasi selesai.

## Risiko dan batas verifikasi

| Area | Dampak ke X6871 | Status |
|---|---|---|
| Dua hook sched/futex | Sudah dipakai `task_turbo.ko` di D3.1; perilaku sama | Berisiko rendah; build + hook check belum |
| BPF FD loader + SELinux | Built-in, tetapi tidak ada pemanggil X6871; hanya privileged | Perlu build/ukuran/boot |
| KUnit AES | Modul uji, tidak dikemas | Perlu verifikasi daftar 90/42 |
| Kbuild `scripts_unifdef` | Hanya saat `CONFIG_HEADERS_INSTALL` | Tidak ada dampak runtime |
| STG/ABI | Diperkirakan identik dengan D3.1 | **Belum diverifikasi**; wajib `stgdiff` |
| Boot dan fungsi | Jalur aktif tidak berubah | **Belum diuji**; uji fungsional tetap ditunda |

Tidak ditemukan alasan ABI atau perilaku untuk menolak kandidat. Namun
pembaruan ini belum memiliki bukti build, audit 8/8, maupun boot; seluruh
klaim di atas adalah hasil analisis sumber dan simulasi patch.

## Rekomendasi

1. **Pertahankan pin aktif `3859d07ba248`** dan image D3.1 sampai kandidat
   melewati build penuh, audit lokal 8/8, dan uji boot. Jangan memakai ulang
   cache GKI/lab D3.1 karena `common` dan `gki_defconfig` berubah.
2. **Promosikan setelah verifikasi** dengan urutan: bekukan SHA kandidat;
   sesuaikan `pelt/multiplier.patch` dan `task-turbo.patch`; perbarui
   `TASK-TURBO.md`; perbarui pin manifest/`verify-m5.py`; bangun lab `full`
   baru; verifikasi `90` produksi + `42` KUnit, `502` modul, ukuran `Image`,
   dan `stgdiff` terhadap `2ed14af…`; jalankan `audit-m5.sh --local`;
   bangun ulang ramdisk KernelSU; lalu uji boot dengan modul D3.1 yang sama.
3. **Jangan mencampur cabang `android18-7.3-lts` (7.3.4)** ke promosi ini.
   Perpindahan ke LTS memerlukan pembaruan manifest dasar, seri patch, dan
   acuan ABI tersendiri.
4. Jika kandidat gagal di build, ABI, atau boot, pertahankan pin
   `3859d07ba248` dan catat penyebabnya di [TRACKER.md](TRACKER.md).

Hasil verifikasi yang belum dijalankan tetap dicatat sebagai **NOT RUN** sampai
build dan uji perangkat benar-benar dilakukan.
