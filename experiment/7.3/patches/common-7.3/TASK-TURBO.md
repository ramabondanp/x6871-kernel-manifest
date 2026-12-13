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
