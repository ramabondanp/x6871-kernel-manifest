# Flash dan uji kernel X6871

**X6871 Linux 6.18**: pakai Single Boot untuk harian.
Cek [status uji tiap varian](../6.18/STATUS.md). Syarat eksperimen 7.3 ada di [syarat eksperimen 7.3](../7.3/PLAN.md).

## 1. Pilih jalur

| Jalur | Persiapan | Partisi yang diubah |
|---|---|---|
| Single Boot standar atau KernelSU | [Build dan verifikasi](BUILD.md#build-single-boot) | `boot` saja |
| Lima image: diagnosis atau pulih set lama | [Repack 5-image](BUILD.md#repack-5-image) | `boot`, `vendor_boot`, `system_dlkm`, `vendor_dlkm`, `odm_dlkm` |

[Single Boot](../6.18/SINGLE-BOOT.md) gabung kernel, modul boot, recovery, DLKM dalam satu image.
Partisi lain tetap dari set kompatibel. Sebelumnya pakai lima image? Cek partisi ditinggalkan cocok target.
Pindah ke Single Boot setelah cek itu.

## 2. Sebelum flash

- Bootloader wajib terbuka. `fastboot` wajib ada di komputer. Image hasil build tanpa tanda tangan.
  Cadangkan data. Siapkan [set pemulihan](#rollback).
- Cocokkan model dan [firmware bawaan](../../README.md#kompatibilitas-perangkat).
  DTB dan `dtbo.img` bawaan tetap. Jangan flash `dtbo`.
- Audit statis dan verifikasi KMI/ABI **8/8** pada modul kemasan wajib lulus.
  Single Boot: pakai `--verify` saat [pengemasan](BUILD.md#build-single-boot).
  Image tersalin? Cocokkan hash dengan `.buildinfo` atau keluaran skrip repack.
- Jangan campur image beda set build atau beda generasi KMI. Di `6.18-lts`, `setup.sh` pasang [patch SELinux](SELINUX-6.18.md).
  GKI tanpa patch? Cek dukungan policy sebelum boot.

## 3. Flash dan rollback

Selesaikan [pemeriksaan awal](#2-sebelum-flash) dulu. Masuk bootloader fastboot.
Cek identitas perangkat. Catat slot aktif. **Satu langkah gagal? Berhenti. Jangan reboot ke Android.**
**Pulihkan set benar dulu.**

```bash
fastboot devices
fastboot getvar current-slot
```

### Single Boot

Pilih satu image. KernelSU pakai berkas berakhiran `-kernelsu.img`.

```bash
image="$HOME/x6871-out/boot-single-6.18-lts-rama982.img"
fastboot flash boot "$image" && fastboot reboot
```

### Lima image

Kumpulkan lima berkas dalam satu direktori. LTS: ambil `boot-lz4.img` dan `system_dlkm.flatten.erofs.img` dari build GKI lokal sama.
Keduanya pakai kunci sementara sama. Tambah tiga berkas dari direktori `$out` hasil repack.
Jalan dari direktori set itu.

```bash
fastboot flash boot boot-lz4.img &&
fastboot flash vendor_boot vendor_boot.img &&
fastboot reboot fastboot &&
fastboot getvar is-userspace
```

Lanjut hanya bila `is-userspace` tunjuk `yes`. Tiga partisi logis berikut tulis dari fastbootd.

```bash
fastboot flash system_dlkm system_dlkm.flatten.erofs.img &&
fastboot flash vendor_dlkm vendor_dlkm.img &&
fastboot flash odm_dlkm odm_dlkm.img &&
fastboot reboot
```

### Rollback

Balik ke slot saat flash. Sesuaikan nama berkas dengan cadangan.

- **Hanya `boot` berubah.** Pulihkan `boot.img` cocok partisi lain dari bootloader fastboot.
  Dari direktori cadangan, jalan `fastboot flash boot boot.img && fastboot reboot`.
- **Set lima image berubah.** Ulang [urutan lima image](#lima-image) pakai satu set lengkap dari build sebelumnya atau firmware bawaan cocok.
  Pulihkan dua partisi fisik dan tiga partisi logis. Gagal di tengah flash pun jangan rollback parsial.

## 4. Verifikasi boot

Android wajib selesai boot. Jalan cek berikut di shell perangkat dengan akses log kernel.
Simpan `dmesg` lengkap sebelum log tergulung.

```sh
uname -r
getprop sys.boot_completed
lsmod
dmesg | grep -Ei 'Oops|panic|UBSAN|KCFI|Unknown symbol|disagrees about version|version magic'
```

Cocokkan rilis kernel dengan build. `sys.boot_completed=1` wajib. Selidiki tiap kegagalan modul.
Cek boot recovery juga. Catat hasil terpisah. **Single Boot** di Android: cek dua fase loader.

```sh
getprop vendor.all.modules.ready
dmesg | grep single_boot_modload
```

Harap nilai `1` dan `failed=0` di dua fase. Fase kedua jalan setelah firmware di `/vendor` ada.
Recovery: `modules.load.recovery` tidak boleh memuat `single_boot_dlkm.ko`.

## 5. Checklist regresi

Build, audit statis, verifikasi ABI, uji boot tetap wajib. Gangguan nyata muncul? Pakai baris subsistem terkait.
Catat build, varian, hash image, durasi uji, hasil teramati.

| Subsistem | Perintah cek | Lulus jika |
|---|---|---|
| Loader modul | `dmesg \| grep -E 'Unknown symbol\|disagrees about version\|version magic'` | Kosong |
| Storage/UFS | `dmesg \| grep -iE 'ufs\|scsi'` dan `ls /dev/block/by-name` | UFS terdeteksi, semua partisi ada, `/data` ter-mount |
| Layar dan AOD | Matikan dan nyalakan layar. Uji AOD. `dmesg \| grep -iE 'lcm_prepare\|panel_doze\|underrun'` | Resume normal. Mode 144/120/60/40 Hz jalan. AOD bersih, 0 underrun |
| Touch dan double-tap | `dmesg \| grep -iE 'goodix\|tran_touch'` | Touch normal. Double-tap picu `got valid gesture type 0xcc` |
| Pengisian dan USB | Cabut dan colok kabel. `dmesg \| grep -iE 'tran_extcon\|ssusb_set_mode\|online=.*type=\|pullup\|gadget RESET'` | Cabut: peran NONE. Colok: muncul `online=1, type=1`, `pullup D+`, `gadget RESET`. ADB dan MTP kembali |
| Fuel gauge | `dmesg` dari boot sampai charging selesai. Cari `X6871 fuelgauged ABI matched` dan `FG_DAEMON_CMD_SET_KERNEL_UISOC` | Persentase UI ikut naik. Catat persentase saat `DONE` (`0x07`). Lihat [PRETEST §70](../archive/6.12/PRETEST.md#70-uji-fuel-gauge-mt6375--kmi-7). |
| Audio | `dmesg \| grep -iE 'mt6895-afe\|fs15xx\|snd'` lalu uji speaker | Card terdaftar, PA aktif, tidak ada timeout IPI |
| Kamera dan video | Foto dan rekam video 1080p. Simpan. `dmesg \| grep -iE 'check_codec_id\|venc\|LARB7'` | `check_codec_id ipi id 1 is correct`, `slbc_request 1`, 0 fault `LARB7_PORT24` atau `mva=0x0` |
| OTP kamera | Uji S5KHM6SX dan GC32E1. Cek log HAL. | Catat operasi kamera dan pemakaian OTP terpisah. Kamera normal belum buktikan HAL tanpa fallback. Lihat [PRETEST §69](../archive/6.12/PRETEST.md#69-uji-kamera-dengan-port-otp--kmi-7). |
| Konektivitas | `dmesg \| grep -iE 'wlan\|wmt\|bt'` dan `ip link` | `wlan0` ada dan terhubung |
| Sensor dan thermal | `dmesg \| grep -iE 'thermal\|lvts\|sensorhub'` | Tidak ada trip panic |
| RTC dan PMIC | `dmesg \| grep -iE 'mt6685\|rtc\|spmi'` | RTC jalan. Tanpa error SPMI |
| Tombol | `getevent` | Volume dan power jalan |
| Sidik jari (FOD) | `ls -l /dev/goodix_fp` dan `cat /sys/kernel/tran_fp/vendor_name` dan `dmesg \| grep -iE 'tran_fp\|fp key finger\|notify fingerprint'` | `/dev/goodix_fp` ada, `vendor_name=goodix_opt_tee`, sentuh ikon FOD picu `fp key finger` (key `195`) |
| tkv | `/proc/tkv` | Ada, atau log `refusing to map` (aman) |
| tnek | `/dev/tnek` | Ada |
| LED AW22XXX | `dmesg` cari `aw22xxx_i2c_probe probe completed successfully!`. Cek `/sys/class/leds/aw22xxx*`. Coba efek dari UI | Catat probe dan efek terpisah. Node sysfs saja belum buktikan LED menyala. Lihat [PRETEST §71](../archive/6.12/PRETEST.md#71-uji-probe-aw22xxx--kmi-7). |
| Reboot dari TWRP | Reboot TWRP ke Android. Cek `dmesg \| grep -iE 'lcm_prepare\|panel\|underrun\|dsi'` | Boot normal. Tanpa layar setengah hijau/biru. Tanpa underrun |
| Stabilitas hang senyap | `uptime -p` dan `dmesg \| grep -E 'hang_detect\|HANG_KICK\|Internal error\|WARNING: CPU\|rcu_preempt'` | Tanpa hang atau panic selama durasi uji. Catat durasi, build, MD5. Uji lulus wajib sertakan durasi |
| Reboot dan suspend | Uji reboot dan suspend (`echo mem > /sys/power/state`) terpisah | Tanpa hang. Macet? Ikuti [diagnosis hang](#kalau-sistem-hang-tanpa-panic). |

### Uji USB cabut-colok

1. Boot dengan USB debugging aktif. Dari PC, `adb -d shell true` wajib berhasil. `-d` pilih perangkat USB.
2. Cabut sampai port jadi NONE. Colok lagi. Ulang minimal tiga kali. Jangan `stop/start adbd`. Jangan ubah mode USB.
   Tiap siklus wajib balik ke DEVICE, keluar `pullup D+` dan `gadget RESET`, lalu `adb -d shell true` berhasil.
3. Uji File Transfer (MTP), OTG, charger dinding terpisah. Charge-only tidak boleh ekspor fungsi data.
4. Port DEVICE tapi PC tidak kenal perangkat? Ambil `dmesg` dan `logcat -b all`. Banding status USB sebelum dan sesudah gagal.

   ```sh
   getprop sys.usb.config
   getprop sys.usb.state
   getprop sys.usb.ffs.ready
   cat /config/usb_gadget/g1/UDC
   cat /sys/class/udc/11201000.usb0/state
   ```

   `new device session without pullup (gadget bound=0)` artinya tanpa gadget aktif saat replug. Bedakan dengan gagal pullup saat gadget terikat. Lihat [PRETEST §65](../archive/6.12/PRETEST.md).

AVC `tranhalconfig` dan `audit_lost` ada di [diagnosis layanan vendor](../6.18/TRACKER.md#tranhalconfig).

## 6. Kalau boot gagal

1. Ambil `pstore` atau `ramoops` di `/sys/fs/pstore`. UART boleh bila ada. Simpan bukti dulu. Baru ganti image.
2. Cocokkan `uname -r` dan varian dengan build. Jalur lima image: cek ulang pasangan `boot` dan `system_dlkm`.
3. Cari `Unknown symbol`, `disagrees about version`, `no symbol version`.
   `CONFIG_MODVERSIONS` aktif: beda string rilis saja belum bukti tidak cocok. Cek generasi KMI, halaman, flag, simbol, CRC.
4. `/dev/block/by-name` hilang? Cek UFS dan `phy-mtk-ufs`. Layar gelap tapi ADB hidup? Cek panel, DTB, log DSI.
   Firmware gagal `-13`? Lihat [diagnosis SELinux](SELINUX-6.18.md).
5. [Pulihkan set yang sesuai](#rollback) dulu. Varian lain uji belakangan.

### Ketika modul gagal dimuat

Contoh ini gagal muat modul. Log kernel catat.

```text
init: Loading module /lib/modules/usb_dp_selector.ko with args ''
usb_dp_selector: Unknown symbol mtk_dp_SWInterruptSet (err -2)
init: Failed to insmod '/lib/modules/usb_dp_selector.ko' with args '': No such file or directory
init: Loaded 54 modules from /lib/modules
init: Failed to load kernel modules
init: InitFatalReboot: signal 6
reboot: Restarting system with command 'bootloader'
```

Di contoh ini, `modules.dep` hilang dependensi `usb_dp_selector` ke `mediatek_drm_v1.ko`. Berkas itu sediakan simbol `mtk_dp_*`.

`modinfo -F depends` bisa beri nama internal `mediatek-drm`. Berkasnya `mediatek_drm_v1.ko`.
Pakai `modules.dep` hasil `depmod` dari staging benar. Cek dari direktori `lib/modules`.

```bash
grep '^/lib/modules/usb_dp_selector.ko:' modules.dep
```

Baris itu wajib memuat `/lib/modules/mediatek_drm_v1.ko`. `Loaded N modules` kecil bisa artinya init berhenti di gagal pertama.

### Perbedaan dengan firmware bawaan

- [Audit historis 6.12](../archive/6.12/HANDOFF-HISTORY.md) hitung 20 **nama** hilang dari staging.
  Termasuk satu alias panel X6871. Nama lain tersedia. Nilai image uji pakai [komposisi build aktif](../6.18/STATUS.md#komposisi-dan-verifikasi).
- X6871 pakai stack UFS GKI/MTK. `mtk-socinfo.ko` ada di `kernel/` dan `extra/`? Staging recovery pilih salinan `kernel/`.
- Properti DT tak dikenal? Banding dengan driver aktif. Pantau probe `clk-common`, `tran_ldo`, `tran_usb_ctrl`. DT stock tetap.

### Kalau sistem hang tanpa panic

1. **Jangan tahan power lama.** `hang_detect` kirim kick tiap 3 detik. Timeout 300 detik. Tunggu minimal 5 menit. Deteksi butuh waktu tulis panic. Reset sebelum timeout: dump nihil.
2. Layar beku tapi `adb` respons? Ambil `dmesg`, `logcat -b all -d`, `/proc/<pid>/stack` sebelum reboot. Catat baris `hang_detect HANG_KICK` terakhir.
3. Reboot selesai? Ambil `/sys/fs/pstore` segera. Ring buffer `dmesg` cepat tergulung. `console-ramoops` simpan bagian akhir saja. Cek `ro.boot.bootreason`. `reboot_longkey` artinya reset manual.
4. Cek KE baru di `/data/vendor/aee_exp`. Kosong artinya tanpa dump.
5. Isolasi 6.18: uji `echo 0 > /sys/kernel/sched_proxy_exec/enable` (root). Pisahkan pengaruh fix proxy execution.

Hang tiap kejadian catat di [tracker 6.18](../6.18/TRACKER.md#hang-tanpa-panic).
