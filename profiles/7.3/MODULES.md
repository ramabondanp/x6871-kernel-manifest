<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Pin sumber X6871 7.3

[full.lock](full.lock) mengunci commit dan tree ketiga repo sumber.
Build yang sama dapat diulang walau cabangnya sudah maju.

| Repo | Cabang | Kunci |
|---|---|---|
| [Fork common](https://github.com/ramabondanp/android_kernel_common-7.3) | `x6871-android18-7.3` | `common_commit`, `common_tree` |
| `alps-kernel_device_modules` | `x6871-android18-7.3` | `commit`, `tree` |
| `alps-vendor_mediatek_kernel_modules` | `x6871-android18-7.3` | `vendor_commit`, `vendor_tree` |

`aosp_commit` mencatat basis AOSP dari fork dan hanya dipakai untuk
dokumentasi serta pembanding ABI.

## Memperbarui pin

1. Commit perubahan di cabang repo asalnya, lalu push.
2. Ganti nilai di `full.lock` dengan hasil `git rev-parse HEAD` dan
   `git rev-parse 'HEAD^{tree}'`.
3. Jalankan [build-kernelsu.sh](build-kernelsu.sh) dari `ws`. Skrip
   mengambil commit yang belum ada, lalu [membangun bagian yang berubah](../../docs/7.3/build/README.md#iterasi-berikutnya).
   Jalankan [sync.sh](sync.sh) bila checkout di `ws` juga perlu dipindah.

Coba commit sebelum menaikkan pin dengan [opsi `--pin`](../../docs/7.3/build/README.md#uji-commit-tanpa-mengubah-pin).
Untuk rilis stable baru, ikuti [cara rebase](../../docs/7.3/LTS-MERGE.md#5-rebase-commit-x6871).
Bila pin `common` berubah, tinjau [selisih STG](../../docs/7.3/build/audit.md#diagnostik-stg).
Pertahankan DTB dan DTBO stock.

## Pemeriksaan Task Turbo

[Uji M3.3](../../docs/archive/7.3/BUILD-MILESTONES.md#uji-task-turbo-m33) mencakup
perubahan nama, nice, cgroup v1, futex dan adaptasi rwsem. [Uji M3.4](../../docs/archive/7.3/BUILD-MILESTONES.md#uji-rust-binder-m34)
memeriksa Task Turbo, VIP Engine, Hiber dan tiga konsumen VIP dengan
[hook Rust Binder](../../docs/7.3/subsystems/binder.md).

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
