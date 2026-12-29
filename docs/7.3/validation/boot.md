<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Boot, recovery dan diagnosis 7.3

[Pilih uji](README.md) · [Hasil VINTF sebelumnya](history/builds.md#vintf-android-16-dan-17)

## Sebelum boot

1. Periksa [identitas firmware dan slot](../firmware/165SP09/README.md#pemeriksaan-pra-instalasi)
   pada perangkat stock. Pada ROM kustom, cocokkan asal partisi dengan bukti
   pembaruan stock. Tunda bila slot atau versi firmware belum pasti.
   [Firmware 155](../firmware/165SP09/README.md#uji-boot-pada-firmware-155) hanya untuk uji boot.
2. Penuhi [syarat uji perangkat](../firmware/165SP09/MIGRATION.md#syarat-uji-perangkat).
   Gunakan hanya [salinan ekspor](../build/ci.md#ekspor-image-boot) yang lulus
   audit statis dan ABI lokal 8/8. Simpan boot stock untuk slot itu.
3. Rekam SHA-256 varian dan Build ID. Setelah boot, cocokkan identitas
   image pada slot aktif bila bukti tersedia. Rilis `uname` hanya satu petunjuk.

## Flash dan rollback

Selesaikan [pemeriksaan di atas](#sebelum-boot) dulu. Bootloader harus
terbuka karena image hasil build tidak ditandatangani. Single Boot hanya
mengubah partisi `boot`. Jangan flash `dtbo`, `vendor_boot` atau partisi lain.

Tetapkan `image` ke salinan ekspor dan `stock` ke `boot` stock dari versi
firmware yang terpasang. Cocokkan SHA-256 image dengan keluaran ekspor.

```bash
image=../unduhan/NAMA_IMAGE.img
stock=/path/ke/boot-stock.img
sha256sum "$image" "$stock"
adb reboot bootloader
fastboot devices
fastboot getvar current-slot
```

Catat slot aktif. Jika nilainya berbeda dari hasil pemeriksaan, berhenti.
Perintah berikut menulis ke slot aktif itu.

```bash
fastboot flash boot "$image" && fastboot reboot
```

Untuk kembali, masuk lagi ke bootloader dan isi `slot` dengan slot yang
dicatat tadi, `a` atau `b`. Slot ditulis eksplisit karena bootloader bisa
berpindah slot setelah beberapa kali gagal boot.

```bash
slot=a
fastboot --slot "$slot" flash boot "$stock" &&
fastboot set_active "$slot" && fastboot reboot
```

Pastikan Android stock kembali normal sebelum menguji image lain. Jika
tidak, ikuti [pemulihan firmware](../firmware/165SP09/README.md#pemulihan).

## Android dan recovery

Dari host dengan ADB, periksa Android sesudah boot. Ulangi pemeriksaan
PID jika ada gejala framework memulai ulang.

```bash
adb shell getprop ro.boot.slot_suffix
adb shell getprop sys.boot_completed
adb shell getprop vendor.all.modules.ready
adb shell pidof system_server
adb shell uname -r
```

Kedua penanda kesiapan diharapkan bernilai `1`. Cocokkan PID, slot dan
waktu dmesg dengan logcat. Periksa kegagalan simbol, CRC, probe, SELinux
dan firmware. Verifikasi UI, storage dan jaringan. Di recovery, uji sentuhan
dan deteksi input dengan [pemeriksaan firmware](#pemeriksaan-firmware-m61).
Catat Android dan recovery terpisah menurut [format kandidat](README.md#mencatat-satu-kandidat).

## Periksa log boot

Ambil dmesg segera setelah Android siap, lalu periksa dari akar manifest.
Log yang bebas panic belum tentu bersih. Gangguan layar hanya muncul
sebagai pesan driver.

```bash
adb wait-for-device
adb shell su -c dmesg > "$HOME/tmp/dmesg-boot.txt"
python3 tools/check-boot-log.py "$HOME/tmp/dmesg-boot.txt"
```

[Skrip ini](../../../tools/check-boot-log.py) mencari panic, Oops, CFI, CPU
macet, peringatan kernel serta underflow layar. Kode keluar 0 berarti pola
itu tidak ditemukan, 1 berarti ada dan 2 berarti berkas bukan dmesg. Buffer
kernel cepat penuh, jadi perhatikan detik awal yang dilaporkan tidak
tercakup. Hasil ini tidak menggantikan pemeriksaan probe dan fungsi.

## Log boot sebelumnya

Setelah reboot, ambil log kernel dan logcat boot sebelumnya dari
`/sys/fs/pstore`. Baca dari kernel dengan ukuran zona yang sama. Image
dengan console 256 KiB dapat membuang log yang ditulis dengan 512 KiB.

Bootloader mengirim ukuran zona lewat cmdline `ramoops.*`. Commit
`ANDROID: pstore/ram: grow the X6871 ramoops console to 512K` di fork
common memindahkan 256 KiB dari pmsg ke console bila nilainya persis
seperti kolom stock. Alamat `0x48090000` dan total 896 KiB tetap.

| Zona | Stock | Fork X6871 | Berkas |
|---|---:|---:|---|
| Dump panic | 124 KiB | 124 KiB | `dmesg-ramoops-*` |
| Console | 256 KiB | 512 KiB | `console-ramoops-0` |
| pmsg | 512 KiB | 256 KiB | `pmsg-ramoops-0` |
| ftrace | 4 KiB | 4 KiB | `ftrace-ramoops-*` |

Ukuran zona harus pangkat dua, jadi 512 KiB adalah batas console di region
ini. Logcat yang tersimpan menjadi separuhnya. Lepas patch bila bootloader
target mengirim ukuran lain atau logcat lebih diperlukan. Lihat
[hasil uji](../STATUS.md#build-7311-dengan-console-ramoops-512-kib).

```bash
adb shell su -c "'grep -H . /sys/module/ramoops/parameters/*_size'"
adb shell su -c "'ls -l /sys/fs/pstore'"
```

## Jika gagal

Simpan bukti yang masih dapat diakses. Lakukan [rollback](#flash-dan-rollback)
dan verifikasi Android stock sebelum iterasi selanjutnya. Tinjau
[syarat pelepasan patch](../TRACKER.md#patch-kompatibilitas-sementara)
saat membandingkan ROM.

## Bootloop VINTF Android 16

### BOOT-001

**Bootloop pada pemeriksaan matriks framework** · Dipantau

`system_server` memanggil `VintfObject.verifyBuildAtBoot()` dari
`ActivityManager`. Saat menyusun matriks framework, `libvintf` mencoba
memetakan `android18` dari rilis kernel ke level FCM di luar rentang
yang didukung. Proses menerima SIGABRT dan Android memulai ulang framework.

```text
12-20 14:35:21.289  1771  1850 F libvintf: RuntimeInfo.cpp:210] Convert Android 18 to level '' goes out of bounds. Fix by editing RuntimeInfo::gkiAndroidReleaseToLevel
12-20 14:35:22.041  2675  2675 F DEBUG   : pid: 1771, tid: 1850, name: ActivityManager  >>> system_server <<<
12-20 14:35:22.041  2675  2675 F DEBUG   : uid: 1000
```

Nama rilis kernel kini memakai `-android` tanpa nomor rilis Android dan
generasi KMI. `libvintf` tidak mengenalinya sebagai rilis GKI, lalu memakai
versi numerik dan mengambil level kernel dari manifest perangkat bila ada.
Patch yang menyamarkan nama rilis untuk `ActivityManager` sudah dilepas.
Lihat [pengujian patch itu](history/builds.md#vintf-android-16-dan-17).
Android 17 sudah [boot normal tanpa patch](../STATUS.md#build-7311-dengan-nama-rilis--android).
Android 16 belum diuji ulang.

Pada kedua ROM periksa hasil verifikasi VINTF, kestabilan PID
`system_server` dan `sys.boot_completed=1`.

## Pemeriksaan firmware M6.1

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](README.md#lingkungan-uji-host).

Jalankan tes host berikut setelah menyiapkan lab. Ketiga uji terakhir
memakai sumber pada lab `full`. Jalankan dari `ws`.

```bash
(cd "$MANIFEST_ROOT" && python3 -B tools/run-tests.py)
python3 "$profil/tests/scheduler/check-init.py" "$lab"
python3 "$profil/tests/binder/check-defer.py" "$lab"
python3 "$profil/tests/boot/check-firmware.py" "$lab/common"
```

Perintah diagnostik cepat di TWRP melalui ADB bila memeriksa firmware/input:

```bash
adb shell uname -r
adb shell cat /sys/module/firmware_class/parameters/path
adb shell 'ls -l /odm/firmware/goodix* /vendor/firmware/goodix* /odm/firmware/haptic_ram.bin /vendor/firmware/haptic_ram.bin'
adb shell cat /proc/bus/input/devices
```

### BOOT-002

**Sentuhan atau haptic recovery** · Dipantau

Di [M6.2](../../archive/7.3/TRACKER-HISTORY.md#22-firmware-recovery-firmware_classpath-multi-direktori),
sentuhan TWRP berfungsi setelah pemisahan direktori firmware. Hasil itu
belum memverifikasi haptic atau [recovery pada pin aktif](../STATUS.md#status-uji-perangkat-dan-subsistem).

Jika gejala muncul, [periksa lokasi firmware dan registrasi input](#pemeriksaan-firmware-m61).
Bedakan kegagalan pencarian `-2` dari [penolakan akses `-13`](../../archive/7.3/TRACKER-HISTORY.md#23-selinux-system__firmware_load-pada-policy-vendor-stock-612)
sebelum mengubah driver.

## Tersendat setelah boot

### BOOT-003

**HP tersendat setelah boot** · Diselidiki

HP tersendat beberapa detik sampai menit setelah boot, lalu lancar.
Pengguna melaporkan gejala ini juga ada di 6.18 dan tidak ada di kernel
bawaan. Perubahan yang baru masuk di 7.3 atau 7.4 karena itu bukan
penyebab awalnya. **Akar masalahnya belum terbukti dan belum ada perbaikan.**

Petunjuk terkuat adalah batas suhu CPU yang bertepatan dengan beban awal.
Tiga log 7.3 dan 7.4 menunjukkan urutan yang sama:

1. Suhu papan (`ap_ntc`) sudah sekitar 40 °C di awal log. Pada satu boot
   suhunya mencapai 47 °C di detik 40.
2. `thermal_core` memotong frekuensi CPU menurut suhu itu. Batasnya mulai
   berlaku saat PowerHAL siap, bersamaan dengan munculnya layar utama.
3. Android mencatat CPU terpakai 98–99% dengan `iowait` di bawah 0,5% pada
   dua log.
4. Pada log terpanjang, batas naik bertahap selama beberapa menit.

| Cluster | Batas saat boot | Tanpa batas |
|---|---|---|
| CPU 0–3 | 1,3–1,5 GHz | 2,0 GHz |
| CPU 4–6 | 1,6–2,0 GHz | 3,0 GHz |
| CPU 7 | 1,3–1,5 GHz | 3,1 GHz |

```text
thermal_core (table_mapping): Trigger 'cpu_table_mapping' @(ap_ntc,46033)
libPowerHal: [setClusterHardFreq] hard userlimit set cpu freq: -1 1500000 -1 2000000 -1 1500000
InputManager: ANR load level changed: heavyLoad=true loadSource=pct cpu=99% iowait=0.06896552%
```

Pembacaan sensor sama dengan stock. Fungsi konversi dan data di
`board_temp.ko` identik, dan tabel suhunya berasal dari DTB stock.
Kebijakan batas juga berasal dari firmware, jadi stock seharusnya ikut
dibatasi pada suhu yang sama. Yang belum diketahui adalah apakah stock
lebih dingin atau bebannya lebih ringan saat boot. Jangan menonaktifkan
proteksi suhu.

| Kemungkinan lain | Penilaian |
|---|---|
| Penyimpanan dan penjadwal I/O (`low_latency_sched`, `tran_block`) | Melemah. `iowait` hanya 0,07–2,1% pada semua sampel. |
| Memori (`priority_allocate`, `pages_prefilter`, `tran_zram`) | Melemah. Tekanan memori dari `lmkd` rendah. Penyiapan swap ke UFS gagal, tetapi zram tetap aktif. |
| Penempatan tugas dan prioritas | Belum bisa dinilai dari log |
| Kernel tanpa AutoFDO | 7.3 dan 7.4 dibangun tanpa profil AutoFDO, mengikuti cabang ACK. Konfigurasi resmi 6.12 dan 6.18 mengaktifkannya. Gejala yang juga ada di 6.18 membuatnya bukan penjelasan tunggal. |

Uji pertama tidak butuh alat. Biarkan HP dingin, lalu boot. Bila gejala
hilang atau jauh lebih singkat, batas suhu berperan besar. Bandingkan juga
stock pada suhu awal yang sama, karena boot tepat setelah flash dimulai
dalam keadaan hangat.

Rekam 60 detik pertama di stock dan 7.3 dengan
[konfigurasi Perfetto](../../../profiles/7.3/tests/boot/stall.pbtxt) yang
sama. Root tidak diperlukan. Jalankan dari akar manifest, reboot, buka kunci
layar begitu bisa, lalu pakai HP sampai rekaman selesai.

```bash
adb reboot; adb wait-for-device
until adb shell getprop init.svc.traced | grep -q running; do sleep 1; done
adb shell perfetto --txt -c - -o /data/misc/perfetto-traces/x6871-boot.pftrace < profiles/7.3/tests/boot/stall.pbtxt
adb pull /data/misc/perfetto-traces/x6871-boot.pftrace
```

| Selisih terhadap stock saat tersendat | Arah pemeriksaan |
|---|---|
| Tekanan I/O tinggi dan thread UI menunggu disk | Penjadwal I/O, UFS dan enkripsi |
| Thread UI siap jalan tetapi menunggu CPU | Penempatan tugas, prioritas dan UX |
| Frekuensi CPU rendah saat beban tinggi | Bandingkan batas suhu dan suhu awal, lalu governor |
| Tekanan memori atau *direct reclaim* | Zram dan reclaim |
| CPU dan I/O longgar, frame tetap terlambat | GPU dan jalur layar |
