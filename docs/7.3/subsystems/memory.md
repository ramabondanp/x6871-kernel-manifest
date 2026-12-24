<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Memori, swap dan SLUB · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../STATUS.md#fork-common)

Ikuti reclaim folio dari MGLRU ke alokasi tabel swap pada halaman 4 KiB. Uji allocator slab secara terpisah.

## Investigasi

### MEM-001

**Kegagalan alokasi tabel swap** · Dipantau

Pada log awal 7.3.5 dengan halaman 4 KiB, tiga alokasi order 0 gagal di
`swap_cluster_alloc_table` saat `shrink_folio_list` mencoba memindahkan
halaman ke swap. Satu terjadi di `kswapd0` dan dua saat proses aplikasi
melakukan reclaim langsung. Cuplikan dari kejadian kedua berikut memakai
waktu sejak boot.

```text
[  179.030387] ThreadPoolForeg: page allocation failure: order:0, mode:0xc0de0(GFP_KERNEL|__GFP_HIGH|__GFP_ZERO|__GFP_COMP|__GFP_NOMEMALLOC), nodemask=(null),cpuset=top-app,mems_allowed=0
[  179.030451] swap_cluster_alloc_table+0x58/0x1bc
[  179.030463] shrink_folio_list+0x7a4/0x10f8
[  179.030483] __alloc_pages_direct_reclaim+0x80/0x130
[  179.030623] Free swap  = 6639060kB
```

| Detik | Proses | Swap bebas (KiB) | Cache halaman bebas CPU lokal, DMA32 + Normal (KiB) |
|---|---|---:|---:|
| 114,27 | `kswapd0` | 7.472.776 | 7.856 + 812 |
| 179,03 | `ThreadPoolForeg` | 6.639.060 | 8.488 + 676 |
| 491,25 | `onPool-worker-5` | 5.884.620 | 944 + 820 |

Tabel swap memerlukan RAM. Saat reclaim, `PF_MEMALLOC` mencegah rekursi
di `__alloc_pages_slowpath` dan `__GFP_NOMEMALLOC` membatasi akses ke
cadangan darurat. Statistik diambil sesudah kegagalan. Jumlah halaman
di cache per CPU (PCP) memberi peluang untuk mencoba lagi, tanpa
menjamin bahwa halaman tersebut memenuhi syarat alokasi.

Pada boot berikutnya di 155SP20 dengan mitigasi PCP, kegagalan
terulang saat reclaim langsung. Setelah kegagalan, kedua zona mencatat
`local_pcp:0kB`. Zona Normal hanya memiliki 2.208 KiB bebas dengan
minimum 7.316 KiB. DMA32 memiliki 15.732 KiB bebas, di bawah cadangan
4.904 halaman (19.616 KiB) untuk alokasi dari Normal. Menguras PCP
lokal tidak menjamin ada halaman yang dapat digunakan. Nama thread
Binder menunjukkan konteks pemanggil saat page fault.

```text
[   87.304606] binder:2804_1: page allocation failure: order:0, mode:0xc0de0(GFP_KERNEL|__GFP_HIGH|__GFP_ZERO|__GFP_COMP|__GFP_NOMEMALLOC), nodemask=(null),cpuset=foreground,mems_allowed=0
[   87.304731] swap_cluster_alloc_table+0x44/0x218
[   87.304754] shrink_folio_list+0x7a4/0x10f8
[   87.304975] lowmem_reserve[]: 0 4904 4904
[   87.305068] Free swap  = 6854972kB
```

### Urutan patch swap

Sudah terintegrasi di fork pada [pin aktif](../STATUS.md#pin-aktif-dan-bukti-per-varian);
urutan berikut adalah catatan impor historis. Bagian dari
[MEM-001](#mem-001).

[Patch historis](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) di atas
AOSP `01edf3f5566f` mengikuti urutan Linux 7.3.y untuk melindungi interval
ketika allocator melepas kunci. Log tidak membuktikan adanya balapan
akses. Pencarian Gerrit AOSP pada Desember 2026 untuk
`swap_cluster_alloc_table` dan `mm/swapfile.c` di `android18-7.3-lts`
tidak menemukan perubahan terkait dengan Change-Id atau patch set
untuk diambil; ulangi pencarian ini saat pin berubah.

| Urutan | Asal | Tujuan |
|---|---|---|
| 1 | [d55d8e8fc2eb](https://github.com/gregkh/linux/commit/d55d8e8fc2eb496a4946baa2f6ebd85e15505c7b) dari `f6f10d976c8a` | Lewati relokasi cluster yang belum memiliki tabel. |
| 2 | [751dddec9ed1](https://github.com/gregkh/linux/commit/751dddec9ed1d6185b58463815a9ff8e2b339e45) dari `103e9222968e` | Siapkan tabel pendamping sebelum menerbitkan tabel utama. |
| 3 | [704da61cdb93](https://github.com/gregkh/linux/commit/704da61cdb9398662662df3190f3c9ffa97c3363) dari `afc0507d6e15` | Periksa ulang kepemilikan cluster dan terbitkan tabel setelah mengambil kembali kunci. Memerlukan langkah 2. |
| 4 | [Patch lokal X6871](../../../experiment/7.3/tests/memory/swap-reclaim-reserve.patch) | Cadangkan tabel swap dan memcg selama inisialisasi kernel untuk alokasi atomik yang gagal saat reclaim. Menggantikan drain PCP. |

Pada X6871, 32 halaman tabel dan 32 tabel memcg memerlukan 160 KiB
di luar overhead allocator. Kedua pool dipakai bersama lintas perangkat
swap. Setiap pengambilan memakai `mempool_alloc_preallocated` tanpa
menunggu dan membersihkan isi sebelum publikasi. Tabel utama baru
kembali ke pool setelah masa tenggang RCU. Pool dapat terisi kembali
dari tabel yang dilepas. Bila pool kosong atau gagal dibuat, jalur
retry biasa dan peringatan kegagalan akhir tetap berlaku.

Lepas masing-masing backport bila sudah ada pada pin. Lepas patch lokal
bila upstream menangani tekanan ini atau biaya memori melebihi manfaat.
Bandingkan jumlah kegagalan dengan stack yang sama, PSI memori, latensi
reclaim dan kejadian LMKD pada durasi serta beban serupa. Periksa juga
peringatan inisialisasi `swap: no cluster`. Lihat [batas uji](../../archive/7.3/STATUS-HISTORY.md#tabel-swap).

Ulangi [uji alokator](#uji-host-tabel-swap) sebelum menilai perubahan frekuensi peringatan pada beban reclaim yang sama.

### MEM-002

**MGLRU, folio besar dan SLUB** · Dipantau

Lihat [perubahan memori upstream](../UPSTREAM.md#memori).
Gunakan [urutan pin fork](../STATUS.md#fork-common) untuk memisahkan
perubahan reclaim, pemecahan folio saat zram penuh dan latensi `mmap`.
Pertahankan konfigurasi zram dan beban. Bandingkan refault, slab,
latensi dan kegagalan alokasi pada pin berurutan. [Boot SLUB](../validation/history/builds.md#boot-pin-slub)
belum menguji tekanan memori.

## Uji host tabel swap

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

[Seri swap](#urutan-patch-swap) mengubah `common`. Gunakan lab `full`
sesuai pin aktif. Bila perlu, [siapkan sumber](../validation/README.md#menyiapkan-sumber-untuk-simulasi)
sebelum menjalankan [uji alokator](../../../experiment/7.3/tests/memory/check-swap.sh).

```bash
"$profil/tests/memory/check-swap.sh" "$lab"
```

Skrip mengompilasi fungsi alokasi dan pelepasan dari `mm/swapfile.c` dengan
`HOSTCC` (bawaan `cc`). Pembanding melepas hanya patch cadangan tabel di direktori
sementara. Gunakan [audit dengan acuan sebelumnya](../build/audit.md#verifikasi-lokal-m54)
untuk meninjau selisih ABI setelah build.
