<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Perubahan upstream Linux di fork common X6871

Pilih subsistem untuk menelusuri **92 commit upstream** yang diterapkan
di fork `common`. Setiap tabel memasangkan patch Linux dengan commit
di fork sesuai urutan penerapannya. Perbaikan khusus vendor dan
konfigurasi lokal dicatat terpisah. Saat rebase, jalankan
[audit manual](#audit-manual) lalu tinjau [dependensi dan status](#dependensi-dan-status).

| Subsistem | Commit | Perubahan |
|---|---:|---|
| [Memori](#memori) | 74 | [Tabel swap](#tabel-swap), [MGLRU](#mglru), [MGLRU-FG](#mglru-fg), [Page cache](#page-cache), [Zram](#zram), [Memori bersama](#memori-bersama), [swap folio besar](#swap-folio-besar) dan [SLUB](#slub) |
| [Blok](#blok) | 1 | Merge permintaan blok pada jalur I/O acak |
| [Scheduler](#scheduler-eevdf) | 4 | Perlindungan slice dan wakeup pada EEVDF |
| [Jaringan](#tcp-roccet) | 2 | Kontrol kemacetan TCP ROCCET |
| [Kbuild](#kbuild) | 11 | Kallsyms, modpost dan finalisasi modul |

Riwayat fork dimulai setelah [basis AOSP](https://android.googlesource.com/kernel/common/+/eeb97cbfb69f326d2a90a3de6db6b4c7a95b3bf7)
dan berakhir di [`c692953a6880`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c692953a6880dd1f9250a01c86de43fbfe80ccf2).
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
| [`f6f10d976c8a`](https://github.com/torvalds/linux/commit/f6f10d976c8ad7c96c33eb90ef071e15f79010b6) | [`4994bffe8236`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/4994bffe823657b8926b2432e826c6ef10c9c5b8) | mm/swap: skip relocation of tableless clusters | v7.4 | Active |
| [`103e9222968e`](https://github.com/torvalds/linux/commit/103e9222968e9fefcdf8c4be0c60c647e0577e29) | [`6ace48879794`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6ace48879794ee3ba1b9d56bb2119f1aa8e1ddd5) | mm, swap: fix potential NULL dereference when trying a sleep table allocation | v7.4 | Active |
| [`afc0507d6e15`](https://github.com/torvalds/linux/commit/afc0507d6e15cb21244f2b570dd57ced09375350) | [`ba7cd6f78d3c`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ba7cd6f78d3c00ee3cc1b1d5abd160cc8b96804e) | mm/swap: publish cluster tables after reacquiring allocator locks | v7.4 | Active |

### MGLRU

Saat generasi tertua dikosongkan, MGLRU memisahkan pembaruan generasi
folio dari pencatatan jumlah halaman. Pemindahan folio dan pembaruan
penghitung dilakukan per kelompok. Folio yang sudah naik generasi saat
aging tidak ikut dihitung sebagai folio yang dilindungi. Untuk mengukur
dampak, bandingkan reclaim dan refault pada [pin berurutan](STATUS.md#fork-common)
dengan tekanan memori dan konfigurasi zram yang sama.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`798a6ca31cc7`](https://github.com/torvalds/linux/commit/798a6ca31cc7b643ca0b5a676ccb3c5e68afce5b) | [`be9ad3a809ca`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/be9ad3a809cae0c3323c1ccb7dfffeb6ffc8a7d9) | mm/mglru: separate folio generation update from LRU accounting | v7.4 | Active |
| [`85dd75276d50`](https://github.com/torvalds/linux/commit/85dd75276d50bcaee8e4f0eab68561681ae3d46a) | [`b2f901d970b8`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/b2f901d970b8c6a783c42c76f722b2832b17cd07) | mm/mglru: batch update lrugen->nr_pages in inc_min_seq() | v7.4 | Active |
| [`e90113a8e0e8`](https://github.com/torvalds/linux/commit/e90113a8e0e8383e8d71ceb4c8926e8aa629f547) | [`7f784fdf3910`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/7f784fdf3910072b5adfe7ff6fbcd952759bca45) | mm/mglru: enhance cold/hot inversion handling in inc_min_seq() | v7.4 | Active |
| [`8c1731cfd72b`](https://github.com/torvalds/linux/commit/8c1731cfd72b831e0bcaee52d1b7660f28e3602b) | [`2c11520243d2`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/2c11520243d2ead3f8577ef31df3dac9e2fa57b2) | mm/mglru: exclude folios promoted by aging from protected in inc_min_seq() | v7.4 | Active |
| [`6897e879c32c`](https://github.com/torvalds/linux/commit/6897e879c32c94dec5946fb66ab78c8a0298f87c) | [`84849a1787fe`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/84849a1787fec45f6e4f2e3d2f9b152ad1d4136c) | mm/mglru: make LRU folio prefetch helper an inline function | v7.4 | Active |
| [`5d3664f070f0`](https://github.com/torvalds/linux/commit/5d3664f070f04262a9be95ff295541993a2f0c39) | [`e72cc8f65716`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/e72cc8f65716b8de3bced34278cf65566ae289b6) | mm/mglru: move folios from oldest gen to second-oldest gen from head to tail | v7.4 | Active |
| [`3d4bbd98b369`](https://github.com/torvalds/linux/commit/3d4bbd98b369c54e36c92873cb029d8826b3ceaa) | [`3f78b4a83d19`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/3f78b4a83d19d711e900d7a9a4297b45e417e5f8) | mm/mglru: batch move folios to the second-oldest gen's LRU | v7.4 | Active |
| [`9de3e5d3cec1`](https://github.com/torvalds/linux/commit/9de3e5d3cec1a8b3009be3af267d0ae59473e1b0) | [`b64af0a7e0a9`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/b64af0a7e0a9926195a3da065cf1a170bdf7b46c) | mm/mglru: reduce LRU lock contention by shrinking folio batches in inc_min_seq | mainline | Active |
| [`e2366095bced`](https://github.com/torvalds/linux/commit/e2366095bced2ac4a804293ca9ab7e7a520a4efd) | [`6d35550453e7`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6d35550453e7ee0b64909f485d5dabdb5ab65db1) | mm/mglru: avoid redundant rotations of young memcgs | mainline | Active |
| [`95f73c733d6c`](https://github.com/torvalds/linux/commit/95f73c733d6ce7cde0020a6374b141f04543afc4) | [`1f95e22a42b2`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/1f95e22a42b25666a6de1da996b2bd903d1ac89c) | mm/mglru: prefetch the previous folio in scan_folios() | mainline | Active |

### MGLRU-FG

Seri ini memakai ulang penghitung referensi per folio untuk menentukan
promosi workingset dan anggaran pindai anon/file. Model swappiness
menyeimbangkan pindai anon dan file berdasarkan refault, lalu membaca
kembali pada generasi tertua yang masih terisi. Patch memcg dan vmscan
menyesuaikan akuntansi LRU, reparenting dan perlindungan generasi muda.
Dua adaptasi lokal `ANDROID:` menjaga tata letak penghitung 7.3 dan
memindahkan pembaca flag ke `include/linux/lru_refs.h`.

Kompilasi ARM64, build penuh, audit lokal 8/8, STG identik dengan kontrol
dan boot singkat lulus. Dampak beban swap, refault dan penghapusan cgroup
belum diukur di perangkat.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`74d9aa0d8e98`](https://github.com/torvalds/linux/commit/74d9aa0d8e98adde5a56e80ab68184244a97f66b) | [`517fd5b327fe`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/517fd5b327fe6c1e514f6cf5c433fe57a05bf796) | mm: vmscan: avoid anon scanning for GFP_NOIO with low swapcache | v7.4 | Active |
| [`fb90e5c2fddf`](https://github.com/torvalds/linux/commit/fb90e5c2fddff88dff35aaabd658e95fe77170cb) | [`3a06897f54b2`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/3a06897f54b27595a363cc3ee729a7b2110b44e4) | mm/mglru: preserve inactive placement when enabling MGLRU | v7.4 | Active |
| [`664208a30604`](https://github.com/torvalds/linux/commit/664208a30604cb0e3ae35b65a7c535dbf3094fc8) | [`9fee878c85ae`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/9fee878c85aed3ec574b66e57791685af8ec00c0) | mm: vmscan: put rotation-missed folios at the LRU tail | v7.4 | Active |
| [`715d7fbe4239`](https://github.com/torvalds/linux/commit/715d7fbe42393658c42ceaea7f61b147895c9e3a) | [`a831113e069f`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/a831113e069f49356b822e1c0b85f4b9096e0783) | mm/mglru: make type fallback logic explicit in isolate_folios() | v7.4 | Active |
| [`e006ab5a0f1f`](https://github.com/torvalds/linux/commit/e006ab5a0f1f411202bc6a20061663b1954d79eb) | [`9b63c0ce1720`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/9b63c0ce17202c42d8305f620624e4775fa213ad) | mm/mglru: make retry logic explicit in isolate_folios() | v7.4 | Active |
| [`64169ceea5b1`](https://github.com/torvalds/linux/commit/64169ceea5b1e36ae3478598d4462bf7e23876d0) | [`26ee8cf3d61d`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/26ee8cf3d61d1dfd40b7d425685e79da9b17a3a0) | mm/mglru: introduce helpers for manipulating gen and refs flags | v7.4 | Active |
| [`d982ba0b970e`](https://github.com/torvalds/linux/commit/d982ba0b970e588695461d969cadfcd2d28bea5e) | [`9ba1cdc33d4f`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/9ba1cdc33d4fb4e05e4a4588557018df50c16c47) | mm/migrate: copy all referenced state via folio_migrate_lru_refs | v7.4 | Active |
| [`d896c1a8379b`](https://github.com/torvalds/linux/commit/d896c1a8379bbd8c957649466a6368c73b5514db) | [`ebc0f1cc9e20`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ebc0f1cc9e209c7807f3c8bded3bb1f7d7e4970e) | mm/mglru: move max_seq read into walk_update_folio | v7.4 | Active |
| [`766f584cb627`](https://github.com/torvalds/linux/commit/766f584cb6270dadce62c40c0cd4327aff7d531a) | [`7f5ee69e8b74`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/7f5ee69e8b74fdd83725c4141ea52839a0035ddf) | mm/mglru: fix potential generation folio number leak | v7.4 | Active |
| [`306170e7ea66`](https://github.com/torvalds/linux/commit/306170e7ea66d1f261b03ce5531f7b54f624e367) | [`9ed983ff3597`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/9ed983ff3597e10578222de7d984ccf826376b5e) | mm: mglru: clear the reference counter for rejected folios | v7.4 | Active |
| [`448293c44d86`](https://github.com/torvalds/linux/commit/448293c44d86abaff45d6f6919e6056ad97eaa31) | [`dd2e7e14e79b`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/dd2e7e14e79b9a0891e30dd263bf4d03f62c66ef) | mm/mglru: fix a no-op lru_gen_clear_refs() call in lru_lazyfree() | v7.4 | Active |
| [`2b7141178f79`](https://github.com/torvalds/linux/commit/2b7141178f79ed4ff17da17d12fab1ee09e029cd) | [`c4a63169f6c0`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c4a63169f6c08fddd78645f5eca93b3f5e77a984) | mm/mglru: remove the unused scan_control argument of isolate_folio() | mainline | Active |
| [`933d0cd5e4c4`](https://github.com/torvalds/linux/commit/933d0cd5e4c49d3e933a7740e14e6ff09aa8f90b) | [`72ec2f4ee936`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/72ec2f4ee936d4c4ac419178f31d699992289f6b) | mm/mglru: add lruvec_gen_size() helper | mainline | Active |
| [`fa71105fba41`](https://github.com/torvalds/linux/commit/fa71105fba4174f6b2e1dd2b65e48ca78d5cb42e) | [`673771675988`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6737716759889747c1ed0d47ce26e76f3c5272c8) | mm/mglru: report evictable sizes per type | mainline | Active |
| [`07ce6ca27cec`](https://github.com/torvalds/linux/commit/07ce6ca27cec7e87a75a3b09f78ae6461f2aa5cb) | [`93e1918da081`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/93e1918da081992aff4c974b3ee8f8b64db602a3) | mm/mglru: extract lruvec_populated_min_seq() helper | mainline | Active |
| [`cbc161d75195`](https://github.com/torvalds/linux/commit/cbc161d751958493cefa44b9914b057cab9b70ac) | [`e915cc548498`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/e915cc5484983d3b0bf29f91cc9b7fa334a401fe) | mm/mglru: reclaim from the oldest populated gen | mainline | Active |
| [`e348ddb55e85`](https://github.com/torvalds/linux/commit/e348ddb55e856151f7edd20b1874d609dd0d251c) | [`35dd763935a0`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/35dd763935a01e7c3a838dddb9a23f74bf0cb631) | mm/mglru: lift the forced protection of reclaimer | mainline | Active |
| [`17a2ae9ff953`](https://github.com/torvalds/linux/commit/17a2ae9ff9531cd3cb9e14e171c655c7665a86e8) | [`86d712d72e52`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/86d712d72e52bd06c6bfccc570cd31239d73e787) | mm/mglru: skip zones above reclaim_idx instead of rotating them | mainline | Active |
| [`61e848bde8eb`](https://github.com/torvalds/linux/commit/61e848bde8ebd5ab1f6aaea967bf2e1eaabad14a) | [`76bfceb40213`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/76bfceb4021397a820bca683498bae9b9fafb8fe) | mm/mglru: return for unavailable anon reclaim earlier | mainline | Active |
| [`e133f4ece29c`](https://github.com/torvalds/linux/commit/e133f4ece29c09806f075b7662900797715f11bb) | [`659245d4dd45`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/659245d4dd459deda59c90857029def00fac8071) | mm/mglru: balance anon and file scan budget by refault rate | mainline | Active |
| [`8b730614e59a`](https://github.com/torvalds/linux/commit/8b730614e59a6f21ce6a8f2c1d4bf61242310806) | [`4e4cfede793c`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/4e4cfede793c52f04d2b9692186ad0f56925c6c1) | mm/mglru: lift youngest gen protection for higher priority | mainline | Active |
| [`e1d712e2708c`](https://github.com/torvalds/linux/commit/e1d712e2708c7d4169e9c09129b0b99099207399) | [`d8fcfada5d38`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/d8fcfada5d385de6e44ee8a26a84a73d8e351b7e) | mm/mglru: avoid placing rejected folios below populated gen | mainline | Active |
| [`495ddffaf940`](https://github.com/torvalds/linux/commit/495ddffaf940efd8c3f57f05451c8ab4537a615e) | [`6eb3e14a652a`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6eb3e14a652a6b09f0e46550a7599bd19c452234) | mm/mglru: run aging when pages are rare outside the youngest gen | mainline | Active |
| [`a5ba05a519c7`](https://github.com/torvalds/linux/commit/a5ba05a519c71ce5a050df9aec22df20c703facc) | [`e3b4878a62f5`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/e3b4878a62f5d848f4a31a97e1bb4fb5cbdd5ebc) | mm/mglru: run aging when one type is drained | mainline | Active |
| [`1b986d47f2f4`](https://github.com/torvalds/linux/commit/1b986d47f2f41c003b2edcfae477365f28b336e9) | [`4c9577c01be9`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/4c9577c01be977ebc40916ccebf1f5f97c092e3c) | mm/mglru: restrict eviction accounting to eligible zones | mainline | Active |
| [`8c473778f7db`](https://github.com/torvalds/linux/commit/8c473778f7dbeeb3a6a5a8979aa2b77f707e57ee) | [`eee57f5ca773`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/eee57f5ca773b51c56cc470c5733cb6d29335170) | mm/mglru: avoid prolonged anon reclaim with swappiness=200 | mainline | Active |
| [`db6b278db006`](https://github.com/torvalds/linux/commit/db6b278db006d7efce4b6ea9f6adcd56b3b3ed7e) | [`55bb5d4042ac`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/55bb5d4042ac816a63f0e25233834cd0b932a895) | mm/mglru: make swappiness=1 file reclaim more aggressive | mainline | Active |
| [`fe3135e5fab1`](https://github.com/torvalds/linux/commit/fe3135e5fab12f01b5c2f3843c0605809cc51404) | [`abd0c691c616`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/abd0c691c616838f9d59c1df1c345a2d5713191b) | mm/mglru: avoid scan anon while swapcache is low for GFP_NOIO allocation | mainline | Active |
| [`85593d08d419`](https://github.com/torvalds/linux/commit/85593d08d41976ec27c47c8e09a8e69b12915224) | [`6647bb155a68`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6647bb155a688ced6da2eebef84d1fabb32c75f5) | mm/mglru: pass a seq range to lru_gen_add_folio() | mainline | Active |
| [`d7d51e6c8c34`](https://github.com/torvalds/linux/commit/d7d51e6c8c34e5583a4877fee3a2f985d35f8394) | [`60a8fb572b01`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/60a8fb572b013a10d8b1583a6f24321d544e5889) | mm/mglru: deactivate anon folios into the oldest generation | mainline | Active |
| [`8fe4f73b892c`](https://github.com/torvalds/linux/commit/8fe4f73b892cc888ad14038abbc62b6817e09f23) | [`0474300ef727`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/0474300ef727cde78b135e02fa790431626277f9) | mm/mglru: count all generations as evictable | mainline | Active |
| [`87996cc6fe54`](https://github.com/torvalds/linux/commit/87996cc6fe5472c1b96f00adfe307a7b7bc0631d) | [`72ac30ddac99`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/72ac30ddac9947c6ea7f7257d16077482cc6082d) | mm: memcg: always move nr_pages on reparenting for all zones | mainline | Active |
| [`2f024fd54c2c`](https://github.com/torvalds/linux/commit/2f024fd54c2c41470483d0d41edbf8790cc407c1) | [`3ea8497c9353`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/3ea8497c93533bb818bd4eb7910d50e0ca1b876b) | mm/memcontrol: allow update of LRU statistic without holding LRU lock | mainline | Active |
| [`47469e32b7e2`](https://github.com/torvalds/linux/commit/47469e32b7e2665205faaa7c87a5b0551fa17ab9) | [`fdf49a2c1530`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/fdf49a2c1530055c289a42e06e7f4a7e7c1c6d14) | mm/memcontrol: avoid potential counter leak when reparenting local stats | mainline | Active |
| [`0338a1676749`](https://github.com/torvalds/linux/commit/0338a1676749a570a7604f17b813af980ba19620) | [`7c00f534fb82`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/7c00f534fb829ff1141fec4e57171b81cb8098f9) | mm/memcg: add folio-based lruvec live helper | mainline | Active |
| [`28ea6839fca3`](https://github.com/torvalds/linux/commit/28ea6839fca3585df9a77b1ffadbbaaba35c86cb) | [`70e4067a3db5`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/70e4067a3db5f50e4b1383866a3328ebe59ef97e) | mm/mglru: rename the generation offset in lru_gen_folio_seq() | mainline | Active |
| [`89f1c798647f`](https://github.com/torvalds/linux/commit/89f1c798647f371ff9dcb8c17ca9259ac27819bb) | [`d80464f2a494`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/d80464f2a4945e0d109332d8e8f0e2b153930470) | mm/mglru: make generation page counters atomic | mainline | Active |
| [`5791e4897fae`](https://github.com/torvalds/linux/commit/5791e4897faeda04d1bb5434f1387df9ab26e1f1) | [`f2902f287f5d`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/f2902f287f5dfd29364db5eb5d1ddbd31a5ce48d) | mm/mglru: skip the flags cmpxchg when nothing changes | mainline | Active |
| [`cfd4c94362f0`](https://github.com/torvalds/linux/commit/cfd4c94362f08fdb1d7d77afd78534c6bb939d1a) | [`e371d05a0991`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/e371d05a09912f3a9143d39055a981a9e5e3f105) | mm/mglru: frequency guided workingset promotion (MGLRU-FG) | mainline | Active |
| [`b819ab4ee4f5`](https://github.com/torvalds/linux/commit/b819ab4ee4f5863c9f544a2b890b3997c0ceabab) | [`cf30d1b4aa3e`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/cf30d1b4aa3e0771b2729e1f375dab7c37d1aa07) | mm/mglru: make folio lru referenced times count a generic API | mainline | Active |
| [`f81a83714372`](https://github.com/torvalds/linux/commit/f81a837143721c965f665b0c9ecc6d42d9a3bd8c) | [`6b76a23b1172`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6b76a23b117267831b546acc366641ccfc283804) | mm/mglru: move add/del LRU size accounting out of lru_gen_update_size() | mainline | Active |
| [`7e0c8d3b9e22`](https://github.com/torvalds/linux/commit/7e0c8d3b9e22cf892e9e1f449ccc944da37e67a8) | [`c31accb022db`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c31accb022db83976ac7f94c29e1ab9bf2f92861) | mm/mglru, gup: mark folios referenced via a fast helper | mainline | Active |
| [`38052373c09f`](https://github.com/torvalds/linux/commit/38052373c09f2f82868cf8171021aa6736605ca7) | [`529394f392a0`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/529394f392a0767c6ddabe5c267b8896013db63f) | mm/mglru, smaps: convert to LRU refs based operations for MGLRU | mainline | Active |
| [`65e4e46b5c31`](https://github.com/torvalds/linux/commit/65e4e46b5c3134d5430ac7f85b7818af0afb8405) | [`f90a94282006`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/f90a94282006f0fee490560b5eeb59ea51b2c195) | mm/damon: convert to LRU refs based operations for MGLRU | mainline | Active |
| [`b2b211f2774d`](https://github.com/torvalds/linux/commit/b2b211f2774d6f5a019e00736f8197fdc2bb1b87) | [`5678e884830c`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/5678e884830cbd17dcb5ac32047e906e36ac1832) | mm/khugepaged: convert to LRU refs based operations for MGLRU | mainline | Active |
| [`634cbc113e09`](https://github.com/torvalds/linux/commit/634cbc113e09338d353f5ebc80fd2c3222d9a4d4) | [`4d55945609ad`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/4d55945609ad023d0429d1a766ae5b9284731ccc) | mm/madvise: adapt for LRU refs based operations for MGLRU | mainline | Active |
| [`2bfa4b182652`](https://github.com/torvalds/linux/commit/2bfa4b182652619ef8aeff382c02e9f85184c19f) | [`cffacab79907`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/cffacab79907d4cbcea7fbf0ef899e1018c88664) | mm: factor out folio_mark_accessed_vma() | mainline | Active |
| [`903879ac40b6`](https://github.com/torvalds/linux/commit/903879ac40b6d53f0b659ec5b31cc632b82ba22e) | [`286d90ab97ef`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/286d90ab97ef3a765f5b08923d18224d635edaf5) | mm/huge_memory: mark folio as accessed more accurately on split | mainline | Active |
| [`68a368e2aee1`](https://github.com/torvalds/linux/commit/68a368e2aee117f29b67afc115befecbaf2d9f82) | [`edb876f73ee9`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/edb876f73ee9f5dd9109079443df2d5996987f58) | mm/mglru: make PG_workingset helpers work based on folio LRU refs | mainline | Active |
| [`8e32b095b3a2`](https://github.com/torvalds/linux/commit/8e32b095b3a2f1692bee4484b630f89a20abfeea) | [`0cbb2485afcb`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/0cbb2485afcbd1fb6fed32c2af9649eed4d1e43d) | mm/mglru: folio LRU refs based active/inactive number accounting | mainline | Active |
| [`01d3dc4f6473`](https://github.com/torvalds/linux/commit/01d3dc4f64738489dbe69a3ce93d22326d0a2271) | [`23c7745d5bb4`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/23c7745d5bb488a8d98f49e3a52fe8b20dd0f15d) | mm/mglru: make folio_inc_lru_refs lruvec lockless | mainline | Active |
| [`9104a488e4d1`](https://github.com/torvalds/linux/commit/9104a488e4d169ac43298b971fdf30443106e7bc) | [`db62bab69aff`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/db62bab69aff542767477a941b869726bc71289e) | mm/mglru: reparent without aging the parent memcg | mainline | Active |
| [`ea7406582bed`](https://github.com/torvalds/linux/commit/ea7406582bedc905138dd3a754e9748a5c31deff) | [`c692953a6880`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c692953a6880dd1f9250a01c86de43fbfe80ccf2) | mm/mglru: allow drained aging at extreme swappiness under higher pressure | mainline | Active |

### Page cache

Penghapusan folio membersihkan tanda XArray satu kali saat tidak ada
shadow entry. Jalur ini dipakai `POSIX_FADV_DONTNEED` dan `drop_caches`.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`22e5858710d8`](https://github.com/torvalds/linux/commit/22e5858710d8150e04f41693b12673d701badc06) | [`0473e56d0b4d`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/0473e56d0b4d91aaa3a04976ba1405f563792c70) | mm/filemap: clear page cache marks once when removing a folio | mainline | Active |

### Zram

zsmalloc membebaskan halaman zspage per kelompok. ZRAM dan
ZSMALLOC aktif sebagai modul pada X6871.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`8934f89c72b6`](https://github.com/torvalds/linux/commit/8934f89c72b695abbb6461d94b74d58d4cda3726) | [`59cf6469954c`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/59cf6469954c15537773d87253574730f103a17a) | zsmalloc: free a zspage's pages in one batch | mainline | Active |

### Memori bersama

Truncate, hole punch dan close memfd menghapus folio shmem per
kelompok. Pengisian nol kedua dilewati saat `init_on_alloc=1` sudah
membersihkan halaman baru.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`3f5da9c183dc`](https://github.com/torvalds/linux/commit/3f5da9c183dc0695c03a384f44613111716fabb3) | [`d8178c5c7494`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/d8178c5c7494e2c239f9eeab62af2015c0442450) | mm/shmem: remove truncated folios from the page cache in batches | mainline | Active |
| [`0cae7055c03b`](https://github.com/torvalds/linux/commit/0cae7055c03bb325406c60bd97cae54f1fbc9f23) | [`75b75f67282a`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/75b75f67282ad4b9536cdecf7b80f984b639d4ee) | mm/shmem: avoid zeroing new folios twice with init_on_alloc=1 | mainline | Active |

### Swap folio besar

`page_counter_margin()` membantu menghitung sisa kuota dalam hierarki
memcg. `folio_alloc_swap()` mengembalikan `-E2BIG` bila folio lebih kecil
masih berpeluang memperoleh ruang. Dengan informasi itu, vmscan dan
shmem dapat menghindari pemecahan folio ketika swap sudah habis.
Uji kondisi kehabisan ruang global dan batas swap memcg secara terpisah.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`56b351d00a82`](https://github.com/torvalds/linux/commit/56b351d00a824598acf7b99fd59e518e78658e6f) | [`2a8bc3f1dca2`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/2a8bc3f1dca202f2c162e70b48804164811288f3) | mm: add page_counter_margin() | v7.4 | Active |
| [`c50c376e1fd6`](https://github.com/torvalds/linux/commit/c50c376e1fd69c9dd9f4908eadc757490fc884a9) | [`6ec46a4b3234`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6ec46a4b32343ae353dbdeaee003ada5b7ed3efb) | mm: distinguish large folio swap allocation failures | v7.4 | Active |
| [`696444530a9b`](https://github.com/torvalds/linux/commit/696444530a9be6eacae457f68fe5269d6eb6ce57) | [`0352efdb2cbd`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/0352efdb2cbd9232910d4a5d65bb350fd1da8de1) | mm/vmscan: avoid pointless large folio splits without swap | v7.4 | Active |
| [`5e3bd0c75c61`](https://github.com/torvalds/linux/commit/5e3bd0c75c61a1a77c7f04f2d16696db9a245477) | [`ffc7e39c4e7d`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ffc7e39c4e7d235c0e3c5a76264e448e3d67de4e) | mm/shmem: split large folios only on -E2BIG | v7.4 | Active |

### SLUB

Saat mengisi ulang kumpulan objek slab (*sheaf*), SLUB mengambil
objek dari cadangan bersama (*barn*) lebih dulu dan menyimpan sisanya.
Dengan begitu, tersedia ruang untuk objek yang dikembalikan lewat
`kfree_rcu()`. [Uji boot SLUB](validation/history.md#boot-pin-slub)
belum mengukur latensi alokasi atau stabilitas saat memori menipis.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`1b87ea06a34b`](https://github.com/torvalds/linux/commit/1b87ea06a34b213e45e3e0c4effd5043f15046ed) | [`a31fb1bd7ab4`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/a31fb1bd7ab426b14d90fb018e225aafa9a242b2) | mm/slub: refill prefilled sheaves from the barn | v7.4 | Merged in LTS |

AOSP mengintegrasikan perbaikan SLUB di [65b64795bbc1](https://android.googlesource.com/kernel/common/+/65b64795bbc158097906ea55131c731a565a3b07).

## Blok

Kedekatan sektor diperiksa sebelum pemeriksaan cgroup, konteks
kripto dan integritas, sehingga permintaan yang tidak dapat digabung
tidak membayar biaya tersebut. Berlaku untuk baca acak userdata pada
UFS terenkripsi.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`5705367ccee6`](https://github.com/torvalds/linux/commit/5705367ccee679a30c5b85e9981766afb08f82fa) | [`fa82cbc00db2`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/fa82cbc00db21f7a8b8b4e1df9ca0cdd74e3062c) | block: check request adjacency before blk_rq_merge_ok() | mainline | Active |

## Scheduler EEVDF

Seri ini membatasi perlindungan waktu eksekusi tugas aktif hingga
satu slice minimum dan menyelaraskan perhitungan `vprot`. Kasus utama
untuk diuji adalah beberapa tugas dengan slice pendek yang bangun
bersamaan. Bandingkan latensi dari wakeup hingga tugas mulai berjalan.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`aae2a33ea662`](https://github.com/torvalds/linux/commit/aae2a33ea66299f39252bc1891bb4f05f631255d) | [`1dad120c8ab7`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/1dad120c8ab7406e5c0a736bcbd027d3be4f3e15) | sched/eevdf: Ensure that vprot will never go above a min slice | v7.4 | Active |
| [`4bf32ec3327d`](https://github.com/torvalds/linux/commit/4bf32ec3327d2d2286e96508cd128ce1592f43ce) | [`4d448772480b`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/4d448772480b0af55c06d44a942548d1ec713c3d) | sched/eevdf: Align update_protect_slice to set_protect_slice | v7.4 | Active |
| [`d2e010082757`](https://github.com/torvalds/linux/commit/d2e0100827578641df2f85546bdb57bb1d8ff55b) | [`8a0ea4e869fd`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/8a0ea4e869fd04dd87b6aef7a4470c958e36a2e4) | sched/eevdf: Handle more short slice waking cases | v7.4 | Active |
| [`b0f1d7a34d30`](https://github.com/torvalds/linux/commit/b0f1d7a34d3099973f1ba45d1ce6f36578e510a2) | [`6f42b0a173b7`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6f42b0a173b7abbcdd7ded329d66234d69f16d9e) | sched/eevdf: Remove redundant RUN_TO_PARITY check | v7.4 | Active |

## TCP ROCCET

Commit pertama menambahkan algoritme pengendalian kemacetan TCP ROCCET.
Commit kedua menolak nilai `bic_scale` yang membuat perhitungan
`cube_rtt_scale` meluap. Pemilihan algoritme bawaan dilakukan terpisah.

| Upstream | Fork common | Subjek upstream | Rilis | Status |
|---|---|---|---|---|
| [`819d59638796`](https://github.com/torvalds/linux/commit/819d5963879630cde5811b14f29514e7ea457229) | [`c7182299e68d`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c7182299e68d0ad7cf252adea7f3703d270dfe8a) | tcp: Add TCP ROCCET congestion control module. | v7.4 | Active |
| [`22a5b61129a3`](https://github.com/torvalds/linux/commit/22a5b61129a3b1bc80b6ef7693979265938fa26f) | [`b102f81f5411`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/b102f81f541127634fd4fe95c2c81ed7071b8e0a) | tcp: roccet: reject bic_scale values that overflow cube_rtt_scale | v7.4 | Active |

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
| 1 | [`6f014bf46faf`](https://github.com/torvalds/linux/commit/6f014bf46faf1645b6336f47390167de5c88e9d1) | [`42c0844f04d2`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/42c0844f04d24e0c96c912c729088f31bca1fa87) | kallsyms: index symbols by token to speed up table compression | v7.4 | Active |
| 1 | [`83da9f3197e5`](https://github.com/torvalds/linux/commit/83da9f3197e50d2e2c5b8b8d8358b6be6e867d7f) | [`aab41f21eb4b`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/aab41f21eb4b36c07ef97d4ceb35d91d189dc8c7) | kallsyms: output binary data to speed output and kallsyms assembly | v7.4 | Active |
| 1 | [`5005f8043c09`](https://github.com/torvalds/linux/commit/5005f8043c092777b853663845da8facb5eb1385) | [`3eced3e45f06`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/3eced3e45f06a5d71cd6fa07b36d6f890001b926) | elf-parse: add section flags, symbol binding and mapping helpers | v7.4 | Active |
| 1 | [`531980b4b17e`](https://github.com/torvalds/linux/commit/531980b4b17e916f5955bcc53a188827624f5a0f) | [`a09a3992becd`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/a09a3992becd695d127d0f793f0252aec3b2d9d6) | kallsyms: reimplement mksysmap in C | v7.4 | Active |
| 1 | [`a9690d17841d`](https://github.com/torvalds/linux/commit/a9690d17841dd050820909073ff2900ffa2b482a) | [`ac85e366a045`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ac85e366a0458051030f14a50dcfba2341b6eca2) | kallsyms: Omit unnamed local symbols from System.map and kallsyms | v7.4 | Active |
| 1 | [`4719513c0fa2`](https://github.com/torvalds/linux/commit/4719513c0fa2a39a2410448120a83cb1a416b194) | [`ff7a1c2f1979`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ff7a1c2f1979d33af3470b648029342b9de386d3) | sorttable: parse nm output correctly | v7.4 | Active |
| 1 | [`c2970d8b52d1`](https://github.com/torvalds/linux/commit/c2970d8b52d132bf5152fba592205a2204d7be5a) | [`5875c8f80c20`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/5875c8f80c2081c56134bed6ae395eb1646e7b7f) | kbuild: do not sort nm output where the order is irrelevant | v7.4 | Active |
| 2 | [`678cc7a22108`](https://github.com/torvalds/linux/commit/678cc7a221085a30acc0ea9a7c0fd0c501551582) | [`162b93f1299f`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/162b93f1299f69e000b3b264c58f0f872c2f9064) | kbuild: calculate list, composite object state per object | mainline | Active |
| 2 | [`57145cdb65a6`](https://github.com/torvalds/linux/commit/57145cdb65a68d9190a54e6e371cf223d143e946) | [`0cf405bee3fe`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/0cf405bee3feaf7df02f62511a84ec73ea438c2b) | modpost: cache section relocation mismatch state | mainline | Active |
| 3A | [`f803efdb1874`](https://github.com/torvalds/linux/commit/f803efdb18742b4790a7683e81aed3270f47ec40) | [`39847a529ee0`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/39847a529ee013fe951dcbc4420d974b386051b3) | modpost: emit module descriptors as assembly | mainline | Active |
| 3B | [`87680788b26d`](https://github.com/torvalds/linux/commit/87680788b26d3e497201c0dbdb33f5f33023885f) | [`d6bffe34a735`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/d6bffe34a735882f1658e66d9793c1ae8d75d679) | kbuild: batch module finalisation | mainline | Active |

## Asal dan pemeliharaan

Pada pin ini, 38 commit masuk dalam [rilis Linux 7.4](https://github.com/torvalds/linux/commit/87b69755cfd30f028f8f8822a7f1ea88036f7d88).
Sebanyak 54 commit berasal dari [mainline saat pengambilan](https://github.com/torvalds/linux/commit/204d9a62039b)
dan belum memiliki tag rilis.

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
    --lts-from 4361506772cb --base eeb97cbfb69f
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

Pada pin di atas, audit mencocokkan 92 patch aktif dengan riwayat Linux.
Tidak ada duplikasi atau kecocokan dengan 616 ID patch unik dalam
rentang AOSP `4361506772cb..eeb97cbfb69f`.
