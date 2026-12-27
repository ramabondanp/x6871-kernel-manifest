# Analisis Porting X6871 dari `6.18-lts` ke `common-android18-7.3`

Diperbarui pada 2026-12-13 (UTC).

`android18-7.3` kini Linux `7.3.1` dengan
`KMI_GENERATION=0`. Target GKI arm64 memakai daftar simbol, sementara
pin `f737500ce56a` belum memuat `gki/aarch64/abi.stg`. AOSP sudah
mengusulkan [ABI sementara di Gerrit](BRINGUP-LOG.md#abi-sementara-aosp).
[M2](BRINGUP-LOG.md#hasil-m2)
menghasilkan 448 objek modul AArch64. Angka impor 6.18 di bawah
menjadi pembanding historis. Pada profil minimum 7.3, 53 tracepoint
Android yang diimpor tersedia di GKI lokal. Dua static key scheduler
masih belum diekspor. Build `.ko`, `modpost`, ABI resmi dan uji boot
masih terbuka. Target awal hanya **Single `boot.img`**.

## Audit ulang profil X6871 terhadap common 7.3

**12 Desember 2026 — [M0 selesai](BRINGUP-LOG.md#revisi-dasar-m1-dan-m2).** Pemeriksaan ulang
pada checkout 7.3 mengonfirmasi daftar simbol, ekspor hook, header,
modul produksi dan hasil uji patch di bawah. `gki_defconfig` arm64
mengaktifkan Rust, CFI, tanda tangan modul dan WrapFD. Hasil build
dan pemeriksaan ekspor biner tersedia di [STATUS.md](../../7.3/STATUS.md).

Audit awal menemukan tiga hambatan sebelum kompilasi driver jika
profil 6.18 dipakai langsung. Dua proyek yang hendak dihapus sudah tidak
ada, kedua pemanggilan `kernel_build()` kekurangan argumen, dan label
daftar simbol MTK tidak punya berkas sumber.

Pembanding memakai manifest X6871 `72ee6553e4c6`, common 6.18-lts
`3a182c7628ca` sebelum patch, device `a1c44ef086a3`, dan vendor
`277ebdd3672a`. [Satu commit device sejak audit sebelumnya](https://github.com/ramabondanp/alps-kernel_device_modules/commit/a1c44ef086a32708e2a77048b6f6469a4b64fba5)
hanya mengubah tiga berkas SensorHub untuk pelacakan pemulihan NV.
`gki_defconfig` 7.3 mengaktifkan `CONFIG_DYNAMIC_DEBUG_CORE` dan
`sensorhub` mendefinisikan `DYNAMIC_DEBUG_MODULE`. Periksa impor
`__dynamic_pr_debug` saat staging karena 7.3 mengekspornya di
`lib/dynamic_debug.c` tetapi belum mencantumkannya di daftar arm64.

### M0–M1 — Hasil pemeriksaan manifest dan aturan build

| Pemeriksaan | Hasil dan tindakan |
|---|---|
| Android Repo | `repo manifest` menolak overlay 6.18 pada [manifest 7.3](https://android.googlesource.com/kernel/manifest/+/738ede0f697c93681f733c53c31c76dc0e0cd07e/default.xml) karena `kernel/common-modules/wonder`, kemudian `platform/external/ltp`. Setelah kedua `remove-project` dihilangkan dan pin common diganti ke 7.3 pada salinan uji, parser membaca **52 proyek**. Uji parser ini masih memakai cabang OOT 6.18. [Profil M0](../../../profiles/7.3/local_manifest-7.3.xml) sudah memakai kedua cabang OOT 7.3. Analisis Bazel M1 lulus dengan 52 proyek terkunci. `wonder.ko` kini berasal dari `drivers/android/wonder` di common. |
| Rust | Manifest memasok `prebuilts/rust-toolchain/linux-musl-x86`. [Kleaf memilih direktori pertama yang tersedia](https://android.googlesource.com/kernel/build/+/f52b9bdfe10e447ba004219fbcde35070b022a06/kleaf/impl/rust_toolchain_repository.bzl#21), dengan `linux-x86` lebih dahulu. Pisahkan prebuilt 6.18 agar tidak membayangi toolchain baru. |
| MGK | Pada salinan MGK `1c28234db362` dengan [patch 6.18](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/patches/bazel_mgk_rules-6.18.patch), kedua panggilan di `mgk.bzl` tidak memasok `pahole`. Argumen ini opsional di Kleaf `e4bd4e8ba9a8` dan [wajib di Kleaf 2027](https://android.googlesource.com/kernel/build/+/f52b9bdfe10e447ba004219fbcde35070b022a06/kleaf/impl/kernel_build.bzl#104). M1 memakai label publik [`//common:pahole`](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/BUILD.bazel#1354) untuk keduanya. [Patch MGK](../../../profiles/7.3/patches/bazel_mgk_rules-7.3.patch) juga menyesuaikan pemetaan proyek dan header yang dihasilkan. |
| Daftar KMI | [Device `BUILD.bazel`](https://github.com/ramabondanp/alps-kernel_device_modules/blob/a1c44ef086a32708e2a77048b6f6469a4b64fba5/BUILD.bazel#L63-L65) menunjuk `//common:gki/aarch64/symbols/mtk` yang tidak ada di 7.3. Profil M1 mengikuti [target GKI arm64](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/BUILD.bazel#201) dengan `base` dan `aarch64_additional_kmi_symbol_lists`. Pisahkan daftar tambahan lokal dari penilaian ABI resmi. |

Gabungan `base`, `db845c`, `desktop`, `kunit` dan `virtual_device`
memuat **2.886 nama unik**, tanpa entri berawalan `__tracepoint_android_`.
Dari 3.038 nama di `symbols/mtk` 6.18-lts, 1.489 ada dalam gabungan itu
dan 1.549 tidak tercantum. Hitungan ini membandingkan daftar teks setelah
mengabaikan komentar, baris kosong dan judul bagian. Untuk mengetahui
impor yang benar-benar gagal, cocokkan biner OOT dengan `Module.symvers`.

### M2–M4 — Hasil pemeriksaan source dan daftar modul

- **Header.** `tools/check-private-structs.py` lulus untuk `vb2_dc_buf`
  dan tidak menemukan definisi ulang tujuh struct yang dipantau.
  Audit M0 **gagal**.
  Dua dari 110 entri `ack_headers.bzl` hilang, dikonfirmasi juga oleh
  `scripts/audit-6.18-ack-headers.py`. Setelah migrasi di M1, 109 entri lulus.
  Header devfreq publik sudah tersedia melalui Kleaf.
- **Scheduler.** Pencarian ekspor tracepoint di kedua tree mengonfirmasi
  seluruh 15 nama di §3 diekspor di 6.18-lts dan tidak ditemukan sebagai
  ekspor di 7.3. Untuk lima simbol internal lain, dua fungsi berganti
  nama ekspor dan satu menjadi inline. Prioritaskan dua static key di §3.
- **Modul produksi.** `scripts/gen-6.18-gki-modules.py` menghasilkan 90
  nama (82 common + 8 arm64). Lima modul CoreSight dikecualikan dari
  proteksi, sehingga ada **85 modul produksi terproteksi**. Jika pola
  pencarian semua literal `.ko` di staging dan verifier diterapkan pada
  `bazel/modules_private.bzl`, hasilnya 127 nama setelah pengecualian,
  termasuk KUnit dan `pwrseq-core.ko` untuk x86.
  Bedakan [daftar produksi dan proteksi Kleaf](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/BUILD.bazel#98).
  Kleaf juga mempertimbangkan KUnit untuk proteksi, tetapi tidak
  memasukkannya ke daftar produksi.
- **Urutan muat.** Setelah `@include` X6871 diurai dengan
  [parser daftar modul](../../../tools/module_list.py), empat nama produksi
  terproteksi masih muncul di daftar lama, yaitu `cfg80211` dan
  `mac80211` di vendor serta `zram` dan `zsmalloc` di ODM. Saat mengalihkan
  sumber ke GKI, pertahankan `cfg80211.ko` sebagai penentu fase pasca-vendor
  di [daftar tahap kedua](../../../devices/soc/mt6895/stage2-modules.txt).
  Pastikan `incrementalfs.ko` tetap terjangkau setelah pemangkasan staging.
- **Patch.** `git apply --check` lulus untuk suffix Kleaf, kompatibilitas
  SELinux dan kedua patch aturan Motorola 6.18. Kecocokan teks patch
  belum membuktikan kompatibilitas API Kleaf. Kedua patch Single Boot
  masih gagal di `init/initramfs.c` dan
  `kernel/module/main.c`. Belum ada hasil `modpost` OOT, pemindaian CFI biner
  atau verifikasi 8/8.

## Snapshot Aktif: `f737500ce56a` (12 Desember 2026)

Sejak snapshot dokumentasi `669ab545af40`, cabang `android18-7.3` menerima
[117 commit WrapFD/Rust](https://android.googlesource.com/kernel/common/+log/669ab545af40964b9f59a0f40ecb72cff13b26f1..5cd7691d662aa2eb56ab8cbbab805736e47fd0ac)
dan [2 commit hook](https://android.googlesource.com/kernel/common/+log/5cd7691d662aa2eb56ab8cbbab805736e47fd0ac..f737500ce56abe03552e81a470e40e78f905e98f).
Total 119 commit dan 61 path berubah. `android18-7.3-lts` tetap di
[`e412b1a5c0f4`](https://android.googlesource.com/kernel/common/+/e412b1a5c0f4f9ee32ff309c7e81b1f569573212);
hasil cabang utama tidak otomatis berlaku untuk LTS. Manifest AOSP masih di
`738ede0f697c`; Kleaf `main-kernel-2027` yang diperiksa di `f52b9bdfe10e`.
Audit awal snapshot ini memakai device `40649bc82c02` dan vendor `277ebdd3672a`;
angka 77 impor tetap berasal dari staging 6.18.67 historis, bukan build baru.

| Area | Temuan di snapshot aktif |
|---|---|
| WrapFD | `CONFIG_ANDROID_WRAPFD=y` pada GKI arm64. `wrapfd_kunit.ko` masuk daftar KUnit, bukan daftar 90 modul GKI produksi. Tidak ada pemanggilan WrapFD langsung yang ditemukan di source OOT X6871. Ukur ulang ukuran `Image` dan uji jalur buffer kamera/display saat bringup. |
| Scheduler | [`b1c5b76280b6`](https://android.googlesource.com/kernel/common/+/b1c5b76280b678ecd1334e5a54e8fc6848a3e0fd) memulihkan **titik panggil**, bukan ekspor, untuk `android_rvh_{enqueue,dequeue}_task_fair`. `scheduler.ko` memakai callback fair untuk trace EEVDF; DPT memakai hook generik terpisah. `mtk_core_ctl.ko` memakai callback fair untuk menghitung aktivitas sesuai kebijakan. Kedua konsumen mendaftarkan data `NULL`; batas dua probe per restricted hook tetap berlaku. Verifikasi hasil kedua registrasi dan keseimbangan penghitung saat migrasi atau delayed dequeue. |
| Probe perangkat | [`f737500ce56a`](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f) mengekspor `android_rvh_dpm_prepare` dan memanggilnya di sekitar `wait_for_device_probe()`; tidak ada konsumen di kedua repo OOT. Kedua hook fair dan hook probe belum ada di daftar simbol arm64. |
| ABI dan modul | KMI 0, `abi.stg` arm64 belum ada pada pin ini, dan **15/77** nama historis tetap tidak diekspor. Batas data vendor per task 512 byte dan status IncFS sebagai modul GKI terproteksi tidak berubah. |

## Pembaruan Audit Upstream 12 Desember 2026 (Historis)

Perbandingan [`206ffb5e684e` → `669ab545af40`](https://android.googlesource.com/kernel/common/+log/206ffb5e684ea4d0a4f3a2a2cff58ee5b356758d..669ab545af40964b9f59a0f40ecb72cff13b26f1)
mencakup **187 commit baru**. KMI tetap 0, daftar simbol GKI arm64 tidak
berubah, dan pin tersebut belum memuat `gki/aarch64/abi.stg`. Cabang
[`android18-7.3-lts`](https://android.googlesource.com/kernel/common/+/e412b1a5c0f4f9ee32ff309c7e81b1f569573212)
juga sudah Linux `7.3.1`, tetapi belum memuat kedua hook `rwsem` di
bawah. Hitungan cabang utama tidak berlaku untuk LTS.

| Area | Delta terhadap audit 11 Desember |
|---|---|
| Ekspor hook OOT | `drivers/android/vendor_hooks.c` menambah 28 ekspor tracepoint, termasuk `android_vh_alter_rwsem_list_add` dan `android_vh_rwsem_init`. Dari 77 nama impor OOT pada staging 6.18.67 yang sama, **62 punya ekspor di source; 15 belum punya** (§3). Kedua nama `rwsem` belum ada di [daftar simbol GKI arm64](https://android.googlesource.com/kernel/common/+/669ab545af40964b9f59a0f40ecb72cff13b26f1/gki/aarch64/symbols/). |
| `task_turbo` | Kedua hook punya prototipe yang cocok dan call site di 7.3. Namun [callback X6871](https://github.com/ramabondanp/alps-kernel_device_modules/blob/c1ed0ff6192ab8c5d7f94e1b29093d06c8a6db78/drivers/misc/mediatek/task_turbo/task_turbo.c#L296-L302) masih mengakses `sem->wait_list`; [7.3.1 memakai `first_waiter`](https://android.googlesource.com/kernel/common/+/669ab545af40964b9f59a0f40ecb72cff13b26f1/include/linux/rwsem.h#60). Antrean perlu diadaptasi, bukan sekadar menyambungkan kembali callback. |
| Layout task dan modul GKI | Batas data vendor per task tetap 512 byte. Ukur ulang layout MTK pada port; angka 472 byte dari 6.18 bukan bukti untuk 7.3. [Daftar modul GKI](https://android.googlesource.com/kernel/common/+/669ab545af40964b9f59a0f40ecb72cff13b26f1/bazel/modules_private.bzl) bertambah dari 89 ke 90 (82 common + 8 arm64) dengan `gpio-shared-proxy.ko`; IncFS tetap modul. |

Hitungan hook adalah audit source terhadap set impor 6.18 yang sama,
bukan hasil link, ABI biner, atau uji callback di perangkat.

## Pembaruan Audit Upstream 11 Desember 2026 (Historis)

Audit memeriksa 202 commit sejak `b89408ff08b8` hingga
[`206ffb5e684e`](https://android.googlesource.com/kernel/common/+/206ffb5e684ea4d0a4f3a2a2cff58ee5b356758d).
Manifest [`common-android18-7.3`](https://android.googlesource.com/kernel/manifest/+/738ede0f697c93681f733c53c31c76dc0e0cd07e/default.xml)
tetap di `738ede0f697c` dan memakai Kleaf `main-kernel-2027`
(`9cc3cb1ee11a` saat diperiksa). AOSP juga punya
[manifest LTS tersendiri](https://android.googlesource.com/kernel/manifest/+/918d9c42f8aeb64314f697b2fba72daa5ccee0e3/default.xml)
(`918d9c42f8ae`) yang menunjuk ke `android18-7.3-lts`
([`cf2ff0a9c608`](https://android.googlesource.com/kernel/common/+/cf2ff0a9c6084e8ca3089a1b3fd1b77f5d8f8b73)).
Snapshot LTS juga masih Linux `7.3.0` dan KMI 0 (tertinggal 47 commit di
belakang `android18-7.3`, dengan merge terakhir di `c61941ea8a58`).
Cabang `upstream-linux-7.3.y` sudah berada di `5c9866169944` (`Linux
7.3.8`), tetapi belum di-merge ke keduanya.

Pembanding X6871 memakai manifest `12aa055`, GKI `8c68c7fdb2f2`, modul
perangkat `c1ed0ff6192ab`, dan modul vendor `277ebdd3672a`. Impor hook
diperiksa dengan `llvm-nm` pada 502 berkas modul hasil staging Single Boot
`6.18.67`, lalu dicocokkan dengan ekspor tracepoint di source upstream.

| Area | Hasil audit ulang dan dampak ke X6871 |
|---|---|
| Skala frekuensi & vendor hook | [`da1b51ce2f79`](https://android.googlesource.com/kernel/common/+/da1b51ce2f79) memulihkan ekspor dan pemanggilan `android_vh_arch_set_freq_scale` yang diimpor `cpufreq_sugov_ext.ko`. Prototipenya cocok dengan 6.18. Dari 77 hook unik yang diimpor modul OOT pada staging ini, jumlah yang punya ekspor di source naik dari 59 ke 60. Sebanyak 17 masih tanpa ekspor. Lima impor yang hanya berasal dari modul GKI `rust_binder.ko` dan `zsmalloc.ko` dikeluarkan dari hitungan OOT. |
| Scheduler dan Binder | [`2368ad1cfc38`](https://android.googlesource.com/kernel/common/+/2368ad1cfc38) memulihkan pemanggilan `android_rvh_set_user_nice_locked` dan `android_rvh_sched_setaffinity`. `task_turbo.ko` masih mengimpor `android_rvh_set_user_nice`, hook berbeda yang belum punya ekspor. Lima simbol internal scheduler di §3 juga belum punya ekspor. GKI arm64 tetap memilih Rust Binder seperti pada snapshot sebelumnya. Audit jalur Binder perlu memeriksa pemanggilan hook saat runtime sebelum mengaktifkan kembali fungsi `task_turbo`, `hiber`, dan `vip_engine`. |
| Data vendor per task | [`c61941ea8a58`](https://android.googlesource.com/kernel/common/+/c61941ea8a58) menambahkan alokasi arm64 dinamis lewat `android_arch_task_struct_size=` dengan batas hardcoded `ANDROID_TASK_STRUCT_VENDOR_SIZE_MAX` **512 byte** (turun dari `CONFIG_GKI_TASK_STRUCT_VENDOR_SIZE_MAX=1280` di `6.18`), dan [`f2489b9d54a1`](https://android.googlesource.com/kernel/common/+/f2489b9d54a1) me-revert sisa padding `init_task` lama (diganti buffer `android_init_task_vendor_data_pad[512]`). Baik `CONFIG_GKI_DYNAMIC_TASK_STRUCT_SIZE` maupun `CONFIG_GKI_TASK_STRUCT_VENDOR_SIZE_MAX` tidak ada di `7.3`, sehingga guard `mtk_check_task_vendor_size()` di `drivers/misc/mediatek/sched/eas/sched_main.c` otomatis ter-compile-out (dan pengecekan batas atasnya masih merujuk `CONFIG_GKI_TASK_STRUCT_VENDOR_SIZE_MAX`). Selain itu, `android_task_vendor_data()` berubah dari `static inline` di `include/linux/sched/task.h` menjadi `EXPORT_SYMBOL_GPL` di `arch/arm64/kernel/setup.c` (deklarasi di `arch/arm64/include/asm/processor.h`, belum masuk symbol list `gki/aarch64/`), sementara `arch_task_struct_size` tidak di-export di `6.18` maupun `7.3`. Pemeriksaan `fdtget` pada [DTB stock SP20](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1/vendor_bootimg/01_dtbdump_MT6895.dtb) menemukan `android_arch_task_struct_size=512` di `/chosen/bootargs`. Disassembly `init_module` pada `scheduler.ko` 6.18 menunjukkan `sizeof(struct mtk_task)` **472 byte** (sisa 40 byte). Pada `7.3`, tanpa bootarg yang diterima, task biasa hanya dialokasikan sebesar `struct task_struct`; ukur ulang layout pada konfigurasi port dan perbarui guard `mtk_check_task_vendor_size()` agar tidak ter-compile-out. |
| Incremental FS | [`df61c6f0eca0`](https://android.googlesource.com/kernel/common/+/df61c6f0eca0) memindahkan `CONFIG_INCREMENTAL_FS=y` ke `m` dan mendaftarkan `fs/incfs/incrementalfs.ko` sebagai modul GKI terproteksi, sehingga total modul GKI arm64 di `bazel/modules_private.bzl` naik dari **88** (`81` common + `7` arm64) menjadi **89** (`82` common + `7` arm64). Pastikan salinan bertanda tangan masuk `system_dlkm` atau staging Single Boot, dimuat sebelum userspace membutuhkan IncFS, dan lulus uji instalasi inkremental. Aturan pengemasan `cfg80211`, `mac80211`, `zram`, dan `zsmalloc` tetap berlaku. |
| KMI, `gki_defconfig`, dan build eksternal | Daftar simbol arm64 hanya bertambah `__ieee80211_create_tpt_led_trigger` di `gki/aarch64/symbols/virtual_device` (berpasangan dengan `CONFIG_MAC80211_LEDS=y` pada [`a8b0302e6301`](https://android.googlesource.com/kernel/common/+/a8b0302e6301)). Rangkaian penambahan simbol desktop masuk daftar **x86_64**. `gki_defconfig` arm64 juga mengaktifkan `CONFIG_GUNYAH=y`, `CONFIG_GUNYAH_IRQFD=y`, `CONFIG_GUNYAH_IOEVENTFD=y`, dan `CONFIG_GUNYAH_QCOM_TRUSTED_VM=y` ([`dcffc4052f06`](https://android.googlesource.com/kernel/common/+/dcffc4052f06), [`47b2ccc35b76`](https://android.googlesource.com/kernel/common/+/47b2ccc35b76)); tidak dipakai MT6895, tetapi ukur ulang pengaruhnya terhadap margin ukuran `Image` saat build 7.3 pertama. [`18c1286ff8d8`](https://android.googlesource.com/kernel/common/+/18c1286ff8d8) memperbaiki pencarian daftar proteksi modul oleh `modpost` pada build eksternal (`KBUILD_EXTMOD`); verifikasi lewat target Kleaf OOT dan build Single Boot saat bringup. |
| Patch dan API porting | `git apply --check` lulus untuk patch kompatibilitas SELinux dan patch suffix Kleaf. Kedua patch Single Boot masih konflik di `init/initramfs.c` dan `kernel/module/main.c`. Delta ini tidak mengubah direktori DRM atau implementasi `videobuf2-dma-contig.c`, sehingga temuan display dan layout `vb2_dc_buf` dari audit awal tetap berlaku terhadap delta upstream ini. |

Prioritas sebelum bringup adalah memastikan kapasitas data vendor per task,
menentukan modul scheduler/Binder yang bisa dimuat dengan aman, dan
memverifikasi urutan muat IncFS. Angka dan tabel perbandingan berikut
berasal dari audit awal 5 Desember dengan baseline build berbeda.

## Ringkasan Kelayakan

Audit awal menunjukkan sebagian besar API dan layout yang diperiksa
masih cocok. Prioritas adaptasi manual ada pada display, WLAN, dan modul
yang bergantung pada hook internal scheduler serta Binder.

| Indikator Terukur | Hasil Audit (`6.18.66` vs `7.3.0`) |
|---|---|
| Simbol `vmlinux` diimpor `438` modul OOT `6.18` | `2.653` simbol unik; hanya **~10 kelompok API upstream Linux** benar-benar berubah/dihapus |
| Header privat `ack_headers.bzl` (`110` entri) | Hanya **2** header berubah (`drivers/devfreq/governor.h` naik jadi header publik `include/linux/devfreq-governor.h`; `kernel/sched/ext.h` pindah ke `kernel/sched/ext/ext.h`) |
| Paritas struct privat `struct vb2_dc_buf` | **100% identik** di `videobuf2-dma-contig.c` |
| Vendor hook aktif OOT (`79` unik di `11` modul) | **62 sudah hadir dengan 0 perubahan prototipe**; `17` belum ada di snapshot pra-KMI-freeze (`task_turbo`, `hiber`, `scheduler`, `vip_engine`) |
| Patch `common` & Kleaf X6871 (`4` patch) | `2` apply bersih (`selinux-firmware-load-compat`, `kleaf-localversion-suffix`); `2` patch single-boot konflik pada snapshot awal (`init/initramfs.c` & `kernel/module/main.c`) |
| Margin ruang Single `boot.img` | `Image.lz4` `42,3 MiB` di `boot_a` `64 MiB` (`~21,7 MiB` bebas); `Image` uncompressed `63,9 MiB` dari batas `124,5 MiB` `mb_kernel` |

## Baseline Snapshot yang Dibandingkan

| Komponen | Referensi `6.18-lts` | Snapshot Upstream `android18-7.3` |
|---|---|---|
| `kernel/manifest` | `common-android17-6.18-2026-09` (`main-kernel-2026`) | `common-android18-7.3` (`738ede0f697c`, `main-kernel-2027`) |
| `kernel/common` | `8822b8a9b90c` + patch SELinux `2b579a354616` (Linux `6.18.66`, KMI `6`) | `android18-7.3` (`b89408ff08b8`, Linux `7.3.0`, KMI `0` / pra-freeze) |
| `alps-kernel_device_modules` | `x6871-android17-6.18` (`0ef1be65910c`) | — (basis cabang `7.3` nanti) |
| `alps-vendor_mediatek_kernel_modules` | `x6871-android17-6.18` (`0f7a30cc7da5`) | — (basis cabang `7.3` nanti) |

---

## 1. Delta Permanen Build System, Kleaf & GKI (`main-kernel-2027`)

| Area | Kondisi `6.18` | Perubahan di `android18-7.3` | Dampak Porting |
|---|---|---|---|
| **Manifest & Kleaf** | `main-kernel-2026` | `main-kernel-2027`; `bazel.MODULE.bazel` menaikkan `rules_cc` (`0.2.17`), `rules_python` (`1.7.0`), `rules_shell` (`0.6.1`), `rules_rust` (`0.63.0`), menambah bzlmod `abseil-cpp`/`protobuf`/`zlib`, `@kleaf_python_toolchain`, `stg` lokal, dan menghapus `prebuilt_rust` lokal | Refresh `patches/bazel_mgk_rules` (`mgk.MODULE.bazel`) untuk `main-kernel-2027`. `patches/kleaf-localversion-suffix.patch` **apply bersih**. |
| **Konstanta toolchain** | `common/build.config.constants` menunjuk ke `bazel/constants.scl` (`CLANG=r596125`, `RUSTC=1.91.1.p4`) | Symlink lama hilang. `common/bazel/constants.scl` berisi `CLANG_VERSION="r596125"`, `RUSTC_VERSION="1.98.1.p1"`, `KMI_GENERATION=0`. | Patch MGK 6.18 sudah menghapus pembacaan langsung `build.config.constants`. Pertahankan ekstensi toolchain Kleaf yang memilih `//common:bazel/constants.scl`. |
| **Modul GKI terproteksi (`bazel/modules_private.bzl`)** | `88` GKI (`cfg80211`/`mac80211` di luar GKI; `zram`/`zsmalloc` di `_COMMON_UNPROTECTED_MODULES_LIST`) | `88` GKI pada snapshot awal *(naik menjadi `89` di `206ffb5e684e` setelah `fs/incfs/incrementalfs.ko` masuk)*: **`cfg80211.ko` & `mac80211.ko` masuk ke GKI terproteksi**, dan **`zram.ko` & `zsmalloc.ko` dihapus dari daftar unprotected** (kini terproteksi juga). Dihapus: `gzvm.ko`, `rust_binder.ko`, `dwc_pcie_pmu.ko`, `pwrseq-core.ko`. Ditambah: `wonder.ko`, `tcp_bbr.ko`. | **Perubahan daftar modul:** keluarkan `cfg80211.ko`/`mac80211.ko` dari `vendor_dlkm` dan `zram.ko`/`zsmalloc.ko` dari `odm_dlkm`; pakai salinan bertanda tangan GKI `system_dlkm`. Regenerasi `gki_modules_7.3.bzl` lewat `scripts/gen-6.18-gki-modules.py`. |
| **Kconfig GKI (`gki_defconfig`)** | `CONFIG_MODULE_SIG_SHA1=y`, `CONFIG_CFI=y` pada `3a182c7628ca` | `CONFIG_MODULE_SIG_SHA256=y`, `CONFIG_CFI=y` | Pakai `.config`, sertifikat dan modul satu set build. Empat referensi `CONFIG_CFI_CLANG` di `sched_cus/BUILD.bazel` berada pada target di luar allowlist X6871. Periksa dependensi hasil Bazel sebelum mengubahnya. |
| **3 Patch `common` X6871** | `selinux-firmware-load-compat`, `single-boot-initramfs-last`, `single-boot-modload` | - `common-6.18-selinux-firmware-load-compat.patch`: **apply bersih** (`security/selinux/hooks.c`, offset `+237`).<br>- `common-6.18-single-boot-initramfs-last.patch`: konflik di `init/initramfs.c` (`do_populate_rootfs()` kini memanggil `unpack_initramfs(cookie)` di dalam `scoped_with_init_fs()`).<br>- `common-6.18-single-boot-modload.patch`: 4/5 file apply bersih; hanya 1 hunk di `kernel/module/main.c` (`mod->args = strndup_user(...)` menjadi variabel lokal `args = strndup_user(...)`). | Keduanya masih gagal `git apply --check` di snapshot aktif; lihat Fase 2 untuk pemeriksaan semantik. |

---

## 2. Delta Permanen API Upstream Linux (`6.19 → 7.3`) pada Modul OOT

Hasil pemindaian `438` modul OOT `6.18` (`2.653` simbol `vmlinux` unik) dan
perbandingan struct inti terhadap `android18-7.3`:

| # | Perubahan API `6.19 → 7.3` | Pengganti di `7.3` | Modul X6871 Terdampak | Estimasi Usaha |
|---|---|---|---|---|
| 1 | **`strncpy()` dihapus** dari `lib/string.c` | `strscpy()` / `strscpy_pad()` / `memcpy()` | **~44 modul** (`aee_aed`, `apusys`, `bt_drv_6895`, `blocktag`, dll.) | **Mekanis** (codemod + cek buffer non-NUL) |
| 2 | **`alarm_start()` / `alarm_start_relative()` dihapus** dan callback `alarm_init()` berubah ke `void (*)(struct alarm *, ktime_t)` | `alarm_start_timer(alarm, expires, false/true)` + ubah return handler `ALARMTIMER_NORESTART` → `void` | **8 modul** (`mt6375-battery`, `mt6375-auxadc`, `mtk_battery_manager`, `tc_charger_framework`, `tc_ambient_temp_det`, `tc_pep50`, `tcpc_class`, `conninfra`) | **Mekanis / Rendah** |
| 3 | **`vb2_ops_wait_prepare` & `vb2_ops_wait_finish` dihapus** | Hapus `.wait_prepare`/`.wait_finish` (kunci ditangani otomatis lewat `q->lock`) | **7 modul media** (`mtk-cam-isp`, `mtk-mml`, `mtk-vcodec-dec/enc`, `mtk_aie_71`, dll.) | **Review mutex tiap queue** |
| 4 | **`register_syscore_ops()` dihapus** | `register_syscore(struct syscore *)` / `unregister_syscore()` | **4 modul** (`ccci_md_all`, `mtk-lpm-legacy`, `mtk-lpm-dbg-common-v1-legacy`, `mtk-spmi-pmic-adc`) | **Rendah** |
| 5 | **`drm_panel_init()` menjadi privat** | `devm_drm_panel_alloc()` | **1 modul** (`panel-rm69220-vdo-x6871`) | **Review alokasi dan cleanup** |
| 6 | **DRM Atomic / VBlank / Bridge:** `drm_wait_one_vblank()`, `drm_atomic_state_{alloc,init,clear,default_release}`, `__drm_atomic_state_free`, dan non-atomic `drm_bridge_funcs` (`enable`/`disable`/`pre_enable`/`post_disable`) | `drm_crtc_wait_one_vblank()`, jalur `config->funcs->atomic_state_*` baru, serta migrasi callback bridge ke `atomic_*` bila dipakai | **1 modul kritis** (`mediatek_drm_v1.ko` — display/CWB/Iris) | **Sedang–Tinggi** (fokus manual utama) |
| 7 | **ASoC `snd_soc_component_driver`:** `.pcm_construct`/`.pcm_destruct` diganti nama | `.pcm_new` / `.pcm_free` *(makro `_Generic` `snd_soc_register_component()` tetap tersedia di `include/sound/soc.h`)* | Audio MTK (`mtk-soc-pcm-*`, `snd-soc-mt6895-afe`, `snd-soc-mtk-scp-ultra`, dll.) | **Mekanis / Rendah** |
| 8 | **UFS `ufs_hba_variant_ops`:** `int max_num_rtt` diganti callback | `int (*get_hba_nortt)(struct ufs_hba *hba)` | `ufs-mediatek-mod.ko` | **Sangat Rendah** |
| 9 | **Header privat `ack_headers.bzl` (`2/110`):** `drivers/devfreq/governor.h` & `kernel/sched/ext.h` | M1 memakai `#include <linux/devfreq-governor.h>` untuk APU dan Mali A16W, serta `kernel/sched/ext/ext.h` untuk scheduler. Kompilasi driver di M2. | `apu_top`, `mali_kbase`, `scheduler` | **Sangat Rendah** (`scripts/audit-6.18-ack-headers.py`) |
| 10 | **Lain-lain kecil:** `__request_percpu_irq` → `request_percpu_irq_affinity`, `bitmap_print_to_pagebuf` → `sysfs_emit("%*pb")`, `free_reserved_page`, `page_pinner` (`CONFIG_PAGE_PINNER`) | Sesuaikan 1–2 call site per modul | `ffa_v11`, `gz_irq_mod`, `arm_dsu_pmu`, `ccci_util_lib`, `ccci_dpmaif`, `gz_*`, `monitor_hang` | **Rendah** |
| 11 | **Mali MM (`mali_kbase_mt6895_a16w`):** `SetPageMovableOps` / `PG_movable_ops` | Page migration sudah dinonaktifkan di `1a6f030`, sehingga `mali_kbase` terhindar dari churn `movable_ops` | `mali_kbase_mt6895_a16w.ko` | **Rendah** (pertahankan nonaktif) |
| 12 | **WLAN (`wlan_drv_gen4m_6895`)** | [`tx_control_port`](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/include/net/cfg80211.h#5608) menerima `u64 cookie` menggantikan `u64 *cookie`. [Profil 6895](https://github.com/ramabondanp/alps-vendor_mediatek_kernel_modules/blob/277ebdd3672af9d6fd4b7c801e6eab19940c54a9/connectivity/wlan/core/gen4m/module_variable.bzl#L1308) mewarisi `CFG_SUPPORT_CONTROL_PORT_OVER_NL80211=0` dari `local_defines_connv2`. Jangan menambal callback nonaktif. | Periksa `wiphy` dan link dengan `cfg80211`/`mac80211` GKI bertanda tangan. | **Sedang** |

Struct inti yang terverifikasi **tetap kompatibel** pada snapshot ini:
`drm_panel_funcs`, `devfreq_dev_profile`, `i2c_driver`, `mmc_host_ops`,
`dma_buf_ops`, `thermal_zone_device_ops`, `iommu_ops`, `platform_driver`,
`power_supply_desc`, `struct vb2_dc_buf`, serta field EEVDF
`cfs_rq.h_nr_queued`/`h_nr_runnable`.

---

## 3. Gap KMI dan Vendor Hook

Periksa ulang ekspor berikut saat memilih snapshot bringup. Sebagian
perubahan upstream masih masuk selama fase KMI 0.

1. **ABI dan lima nama internal scheduler.** Daftar KMI lokal memiliki
   satu tambahan terhadap 2.885 nama di [Gerrit 4468023 PS6](https://android-review.googlesource.com/c/kernel/common/+/4468023/6),
   yaitu `__ieee80211_create_tpt_led_trigger` di `symbols/virtual_device`.
   Tidak ada objek M2 yang mengimpor nama itu. Meski daftar nama
   hampir sama, [CRC kedua revisi berbeda](BRINGUP-LOG.md#abi-sementara-aosp).
   Pisahkan kasus berikut sebelum memutuskan perubahan OOT.
   - [Makro `__task_rq_lock` dan `task_rq_lock`](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/kernel/sched/sched.h#1977)
     memanggil `___task_rq_lock` dan `_task_rq_lock` yang
     [diekspor GPL](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/kernel/sched/core.c#846).
     Pertahankan makro beserta anotasi locking. Periksa hasil link
     `mtk_game` dan modul yang memakai pengunci ini.
   - [`raw_spin_rq_unlock`](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/kernel/sched/sched.h#1691)
     kini inline. Periksa impor setelah kompilasi ulang.
   - **Risiko link tersisa pada dua static key.** `scheduler` memakai
     `task_is_blocked()` di `eas/balance.c`, yang melalui
     `sched_proxy_exec()` merujuk `__sched_proxy_exec`.
     `cpufreq_sugov_ext` memakai `scx_switched_all()` di `util/cpu_util.c`
     dan `sugov/cpufreq_sugov_main.c`, yang merujuk `__scx_switched_all`.
     GKI mengaktifkan `CONFIG_SCHED_PROXY_EXEC` dan `CONFIG_SCHED_CLASS_EXT`,
     tetapi kedua key tidak punya ekspor di source 7.3. Melepas tiga
     modul opsional tidak menghapus jalur ini. Verifikasi dengan
     `llvm-nm -u` dan `modpost` sebelum menyimpulkan dampak biner.
2. Audit awal mencatat **17 dari 79 vendor hook OOT** tanpa ekspor.
   Pada set impor 6.18.67 yang dipakai untuk audit 11–12 Desember,
   **15 dari 77 nama unik** masih tanpa ekspor di `f737500ce56a`.
   Dua nama Binder yang juga dipakai `vip_engine.ko` dihitung sekali.
   - `task_turbo.ko` (`7`): `android_rvh_set_task_comm`,
     `android_rvh_set_user_nice`, `android_vh_alter_futex_plist_add`,
     `android_vh_binder_restore_priority`, `android_vh_binder_set_priority`,
     `android_vh_binder_transaction_init`, `android_vh_cgroup_set_task`
   - `hiber.ko` (`4`): `android_vh_binder_alloc_new_buf_locked`,
     `android_vh_binder_preset`, `android_vh_binder_reply`,
     `android_vh_binder_trans`
   - `scheduler.ko` (`4`): `android_rvh_cpu_util_cfs_boost`,
     `android_rvh_find_new_ilb`, `android_rvh_replace_next_task_fair`,
     `android_vh_sched_pelt_multiplier`
   - `vip_engine.ko` (`2`): `android_vh_binder_restore_priority`,
     `android_vh_binder_set_priority`
   - *Kontingensi (`AGENTS.md` §7):* bila sebagian hook tidak kembali setelah
     KMI freeze, `task_turbo`, `hiber`, dan `vip_engine` adalah modul hook
     opsional yang dapat dipertimbangkan untuk dinonaktifkan. Periksa
     dependensi balik dan uji boot serta hardware inti sebelum menganggap
     perubahan aman.

### Audit kesetaraan fitur M3

Pada M3.0, susun inventaris dari X6871 6.18-lts yang sudah berjalan,
kebutuhan userspace firmware SP20 dan implementasi AOSP 7.3 pada pin
yang diuji. Gunakan Gerrit untuk melacak perubahan yang masih ditinjau.
Utamakan implementasi native 7.3 bila perilakunya memenuhi kebutuhan
perangkat. Catat bukti pemetaan bila nama simbol atau modul berubah.

[Inventaris awal](../../7.3/build/manual.md#seri-patch-dan-pembaruan-pin) memakai
`verify-feature-parity.py` untuk mengukur impor M2 dan ekspor M1.
[Audit M3.6](M3.6-AUDIT.md) membandingkan hasil tersebut dengan `full`.

| Aspek | Bukti yang dibandingkan |
|---|---|
| Modul | Kconfig efektif, graf DDK, hasil build, dependensi dan urutan muat |
| Hook dan simbol | Deklarasi, titik panggil, registrasi callback, impor objek dan ekspor kernel atau modul penyedia |
| Data privat | Ukuran dan offset struktur, kapasitas data vendor per task serta pemeriksaan batas alokasi |
| Userspace | Nomor ioctl, arah, ukuran dan layout payload yang dipakai firmware SP20 |

Untuk tiap fitur, laporkan konsumen, penyedia, revisi, bukti dan status
implementasi (tersedia, padanan native, hilang atau belum diperiksa).
Catat hasil runtime secara terpisah. Keberadaan simbol saja belum
membuktikan callback dipanggil atau ioctl bekerja pada perangkat.

### Profil minimum: dependensi balik dan prioritas hook

Penundaan di bagian ini berlaku untuk M2 dan profil cadangan.
[Keputusan M3](BRINGUP-PLAN.md#tahapan-m3)
menargetkan pemulihan fitur tersebut pada GKI eksperimen.

| Modul | Rencana untuk kompilasi eksperimen |
|---|---|
| `hiber.ko` | Kandidat dikeluarkan dari target dan daftar staging/load ODM 7.3. Tidak ada ekspor untuk modul lain, tetapi layanan freeze aplikasi memakai netlink; dampak ke userspace stock belum diverifikasi. |
| `task_turbo.ko` + `vip_engine.ko` | Lepas sebagai satu kelompok. `vip_engine` memakai ekspor `task_turbo`. Konsumen aktif VIP: `mtk-vcodec-sys-api` memakai `set_task_priority`, `videogo` memakai `enforce_ct_to_vip`, dan `mtk_game` memakai konfigurasi VIP Loom. Tunda adaptor codec, pertahankan encoder/decoder dan cek fallback prioritas yang sudah ada. Pisahkan bagian VIP pada VideoGo/Loom dan dependensi Bazel-nya tanpa stub. |
| `scheduler.ko` | Pertahankan modul inti dan dependennya. Batasi kompilasi callback yang hilang lewat kapabilitas profil 7.3 yang eksplisit; jangan menghapus fungsi inti pendamping atau menyatakan fiturnya sudah setara. |

Sinkronkan overlay, label dan `ko_deps` Kleaf, serta daftar modul
staging/load Single Boot. Menghapus entri `modules.load` saja tidak
menghapus impor biner. Jika tiga modul opsional berhasil dipisah, 11 dari
15 nama hook yang hilang tidak lagi diperlukan oleh profil minimum.
Empat nama di bawah masih perlu keputusan di sisi scheduler. Validasi
hasil dengan `modpost`, `Module.symvers`, serta closure modul dari build
yang sama; audit source belum membuktikan hasil itu.

| Hook scheduler yang hilang | Prioritas dan batas |
|---|---|
| `android_rvh_find_new_ilb` | Prioritas sebelum uji perangkat. Callback MTK mengecualikan CPU yang dipause dari pemilihan CPU idle balancer; jalur NOHZ 7.3 tidak punya filter MTK ini. Pertahankan guard pause/affinity lain; cek ulang pause/resume dengan `mtk_core_ctl`. |
| `android_rvh_cpu_util_cfs_boost` | Boleh tunda override untuk kompilasi awal. Fungsi 7.3 yang bernama sama bukan hook pengganti dan batas utilisasinya berbeda. Pertahankan helper OOT yang dipakai core_ctl dan sugov. |
| `android_rvh_replace_next_task_fair` | Tunda penggantian task terpilih; jangan memindah call site lama ke EEVDF begitu saja. Pertahankan `vip_init()` yang juga menyiapkan gear/DPT/idle. DTB/DTBO SP20 tidak menentukan `version` pada `/soc/eas-info`, sehingga VIP picker diperkirakan nonaktif pada profil ini; bukan bukti runtime 7.3. |
| `android_vh_sched_pelt_multiplier` | Tunda notifier: kontrol multiplier 6.18 hilang di 7.3, dan overlay default X6871 mematikan `CONFIG_MTK_GEARLESS_SUPPORT` meskipun registrasi lama tetap dikompilasi. Jangan mengganti notifier dengan hook clock PELT atau menggeneralisasi ke SoC lain. |

Gunakan common 6.18 sebagai referensi, bukan donor satu file/subsistem.
Untuk hook yang diperlukan, bawa deklarasi, ekspor, dan titik panggil
yang ekuivalen setelah meninjau prototipe, locking, serta umur objek.
Ekspor tanpa titik panggil hanya menyelesaikan link. Jangan salin
callback Binder C ke jalur Rust; jangan mengganti `set_user_nice` dengan
`set_user_nice_locked` tanpa audit lock. [M3.3](BRINGUP-LOG.md#task-turbo-m33)
mengadaptasi antrean rwsem dari `wait_list` ke `first_waiter` dan
mempertahankan titik panggil nice sebelum lock runqueue.

---

## 4. Rencana Single Boot 7.3 dan Gerbang Verifikasi

Lihat [rencana eksekusi M0–M8](../../7.3/PLAN.md) untuk urutan kerja, bukti
kelulusan tiap tahap, dan pengujian setelah boot pertama.

1. **Fase 0 — Profil, manifest, dan tooling:**
   - Ikuti [keputusan cabang](../../7.3/PLAN.md#keputusan-repositori-dan-cabang).
     Hanya kedua repo modul memakai cabang eksperimen. Di `main` manifest,
     tempatkan XML, skrip, patch MGK, packer dan verifier 7.3 di
     [`experiment/7.3/`](../../../profiles/7.3/README.md). Pisahkan pin
     common/Kleaf, label, staging, `OUT_DIR`, `--work-dir` dan receipt
     dari 6.18. Saat ini `build.sh` menghasilkan `64_k67.3`, verifier
     `64_k63`, dan mode `gki` belum mendukung 7.3. Pilih label dari target
     Kleaf yang nyata, bukan menebak berdasarkan nomor versi.
   - Packer saat ini sengaja mengikat pin, patch, release, dan cache ke
     6.18 LTS. Tambahkan jalur 7.3 terpisah tanpa melonggarkan guard 6.18.
     Perbaiki verifier agar memilih sumber daftar modul sebelum membuka
     file: path root `common/modules.bzl` tidak ada pada 7.3 dan daftar
     produksi berada di `common/bazel/modules_private.bzl`.
   - Regenerasi daftar GKI produksi dari daftar common + arm64, jangan
     mengambil semua literal `.ko` atau memasukkan daftar KUnit. Staging
     Single Boot harus memakai salinan GKI bertanda tangan untuk
     `cfg80211`, `mac80211`, `zram`, `zsmalloc`, dan `incrementalfs`;
     hindari duplikat dari daftar OOT.
   - Kedua skrip repack legacy di luar target 7.3. Keduanya menebak label
     dan staging ala 6.x; repack DLKM juga membuka `modules.bzl` lama
     sebelum fallback, bahkan dengan `--staging` eksplisit. Jangan
     perlakukan 5-image sebagai fallback yang siap dijalankan.
2. **Fase 1 — Adaptasi API dan target minimum:**
   - Kerjakan pengganti `strncpy`, alarm timer, ASoC dan syscore sesuai §2.
     Pisahkan modul opsional menurut §3 serta cek dua static key dan
     hasil kompilasi pengunci runqueue. Jangan membuat stub atau memaksa
     modul lama dimuat.
   - Audit `mediatek_drm_v1`, WLAN, UFS, dan RM69220. Untuk panel,
     `devm_drm_panel_alloc()` mengalokasikan container, sehingga lakukan
     satu alokasi, tangani `ERR_PTR`, dan tinjau cleanup. Untuk VB2, cek
     mutex tiap queue sebelum menghapus `.wait_prepare/.wait_finish`.
   - Ukur ulang data vendor per task terhadap batas 512 byte dan ganti
     guard `mtk_check_task_vendor_size()` yang merujuk Kconfig lama.
     Validasi hook di jalur aktif, bukan dari nama atau ekspor saja.
3. **Fase 2 — Rebase dan build eksperimen:**
   - Rebase patch `initramfs-last` di `init/initramfs.c` tanpa mengubah
     urutan vendor initramfs atau konteks `scoped_with_init_fs()`. Rebase
     loader di `kernel/module/main.c` sambil menjaga lifetime dan
     cleanup `args`. Patch kompatibilitas SELinux dapat diterapkan secara
     tekstual; itu belum membuktikan perilakunya di perangkat.
   - [GKI arm64 di snapshot aktif](https://android.googlesource.com/kernel/common/+/f737500ce56abe03552e81a470e40e78f905e98f/BUILD.bazel#230)
     memakai `trim_nonlisted_kmi = False` dan
     `kmi_symbol_list_strict_mode = True`. Ekspor yang sudah ada tidak
     dipangkas hanya karena belum masuk daftar; ini tidak membuat ekspor
     baru atau membuktikan modul dapat dimuat.
   - Gunakan mode eksperimen M4 secara eksplisit untuk build dan
     kemas artefak tanpa menunggu `abi.stg`, catat cek ABI resmi sebagai
     **NOT RUN**, dan laporkan impor di luar daftar simbol arm64. Tetap
     gagalkan pada unresolved symbol wajib, CRC yang berbeda dalam set
     build yang sama, vermagic salah, kegagalan signing, atau closure
     dan urutan muat yang tidak valid. Jangan membuat `abi.stg` kosong
     atau melaporkan **8/8 PASS** dari pengemasan M4.
4. **Fase 3 — Gerbang sebelum flash/rilis:**
   - Pertahankan audit `check-private-structs.py`,
     `scan-cfi-tracepoints.py`, audit semantik inline/macro dan verifikasi
     [ABI lokal X6871](../../7.3/PLAN.md#abi-lokal-x6871) **8/8** hingga M5.6 sebelum
     M6 eksperimental. Rilis tetap memerlukan **8/8 resmi**. Aturan
     6.18 tetap berlaku tanpa perubahan.
   - Ukur `Image`, `Image.lz4`, dan `boot.img` aktual terhadap batas
     perangkat (partisi boot **64 MiB**); angka 6.18 di atas hanya
     pembanding. Setelah gerbang lulus, uji jalur buffer kamera/display,
     boot, pause/resume CPU dan NOHZ, serta muat `incrementalfs.ko`
     bertanda tangan sebelum userspace membutuhkannya dan uji instalasi
     inkremental. Jika Binder/VIP/hiber diaktifkan kembali, ulangi uji
     kompatibilitas userspace stock untuk fitur terkait.
