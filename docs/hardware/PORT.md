# Porting perangkat Transsion dari Linux 6.12 ke 6.18

**Untuk perangkat selain X6871, hanya profil 6.18-lts yang bisa dipakai saat ini.**
Profil itu sudah dibekukan. Pengembangan utama ada di 7.3, tetapi
alatnya masih dikunci untuk X6871. Lihat [yang harus dibuka di 7.3](#membawa-perangkat-ke-73).

Skrip 6.18 tidak lagi ada di cabang utama. Ambil dari
[commit `257808676f48`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/257808676f48c0ecb1ee1e7bd3e106faeb567581) dan pakai
salinannya sebagai `MANIFEST_DIR` di semua perintah berikut.

```bash
git worktree add ../x6871-manifest-6.18 257808676f48
export MANIFEST_DIR="$(cd ../x6871-manifest-6.18 && pwd)"
```

Tambahkan perangkat baru di salinan itu pada cabang sendiri.

Panduan ini untuk Infinix, TECNO, atau itel MediaTek. Kernel bawaannya harus
`android16-6.12`. Cek `modinfo -F vermagic` pada modul bawaan. Hasilnya harus
`6.12.*`. Di luar itu, berhenti.

Pakai [workspace 6.18](../archive/6.18/BUILD.md#sinkronisasi-pertama) dan cabang modul
dari manifest. Tambah target ke repo yang ada. Tulis `<device>` dan `<soc>`
dengan huruf kecil. Ganti contoh `x6871` dan `mt6895` dengan perangkat dan SoC target.

| Jalur | Kondisi | Urutan |
|---|---|---|
| A | `kernel/kleaf/soc/<soc>_modules.bzl` dan `devices/soc/<soc>/` sudah memuat keluarga target | Audit. Langsung ke fase 3 |
| B | SoC baru. Atau GPU, konektivitas, ISP, PMIC belum ada | Audit. Tambah lapisan SoC di fase 2. Lanjut ke fase 3 |

Baru MT6895 yang punya lapisan SoC, dan baru X6871 yang terdaftar.
SoC lain masuk jalur B.

## Kontrak lintas repositori

Ikuti [aturan kerja bersama](../../AGENTS.md). Pisah empat hal: kode dasar MTK,
keluarga SoC, fitur Transsion bersama, delta papan. Ikuti
[rancangan empat lapis](../archive/6.18/MULTI-DEVICE-PLAN.md#3-keputusan-arsitektur-final).
Tiap langkah punya syarat. Penuhi dulu, baru lanjut.

| Lapisan | Lokasi | Isi |
|---|---|---|
| MTK | `kernel/configs/mtk_6.18_oot.config` | Matikan salinan in-tree. Modul OOT yang menyediakan |
| SoC | `kernel/configs/soc/{Kconfig.<soc>,<soc>.config}` dan `kernel/kleaf/soc/<soc>_modules.bzl` | Opsi. Guard ABI. Modul keluarga SoC |
| Transsion | `kernel/configs/{Kconfig.transsion,transsion_common.config}` dan `kernel/kleaf/transsion_common_modules.bzl` | Opsi dan modul bersama. Lintas SoC |
| Papan | `kernel/configs/devices/{Kconfig.<device>,<device>.config}` dan `kernel/kleaf/devices/<device>_modules.bzl` | Opsi papan. Gabungan target runtime |
| Registrasi | `kernel/kleaf/devices/registry.bzl` | Peta `DEVICE_MODULES` untuk `TARGET_DEVICE` |
| Modul vendor | `mtkcam/`, `gpu/`, `connectivity/`, `met_drv_v3/` | Kamera, GPU, radio. Modul vendor lain |
| Manifest | `devices/soc/<soc>/` dan `devices/<device>/` | Modul bersama. Delta papan. `device.env`. Metadata DLKM |

Path `kernel/` berarti repo modul perangkat. Pakai [donor](REFERENCES.md)
hanya sebagai acuan porting. Cek perilaku perangkat dari DTB, DTBO,
modul, dan firmware stock target. Bahan referensi disimpan di luar repo.

## Fase 1 — Audit firmware bawaan

1. Siapkan `boot.img`, `vendor_boot.img`, `dtbo.img`, dekompilasi DTB
   dan DTBO, `vendor/build.prop`, `odm/etc/build.prop`. Catat fingerprint,
   SoC, KMI, panel, OIS, sensor proximity, dan koprosesor yang ada.
2. Catat ukuran partisi. Catat alamat muat kernel dan DTB. Sumbernya:
   metadata partisi, `unpack_bootimg`, bukti bootloader. Untuk
   [Single Boot](../archive/6.18/SINGLE-BOOT.md), ukur batas `boot.img` dan batas
   aman `Image` setelah dekompresi. Ukuran berkas stock saja tidak cukup.
   Biarkan `SINGLE_BOOT_SUPPORTED=0` bila satu batas belum diketahui.
3. Inventarisasi `.ko`, `modules.load`, `modules.load.recovery`, dan pemanggil
   di `init.*.rc`. Cakupan: `vendor_boot`, `vendor_dlkm`, `odm_dlkm`, `system_dlkm`.
   Kelompokkan modul: sudah diuji, ada tapi belum dikompilasi, perlu diport,
   dilewati dengan alasan. Cek juga alias dan modul gabungan.
4. Cocokkan node aktif setelah overlay. Itu panel, touch, audio, USB,
   daya, LED, haptic, NFC, sidik jari, kamera, sensorhub, koprosesor.
   Pakai [generator tabel DT](DT-MAPPING.md). Bandingkan alias
   modul dengan firmware bawaan. Node nonaktif, DTB, DTBO stock tetap dipertahankan.
5. Periksa offset `gpufreq_shared_status`, tabel codec, `tran_Q_diff`,
   `g_trans_sched_interface`, ioctl `camera_eeprom_v4l2`, dependensi
   `tran_audio_control`, simbol `sensorhub`. Catat guard ABI per SoC dan papan.
6. Tandai modul DLKM pengimpor `request_firmware*`. Masukkan ke
   `stage2-modules.txt` agar dimuat pada [Fase 2 loader](../archive/6.18/SINGLE-BOOT.md#urutan-pemuatan-modul). Modul yang dimuat lewat `.rc` masuk `ondemand-modules.txt`.

**Sebelum lanjut**, catat jalur A/B. Catat pemetaan driver aktif, selisih ABI,
kelayakan Single Boot. Untuk lima image, siapkan basis recovery dan satu set
rollback yang cocok untuk perangkat target.

## Fase 2 — Dukungan SoC baru

Jalur A melewati fase ini.

1. Tambah konfigurasi dan allowlist SoC sesuai tabel. Muat definisi Kconfig
   lewat `Kconfig.ext`. Cakup clock, pinctrl, scpsys, gpufreq, Mali, radio,
   AFE, ISP, USB, PMIC yang dipakai. Daftar dasarnya di `devices/soc/<soc>/`.
2. Baca [perubahan API kernel](../archive/6.18/API-AUDIT.md). Itu timer,
   DRM, vb2, callback `remove`. Cek semantik macro dan fungsi inline juga.
   Ekspos hanya header privat yang perlu, lewat `kernel/kleaf/ack_headers.bzl`.
3. Daftarkan profil minimum. Pakai nama target sebenarnya, `device.env`,
   fragment papan, subset allowlist SoC dan Transsion di registry.
   Bila mencakup `src-v4l2`, daftarkan profil sensor seperti fase 3.
   Jangan build baseline SoC generik. Jangan pakai identitas X6871 untuk perangkat lain.

**Sebelum lanjut**, jalankan [build profil](#build-profil) dan [audit statis](#audit-statis)
pada subset itu. Perbaiki error dan peringatan compiler baru. Baru lengkapi profil.

## Fase 3 — Profil dan driver papan

1. Buat atau lengkapi konfigurasi papan. Sertakan Kconfig dari `Kconfig.ext`.
   [Daftarkan allowlist perangkat](#registrasi-kleaf). Sesuaikan dependensi
   kondisional dengan `TARGET_DEVICE` dan `kernel_version`.
2. Untuk `src-v4l2`, daftarkan codename di `mtkcam/imgsensor/src-v4l2/sensor_profiles.bzl`.
   Pakai sensor bawaan target. Tiap subdriver wajib butuh satu registrasi
   dan sumber C yang cocok. Daftar kosong hanya bila subdriver wajib tidak ada.
   Kalibrasi kamera di `mtkcam/cam_cal/src_v4l2/custom/x6871_cam_cal.c` khusus
   X6871. Biarkan `CONFIG_TRAN_CAM_CAL_X6871` mati untuk perangkat lain. Tulis
   padanannya dari modul stock target.
3. Port satu subsistem per commit. Ekstensi papan di kode bersama pakai
   `IS_ENABLED(CONFIG_...)` dengan nilai awal `n`. Deklarasikan opsi di Kconfig.
   Hindari `-DCONFIG_*` di Bazel. Jaga layout struct dan ABI ioctl untuk HAL.
   Tulis hasil analisis driver kompleks sebelum mengubahnya.
4. Tambahkan [device.env](#profil-perangkat) dan [delta daftar modul](#urutan-modul)
   untuk `recovery-modules.txt`, `modules.load`, `modules.load.recovery`,
   `stage2-modules.txt`, `ondemand-modules.txt`, dan
   `dlkm/{vendor_dlkm,odm_dlkm}/modules.{txt,load}`.
5. Ambil `dlkm/config/*_fs_config`, `*_file_contexts`, `etc/`, UUID, ukuran
   partisi dari perangkat target. Fingerprint dan versi Android pada properti
   AVB masih ditulis tetap di [skrip DLKM](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/tools/repack/repack-dlkm-latest.sh).
   Nilainya dari X6871 155. Opsi `--device` tidak mengubahnya, jadi sesuaikan
   skrip sebelum repack.

### Build profil

Jalankan [cek kontrak lintas repo](../archive/6.18/BUILD.md#cek-kontrak-lintas-repo-sebelum-build).
Fase 3–4 pakai satu sesi Bash. Isi variabel di bawah dengan codename terdaftar
dan path absolut. Satu perintah gagal, berhenti.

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

Periksa `.config` akhir. Periksa simbol dan driver kritis pada `.ko` hasil build.
Opsi hilang? Periksa `depends on` dan urutan fragment. Sertakan
`ko_deps` untuk tiap penyedia simbol pada build DDK.

### Membandingkan modul dengan stock

Pilih pasangan berkas yang fungsinya sama. Bandingkan fungsi global,
simbol impor, alias DT. Ekspor kernel dicek lewat `__ksymtab` atau
`Module.symvers`. Nama fungsi global saja tidak cukup.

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

Periksa relokasi, offset, jalur panggilan dengan `llvm-objdump -d`.
Modul gabungan: cari `<module>-objs` di Makefile. Verifikasi offset
dari biner. Tambahkan `static_assert` untuk layout bergantung ABI.

Bandingkan juga isi tabel data seperti `<soc>_*_driver_data`. Kode yang sama
bisa berperilaku lain karena satu angka. Contohnya batas VFP di
[DISP-012](../7.3/subsystems/display.md#disp-012). Cari alamat dan ukuran
dengan `llvm-nm -S`, lalu baca isi dengan `llvm-objdump -s` dan relokasinya
dengan `llvm-objdump -r`. Offset bisa bergeser bila struct berbeda. Cocokkan
field sebelum menyimpulkan ada selisih.

**Sebelum repack final**, tuntaskan build tanpa peringatan baru. Commit perubahan
modul. Jalankan `checkpatch.pl`. Pastikan kedua repo modul bersih.

## Fase 4 — Pengemasan dan verifikasi

Pertahankan `DEVICE`, `OUT_DIR`, pin dari build modul. Bangun GKI lokal
dari workspace itu. Untuk [pembanding r13](../archive/6.18/BUILD.md#pembanding-r13),
pakai pasangan image resmi yang cocok.

```bash
cd "$WS"
"$MANIFEST_DIR/build.sh" gki
```

### Single Boot

Hanya bila `SINGLE_BOOT_SUPPORTED=1`. Verifier memakai
`--strict-vermagic` dan staging hasil pengemasan target.

```bash
"$MANIFEST_DIR/tools/build-single-boot.sh" \
  --device "$DEVICE" --ws "$WS" --out-dir "$OUT_DIR" \
  --work-dir "$IMAGE_OUT/single-boot-work" \
  --out "$IMAGE_OUT/boot-single-${PROFILE}-${DEVICE}.img" --verify
```

### Lima image

Perangkat tanpa Single Boot pakai [packer](../archive/6.18/BUILD.md#setup-patch-zstd-untuk-android_boot_image_editor)
dengan basis recovery **target** yang sudah diekstrak. Pilih `STAGING` dari
`lib/modules/6.18.*` build `user` perangkat ini, di bawah `OUT_DIR`.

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

Tiga hasil repack dipasangkan dengan `boot-lz4.img` dan
`system_dlkm.flatten.erofs.img` dari satu build GKI lokal.

### Audit statis

Pakai `vmlinux` dan staging modul dari satu build `user`. Berlaku juga
untuk subset fase 2. Untuk [Single Boot](../archive/6.18/BUILD.md#verifikasi-sebelum-flash), ulangi
pemindaian dengan `out_single/vmlinux` dan `stage/rd/lib/modules`
di bawah `$IMAGE_OUT/single-boot-work`.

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
  manual, termasuk wrapper registrasi privat.
- [ ] Verifier KMI/ABI lulus 8/8 pada modul yang dikemas. Periksa commit
  di `.buildinfo`, `kernel_dirty_files=0`, kebersihan repo vendor.
- [ ] Single Boot: cocokkan `vmlinux.symvers` dan sertifikat X.509
  dengan Kleaf. Periksa AVB, ukuran partisi, batas dekompresi.
- [ ] Lima image: periksa DTB, bootconfig, ramdisk recovery,
  AVB hashtree, kesesuaian semua image dengan profil target.
- [ ] Regresi X6871: ulangi [uji urutan](../archive/6.18/BUILD.md#uji-urutan-daftar-modul-x6871),
  build, pengemasan, verifikasi ABI 8/8 dengan output terpisah.
  Daftar di `devices/` pada cabang utama kini hanya dipakai 7.3.
  Uji 7.3 bila mengubahnya.

## Fase 5 — Boot dan pemulihan

1. Pastikan bootloader terbuka. Cadangkan data. Catat slot aktif bila A/B.
   Periksa nama dan ukuran partisi target. Sesuaikan [urutan flash dan rollback X6871](../archive/6.18/FLASH-AND-TEST.md#3-flash-dan-rollback) dengan perangkat.
   Flash gagal? Pulihkan set yang cocok sebelum reboot Android.
2. Uji boot recovery dan Android terpisah. Periksa layar, touch,
   rilis kernel, log modul. Ikuti [pemeriksaan boot](../archive/6.18/FLASH-AND-TEST.md#4-verifikasi-boot).
   Indikator loader dua fase hanya untuk Single Boot.
3. Ada gangguan? Jalankan [uji regresi terkait](../archive/6.18/FLASH-AND-TEST.md#5-checklist-regresi)
   sesuai hardware target. Catat bukti log, commit, hash image,
   skenario yang belum diuji.

## Membawa perangkat ke 7.3

Hasil audit fase 1 tetap berlaku. Cabang modul `x6871-android18-7.3` memakai
empat lapis yang sama dengan nama fragment `mtk_7.3_oot.config`. Kunci
X6871 berikut harus dibuka lebih dulu di [profil 7.3](../../profiles/7.3/README.md).

| Bagian | Kunci sekarang |
|---|---|
| [profile.env](../../profiles/7.3/profile.env) | Menolak `DEVICE` selain `x6871`. Selalu membaca `devices/x6871/device.env`. |
| [firmware.env](../../profiles/7.3/firmware.env) | Hanya memuat target 165SP09 |
| Daftar modul | Skrip staging dan verifier membaca `devices/x6871/` dan `profiles/7.3/devices/x6871/dlkm/` langsung |
| [verify-full.py](../../profiles/7.3/tools/build/verify-full.py), [objects.py](../../profiles/7.3/tools/build/objects.py) | Mewajibkan penyedia milik X6871: Mali MT6895, GPS, regulator MT6363, `mtk-socinfo` dan `ffa_v11` |
| Nama rilis | Berasal dari `DEVICE` dan `LOCALVERSION_SUFFIX` di `device.env` |
| ABI lokal | Daftar izin hanya ada di `profiles/7.3/abi/x6871/` |
| Pengemasan | Hanya Single Boot. [Jalur lima image ditunda](../7.3/PLAN.md). |

Selain itu, periksa perbedaan berikut dari 6.18.

- `task_turbo`, `vip_engine`, `hiber` dan `mtk-vcodec-sys-api` pindah dari
  lapisan MT6895 ke papan X6871. Perangkat MT6895 lain harus mendaftarkannya
  sendiri bila perlu.
- `cfg80211`, `mac80211`, `zram` dan `zsmalloc` menjadi modul GKI terproteksi.
  Ambil dari `system_dlkm`, jangan dari `vendor_dlkm` atau `odm_dlkm`.
- Sesuaikan driver baru dengan [perubahan API 6.19 sampai 7.3](../archive/7.3/PORTING-ANALYSIS.md#2-delta-permanen-api-upstream-linux-619--73-pada-modul-oot).
  Catatan itu dari awal porting. Periksa lagi di pin `common` aktif.

Ikuti [panduan build](../7.3/build/README.md) dan [kontrak ABI](../7.3/ABI.md)
7.3. Contoh perintah di dokumen ini tidak berlaku di sana. Setelah membuka
kunci, ulangi build, audit dan boot X6871 pada 7.3.

## Template

### Profil perangkat

Baris `OVERLAYS` di bawah pakai `entry_level_legacy.config` sebagai
contoh keluarga MT6895. Jalur B: pilih overlay dasar sesuai SoC target.
Fragment legacy hanya bila target memerlukannya.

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

Tambahkan `BOOT_SIZE_MIB` dan `MAX_IMAGE_MIB` dari audit Fase 1
sebelum Single Boot diaktifkan. Acuan: [profil X6871 6.18](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/devices/x6871/device.env).
Kedua batas pakai hasil pengukuran target.

### Urutan modul

Contoh X6871. Pilih anchor dan panel sesuai perangkat target.

```text
# SPDX-License-Identifier: GPL-2.0-only
@include ../soc/mt6895/modules.load
@before mediatek_drm_v1.ko panel-rm69220-vdo-x6871.ko
```

Parser menolak `@before` dan `@after` bila anchor belum ada saat direktif
diproses. Cek daftar hasil ekspansi. Urutannya harus benar.

[Parser daftar modul](../../tools/module_list.py) mendukung empat direktif:

- `@include <relpath>` — memuat daftar lain, relatif terhadap file saat ini
- `@before <anchor.ko> <module.ko>` — sisipkan modul tepat sebelum `<anchor.ko>`
- `@after <anchor.ko> <module.ko>` — sisipkan modul tepat sesudah `<anchor.ko>`
- `-<module.ko>` — hapus semua entri sebelumnya dengan nama berkas sama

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

Tambahkan perangkat di `kernel/kleaf/devices/registry.bzl`. Jangan hapus
`load()` atau entri perangkat yang sudah ada.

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
Ikuti docs/hardware/PORT.md dan AGENTS.md untuk memulai Fase 1 (audit dump stock saja,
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
| `fatal error: '...' file not found` untuk header privat kernel | Kleaf belum mengekspos header. Atau `-I$(srctree)/...` kurang | Cek `common`. Ekspos hanya header yang perlu di `ack_headers.bzl` |
| Modul gagal `-ENOENT` (`-2`) saat `request_firmware*()` di Single `boot.img` | Modul termuat di Fase 1 loader sebelum `/vendor` ter-mount | Masukkan `.ko` ke `devices/<device>/stage2-modules.txt`. Modul yang bergantung padanya ikut pindah ke Fase 2 loader otomatis |
| `verify-kmi-abi.py` gagal pada Check 3 (`CONFIG_MODULE_SIG_PROTECT`) | Modul GKI terproteksi ikut ke `vendor_boot`/`vendor_dlkm`/`odm_dlkm`. Atau ter-strip | Hapus dari daftar OOT. Single `boot.img`: biarkan `stage-single-boot.py` menyalin utuh dari `system_dlkm`, tanpa strip |
| Co-processor / HAL gagal diam-diam (GPU/VDEC/Gauge/Camera) walau modul termuat | Layout struct atau nomor ioctl beda antara tree OOT dan firmware/HAL stock | Bandingkan disassembly `.ko` stock dengan `.ko` hasil build. Tambahkan guard `IS_ENABLED(CONFIG_...)` dengan `static_assert` |
| Panel layar gelap saat boot walau `panel-*.ko` ada di `vendor_boot` | Urutan muat panel di `modules.load` salah. Atau timing/command DSI beda dari DTBO/stock | Pakai anchor DRM yang ada di daftar target. Bandingkan urutan muat dengan stock. Periksa log driver display |
| Laju layar atau perilaku lain meleset walau tidak ada error | Batas atau opsi di tabel data driver beda dari stock | Bandingkan [isi tabel data](#membandingkan-modul-dengan-stock) |
