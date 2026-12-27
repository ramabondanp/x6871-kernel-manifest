<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rust Binder dan VIP · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../validation/history/drivers.md#transsion-ux)

Ikuti [tag pengirim](scheduler.md#sched-001) melalui transaksi satu arah ke thread penerima. Pertahankan [kontrak callback](#kontrak-callback) dan atribusi di catatan port.

## Investigasi

### BINDER-001

**Pewarisan dan pelepasan tag sementara** · Diterapkan (bukti host)

Pada [jalur Binder satu arah](#binder-satu-arah),
pengirim bertanda dapat meneruskan permintaan ke proses dengan UID
10001–10998. Setelah pengiriman berhasil, thread penerima tanpa kelas UX
memakai tag pemimpin proses tujuan atau nilai cadangan `0x523`, ditambah
bit berbagi `0x10000`. Tag sementara dilepas saat kembali mengambil kerja
proses, saat thread dilepas atau saat mode dimatikan. Tag eksplisit HAL
tetap diutamakan. VIP tetap mengambil keputusan lebih dahulu saat wakeup.

Pada [jalur sinkron](#binder-sinkron-dan-tag-ux) penerima meminjam tag
pemanggil sampai transaksi selesai, tanpa batas UID.

Uji pengiriman berhasil dan gagal dengan UID di dalam serta di luar
rentang. Periksa pelepasan pada pergantian kerja, keluar thread dan
mode nonaktif. Pastikan tag HAL eksplisit tetap menang dan tidak ada
prioritas sementara yang terbawa. Gunakan [simulasi UX](scheduler.md#simulasi-transsion-ux)
dan [audit KCFI](scheduler.md#pemeriksaan-scheduler-dan-dvfs). Pertahankan
pin konsumen yang cocok dengan prototipe hook di fork.

## Rust Binder M3.4

Status fork: patch sudah terintegrasi pada [pin aktif](../STATUS.md#pin-aktif-dan-bukti-per-varian).
Uraian berikut adalah catatan impor historis.

Gunakan fork dan modul pasangannya pada [pin aktif](../../../profiles/7.3/full.lock). Patch historis
`rust-binder.patch` ([tautan berkas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/binder/rust-binder.patch))
dan [seri lama](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) tersedia di riwayat Git. Jangan menerapkannya
lagi. Target X6871 mengaktifkan `CONFIG_ANDROID_BINDER_IPC_RUST=y` dan
`CONFIG_ANDROID_VENDOR_HOOKS=y`.

Dua perubahan Alice Ryhl memiliki Change-Id yang sama pada kedua cabang.
Saat ditinjau, versi 7.3 masih `NEW` dan WIP. Versi 6.18 sudah digabung.
Fork mempertahankan penulis, tanggal penulisan dan sign-off asli.

| Perubahan | Gerrit 7.3 | Gerrit 6.18 | Fork |
|---|---|---|---|
| Prioritas | [4453157 PS3](https://android-review.googlesource.com/c/kernel/common/+/4453157/3) `8d075cbc2cc2` | [3996817 PS6](https://android-review.googlesource.com/c/kernel/common/+/3996817/6) | `32635b019914` |
| Header di `include/trace/hooks` | [4453163 PS3](https://android-review.googlesource.com/c/kernel/common/+/4453163/3) `91d292bde2d1` | [4062136 PS4](https://android-review.googlesource.com/c/kernel/common/+/4062136/4) | `9893c50761e5` |

Pemindahan header hanya memerlukan penyesuaian konteks tanpa CL 4453158.
Konsumen lokal tidak memerlukan akses ke layout thread Rust. Tracepoint
memakai `CREATE_RUST_TRACE_POINTS` dan `declare_trace!`. Hook standar
`set_priority` dan `restore_priority` mengikuti AOSP. Pemulihan standar
hanya menerima task sehingga Task Turbo dan VIP Engine memakai sepasang
hook terpisah dengan status per transaksi.

Perubahan lokal dipisah menurut fungsi agar mudah dilepas saat upstream
menyediakan padanannya. Pewarisan sinkron ada di `ed7839c0f4e4`, peristiwa
pesan dan alokasi Hiber di `5f6f7b3f0fed`, serta kueri antrean di
`31e10afbfcc4`. Port penundaan balasan Alice Ryhl di `1de422304799`
mempertahankan patch-id sebelumnya.

### Kontrak callback

Hook lokal berikut memakai awalan `android_vh_rust_binder_`. Pointer
dipinjam selama callback. Rust membuat status transaksi dengan
`Atomic::new(0)` sehingga tidak perlu hook `transaction_init`.

| Hook | Waktu dan data |
|---|---|
| `inherit_priority` | Setelah permintaan sinkron berhasil dikirim ke penerima, sebelum memasang transaksi pada stack. |
| `release_priority` | Setelah transaksi masuk dilepas saat membalas atau membersihkan thread. |
| `trans` | Sebelum penyalinan data permintaan. Alamat pengguna dibaca secara terbatas dengan `copy_from_user_nofault`. |
| `reply` | Sebelum penyalinan data balasan. Peristiwa ini belum menjamin pengiriman berhasil. |
| `alloc` | Setelah reservasi asinkron berhasil, dengan ukuran dan sisa ruang dari allocator Rust. |
| `pending` | Hasil kueri per proses Binder untuk UID yang diminta, setelah melepas lock. |

Task Turbo, VIP, uclamp dan Transsion UX memakai bit 0 sampai 3. Hanya pewarisan
yang berhasil mengatur bit. Pertukaran atomik dengan nol mengambil
status sekali saat pop, termasuk sebelum validasi stack pemanggil
dan pembuatan balasan yang bisa gagal. Pemulihan memakai task penerima
meski thread lain menjalankan pembersihan. Transaksi satu arah tidak
mewariskan prioritas melalui jalur ini.

Hiber memanggil `rust_binder_scan_pending` dari konteks yang boleh tidur.
Rust mengambil referensi proses, lalu mengunci proses sebelum thread.
Mode sinkron memeriksa transaksi masuk di puncak stack. Mode umum juga
memeriksa antrean kerja thread dan proses. Antrean dapat berisi kerja
selain transaksi. Hasil berupa ringkasan per proses Binder, tanpa rincian
debug per transaksi. Status dapat berubah setelah lock dilepas.

### Binder satu arah

Commit `efadcaa75ba6` memakai tracepoint Rust untuk Transsion UX.
Patch historis satu arah `rust-binder-oneway.patch` ([tautan berkas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/binder/rust-binder-oneway.patch)) mencatat implementasi awal.
Pencarian pesan `rust_binder_oneway`,
`binder_transaction_received` dan `binder_wait_for_work` pada Gerrit AOSP
`kernel/common` cabang `android18-7.3` dan `android18-7.3-lts` tanggal
19 Desember 2026 belum menemukan padanan untuk ketiga tahap ini.

| Tahap `android_vh_rust_binder_oneway` | Data yang dipinjam |
|---|---|
| Permintaan satu arah | Pengirim dan pemimpin proses tujuan. Konsumen dapat mengisi nilai generasi transaksi. |
| Pengiriman berhasil | Pemimpin proses tujuan, penerima dan generasi bukan nol. Panggilan terjadi setelah penulisan payload dan penyerahan buffer. |
| Kembali ke antrean proses atau pelepasan thread | Hanya penerima. Pembersihan aman diulang jika pelepasan bersamaan dengan pengiriman. |

Nilai generasi privat terpisah dari flag UAPI dan status prioritas sinkron.
Permintaan yang gagal atau dibatalkan sebelum diterima tidak memasang
prioritas. Konsumen `trans_sched.ko` mengabaikan generasi lama setelah
perubahan mode. Callback tidak boleh tidur atau menyimpan referensi task
pinjaman. Lihat [batas port UX](scheduler.md#sched-001).
Lepas patch setelah upstream menyediakan penanda transaksi dan peristiwa
penerimaan serta pembersihan yang setara. Migrasikan konsumen dan tinjau
ulang ekspor ABI lokal dalam perubahan yang sama.

### Binder sinkron dan tag UX

`trans_sched.ko` memakai `inherit_priority` dan `release_priority`.
Keputusannya mengikuti `binder_set_ux_share` stock 165SP09 dan 155SP20,
yang sama pada semua kasus uji.

| Pemanggil | Tag yang dipinjam penerima |
|---|---|
| Bertanda UX dan masih dalam anggaran CPU | Tag pemanggil tanpa penanda `0x400000`, ditambah bit berbagi `0x10000`. Bit 0 pada scene memperpanjang anggaran dari thread utama. |
| RT tanpa tag UX | `0x523` ditambah bit berbagi, hanya untuk penerima fair tanpa tag |
| Lainnya | Tidak ada |

- Penerima yang sudah bertanda tidak berubah. Tag HAL tetap menang.
- Peminjaman berantai dibatasi tiga tingkat.
- Hanya transaksi yang memasang tag yang melepasnya. Panggilan balik
  bertingkat ke thread yang sama tidak memutus tag luar.
- Keluar thread dan mode nonaktif juga melepas tag.

**Selisih yang tersisa.** Stock juga menandai thread penerima yang sedang
menganggur sebelum membangunkannya. Hook di fork berjalan setelah penerima
mengambil permintaan, sehingga wakeup pertamanya belum memakai tag. Menutup
selisih ini memerlukan hook baru di `common`. Ukur dulu latensi wakeup
penerima di perangkat.

### SurfaceFlinger

Stock menandai thread `surfaceflinger`, `RenderEngine` dan `OverlayEngine_0`
milik UID 1000 saat namanya diubah. Tag itu bukan kelas UX dan tidak
diwariskan. Pemakainya adalah jalur mutex, rwsem dan pemilihan CPU RT, yang
[belum ada di port](scheduler.md#sched-001). Memasang tag saja tidak berefek.

Panggilan sinkron dari SurfaceFlinger yang berjalan sebagai RT sudah
tercakup baris RT di atas. Untuk panggilan satu arah, stock menandai
penerima di proses UID 1000 bila thread utama proses itu bertanda UX.
Konfigurasi HAL dan label di framework 165SP09 belum menunjukkan penanda
untuk thread utama `system_server`. Port jalur ini hanya bila `GET_INFO`
atau log HAL di perangkat memperlihatkan tag tersebut.

### Verifikasi lanjutan

[Uji objek](../../archive/7.3/BUILD-MILESTONES.md#uji-rust-binder-m34) memeriksa
jalur simbol. Pada M3.5 periksa akses header DDK, dependensi, CRC dan
ekspor pada GKI penuh. Sebelum pemakaian perangkat, audit kegagalan
registrasi parsial hook scheduler terbatas yang tidak bisa dilepas.
Uji panggilan bertingkat, gagal kirim dan balas, thread mati, tekanan
buffer satu arah serta laporan Hiber saat freeze dan thaw. Bandingkan
prioritas, throttle dan uclamp sebelum serta sesudah setiap kasus.

### Penundaan penyelesaian balasan setelah M3.6

Patch historis `binder-defer-complete.patch` ([tautan berkas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/binder/binder-defer-complete.patch)) mengadaptasi
Rust Binder `android17-6.18` ke `3859d07ba248` (7.3.2; sebelumnya
`f737500ce56a`) setelah patch hook Binder. Pada 14 Desember 2026 pencarian
pesan `TF_DEFER_COMPLETE` di Gerrit `kernel/common` cabang `android18-7.3`
tidak menemukan padanan.
Pin `3006a2e4ab01` tidak mengubah hunk Binder ini; patch tetap lulus pada
promosi tersebut.

Pada pin aktif patch ini sudah terintegrasi di fork; pencarian di atas
adalah kondisi Desember 2026, bukan keadaan kini.

| Referensi 6.18 yang sudah digabung | Revisi | Change-Id |
|---|---|---|
| [Flag dan antrean PS3](https://android-review.googlesource.com/c/kernel/common/+/4243605/3) | `d17c7fc3c8aa` | `I46a58facc46f039d121d16c54231bd59bf0b2373` |
| [Pembatalan saat thread keluar PS2](https://android-review.googlesource.com/c/kernel/common/+/4377310/2) | `cadb81b84ec2` | `I1ac97c2554c4aec597a6b0b9aa63709d9c0157e6` |

Port memakai `TransactionFlag::DeferComplete` untuk bit 0x80. Hanya
balasan sukses yang meminta penundaan memasukkan `BR_TRANSACTION_COMPLETE`
ke antrean tanpa langsung mengaktifkan pembacaan maupun notifikasi epoll.
Balasan biasa tetap memakai `push_work` dan mempertahankan perubahan
upstream `efb488fd08fd` (memanggil `notify_poll(false)` setelah lock
dilepas bila hasilnya `PushWorkRes::OkNotifyPoll`). Pekerjaan thread
mendahului antrean proses. Pembacaan nonblocking, permintaan kembali ke
userspace dan sinyal memeriksa pekerjaan tertunda sebelum kembali. Jalur
proses mengambil lock proses sebelum lock thread. Pin 7.3 sudah membatalkan
pekerjaan tertunda lewat `pop_work_even_if_deferred` saat thread keluar
sehingga patch pembatalan tidak perlu diterapkan lagi.

Lepas port bila pin baru menyediakan flag, urutan kerja dan pembatalan
yang sama. Ulangi [uji antrean dan UAPI](../../archive/7.3/BUILD-MILESTONES.md#audit-fitur-m36)
serta verifikasi urutan BC/BR pada SP20.
