<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Overlay modul X6871 untuk profil full

`scheduler.patch` adalah perubahan lokal pada `alps-kernel_device_modules`
di `4a8f0e0df7ebb2d3c06a79e616ff6c21b7f2dad3`. Terapkan setelah
[seri scheduler GKI](../common-7.3/scheduler/README.md). Pertahankan
checkout minimum agar tetap bisa dibangun tanpa ekspor tambahan.

- `sched_pause_init` mendaftarkan pemilih CPU NOHZ. Pada pin ini
  `HK_TYPE_MISC` adalah alias `HK_TYPE_KERNEL_NOISE`. Periksa CPU pause,
  resume, pilihan SMT dan kondisi tanpa kandidat saat uji perangkat.
- `mtk_scheduler_init` memakai callback dari `cpufreq_sugov_ext`.
  Periksa hasil penghitungan utilisasi dan dependensi saat modpost.
- `register_vip_hooks` memasang pemilih VIP setelah inisialisasi antrean.
  Pertahankan hasil EEVDF bila kelas, status antrean, proxy execution
  atau pembatasan bandwidth membuat task VIP tidak dapat dipilih.
  Periksa status VIP dari firmware dan perilaku migrasi saat runtime.

Lepaskan overlay setelah registrasi setara tersedia di pin modul dan
dependensi hook tersedia di GKI yang dipakai profil itu. Catat kegagalan
registrasi di log perangkat. Bukti impor ELF tidak membuktikan registrasi
berhasil saat boot.
