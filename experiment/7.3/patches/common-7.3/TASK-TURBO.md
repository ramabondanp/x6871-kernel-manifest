<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Task Turbo non-Binder M3.3

Terapkan [task-turbo.patch](task-turbo.patch) setelah scheduler dan PELT
pada salinan `common` di `f737500ce56a`. Pin utama tetap bersih.
Usulan Gerrit berikut masih berstatus `NEW` pada 13 Desember 2026.

| Jalur | Referensi AOSP | Change-Id |
|---|---|---|
| Nama task | [4456548 PS2](https://android-review.googlesource.com/c/kernel/common/+/4456548/2) · `4e1d58b07c0f` | `Ica30c123be339a7ef29c727bfaa7513efced5bd1` |
| Antrean futex | [4449665 PS5](https://android-review.googlesource.com/c/kernel/common/+/4449665/5) · `ce2ed5b5c0e9` | `I68218b89c35b23aa5529099bb0bbbd031bdeafef` |
| Header futex untuk DDK | [4449666 PS4](https://android-review.googlesource.com/c/kernel/common/+/4449666/4) · `44ed37116b18` | `I31fa10ebba411834195432ffc0a321ec3e066dd5` |

Adaptasi lokal untuk nice dan cgroup mengikuti
[common 6.18](https://android.googlesource.com/kernel/common/+/3a182c7628ca5d85d08438b5772e0033a5a6b35a/).
Lepas setiap bagian ketika pin baru memberi deklarasi, ekspor dan titik
panggil setara. Periksa ulang akses header saat build DDK penuh.

**Pembaruan 15 Desember 2026:** upstream `android18-7.3` pada
`3006a2e4ab01` sudah memuat ketiga perubahan Gerrit di atas
(`d429a4adcb14`, `63bc20b5922d`, `436e52177b91`). Pin aktif masih
`3859d07ba248`, jadi patch lokal belum diubah; saat promosi, hanya hook
nice dan cgroup yang dipertahankan. Lihat
[AOSP-7.3.2-FOLLOWUP.md](../../../../docs/7.3/AOSP-7.3.2-FOLLOWUP.md).

## Konteks callback

- `__set_task_comm` memanggil hook setelah memperbarui nama dan memanggil
  `perf_event_comm`. Konsumen memeriksa RenderThread pada grup top-app.
- `set_user_nice` menyerahkan pointer nilai sebelum validasi rentang dan
  sebelum `task_rq_lock`. Ini memungkinkan penerjemahan permintaan internal
  `0xbeef` dan `0xbeee`. Hook terkunci yang sudah ada tetap terpisah.
- `__cgroup1_procs_write` memanggil hook setelah `cgroup_attach_task`
  dan sebelum `cgroup_procs_write_finish` melepas referensi. Konsumen
  mengabaikan kegagalan dan membaca parent di bawah RCU. Jalur ini
  khusus cgroup v1.
- `__futex_queue` mengisi `q->task` sebelum callback di bawah lock bucket.
  Pemindahan dibatasi pada prioritas normal yang sama. Pertahankan urutan
  RT dan PI serta perwakilan prioritas dalam `plist`.
- Hook rwsem yang sudah ada berjalan dengan `wait_lock` saat menyisipkan
  waiter. Pertahankan kepala dan handoff. Dahulukan waiter turbo hanya
  di belakang kepala. Gunakan satu pembacaan owner beserta bit penanda,
  ambil referensi writer di bawah RCU dan tunda tuning ke workqueue.

Uji perangkat perlu memeriksa urutan bangun, starvation, perubahan
prioritas dan migrasi cgroup saat terjadi kontensi. Audit lockdep dan
jalur gagal registrasi sebelum mengaktifkan modul untuk boot.

## Registrasi permanen setelah M3.6

[rvh-batch.patch](rvh-batch.patch) adalah perubahan lokal di
`f737500ce56a` dengan `CONFIG_ANDROID_VENDOR_HOOKS`. Pencarian pesan
`android_rvh_probe_register` di Gerrit `kernel/common` cabang
`android18-7.3` pada 13 Desember 2026 tidak menemukan padanan.
Terapkan sesuai [seri](series). Task Turbo di device `e5cf5cd0b043`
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
Migrasikan konsumen bersamaan dan ulangi [uji M3.6](../../../../docs/archive/7.3/BUILD-MILESTONES.md#audit-fitur-m36).
