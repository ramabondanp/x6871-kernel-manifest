# Porting perangkat Transsion dari Linux 6.12 ke 6.18

Panduan ini khusus untuk Infinix, TECNO atau itel berbasis MediaTek dengan
kernel bawaan `android16-6.12`. Pastikan `modinfo -F vermagic` pada modul
bawaan menunjukkan `6.12.*`. Hentikan jika perangkat di luar cakupan.

Gunakan [workspace stabil](BUILD.md#sinkronisasi-pertama) dan cabang modul
yang dipilih manifest. Tambahkan target ke repo yang ada. Gunakan huruf kecil
untuk `<device>` dan `<soc>`. Ganti contoh `x6871` dan `mt6895` dengan
nama perangkat dan SoC target.

| Jalur | Kondisi | Urutan |
|---|---|---|
| A | Allowlist `kernel/kleaf/soc/<soc>_modules.bzl` dan daftar `devices/soc/<soc>/` sudah mencakup keluarga target | Audit, lalu langsung ke fase 3 |
| B | SoC baru atau dukungan GPU, konektivitas, ISP maupun PMIC belum tersedia | Audit, tambahkan lapisan SoC di fase 2, lalu lanjut ke fase 3 |

## Kontrak lintas repositori

Ikuti [aturan kerja bersama](../../AGENTS.md). Pisahkan kode dasar MTK,
keluarga SoC, fitur Transsion bersama dan delta papan sesuai
[rancangan empat lapis](../archive/6.18/MULTI-DEVICE-PLAN.md#3-keputusan-arsitektur-final).
Setiap langkah di bawah memiliki syarat yang harus dipenuhi sebelum lanjut.

| Lapisan | Lokasi | Isi |
|---|---|---|
| MTK | `kernel/configs/mtk_6.18_oot.config` | Nonaktifkan salinan in-tree yang disediakan modul OOT |
| SoC | `kernel/configs/soc/{Kconfig.<soc>,<soc>.config}` dan `kernel/kleaf/soc/<soc>_modules.bzl` | Opsi, guard ABI dan modul keluarga SoC |
| Transsion | `kernel/configs/{Kconfig.transsion,transsion_common.config}` dan `kernel/kleaf/transsion_common_modules.bzl` | Opsi dan modul bersama lintas SoC |
| Papan | `kernel/configs/devices/{Kconfig.<device>,<device>.config}` dan `kernel/kleaf/devices/<device>_modules.bzl` | Opsi papan dan gabungan target runtime |
| Registrasi | `kernel/kleaf/devices/registry.bzl` | Peta `DEVICE_MODULES` untuk `TARGET_DEVICE` |
| Modul vendor | `mtkcam/`, `gpu/`, `connectivity/`, `met_drv_v3/` | Kamera, GPU, radio dan modul vendor lainnya |
| Manifest | `devices/soc/<soc>/` dan `devices/<device>/` | Daftar modul bersama, delta papan, `device.env` dan metadata DLKM |

Path `kernel/` mengacu ke repo modul perangkat. Gunakan [donor](BUILD.md#unduhan-referensi)
sebagai referensi porting. Periksa perilaku perangkat dengan DTB, DTBO,
modul dan firmware stock target. Simpan bahan referensi di luar repo.

## Fase 1 — Audit firmware bawaan

1. Siapkan `boot.img`, `vendor_boot.img`, `dtbo.img`, hasil dekompilasi DTB
   dan DTBO, `vendor/build.prop` serta `odm/etc/build.prop`. Catat fingerprint,
   SoC, KMI, panel, OIS, sensor proximity dan koprosesor yang tersedia.
2. Catat ukuran partisi, alamat muat kernel dan DTB dari metadata partisi,
   `unpack_bootimg` dan bukti bootloader. Untuk [Single Boot](../6.18/SINGLE-BOOT.md)
   ukur batas `boot.img` dan batas aman `Image` setelah dekompresi.
   Ukuran berkas stock saja tidak cukup. Biarkan `SINGLE_BOOT_SUPPORTED=0`
   bila salah satu batas belum diketahui.
3. Inventarisasi `.ko`, `modules.load`, `modules.load.recovery` dan pemanggil
   di `init.*.rc` untuk `vendor_boot`, `vendor_dlkm`, `odm_dlkm` dan `system_dlkm`.
   Kelompokkan modul menjadi sudah diuji, tersedia tetapi belum dikompilasi,
   perlu diport atau dilewati dengan alasan. Periksa alias dan modul gabungan.
4. Cocokkan node aktif setelah overlay, termasuk panel, touch, audio, USB,
   daya, LED, haptic, NFC, sidik jari, kamera, sensorhub dan koprosesor.
   Gunakan [generator tabel DT](../hardware/DT-MAPPING.md) untuk membandingkan
   alias modul dengan firmware bawaan. Pertahankan node nonaktif, DTB dan DTBO stock.
5. Periksa offset `gpufreq_shared_status`, tabel codec, `tran_Q_diff`,
   `g_trans_sched_interface`, ioctl `camera_eeprom_v4l2`, dependensi
   `tran_audio_control` dan simbol `sensorhub`. Catat guard ABI per SoC dan papan.
6. Identifikasi modul DLKM yang mengimpor `request_firmware*` untuk
   `stage2-modules.txt` dan modul yang dimuat lewat `.rc` untuk `ondemand-modules.txt`.

**Sebelum lanjut**, catat jalur A/B, pemetaan driver aktif, selisih ABI dan
kelayakan Single Boot. Untuk lima image, siapkan basis recovery dan satu set
rollback yang cocok dengan perangkat target.

## Fase 2 — Dukungan SoC baru

Lewati fase ini untuk jalur A.

1. Tambah konfigurasi dan allowlist SoC sesuai tabel. Muat definisi Kconfig
   melalui `Kconfig.ext`. Cakup clock, pinctrl, scpsys, gpufreq, Mali, radio,
   AFE, ISP, USB dan PMIC yang digunakan. Buat daftar dasar di `devices/soc/<soc>/`.
2. Tinjau [perubahan API kernel](../archive/6.18/API-AUDIT.md), termasuk timer,
   DRM, vb2 dan callback `remove`. Periksa semantik macro dan fungsi inline.
   Ekspos hanya header privat yang diperlukan lewat `kernel/kleaf/ack_headers.bzl`.
3. Daftarkan profil minimum dengan nama target sebenarnya, `device.env`, fragment
   papan dan subset allowlist SoC serta Transsion di registry. Jika mencakup
   `src-v4l2`, daftarkan profil sensor seperti di fase 3. Jangan membangun
   baseline SoC generik atau memakai identitas X6871 untuk perangkat lain.

**Sebelum lanjut**, jalankan [build profil](#build-profil) dan [audit statis](#audit-statis)
untuk subset tersebut. Perbaiki error dan peringatan compiler baru sebelum
melengkapi profil yang sama.

## Fase 3 — Profil dan driver papan

1. Buat atau lengkapi konfigurasi papan, sertakan Kconfig dari `Kconfig.ext`
   dan [daftarkan allowlist perangkat](#registrasi-kleaf). Sesuaikan dependensi
   kondisional dengan `TARGET_DEVICE` dan `kernel_version`.
2. Untuk `src-v4l2`, daftarkan codename di `mtkcam/imgsensor/src-v4l2/sensor_profiles.bzl`.
   Gunakan sensor bawaan target. Setiap subdriver wajib harus punya satu registrasi
   dan sumber C yang cocok. Daftar kosong hanya untuk perangkat tanpa subdriver wajib.
3. Port satu subsistem per commit. Untuk ekstensi papan di kode bersama gunakan
   `IS_ENABLED(CONFIG_...)` dengan nilai awal `n`. Deklarasikan opsi di Kconfig,
   hindari `-DCONFIG_*` di Bazel. Jaga layout struct dan ABI ioctl yang digunakan HAL.
   Dokumentasikan hasil analisis driver kompleks sebelum mengubahnya.
4. Tambahkan [device.env](#profil-perangkat) dan [delta daftar modul](#urutan-modul)
   untuk `recovery-modules.txt`, `modules.load`, `modules.load.recovery`,
   `stage2-modules.txt`, `ondemand-modules.txt` serta
   `dlkm/{vendor_dlkm,odm_dlkm}/modules.{txt,load}`.
5. Ambil `dlkm/config/*_fs_config`, `*_file_contexts`, `etc/`, UUID dan ukuran
   partisi dari perangkat target. Periksa juga fingerprint dan versi Android
   pada properti AVB di [skrip DLKM](../../tools/repack/repack-dlkm-latest.sh).
   Opsi `--device` saja tidak menyesuaikan kedua properti tersebut.

### Build profil

Jalankan [cek kontrak lintas repo](BUILD.md#cek-kontrak-lintas-repo-sebelum-build)
dan gunakan satu sesi Bash untuk fase 3–4. Isi variabel berikut dengan codename
yang terdaftar dan path absolut. Hentikan bila salah satu perintah gagal.

```bash
: "${DEVICE:?Isi dengan nama target terdaftar}"
: "${WS:?Isi dengan path absolut workspace kernel}"
: "${MANIFEST_DIR:?Isi dengan path absolut repo manifest}"
PROFILE=6.18-lts
export DEVICE KVER=6.18
export OUT_DIR="$WS/out_bazel_${PROFILE}_${DEVICE}"
IMAGE_OUT="$(dirname -- "$WS")/images/$PROFILE/$DEVICE"

cd "$WS" && "$MANIFEST_DIR/build.sh" user
```

Periksa `.config` akhir, simbol dan driver kritis pada `.ko` hasil build.
Jika opsi hilang, periksa `depends on` dan urutan fragment. Sertakan
`ko_deps` untuk setiap penyedia simbol pada build DDK.

### Membandingkan modul dengan stock

Pilih pasangan berkas dengan fungsi yang sama. Bandingkan fungsi global,
simbol impor dan alias DT. Gunakan `__ksymtab` atau `Module.symvers` untuk
memeriksa ekspor kernel. Nama fungsi global saja tidak membuktikan ekspor.

```bash
B="/path/ke/dir-modul-staging"
F="/path/ke/dir-modul-stock"
M="nama_modul"
# fungsi global
diff <(readelf -sW "$B/$M.ko" | awk '$4=="FUNC"&&$7!="UND"&&$5=="GLOBAL"&&$8!=""{print $8}' | sort -u) \
     <(readelf -sW "$F/$M.ko" | awk '$4=="FUNC"&&$7!="UND"&&$5=="GLOBAL"&&$8!=""{print $8}' | sort -u)
# impor
diff <(readelf -sW "$B/$M.ko" | awk '$7=="UND"{print $8}' | sort -u) \
     <(readelf -sW "$F/$M.ko" | awk '$7=="UND"{print $8}' | sort -u)
# alias DT
diff <(strings -a "$B/$M.ko" | grep '^alias=' | sort) \
     <(strings -a "$F/$M.ko" | grep '^alias=' | sort)
```

Periksa relokasi, offset dan jalur panggilan dengan `llvm-objdump -d`.
Cari `<module>-objs` di Makefile untuk modul gabungan. Verifikasi offset
dari biner dan tambahkan `static_assert` untuk layout yang bergantung pada ABI.

**Sebelum repack final**, tuntaskan build tanpa peringatan baru, commit perubahan
modul, jalankan `checkpatch.pl` dan pastikan kedua repo modul bersih.

## Fase 4 — Pengemasan dan verifikasi

Pertahankan `DEVICE`, `OUT_DIR` dan pin dari build modul. Bangun GKI lokal
dari workspace tersebut. Untuk [pembanding r13](BUILD.md#pembanding-r13)
gunakan pasangan image resmi yang cocok.

```bash
cd "$WS"
"$MANIFEST_DIR/build.sh" gki
```

### Single Boot

Gunakan hanya jika `SINGLE_BOOT_SUPPORTED=1`. Verifier memakai
`--strict-vermagic` dan direktori staging hasil pengemasan target.

```bash
"$MANIFEST_DIR/tools/build-single-boot.sh" \
  --device "$DEVICE" --ws "$WS" --out-dir "$OUT_DIR" \
  --work-dir "$IMAGE_OUT/single-boot-work" \
  --out "$IMAGE_OUT/boot-single-${PROFILE}-${DEVICE}.img" --verify
```

### Lima image

Untuk perangkat tanpa Single Boot, siapkan [packer](BUILD.md#setup-patch-zstd-untuk-android_boot_image_editor)
dengan basis recovery **target** yang sudah diekstrak. Pilih `STAGING` dari
`lib/modules/6.18.*` build `user` perangkat ini di bawah `OUT_DIR`.

```bash
: "${PACKER:?Isi dengan path absolut packer recovery target}"
: "${STAGING:?Isi dengan path absolut staging modul build user target}"
DLKM_WORK="$IMAGE_OUT/dlkm-work"

KERNEL_ROOT="$WS" PACKER="$PACKER" \
  "$MANIFEST_DIR/tools/repack/repack-vendor-boot-latest.sh" \
  --device "$DEVICE" --skip-build --staging "$STAGING" \
  --out "$IMAGE_OUT/vendor_boot.img" &&
KERNEL_ROOT="$WS" "$MANIFEST_DIR/tools/repack/repack-dlkm-latest.sh" \
  --device "$DEVICE" --staging "$STAGING" \
  --out-dir "$IMAGE_OUT" --work-dir "$DLKM_WORK" &&
python3 "$MANIFEST_DIR/tools/verify-kmi-abi.py" \
  --device "$DEVICE" --ws "$WS" --out-dir "$OUT_DIR" \
  --vb-dir "$PACKER/build/unzip_boot/root.1/lib/modules" \
  --vd-dir "$DLKM_WORK/vendor_dlkm/lib/modules" \
  --od-dir "$DLKM_WORK/odm_dlkm/lib/modules"
```

Pasangkan tiga hasil repack dengan `boot-lz4.img` dan
`system_dlkm.flatten.erofs.img` dari satu build GKI lokal.

### Audit statis

Gunakan `vmlinux` dan staging modul dari satu build `user`, termasuk untuk
subset fase 2. Untuk [Single Boot](BUILD.md#verifikasi-sebelum-flash), ulangi pemindaian dengan
`out_single/vmlinux` dan `stage/rd/lib/modules` di bawah `$IMAGE_OUT/single-boot-work`.

```bash
: "${VMLINUX:?Isi dengan path vmlinux dari build target}"
: "${STAGING:?Isi dengan path staging modul build user target}"
python3 "$MANIFEST_DIR/tools/check-private-structs.py" --ws "$WS" &&
python3 "$MANIFEST_DIR/tools/scan-cfi-tracepoints.py" \
  --vmlinux "$VMLINUX" --modules "$STAGING" --verbose
```

**Sebelum flash**, periksa semua butir berikut.

- [ ] Audit struktur privat lulus 3/3. Pemindai KCFI memeriksa pasangan
  callback tanpa `SKIP` atau mismatch. Tinjau `UNPAIRED` dan `UNSCANNED`
  secara manual, termasuk wrapper registrasi privat.
- [ ] Verifier KMI/ABI lulus 8/8 pada modul yang dikemas. Periksa commit
  di `.buildinfo`, `kernel_dirty_files=0` dan kebersihan repo vendor.
- [ ] Untuk Single Boot, cocokkan `vmlinux.symvers` dan sertifikat X.509
  dengan Kleaf. Periksa AVB, ukuran partisi dan batas dekompresi.
- [ ] Untuk lima image, periksa DTB, bootconfig, ramdisk recovery,
  AVB hashtree dan kesesuaian semua image dengan profil target.
- [ ] Untuk regresi X6871, ulangi [uji urutan](BUILD.md#uji-urutan-daftar-modul-x6871),
  build, pengemasan dan verifikasi ABI 8/8 dengan output terpisah.
  Uji profil stabil dan eksperimen bila mengubah alat bersama.

## Fase 5 — Boot dan pemulihan

1. Pastikan bootloader terbuka. Cadangkan data, catat slot aktif bila A/B
   dan periksa nama serta ukuran partisi target. Sesuaikan [urutan flash dan rollback X6871](FLASH-AND-TEST.md#3-flash-dan-rollback) dengan perangkat.
   Jika flash gagal, pulihkan set yang sesuai sebelum reboot Android.
2. Uji boot recovery dan Android secara terpisah. Periksa layar, touch,
   rilis kernel dan log modul. Ikuti [pemeriksaan boot](FLASH-AND-TEST.md#4-verifikasi-boot).
   Indikator loader dua fase hanya berlaku untuk Single Boot.
3. Jika ada gangguan, jalankan [uji regresi terkait](FLASH-AND-TEST.md#5-checklist-regresi)
   sesuai perangkat keras target. Catat bukti log, commit, hash image dan
   skenario yang belum diuji.

## Template

### Profil perangkat

Baris `OVERLAYS` di bawah memakai `entry_level_legacy.config` sebagai
contoh untuk keluarga MT6895. Pada Jalur B,
pilih overlay dasar yang sesuai dengan SoC target dan sertakan fragment
legacy hanya jika target memerlukannya.

```bash
# SPDX-License-Identifier: GPL-2.0-only
# Ganti semua nilai ganti_* dengan data perangkat target sebelum dipakai.
DEVICE=ganti_nama_papan
PLATFORM=ganti_nama_soc
OVERLAYS="entry_level_legacy.config mtk_6.18_oot.config transsion_common.config soc/$PLATFORM.config devices/$DEVICE.config"
LOCALVERSION_SUFFIX="-custom"
SINGLE_BOOT_SUPPORTED=0
VENDOR_DLKM_SIZE=ganti_ukuran_vendor_dlkm_dalam_byte
VENDOR_DLKM_UUID="ganti_uuid_vendor_dlkm"
ODM_DLKM_SIZE=ganti_ukuran_odm_dlkm_dalam_byte
ODM_DLKM_UUID="ganti_uuid_odm_dlkm"
```

Tambahkan `BOOT_SIZE_MIB` dan `MAX_IMAGE_MIB` dari hasil audit Fase 1
sebelum mengaktifkan Single Boot. Lihat [profil X6871](../../devices/x6871/device.env)
sebagai contoh. Gunakan hasil pengukuran target untuk kedua batas tersebut.

### Urutan modul

Contoh ini untuk X6871. Pilih anchor dan panel sesuai perangkat target.

```text
# SPDX-License-Identifier: GPL-2.0-only
@include ../soc/mt6895/modules.load
@before mediatek_drm_v1.ko panel-rm69220-vdo-x6871.ko
```

Parser menolak `@before` dan `@after` jika anchor belum ada saat direktif
diproses. Periksa daftar hasil ekspansi untuk memastikan urutannya benar.

[Parser daftar modul](../../tools/module_list.py) mendukung empat direktif berikut.

- `@include <relpath>` — memuat isi daftar lain relatif terhadap file saat ini
- `@before <anchor.ko> <module.ko>` — menyisipkan modul tepat sebelum `<anchor.ko>`
- `@after <anchor.ko> <module.ko>` — menyisipkan modul tepat sesudah `<anchor.ko>`
- `-<module.ko>` — menghapus semua entri sebelumnya dengan nama berkas yang sama

### Registrasi Kleaf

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

Tambahkan perangkat di `kernel/kleaf/devices/registry.bzl` tanpa
menghapus `load()` atau entri perangkat yang sudah ada.

```python
load(":kernel/kleaf/devices/x6871_modules.bzl", "x6871_runtime_modules")
load(":kernel/kleaf/devices/<device>_modules.bzl", "<device>_runtime_modules")

DEVICE_MODULES = {
    "x6871": x6871_runtime_modules,
    "<device>": <device>_runtime_modules,
}
```

### Contoh permintaan audit awal

```text
Ikuti docs/guides/PORT.md dan AGENTS.md untuk memulai Fase 1 (audit dump stock saja,
jangan ubah kode dulu) untuk perangkat Transsion <device> (<soc>, kernel bawaan 6.12).
Gunakan dump stock dari <URL atau lokasi dump lokal>.
Laporkan hasil berikut.
1) Konfirmasi kernel bawaan 6.12.* serta klasifikasi modul stock (.ko) vs tree 6.18 (Jalur A atau Jalur B)
2) Daftar hardware aktif DTBO dan gap driver papan
3) Audit ABI biner (.ko) pada gpufreq, vcodec, battery, sched, cam_cal, audio, sensorhub
4) Daftar seed stage2 (request_firmware) dan kelayakan Single boot.img
```

## Diagnosis cepat

| Gejala | Akar Masalah Umum | Solusi Cepat |
|---|---|---|
| `fatal error: '...' file not found` untuk header privat kernel | Header tidak diekspos Kleaf atau `-I$(srctree)/...` kurang | Periksa `common` dan ekspos hanya header yang diperlukan di `ack_headers.bzl` |
| Modul gagal `-ENOENT` (`-2`) saat `request_firmware*()` di Single `boot.img` | Modul termuat di Fase 1 sebelum `/vendor` ter-mount | Masukkan `.ko` ke `devices/<device>/stage2-modules.txt` (dependensi hilirnya akan otomatis dipindah ke Fase 2) |
| `verify-kmi-abi.py` gagal pada Check 3 (`CONFIG_MODULE_SIG_PROTECT`) | Modul GKI terproteksi ikut masuk `vendor_boot`/`vendor_dlkm`/`odm_dlkm` atau ter-strip | Hapus dari daftar OOT; di Single `boot.img`, biarkan `stage-single-boot.py` menyalinnya utuh dari `system_dlkm` tanpa strip |
| Co-processor / HAL gagal diam-diam (GPU/VDEC/Gauge/Camera) walau modul termuat | Layout struct atau nomor ioctl berbeda antara tree OOT dan firmware/HAL stock | Bandingkan disassembly `.ko` stock terhadap `.ko` hasil build; tambahkan guard `IS_ENABLED(CONFIG_...)` dengan `static_assert` |
| Panel layar gelap saat boot walau `panel-*.ko` ada di `vendor_boot` | Urutan muat panel di `modules.load` tidak tepat atau timing/DSI command beda dari DTBO/stock | Pakai anchor DRM yang benar-benar ada di daftar target; bandingkan urutan muat dengan stock dan periksa log driver display |
