# Rancangan Final Pemisahan Arsitektur Multi-Device Transsion (`6.18`)

Diperbarui: 2026-12-10 (UTC)

> **Status dokumen:** **Fase 0–2 selesai dan diverifikasi pada X6871**
> (`alps-kernel_device_modules` `238e440`..`5b6806c`,
> `alps-vendor_mediatek_kernel_modules` `07ca4b9`, single-boot `X6871`
> `a05b1165ea7a58da78672802b110fb92` lulus **8/8 `verify-kmi-abi.py --strict-vermagic`**,
> **3/3 `check-private-structs.py`**, dan **0 mismatch KCFI**; **belum diuji
> boot di perangkat**). **Fase 3 (`Infinix X6886` / `MT6789`) belum dimulai:**
> belum ada uji compile `mt6789` di `6.18` dan belum ada uji perangkat
> `X6886`. Status uji aktif X6871 dirawat terpusat di [`STATUS.md`](STATUS.md).

---

## 1. Tujuan & Prinsip Desain

Memisahkan kode dan konfigurasi aktif `6.18` agar perangkat Transsion
(Infinix / TECNO / itel) lain yang memakai base kernel stock `6.12` dapat
diport ke `6.18` (dan siap bermigrasi ke `android18-7.3`, lihat
[`PORTING-ANALYSIS.md`](../7.3/PORTING-ANALYSIS.md)) dengan prinsip:

1. **Satu branch aktif (`android17-6.18`), bukan banyak repo/branch per device:**
   seluruh perbaikan API `6.18`, Kleaf/Bazel, Single `boot.img`, dan subsistem
   Transsion langsung terbagi ke semua perangkat tanpa *rebase* berantai.
2. **Pemisahan 4 lapis (bukan 3):** pisahkan **MTK Base**, **MTK SoC / Family**,
   **Transsion Common**, dan **Device / Board**. Memisahkan lapisan SoC dari
   Device memungkinkan beberapa model berbeda dengan SoC yang sama berbagi
   ~40 modul SoC.
3. **Zero regresi pada X6871:** default `DEVICE=x6871` harus tetap membangun
   set modul runtime dan `vmlinux.symvers` yang identik di setiap tahap
   refactor.
4. **Dekopling berbasis Kconfig fitur & DT, bukan `#ifdef CONFIG_MACH_*`:**
   setiap ekstensi Transsion/board di file shared MTK wajib ter-guard
   `IS_ENABLED(CONFIG_...)` (default `=n`) agar tidak memengaruhi perangkat
   lain.

---

## 2. Bukti Empiris: Pembanding `X6871` (`MT6895`) vs `X6886` (`MT6789`)

Sebagai validasi nyata lintas kelas SoC, tree `6.18` X6871 dibandingkan
langsung dengan dump firmware stock **Infinix X6886**
(`https://gitlab.com/rama-firmware-dumps/Infinix/Infinix-X6886`, build
`X6886-16.3.0.165SP05(OP006PF001AZ)`):

| Parameter | Infinix X6871 (`MT6895`) | Infinix X6886 (`MT6789`) |
|---|---|---|
| **Kelas SoC** | Dimensity 8200 (5G) | Helio G-series (4G) |
| **OS & Kernel Stock** | XOS `16.3.0`, Android 16, `6.12` KMI 6 (`4k`) | XOS `16.3.0.165SP05`, Android 16, `6.12.58-android16-6` (`4k`) |
| **GPU Mali** | `r54p1-11eac0` (`mali_avalon/a16w`, **CSF**) | `r54p1-12eac0` (`mali_avalon/a16w_jm`, **Job Manager**) |
| **Connectivity** | `conninfra` + `wlan_drv_gen4m_6895` + `bt_drv_6895` (**Connac2x**) | `wmt_drv` + `wlan_drv_gen4m_6789` + `bt_drv_connac1x` + `gps_drv_stp` (**Connac1x**) |
| **Kamera ISP** | `camsys` + `imgsys_71` + `imgsensor` (**ISP 7.1**) | `camera_isp` + `camera_dip_isp6s` + `imgsensor_isp6s` (**ISP 6s**) |
| **USB & PMIC** | `mtu3` (USB3), `mt6375` + `mt6368` | `musb_hdrc` (USB2), `mt6358`/`mt6366`/`mt6397` + `mt6375` |
| **Partisi `boot` / `vendor_boot`** | `64 MiB` / `64 MiB` | `64 MiB` / `64 MiB` (arsitektur Single `boot.img` muat secara ukuran) |

### 2.1 Komposisi 4 Lapis pada X6871 Saat Ini (`413` Target OOT)

| Lapisan | Jumlah Target X6871 | Proporsi | Isi Utama |
|---|---:|---:|---|
| **1. MTK Base Generic** | `320` | `77,5%` | Core platform MTK (`sched`, `iommu`, `cmdq`, `drm mediatek_v2`, `ufs`/`mmc`, `scp`, `aee`, `ccci`, `thermal`, `power/supply`, `sensor/2.0`, `met`) |
| **2. MTK SoC (`mt6895` / `isp71`)** | `40` | `9,7%` | `clk-mt6895*`, `pinctrl-mt6895`, `mtk-scpsys-mt6895`, `mtk_gpufreq_mt6895`, `snd-soc-mt6895-afe`, `mt6895-mt6368`, `mali_kbase_mt6895_a16w`, `wlan_drv_gen4m_6895`, `mtk-cam-plat-mt6895`, `imgsys_71` |
| **3. Transsion Common** | `38` | `9,2%` | Stack `tc_*` (`30` modul), `tran_fp`, `adaptive-ts`, `tran-led-core`, `tran_extcon_usb`, `perf_common_v`, `tkv`, `tnek`, `tran_ldo`, `tran_audio_control` + ekstensi `sensorhub`/`flashlight-core` |
| **4. Device / Board (`X6871`)** | `15` | `3,6%` | `panel-rm69220-vdo-x6871`, `gt9916_common`, `leds-aw22xxx`, `snd-soc-fs1599`, `splitswitch-gpio`, `tc_hl7139a`, `tc_tfcp_ta`, `pca_tfcp_ta`, `ocp81375_v4l2`, `sgm37864_v4l2`, `aw8601af`, `tran_richtap_haptic_hv`, `nfc_i2c`, `rt5133-regulator`, `elliptic-ultrasound` |

### 2.2 Validasi Paritas Simbol `Transsion Common` (`X6886` vs Build `6.18` `X6871`)

Sebanyak **37 modul Transsion** muncul dengan nama persis sama di `X6871` dan
`X6886`. Perbandingan simbol ekspor (`readelf -sW`) memastikan lapisan
`Transsion Common` sangat stabil lintas SoC:

| Modul Transsion | Ekspor `X6886` (stock `6.12`) | Ekspor `X6871` (build `6.18`) | Simbol Cocok | Delta Utama |
|---|---:|---:|---:|---|
| `tc_common_class.ko` | `8` | `8` | **`8/8` (100%)** | Identik |
| `tc_charger_class.ko` | `132` | `132` | **`132/132` (100%)** | Identik |
| `tc_adapter_class.ko` | `22` | `22` | **`22/22` (100%)** | Identik |
| `tc_algorithm_class.ko` | `17` | `17` | **`17/17` (100%)** | Identik |
| `tkv.ko` / `tnek.ko` | `6` / `14` | `6` / `14` | **`100%`** | Identik |
| `tc_gauge.ko` | `32` | `30` | **`30/30`** | `+1` helper `gauge_get_battery_id` di X6886 |
| `tc_charger_framework.ko` | `81` | `78` | **`74/78`** | Fitur opsional `charger_cloud_engine` / `bat_self_repair` |
| `tc_pep50.ko` | `88` | `74` | **`74/74`** | Cabang opsional QC3/wireless di X6886 |
| `hf_manager.ko` | `22` | `17` | **`17/17`** | `+5` helper g-sensor opsional |
| `elliptic-ultrasound.ko` | `71` | `30` | **`30/30`** | `+41` simbol kalibrasi v2/branch |
| `tran_audio_control.ko` | `38` | `21` | **`21/21`** | Hook PA tambahan (`aw87390`, `fs1894`, `oca72xxx`) |
| `sensorhub.ko` | `143` | `81` | **`73/81`** | Sama-sama memakai konsep `als_cwb_info`/`als_set_brightness`/`cwb_ctrl` |
| `tran_fp.ko` | `131` | `32` | **`23/32`** | X6886 membundel sensor `anc_*` di dalam `tran_fp` |

### 2.3 Cakupan Modul `X6886` (`513` `.ko` Unik) di Tree `6.18` Saat Ini

| Kategori | Jumlah `.ko` | Keterangan |
|---|---:|---|
| Sama persis dengan runtime `6.18` X6871 | `293` (`57,1%`) | MTK Base + `37` modul Transsion Common (termasuk `tc_hl7139a` & `tc_tfcp_ta`) |
| Sudah ada di tree `6.18` (`GKI` + `MT6789` di `kdm`/`vendor`) | `~136` (`26,5%`) | `82` `system_dlkm` GKI + seluruh paket `mt6789` (`clk-mt6789*`, `pinctrl-mt6789`, `mtk-scpsys-mt6789`, `mali_kbase_mt6789_a16w_jm`, `wlan_drv_gen4m_6789`, `wmt_drv`, `bt_drv_connac1x`, `isp6s`, `mtk-vcu`, `musb_*`, `mt6358`/`mt6366`); perlu verifikasi compile `6.18` |
| Tidak perlu diport | `~47` (`9,2%`) | `21` panel SKU MT6789 lain (non-X6886) + `~26` fork storage/telemetri proprietary Transsion (`tran-ufshcd-*`, `transsion_tranlog`, `tc_trancare`, `trans_sched`, `fpsgo`, `mkp`) |
| **Perlu port khusus papan `X6886` (aktif di DTBO)** | **`~13`** (`2,5%`) | `2` panel (`nt37706a_*_x6886`, `vtdr6126a_*_x6886`) + `tran_drm_panel_i2c`, `2` touch (`focaltech_ft3683g`, `chipsemi_chsc5xxx_old`), `1` PA (`snd-soc-aw87xxx` + `tran_audio_typec`), `4` charger/TCPC (`tc_sc8548_charger`, `tc_sc8950`, `tc_sgm41516d`, `tcpc_upm7610`), `tran_flashlight`, `dw9784ois`, `tms_device_modules`, `sd_tray` |

---

## 3. Keputusan Arsitektur Final

### 3.1 Mengapa Satu Branch + 4 Lapis Modular (Bukan Pecah Repo / Branch)

| Pola | Penilaian untuk Kleaf / Bazel | Keputusan |
|---|---|---|
| **Pecah 3–4 Repo Git terpisah** | Gagal pragmatis: `21` file shared MTK disisipi hook Transsion/board; `define_mgk_ddk_ko`, `ko_deps`, dan `Kconfig.ext` mengasumsikan satu tree `kernel_device_modules-6.18`. | **Ditolak** |
| **Branch bertingkat** (`mtk-base` → `transsion` → `device/*`) | Setiap fix MTK/Transsion atau migrasi `6.18.xx`/`7.3` memicu *rebase* berantai dan konflik berulang pada `mgk_64.bzl`, `mediatek_drm_v1`, dan `eeprom_driver.c`. | **Ditolak** |
| **Monorepo 1 Branch Aktif (`6.18`) + 4 Lapis Modular** | `0` rebase antar-device, alami di Kleaf (`DEFCONFIG_OVERLAYS` + `--repo_env=TARGET_DEVICE`), dan mudah naik ke `android18-7.3` sekaligus untuk semua device. | **Dipilih (Final)** |

### 3.2 Diagram Arsitektur 4 Lapis

```mermaid
flowchart TD
    L1["Lapisan 1: MTK Base 6.18<br/>(mtk_6.18_oot.config + ~250-300 core MTK + Kleaf/Single-Boot)"]
    L2A["Lapisan 2a: Family MT6895<br/>(entry_level_legacy + connac2x + isp71 + mali_a16w + mtu3)"]
    L2B["Lapisan 2b: Family MT6789<br/>(mt6789_overlay + connac1x + isp6s + mali_a16w_jm + musb)"]
    L3["Lapisan 3: Transsion Common<br/>(Kconfig.transsion + transsion_common.config + ~37 modul tc_*/tran_*)"]
    L4A["Lapisan 4a: Device X6871<br/>(devices/x6871.config + ~15 driver + devices/x6871/)"]
    L4B["Lapisan 4b: Device X6886<br/>(devices/x6886.config + ~13 driver + devices/x6886/)"]

    L1 --> L2A
    L1 --> L2B
    L2A --> L3
    L2B --> L3
    L3 --> L4A
    L3 --> L4B
```

---

## 4. Rancangan Final Struktur File & Kontrak Antar-Lapis

### 4.1 `alps-kernel_device_modules` (branch aktif `x6871-android17-6.18` / `android17-6.18`)

#### a) Pemisahan Kconfig & Fragment (`kernel/configs/`)

```text
kernel/configs/
  mtk_6.18_oot.config          # Nonaktifkan in-tree MTK yang bentrok OOT di 6.18
                               # (CONFIG_COMMON_CLK_MT*, CONFIG_PINCTRL_MT*, CONFIG_MTK_DVFSRC)
  Kconfig.transsion            # Deklarasi opsi generik Transsion (dibaca dari Kconfig.ext)
  transsion_common.config      # Fragment umum Transsion (TC_CLASS_SUPPORT, TC_CHARGER, dll.)
  devices/
    Kconfig.x6871              # Opsi board/ABI khusus X6871 (dibaca dari Kconfig.ext)
    x6871.config               # Override board X6871 (FS1599, ET7480, GOODIX_BRL_SPI, PXLW_IRIS, non-SMMUv3)
    Kconfig.x6886              # (Fase 3) Opsi board khusus X6886
    x6886.config               # (Fase 3) Override board X6886
```

Urutan penerapan `DEFCONFIG_OVERLAYS` untuk X6871:
```text
entry_level_legacy.config mtk_6.18_oot.config transsion_common.config devices/x6871.config
```

#### b) Modularisasi Allowlist Bazel/Kleaf (`kernel/kleaf/` & `BUILD.bazel`)

```text
kernel/kleaf/
  gki_modules_6.18.bzl         # Daftar GKI 6.18 bersama (semua device)
  ack_headers.bzl              # Header privat GKI minimal (tetap diaudit check-private-structs.py)
  transsion_common_modules.bzl # 37-38 target OOT Transsion Common
  devices/
    x6871_modules.bzl          # Allowlist final X6871 (me-merge transsion_common + MT6895 + board X6871)
    x6886_modules.bzl          # (Fase 3) Allowlist final X6886 (transsion_common + MT6789 + board X6886)
    registry.bzl               # Peta statis DEVICE_MODULES = {"x6871": X6871_MODULES, ...}
```

Aturan Starlark wajib (karena `load()` tidak boleh dinamis):
- `kernel/kleaf/devices/registry.bzl` melakukan `load()` statis seluruh file di `devices/*_modules.bzl` ke satu dictionary `DEVICE_MODULES`.
- `kernel/kleaf/mgk_64.bzl` membaca `TARGET_DEVICE` (default `"x6871"`) dari `@mgk_info//:dict.bzl`, lalu memfilter daftar modul menggunakan `DEVICE_MODULES[TARGET_DEVICE]` (menggantikan `_filter_x6871_modules()`).
- `BUILD.bazel` mengganti nama `x6871_fragments_{user,eng,userdebug}` → `device_fragments_{user,eng,userdebug}` (disinkronkan dengan `patches/bazel_mgk_rules-6.18.patch`).

#### c) Titik Coupling Shared MTK yang Wajib Di-guard Kconfig

| Lokasi File Shared | Coupling Saat Ini | Guard Kconfig Target (default `=n`) |
|---|---|---|
| `drivers/gpu/mediatek/gpufreq/v2/include/gpufreq_v2.h` | Layout `gpufreq_shared_status` X6871 | `CONFIG_MTK_GPUFREQ_TRAN_X6871_ABI` |
| `drivers/media/platform/mtk-vcodec/mtk_vcodec_drv.h` | ABI `VENC_H264=1` / 6-field QP | `CONFIG_MTK_VCODEC_TRAN_6FIELD_QP` |
| `drivers/power/supply/mtk_battery.c/.h`, `mtk_battery_daemon.c` | Layout `fuelgauged` ABI X6871 | `CONFIG_MTK_BATTERY_TRAN_GAUGE_ABI` |
| `drivers/misc/mediatek/sched/eas/sched_main.c` & `common.h` | Ekspor `g_trans_sched_interface` | `CONFIG_TRAN_SCHED_INTERFACE` (masuk `transsion_common`) |
| `sound/soc/mediatek/mt6895/mt6895-misc-control.c` | Mixer Elliptic & `RCV Select` | `CONFIG_TRAN_ELLIPTIC_ULTRASOUND_PROXIMITY` (sudah ada) + `CONFIG_SND_SOC_MT6895_TRAN_RCV` |
| `sound/soc/transsion/tran_audio_control/` | Hanya backend FS1599 | Kconfig per-PA (`CONFIG_SND_SOC_FS1599`, `CONFIG_SND_SOC_AW87XXX`, dst.) |
| `drivers/gpu/drm/mediatek/mediatek_v2/v1/*`, `sensorhub/transceiver.c`, `flashlight-core.c` | Sudah ter-guard (`PXLW_IRIS`, `TRAN_HBM_*`, `TRAN_SENSORHUB_*`, `TRAN_FLASHLIGHT_TELE_*`) | Audit ulang agar seluruh jalur mati bersih saat opsi `=n` |

### 4.2 `alps-vendor_mediatek_kernel_modules`

Repo vendor sudah **99% generik MTK**. Penyesuaian minimal yang diperlukan:
- Guard pemanggilan `x6871_cam_cal` pada `mtkcam/cam_cal/src_v4l2/common/v2/eeprom_driver.c` dan `cam_cal_list.c` menggunakan `IS_ENABLED(CONFIG_TRAN_CAM_CAL_X6871)` (atau dispatch berbasis `compatible`/ID sensor).
- Penambahan perangkat baru cukup menambah sensor kamera di `mtkcam/imgsensor/src-v4l2/common/` (atau `isp6s`) dan memastikan target GPU (`a16w` vs `a16w_jm`) serta WLAN (`gen4m`) untuk SoC target bersih di `6.18`.

### 4.3 Repo Manifest (`x6871-kernel-manifest`)

#### a) Struktur Direktori Per-Device

```text
devices/
  x6871/
    device.env                 # Metadata build/repack/single-boot X6871
    recovery-modules.txt       # 221 modul vendor_boot 6.18
    modules.load               # 165 entri first-stage
    modules.load.recovery      # 215 entri recovery
    stage2-modules.txt         # 16 modul Fase 2 pasca-/vendor (single-boot)
    dlkm/
      config/                  # file_contexts & fs_config vendor_dlkm/odm_dlkm
      vendor_dlkm/             # modules.txt, modules.load, etc/
      odm_dlkm/                # modules.txt, modules.load, etc/
  x6886/                       # (Fase 3) Profil X6886
    device.env
    ...
```

#### b) Kontrak `devices/<codename>/device.env`

```bash
DEVICE=x6871
PLATFORM=mt6895
OVERLAYS="entry_level_legacy.config mtk_6.18_oot.config transsion_common.config devices/x6871.config"
BOOT_SIZE_MIB=64
LOCALVERSION_SUFFIX="-rama982"
SINGLE_BOOT_SUPPORTED=1
```

#### c) Generalisasi Skrip & Patch

| Komponen | Kondisi Saat Ini | Target Final |
|---|---|---|
| `build.sh` | Hardcoded `PLATFORM=mt6895`, `OVERLAYS="... X6871.config"` | Muat `devices/${DEVICE:-x6871}/device.env`, teruskan `--repo_env=TARGET_DEVICE=$DEVICE` |
| `tools/build-single-boot.sh` & `tools/single-boot/` | Nama modul `x6871_dlkm_load.ko` & daftar Fase 2 hardcoded di C | Ganti ke nama generik `single_boot_dlkm.ko`; daftar Fase 2 dibangkitkan dari `devices/$DEVICE/stage2-modules.txt` |
| `patches/common-6.18-single-boot-modload.patch` | 101 referensi simbol `x6871_*` | Rename simbol internal ke `single_boot_*` (generik lintas semua device MTK 6.18) |
| `patches/bazel_mgk_rules-6.18.patch` | Hardcoded `:x6871_fragments_*` | Ganti ke `:device_fragments_*` dan teruskan `TARGET_DEVICE` ke `@mgk_info//:dict.bzl` |
| `tools/repack-vendor-boot-latest.sh`, `tools/repack-dlkm-latest.sh`, `tools/verify-kmi-abi.py` | Membaca `tools/recovery-modules-6.18.txt` dan `tools/dlkm/` | Terima `--device <codename>` / `DEVICE=<codename>` (default `x6871`) dan baca dari `devices/$DEVICE/` |

---

## 5. Peta Eksekusi Bertahap (Zero Regresi X6871)

| Fase | Ruang Lingkup | Gerbang Verifikasi Wajib |
|---|---|---|
| **Fase 0 — Dekopling Config & Allowlist** *(SELESAI: `238e440`, `2e343a8`)* | Pecah `X6871.config` → `mtk_6.18_oot.config` + `transsion_common.config` + `devices/x6871.config`; tambah `TARGET_DEVICE` + `devices/registry.bzl` + `device_fragments_*` di `bazel_mgk_rules-6.18.patch`. | **PASS** — Build `DEVICE=x6871` `549` `.ko` (`413` target = `40` Transsion Common + `373` X6871/MT6895); `8/8` `verify-kmi-abi.py --strict-vermagic`; `3/3` `check-private-structs.py`. |
| **Fase 1 — Guard Kconfig Shared MTK & Vendor** *(SELESAI: `9a98db2`..`5b6806c`, vendor `07ca4b9`)* | Bungkus titik coupling ABI/hook X6871 di `gpufreq_v2.h`, `mtk_vcodec_drv.h`, `mtk_battery.c`, `sched/*`, `tran_audio_control/BUILD.bazel`, dan `cam_cal` vendor dengan `IS_ENABLED(CONFIG_...)` (default `=n`, aktif di `transsion_common.config` / `devices/x6871.config`). | **PASS** — `0` warning baru; seluruh simbol aktif terverifikasi di `.config` & `.ko`; `8/8` `verify-kmi-abi.py`; `0` mismatch KCFI (`97` pasang). |
| **Fase 2 — Generalisasi Tooling Manifest** *(SELESAI)* | Pindahkan data X6871 ke `devices/x6871/` (`DEVICE=x6871` default); generalisasi `build.sh`, `build-single-boot.sh`, `stage-single-boot.py`, `repack-*`, `verify-kmi-abi.py`, dan `common-6.18-single-boot-modload.patch` (`single_boot_dlkm` / `CONFIG_SINGLE_BOOT_LOADER`). | **PASS** — Single-boot `X6871` (`a05b1165ea7a58da78672802b110fb92`) `8/8` PASS, `vmlinux.symvers` (`9.857` simbol) & `signing_key.x509` 100% byte-identical, `bash -n` & `py_compile` PASS. |
| **Fase 3a — Bringup SoC `MT6789` (`6.18`)** | Buat `devices/x6886_modules.bzl` tahap awal (MTK Base + `MT6789` + Transsion Common, tanpa 13 peripheral baru) dan adaptasi API `6.18` pada keluarga `a16w_jm`, `connac1x`/`wmt_drv`, `isp6s`, `musb`, `mt6358`, `clk-mt6789*`. | Build `DEVICE=x6886` (subset SoC + Transsion) `0` error; `3/3` `check-private-structs.py`; `0` mismatch KCFI. |
| **Fase 3b — Port Peripheral Papan `X6886`** | Port `~13` driver aktif DTBO `X6886` (`nt37706a`/`vtdr6126a` x6886, `focaltech_ft3683g`, `chsc5xxx`, `aw87xxx`, `tc_sc8548`/`sc8950`/`sgm41516d`/`upm7610`, `tran_flashlight`, `dw9784ois`, `tms_nfc`, `sd_tray`). | Build penuh `DEVICE=x6886` PASS; `verify-kmi-abi.py --device x6886` **8/8 PASS**; `DEVICE=x6871` tetap **8/8 PASS** (regresi `0`). |
| **Fase 3c — Uji Perangkat `X6886`** | Kemas Single `boot.img` `64 MiB` (atau 5-image fallback) dan uji boot TWRP + Android pada perangkat `X6886`. | Boot normal, `0` Oops/UBSAN/KCFI, subsistem inti PASS. |

---

## 6. Aturan Disiplin Multi-Device & Kesiapan `android18-7.3`

1. **Dilarang menambah cabang `#ifdef` nama model di core MTK:** gunakan nama
   Kconfig berbasis perilaku/fitur (mis. `CONFIG_MTK_VCODEC_TRAN_6FIELD_QP`,
   `CONFIG_TRAN_SENSORHUB_SUPPORT`) agar bisa langsung dipakai ulang oleh model
   Transsion lain yang berbagi perilaku sama.
2. **Jaga `ack_headers.bzl` tetap minimal:** jika SoC baru (`mt6789`, dll.)
   membutuhkan header privat `common` tambahan, tambahkan hanya header yang
   benar-benar di-`#include` target aktif dan verifikasi dengan
   `tools/check-private-structs.py`.
3. **Tetap patuhi aturan keras DTB/DTBO:** seluruh `dtb` dan `dtbo.img` setiap
   perangkat berasal dari stock masing-masing; tidak ada DTBO kustom.
4. **Dampak ke migrasi `android18-7.3`:** karena semua device berbagi satu
   branch `6.18`, codemod API `6.19 → 7.3` (`strncpy`, `alarm_start_timer`,
   `vb2_ops`, `register_syscore`, DRM atomic, ASoC `.pcm_new`) cukup dilakukan
   **sekali** untuk seluruh perangkat.

---

## 7. Hal yang Belum Dilakukan

- **Uji boot perangkat X6871 pasca-refactor Fase 0–2:** image single-boot
  `boot-single-6.18-lts-rama982.img` (`a05b1165ea7a58da78672802b110fb92`) sudah
  lulus seluruh verifikasi host (`8/8` KMI/ABI, `3/3` private structs, `0`
  mismatch KCFI), tetapi **belum diuji boot langsung di perangkat**.
- **Fase 3 (`Infinix X6886` / `MT6789`):** modul keluarga `MT6789` (`a16w_jm`,
  `connac1x`/`wmt_drv`, `isp6s`, `musb`, `mt6358`, `clk-mt6789*`) belum diuji
  kompilasi pada kernel `6.18`, dan belum ada build maupun uji perangkat
  `Infinix X6886`.
