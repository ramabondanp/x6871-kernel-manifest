<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rust Binder M3.4

Terapkan [rust-binder.patch](rust-binder.patch) setelah Task Turbo dalam
[seri](../series) pada salinan `common`. Patch awal di `f737500ce56a`
memerlukan Rust Binder dan vendor hooks. Kode konsumen berada di
[repo device](../../../MODULES.md).

Dua usulan Gerrit AOSP berstatus `NEW` saat ditinjau pada 13 Desember 2026.

| Rujukan | Revisi | Change-Id |
|---|---|---|
| [Prioritas PS3](https://android-review.googlesource.com/c/kernel/common/+/4453157/3) | `8d075cbc2cc2` | `I454554eb2ee1d4161ca3a7cdc7bfa42015b6942c` |
| [Task thread PS3](https://android-review.googlesource.com/c/kernel/common/+/4453160/3) | `f8ce70b9ca48` | `I6c9a076f319262f4c5bb8fbb0cbfbb2506058b1c` |

Usulan prioritas memulihkan task tanpa menyertakan transaksi asal.
X6871 perlu memasangkan setiap perubahan dengan transaksi yang
memicunya. Hiber juga memerlukan informasi alokasi dan antrean.
Karena itu antarmuka lokal berbeda dari usulan AOSP dan dari ABI Binder C.
Saat memperbarui pin, petakan ulang setiap konsumen, lepas bagian yang
sudah tersedia di upstream dan ulangi uji objek, ABI serta runtime.

## Kontrak callback

Nama berikut memakai awalan `android_vh_rust_binder_`. Jembatan C
hanya meminjam pointer selama callback. Modul tidak membaca layout Rust.

| Hook | Waktu dan data |
|---|---|
| `transaction_init` | Inisialisasi status 32 bit saat membuat permintaan atau balasan. |
| `set_priority` | Setelah permintaan sinkron berhasil dikirim ke penerima, sebelum memasang transaksi pada stack. |
| `restore_priority` | Setelah transaksi masuk dilepas saat membalas atau membersihkan thread. |
| `trans` | Sebelum penyalinan data permintaan. Alamat pengguna dibaca secara terbatas dengan `copy_from_user_nofault`. |
| `reply` | Sebelum penyalinan data balasan. Peristiwa ini belum menjamin pengiriman berhasil. |
| `alloc` | Setelah reservasi asinkron berhasil, dengan ukuran dan sisa ruang dari allocator Rust. |
| `pending` | Hasil kueri per proses Binder untuk UID yang diminta, setelah melepas lock. |

Task Turbo, VIP dan uclamp memakai bit 0, 1 dan 2. Hanya pewarisan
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

## Binder satu arah

[rust-binder-oneway.patch](rust-binder-oneway.patch) adalah patch lokal
pada `01edf3f5566f` di akhir [seri](../series), setelah hook Rust Binder
dan perubahan antrean balasan. Pencarian pesan `rust_binder_oneway`,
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
pinjaman. Lihat [batas port UX](../../../../../docs/7.3/TRACKER.md#transsion-ux).
Lepas patch setelah upstream menyediakan penanda transaksi dan peristiwa
penerimaan serta pembersihan yang setara. Migrasikan konsumen dan tinjau
ulang ekspor ABI lokal dalam perubahan yang sama.

## Verifikasi lanjutan

[Uji objek](../../../../../docs/archive/7.3/BUILD-MILESTONES.md#uji-rust-binder-m34) memeriksa
jalur simbol. Pada M3.5 periksa akses header DDK, dependensi, CRC dan
ekspor pada GKI penuh. Sebelum pemakaian perangkat, audit kegagalan
registrasi parsial hook scheduler terbatas yang tidak bisa dilepas.
Uji panggilan bertingkat, gagal kirim dan balas, thread mati, tekanan
buffer satu arah serta laporan Hiber saat freeze dan thaw. Bandingkan
prioritas, throttle dan uclamp sebelum serta sesudah setiap kasus.

## Penundaan penyelesaian balasan setelah M3.6

[binder-defer-complete.patch](binder-defer-complete.patch) mengadaptasi
Rust Binder `android17-6.18` ke `3859d07ba248` (7.3.2; sebelumnya
`f737500ce56a`) setelah patch hook Binder. Pada 14 Desember 2026 pencarian
pesan `TF_DEFER_COMPLETE` di Gerrit `kernel/common` cabang `android18-7.3`
tidak menemukan padanan.
Pin `3006a2e4ab01` tidak mengubah hunk Binder ini; patch tetap lulus pada
promosi tersebut.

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
yang sama. Ulangi [uji antrean dan UAPI](../../../../../docs/archive/7.3/BUILD-MILESTONES.md#audit-fitur-m36)
serta verifikasi urutan BC/BR pada SP20.
