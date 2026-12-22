<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Scheduler X6871 pada profil full 7.3

Dua patch pertama berasal dari eksperimen M3 pada `f737500ce56a`.
Gunakan [pin aktif](../../../local_manifest-7.3.xml). Patch seri ini
sudah terintegrasi di fork aktif; `prepare-full.sh` menyalin fork apa
adanya dan tidak menerapkan [seri](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) lagi. Berkas patch
historis impor tersedia lewat riwayat Git. Patch ketiga di direktori ini
berada setelah Rust Binder dalam seri. Pertahankan checkout utama bersih.

- **0001** mengekspor dua static key lewat GPL untuk impor aktual
  scheduler dan cpufreq_sugov_ext. Ini memperluas permukaan ekspor kernel
  eksperimen dan tidak menjadikan kedua simbol bagian dari KMI resmi.
- **0002** menambahkan tiga titik panggil dan ekspor tracepoint. Registrasi
  callback vendor disediakan oleh modul profil full. Tanpa callback, jalur pemilihan CPU dan
  penghitungan utilisasi menggunakan perilaku bawaan.
- [Alokasi data task](TASK-VENDOR-SIZE.md) mengekspor ukuran data vendor
  arm64 untuk pemeriksaan saat inisialisasi scheduler.

| Hook | Sumber dan adaptasi |
|---|---|
| android_rvh_find_new_ilb | [4466871 PS4](https://android-review.googlesource.com/c/kernel/common/+/4466871/4), deklarasi dipindahkan agar cocok dengan header pin. Nilai nr_cpu_ids meneruskan pencarian bawaan. Nilai -1 dari callback MTK membatalkan kick. Uji CPU pause dan housekeeping sebelum aktivasi. |
| android_rvh_replace_next_task_fair | [4452776 PS5](https://android-review.googlesource.com/c/kernel/common/+/4452776/5), memakai rq->donor. Periksa pemilihan VIP dengan proxy execution sebelum aktivasi. |
| android_rvh_cpu_util_cfs_boost | [3870313](https://android-review.googlesource.com/c/kernel/common/+/3870313), implementasi dari [6.18 LTS](https://android.googlesource.com/kernel/common/+/3a182c7628ca5d85d08438b5772e0033a5a6b35a/kernel/sched/fair.c). INT_MAX mempertahankan perhitungan bawaan. |

[Kontrol dan notifier PELT](../pelt/README.md) mengubah clock serta layout
`struct rq`. Gunakan [pemeriksaan hasil full](../../../../../docs/7.3/subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs)
untuk memeriksa simbol dan offset setelah audit. Perubahan
[D9](../../../../../docs/archive/7.3/SCHED-DVFS-D9.md) berada di repo device.

0001 adalah perubahan lokal. Lepas bila kedua impor hilang atau sudah
diekspor upstream. Untuk 0002, lepaskan tiap bagian setelah ekspor,
prototipe dan perilaku titik panggil setara pada pin baru. Change-Id
sesuai urutan tabel di atas adalah `Idb5a8bd5862f7dd1fa30fa99aec3b42214375915`,
`I55a0e7e794be77ba32c8adbff7b7eb2d914e4c52` dan
`I44588ef7980506aa62422805137a297f2730990c`.
