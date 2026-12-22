<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Task Turbo non-Binder M3.3

Patch ini sudah terintegrasi di fork aktif (lihat [seri](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series)
sebagai riwayat impor). Jangan menerapkan ulang `task-turbo.patch`
secara manual pada salinan fork aktif; berkas ini dipertahankan
sebagai referensi historis.
Tiga usulan Gerrit berikut sudah masuk upstream pada `3006a2e4ab01`. Patch
lokal kini hanya menyisakan hook nice dan cgroup.

| Jalur | Referensi AOSP | Change-Id | Status |
|---|---|---|---|
| Nama task | [4456548 PS2](https://android-review.googlesource.com/c/kernel/common/+/4456548/2) · `4e1d58b07c0f` | `Ica30c123be339a7ef29c727bfaa7513efced5bd1` | Upstream `d429a4adcb14`; dihapus dari patch lokal |
| Antrean futex | [4449665 PS5](https://android-review.googlesource.com/c/kernel/common/+/4449665/5) · `ce2ed5b5c0e9` | `I68218b89c35b23aa5529099bb0bbbd031bdeafef` | Upstream `63bc20b5922d`; dihapus dari patch lokal |
| Header futex untuk DDK | [4449666 PS4](https://android-review.googlesource.com/c/kernel/common/+/4449666/4) · `44ed37116b18` | `I31fa10ebba411834195432ffc0a321ec3e066dd5` | Upstream `436e52177b91`; dihapus dari patch lokal |

Adaptasi lokal untuk nice dan cgroup mengikuti
[common 6.18](https://android.googlesource.com/kernel/common/+/3a182c7628ca5d85d08438b5772e0033a5a6b35a/).
Periksa ulang akses header saat build DDK penuh. Rincian promosi pin ada di
[AOSP-7.3.2-FOLLOWUP.md](../../../../../docs/archive/7.3/AOSP-7.3.2-FOLLOWUP.md).

## Konteks callback

- `__set_task_comm` (upstream `d429a4adcb14`) memanggil hook setelah
  memperbarui nama dan memanggil `perf_event_comm`. Konsumen memeriksa
  RenderThread pada grup top-app.
- `set_user_nice` menyerahkan pointer nilai sebelum validasi rentang dan
  sebelum `task_rq_lock`. Ini memungkinkan penerjemahan permintaan internal
  `0xbeef` dan `0xbeee`. Hook terkunci yang sudah ada tetap terpisah.
- `__cgroup1_procs_write` memanggil hook setelah `cgroup_attach_task`
  dan sebelum `cgroup_procs_write_finish` melepas referensi. Konsumen
  mengabaikan kegagalan dan membaca parent di bawah RCU. Jalur ini
  khusus cgroup v1.
- `__futex_queue` (upstream `63bc20b5922d`) mengisi `q->task` sebelum
  callback di bawah lock bucket. Pemindahan dibatasi pada prioritas normal
  yang sama. Pertahankan urutan RT dan PI serta perwakilan prioritas dalam
  `plist`.
- Hook rwsem yang sudah ada berjalan dengan `wait_lock` saat menyisipkan
  waiter. Pertahankan kepala dan handoff. Dahulukan waiter turbo hanya
  di belakang kepala. Gunakan satu pembacaan owner beserta bit penanda,
  ambil referensi writer di bawah RCU dan tunda tuning ke workqueue.

Uji perangkat perlu memeriksa urutan bangun, starvation, perubahan
prioritas dan migrasi cgroup saat terjadi kontensi. Audit lockdep dan
jalur gagal registrasi sebelum mengaktifkan modul untuk boot.

## Registrasi permanen setelah M3.6

[rvh-batch.patch](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/task-turbo/rvh-batch.patch) adalah perubahan lokal di
`f737500ce56a` (tetap berlaku pada `3006a2e4ab01`) dengan
`CONFIG_ANDROID_VENDOR_HOOKS`. Pencarian pesan `android_rvh_probe_register`
di Gerrit `kernel/common` cabang `android18-7.3` pada 13 Desember 2026 tidak
menemukan padanan.
Patch pada seri historis ini kini terintegrasi di fork. Task Turbo di device `e5cf5cd0b043`
memerlukan API ini dan keenam deklarasi restricted hook scheduler.

`android_rvh_probe_register_batch` menerima paling banyak delapan RVH
berbeda tanpa data dan tanpa fungsi registrasi tambahan. Pemanggil
wajib memasukkan RVH yang dideklarasikan dengan `DECLARE_RESTRICTED_HOOK`.
Task Turbo memeriksa tipe probe terhadap wrapper saat kompilasi.
Di bawah `tracepoints_mutex` kernel memeriksa kapasitas dua probe
per hook dan menyiapkan semua alokasi. Jika satu saja gagal, kernel
membebaskan alokasi sementara dan mempertahankan isi slot sebelumnya.

Publikasi masing-masing hook berlangsung berurutan. Pembaca tidak
mengambil mutex tersebut. Karena itu callback menunggu penanda siap
dengan pasangan release/acquire. VIP Engine hanya memiliki satu RVH
dan memasangnya terakhir lewat API biasa. Jika tahap sebelumnya gagal,
kedua modul melepas hook biasa dalam urutan terbalik dan menunggu
`tracepoint_srcu` sebelum membebaskan sumber daya. Cara ini hanya
berlaku untuk tracepoint non-faultable. Periksa ulang sifat tersebut
saat mengganti pin. Kedua modul tidak menyediakan jalur lepas.

Lepas patch bila upstream menyediakan registrasi kelompok yang aman
atau seluruh RVH terkait dapat dibatalkan dan pembacanya ditunggu.
Migrasikan konsumen bersamaan dan ulangi [uji M3.6](../../../../../docs/archive/7.3/BUILD-MILESTONES.md#audit-fitur-m36).
