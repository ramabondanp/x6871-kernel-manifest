<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Multiplier PELT untuk X6871 7.3

Basis awal `common` adalah `f737500ce56a` setelah seri scheduler. Adaptasi
berasal dari dua perubahan AOSP android17-6.18.

| Sumber | Commit | Change-Id |
|---|---|---|
| [Kontrol multiplier PS6](https://android-review.googlesource.com/c/kernel/common/+/3860629/6) | `bc7dd5c786f5` | `Id379ff3cf07733ae63a854bc1e5af64426576788` |
| [Notifier PS7](https://android-review.googlesource.com/c/kernel/common/+/3860630/7) | `598e1ecfa6dd` | `I10e3436a986dd5dd7d375460922407666f27739d` |

Pertahankan default 1. Validasi nilai 1, 2 atau 4 sebelum memanggil
notifier. Bila callback menolak perubahan, pulihkan nilai lama tanpa
mengubah faktor pengali. Jangan membawa dump ABI 6.18 ke 7.3.

[Modul profil full](../../../MODULES.md) sejak commit `e70693010aa7`
bergantung pada kontrol dan notifier ini serta commit scheduler
`ff2fc9a7afa3`. Sinkronkan
clock idle DPT dengan clock PELT yang diskalakan. Pertahankan clock
eksekusi biasa untuk perhitungan waktu VIP. Jalur Gearless tetap
mengikuti konfigurasi perangkat.

Lepas patch ketika upstream menyediakan kontrol, clock dan notifier
yang setara. Audit ulang offset, migrasi task, transisi idle, perilaku
DPT dan perubahan multiplier saat runtime sebelum menyatakan paritas.
