<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Perubahan upstream Linux di fork common X6871

Pilih subsistem untuk menelusuri **40 commit upstream** yang diterapkan
di fork `common`. Setiap tabel memasangkan patch Linux dengan commit
di fork sesuai urutan penerapannya. Perbaikan khusus vendor dan
konfigurasi lokal dicatat terpisah. Saat rebase, jalankan
[audit manual](#audit-manual) lalu tinjau [dependensi dan status](#dependensi-dan-status).

| Subsistem | Commit | Perubahan |
|---|---:|---|
| [Memori](#memori) | 21 | [Tabel swap](#tabel-swap), [MGLRU](#mglru), [Page cache](#page-cache), [Zram](#zram), [Memori bersama](#memori-bersama), [swap folio besar](#swap-folio-besar) dan [SLUB](#slub) |
| [Blok](#blok) | 1 | Merge permintaan blok pada jalur I/O acak |
| [Scheduler](#scheduler-eevdf) | 4 | Perlindungan slice dan wakeup pada EEVDF |
| [Jaringan](#tcp-roccet) | 2 | Kontrol kemacetan TCP ROCCET |
| [Kbuild](#kbuild) | 11 | Kallsyms, modpost dan finalisasi modul |

Riwayat fork dimulai setelah [basis AOSP](https://android.googlesource.com/kernel/common/+/4361506772cb79730577adc5bab03d340b647dbc)
dan berakhir di [`03639c96e42e`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/03639c96e42e9de8913ce3df56d59beab91b209f).
Untuk hasil dan batas pengujian, lihat [audit paket 7.3.6](STATUS.md#build-lokal-736)
dan [matriks perangkat](validation/README.md).

## Memori

### Tabel swap

Saat alokasi tabel harus tidur, pemilik cluster bisa berubah selama
kunci dilepas. Seri ini menangani cluster tanpa tabel, mencegah akses
melalui pointer kosong dan memeriksa ulang kepemilikan sebelum tabel
dipublikasikan. [Riwayat swap](subsystems/memory.md) juga mencatat SHA
pada cabang stable. Tabel ini memakai SHA asli dari repo Linus.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`f6f10d976c8a`](https://github.com/torvalds/linux/commit/f6f10d976c8ad7c96c33eb90ef071e15f79010b6) | [`70e77a4770eb`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/70e77a4770eb6deae313a8e21323c067d625c621) | mm/swap: skip relocation of tableless clusters | v7.4 | Active |
| [`103e9222968e`](https://github.com/torvalds/linux/commit/103e9222968e9fefcdf8c4be0c60c647e0577e29) | [`ed9f21d437e0`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ed9f21d437e0bd59338130724253977bc99fb2c1) | mm, swap: fix potential NULL dereference when trying a sleep table allocation | v7.4 | Active |
| [`afc0507d6e15`](https://github.com/torvalds/linux/commit/afc0507d6e15cb21244f2b570dd57ced09375350) | [`55ebdeee0aaa`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/55ebdeee0aaa9b828a808c75260a707933ef5782) | mm/swap: publish cluster tables after reacquiring allocator locks | v7.4 | Active |

### MGLRU

Saat generasi tertua dikosongkan, MGLRU memisahkan pembaruan generasi
folio dari pencatatan jumlah halaman. Pemindahan folio dan pembaruan
penghitung dilakukan per kelompok. Folio yang sudah naik generasi saat
aging tidak ikut dihitung sebagai folio yang dilindungi. Untuk mengukur
dampak, bandingkan reclaim dan refault pada [pin berurutan](STATUS.md#fork-common)
dengan tekanan memori dan konfigurasi zram yang sama.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`798a6ca31cc7`](https://github.com/torvalds/linux/commit/798a6ca31cc7b643ca0b5a676ccb3c5e68afce5b) | [`bc33092f715e`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/bc33092f715e0106638acde2a90ee135b821a31f) | mm/mglru: separate folio generation update from LRU accounting | v7.4 | Active |
| [`85dd75276d50`](https://github.com/torvalds/linux/commit/85dd75276d50bcaee8e4f0eab68561681ae3d46a) | [`3e9549de769f`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/3e9549de769f771af5d35a9c4e354d4c0ed43340) | mm/mglru: batch update lrugen->nr_pages in inc_min_seq() | v7.4 | Active |
| [`e90113a8e0e8`](https://github.com/torvalds/linux/commit/e90113a8e0e8383e8d71ceb4c8926e8aa629f547) | [`a65b0b1de88c`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/a65b0b1de88c92bea1f46120a5482243c7b58811) | mm/mglru: enhance cold/hot inversion handling in inc_min_seq() | v7.4 | Active |
| [`8c1731cfd72b`](https://github.com/torvalds/linux/commit/8c1731cfd72b831e0bcaee52d1b7660f28e3602b) | [`1f9c43ea5be7`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/1f9c43ea5be7085664dc25005b4fb1097db9276b) | mm/mglru: exclude folios promoted by aging from protected in inc_min_seq() | v7.4 | Active |
| [`6897e879c32c`](https://github.com/torvalds/linux/commit/6897e879c32c94dec5946fb66ab78c8a0298f87c) | [`100745c8274a`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/100745c8274a00922128e6b956e37ad2c9e45a1f) | mm/mglru: make LRU folio prefetch helper an inline function | v7.4 | Active |
| [`5d3664f070f0`](https://github.com/torvalds/linux/commit/5d3664f070f04262a9be95ff295541993a2f0c39) | [`b63afe9e132d`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/b63afe9e132d2a79663ae0fdba56858a3103b404) | mm/mglru: move folios from oldest gen to second-oldest gen from head to tail | v7.4 | Active |
| [`3d4bbd98b369`](https://github.com/torvalds/linux/commit/3d4bbd98b369c54e36c92873cb029d8826b3ceaa) | [`d9f0a14550ab`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/d9f0a14550abf0b66c06b2631634334dec21ddab) | mm/mglru: batch move folios to the second-oldest gen's LRU | v7.4 | Active |
| [`9de3e5d3cec1`](https://github.com/torvalds/linux/commit/9de3e5d3cec1a8b3009be3af267d0ae59473e1b0) | [`46cd7e129d9a`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/46cd7e129d9a3f24584b2fffebf31ea39f67a8d7) | mm/mglru: reduce LRU lock contention by shrinking folio batches in inc_min_seq | mainline | Active |
| [`e2366095bced`](https://github.com/torvalds/linux/commit/e2366095bced2ac4a804293ca9ab7e7a520a4efd) | [`de1db13f749a`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/de1db13f749a4b63eda796855065c00a3ec2f874) | mm/mglru: avoid redundant rotations of young memcgs | mainline | Active |
| [`95f73c733d6c`](https://github.com/torvalds/linux/commit/95f73c733d6ce7cde0020a6374b141f04543afc4) | [`5f2c77803f1b`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/5f2c77803f1bf6e79c23ae039166bf4864753f53) | mm/mglru: prefetch the previous folio in scan_folios() | mainline | Active |

### Page cache

Penghapusan folio membersihkan tanda XArray satu kali saat tidak ada
shadow entry. Jalur ini dipakai `POSIX_FADV_DONTNEED` dan `drop_caches`.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`22e5858710d8`](https://github.com/torvalds/linux/commit/22e5858710d8150e04f41693b12673d701badc06) | [`cd9ed287577e`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/cd9ed287577ee09666e0fd86f76162fa4756e9ef) | mm/filemap: clear page cache marks once when removing a folio | mainline | Active |

### Zram

zsmalloc membebaskan halaman zspage per kelompok. ZRAM dan
ZSMALLOC aktif sebagai modul pada X6871.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`8934f89c72b6`](https://github.com/torvalds/linux/commit/8934f89c72b695abbb6461d94b74d58d4cda3726) | [`ad236a618377`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ad236a61837703d500f4508089b950370706f9cf) | zsmalloc: free a zspage's pages in one batch | mainline | Active |

### Memori bersama

Truncate, hole punch dan close memfd menghapus folio shmem per
kelompok. Pengisian nol kedua dilewati saat `init_on_alloc=1` sudah
membersihkan halaman baru.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`3f5da9c183dc`](https://github.com/torvalds/linux/commit/3f5da9c183dc0695c03a384f44613111716fabb3) | [`1249338568bc`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/1249338568bc9a383ba79f2355407df69fd9ef53) | mm/shmem: remove truncated folios from the page cache in batches | mainline | Active |
| [`0cae7055c03b`](https://github.com/torvalds/linux/commit/0cae7055c03bb325406c60bd97cae54f1fbc9f23) | [`03639c96e42e`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/03639c96e42e9de8913ce3df56d59beab91b209f) | mm/shmem: avoid zeroing new folios twice with init_on_alloc=1 | mainline | Active |

### Swap folio besar

`page_counter_margin()` membantu menghitung sisa kuota dalam hierarki
memcg. `folio_alloc_swap()` mengembalikan `-E2BIG` bila folio lebih kecil
masih berpeluang memperoleh ruang. Dengan informasi itu, vmscan dan
shmem dapat menghindari pemecahan folio ketika swap sudah habis.
Uji kondisi kehabisan ruang global dan batas swap memcg secara terpisah.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`56b351d00a82`](https://github.com/torvalds/linux/commit/56b351d00a824598acf7b99fd59e518e78658e6f) | [`c9180e115b86`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c9180e115b86353fe0e0be7ec6e0aebd707d77f7) | mm: add page_counter_margin() | v7.4 | Active |
| [`c50c376e1fd6`](https://github.com/torvalds/linux/commit/c50c376e1fd69c9dd9f4908eadc757490fc884a9) | [`0ea27f028b81`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/0ea27f028b81e6155db6bd5eeabaac8c6fe344a5) | mm: distinguish large folio swap allocation failures | v7.4 | Active |
| [`696444530a9b`](https://github.com/torvalds/linux/commit/696444530a9be6eacae457f68fe5269d6eb6ce57) | [`ddd243f4f76e`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ddd243f4f76e467f5978ad3760ced26b6117f3a4) | mm/vmscan: avoid pointless large folio splits without swap | v7.4 | Active |
| [`5e3bd0c75c61`](https://github.com/torvalds/linux/commit/5e3bd0c75c61a1a77c7f04f2d16696db9a245477) | [`40b003bc83ad`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/40b003bc83add29e435fbe21f948a891f93c4850) | mm/shmem: split large folios only on -E2BIG | v7.4 | Active |

### SLUB

Saat mengisi ulang kumpulan objek slab (*sheaf*), SLUB mengambil
objek dari cadangan bersama (*barn*) lebih dulu dan menyimpan sisanya.
Dengan begitu, tersedia ruang untuk objek yang dikembalikan lewat
`kfree_rcu()`. [Uji boot SLUB](validation/history.md#boot-pin-slub)
belum mengukur latensi alokasi atau stabilitas saat memori menipis.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`1b87ea06a34b`](https://github.com/torvalds/linux/commit/1b87ea06a34b213e45e3e0c4effd5043f15046ed) | [`a31fb1bd7ab4`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/a31fb1bd7ab426b14d90fb018e225aafa9a242b2) | mm/slub: refill prefilled sheaves from the barn | v7.4 | Active |

## Blok

Kedekatan sektor diperiksa sebelum pemeriksaan cgroup, konteks
kripto dan integritas, sehingga permintaan yang tidak dapat digabung
tidak membayar biaya tersebut. Berlaku untuk baca acak userdata pada
UFS terenkripsi.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`5705367ccee6`](https://github.com/torvalds/linux/commit/5705367ccee679a30c5b85e9981766afb08f82fa) | [`29faa7a10523`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/29faa7a10523d1b0016ef2f4622e21ea0759eb7b) | block: check request adjacency before blk_rq_merge_ok() | mainline | Active |

## Scheduler EEVDF

Seri ini membatasi perlindungan waktu eksekusi tugas aktif hingga
satu slice minimum dan menyelaraskan perhitungan `vprot`. Kasus utama
untuk diuji adalah beberapa tugas dengan slice pendek yang bangun
bersamaan. Bandingkan latensi dari wakeup hingga tugas mulai berjalan.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`aae2a33ea662`](https://github.com/torvalds/linux/commit/aae2a33ea66299f39252bc1891bb4f05f631255d) | [`ddec890d6e13`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ddec890d6e13624273ad8b2ad61aecb6711bfa9b) | sched/eevdf: Ensure that vprot will never go above a min slice | v7.4 | Active |
| [`4bf32ec3327d`](https://github.com/torvalds/linux/commit/4bf32ec3327d2d2286e96508cd128ce1592f43ce) | [`16a027a876b3`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/16a027a876b33149239a00d4b6485164750f716b) | sched/eevdf: Align update_protect_slice to set_protect_slice | v7.4 | Active |
| [`d2e010082757`](https://github.com/torvalds/linux/commit/d2e0100827578641df2f85546bdb57bb1d8ff55b) | [`b106f20bfc30`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/b106f20bfc30fd8f14c0c6353a6df18a96668ebc) | sched/eevdf: Handle more short slice waking cases | v7.4 | Active |
| [`b0f1d7a34d30`](https://github.com/torvalds/linux/commit/b0f1d7a34d3099973f1ba45d1ce6f36578e510a2) | [`7fd1b3b5e456`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/7fd1b3b5e456b566dbd0d4f6e5bc1b14d5e64fe5) | sched/eevdf: Remove redundant RUN_TO_PARITY check | v7.4 | Active |

## TCP ROCCET

Commit pertama menambahkan algoritme pengendalian kemacetan TCP ROCCET.
Commit kedua menolak nilai `bic_scale` yang membuat perhitungan
`cube_rtt_scale` meluap. Pemilihan algoritme bawaan dilakukan terpisah.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`819d59638796`](https://github.com/torvalds/linux/commit/819d5963879630cde5811b14f29514e7ea457229) | [`7d7798c14362`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/7d7798c1436275fba67989e1d0b43621f596ecb8) | tcp: Add TCP ROCCET congestion control module. | v7.4 | Active |
| [`22a5b61129a3`](https://github.com/torvalds/linux/commit/22a5b61129a3b1bc80b6ef7693979265938fa26f) | [`608a65a644d0`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/608a65a644d0e46b9b5ff6381d9027c382550fd3) | tcp: roccet: reject bic_scale values that overflow cube_rtt_scale | v7.4 | Active |

## Kbuild

Tujuh commit tahap 1 mempercepat pembuatan tabel simbol dan
`System.map`. Pada [uji terpisah](STATUS.md#pengukuran-kbuild-tahap-1-dan-2),
median waktu pembuatan `System.map` dan perakitan kallsyms pada putaran
kedua turun dari 4,7525 menjadi 1,2166 detik. Angka ini hanya mengukur
langkah tersebut.

- [Tahap 2](STATUS.md#pengukuran-kbuild-tahap-1-dan-2) menghitung status
  objek per berkas dan menyimpan hasil pemeriksaan relokasi di modpost.
  Uji waktu modpost hanya mengukur perubahan kedua.
- [Tahap 3A](STATUS.md#build-lokal-kbuild-tahap-3a) menghasilkan deskriptor
  modul dalam assembly. Backport di fork mempertahankan `scmversion`
  Android saat modpost dijalankan dengan `-v`.
- [Tahap 3B](STATUS.md#finalisasi-modul-per-kelompok) membagi finalisasi
  modul menjadi beberapa kelompok. Penghematan terukur pada pemeriksaan
  tanpa perubahan. Waktu perakitan dan linking masih dalam variasi uji.

| Tahap | Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|---|
| 1 | [`6f014bf46faf`](https://github.com/torvalds/linux/commit/6f014bf46faf1645b6336f47390167de5c88e9d1) | [`e60e71c60010`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/e60e71c600108b214da53b582eaef28361608784) | kallsyms: index symbols by token to speed up table compression | v7.4 | Active |
| 1 | [`83da9f3197e5`](https://github.com/torvalds/linux/commit/83da9f3197e50d2e2c5b8b8d8358b6be6e867d7f) | [`869444364d78`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/869444364d7836cd8f7766fb7b5f0e7958b9a5d2) | kallsyms: output binary data to speed output and kallsyms assembly | v7.4 | Active |
| 1 | [`5005f8043c09`](https://github.com/torvalds/linux/commit/5005f8043c092777b853663845da8facb5eb1385) | [`0562e2ed011c`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/0562e2ed011cbb9096e1f913f74edfc85d625347) | elf-parse: add section flags, symbol binding and mapping helpers | v7.4 | Active |
| 1 | [`531980b4b17e`](https://github.com/torvalds/linux/commit/531980b4b17e916f5955bcc53a188827624f5a0f) | [`2bcb337fc1bb`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/2bcb337fc1bb89300951030f2fd07bfbbe492740) | kallsyms: reimplement mksysmap in C | v7.4 | Active |
| 1 | [`a9690d17841d`](https://github.com/torvalds/linux/commit/a9690d17841dd050820909073ff2900ffa2b482a) | [`b5ea17c96624`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/b5ea17c9662444257ea1a0df2e39ef69c7fca87f) | kallsyms: Omit unnamed local symbols from System.map and kallsyms | v7.4 | Active |
| 1 | [`4719513c0fa2`](https://github.com/torvalds/linux/commit/4719513c0fa2a39a2410448120a83cb1a416b194) | [`e1cd20060603`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/e1cd2006060355cd9548f42a8637a7348856b2d7) | sorttable: parse nm output correctly | v7.4 | Active |
| 1 | [`c2970d8b52d1`](https://github.com/torvalds/linux/commit/c2970d8b52d132bf5152fba592205a2204d7be5a) | [`69e479f6f3df`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/69e479f6f3dfb4c0642b134947e44acf173eb673) | kbuild: do not sort nm output where the order is irrelevant | v7.4 | Active |
| 2 | [`678cc7a22108`](https://github.com/torvalds/linux/commit/678cc7a221085a30acc0ea9a7c0fd0c501551582) | [`31b85a9c45d0`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/31b85a9c45d00d47e0f4ea28cd18fc57f6508808) | kbuild: calculate list, composite object state per object | mainline | Active |
| 2 | [`57145cdb65a6`](https://github.com/torvalds/linux/commit/57145cdb65a68d9190a54e6e371cf223d143e946) | [`2ae21add2d27`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/2ae21add2d276271146b10366083813715361969) | modpost: cache section relocation mismatch state | mainline | Active |
| 3A | [`f803efdb1874`](https://github.com/torvalds/linux/commit/f803efdb18742b4790a7683e81aed3270f47ec40) | [`0b73a390245b`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/0b73a390245ba970d9841ca3e36af8dd7c525a9d) | modpost: emit module descriptors as assembly | mainline | Active |
| 3B | [`87680788b26d`](https://github.com/torvalds/linux/commit/87680788b26d3e497201c0dbdb33f5f33023885f) | [`2857b67c4e63`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/2857b67c4e63b3f664f07607b02bf3ef2c17de78) | kbuild: batch module finalisation | mainline | Active |

## Asal dan pemeliharaan

Pada pin ini, 28 commit masuk dalam [rilis Linux 7.4](https://github.com/torvalds/linux/commit/87b69755cfd30f028f8f8822a7f1ea88036f7d88).
Empat commit Kbuild tahap 2 hingga 3B berasal dari
[mainline saat pengambilan](https://github.com/torvalds/linux/commit/c912c0c963de8cfd561de2f7711a06eb3a623f6c)
dan saat itu belum memiliki tag rilis.

### Dependensi dan status

Pertahankan urutan dalam tiap seri saat menguji rebase. Periksa fungsi
yang sudah tersedia pada basis baru sebelum membawa prasyarat lama.

| Seri | Hubungan yang perlu diperiksa | Bukti dan batas pengujian |
|---|---|---|
| Tabel swap | Periksa ulang kepemilikan setelah alokasi yang dapat tidur. Ikuti [urutan perbaikan](subsystems/memory.md) saat menilai patch stable. | [Uji host](validation/history.md#build-slub-sebelum-perubahan-gpueb) mencakup alokator dengan dan tanpa reserve. |
| MGLRU | Pemisahan pembaruan generasi dan penghitung mendahului pemrosesan per kelompok. | Kompilasi ARM64 lulus. Dampak terhadap refault belum diukur. |
| Folio besar | Siapkan `page_counter_margin()` dan klasifikasi kegagalan sebelum mengubah pemanggil vmscan dan shmem. | Kompilasi lulus. Uji batas swap dan kuota memcg masih diperlukan. |
| SLUB | Periksa jalur prefill dan pemakai maple tree saat mengganti allocator. | [Boot pin lama](validation/history.md#boot-pin-slub) belum membuktikan perbaikan latensi. |
| EEVDF | Periksa aturan `vprot` dan wakeup bersama sebelum melepas pemeriksaan `RUN_TO_PARITY`. | `fair.o` berhasil dikompilasi. Perlu pengukuran latensi terarah. |
| TCP ROCCET | Terapkan validasi `bic_scale` bersama implementasi ROCCET. | Build paket lulus. Belum ada uji throughput terisolasi. |
| Kbuild | Periksa helper ELF sebelum mksysmap, lalu deskriptor assembly sebelum finalisasi per kelompok. Pertahankan `scmversion` saat mengganti backport. | [Pengukuran per langkah](#kbuild) belum mengukur penghematan clean build penuh. |

`Active` berarti patch masih dipakai. Setelah rebase, perbarui SHA fork
pada baris yang sama. Gunakan `Superseded` jika ada pengganti, `Reverted`
jika perubahan dibatalkan atau `Merged in LTS` jika basis sudah memuatnya.
Simpan SHA lama untuk riwayat dan tautkan commit pengganti, pembatalan
atau integrasi LTS di bawah tabel. Hitung hanya baris aktif di ringkasan.

Sebelum melepas patch, cocokkan diff dan dependensi pada basis baru,
pastikan penyesuaian lokal tetap tersedia, lalu ulangi build, audit ABI
dan pengujian yang relevan. Catat hasil untuk pin yang diuji.

### Audit manual

Jalankan [check-upstream.py](../../tools/check-upstream.py) dari root
manifest saat memperbarui pin. Gunakan checkout Git yang memuat riwayat
kedua basis AOSP, fork dan tag final Linux. Checkout dangkal satu commit
untuk build tidak cukup. Contoh berikut memakai basis sebelum dan sesudah
rebase terakhir. Sesuaikan lokasi repo serta kedua basis saat rebase baru.

```bash
python3 -B tools/check-upstream.py --common ../common --linux ../linux \
    --lts-from 01edf3f5566f --base 4361506772cb
```

- Ujung fork mengikuti [pin XML](../../experiment/7.3/local_manifest-7.3.xml).
  Pakai `--head HEAD` untuk memeriksa hasil rebase sebelum mengubah pin.
  `--linux-tip` memilih acuan mainline di repo Linux, bawaan `HEAD`.
- Audit mencocokkan SHA, subjek dan trailer `cherry picked from commit`
  untuk `UPSTREAM:` dan `BACKPORT:` di fork. Asal `FROMLIST:` dan
  `FROMGIT:` diperiksa terpisah. Untuk backport, tinjau juga diff lokal.
- Kolom rilis mengikuti tag final pertama yang tersedia secara lokal.
  Gunakan `mainline` sampai ada tag. Jika audit menemukan tag baru,
  periksa kelengkapan riwayat dan tag lalu perbarui kolom rilis.
- `git patch-id --stable` membandingkan diff aktif dengan sesamanya dan
  commit non-merge dalam rentang `--lts-from..--base`. Kecocokan perlu
  ditinjau karena patch bisa dibatalkan lagi. Perubahan konteks, squash
  dan adaptasi lokal bisa membuat patch setara memiliki ID berbeda.
- Kode keluar 0 berarti pemeriksaan lulus, 1 berarti ada temuan dan 2
  berarti masukan atau riwayat tidak dapat diperiksa. Audit tidak
  mengubah repo dan tidak dijalankan dalam workflow build.

Pada pin di atas, audit mencocokkan 32 patch aktif dengan riwayat Linux.
Tidak ada duplikasi atau kecocokan dengan 2.662 ID patch unik dalam
pembaruan AOSP dari 7.3.5 ke 7.3.6.
