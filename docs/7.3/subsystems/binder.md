<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rust Binder dan VIP · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../STATUS.md#transsion-ux)

Ikuti [tag pengirim](scheduler.md#sched-001) melalui transaksi satu arah ke thread penerima. Pertahankan [kontrak callback](../../../experiment/7.3/patches/common-7.3/binder/RUST-BINDER.md#kontrak-callback) dan atribusi di catatan port.

## Investigasi

### BINDER-001

**Pewarisan dan pelepasan tag sementara** · Diterapkan

Pada [jalur Binder satu arah](../../../experiment/7.3/patches/common-7.3/binder/RUST-BINDER.md#binder-satu-arah),
pengirim bertanda dapat meneruskan permintaan ke proses dengan UID
10001–10998. Setelah pengiriman berhasil, thread penerima tanpa kelas UX
memakai tag pemimpin proses tujuan atau nilai cadangan `0x523`, ditambah
bit berbagi `0x10000`. Tag sementara dilepas saat kembali mengambil kerja
proses, saat thread dilepas atau saat mode dimatikan. Tag eksplisit HAL
tetap diutamakan. VIP tetap mengambil keputusan lebih dahulu saat wakeup.

Uji pengiriman berhasil dan gagal dengan UID di dalam serta di luar
rentang. Periksa pelepasan pada pergantian kerja, keluar thread dan
mode nonaktif. Pastikan tag HAL eksplisit tetap menang dan tidak ada
prioritas sementara yang terbawa. Gunakan [simulasi UX](scheduler.md#simulasi-transsion-ux)
dan [audit KCFI](scheduler.md#pemeriksaan-scheduler-dan-dvfs). Pertahankan
pin konsumen yang cocok dengan prototipe hook di fork.
