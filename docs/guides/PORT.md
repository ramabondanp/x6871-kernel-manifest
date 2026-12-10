# Panduan Bringup & Porting Perangkat Transsion (`6.12` Stock → `6.18`)

Panduan umum untuk memport perangkat **Transsion** (Infinix, TECNO, itel) berbasis MediaTek dengan **kernel bawaan Linux `6.12`** ke tree kernel aktif **`6.18`** tanpa membuat branch atau repositori baru. Dokumen ini dirancang agar **mudah dipindai oleh pengguna manusia** sekaligus **siap dieksekusi bertahap oleh AI agent** dengan kontrak file dan gerbang verifikasi (*exit gate*) yang jelas.

> [!IMPORTANT]
> **Cakupan ketat:** Panduan ini **khusus untuk perangkat Transsion MediaTek dengan kernel bawaan Linux `6.12`** (`android16-6.12`). Perangkat non-Transsion atau perangkat dengan kernel bawaan lebih lama (`5.10`, `5.15`, `6.1`, `6.6`) berada **di luar cakupan** karena perbedaan besar pada stack `Transsion Common` (`tc_*`/`tran_*`), HAL userspace, serta delta API kernel.

- Detail arsitektur 4 lapis & studi kasus historis: [`MULTI-DEVICE-PLAN.md`](../6.18/MULTI-DEVICE-PLAN.md)
- Setup workspace, perintah build, dan aturan Kleaf: [`BUILD.md`](BUILD.md)
- Arsitektur Single `boot.img` (`initramfs_last` + loader 2-fase): [`SINGLE-BOOT-PLAN.md`](../6.18/SINGLE-BOOT-PLAN.md)
- Prosedur flash, rollback, dan checklist subsistem: [`FLASH-AND-TEST.md`](FLASH-AND-TEST.md)

---

## 1. Gambaran Cepat: Pilih Jalur Bringup

Setiap perangkat Transsion MediaTek ber-kernel bawaan `6.12` mengikuti salah satu dari dua jalur di bawah ini (seluruh nama `<device>` dan `<soc>` menggunakan huruf kecil, mis. `x6871` / `mt6895`):

| Jalur | Kapan Dipakai | Ruang Lingkup Kerja | Estimasi Gap Umum |
|---|---|---|---|
| **Jalur A — SoC Sudah Ada** | `kernel/kleaf/soc/<soc>_modules.bzl` dan `devices/soc/<soc>/` sudah tersedia di repo | Buat profil `devices/<device>*` + port driver peripheral papan yang aktif di DTBO (panel, touch, PA audio, LED, kamera/VCM/OIS) | Rendah (`~3–10` driver papan) |
| **Jalur B — SoC Baru** | Keluarga SoC, GPU (`a16w` vs `a16w_jm`), Connectivity (`connac2x` vs `connac1x`), ISP (`isp71` vs `isp6s`), atau PMIC belum ada di lapisan `soc/` | Buat lapisan `soc/<soc>*`, adaptasi API Linux `6.13 → 6.18` untuk modul SoC, lalu lanjutkan langkah Jalur A | Menengah–Tinggi (modul SoC + `~10–15` driver papan) |

### Prasyarat Sebelum Memulai

1. **Workspace `6.18` siap bangun** (GKI `common` + `alps-kernel_device_modules` + `alps-vendor_mediatek_kernel_modules` pada branch aktif `x6871-android17-6.18`), lihat [`BUILD.md`](BUILD.md).
2. **Dump firmware stock perangkat Transsion `<device>` (kernel bawaan `6.12`)** yang berisi minimal:
   - `boot.img`, `vendor_boot.img`, `dtbo.img` (beserta hasil dekompilasi `dtbodts/*.dts` dan `vendor_bootdts/*.dts`)
   - Partisi/ekstrak modul `.ko` stock: `vendor_boot`, `vendor_dlkm`, `odm_dlkm`, `system_dlkm`
   - `vendor/build.prop` dan `odm/etc/build.prop`
   - **Verifikasi awal wajib:** pastikan `modinfo -F vermagic` pada `.ko` stock menunjukkan kernel **`6.12.*`**. Jika bukan `6.12.*`, hentikan dan konfirmasi ulang karena perangkat berada di luar cakupan panduan ini.
3. **Sumber donor referensi porting (jangan di-commit ke repo):**

   | Sumber | Link | Kegunaan Utama Saat Porting |
   |---|---|---|
   | **Donor Transsion `6.1`** (Infinix MT6897 tarball) | <https://d1wd32b69guoqm.cloudfront.net/opensource/android15_kernel_modules_and_devicetree_mt6897.tar.gz> | **Referensi utama driver Transsion** (stack `tc_*` / charger, `tran_*` audio/PA/LED/FP/touch, panel DSI, VCM/OIS, sensor kamera, dan ekstensi Transsion pada driver MTK) |
   | **Infinix Open Source Center** | <https://opensource.dev.infinixmobility.com/> | Halaman resmi rilis source kernel/modul Transsion lain (cek apakah ada tarball model/SoC lebih dekat) |
   | **OPPO MT6896 modules (`6.12`)** | <https://github.com/oppo-source/android_kernel_modules_oppo_mt6896/tree/oppo/mt6896_b_16.0_reno12> | Referensi driver/media/kamera MTK `6.12` |
   | **OnePlus MT6895 (`5.10`)** | <https://github.com/OnePlusOSS/android_kernel_5.10_oneplus_mt6895/tree/oneplus/mt6895_v_15.0.0_ace> | Referensi driver Pixelworks Iris5 (`iris_*.c/.h`) & hook DRM v1 (jika perangkat memiliki chip Iris) |

   Langkah unduh & ekstraksi ada di [`BUILD.md#unduhan-referensi`](BUILD.md#unduhan-referensi). Ingat: **source donor (termasuk Transsion `6.1`) hanya bahan referensi porting** — perilaku aktual dan ABI tetap harus diverifikasi terhadap DTB/DTBO dan `.ko` stock `6.12` perangkat target.
4. **Target uji yang realistis:** perangkat ber-bootloader unlock dengan backup image stock untuk rollback.

---

## 2. Aturan Keras (Wajib untuk Manusia & AI Agent)

| # | Aturan | Alasan |
|---|---|---|
| 1 | **Sumber kebenaran tunggal = DTB/DTBO stock + `.ko` stock.** | Source donor hanya bahan referensi porting; perilaku hardware dan ABI userspace/firmware mengikuti stock perangkat target. |
| 2 | **Jangan pernah mengubah `dtb` / `dtbo.img` stock.** | Seluruh perbaikan dilakukan di driver/config, bukan menambah node/zone/event DT kustom. |
| 3 | **Jangan pernah mengedit tree GKI (`common`).** | Satu-satunya pengecualian adalah patch SHA-gated via `setup.sh` dan worktree terisolasi `build-single-boot.sh`. |
| 4 | **Jangan menyalin `.ko` stock ke image hasil build.** | Semua modul harus dikompilasi dari source terhadap KMI `6.18` agar `vermagic`/CRC/KCFI cocok. |
| 5 | **Satu branch aktif (`6.18`), bukan branch/repo per-device.** | Seluruh pemisahan memakai 4 lapis modular (`MTK Base` / `SoC` / `Transsion Common` / `Device`). |
| 6 | **Guard setiap ekstensi/ABI di file shared dengan `IS_ENABLED(CONFIG_...)` (default `=n`).** | Dilarang memakai `#ifdef CONFIG_MACH_*` atau mengubah layout struct shared tanpa guard Kconfig. |
| 7 | **Jangan membuat stub palsu, menyalin header `common`, atau menambah `BUG()`/`BUG_ON()`.** | Gunakan `ack_headers.bzl` minimal, `WARN_ON_ONCE()`/`pr_warn_once()`, dan nonaktifkan fitur hardware yang tidak ada. |
| 8 | **Wajib lulus verifikasi host penuh, termasuk build pembanding perangkat eksisting, sebelum uji boot.** | `verify-kmi-abi.py` **8/8 PASS**, `check-private-structs.py` **3/3 PASS**, `scan-cfi-tracepoints.py` **0 mismatch**. |

---

## 3. Arsitektur 4 Lapis & Kontrak File

```mermaid
flowchart TD
    L1["Lapisan 1: MTK Base 6.18<br/>(mtk_6.18_oot.config + core MTK + Kleaf/Single-Boot)"]
    L2["Lapisan 2: Keluarga SoC (soc/&lt;soc&gt;)<br/>(soc/Kconfig.&lt;soc&gt; + soc/&lt;soc&gt;.config + soc/&lt;soc&gt;_modules.bzl + devices/soc/&lt;soc&gt;/)"]
    L3["Lapisan 3: Transsion Common<br/>(Kconfig.transsion + transsion_common.config + transsion_common_modules.bzl)"]
    L4["Lapisan 4: Device / Board (devices/&lt;device&gt;)<br/>(devices/Kconfig.&lt;device&gt; + devices/&lt;device&gt;.config + devices/&lt;device&gt;_modules.bzl + devices/&lt;device&gt;/)"]

    L1 --> L2
    L2 --> L3
    L3 --> L4
```

### Peta Lokasi File Lintas Repositori

| Repositori | File / Direktori | Peran |
|---|---|---|
| `alps-kernel_device_modules` | `kernel/configs/mtk_6.18_oot.config` | Menonaktifkan salinan in-tree MTK yang disediakan OOT (bersama semua device) |
| `alps-kernel_device_modules` | `kernel/configs/Kconfig.transsion` & `transsion_common.config` | Opsi umum Transsion lintas SoC (`TC_CHARGER`, `TRAN_SENSORHUB_SUPPORT`, `TRAN_SCHED_INTERFACE`, dll.) |
| `alps-kernel_device_modules` | `kernel/configs/soc/Kconfig.<soc>` & `soc/<soc>.config` | Opsi & guard ABI bersama satu keluarga SoC (disertakan di `Kconfig.ext`) |
| `alps-kernel_device_modules` | `kernel/configs/devices/Kconfig.<device>` & `devices/<device>.config` | Opsi spesifik papan `<device>` saja (disertakan di `Kconfig.ext`) |
| `alps-kernel_device_modules` | `kernel/kleaf/transsion_common_modules.bzl` | Allowlist target OOT Transsion lintas SoC |
| `alps-kernel_device_modules` | `kernel/kleaf/soc/<soc>_modules.bzl` | Allowlist target MTK Base + keluarga `<soc>` |
| `alps-kernel_device_modules` | `kernel/kleaf/devices/<device>_modules.bzl` | Allowlist final `<device>` (gabungan `transsion_common` + `<soc>` + delta papan) |
| `alps-kernel_device_modules` | `kernel/kleaf/devices/registry.bzl` | Peta statis Starlark `DEVICE_MODULES = {"<device>": ...}` yang dibaca `mgk_64.bzl` via `TARGET_DEVICE` |
| `alps-vendor_mediatek_kernel_modules` | `mtkcam/`, `gpu/`, `connectivity/`, `met_drv_v3/` | Modul vendor (sensor kamera, `cam_cal` ter-guard Kconfig, GPU Mali, WLAN/BT/GPS) |
| Repo manifest | `devices/soc/<soc>/` | Daftar modul dasar bersama satu keluarga SoC (`recovery-modules.txt`, `modules.load*`, `stage2-modules.txt`, `ondemand-modules.txt`, `dlkm/*/modules.{txt,load}`) |
| Repo manifest | `devices/<device>/` | `device.env`, file delta modul memakai directive `@include` / `@before` / `@after` / `-exclude` (`tools/module_list.py`), serta `dlkm/config/` & `etc/` partisi target |

---

## 4. Alur Bringup Bertahap (Playbook Agen & Kontributor)

Setiap fase memiliki **input**, **aksi konkret**, dan **exit gate** yang wajib dipenuhi sebelum lanjut ke fase berikutnya.

### Fase 1 — Audit Dump Stock (Wajib Sebelum Menulis Kode)

**Tujuan:** Memetakan seluruh hardware aktif, gap driver, dan ABI biner/firmware perangkat target berdasarkan fakta dump stock (bukan asumsi).

**Langkah kerja:**

1. **Catat metadata dasar & verifikasi cakupan dari dump stock:**
   - Pastikan perangkat adalah **Transsion** (Infinix / TECNO / itel) berbasis MediaTek dengan kernel stock **`6.12.*`** (`vermagic` pada `.ko` stock). Jika bukan `6.12.*`, berhenti sebelum membuat perubahan.
   - Catat SoC (`PLATFORM`), generasi KMI stock `6.12`, ukuran partisi `boot.img` dan `vendor_boot.img`, serta alamat muat kernel vs DTB (`unpack_bootimg` / header boot) untuk menentukan apakah **Single `boot.img`** muat (`SINGLE_BOOT_SUPPORTED=1`) atau perlu jalur 5-image (`SINGLE_BOOT_SUPPORTED=0`).
   - Cek properti penting di `vendor/build.prop` dan `odm/etc/build.prop` (fingerprint vendor, dukungan ultrasound proximity, OIS, co-processor display/AI-ISP, dimensi panel).
2. **Inventarisasi modul `.ko` stock per partisi:**
   - Daftarkan semua `.ko` di `vendor_boot`, `vendor_dlkm`, `odm_dlkm`, dan `system_dlkm`, serta isi `modules.load`, `modules.load.recovery`, dan skrip `init.*.rc` yang memuat modul on-demand.
   - Bandingkan terhadap tree `6.18` saat ini untuk mengklasifikasikan setiap `.ko` menjadi 4 kelompok:
     1. **Sudah ada & teruji di `6.18`** (MTK Base / `soc/<soc>` / `Transsion Common`).
     2. **Sudah ada di tree `6.18`, belum diuji compile** (mis. keluarga SoC baru).
     3. **Perlu diport** (aktif di DTBO `status = "okay"` dan belum ada di tree).
     4. **Di-skip secara sadar** (panel SKU lain yang tidak aktif di DTBO, `mkp.ko`, fork storage/telemetri proprietary yang digantikan stack GKI/MTK standar — catat alasannya).
3. **Pindai DTBO aktif (`dtbodts/*.dts`):**
   - Ekstrak seluruh node `compatible` yang berstatus `"okay"` untuk: panel DSI, touchscreen, audio PA & switch USB/jack, charger/gauge/TCPC, LED, haptic, NFC, fingerprint, kamera (`imgsensor`, `camera_eeprom`, VCM/OIS, flashlight), sensorhub (`tran_sensor_cust`), serta co-processor khusus (jika ada).
4. **Audit ABI biner `.ko` stock pada titik sensitif:**
   - Cek offset struct `gpufreq_shared_status` (mis. `gpufreq_get_segment_id` via `llvm-objdump -d`), tabel codec `mtk-vcodec`, properti DT `tran_Q_diff` / `tran-q-diff` pada fuel gauge, ekspor `g_trans_sched_interface` di `scheduler.ko`, ioctl/sensor `camera_eeprom_v4l2.ko`, `depends=` pada `tran_audio_control.ko`, dan simbol `sensorhub.ko`.
   - Identifikasi semua modul DLKM aktif yang mengimpor `request_firmware*()` (`readelf -sW` / `nm -u`) untuk menjadi seed `stage2-modules.txt` pada Single `boot.img`, serta modul yang dimuat on-demand oleh `.rc` untuk `ondemand-modules.txt`.

**Exit Gate Fase 1:**
- [ ] Terverifikasi perangkat Transsion MediaTek dengan kernel bawaan **`6.12.*`** (bukan `5.10`/`5.15`/`6.1`/`6.6`).
- [ ] Daftar klasifikasi lengkap seluruh `.ko` stock + daftar driver papan yang benar-benar aktif di DTBO.
- [ ] Keputusan jelas **Jalur A** vs **Jalur B**, serta kelayakan `SINGLE_BOOT_SUPPORTED` (`1` atau `0`).
- [ ] Daftar guard ABI yang harus aktif/nonaktif untuk `<soc>` dan `<device>` terverifikasi dari biner/DTBO stock.

---

### Fase 2 — Lapisan SoC (Khusus Jalur B; Lewati Jika Jalur A)

**Tujuan:** Membuat lapisan `soc/<soc>` dapat dikompilasi bersih di Linux `6.18` sebelum mencampur driver papan.

**Langkah kerja:**

1. Buat `kernel/configs/soc/Kconfig.<soc>` dan `kernel/configs/soc/<soc>.config`, lalu tambahkan `source` di `Kconfig.ext`.
2. Buat `kernel/kleaf/soc/<soc>_modules.bzl` berisi target MTK Base + modul keluarga `<soc>` (clock, pinctrl, scpsys, gpufreq, GPU Mali, connectivity, audio AFE, kamera ISP, USB, PMIC).
3. Adaptasi API Linux `6.13 → 6.18` pada driver keluarga `<soc>` (rujuk [`API-AUDIT.md`](../6.18/API-AUDIT.md) untuk pola perubahan umum seperti `timer_delete_sync`, `drm_fb_helper`, `vb2_ops`, `platform_driver.remove` void, `class_create`, `strscpy`).
4. Jika ada header privat `common` yang benar-benar di-`#include`, ekspos secara minimal di `kernel/kleaf/ack_headers.bzl` (jangan menyalin header `common` ke repo OOT).
5. Buat daftar modul dasar bersama di `devices/soc/<soc>/` pada repo manifest.

**Exit Gate Fase 2:**
- [ ] Build subset SoC + `Transsion Common` (`0` error, `0` compiler warning baru pada file diubah).
- [ ] `tools/check-private-structs.py` **3/3 PASS** (`ack_headers.bzl` bersih, `0` bloat).
- [ ] `tools/scan-cfi-tracepoints.py` **0 mismatch**.

---

### Fase 3 — Profil Perangkat & Porting Peripheral Papan

**Tujuan:** Mendaftarkan `<device>` secara penuh pada ketiga repositori dan memport driver papan aktif DTBO.

**Langkah kerja:**

1. **Daftarkan `<device>` di `alps-kernel_device_modules`:**
   - Buat `kernel/configs/devices/Kconfig.<device>` & `kernel/configs/devices/<device>.config` (cukup opsi khusus papan), lalu tambahkan `source` di `Kconfig.ext`.
   - Buat `kernel/kleaf/devices/<device>_modules.bzl` (menggabungkan `transsion_common_modules` + `<soc>_soc_modules` + delta target papan) dan daftarkan di `kernel/kleaf/devices/registry.bzl`.
   - Pastikan dependency kondisional (seperti PA audio di `sound/soc/transsion/tran_audio_control/BUILD.bazel`) memakai `TARGET_DEVICE` dan `kernel_version` secara bersih.
2. **Port driver papan aktif DTBO:**
   - Kerjakan satu subsistem per commit (panel DSI, touchscreen, audio PA, charger/TCPC, LED, kamera sensor + `cam_cal` + VCM/OIS, dll.).
   - Prioritaskan **donor Transsion `6.1`** (tarball Infinix MT6897 / Open Source Center) sebagai titik awal porting driver Transsion/papan, lalu sesuaikan API `6.1 → 6.18` dan cocokan properti DT/ABI terhadap DTBO serta `.ko` stock `6.12` perangkat target.
   - Sertakan `SPDX-License-Identifier: GPL-2.0-only` pada setiap file baru.
   - Setiap perubahan di file shared MTK/vendor wajib memakai guard `IS_ENABLED(CONFIG_...)` default `=n`.
   - Untuk driver yang kompleks (mis. co-processor display/AI-ISP atau sensorhub khusus), dokumentasikan hasil RE terlebih dulu sebelum menulis kode.
3. **Buat profil manifest di `devices/<device>/`:**
   - Buat `devices/<device>/device.env` (lihat template di §5).
   - Buat file daftar modul delta (`recovery-modules.txt`, `modules.load`, `modules.load.recovery`, `stage2-modules.txt`, `ondemand-modules.txt`, `dlkm/{vendor_dlkm,odm_dlkm}/modules.{txt,load}`) memakai `@include` dari `devices/soc/<soc>/` (dan `@before mediatek_drm_v1.ko <panel>.ko` agar driver panel dimuat tepat sebelum DRM).
   - Salin metadata partisi DLKM (`dlkm/config/*_fs_config`, `*_file_contexts`, `etc/`) dari dump stock perangkat target (atau sesuaikan UUID & ukuran partisi di `device.env`).
4. **Compile-test & verifikasi `.config`:**
   ```bash
   cd "$WS"
   DEVICE=<device> OUT_DIR="$PWD/out_bazel_6.18_lts" \
     "$MANIFEST_DIR/build.sh" user
   ```
   Periksa `.config` akhir di direktori output Kleaf untuk memastikan tidak ada opsi `CONFIG_*` papan yang diam-diam terbuang oleh Kconfig karena `depends on` yang belum terpenuhi.

**Exit Gate Fase 3:**
- [ ] `DEVICE=<device> ./build.sh user` PASS (`0` error, `0` compiler warning baru).
- [ ] Seluruh simbol `CONFIG_*` dan ekspor/driver kritis terverifikasi ada di `.config` dan `.ko` hasil kompilasi.
- [ ] Setiap perubahan logis di repo modul sudah di-commit bersih (`dirty=0`) dan lulus `checkpatch.pl` (`0` error) **sebelum** repack final.

---

### Fase 4 — Pengemasan Image, Verifikasi Host, & Uji Regresi

**Tujuan:** Menghasilkan image siap uji dengan seluruh gerbang statis/ABI lulus dan memeriksa regresi yang bisa dideteksi dari hasil build; regresi runtime diuji terpisah pada Fase 5.

**Langkah kerja:**

1. Pastikan build GKI lokal sudah tersedia di `OUT_DIR` yang sama (`./build.sh gki`).
2. **Jalur utama (Single `boot.img`, jika `SINGLE_BOOT_SUPPORTED=1`):**
   ```bash
   "$MANIFEST_DIR/tools/build-single-boot.sh" \
     --device <device> \
     --out "$OUT_BASE/boot-single-6.18-lts-<device>.img" \
     --verify
   ```
   **Atau jalur 5-image fallback (jika `SINGLE_BOOT_SUPPORTED=0`):**
   ```bash
   "$MANIFEST_DIR/tools/repack-vendor-boot-latest.sh" --device <device> --skip-build --staging "<staging>"
   "$MANIFEST_DIR/tools/repack-dlkm-latest.sh" --device <device> --staging "<staging>"
   python3 "$MANIFEST_DIR/tools/verify-kmi-abi.py" --device <device> --strict-vermagic \
     --ws "$WS" --out-dir "$WS/out_bazel_6.18_lts" \
     --vb-dir "<vb-dir>" --vd-dir "<vd-dir>" --od-dir "<od-dir>"
   ```
3. Jalankan audit statis & sintaks:
   ```bash
   python3 "$MANIFEST_DIR/tools/check-private-structs.py" --ws "$WS"
   python3 "$MANIFEST_DIR/tools/scan-cfi-tracepoints.py" --vmlinux "<vmlinux>" --modules "<staging>"
   ```
4. **Cek regresi di host untuk X6871:** jalankan uji urutan daftar (lihat [panduan build](BUILD.md#uji-urutan-daftar-modul-x6871)), lalu ulangi build dan verifikasi ABI. Hasil host tidak menggantikan uji boot/periferal pada image yang sama.

**Exit Gate Fase 4 (Wajib 100% PASS sebelum flash):**
- [ ] `verify-kmi-abi.py --device <device> --strict-vermagic` **8/8 PASS** (`0` unresolved, `0` CRC mismatch, `0` `CONFIG_MODULE_SIG_PROTECT` collision).
- [ ] `vmlinux.symvers` & `certs/signing_key.x509` 100% identik Kleaf (Single `boot.img`), `avbtool verify_image` PASS, ukuran `Image` & `boot.img` di bawah batas hardware.
- [ ] `check-private-structs.py` **3/3 PASS** dan `scan-cfi-tracepoints.py` **0 mismatch**.
- [ ] `kernel_dirty_files=0` dan `vendor_modules_dirty_files=0` pada `.buildinfo`.
- [ ] Verifikasi ABI di host untuk perangkat eksisting (`DEVICE=x6871`) **8/8 PASS**; catat hasil uji fisik secara terpisah.

---

### Fase 5 — Uji Boot Perangkat & Stabilisasi

**Tujuan:** Memvalidasi fungsi nyata di perangkat dengan prosedur rollback aman (detail perintah flash & checklist subsistem ada di [`FLASH-AND-TEST.md`](FLASH-AND-TEST.md)).

1. **Cadangkan & pastikan rollback 1 perintah** (`fastboot flash boot <boot-stock.img>` untuk Single `boot.img`).
2. **Uji Recovery terlebih dulu** (pastikan `modules.load.recovery` tidak memuat `single_boot_dlkm.ko`, layar & touch recovery hidup).
3. **Uji Boot Android normal** — periksa:
   - `uname -r`, `getprop vendor.all.modules.ready` (`=1`), jumlah `lsmod`
   - `dmesg | grep single_boot_modload` (Fase 1 & Fase 2 `failed=0`, `/vendor/firmware` terdeteksi pada filesystem nyata)
   - `0` Oops, panic, UBSAN, KCFI trap, atau `Unknown symbol`
4. **Validasi subsistem satu per satu:** Display (refresh rate, kecerahan, AOD/doze), Touch, Wi-Fi/BT/GPS/Modem, Audio/PA/Mic/Ultrasound, Kamera (Foto/Video/AF/OIS/EEPROM/Flashlight), Charger & Gauge, Sensor & Auto-Brightness, NFC/Haptic/Fingerprint, dan siklus sleep/wake.
5. **Catat bukti secara jujur:** kutip baris log relevan, commit hash, dan MD5; nyatakan secara eksplisit subsistem atau skenario yang **belum diuji**. Jangan pernah mencantumkan path lokal mesin atau nama file log lokal di repo.

---

## 5. Template Siap Pakai

### 5.1 `devices/<device>/device.env`

```bash
# SPDX-License-Identifier: GPL-2.0-only
# Target device profile: <Brand Model> (<device> / <SOC>)

DEVICE=<device>
PLATFORM=<soc>
OVERLAYS="entry_level_legacy.config mtk_6.18_oot.config transsion_common.config soc/<soc>.config devices/<device>.config"
LOCALVERSION_SUFFIX="-custom"
SINGLE_BOOT_SUPPORTED=1
BOOT_SIZE_MIB=64
MAX_IMAGE_MIB=115
VENDOR_DLKM_SIZE=<bytes>
VENDOR_DLKM_UUID="<uuid>"
ODM_DLKM_SIZE=<bytes>
ODM_DLKM_UUID="<uuid>"
```

### 5.2 `devices/<device>/modules.load` (Directive `tools/module_list.py`)

```text
# SPDX-License-Identifier: GPL-2.0-only
# <device> delta over devices/soc/<soc>/modules.load.
@include ../soc/<soc>/modules.load
@before mediatek_drm_v1.ko panel-<panel-name>.ko
# Opsional: kecualikan modul dari daftar SoC dengan awalan '-'
# -unused_soc_module.ko
```

Directive yang didukung oleh `tools/module_list.py`:
- `@include <relpath>` — memuat isi daftar lain relatif terhadap file saat ini
- `@before <anchor.ko> <module.ko>` — menyisipkan modul tepat sebelum `<anchor.ko>`
- `@after <anchor.ko> <module.ko>` — menyisipkan modul tepat sesudah `<anchor.ko>`
- `-<module.ko>` — menghapus entri yang sebelumnya dimuat dari `@include`

### 5.3 `kernel/kleaf/devices/<device>_modules.bzl`

```python
# SPDX-License-Identifier: GPL-2.0-only
# Out-of-tree module allowlist for <Brand Model> (<device> / <SOC>).

load("@mgk_info//:kernel_version.bzl", "kernel_version")
load(":kernel/kleaf/transsion_common_modules.bzl", "transsion_common_modules")
load(":kernel/kleaf/soc/<soc>_modules.bzl", "<soc>_soc_modules")

_<device>_board_modules = {
    "//kernel_device_modules-{}/drivers/gpu/drm/panel:panel-<panel-name>".format(kernel_version): True,
    # Tambahkan hanya target khusus papan/varian di sini
}

<device>_runtime_modules = {}
<device>_runtime_modules.update(transsion_common_modules)
<device>_runtime_modules.update(<soc>_soc_modules)
<device>_runtime_modules.update(_<device>_board_modules)
```

Daftarkan hasilnya di `kernel/kleaf/devices/registry.bzl`:

```python
load(":kernel/kleaf/devices/<device>_modules.bzl", "<device>_runtime_modules")

DEVICE_MODULES = {
    "x6871": x6871_runtime_modules,
    "<device>": <device>_runtime_modules,
}
```

### 5.4 Contoh Prompt Awal untuk AI Agent

Pengguna dapat memulai sesi bringup baru dengan memberikan konteks singkat seperti ini:

```text
Ikuti docs/guides/PORT.md dan AGENTS.md untuk memulai Fase 1 (audit dump stock saja,
jangan ubah kode dulu) untuk perangkat Transsion <device> (<soc>, kernel bawaan 6.12).
Sumber dump stock: <URL atau lokasi dump lokal>.
Keluarkan:
1) Konfirmasi kernel bawaan 6.12.* serta klasifikasi modul stock (.ko) vs tree 6.18 (Jalur A atau Jalur B)
2) Daftar hardware aktif DTBO dan gap driver papan
3) Audit ABI biner (.ko) pada gpufreq, vcodec, battery, sched, cam_cal, audio, sensorhub
4) Daftar seed stage2 (request_firmware) dan kelayakan Single boot.img
```

---

## 6. Jebakan Umum Saat Porting

| Gejala | Akar Masalah Umum | Solusi Cepat |
|---|---|---|
| Opsi `CONFIG_*` di `devices/<device>.config` hilang dari `.config` akhir | `depends on` di Kconfig belum aktif atau simbol diketik salah | Periksa `.config` hasil Kleaf; pastikan dependensi Kconfig terpenuhi dan file Kconfig di-`source` dari `Kconfig.ext` |
| `modpost: "<sym>" undefined!` saat build DDK | Target penyedia simbol belum masuk `ko_deps` atau tidak terdaftar di allowlist | Tambahkan target penyedia ke `ko_deps` di `BUILD.bazel` dan pastikan masuk `<device>_modules.bzl` |
| `fatal error: '...' file not found` untuk header privat kernel | Header tidak diekspos Kleaf atau `-I$(srctree)/...` kurang | Cek apakah header ada di `common`; ekspos minimal di `ack_headers.bzl`, jangan salin file header |
| Modul gagal `-ENOENT` (`-2`) saat `request_firmware*()` di Single `boot.img` | Modul termuat di Fase 1 sebelum `/vendor` ter-mount | Masukkan `.ko` ke `devices/<device>/stage2-modules.txt` (dependensi hilirnya akan otomatis dipindah ke Fase 2) |
| `verify-kmi-abi.py` gagal pada Check 3 (`CONFIG_MODULE_SIG_PROTECT`) | Modul GKI terproteksi ikut masuk `vendor_boot`/`vendor_dlkm`/`odm_dlkm` atau ter-strip | Hapus dari daftar OOT; di Single `boot.img`, biarkan `stage-single-boot.py` menyalinnya utuh dari `system_dlkm` tanpa strip |
| Co-processor / HAL gagal diam-diam (GPU/VDEC/Gauge/Camera) walau modul termuat | Layout struct atau nomor ioctl berbeda antara tree OOT dan firmware/HAL stock | Bandingkan disassembly `.ko` stock terhadap `.ko` hasil build; tambahkan guard `IS_ENABLED(CONFIG_...)` dengan `static_assert` |
| Panel layar gelap saat boot walau `panel-*.ko` ada di `vendor_boot` | Urutan muat panel di `modules.load` tidak tepat atau timing/DSI command beda dari DTBO/stock | Gunakan `@before mediatek_drm_v1.ko <panel>.ko` di `modules.load` dan audit `dmesg` `mediatek_drm` |
