<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Isu dan batas verifikasi 7.3

**Prioritas · [Build independen M5.6](BUILD.md#build-independen-m56) dan uji regresi subsistem**

[Status dan hash image](STATUS.md) memisahkan kandidat dari paket yang
sudah diuji. Gunakan daftar berikut untuk menentukan pemeriksaan saat
ada gejala. [Riwayat teknis](../archive/7.3/TRACKER-HISTORY.md) menyimpan
kutipan log, commit perbaikan, dan keputusan sebelumnya.

## Panel RM69220

### AOD gelap dan layar sulit dibangunkan

Pada `179af7855857`, driver mengandalkan callback khusus AOD untuk
mengatur kecerahan selama doze. Tabel inisialisasi mengirim `51 00 00`.
Jalur LED biasa kemudian menyimpan level baru dan kembali sebelum
menulis `0x51`. Jika level untuk membangunkan layar masuk sebelum
`panel_doze_disable`, level itu juga hilang. Callback keluar dari doze
hanya menghapus penanda AOD.

Contoh urutan permintaan dari log perangkat, tanpa identitas image
yang bisa dicocokkan dengan commit modul.

```text
[  537.665140] leds_mtk led_debug_log(387) :[Light] Set lcd-backlight directlyT:535.975,L:12 L:12 map:12    T:537.665,L:1062 L:1062 map:1062
[  537.707650] [LCM] panel_doze_disable enter
```

Commit `381cd3a9ec01` mengirim level melalui jalur LED yang sama selama
doze. Pertahankan pengujian kedua urutan saat bangun, termasuk setelah
FOD. Lihat [hasil dan batas verifikasi](STATUS.md#panel-rm69220).

### Garis dan gambar bergerak

Garis dan gambar bergerak pernah muncul saat kecerahan turun dan FOD
ikut gagal sementara. Gangguan juga dilaporkan pada kernel stock dan
di bootloader setelah reboot paksa. Gejala ini belum cukup untuk
menyimpulkan suplai panel terputus atau satu komponen rusak.

Pembanding memakai modul ARM64 dari `vendor_boot` X6871 SP20
(`4a74bdd85d3f`), varian panel `144hz_x6871`. Hasil pembacaan dengan
`llvm-objdump` mendasari perubahan berikut.

| Jalur | Perilaku yang perlu diperiksa |
|---|---|
| Daya | Nyalakan DVDD dan VCI sebelum konfigurasi DSI. Lepas VCI lalu DVDD setelah ULPS dan pemadaman DSI. Pertahankan VDDI untuk sentuhan. |
| I²C 6 | ID 0x00 melewati penulisan RDIS. ID 0x04 dan 0x33 mengubah bit kanal terkait. Periksa juga sensor kamera yang berbagi pengendali. |
| Kecerahan dan FOD | Input 4095 menghasilkan 3315. Alpha tetap mulai pada 3316. Saat keluar dari HBM dalam AOD pada kode 363 ke atas, periksa jeda CMDQ 35 ms sebelum peredupan kembali aktif. |
| Perubahan refresh rate | Cocokkan indeks mode Iris sebelum pengiriman perintah panel pada jalur HFP dan VFP. Pantau timeout CMDQ dan underflow OVL. |

Jika gangguan kembali, catat waktu, kecerahan, mode layar, kondisi FOD,
audio dan log yang tersedia. Bandingkan tangkapan layar dengan foto
panel. Log permintaan daya tidak mengukur tegangan. Jika gangguan
bertahan sejak bootloader, periksa juga panel, konektor, Iris dan
suplai fisik. Lihat [status verifikasi](STATUS.md#panel-rm69220).

## Alokasi tabel swap

Pada 7.3.5 dengan halaman 4 KiB, tiga alokasi order 0 gagal di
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

### Urutan patch swap

[Seri common](../../experiment/7.3/patches/common-7.3/series) pada
`01edf3f5566f` mengikuti urutan Linux 7.3.y untuk melindungi interval
ketika allocator melepas kunci. Log tidak membuktikan adanya balapan
akses. Pencarian Gerrit AOSP untuk `swap_cluster_alloc_table` dan
`mm/swapfile.c` di `android18-7.3-lts` tidak menemukan perubahan terkait
dengan Change-Id atau patch set untuk diambil.

| Urutan | Asal | Tujuan |
|---|---|---|
| 1 | [d55d8e8fc2eb](https://github.com/gregkh/linux/commit/d55d8e8fc2eb496a4946baa2f6ebd85e15505c7b) dari `f6f10d976c8a` | Lewati relokasi cluster yang belum memiliki tabel. |
| 2 | [751dddec9ed1](https://github.com/gregkh/linux/commit/751dddec9ed1d6185b58463815a9ff8e2b339e45) dari `103e9222968e` | Siapkan tabel pendamping sebelum menerbitkan tabel utama. |
| 3 | [704da61cdb93](https://github.com/gregkh/linux/commit/704da61cdb9398662662df3190f3c9ffa97c3363) dari `afc0507d6e15` | Periksa ulang kepemilikan cluster dan terbitkan tabel setelah mengambil kembali kunci. Memerlukan langkah 2. |
| 4 | [Patch lokal X6871](../../experiment/7.3/patches/common-7.3/mm/swap-reclaim-local-pages.patch) | Setelah alokasi atomik gagal saat reclaim, kembalikan halaman PCP lokal ke buddy allocator sekali sebelum percobaan kedua. |

Langkah 4 berjalan tanpa kunci swap dan mencegah migrasi CPU selama
`drain_local_pages(NULL)`. Percobaan kedua tetap bisa gagal dan mencetak
peringatan. Lepas masing-masing backport saat pin sudah memuat padanannya.
Lepas langkah lokal bila upstream menangani tekanan ini, kegagalan tidak
berkurang atau latensi reclaim memburuk. Bandingkan jumlah peringatan
dengan jejak yang sama, PSI memori, latensi aplikasi dan kejadian LMKD
untuk beban serta durasi serupa. Lihat [batas uji](STATUS.md#tabel-swap).

## Scheduler dan DVFS

| Gejala atau pertanyaan | Pemeriksaan pertama |
|---|---|
| Frekuensi lambat mengikuti perubahan batas | Baca governor serta interval naik/turun policy 0, 4 dan 7. Bedakan permintaan `sugov_ext`, batas CPUFreq dan frekuensi yang dilaporkan driver. |
| Tersendat saat migrasi task | Bandingkan `util_avg` dan `runnable_avg` pada CPU asal dan tujuan. Catat keadaan runnable boost dan `UTIL_EST`. |
| Boost FPSGO atau clamp tidak sesuai | Cocokkan permintaan `UCLAMP_MAX` saat enqueue dengan nilai runqueue. Periksa batas thermal dan `FREQ_QOS_MAX`. |
| Pemilihan CPU lintas cluster | Cocokkan DT, mask domain `/proc/schedstat` dan cache sysfs. Model host belum membuktikan topologi fisik. |
| Gangguan setelah pergantian governor atau hotplug | Cari pembaca `sg_policy` setelah stop, termasuk CPU offline di `related_cpus`. Periksa apakah DPT v2 benar-benar aktif. |

Ikuti [diagnostik D9](SCHED-DVFS-PLAN.md#diagnostik-opsional) sesuai gejala.
Bila ada hang, pelanggaran batas thermal, atau regresi berulang, isolasi
perubahan dengan membandingkan beban yang sama terhadap
[acuan sebelum D9](SCHED-DVFS-PLAN.md#acuan-kode). Kembali ke pin terakhir
yang lulus bila diperlukan. Simpan data pembanding sebelum menyimpulkan
ada peningkatan performa.

## Regresi lain yang perlu dipantau

| Topik | Tindakan bila muncul gejala | Bukti |
|---|---|---|
| Foto malam hitam | Pastikan HAL membaca kode sensor. Bandingkan Malam otomatis, Super Malam dan HDR. Pisahkan dari hang pergantian mode kamera. | [Pemilihan model](../archive/7.3/TRACKER-HISTORY.md#320-foto-malam-hitam) dan [AI AF](../archive/7.3/TRACKER-HISTORY.md#319-d72-dan-kamera) |
| Video lanskap dan layar | Ulangi video kecil dengan komentar. Periksa posisi sebelum RSZ, perubahan FPS, kecerahan dan siklus layar. Jika status `0x5` kembali, ukur jeda commit dan frekuensi dump. | [RPO](../archive/7.3/OVL-UNDERFLOW.md#offset-rpo-pada-mt6895) dan [skenario uji](../archive/7.3/OVL-UNDERFLOW.md#verifikasi-perangkat) |
| Timeout fence Codec2 | Korelasikan waktu fence, penutupan dekoder dan CMDQ. Hubungan kausal dengan perubahan sinkronisasi panel P4 belum terbukti. | [Log P2 dan P4](../archive/7.3/BUILD-HISTORY.md#image-rujukan) |
| Workqueue 7.3 | Perbaikan sudah masuk kedua repo modul. Cek ulang flag lokalitas di `sensorhub` dan pemakaian antrean lama di `trace_mmstat` bila ada WARNING. | [Audit workqueue](../archive/7.3/TRACKER-HISTORY.md#3-isu-audit-modul--reproduksi) |
| Daya dan memori | Pisahkan peringatan `mtk-scpsys`, clk dan regulator saat probe kamera dari kegagalan alokasi. Catat proses, order, waktu dan dampak. | [Boot D4](../archive/7.3/TRACKER-HISTORY.md#312-warning-boot-d4-mtk-scpsysclkregulator-dan-alokasi-sbe) |
| Recovery | Bila sentuhan atau haptic gagal, periksa urutan lokasi firmware ODM dan vendor sebelum mengubah driver. | [Pemeriksaan firmware](BUILD.md#pemeriksaan-firmware-m61) |

## Patch kompatibilitas sementara

| Patch | Cakupan dan syarat pelepasan |
|---|---|
| [netbpfload](../../experiment/7.3/patches/single-boot/netbpfload-uname-compat.patch) | Android 17 menolak kombinasi versi Tethering APEX dan kernel. Penyesuaian `uname` terbatas pada `netbpfload` dan `netd` dengan euid 0. Lepas ketika ROM Android 18 (27Q2+) atau APEX mendukung 7.3. |
| [SELinux firmware](../../experiment/7.3/patches/single-boot/selinux-firmware-load-compat.patch) | Pengecualian Single Boot terbatas pada pemuatan firmware. Lepas ketika policy dan konteks vendor mengizinkan `firmware_load` saat enforcing. |
| [Kbuild](../../experiment/7.3/patches/common-7.3/kbuild/KBUILD.md) | Tinjau serialisasi `scripts_unifdef` setiap kali pin common berubah. Ikuti uji pelepasan di catatan patch. |

[Catatan bringup M6](../archive/7.3/TRACKER-HISTORY.md#2-blocker-bringup-yang-sudah-diselesaikan-m61m62)
memuat penyebab kegagalan boot dan pemuatan firmware. Untuk pengujian
lebih luas gunakan [checklist M7–M8](../archive/7.3/TRACKER-HISTORY.md#4-known-limitation--cakupan-uji-m7m8)
dan [kriteria promosi](PLAN.md#promosi-setelah-m8).
