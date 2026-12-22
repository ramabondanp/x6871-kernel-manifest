<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Alokasi data task arm64 M3.5

[Patch lokal](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/scheduler/task-vendor-size.patch) berada setelah Rust Binder di
[seri](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) sejak `f737500ce56a`. Dependensi langsungnya adalah
alokasi dinamis arm64 dan [konsumen scheduler](https://github.com/ramabondanp/alps-kernel_device_modules/commit/5f2a8be).
Pada 13 Desember 2026, pencarian Gerrit untuk cabang `android18-7.3`
belum menemukan ekspor `android_task_vendor_data_size` yang setara.

| Rujukan AOSP | Status | Change-Id |
|---|---|---|
| [4503293 PS1](https://android-review.googlesource.com/c/kernel/common/+/4503293/1) · `c61941ea8a58` | Alokasi dinamis sudah masuk pin | `I0423e13019906def9056b5835d6219c824eebc9b` |
| [4478862 PS1](https://android-review.googlesource.com/c/kernel/common/+/4478862/1) · `03b3282a15d9` | Usulan guard Kconfig ditinggalkan | `Ice341f4826baf8d20a3c846d55db5ea870753c7d` |

Kernel menetapkan `arch_task_struct_size` sebelum memproses parameter
awal. Nilai yang diterima untuk `android_arch_task_struct_size` menambah
alokasi setelah `struct task_struct`. Batasnya 512 byte. Task biasa
memakai alamat `p + 1`, sedangkan `init_task` memakai buffer statis
512 byte. Ekspor GPL lokal melaporkan selisih ukuran alokasi task biasa
dengan ukuran struktur yang dikompilasi kernel. Tanpa tambahan alokasi,
hasilnya nol. Scheduler memeriksa jumlah ini sebelum memakai ekstensi.

Lepas patch ketika pin menyediakan pemeriksaan kapasitas yang setara.
Perbarui konsumen dan periksa kembali CRC, ukuran DWARF, bootarg aktual,
jalur alokasi dan penolakan nilai terlalu kecil sebelum uji perangkat.
