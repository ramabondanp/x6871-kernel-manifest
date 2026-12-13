<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana porting X6871 ke Linux 7.3

**Status 13 Desember 2026 — M2 selesai.** [Hasil kompilasi](STATUS.md#hasil-m2)
mencakup 448 objek OOT AArch64. M3 berfokus pada build modul lengkap,
`modpost`, dua static key scheduler dan urutan dependensi. Verifikasi ABI
resmi, pengemasan Single Boot dan uji perangkat masih tertunda.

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

Kedua cabang modul 7.3 sudah dibuat di GitHub dari SHA yang diaudit.
Cabang default kedua repo tetap `x6871-android17-6.18`. Revisi awal
sama dengan ujung cabang stabil saat percabangan. Perubahan 7.3
berikutnya masuk ke cabang eksperimen dan memerlukan pembaruan pin
di manifest.

### Urutan implementasi

1. **M0.** Ikuti [panduan sinkronisasi dan pemeriksaan revisi](BUILD.md)
   untuk membuat ulang baseline di workspace terpisah.
2. **M1.** [Bangun GKI dan analisis target MGK](BUILD.md#build-gki-dan-analisis-mgk)
   dengan revisi modul yang dikunci.
3. **M2.** Kompilasi profil minimum X6871. Lanjutkan ke M3–M8 berdasarkan
   bukti kelulusan di bawah.

Simpan analisis di [PORTING-ANALYSIS.md](PORTING-ANALYSIS.md) dan
perintah teruji di [BUILD.md](BUILD.md). Catat hasil build dan uji perangkat
di [STATUS.md](STATUS.md). Tambahkan `TRACKER.md` untuk temuan dan
penghambat saat diperlukan.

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

Baseline memakai manifest `common-android18-7.3`. Pada audit 12 Desember,
cabang `android18-7.3` sudah memiliki dua hook `rwsem` yang belum
tersedia di LTS. Bandingkan kembali dengan
`android18-7.3-lts` sebelum berpindah cabang. Ulangi audit dan build
untuk revisi yang dipilih.

| Komponen | Revisi acuan M0 pada 12 Desember 2026 |
|---|---|
| AOSP | Manifest `738ede0f697c`, `kernel/common` `f737500ce56a` (Linux 7.3.1, KMI 0), Kleaf `main-kernel-2027` `f52b9bdfe10e` |
| Toolchain | Clang `r596125`, Rust `1.98.1.p1`, arm64 dengan halaman 4 KB |
| Pembanding 6.18-lts | Manifest X6871 `72ee6553e4c6`, common `3a182c7628ca` sebelum patch, Kleaf `e4bd4e8ba9a8` |
| Modul perangkat | `a1c44ef086a3`. Satu commit sejak `40649bc82c02` mengubah pelacakan pemulihan NV SensorHub. |
| Modul vendor | `277ebdd3672a` pada audit dan checkout pembanding |
| Aturan Motorola | `bazel_common_rules` di `945be1eb455a` dan `bazel_mgk_rules` di `1c28234db362` sebelum patch |

### Hasil M0

- **Revisi.** Tidak ada perubahan pada SHA manifest AOSP, common, Kleaf
  dan kedua repo modul sejak [audit ulang](PORTING-ANALYSIS.md#audit-ulang-profil-x6871-terhadap-common-73).
  [Overlay](../../experiment/7.3/local_manifest-7.3.xml) menyisakan 48
  dari 60 proyek AOSP dan menambahkan empat proyek GitHub. Dua entri
  penghapusan usang untuk `kernel/common-modules/wonder` dan
  `platform/external/ltp` sudah dikeluarkan. Pin SHA menggantikan
  referensi bergerak dan kedua modul memakai cabang 7.3.
- **Sinkronisasi.** Manifest aktif, `repo manifest -r` dan HEAD masing-masing
  proyek cocok dengan 52 pin. `repo status` bersih. Manifest hasil
  sinkronisasi disimpan di luar Git. Workspace 6.18 tetap terpisah.
- **Toolchain.** Hanya `linux-musl-x86` yang tersedia sebagai kandidat Rust
  Kleaf. Clang 22.0.2 dan Rust 1.98.1-dev berhasil menghasilkan objek
  AArch64 dalam [uji compiler](BUILD.md#uji-compiler). Pemilihan toolchain
  oleh Bazel dan konfigurasi hasil M1 tercatat di [STATUS.md](STATUS.md).
- **Audit source.** [Temuan sebelumnya](PORTING-ANALYSIS.md) terkonfirmasi.
  Dua header privat hilang, 15 nama hook historis belum memiliki ekspor,
  dan kedua patch Single Boot 6.18 perlu diadaptasi. ABI resmi **NOT RUN**
  karena pin M0 belum memuat `gki/aarch64/abi.stg`. Tidak ada patch yang diterapkan.
- **Ruang.** Dengan checkout Clang terbatas, workspace termasuk objek Git
  memakai 23,9 GiB. Setelah mengosongkan prebuilt dan sebagian
  checkout 6.18, tersedia 27 GiB sebelum M1. Pertahankan pemisahan
  `OUT_DIR`, `--work-dir` dan cache.

## M1–M2 — Bangun GKI lalu kompilasi modul minimum

**M1 selesai.** Kedua pemanggilan `kernel_build()` memakai
`//common:pahole`. Target perangkat menggunakan daftar `base` dan
`aarch64_additional_kmi_symbol_lists`. Label `mgk_64_k73` dan lokasi
output ditentukan di [profile.env](../../experiment/7.3/profile.env).
Gunakan pemetaan ini juga saat menyiapkan packer dan verifier 7.3.
Simpan `Module.symvers`, daftar produksi dan checksum GKI untuk M3.
Hasil `--nobuild` hanya membuktikan analisis target Bazel.

**M2 selesai.** [Mode objek](BUILD.md#kompilasi-objek-oot-m2) memeriksa
driver dari graf target user. Profil menunda Hiber, Task Turbo, VIP Engine
dan helper VIP codec. Encoder, decoder, VideoGo dan Loom tetap dibangun.
[Daftar konsumen dan dampak](STATUS.md#modul-yang-ditunda) menjadi acuan
pengujian integrasi. Gunakan rincian berikut untuk audit lanjutan.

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

- Ulangi pengukuran pada modul final. Dari 15 impor historis, 11 hilang
  bersama modul opsional dan empat registrasi scheduler ditunda di M2.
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

Bandingkan [ABI sementara AOSP](STATUS.md#abi-sementara-aosp) dengan
GKI lokal dan simpan hasilnya di luar `common`. Saat memperbarui pin,
periksa apakah cabang tujuan sudah memuat ABI 4 KiB yang sesuai dan
ulangi perbandingan dengan GKI baru.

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

Anggaran awal untuk satu pengembang, dalam hari kerja. M0–M2 telah
menutup persiapan, build GKI dan migrasi API untuk kompilasi objek.
Anggaran tersisa untuk integrasi, driver, pengemasan, audit dan uji awal
adalah **14–36 hari**. Dua static key dan pengganti hook NOHZ masih
perlu diselesaikan. Waktu tunggu ABI upstream dan akses perangkat belum
termasuk.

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
