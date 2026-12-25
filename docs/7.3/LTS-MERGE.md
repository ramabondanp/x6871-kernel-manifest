<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Catatan merge Linux stable ke fork common

**Fork sudah digabung sampai Linux 7.3.11 di cabang uji. Manifest masih
memakai [pin 7.3.6](STATUS.md#pin-aktif-dan-bukti-per-varian).** AOSP
`android18-7.3-lts` belum memuat 7.3.7, jadi rilis stable digabung sendiri.
Untuk patch upstream di pin aktif, lihat [UPSTREAM](UPSTREAM.md). Untuk
mengulang prosesnya, ikuti [cara menggabungkan rilis berikutnya](#cara-menggabungkan-rilis-stable-berikutnya).

| Cabang | Isi | Ujung |
|---|---|---|
| `android18-7.3-lts-stable` | AOSP LTS dan merge stable, tanpa commit X6871 | [`20efaff54ec1`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/20efaff54ec10547694461e6206a6f47309ac44d) |
| `x6871-android18-7.3.11` | Cabang di atas dan 114 commit X6871 | [`e5e1c13eb0d9`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/e5e1c13eb0d91915588bdf6cee5facd9272062eb) |
| `x6871-android18-7.3` | Pin aktif manifest, tidak berubah | [`c51ab42e2e18`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c51ab42e2e1886c7702f733794020f449f8cf03c) |

Basis AOSP adalah [`eeb97cbfb69f`](https://android.googlesource.com/kernel/common/+/eeb97cbfb69f326d2a90a3de6db6b4c7a95b3bf7).
Titik temunya dengan stable adalah [`40e644b33189`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=40e644b33189a8a592e6f3cb6518867a53099b29).

## Ringkasan per rilis

Semua merge dibuat pada 24 Desember 2026, satu commit merge per rilis.
Kolom commit tidak menghitung merge dan commit yang sudah ada di AOSP.

| Rilis | Tag stable | Commit merge | Commit masuk | Berkas berubah | Berkas konflik |
|---|---|---|---:|---:|---:|
| 7.3.7 | [`c75c928bb4af`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=c75c928bb4af01748aa107d9fb254e7ac79c49a9) | [`dac8aced3470`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/dac8aced347067071683916f5613691e69d74a30) | 661 | 592 | 4 |
| 7.3.8 | [`5c9866169944`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=5c986616994475d0e5f56f22dfddd2fadcd2c07b) | [`54cf09e6e952`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/54cf09e6e952d938a91d7efd7d88d03a31b07674) | 742 | 728 | 4 |
| 7.3.9 | [`d88db0afbbce`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=d88db0afbbce4f1e9d73fcd16ec4ed872b6a5bc5) | [`4592056436ef`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/4592056436ef8081da490cb797005a7fcc03401a) | 511 | 501 | 4 |
| 7.3.10 | [`ea5adf2e9e93`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=ea5adf2e9e933a41805de530979d773340ee0cc0) | [`ccd87c1a81a8`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ccd87c1a81a81e0508ae504f5d5b35c5af680dee) | 1132 | 991 | 1 |
| 7.3.11 | [`5e357b17c0c2`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=5e357b17c0c27529e0b1b9f1cf9abac3050b4d6f) | [`20efaff54ec1`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/20efaff54ec10547694461e6206a6f47309ac44d) | 361 | 341 | 6 |

Daftar lengkap perubahan tiap rilis ada di pesan commit merge. Untuk
membacanya, jalankan `git log -1 <commit merge>` di fork common.

## Log konflik manual

### 7.3.7

| Berkas | Penyelesaian |
|---|---|
| `fs/backing-file.c` | Pertahankan `IOCB_DONTCACHE` di samping `RWF_NOAPPEND`. |
| `kernel/sched/core.c` | Pakai `unblock_task()` di jalur proxy execution ACK. |
| `kernel/sched/syscalls.c` | Pertahankan vendor hook `uclamp_validate`. |
| `scripts/Makefile.autofdo` | Pertahankan flag Profi. |

**Git tidak menandai satu masalah di `kernel/sched/core.c`.** Pencatatan
iowait lama di `do_activate_blocked_waiter()` harus dihapus. Jika
tertinggal, `nr_iowait` berkurang dua kali. Periksa lagi fungsi ini pada
merge berikutnya.

### 7.3.8

| Berkas | Penyelesaian |
|---|---|
| `drivers/android/binder/thread.rs` | ACK sudah memuat perbaikannya, tidak ada perubahan. |
| `drivers/ufs/core/ufshcd-priv.h` | Tambahkan `ufshcd_rpm_resume_and_get()` saja. Di ACK, `ufshcd_rpm_get_sync()` berada di `include/ufs/ufshcd.h`. |
| `fs/fuse/fuse_dev_i.h` | Pertahankan `bpf_backing_allowed` di samping `conn_refused`. |
| `kernel/trace/ring_buffer.c` | Pertahankan kunci pembaca irqsave dari ACK. |

### 7.3.9

| Berkas | Penyelesaian |
|---|---|
| `arch/x86/kernel/fpu/core.c` | Lewati kunci dan pemuatan fpregs di hypervisor pKVM, seperti kode ACK. |
| `arch/x86/kvm/lapic.c` | Reset timer hanya di luar hypervisor. |
| `mm/internal.h` | Pertahankan kedua deklarasi. |
| `net/netfilter/xt_IDLETIMER.c` | Batasi ke `init_net` dan tetap izinkan `send_nl_msg`. |

### 7.3.10

| Berkas | Penyelesaian |
|---|---|
| `fs/fuse/iomode.c` | Ikuti nilai balik `bool` dan `fuse_EIO()` yang baru. Pertahankan pembukaan campuran cached dan passthrough untuk Android. |

### 7.3.11

| Berkas | Penyelesaian |
|---|---|
| `arch/x86/kvm/cpuid.c`, `arch/x86/kvm/lapic.c` | Ambil mask LVTT dan helper reset baru. Pertahankan penjaga hypervisor pKVM. |
| `arch/x86/kvm/mmu/page_track.c` | Pakai `slots_lock` dan pertahankan pemeriksaan pKVM. |
| `drivers/virtio/virtio_balloon.c` | Kirim halaman satu per satu. Tetap jalankan relinquish dan flush sebelum kick antrean. |
| `fs/fuse/file.c` | Ikuti penggantian nama vdax di jalur FUSE-BPF. |
| `fs/fuse/inode.c` | Lepas hitungan lookup root sebelum penyiapan FUSE-BPF. |

## Commit X6871 di atas 7.3.11

Dari 118 commit di pin aktif, 114 dipasang ulang dan 4 dilewati karena
perbaikan yang sama sudah masuk Linux 7.3.9.

| Commit X6871 yang dilewati | Pengganti di stable | Subjek |
|---|---|---|
| [`4994bffe8236`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/4994bffe823657b8926b2432e826c6ef10c9c5b8) | [`d55d8e8fc2eb`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=d55d8e8fc2eb496a4946baa2f6ebd85e15505c7b) | mm/swap: skip relocation of tableless clusters |
| [`6ace48879794`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/6ace48879794ee3ba1b9d56bb2119f1aa8e1ddd5) | [`751dddec9ed1`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=751dddec9ed1d6185b58463815a9ff8e2b339e45) | mm, swap: fix potential NULL dereference when trying a sleep table allocation |
| [`ba7cd6f78d3c`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/ba7cd6f78d3c00ee3cc1b1d5abd160cc8b96804e) | [`704da61cdb93`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=704da61cdb9398662662df3190f3c9ffa97c3363) | mm/swap: publish cluster tables after reacquiring allocator locks |
| [`c5090fabf78d`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/c5090fabf78d674a055c619f2684607cab38370d) | [`b1faa94fde89`](https://git.kernel.org/pub/scm/linux/kernel/git/stable/linux.git/commit/?id=b1faa94fde895e805fd837f171ac149a91ec8027) | mm/mglru: fix a no-op lru_gen_clear_refs() call in lru_lazyfree() |

Ada dua konflik saat pemasangan ulang:

- `mm/swapfile.c` memakai versi stable karena sudah memuat perbaikan
  tabel swap dan lanjutannya.
- `mm/huge_memory.c` mempertahankan `delay_rmap` dari stable dan memakai
  `folio_mark_accessed_vma()` di [`9d1997f807fe`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/9d1997f807fe978ad5c076460b0c4dad1210af5a).

`git range-diff` menunjukkan 112 commit identik. Dua commit hanya berbeda
konteks, yaitu [`9d1997f807fe`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/9d1997f807fe978ad5c076460b0c4dad1210af5a) dan [`1ea82f6a2b7e`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/1ea82f6a2b7e805ce0b6b574d198ef24596a1b96).

## Hasil uji 7.3.11

Build memakai `x6871-android18-7.3.11` dengan commit device dan vendor
yang sama seperti [pin aktif](STATUS.md#pin-aktif-dan-bukti-per-varian).

| Pemeriksaan | Hasil |
|---|---|
| Build penuh GKI, Rust dan modul X6871 | Lulus |
| Audit statis dan ABI lokal | 8/8 |
| Struktur privat dan header | Lulus, 7 diperiksa |
| KCFI | M3 91 pasangan, M5 89 pasangan, 0 mismatch |
| Patch Single Boot dan KernelSU | Terpasang tanpa perubahan |
| Boot varian KernelSU | Berhasil. Log sekitar 3 menit tanpa panic, oops atau aplikasi crash |
| Boot varian biasa | **NOT RUN** |
| Selisih STG terhadap build 7.3.6 | Ditinjau, tidak ada penghalang. Lihat [tinjauan STG](#tinjauan-stg-terhadap-736) |
| Peringatan compiler | Sama dengan build penuh 7.3.6 |
| ABI resmi AOSP | **NOT RUN** |
| Kompilasi x86 | **NOT RUN**, resolusi konflik x86 hanya ditinjau manual |
| Asal patch dengan `check-common-commits.py` | Belum selesai, checkout tidak memuat semua commit asal. Pesan 114 commit lulus |

| Varian | SHA-256 | MD5 |
|---|---|---|
| KernelSU | `6842b025e63db9038fadc5f72f7743c029dc8b67bb7d9c05cd2fb81586a4264e` | `5ad2f8711a8defa7f769f746aac10ba5` |
| Biasa | `0f66d7ea01da460913888a3acf89f8f69e6890e15f4cfa293442e34548925064` | `76a237249a5e2cca04573f4e2b65f0af` |

Versi firmware tidak dicatat pada uji ini. Pemakaian harian, game, salin
berkas besar dan tidur semalaman belum diuji.

### Tinjauan STG terhadap 7.3.6

Ditinjau pada 25 Desember 2026. Pembandingnya build ulang penuh dari pin
aktif `c51ab42e2e18` dengan konfigurasi serta commit device dan vendor yang
sama. Kedua dump mencakup 3.975 simbol KMI dan simbol tambahan X6871.

| Temuan | Hasil |
|---|---|
| Simbol dalam cakupan | Tidak ada yang hilang atau bertambah |
| Tanda tangan fungsi dalam cakupan | Tidak berubah |
| Tipe dalam cakupan | 24 berubah |
| CRC | 2.806 simbol berubah karena tipe tersebut |
| Offset `struct rq` yang dipakai scheduler | Tidak berubah |

**Modul 7.3.6 tidak dapat dipakai dengan kernel 7.3.11.** Bangun kernel
dan modul bersama. Build 7.3.11 sudah memenuhi ini dan lulus 8/8.

Tipe yang berubah adalah `task_struct`, `cpufreq_policy`, `net`, `hci_dev`,
`mm_struct`, `skb_drop_reason`, `power_supply`, `pci_dev`, `xsk_buff_pool`,
`bpf_prog_aux`, `key`, `perf_event_context`, `perf_event_pmu_context`,
`event_filter`, `trace_array`, `gpio_device`, `xfrm_state`, `bpf_ksym`,
`io_ring_ctx`, `scx_exit_info`, `bpf_map_owner`, `io_uring_bpf_ops`,
`kernfs_open_file` dan `saved_syn`. Modul X6871 yang dikompilasi tidak
mendefinisikan ulang tipe ini dan tidak memakai field yang dihapus.

CRC tidak menangkap perubahan perilaku. Pemeriksaan sumber menemukan 25
fungsi terimpor yang isinya berubah. Yang relevan untuk modul X6871:

| Perubahan | Penilaian |
|---|---|
| `cached_target_freq` kini berisi frekuensi tabel, bukan permintaan mentah | Aman. `mtk_map_util_freq()` sudah menyimpan frekuensi tabel. Perubahan ini juga menutup balapan tulis dengan `cpufreq_set_policy()`. |
| `kvmalloc()` mengembalikan NULL di konteks atomik jika jalur kmalloc gagal | Pemanggil yang ditinjau memakai `GFP_KERNEL` di konteks yang dapat tidur. |
| `drm_crtc_wait_one_vblank()` berhenti lebih awal saat vblank dimatikan | Pemanggil di driver display mengabaikan nilai balik. |
| `snd_pcm_lib_malloc_pages()` dan `snd_pcm_lib_free_pages()` menolak buffer yang masih di-mmap | Sejalan dengan pemeriksaan mmap di inti PCM. Uji audio tetap diperlukan. |
| Batas waktu perintah perangkat UFS kini dihitung dalam milidetik | Dengan `CONFIG_HZ=250`, batas efektif menjadi seperempat nilai lama. Log boot tidak memuat timeout UFS. |

Perbaikan stable untuk driver USB dan UFS yang disalin ke repo device
tidak ikut masuk lewat merge. Hasil pemeriksaannya ada di
[salinan driver USB dan UFS](#salinan-driver-usb-dan-ufs).

| Dump `candidate.stg` | SHA-256 |
|---|---|
| 7.3.6 | `ca05ee8de93e0ee5c434e6ac73e9698ff736524950dfd2a7472be5de3dccc8c1` |
| 7.3.11 | `d19e1c19ddc1154f6c5b95aa1ad92b581445caed5553332ec0b4df8408a1093a` |

### Salinan driver USB dan UFS

`xhci-mtk-hcd-v2`, `mtu3`, `mtk_usb_f_rndis` dan `ufs-mediatek-mod` dibangun
dari repo device. Sembilan belas perbaikan stable 7.3.7 sampai 7.3.11 untuk
driver asalnya dibandingkan dengan salinan pada commit device `c2996bf0f0d3`.
Penilaian ini berasal dari pembacaan kode, bukan uji perangkat.

**Cacat ada di salinan dan jalurnya aktif. Empat sudah diperbaiki di repo device.**

| Commit stable | Commit device | Dampak pada X6871 |
|---|---|---|
| `2dbb43c83` | [`c7d9fd02c23d`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/c7d9fd02c23da3521e9fd833029fbd222588d038) | Perangkat USB full-speed dapat gagal dikenali ulang setelah error saat pemberian alamat. |
| `7d8c26c41` | [`dc8cb892b588`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/dc8cb892b5888cffce8a5b0a36f3218a5bae8b26) | Akses memori yang sudah dibebaskan setelah error isochronous. Sangat jarang karena endpoint isochronous normalnya tidak halt. |
| `8285845f1` | [`949bbdcfabe3`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/949bbdcfabe3526b472163418b59efaecb9f36e2) | URB yang dibatalkan dapat selesai tidak berurutan. |
| `d60e92dbe` | [`65c7e58455df`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/65c7e58455dfc6d5e511dc4d43a202b6f9dee872) | Slot yang salah dilepas bila alokasi perangkat gagal. |
| `e6a5c43da` | Belum diperbaiki | Callback gadget `mtu3` berjalan dengan interupsi mati. Gejalanya dilaporkan pada kernel dengan lockdep, yang tidak aktif di build ini. |

Pin manifest belum memuat keempat perbaikan itu. Build lokal dengan common
`e5e1c13eb0d9`, device `65c7e58455df` dan vendor `85206132fbab` lulus audit
satu build dan ABI lokal 8/8 tanpa peringatan compiler baru. Boot dan uji
USB di perangkat belum dilakukan. ABI resmi **NOT RUN**.

| Image uji | SHA-256 | MD5 |
|---|---|---|
| `boot-x6871-rama982-7.3.11-20261225-0115-ksu.img` | `2f792b3cb0989153bf7dee714b44fa757c6775bdaa7d01bca1b6840264a5eae8` | `c162fc6d36722ff8d1c875c3f1d6ca72` |

**Tidak perlu dibawa.**

| Commit stable | Alasan |
|---|---|
| `69127b93b`, `8e62c0fd5` | UFS. DTB stock tidak memakai `va09`. |
| `948534ed0`, `e833c1831` | Sideband. `usb_offload` tidak dikemas dan tidak ada di DTB stock. |
| `66e155967` | Reset saat resume. `xhci_resume_()` tidak dipanggil oleh `xhci-mtk`. |
| `406e625de`, `9101e54f1`, `66d22556d`, `d1fe4bdd3` | Memperbaiki kode baru yang tidak ada di salinan. |
| `a83f0fdd2`, `d63be94e3` | `u_ether`. Pelepasan gadget dari netdev tidak ada di salinan. |
| `beb38a614` | Hanya saat driver `mtu3` dilepas. Salinan memakai workqueue sendiri. |
| `286bb8123`, `82dab002b` | Hanya tingkat log dan ejaan komentar. |

Cacat ini juga ada pada build 7.3.6, sehingga bukan regresi dari merge.

### Catatan log boot

Tidak ada jenis pesan kernel baru yang mengarah ke merge. Pesan
`fail to set STACK limiter: 12` muncul dua kali pada detik ke-36. Pesan
ini sudah tercatat sebelum merge di [GPU-002](subsystems/gpu.md#gpu-002) dan berasal
dari keterbatasan firmware GPUEB. Log 7.3.6 pembanding tidak memuatnya
karena PowerHAL tidak meminta boost GPU selama rekaman itu.

Penolakan `rust_binder` `EACCES` juga ada di 7.3.6. Jumlahnya 16 pada
log 7.3.6 sampai detik ke-89 dan 48 pada log ini sampai detik ke-176.

## Cara menggabungkan rilis stable berikutnya

Contoh berikut memakai `N` untuk angka rilis dan dijalankan di checkout
fork common yang memuat riwayat sampai titik temu dengan stable. Checkout
satu commit untuk build tidak cukup. Periksa dulu apakah AOSP
`android18-7.3-lts` sudah memuat rilis itu. Jika sudah, tinjau rebase ke
basis AOSP sebelum menambah merge sendiri.

### 1. Mulai merge per rilis

Gabungkan satu tag pada satu waktu agar konflik tetap kecil dan jelas asalnya.

```bash
git config rerere.enabled true
git config merge.conflictstyle zdiff3
git switch android18-7.3-lts-stable
git merge --no-ff --no-commit v7.3.N
git diff --name-only --diff-filter=U
```

`zdiff3` menampilkan versi asal di antara kedua sisi. `rerere` mengingat
penyelesaian untuk konflik yang sama.

### 2. Selesaikan konflik merge

Untuk tiap berkas, baca commit stable yang menyebabkan konflik dan alasan
perubahan ACK sebelum memilih isi:

```bash
git log --oneline --no-merges HEAD..v7.3.N -- <berkas>
git log --oneline v7.3.N..HEAD -- <berkas>
git diff -- <berkas>
```

| Keadaan | Tindakan | Contoh |
|---|---|---|
| Kedua sisi menambah hal berbeda | Pertahankan keduanya | `mm/internal.h`, `fs/fuse/fuse_dev_i.h` |
| ACK sudah memuat perbaikan yang sama | Pertahankan versi ACK | `drivers/android/binder/thread.rs` |
| Stable mengubah logika yang dipakai fitur Android | Ambil logika stable, lalu pasang lagi bagian Android | `fs/fuse/iomode.c`, `drivers/virtio/virtio_balloon.c` |
| Stable mengganti nama atau API | Ikuti nama baru, termasuk di kode khusus Android | vdax di `fs/fuse/file.c`, `unblock_task()` di `kernel/sched/core.c` |
| Fungsi sudah dipindah di ACK | Tambahkan hanya bagian yang belum ada | `drivers/ufs/core/ufshcd-priv.h` |

Jangan memilih `--ours` atau `--theirs` untuk seluruh berkas pada merge.
Cara itu dapat membuang perbaikan lain di berkas yang sama.

### 3. Periksa bagian yang tidak ditandai git

Merge tanpa konflik belum tentu benar. Tinjau `kernel/sched/`, `fs/fuse/`,
`mm/` dan `drivers/android/`. Cari pemakai lama dari fungsi, field atau
penghitung yang diubah stable, terutama di kode yang hanya ada di ACK.
[Kasus iowait di 7.3.7](#737) ditemukan dengan cara ini.

Setelah merge di-commit, bandingkan jumlah baris yang diubah stable dengan
yang masuk ke cabang. `<titik temu>` adalah hasil
`git merge-base eeb97cbfb69f v7.3.N`.

```bash
git diff --numstat <titik temu> v7.3.N | sort -k3 > stable.txt
git diff --numstat eeb97cbfb69f HEAD | sort -k3 > cabang.txt
join -1 3 -2 3 -a1 -a2 -o 0,1.1,1.2,2.1,2.2 -e - stable.txt cabang.txt |
    awk '$2 != $4 || $3 != $5'
```

Selisih tidak selalu salah karena ACK bisa sudah memuat perbaikannya.
Periksa tiap berkas yang muncul dan pastikan alasannya jelas.

### 4. Commit merge

Pastikan tidak ada penanda konflik tersisa. Tulis pesan dengan bagian
`Conflicts resolved` per berkas dan `Changes in 7.3.N`. Sertakan Change-Id
dan sign-off, lalu tambahkan ringkasan dan log konflik di halaman ini.

### 5. Pasang ulang commit X6871

Buat cabang baru dari hasil merge agar pin lama tetap utuh:

```bash
git switch -c x6871-android18-7.3.N android18-7.3-lts-stable
git cherry-pick <basis lama>..<ujung cabang X6871 lama>
```

Untuk 7.3.11, rentangnya `eeb97cbfb69f..c51ab42e2e18`. **Pada cherry-pick,
`ours` adalah cabang stable dan `theirs` adalah commit X6871.**

| Keadaan | Tindakan | Contoh |
|---|---|---|
| Pick menjadi kosong | Pastikan stable memuat perbaikan yang sama, lalu `git cherry-pick --skip` | Commit di [tabel yang dilewati](#commit-x6871-di-atas-7311) |
| Stable memuat perbaikan yang sama dan lanjutannya | Pakai versi stable untuk bagian itu | `mm/swapfile.c` |
| Commit kita mengubah baris yang juga diubah stable | Pertahankan kode stable, lalu terapkan maksud commit kita | `mm/huge_memory.c` |
| Hanya konteks bergeser | Lanjutkan dan periksa dengan `range-diff` | Ekspor simbol scheduler BPF |

`git checkout --ours mm/swapfile.c` aman pada kasus itu karena seluruh
perubahan dari commit tersebut sudah ada di stable. Periksa hal yang sama
sebelum memakainya di berkas lain. Untuk `mm/huge_memory.c`, blok
`delay_rmap` dari stable dipertahankan. Pemeriksaan
`vma_has_recency()` dan `folio_mark_accessed()` diganti dengan
`folio_mark_accessed_vma()` sesuai maksud commit X6871.

Lanjutkan dengan `git add <berkas>` dan `git cherry-pick --continue`.
Author, tanggal author dan trailer asli harus tetap sama.

### 6. Buktikan hasilnya

```bash
git range-diff <basis lama>..<ujung lama> android18-7.3-lts-stable..HEAD
```

Tanda `=` berarti identik, `!` berarti berubah dan `<` berarti dilewati.
Jelaskan setiap baris selain `=` di halaman ini. Setelah itu:

1. Uji apakah patch Single Boot masih menempel dengan `git apply --check`.
2. Jalankan [build dan audit](build/README.md#uji-lokal-dengan-satu-build),
   lalu uji boot.
3. Tinjau selisih STG sebelum memindahkan pin. Perbarui
   [STATUS](STATUS.md) dan [UPSTREAM](UPSTREAM.md) bersama.
