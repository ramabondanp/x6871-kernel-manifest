<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Sumber modul X6871 untuk profil full

Commit perubahan perangkat dan vendor langsung ke cabang
`x6871-android18-7.3` pada repo masing-masing. Perbarui
[full.lock](full.lock) dengan hasil `git rev-parse HEAD` dan
`git rev-parse 'HEAD^{tree}'` setelah commit tersedia di remote.
Pin ini memungkinkan build profil full diulang saat cabang sudah maju.
Gunakan `commit` dan `tree` untuk device, `vendor_commit` dan
`vendor_tree` untuk vendor. Kedua revisi minimum tetap mengikuti
[manifest](local_manifest-7.3.xml).

[prepare-full.sh](tools/build/prepare-full.sh) mengambil kedua SHA dari repo lokal
atau dari remote `alps` jika objek belum tersedia. Kedua salinan harus
bersih dan cocok dengan commit serta tree yang dikunci. Setelah pin
berubah, [selaraskan checkout](../../docs/7.3/build/manual.md#seri-patch-dan-pembaruan-pin)
dan jalankan [build-kernelsu.sh](build-kernelsu.sh) di `ws`.

[Alur satu direktori](../../docs/7.3/build/README.md#iterasi-single-boot-kernelsu-73)
menyelaraskan modul dengan GKI yang ada dan mengulang `prepare` bila
graf berubah. Saat pin fork berubah dengan konfigurasi yang sama,
skrip memperbarui lab dan mengganti work M4. Perubahan konfigurasi
GKI atau toolchain mengganti keduanya.

Commit perubahan kernel di [fork X6871](https://github.com/ramabondanp/android_kernel_common-7.3)
lalu perbarui pin `common` di [manifest](local_manifest-7.3.xml).

## Pemeriksaan Task Turbo

[Uji M3.3](../../docs/archive/7.3/BUILD-MILESTONES.md#uji-task-turbo-m33) mencakup
perubahan nama, nice, cgroup v1, futex dan adaptasi rwsem. [Uji M3.4](../../docs/archive/7.3/BUILD-MILESTONES.md#uji-rust-binder-m34)
memeriksa Task Turbo, VIP Engine, Hiber dan tiga konsumen VIP dengan
[hook Rust Binder](../../docs/7.3/subsystems/binder.md). Profil minimum dan `full`
memakai pin fork yang sama dengan pilihan modul berbeda.

## Pemeriksaan scheduler

Mulai dari [pemeriksaan hasil full](../../docs/7.3/subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs).
Untuk `trans_sched.ko`, jalankan [simulasi UX](../../docs/7.3/subsystems/scheduler.md#simulasi-transsion-ux)
sebelum build. Audit profil `full` memeriksa penyedia tabel hook di `scheduler.ko`.
Lihat [D9](../../docs/archive/7.3/SCHED-DVFS-D9.md) untuk keputusan di repo device
dan [catatan scheduler](../../docs/7.3/subsystems/scheduler.md) untuk patch common.

- [Alokasi data task arm64](../../docs/7.3/subsystems/scheduler.md)
  diperiksa saat inisialisasi scheduler. Uji juga ketika parameter
  awal hilang, terlalu kecil atau melebihi 512 byte.

- `sched_pause_init` mendaftarkan pemilih CPU NOHZ. Pada pin ini
  `HK_TYPE_MISC` adalah alias `HK_TYPE_KERNEL_NOISE`. Periksa CPU pause,
  resume, pilihan SMT dan kondisi tanpa kandidat saat uji perangkat.
- `mtk_scheduler_init` memakai callback dari `cpufreq_sugov_ext`.
  Periksa hasil penghitungan utilisasi dan dependensi saat modpost.
- `register_vip_hooks` memasang pemilih VIP setelah inisialisasi antrean.
  Pertahankan hasil EEVDF bila kelas, status antrean, proxy execution
  atau pembatasan bandwidth membuat task VIP tidak dapat dipilih.
  Periksa status VIP dari firmware dan perilaku migrasi saat runtime.
- Periksa respons notifier PELT saat multiplier berubah, clock idle DPT
  dan waktu eksekusi VIP. Lihat [kontrol PELT](../../docs/7.3/subsystems/scheduler.md).
