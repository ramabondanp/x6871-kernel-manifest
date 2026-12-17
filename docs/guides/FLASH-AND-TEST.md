# Flash dan uji kernel X6871

Untuk **X6871 dengan Linux 6.18**, pilih Single Boot untuk pemakaian harian.
Lihat [status uji tiap varian](../6.18/STATUS.md) atau [syarat eksperimen 7.3](../7.3/PLAN.md).

## 1. Pilih jalur

| Jalur | Persiapan | Partisi yang diubah |
|---|---|---|
| Single Boot standar atau KernelSU | [Build dan verifikasi](BUILD.md#build-single-boot) | `boot` saja |
| Lima image untuk diagnosis atau pemulihan set lama | [Repack 5-image](BUILD.md#repack-5-image) | `boot`, `vendor_boot`, `system_dlkm`, `vendor_dlkm` dan `odm_dlkm` |

[Single Boot](../6.18/SINGLE-BOOT-PLAN.md) menggabungkan kernel dan modul boot,
recovery serta DLKM dalam satu image. Pertahankan partisi lainnya dari set
yang kompatibel. Jika sebelumnya memasang lima image, pastikan partisi yang
ditinggalkan sesuai dengan target sebelum beralih ke Single Boot.

## 2. Sebelum flash

- Pastikan bootloader terbuka dan `fastboot` tersedia di komputer. Image hasil
  build tidak ditandatangani. Cadangkan data dan siapkan [set pemulihan](#rollback).
- Cocokkan model dan [firmware bawaan](../../README.md#kompatibilitas-perangkat).
  Pertahankan DTB dan `dtbo.img` bawaan. Jangan flash `dtbo`.
- Pastikan audit statis dan verifikasi KMI/ABI **8/8** pada modul yang dikemas
  lulus. Untuk Single Boot gunakan `--verify` saat [pengemasan](BUILD.md#build-single-boot).
  Setelah menyalin image, cocokkan hash dengan `.buildinfo` atau keluaran skrip repack.
- Jangan mencampur image dari set build atau generasi KMI berbeda. Pada
  `6.18-lts`, `setup.sh` memasang [patch SELinux](SELINUX-6.18.md).
  Untuk GKI tanpa patch, periksa dukungan policy sebelum boot.

## 3. Flash dan rollback

Selesaikan [pemeriksaan awal](#2-sebelum-flash), lalu masuk ke bootloader fastboot.
Periksa identitas perangkat dan catat slot aktif. **Jika satu langkah gagal,
hentikan proses dan jangan reboot ke Android sampai set yang benar dipulihkan.**

```bash
fastboot devices
fastboot getvar current-slot
```

### Single Boot

Pilih satu image. Untuk KernelSU, gunakan berkas berakhiran `-kernelsu.img`.

```bash
image="$HOME/x6871-out/boot-single-6.18-lts-rama982.img"
fastboot flash boot "$image" && fastboot reboot
```

### Lima image

Kumpulkan kelima berkas dalam satu direktori. Untuk LTS, ambil `boot-lz4.img`
dan `system_dlkm.flatten.erofs.img` dari build GKI lokal yang sama karena
keduanya berbagi kunci sementara. Tambahkan tiga berkas dari direktori
`$out` hasil repack. Jalankan dari direktori set itu.

```bash
fastboot flash boot boot-lz4.img &&
fastboot flash vendor_boot vendor_boot.img &&
fastboot reboot fastboot &&
fastboot getvar is-userspace
```

Lanjutkan hanya jika `is-userspace` menunjukkan `yes`. Ketiga partisi
logis berikut harus ditulis dari fastbootd.

```bash
fastboot flash system_dlkm system_dlkm.flatten.erofs.img &&
fastboot flash vendor_dlkm vendor_dlkm.img &&
fastboot flash odm_dlkm odm_dlkm.img &&
fastboot reboot
```

### Rollback

Kembali ke slot yang dipakai saat flash dan sesuaikan nama berkas dengan cadangan.

- **Hanya `boot` berubah.** Pulihkan `boot.img` yang cocok dengan partisi lain
  dari bootloader fastboot. Dari direktori cadangan, jalankan
  `fastboot flash boot boot.img && fastboot reboot`.
- **Set lima image berubah.** Ulangi [urutan lima image](#lima-image) dengan
  satu set lengkap dari build sebelumnya atau firmware bawaan yang sesuai.
  Pulihkan kedua partisi fisik dan ketiga partisi logis. Jangan melakukan
  rollback parsial meskipun kegagalan terjadi di tengah proses flash.

## 4. Verifikasi boot

Pastikan Android selesai boot. Jalankan pemeriksaan berikut di shell perangkat
dengan akses log kernel. Simpan `dmesg` lengkap sebelum log tergulung.

```sh
uname -r
getprop sys.boot_completed
lsmod
dmesg | grep -Ei 'Oops|panic|UBSAN|KCFI|Unknown symbol|disagrees about version|version magic'
```

Cocokkan rilis kernel dengan build, pastikan `sys.boot_completed=1` dan
selidiki setiap kegagalan modul. Periksa juga boot recovery dan catat
hasilnya terpisah. Untuk **Single Boot** di Android, periksa kedua fase loader.

```sh
getprop vendor.all.modules.ready
dmesg | grep single_boot_modload
```

Harapkan nilai `1` dan `failed=0` pada kedua fase. Fase kedua berjalan
setelah firmware di `/vendor` tersedia. Di recovery, daftar
`modules.load.recovery` tidak boleh memuat `single_boot_dlkm.ko`.

## 5. Checklist regresi

Build, audit statis, verifikasi ABI dan uji boot tetap wajib. Saat muncul
gangguan nyata, gunakan baris subsistem terkait. Catat build, varian,
hash image, durasi uji dan hasil yang benar-benar diamati.

| Subsistem | Perintah cek | Lulus jika |
|---|---|---|
| Loader modul | `dmesg \| grep -E 'Unknown symbol\|disagrees about version\|version magic'` | Kosong |
| Storage/UFS | `dmesg \| grep -iE 'ufs\|scsi'` dan `ls /dev/block/by-name` | UFS terdeteksi, semua partisi ada, `/data` ter-mount |
| Layar dan AOD | Matikan lalu nyalakan layar, uji AOD. `dmesg \| grep -iE 'lcm_prepare\|panel_doze\|underrun'` | Resume normal, mode 144/120/60/40 Hz dan AOD bersih, 0 underrun |
| Touch dan double-tap | `dmesg \| grep -iE 'goodix\|tran_touch'` | Touch normal. Double-tap memicu `got valid gesture type 0xcc` |
| Pengisian dan USB | Cabut dan colok kabel. `dmesg \| grep -iE 'tran_extcon\|ssusb_set_mode\|online=.*type=\|pullup\|gadget RESET'` | Saat dicabut, peran menjadi NONE. Saat dicolok, muncul `online=1, type=1`, `pullup D+`, `gadget RESET`. ADB dan MTP kembali. |
| Fuel gauge | `dmesg` dari boot sampai pengisian selesai. Cari `X6871 fuelgauged ABI matched` dan `FG_DAEMON_CMD_SET_KERNEL_UISOC` | UI persentase ikut naik. Catat persentase saat `DONE` (`0x07`). Lihat [PRETEST §70](../archive/6.12/PRETEST.md#70-uji-fuel-gauge-mt6375--kmi-7). |
| Audio | `dmesg \| grep -iE 'mt6895-afe\|fs15xx\|snd'` lalu uji speaker | Card terdaftar, PA aktif, tidak ada timeout IPI |
| Kamera dan video | Foto dan rekam video 1080p, lalu simpan. `dmesg \| grep -iE 'check_codec_id\|venc\|LARB7'` | `check_codec_id ipi id 1 is correct`, `slbc_request 1`, 0 fault `LARB7_PORT24` atau `mva=0x0` |
| OTP kamera | Uji S5KHM6SX dan GC32E1, lalu cek log HAL | Catat operasi kamera dan pemakaian OTP secara terpisah. Kamera normal belum membuktikan HAL tidak memakai fallback. Lihat [PRETEST §69](../archive/6.12/PRETEST.md#69-uji-kamera-dengan-port-otp--kmi-7). |
| Konektivitas | `dmesg \| grep -iE 'wlan\|wmt\|bt'` dan `ip link` | `wlan0` ada dan tersambung |
| Sensor dan thermal | `dmesg \| grep -iE 'thermal\|lvts\|sensorhub'` | Tidak ada trip panic |
| RTC dan PMIC | `dmesg \| grep -iE 'mt6685\|rtc\|spmi'` | RTC jalan, tidak ada error SPMI |
| Tombol | `getevent` | Volume dan power berfungsi |
| Sidik jari (FOD) | `ls -l /dev/goodix_fp` dan `cat /sys/kernel/tran_fp/vendor_name` dan `dmesg \| grep -iE 'tran_fp\|fp key finger\|notify fingerprint'` | `/dev/goodix_fp` ada, `vendor_name=goodix_opt_tee`, sentuh ikon FOD memicu `fp key finger` (key `195`) |
| tkv | `/proc/tkv` | Ada, atau log `refusing to map` (aman) |
| tnek | `/dev/tnek` | Ada |
| LED AW22XXX | `dmesg` untuk `aw22xxx_i2c_probe probe completed successfully!` lalu cek `/sys/class/leds/aw22xxx*` dan coba efek dari UI | Catat probe dan efeknya secara terpisah. Node sysfs saja tidak membuktikan LED menyala. Lihat [PRETEST §71](../archive/6.12/PRETEST.md#71-uji-probe-aw22xxx--kmi-7). |
| Reboot dari TWRP | Reboot dari TWRP ke Android, lalu cek `dmesg \| grep -iE 'lcm_prepare\|panel\|underrun\|dsi'` | Boot normal. Layar tidak setengah hijau/biru dan tidak ada underrun. |
| Stabilitas hang senyap | `uptime -p` dan `dmesg \| grep -E 'hang_detect\|HANG_KICK\|Internal error\|WARNING: CPU\|rcu_preempt'` | Tidak hang atau panic selama durasi uji. Catat durasi, build dan MD5. Sertakan durasi untuk menyatakan uji lulus. |
| Reboot dan suspend | Uji reboot dan suspend (`echo mem > /sys/power/state`) secara terpisah | Tidak hang. Jika macet, ikuti [diagnosis hang](#kalau-sistem-hang-tanpa-panic). |

### Uji USB cabut-colok

1. Boot dengan USB debugging aktif. Pastikan `adb -d shell true` berhasil dari PC. Opsi `-d` memilih perangkat USB.
2. Cabut sampai port berubah ke NONE, lalu colok lagi. Ulangi minimal tiga kali tanpa `stop/start adbd` atau mengubah mode USB. Setiap siklus harus kembali ke DEVICE, mengeluarkan `pullup D+` dan `gadget RESET`, lalu `adb -d shell true` berhasil.
3. Uji File Transfer (MTP), OTG, dan charger dinding secara terpisah. Mode charge-only tidak boleh mengekspor fungsi data.
4. Jika port DEVICE tetapi PC tidak mengenali perangkat, ambil `dmesg` dan `logcat -b all`. Bandingkan status USB sebelum dan sesudah kegagalan.

   ```sh
   getprop sys.usb.config
   getprop sys.usb.state
   getprop sys.usb.ffs.ready
   cat /config/usb_gadget/g1/UDC
   cat /sys/class/udc/11201000.usb0/state
   ```

   Pesan `new device session without pullup (gadget bound=0)` berarti tidak ada gadget aktif saat replug. Lihat [PRETEST §65](../archive/6.12/PRETEST.md) untuk membedakan dengan kegagalan pullup saat gadget masih terikat.

Untuk AVC `tranhalconfig` dan `audit_lost`, lihat [tracker §5.5](../6.18/TRACKER.md#55-tranhalconfig--userspacesepolicy).

## 6. Kalau boot gagal

1. Ambil `pstore` atau `ramoops` di `/sys/fs/pstore`, atau gunakan UART jika
   tersedia. Simpan bukti sebelum mengganti image.
2. Cocokkan `uname -r` dan varian dengan build. Pada jalur lima image,
   periksa kembali pasangan `boot` dan `system_dlkm`.
3. Cari `Unknown symbol`, `disagrees about version` atau `no symbol version`.
   Dengan `CONFIG_MODVERSIONS`, beda string rilis saja belum membuktikan
   ketidakcocokan. Periksa generasi KMI, halaman, flag, simbol dan CRC.
4. Jika `/dev/block/by-name` hilang, cek UFS dan `phy-mtk-ufs`. Jika layar
   gelap tetapi ADB hidup, periksa panel, DTB dan log DSI. Untuk kegagalan
   firmware `-13`, lihat [diagnosis SELinux](SELINUX-6.18.md).
5. [Pulihkan set yang sesuai](#rollback) sebelum menguji varian lain.

### Ketika modul gagal dimuat

Contoh berikut menunjukkan kegagalan pemuatan modul yang tercatat di log kernel.

```text
init: Loading module /lib/modules/usb_dp_selector.ko with args ''
usb_dp_selector: Unknown symbol mtk_dp_SWInterruptSet (err -2)
init: Failed to insmod '/lib/modules/usb_dp_selector.ko' with args '': No such file or directory
init: Loaded 54 modules from /lib/modules
init: Failed to load kernel modules
init: InitFatalReboot: signal 6
reboot: Restarting system with command 'bootloader'
```

Pada contoh ini, `modules.dep` kehilangan dependensi `usb_dp_selector` pada `mediatek_drm_v1.ko` yang menyediakan simbol `mtk_dp_*`.

`modinfo -F depends` dapat memberikan nama internal seperti `mediatek-drm`,
sedangkan berkasnya bernama `mediatek_drm_v1.ko`. Gunakan `modules.dep`
hasil `depmod` dari staging yang benar. Periksa dari direktori `lib/modules`.

```bash
grep '^/lib/modules/usb_dp_selector.ko:' modules.dep
```

Baris tersebut harus memuat `/lib/modules/mediatek_drm_v1.ko`. Nilai
`Loaded N modules` yang kecil dapat berarti init berhenti pada kegagalan pertama.

### Perbedaan dengan firmware bawaan

- [Audit historis 6.12](../archive/6.12/HANDOFF-HISTORY.md) menghitung 20
  **nama** yang tidak ada di staging, termasuk satu alias panel X6871 yang
  tersedia dengan nama lain. Gunakan [komposisi build aktif](../6.18/STATUS.md#komposisi-build--verifikasi-8-gerbang)
  untuk menilai image yang diuji.
- X6871 menggunakan stack UFS GKI/MTK. Bila `mtk-socinfo.ko` ada di `kernel/`
  dan `extra/`, staging recovery memilih salinan `kernel/`.
- Periksa properti DT yang tidak dikenal terhadap driver aktif dan pantau
  probe `clk-common`, `tran_ldo` dan `tran_usb_ctrl`. Pertahankan DT stock.

### Kalau sistem hang tanpa panic

1. **Jangan tekan power lama.** `hang_detect` mengirim kick setiap 3 detik dengan timeout 300 detik. Tunggu minimal 5 menit agar deteksi sempat menulis panic. Reset sebelum timeout tidak menghasilkan dump yang bisa dianalisis.
2. Jika `adb` masih merespons saat layar beku, ambil `dmesg`, `logcat -b all -d`, dan `/proc/<pid>/stack` sebelum reboot. Catat baris `hang_detect HANG_KICK` terakhir.
3. Setelah reboot, segera ambil `/sys/fs/pstore`. Ring buffer `dmesg` cepat tergulir, dan `console-ramoops` hanya menyimpan bagian terakhir. Cek `ro.boot.bootreason`. Nilai `reboot_longkey` berarti reset manual.
4. Cek `/data/vendor/aee_exp` untuk KE baru. Jika kosong, tidak ada dump.
5. Untuk isolasi di 6.18, uji dengan `echo 0 > /sys/kernel/sched_proxy_exec/enable` (root). Ini memisahkan pengaruh fix proxy execution.

Catat setiap hang di [tracker 6.18](../6.18/TRACKER.md#510-stabilitas-hang-senyap-29-november-2026).
