# SELinux dan pemuatan firmware X6871 pada Linux 6.18

| Kondisi | Tindakan |
|---|---|
| `6.18-lts` lokal dengan firmware Android 16 bawaan | [Periksa patch kernel](#patch-kernel). `setup.sh` menanganinya saat build. Partisi sistem dan vendor tetap utuh. |
| Kernel tanpa patch kompatibilitas | [Periksa policy Android](#patch-policy-android). Sesuaikan izin jika policy belum mendukung pemuatan firmware. |

**Dampak keamanan.** Kernel dengan patch kompatibilitas melewati pemeriksaan
SELinux `firmware_load` saat membaca firmware, termasuk melalui fallback loader.
Ini juga berlaku bila policy mendefinisikan izin tersebut dan menolaknya.
Untuk mempertahankan pemeriksaan SELinux, gunakan kernel tanpa bypass dan
policy yang sesuai. Mengubah policy saja tidak membatalkan patch kernel.

## Gejala

Linux 6.18 memeriksa izin `firmware_load` ketika kernel membaca firmware.
Policy bawaan Android 16 pada X6871 belum mengenal izin ini. Jika akses
ditolak, log dapat memuat baris berikut.

```text
loading /vendor/firmware/conninfra.cfg failed with error -13
avc: denied { firmware_load } ... scontext=u:r:kernel:s0 tcontext=u:object_r:connsys_vendor_file:s0
loading /vendor/firmware/mali_csffw.bin failed with error -13
loading /vendor/firmware/haptic_ram.bin failed with error -13
[MTK-WIFI] WIFI_write_on[E]: WMT turn on WIFI fail!
```

Kegagalan memuat firmware Mali dapat membuat SurfaceFlinger dan zygote
berulang kali berhenti hingga `hang_detect` memicu reboot. Jika `conninfra.cfg`
tidak terbaca, Wi-Fi dan Bluetooth bisa gagal menyala.

## Patch kernel

[setup.sh](../../setup.sh) menerapkan [patch kompatibilitas](../../patches/common-6.18-selinux-firmware-load-compat.patch)
melalui `git am` hanya pada pin [overlay LTS](../../local_manifest-6.18-lts.xml).
Setelah [sinkronisasi](BUILD.md#sinkronisasi-pertama), periksa riwayat `common`.

```bash
cd "$HOME/x6871-6.18/ws"
KVER=6.18 "$HOME/x6871-kernel-manifest/setup.sh"
git -C common log --oneline -2
```

Patch mengubah `security/selinux/hooks.c` pada jalur `READING_FIRMWARE` dan
`LOADING_FIRMWARE`. Pemeriksaan untuk modul, policy, kexec dan sertifikat
tetap berlaku. Perubahan ikut dalam kernel Single Boot maupun `boot-lz4.img`
hasil build lokal. Profil pembanding r13 tidak menerima patch ini.

## Patch policy Android

Gunakan [patch policy X6871](../../patches/selinux-x6871-6.18.patch) hanya
jika dapat membangun ulang dan menandatangani image dengan alat ROM yang
sesuai. Repo kernel ini tidak menyediakan alat tersebut. Simpan cadangan
partisi yang akan diubah. Jangan menaruh CIL di `boot` atau `vendor_boot`.

| Berkas | Perubahan |
|---|---|
| `plat_sepolicy.cil` | Menambah izin `firmware_load` ke kelas `system` jika belum ada. |
| `vendor_sepolicy.cil` | Memberi domain `kernel` izin tersebut untuk `same_process_hal_file`, `vendor_file` dan `connsys_vendor_file`. |
| `vendor_file_contexts` | Memberi `/odm/firmware/haptic_ram.bin` label `same_process_hal_file` seperti `mali_csffw.bin`. |

Salin berkas dari ekstraksi `system.img` dan `vendor.img` ke direktori kerja
baru. Sesuaikan kedua path dengan lokasi ekstraksi.

```bash
SYSTEM_EXTRACT="/path/ke/extract-system"
VENDOR_EXTRACT="/path/ke/extract-vendor"
policy_patch="$HOME/x6871-kernel-manifest/patches/selinux-x6871-6.18.patch"
mkdir -p "$HOME/tmp"
cd "$(mktemp -d "$HOME/tmp/selinux-x6871.XXXXXXXX")"
cp "$SYSTEM_EXTRACT/system/system/etc/selinux/plat_sepolicy.cil" .
cp "$VENDOR_EXTRACT/vendor/etc/selinux/vendor_sepolicy.cil" .
cp "$VENDOR_EXTRACT/vendor/etc/selinux/vendor_file_contexts" .
grep '^(class system ' plat_sepolicy.cil
```

Pilih **satu** prosedur berdasarkan definisi kelas `system` pada policy platform.

**Izin belum ada**, seperti pada Android 16 bawaan X6871. Terapkan ketiga perubahan.

```bash
patch --dry-run -p1 < "$policy_patch" && patch -p1 < "$policy_patch"
```

**Izin sudah ada**, misalnya pada Android 17. Terapkan hanya bagian vendor.

```bash
git apply --check --include='*vendor_*' "$policy_patch" &&
git apply --include='*vendor_*' "$policy_patch"
```

### Verifikasi policy

```bash
grep '^(class system ' plat_sepolicy.cil | grep firmware_load
grep '^(allow kernel .*firmware_load' vendor_sepolicy.cil
grep -F '/odm/firmware/haptic_ram.bin' vendor_file_contexts
```

Cocokkan definisi kelas, ketiga aturan izin dan label dengan tabel di atas.
Jika platform belum mendefinisikan izin yang dipakai vendor, `secilc` dapat gagal.

```text
Failed to resolve permission firmware_load
Failed to resolve allow statement at vendor_sepolicy.cil
```

Kembalikan berkas yang diubah ke lokasi asal. Bangun ulang image terkait
dan `precompiled_sepolicy`, termasuk salinan di `odm/etc/selinux/` bila ada.
Policy terkompilasi lama dapat membuat perubahan CIL tidak berlaku.
Partisi `odm_dlkm` hanya berisi modul. Jangan menonaktifkan SELinux secara global.

## Pemeriksaan setelah boot

Dari shell perangkat dengan akses log kernel, jalankan pemeriksaan berikut.

```bash
dmesg | grep -E 'mali_csffw|haptic_ram|conninfra\.cfg|avc.*firmware_load|WMT turn on|BT turn on'
```

Pastikan ketiga firmware tidak lagi gagal dengan `-13` dan proses grafis
stabil. Jika menelusuri regresi konektivitas, pastikan `conninfra` aktif
dan uji Wi-Fi serta Bluetooth. AVC [tranhalconfig](../6.18/TRACKER.md#55-tranhalconfig--userspacesepolicy)
merupakan isu terpisah.

Policy `permissive kernel;` pada OrangeFox hanya berlaku di recovery.
Lihat [riwayat touch dan vibrator TWRP](../archive/6.18/BRINGUP-LOG.md#twrp-touch--vibrator-test12)
dan [status uji tiap image](../6.18/STATUS.md).
