# SELinux dan pemuatan firmware X6871 pada Linux 6.18

| Kondisi | Tindakan |
|---|---|
| `6.18-lts` lokal dengan firmware Android 16 bawaan | [Periksa patch kernel](#patch-kernel). `setup.sh` menangani saat build. Partisi sistem dan vendor tetap utuh. |
| Kernel tanpa patch kompatibilitas | [Periksa policy Android](#patch-policy-android). Sesuaikan izin bila policy belum mendukung pemuatan firmware. |

**Dampak keamanan.** Patch kompatibilitas membuat kernel melewati pemeriksaan
SELinux `firmware_load` saat membaca firmware. Fallback loader juga lewat.
Policy yang mendefinisikan lalu menolak izin itu tidak mengubahnya.
Ingin pemeriksaan SELinux tetap jalan? Pakai kernel tanpa bypass dan policy
yang sesuai. Ubah policy saja tidak membatalkan patch kernel.

## Gejala

Linux 6.18 memeriksa izin `firmware_load` saat kernel membaca firmware.
Policy bawaan Android 16 X6871 belum mengenal izin ini. Akses ditolak,
log memuat baris berikut.

```text
loading /vendor/firmware/conninfra.cfg failed with error -13
avc: denied { firmware_load } ... scontext=u:r:kernel:s0 tcontext=u:object_r:connsys_vendor_file:s0
loading /vendor/firmware/mali_csffw.bin failed with error -13
loading /vendor/firmware/haptic_ram.bin failed with error -13
[MTK-WIFI] WIFI_write_on[E]: WMT turn on WIFI fail!
```

Firmware Mali gagal dimuat, SurfaceFlinger dan zygote berhenti berulang kali.
`hang_detect` lalu memicu reboot. `conninfra.cfg` tidak terbaca,
Wi-Fi dan Bluetooth bisa gagal menyala.

## Patch kernel

[setup.sh](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/setup.sh) menerapkan [patch kompatibilitas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/patches/common-6.18-selinux-firmware-load-compat.patch)
via `git am`. Hanya pada pin [overlay LTS](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/local_manifest-6.18-lts.xml).
Setelah [sinkronisasi](BUILD.md#sinkronisasi-pertama), periksa riwayat `common`.

```bash
cd "$HOME/x6871-6.18/ws"
KVER=6.18 "$HOME/x6871-kernel-manifest/setup.sh"
git -C common log --oneline -2
```

Patch mengubah `security/selinux/hooks.c` pada jalur `READING_FIRMWARE` dan
`LOADING_FIRMWARE`. Pemeriksaan modul, policy, kexec, sertifikat tetap berlaku.
Perubahan ikut ke kernel Single Boot dan `boot-lz4.img` build lokal.
Profil pembanding r13 tidak menerima patch ini.

## Patch policy Android

Pakai [patch policy X6871](https://github.com/ramabondanp/x6871-kernel-manifest/blob/257808676f48c0ecb1ee1e7bd3e106faeb567581/patches/selinux-x6871-6.18.patch) hanya bila
image bisa dibangun ulang dan ditandatangani dengan alat ROM yang sesuai.
Repo kernel ini tidak menyediakan alat itu. Cadangkan partisi yang akan diubah.
Jangan taruh CIL di `boot` atau `vendor_boot`.

| Berkas | Perubahan |
|---|---|
| `plat_sepolicy.cil` | Tambah izin `firmware_load` ke kelas `system`, bila belum ada. |
| `vendor_sepolicy.cil` | Beri domain `kernel` izin itu untuk `same_process_hal_file`, `vendor_file`, `connsys_vendor_file`. |
| `vendor_file_contexts` | Beri `/odm/firmware/haptic_ram.bin` label `same_process_hal_file`, seperti `mali_csffw.bin`. |

Salin berkas dari ekstraksi `system.img` dan `vendor.img` ke direktori kerja
baru. Sesuaikan kedua path dengan lokasi ekstraksi Anda.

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

Pilih **satu** prosedur. Dasar pilihannya: definisi kelas `system` pada policy platform.

**Izin belum ada**, seperti Android 16 bawaan X6871. Terapkan ketiga perubahan.

```bash
patch --dry-run -p1 < "$policy_patch" && patch -p1 < "$policy_patch"
```

**Izin sudah ada**, misalnya Android 17. Terapkan hanya bagian vendor.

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

Cocokkan definisi kelas, ketiga aturan izin, label dengan tabel di atas.
Platform belum mendefinisikan izin untuk vendor? `secilc` bisa gagal.

```text
Failed to resolve permission firmware_load
Failed to resolve allow statement at vendor_sepolicy.cil
```

Kembalikan berkas yang diubah ke lokasi asal. Bangun ulang image terkait
dan `precompiled_sepolicy`. Salinan di `odm/etc/selinux/` ikut bila ada.
Policy terkompilasi lama membuat perubahan CIL tidak berlaku.
Partisi `odm_dlkm` hanya berisi modul. Jangan nonaktifkan SELinux global.

## Pemeriksaan setelah boot

Dari shell perangkat, dengan akses log kernel, jalankan pemeriksaan berikut.

```bash
dmesg | grep -E 'mali_csffw|haptic_ram|conninfra\.cfg|avc.*firmware_load|WMT turn on|BT turn on'
```

Pastikan ketiga firmware tidak gagal lagi dengan `-13`. Proses grafis harus stabil.
Menelusuri regresi konektivitas? Pastikan `conninfra` aktif. Uji Wi-Fi, Bluetooth.
AVC [tranhalconfig](TRACKER.md#tranhalconfig) isu terpisah.

Policy `permissive kernel;` OrangeFox hanya berlaku di recovery.
Lihat [riwayat touch dan vibrator TWRP](BRINGUP-LOG.md#twrp-touch--vibrator-test12)
dan [status uji tiap image](STATUS.md).
