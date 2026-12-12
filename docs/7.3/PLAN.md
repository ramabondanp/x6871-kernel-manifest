<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana porting X6871 ke Linux 7.3

**Status 12 Desember 2026 — M0 berlangsung.** [Audit ulang](PORTING-ANALYSIS.md#audit-ulang-profil-x6871-terhadap-common-73)
sudah menguji pembacaan manifest dan memeriksa source. Sinkronisasi
penuh, build 7.3, verifikasi ABI biner dan uji boot X6871 belum dilakukan.
Sasaran pertama adalah membangun GKI dan modul minimum MT6895 dari
satu set revisi (M0–M2).
Gunakan hasil kompilasi untuk memprioritaskan perbaikan. Pemuatan
modul baru bisa dibuktikan saat uji perangkat.

Target awal hanya **Single `boot.img`** di atas firmware stock X6871 SP20.
Jalur 5-image 7.3 ditunda. Pertahankan [6.18-lts](../6.18/STATUS.md)
sebagai pembanding harian dan siapkan image stock untuk pemulihan.
**Jangan flash image eksperimen M4.** Uji perangkat dimulai setelah M5.

## Keputusan repositori dan cabang

**Disepakati 12 Desember 2026.** Manifest tetap di `main`. Isolasi
profil 7.3 di [`experiment/7.3/`](../../experiment/7.3/README.md)
memungkinkan dua versi dibangun dari satu checkout manifest dengan
workspace kernel terpisah. Dokumentasi dan alat bersama tetap sinkron
tanpa perlu menggabungkan dua cabang manifest. Perubahan driver
berkembang terpisah di masing-masing repo modul.

| Repositori | Jalur stabil | Jalur eksperimen 7.3 |
|---|---|---|
| `x6871-kernel-manifest` | `main`, skrip di root | `main`, profil di `experiment/7.3/` |
| `alps-kernel_device_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` dari `a1c44ef086a3` |
| `alps-vendor_mediatek_kernel_modules` | `x6871-android17-6.18` | `x6871-android18-7.3` dari `277ebdd3672a` |
| AOSP `kernel/common` | `android17-6.18-lts` | `android18-7.3` upstream dengan pin SHA, tanpa fork |

Saat keputusan dicatat, kedua cabang modul 7.3 belum dibuat. Revisi
awal di atas cocok dengan ujung cabang stabil saat diperiksa. Jika ada
commit baru sebelum percabangan, audit selisihnya dan catat SHA yang
akhirnya dipilih. Pertahankan cabang default kedua repo modul di 6.18.

### Urutan implementasi

1. **M0.** Gunakan [aturan kerja](../../AGENTS.md) dan rancangan direktori
   eksperimen. Buat cabang 7.3 di kedua repo modul dari basis yang diaudit.
2. **M0.** Tambahkan XML di direktori eksperimen. Kunci revisi common,
   Kleaf dan kedua repo modul. Validasi manifest, sinkronkan workspace
   khusus 7.3, lalu cocokkan revisi checkout dengan pin.
3. **M1.** Siapkan toolchain Rust dan bangun GKI mandiri. Untuk integrasi
   MGK, sesuaikan `pahole`, label perangkat dan daftar simbol KMI.
4. **M2.** Kompilasi profil minimum X6871. Lanjutkan ke M3–M8 berdasarkan
   bukti kelulusan di bawah.

Simpan analisis di [PORTING-ANALYSIS.md](PORTING-ANALYSIS.md). Tambahkan
`docs/7.3/BUILD.md` setelah perintah teruji, `TRACKER.md` untuk temuan
dan penghambat, serta `STATUS.md` untuk hasil build dan uji perangkat.
Buat masing-masing saat ada hasil yang perlu dicatat.

## Urutan kerja dan bukti kelulusan

| Tahap | Selesai jika |
|---|---|
| M0 — Baseline | Manifest mengunci revisi lintas repo, selisih terhadap audit tercatat, dan ruang kerja 7.3 terpisah. |
| M1 — GKI | Kleaf membangun GKI arm64 dan menghasilkan `Image`, `vmlinux`, `Module.symvers` serta daftar modul produksi. |
| M2 — Modul minimum | Kode driver inti X6871 berhasil dikompilasi. Daftar modul yang ditunda beserta konsumennya tersedia. |
| M3 — Integrasi | `modpost` lulus, semua impor wajib terpenuhi, dependensi dan urutan muat konsisten. |
| M4 — Pengemasan | Single `boot.img` eksperimen muat di partisi 64 MiB dan lulus pemeriksaan internal satu set build. |
| M5 — Verifikasi | Audit statis selesai, risiko scheduler dan alokasi per task ditangani, verifikasi ABI resmi **8/8 PASS**. |
| M6 — Boot Android | ADB dan tampilan berfungsi, `sys.boot_completed=1`, serta reboot berhasil. |
| M7 — Hardware inti | Hasil uji subsistem dan regresi terhadap 6.18-lts terdokumentasi. Semua fungsi inti lulus. |
| M8 — Kandidat harian | Uji berulang daya, beban, dan suspend/resume lulus. Dampak fitur yang masih ditunda diketahui. |

Tahap M0–M8 merinci [analisis porting dan gerbang verifikasi](PORTING-ANALYSIS.md).
Gunakan analisis itu untuk menelusuri perubahan API, konsumen hook, dan
riwayat snapshot. Catat revisi, target, hasil, serta penghambat setiap
tahap agar hasil dari dua build berbeda tidak tercampur.

## M0 — Kunci revisi dan pisahkan ruang kerja

Mulai dari manifest `common-android18-7.3`. Pada audit 12 Desember,
cabang `android18-7.3` sudah memiliki dua hook `rwsem` yang belum
tersedia di LTS. Bandingkan kembali dengan
`android18-7.3-lts` sebelum berpindah cabang. Ulangi audit dan build
untuk revisi yang dipilih.

| Komponen | Acuan awal yang perlu dicek ulang |
|---|---|
| AOSP | Manifest `738ede0f697c`, `kernel/common` `f737500ce56a` (Linux 7.3.1, KMI 0), Kleaf `main-kernel-2027` `f52b9bdfe10e` |
| Toolchain | Clang `r596125`, Rust `1.98.1.p1`, arm64 dengan halaman 4 KB |
| Pembanding 6.18-lts | Manifest X6871 `72ee6553e4c6`, common `3a182c7628ca` sebelum patch, Kleaf `e4bd4e8ba9a8` |
| Modul perangkat | `a1c44ef086a3`. Satu commit sejak `40649bc82c02` mengubah pelacakan pemulihan NV SensorHub. |
| Modul vendor | `277ebdd3672a` pada audit dan checkout pembanding |

1. Ukur ruang untuk source, cache Bazel, staging, dan hasil build sebelum
   sinkronisasi penuh. Perkiraan awal 80–100 GiB kosong, RAM 32 GiB dan
   empat pekerjaan paralel perlu dikalibrasi setelah M1. Jika ruang sempit,
   gunakan lingkungan terpisah agar checkout 6.18 tetap tersedia.
2. Siapkan `experiment/7.3/local_manifest-7.3.xml` di `main` sesuai
   [keputusan cabang](#keputusan-repositori-dan-cabang). Simpan manifest
   dengan SHA lengkap sesudah sinkronisasi. Pisahkan
   `OUT_DIR`, `--work-dir`, staging, cache dan catatan build dari 6.18.
3. Keluarkan dua entri `remove-project` usang dari overlay 7.3 saja
   (`kernel/common-modules/wonder` dan `platform/external/ltp`). Ulangi
   `repo manifest` dengan cabang OOT dan pin final sebelum `repo sync`.
   Pastikan Kleaf memilih Rust dari `linux-musl-x86`.
4. Periksa ulang konfigurasi GKI, ekspor, daftar simbol arm64, ketersediaan
   `abi.stg`, header privat, dan patch terhadap revisi yang terkunci.

## M1–M2 — Bangun GKI lalu kompilasi modul minimum

**M1.** Siapkan `setup.sh` dan `build.sh` di `experiment/7.3/`. Sesuaikan
Bzlmod dan `bazel_mgk_rules` dengan Kleaf 2027. Baca
`common/bazel/constants.scl`. Gunakan kueri Bazel
untuk menemukan target GKI dan target perangkat terdaftar
`TARGET_DEVICE=x6871`. Saat ini mode `gki` hanya menerima 6.18. Rumus
label menghasilkan `64_k67.3` di builder dan `64_k63` di verifier.
Pakai pemetaan profil yang sama untuk builder, packer, dan verifier.
Uji kembali pemilihan target dan cache 6.18.

Validasi GKI mandiri lebih dahulu. Untuk integrasi MGK, berikan
`pahole = "//common:pahole"` pada kedua panggilan `kernel_build()`.
Sesuaikan referensi daftar KMI device dengan `base` dan daftar tambahan
arm64 karena `symbols/mtk` tidak tersedia. Verifikasi kedua perubahan
melalui analisis target Bazel sebelum mengerjakan driver.

Ambil daftar produksi common dan arm64 dari
`common/bazel/modules_private.bzl`. Pilih sumber daftar sebelum membuka
berkas agar verifier tidak bergantung pada `common/modules.bzl` lama.
Pisahkan daftar KUnit. Simpan hasil build GKI sebagai acuan link M3.

**M2.** Untuk profil minimum, coba keluarkan `hiber` serta pasangan
`task_turbo` dan `vip_engine`. Pisahkan dependensi VIP di codec, VideoGo
dan Loom. Pertahankan encoder dan decoder. Selaraskan overlay, target
Bazel, `ko_deps`, staging dan daftar muat. Kelompokkan kegagalan
kompilasi modul eksternal (OOT) menurut akar masalah dan uji tiap
kelompok tanpa menambah peringatan compiler.

| Urutan | Pekerjaan |
|---|---|
| API umum | Periksa terminasi dan padding tiap penggunaan `strncpy`. Migrasikan alarm timer, syscore, ASoC, IRQ dan bitmap. Gunakan `<linux/devfreq-governor.h>` dan perbarui entri privat scheduler ke `kernel/sched/ext/ext.h`. Ulangi audit header. |
| Boot dan storage | Dahulukan UFS, PMIC, regulator, pinctrl, clock dan IOMMU. Periksa callback `get_hba_nortt`. |
| Layar dan GPU | Audit DRM atomic, vblank, bridge, CWB dan Iris5. Gunakan satu alokasi untuk panel RM69220 lewat `devm_drm_panel_alloc()` dan periksa jalur gagal. Pertahankan ABI ioctl Mali untuk userspace stock. |
| WLAN dan media | Cocokkan `cfg80211_ops` dan `wiphy` dengan GKI. Periksa mutex tiap queue VB2 serta layout `vb2_dc_buf` untuk kamera dan codec. |

## M3 — Selesaikan dependensi scheduler dan Binder

Audit historis menemukan **15 dari 77** nama hook impor OOT 6.18.67
tanpa ekspor di source 7.3. Hitung ulang dari modul hasil port dengan
`llvm-nm`, `modpost` dan `Module.symvers`. Di luar hitungan hook itu,
prioritaskan [dua static key scheduler](PORTING-ANALYSIS.md#3-gap-kmi-dan-vendor-hook)
yang belum diekspor, yaitu `__sched_proxy_exec` dan `__scx_switched_all`.
Periksa impor pengunci runqueue setelah kompilasi ulang.

- Periksa apakah pemisahan tiga modul opsional di M2 menghilangkan
  11 dari 15 impor tersebut. Petakan setiap impor tersisa ke konsumennya.
- Pertahankan `scheduler`, `mtk_core_ctl` dan `cpufreq_sugov_ext`.
  Prioritaskan `android_rvh_find_new_ilb` agar NOHZ tidak memilih CPU
  yang sedang dijeda sebagai penyeimbang beban. Tunda penyesuaian
  utilisasi, penggantian task terpilih dan notifier PELT sambil
  mempertahankan fungsi inti dan `vip_init()`.
- Pertahankan Rust Binder. Periksa prototipe, titik panggil, locking dan
  masa hidup objek sebelum mengaktifkan callback. Hindari stub, salinan
  header privat, atau perubahan GKI untuk menutupi impor yang hilang.
- Ukur ulang `sizeof(struct mtk_task)` dan perbarui
  `mtk_check_task_vendor_size()` agar pemeriksaan tetap aktif. Ukuran
  472 byte pada 6.18 hanya pembanding. Pastikan alokasi yang diminta
  bootarg stock 512 byte sesuai dengan batas dan jalur alokasi 7.3.
  Tahan uji perangkat bila kapasitas belum dapat dipastikan.

## M4–M5 — Kemas dan verifikasi Single Boot

**M4.** Siapkan packer dan verifier di `experiment/7.3/tools/` dengan
[packer Single Boot 6.18](../../tools/build-single-boot.sh) sebagai
referensi. Pertahankan urutan vendor initramfs dan
konteks `scoped_with_init_fs()` saat menyesuaikan `initramfs-last`.
Periksa masa hidup dan cleanup `args` pada loader modul. Evaluasi ulang
kebutuhan patch kompatibilitas SELinux dan suffix Kleaf. Pertahankan
DTB/DTBO stock dan seluruh pemeriksaan profil 6.18.

Gunakan `.config`, sertifikat, dan modul GKI dari build yang sama.
Pertahankan tanda tangan PKCS#7 pada `cfg80211`, `mac80211`, `zram`,
`zsmalloc` dan `incrementalfs`. Singkirkan duplikat OOT sambil menjaga
urutan muat pasca-vendor untuk `cfg80211` dan dependennya. Terapkan
[batas profil X6871](../../devices/x6871/device.env) sebesar **115 MiB**
untuk `Image` mentah agar tetap di bawah
[kapasitas `mb_kernel` 124,5 MiB](../6.18/SINGLE-BOOT-PLAN.md).
Catat ukuran `Image.lz4` dan pastikan `boot.img` final muat di 64 MiB.
Simpan manifest terkunci, `.buildinfo`, ukuran, checksum dan laporan
verifikasi bersama artefak di luar Git.

| Pemeriksaan | M4 — eksperimen | M5 — sebelum uji perangkat |
|---|---|---|
| Simbol wajib, CRC satu build, KMI, ukuran halaman, flag `vermagic`, tanda tangan, dependensi dan urutan muat | Gagalkan bila ada kesalahan | Ulangi pada set final |
| Impor di luar daftar simbol arm64 | Laporkan per modul | Tinjau setiap selisih |
| ABI resmi arm64 | Catat **NOT RUN** bila `abi.stg` yang cocok belum tersedia | Wajib **8/8 PASS** dengan verifier 7.3 dan `--single-boot-dir` sesuai [delapan pemeriksaan acuan](../../tools/verify-kmi-abi.py) |

Mode eksperimen M4 perlu diimplementasikan secara eksplisit. Jangan
membuat `abi.stg` kosong. Jika ABI resmi belum tersedia, berhenti di M4.

**M5.** Jalankan [audit struct privat](../../tools/check-private-structs.py),
[pemindaian CFI](../../tools/scan-cfi-tracepoints.py) dan tinjau perubahan
semantik fungsi inline serta makro. Setelah kompilasi lulus, commit
perubahan modul sebelum repack final. Cocokkan SHA dan
`kernel_dirty_files=0` di `.buildinfo`, lalu verifikasi set final.

## M6–M8 — Uji perangkat dan stabilisasi

1. **M6.** Cadangkan data dan siapkan pemulihan ke image stock yang cocok.
   Telusuri boot dari early init, mount storage, layanan vendor, ADB,
   SurfaceFlinger hingga Android selesai boot. Saat gagal, catat tahap
   terakhir dan kutip bukti dari pstore, log kernel atau log Android.
2. **M7.** Uji pause/resume CPU, NOHZ, registrasi kedua konsumen hook
   fair dan keseimbangan penghitung saat migrasi task. Periksa alokasi
   per task saat runtime. Pastikan IncFS dimuat sebelum dibutuhkan dan
   instalasi inkremental berhasil. Bandingkan kamera dan buffer display,
   Iris5, GPU, video, audio, modem, Wi-Fi, Bluetooth, NFC, sensor, sidik jari
   dan pengisian daya dengan 6.18-lts pada firmware yang sama.
3. **M8.** Ulangi reboot, suspend/resume, deep sleep dan beban GPU.
   Bandingkan suhu serta konsumsi daya. Kembalikan fitur opsional sesuai
   urutan dependensi jika hook dan perilaku userspace stock sudah
   terverifikasi. Ulangi M3–M7 untuk set build yang berubah.

### Promosi setelah M8

M0–M3 adalah tahap pengembangan. M4 menghasilkan image eksperimen,
M5 membuka uji perangkat dan M6 membuktikan boot pertama. M7 menghasilkan
kandidat stabil untuk pengujian harian di M8. Setelah M8 lulus dan
maintainer menyetujui promosi, integrasikan tooling 7.3 ke struktur
utama dan perbarui panduan serta profil default. Pengarsipan 6.18
memerlukan keputusan tersendiri.

## Perkiraan usaha

Anggaran awal untuk satu pengembang, dalam hari kerja. Perbarui setelah
M2 berdasarkan kegagalan kompilasi aktual. Waktu tunggu ABI upstream
dan akses perangkat belum termasuk.

| Pekerjaan | Hari |
|---|---:|
| Persiapan dan audit | 0,5–1 |
| Build system dan GKI | 1–3 |
| Migrasi API | 2–4 |
| Scheduler, Binder dan KMI | 3–7 |
| Driver kritis | 3–7 |
| Single Boot | 2–4 |
| Audit dan verifikasi | 1–3 |
| Uji boot dan stabilisasi awal | 5–15 |
| **Total perkiraan** | **17,5–44** |
