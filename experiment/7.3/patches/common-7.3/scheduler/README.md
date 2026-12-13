<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Eksperimen scheduler X6871 7.3 untuk M3

Basis kernel/common `f737500ce56abe03552e81a470e40e78f905e98f`.
Kedua patch opsional dan independen. Setup biasa tetap memakai GKI asli.
Periksa dari root workspace Repo dengan `MANIFEST_ROOT` menunjuk ke repo manifest.

```bash
patches="$MANIFEST_ROOT/experiment/7.3/patches/common-7.3/scheduler"
git -C common apply --check "$patches"/*.patch
```

Uji perubahan hanya pada salinan sumber dan output terpisah. Jangan mencampur
modul atau hasil signing dengan M1. Verifier profil standar mensyaratkan
checkout common bersih.

- **0001** mengekspor dua static key lewat GPL untuk impor aktual
  scheduler dan cpufreq_sugov_ext. Ini memperluas permukaan ekspor kernel
  eksperimen dan tidak menjadikan kedua simbol bagian dari KMI resmi.
- **0002** menambahkan tiga titik panggil dan ekspor tracepoint. Registrasi
  callback vendor disediakan oleh overlay modul profil full. Tanpa callback, jalur pemilihan CPU dan
  penghitungan utilisasi menggunakan perilaku bawaan.

| Hook | Sumber dan adaptasi |
|---|---|
| android_rvh_find_new_ilb | [4466871 PS4](https://android-review.googlesource.com/c/kernel/common/+/4466871/4), deklarasi dipindahkan agar cocok dengan header pin. Nilai nr_cpu_ids meneruskan pencarian bawaan. Nilai -1 dari callback MTK membatalkan kick. Uji CPU pause dan housekeeping sebelum aktivasi. |
| android_rvh_replace_next_task_fair | [4452776 PS5](https://android-review.googlesource.com/c/kernel/common/+/4452776/5), memakai rq->donor. Periksa pemilihan VIP dengan proxy execution sebelum aktivasi. |
| android_rvh_cpu_util_cfs_boost | [3870313](https://android-review.googlesource.com/c/kernel/common/+/3870313), implementasi dari [6.18 LTS](https://android.googlesource.com/kernel/common/+/3a182c7628ca5d85d08438b5772e0033a5a6b35a/kernel/sched/fair.c). INT_MAX mempertahankan perhitungan bawaan. |

Notifier [3860630](https://android-review.googlesource.com/c/kernel/common/+/3860630)
memerlukan [3860629](https://android-review.googlesource.com/c/kernel/common/+/3860629)
yang mengubah clock PELT dan layout struct rq. Keduanya di luar patch ini.

Uji kompilasi terbatas dengan konfigurasi MGK X6871 menghasilkan core.o,
build_policy.o, fair.o dan vendor_hooks.o. llvm-nm menunjukkan lima penanda
ekspor dan tiga referensi tracepoint di fair.o. Sebelum integrasi, periksa
Module.symvers dari build GKI eksperimen, modpost, ABI dan perilaku pada perangkat.

0001 adalah perubahan lokal. Lepas bila kedua impor hilang atau sudah
diekspor upstream. Untuk 0002, lepaskan tiap bagian setelah ekspor,
prototipe dan perilaku titik panggil setara pada pin baru. Change-Id
sesuai urutan tabel di atas adalah `Idb5a8bd5862f7dd1fa30fa99aec3b42214375915`,
`I55a0e7e794be77ba32c8adbff7b7eb2d914e4c52` dan
`I44588ef7980506aa62422805137a297f2730990c`.
