# Analisis Porting X6871 dari `6.18-lts` ke `common-android18-7.3`

Diperbarui pada 2026-12-12 (UTC).

`android18-7.3` kini Linux `7.3.1` dengan
`KMI_GENERATION=0`. Target GKI arm64 memakai daftar simbol, sementara
`gki/aarch64/abi.stg` belum tersedia. **Belum ada build, verifikasi ABI
biner, atau uji boot X6871 pada 7.3.**

## Pembaruan Audit Upstream 12 Desember 2026

Perbandingan [`206ffb5e684e` → `669ab545af40`](https://android.googlesource.com/kernel/common/+log/206ffb5e684ea4d0a4f3a2a2cff58ee5b356758d..669ab545af40964b9f59a0f40ecb72cff13b26f1)
mencakup **187 commit baru**. KMI tetap 0, daftar simbol GKI arm64 tidak
berubah, dan `gki/aarch64/abi.stg` masih belum tersedia. Cabang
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
| Patch `common` & Kleaf X6871 (`4` patch) | `2` apply bersih (`selinux-firmware-load-compat`, `kleaf-localversion-suffix`); `2` patch single-boot hanya konflik konteks ringan (`init/initramfs.c` & `kernel/module/main.c`) |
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
| **Konstanta toolchain** | `common/build.config.constants` (`CLANG=r596125`, `RUSTC=1.91.1.p4`) | `build.config.constants` dihapus, diganti `common/bazel/constants.scl` (`CLANG=r596125`, `RUSTC=1.98.1.p1`, `KMI_GENERATION=0`) | Verifikasi apakah `bazel_mgk_rules` perlu penyesuaian pembacaan konstanta toolchain. |
| **Modul GKI terproteksi (`bazel/modules_private.bzl`)** | `88` GKI (`cfg80211`/`mac80211` di luar GKI; `zram`/`zsmalloc` di `_COMMON_UNPROTECTED_MODULES_LIST`) | `88` GKI pada snapshot awal *(naik menjadi `89` di `206ffb5e684e` setelah `fs/incfs/incrementalfs.ko` masuk)*: **`cfg80211.ko` & `mac80211.ko` masuk ke GKI terproteksi**, dan **`zram.ko` & `zsmalloc.ko` dihapus dari daftar unprotected** (kini terproteksi juga). Dihapus: `gzvm.ko`, `rust_binder.ko`, `dwc_pcie_pmu.ko`, `pwrseq-core.ko`. Ditambah: `wonder.ko`, `tcp_bbr.ko`. | **Perubahan daftar modul:** keluarkan `cfg80211.ko`/`mac80211.ko` dari `vendor_dlkm` dan `zram.ko`/`zsmalloc.ko` dari `odm_dlkm`; pakai salinan bertanda tangan GKI `system_dlkm`. Regenerasi `gki_modules_7.3.bzl` lewat `scripts/gen-6.18-gki-modules.py`. |
| **Kconfig GKI (`gki_defconfig`)** | `CONFIG_MODULE_SIG_SHA1=y`, `CONFIG_CFI_CLANG=y` | `CONFIG_MODULE_SIG_SHA256=y`, `CONFIG_CFI=y` (ganti nama dari `CONFIG_CFI_CLANG`) | Single-boot aman (`build-single-boot.sh` menyalin `.config` Kleaf). Perbarui `CONFIG_CFI_CLANG` pada `vendor/mediatek/kernel_modules/sched_cus/BUILD.bazel` (`4` entri) dan config terkait. |
| **3 Patch `common` X6871** | `selinux-firmware-load-compat`, `single-boot-initramfs-last`, `single-boot-modload` | - `common-6.18-selinux-firmware-load-compat.patch`: **apply bersih** (`security/selinux/hooks.c`, offset `+237`).<br>- `common-6.18-single-boot-initramfs-last.patch`: konflik ringan di `init/initramfs.c` (`do_populate_rootfs()` kini memanggil `unpack_initramfs(cookie)` di dalam `scoped_with_init_fs()`).<br>- `common-6.18-single-boot-modload.patch`: 4/5 file apply bersih; hanya 1 hunk di `kernel/module/main.c` (`mod->args = strndup_user(...)` menjadi variabel lokal `args = strndup_user(...)`). | Rebase kedua patch single-boot ke `7.3` hanya memerlukan perubahan konteks ~5–10 baris. |

---

## 2. Delta Permanen API Upstream Linux (`6.19 → 7.3`) pada Modul OOT

Hasil pemindaian `438` modul OOT `6.18` (`2.653` simbol `vmlinux` unik) dan
perbandingan struct inti terhadap `android18-7.3`:

| # | Perubahan API `6.19 → 7.3` | Pengganti di `7.3` | Modul X6871 Terdampak | Estimasi Usaha |
|---|---|---|---|---|
| 1 | **`strncpy()` dihapus** dari `lib/string.c` | `strscpy()` / `strscpy_pad()` / `memcpy()` | **~44 modul** (`aee_aed`, `apusys`, `bt_drv_6895`, `blocktag`, dll.) | **Mekanis** (codemod + cek buffer non-NUL) |
| 2 | **`alarm_start()` / `alarm_start_relative()` dihapus** dan callback `alarm_init()` berubah ke `void (*)(struct alarm *, ktime_t)` | `alarm_start_timer(alarm, expires, false/true)` + ubah return handler `ALARMTIMER_NORESTART` → `void` | **8 modul** (`mt6375-battery`, `mt6375-auxadc`, `mtk_battery_manager`, `tc_charger_framework`, `tc_ambient_temp_det`, `tc_pep50`, `tcpc_class`, `conninfra`) | **Mekanis / Rendah** |
| 3 | **`vb2_ops_wait_prepare` & `vb2_ops_wait_finish` dihapus** | Hapus `.wait_prepare`/`.wait_finish` (kunci ditangani otomatis lewat `q->lock`) | **7 modul media** (`mtk-cam-isp`, `mtk-mml`, `mtk-vcodec-dec/enc`, `mtk_aie_71`, dll.) | **Mekanis / Rendah** |
| 4 | **`register_syscore_ops()` dihapus** | `register_syscore(struct syscore *)` / `unregister_syscore()` | **4 modul** (`ccci_md_all`, `mtk-lpm-legacy`, `mtk-lpm-dbg-common-v1-legacy`, `mtk-spmi-pmic-adc`) | **Rendah** |
| 5 | **`drm_panel_init()` dihapus** | `devm_drm_panel_alloc()` | **1 modul** (`panel-rm69220-vdo-x6871`) | **Rendah** |
| 6 | **DRM Atomic / VBlank / Bridge:** `drm_wait_one_vblank()`, `drm_atomic_state_{alloc,init,clear,default_release}`, `__drm_atomic_state_free`, dan non-atomic `drm_bridge_funcs` (`enable`/`disable`/`pre_enable`/`post_disable`) | `drm_crtc_wait_one_vblank()`, jalur `config->funcs->atomic_state_*` baru, serta migrasi callback bridge ke `atomic_*` bila dipakai | **1 modul kritis** (`mediatek_drm_v1.ko` — display/CWB/Iris) | **Sedang–Tinggi** (fokus manual utama) |
| 7 | **ASoC `snd_soc_component_driver`:** `.pcm_construct`/`.pcm_destruct` diganti nama | `.pcm_new` / `.pcm_free` *(makro `_Generic` `snd_soc_register_component()` tetap tersedia di `include/sound/soc.h`)* | Audio MTK (`mtk-soc-pcm-*`, `snd-soc-mt6895-afe`, `snd-soc-mtk-scp-ultra`, dll.) | **Mekanis / Rendah** |
| 8 | **UFS `ufs_hba_variant_ops`:** `int max_num_rtt` diganti callback | `int (*get_hba_nortt)(struct ufs_hba *hba)` | `ufs-mediatek-mod.ko` | **Sangat Rendah** |
| 9 | **Header privat `ack_headers.bzl` (`2/110`):** `drivers/devfreq/governor.h` & `kernel/sched/ext.h` | Ganti `#include <linux/devfreq-governor.h>` (`apu_top`, `mali_kbase`) lalu hapus dari `ack_headers.bzl`; perbarui ke `kernel/sched/ext/ext.h` | `apu_top`, `mali_kbase`, `scheduler` | **Sangat Rendah** (`scripts/audit-6.18-ack-headers.py`) |
| 10 | **Lain-lain kecil:** `__request_percpu_irq` → `request_percpu_irq_affinity`, `bitmap_print_to_pagebuf` → `sysfs_emit("%*pb")`, `free_reserved_page`, `page_pinner` (`CONFIG_PAGE_PINNER`) | Sesuaikan 1–2 call site per modul | `ffa_v11`, `gz_irq_mod`, `arm_dsu_pmu`, `ccci_util_lib`, `ccci_dpmaif`, `gz_*`, `monitor_hang` | **Rendah** |
| 11 | **Mali MM (`mali_kbase_mt6895_a16w`):** `SetPageMovableOps` / `PG_movable_ops` | Page migration sudah dinonaktifkan di `1a6f030`, sehingga `mali_kbase` terhindar dari churn `movable_ops` | `mali_kbase_mt6895_a16w.ko` | **Rendah** (pertahankan nonaktif) |
| 12 | **WLAN (`wlan_drv_gen4m_6895`) vs GKI `cfg80211.ko` `7.3`** | `cfg80211`/`mac80211` kini GKI terproteksi; audit `struct cfg80211_ops` & `wiphy` `6.19 → 7.3` saat compile | `wlan_drv_gen4m_6895.ko` | **Sedang** |

Struct inti yang terverifikasi **tetap kompatibel** pada snapshot ini:
`drm_panel_funcs`, `devfreq_dev_profile`, `i2c_driver`, `mmc_host_ops`,
`dma_buf_ops`, `thermal_zone_device_ops`, `iommu_ops`, `platform_driver`,
`power_supply_desc`, `struct vb2_dc_buf`, serta field EEVDF
`cfs_rq.h_nr_queued`/`h_nr_runnable`.

---

## 3. Gap KMI dan Vendor Hook

Periksa ulang ekspor berikut saat memilih snapshot bringup. Sebagian
perubahan upstream masih masuk selama fase KMI 0.

1. **Daftar ABI (`gki/aarch64/abi.stg`) & ekspor internal scheduler:**
   `abi.stg` belum ada; lima simbol internal scheduler (`__sched_proxy_exec`,
   `__scx_switched_all`, `__task_rq_lock`, `task_rq_lock`,
   `raw_spin_rq_unlock`) masih punya padanan internal di `kernel/sched/`,
   beberapa berupa macro atau fungsi inline. Audit ulang call site OOT dan
   ekspor yang tersedia sebelum menentukan adaptasinya.
2. Audit awal mencatat **17 dari 79 vendor hook OOT** tanpa ekspor.
   Pada set impor 6.18.67 yang dipakai untuk audit 11–12 Desember,
   **15 dari 77 nama unik** masih tanpa ekspor di `669ab545af40`.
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

---

## 4. Rencana Bertahap Saat KMI Freeze 2027

1. **Fase 0 — Workspace, Manifest & Kleaf:**
   - Cabangkan `x6871-android18-7.3` dari `x6871-android17-6.18` (jaga `6.18`
     tetap utuh).
   - Buat `local_manifest-7.3.xml`, perbarui patch `bazel_mgk_rules` untuk
     `main-kernel-2027` & `bazel/constants.scl`. Audit header dan regenerasi
     daftar modul dengan input dan output eksplisit di workspace 7.3;
     skrip audit dan generator saat ini memakai path 6.18 secara default.
   - Selaraskan label target Kleaf dan jalur artefak 7.3 di `build.sh`,
     `tools/build-single-boot.sh`, dan `tools/verify-kmi-abi.py`.
     Saat ini `build.sh` dan verifier menghasilkan label berbeda untuk
     `KVER=7.3`, mode `gki` hanya menerima 6.18, dan packer masih mencari
     staging 6.18. Verifier juga memerlukan `gki/aarch64/abi.stg`;
     tunggu artefak ABI resmi yang sesuai dengan snapshot target.
   - Hapus `cfg80211.ko`, `mac80211.ko`, `zram.ko`, dan `zsmalloc.ko` dari
     daftar modul OOT `vendor_dlkm`/`odm_dlkm` (pakai `system_dlkm` GKI).
2. **Fase 1 — Codemod Mekanis `6.19 → 7.3`:**
   - `strncpy` → `strscpy`/`strscpy_pad`, `alarm_start*` → `alarm_start_timer`
     + callback `void`, hapus `.wait_prepare`/`.wait_finish` `vb2_ops`,
     `.pcm_construct`/`.pcm_destruct` → `.pcm_new`/`.pcm_free`,
     `register_syscore_ops` → `register_syscore`, `drm_panel_init` →
     `devm_drm_panel_alloc`, `CONFIG_CFI_CLANG` → `CONFIG_CFI`.
3. **Fase 2 — Adaptasi Manual Terfokus:**
   - `mediatek_drm_v1` (DRM atomic/vblank/bridge), `wlan_drv_gen4m_6895`
     (`cfg80211` `7.3`), `ufs-mediatek-mod` (`get_hba_nortt`), dan evaluasi
     akhir vendor hook `scheduler`/`task_turbo`/`hiber`/`vip_engine` terhadap
     snapshot KMI freeze `7.3`.
   - Cocokkan alokasi data vendor per task dengan kebutuhan modul MTK,
     perbarui guard `mtk_check_task_vendor_size()` di `sched_main.c` agar
     tidak bergantung pada `CONFIG_GKI_DYNAMIC_TASK_STRUCT_SIZE` /
     `CONFIG_GKI_TASK_STRUCT_VENDOR_SIZE_MAX` yang sudah tidak ada, dan
     periksa bahwa hook yang diperlukan benar-benar dipanggil pada jalur
     Binder serta scheduler yang aktif.
4. **Fase 3 — Gerbang Audit Statis & Bringup:**
   - Wajib lulus sebelum flash: `tools/check-private-structs.py`,
     `tools/scan-cfi-tracepoints.py`, audit perubahan semantik `static inline`/
     macro `6.18 → 7.3`, dan verifikasi ABI biner strict (**8/8 PASS**)
     setelah tooling Fase 0 disesuaikan dan artefak ABI tersedia. Opsi
     `--kver 7.3` belum menjadi alur yang dapat dijalankan saat ini.
   - Rebase 2 patch single-boot (`initramfs_last` dan loader `single_boot.c`)
     untuk menguji **Single `boot.img` `7.3`**; gunakan pipeline 5-image
     legacy sebagai fallback isolasi bila diperlukan pada bringup awal.
   - Uji urutan muat `incrementalfs.ko` bertanda tangan dan instalasi
     inkremental pada profil yang dipakai saat bringup.
