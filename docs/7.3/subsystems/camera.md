<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Kamera, JPEG dan flash · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../validation/history/drivers.md#jpeg-kamera-dan-flash-sp095)

Pisahkan akses sensor V4L2, pergantian mode AI AF dan pemrosesan sesudah capture. Periksa [modul dan konfigurasi flash](../firmware/165SP09/MODULES.md#jpeg-kamera-dan-flash).

## Investigasi

### CAM-001

**Pembacaan suhu S5KHM6SX** · Diterapkan

```text
[  119.241538] Failed to get thermal zone for camera0
```

DTBO stock menyediakan `camera0`. Registrasi termal sensor ID 0 oleh
`imgsensor_probe` bergantung pada `ops->get_temp`. Pada `imgsensor.ko`
SP20, relokasi entri S5KHM6SX menunjuk ke `.data+0x402f8`. Slot
`+0x48` mengarah ke `get_temp` di `.text+0x5412c`. Fungsi itu membaca
register `0x013a` dan mengonversi nilainya ke miliderajat Celsius.

Vendor `25ed5c2709f4` memasang callback ini. Jalur fitur kamera
`g_temp` di `0x0020` tetap terpisah. Pembacaan suhu hanya dilakukan saat
stream aktif, bus tidak dikuasai SCP dan kunci sensor tersedia. Periksa
`camera0` saat kamera utama merekam dan setelah ditutup. Bandingkan
kewajaran nilai terhadap suhu awal dan beban. Periksa juga mode malam.

**Di perangkat zona terbaca 0** saat kamera utama aktif pada paket
28 Desember 2026 pukul 09.05 dan 09.53 WIB. Nilai 0 berarti stream aktif
dan I2C berhasil, tetapi register `0x013a` berisi nol. Kegagalan lain menghasilkan
`ENODATA` atau kode galat.

Dugaan yang belum terbukti adalah sensor suhu di chip tidak dinyalakan.
Pada sensor sejenis, `0x0138` mengaktifkannya. Port tidak menulis register
itu di halaman kontrol `0x4000`, dan tabel mode serta init pasangan
alamat-nilai identik dengan stock 165SP09. Jangan menambah penulisan
register sebelum `0x0138` dan `0x013a` dibaca di perangkat saat stream
aktif, atau hasil firmware stock diketahui.

Pengaturan `dvfsrc_therm_info` dibiarkan sesuai stock. Pada
`mtk-dvfsrc-helper.ko` SP20, `dvfsrc_register_sysfs` menguji byte
`+0x2c` dari data platform. Nilainya nol di `mt6895_data`
(`.rodata+0x1978`). Profil MT6895 juga tidak mengaktifkan
`therm_info_en`. Zona opsional seperti `mtk-master-charger` tidak
ditambahkan. Lihat [hasil uji](../validation/history/drivers.md#mt6375-dan-suhu-kamera).

Lihat [simulasi bersama TCPC](../validation/regression.md#uji-host-mt6375-dan-suhu-kamera).

### CAM-002

**Pemulihan resource JPEG** · Diterapkan

Stock SP09 memisahkan teardown core hybrid dan pelepasan resource
non-devm. Port sebelumnya hanya `free_irq` dan `unprepare_dvfs` kosong
di remove, tidak melepas notifier PM, runtime PM, clock, mapping, OPP,
interconnect dan device link, serta tidak membersihkan probe gagal.

Device `9ed2ae2f2889` memakai teardown bersama untuk remove dan
shutdown, melepas resource non-devm dengan flag idempoten, hanya
membatalkan notifier/proc yang terdaftar, serta mengembalikan jalur
probe gagal lewat satu cleanup. Resource `devm` (regulator, clock dvfs,
`dma_parms`) tidak dilepas manual dan model IRQ probe-owned dipertahankan.
Probe kini memperlakukan mapping, IRQ, clock, notifier dan proc sebagai
wajib; DT X6871 menyediakan resource tersebut. Uji host
`check-jpeg.py` lulus untuk GCC dan Clang.

Kamera, flash dan CCU diverifikasi tanpa perubahan source/DT:

- DT SP09 memiliki `/thermal-zones/camera0` untuk `s5khm6sx_mipi_raw`;
  `imgsensor_probe` mendaftarkan sensor 0 dan callback suhu membaca
  register `0x013a`. Sumber port memakai mutex, pengecekan stream/SCP
  dan runtime PM; biner stock lebih sederhana dan perbedaan itu dicatat
  di [audit acuan](../firmware/165SP09/SOURCES.md#audit-acuan-uji-host).
- `TranFlashConfig.json` SP09 mengubah `type` SGM37864 dari 2 ke 1;
  setelah konversi ID `(0,0,1)` cocok dengan DT, sedangkan OCP81375
  tetap `(0,0,0)`. Chip unit belum dikonfirmasi.
- Jalur CCU aman memakai `lib3a.ccu_dummy` dan SMC; `lib3a.ccu` berbeda
  antara rilis dan `firmware/ccu.img` hanya ada di dump SP09, tetapi
  pemakainya belum terbukti statis.

Batas: remove saat decode aktif, shutdown dan probe ulang belum diuji
perangkat. Referensi `of_find_device_by_node()` untuk device larb masih
disimpan tanpa `put_device()` seperti source lama.

Periksa probe ulang dan teardown selama decode. Cocokkan identitas chip flash unit sebelum mengubah pemetaan.

### CAM-003

**Hang saat pergantian mode** · Dipantau

Ulangi pergantian mode dengan AI AF bawaan dan catat waktu permintaan
terakhir yang selesai, status stream dan respons HAL. Bandingkan dengan
[riwayat D7.2](../../archive/7.3/TRACKER-HISTORY.md#319-d72-dan-kamera)
dan [cakupan perangkat](../STATUS.md#status-uji-perangkat-dan-subsistem).
Pisahkan macet saat transisi dari masalah hasil foto.

### CAM-004

**Foto malam hitam setelah pemrosesan** · Selesai

Pengguna melaporkan uji foto malam aman pada 25 Desember 2026, setelah
[build dengan perbaikan CWB](../validation/history/builds.md#build-7311-dengan-perbaikan-cwb)
berhasil boot. Uji yang diminta mencakup Malam otomatis, Super Malam dan
HDR. Tidak ada log atau berkas foto yang disimpan, dan commit yang
memperbaiki gejala ini tidak diketahui.

Bila foto hitam muncul lagi, buka kembali isu ini. Pastikan HAL membaca
kode sensor dan bandingkan ketiga mode. Pisahkan dari hang pergantian mode
kamera.

Bukti terdahulu — [Pemilihan model](../../archive/7.3/TRACKER-HISTORY.md#320-foto-malam-hitam) dan [AI AF](../../archive/7.3/TRACKER-HISTORY.md#319-d72-dan-kamera).

Saat preview normal, simpan foto asli, EXIF dan waktu shutter untuk
dicocokkan dengan log HAL. Periksa berkas akhir pada tiap mode.
Keberhasilan teardown JPEG tidak menjawab kualitas hasil foto.

### CAM-005

**Eksposur panjang S5KHM6SX terpotong** · Diterapkan

Driver sensor punya fungsi shutter sendiri yang mengatur register
eksposur panjang `0x0702` dan `0x0704`. Saat stream dimulai dan saat
pergantian mode mulus, port memanggil fungsi umum. Fungsi itu membatasi
eksposur sekitar 0,45 detik dan tidak menyentuh kedua register, sehingga
nilai lama dapat tertinggal.

Vendor `0721f4eab153` memakai fungsi sensor di kedua jalur seperti
`feature_control` dan `seamless_switch` di `imgsensor.ko`
[165SP09](../firmware/165SP09/SOURCES.md). Port juga menulis ulang panjang
frame saat stream dimulai, sehingga nilai yang sudah digeser kini disimpan.
Batas waktu frame ikut memperhitungkan pergeseran itu.

Uji host dengan fungsi dari sumber menghasilkan eksposur 1, 10 dan
32 detik sesuai permintaan. Kaitan dengan [CAM-004](#cam-004) belum
terbukti. Pada perangkat, ambil foto Pro dengan shutter 1 dan 10 detik,
lalu kembali ke mode biasa dan pastikan kecerahannya normal.

### CAM-006

**Setelan sensor berbeda dari stock** · Diterapkan

Nilai berikut dicocokkan dengan `imgsensor.ko` 165SP09. Tabel register
GC32E1, GC02M3 dan GC02M3MACRO kini identik per nilai dengan stock.

| Sensor | Perubahan | Commit vendor |
|---|---|---|
| S5KHM6SX | DVDD 1,05 V menjadi 1,002 V, urutan dan jeda daya | `21363fcb308e` |
| GC32E1 | Register PLL, analog dan MIPI, laju piksel MIPI, urutan daya, mode `custom4` | `be14ffd6887f` |
| GC02M3 dan GC02M3MACRO | `pclk` 109 menjadi 112 MHz, `linelength` 2788 menjadi 2864, laju piksel MIPI 65,4 menjadi 67,2 MHz, urutan daya | `85206132fbab` |

Langkah DVDD pada GC02M3 dilepas karena DT stock tidak menyediakannya.
Pada perangkat, buka setiap kamera, rekam video, lalu berpindah kamera
berulang kali. Periksa gambar bergaris, preview kosong dan galat MIPI.

### CAM-007

**Arus senter tidak mengikuti stock** · Diterapkan

DT 165SP09 berisi `current-config-id = <1>`, yaitu tabel untuk satu LED.
Port selalu memakai tabel dua LED, sehingga tingkat kedua senter meminta
210 mA, bukan 120 mA. Device `2e69621ed2a3` memilih tabel dari DT.

Stock juga menurunkan arus senter saat papan panas. Device `387a702f50fa`
menerapkannya untuk senter yang dinyalakan lewat perangkat `flashlight`.

| Suhu papan | Arus dari permintaan |
|---|---|
| 40 °C | 90% |
| 45 °C | 80% |
| 50 °C | 70% |

Suhu dibaca 1 detik setelah senter menyala, lalu tiap 5 detik. Arus tidak
naik lagi selama senter tetap menyala, sama seperti stock. Dua hal berbeda:

- Suhu dibaca langsung dari zona `ap_ntc`. Stock membaca zona yang sama
  lewat modul pengisian.
- Arus baru dari pengguna dinilai ulang pada pembacaan berikutnya. Di
  stock, arus baru tidak dibatasi sampai tahap suhu berikutnya.

Uji host dengan fungsi dari sumber lulus untuk tiap tahap, senter mati,
perubahan arus dan sensor gagal dibaca. Pada perangkat, bandingkan
kecerahan kedua tingkat senter. Biarkan menyala sampai papan melewati
40 °C dan cari `torch limited to` di log kernel.

## Uji host teardown JPEG

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Skrip mengambil fungsi JPEG langsung dari salinan sumber perangkat dan
menyimulasikan probe gagal, shutdown, remove dan remove berulang:

```bash
python3 -B "$profil/tests/camera/check-jpeg.py" "$lab/kernel_device_modules-7.3"
```

Skrip memerlukan GCC dan Clang di host serta direktori sementara di
`TMPDIR` atau `~/tmp`. Lihat [temuan 165SP09](#cam-002).

### CAM-008

**Buffer kamera dilepas dua kali** · Selesai

```text
[ 1292.285617] mtk_ccd 1a030000.remoteproc_ccd: Free buff = 2 iova = 0x00000003d8c00000 va = 0000000004d96c83, queue_num = 3, f_count = 0
[ 1292.285840] imbalanced put on file reference count
[ 1292.285863] WARNING: fs/file.c:36 at __file_ref_put_badval+0x68/0x88, CPU#5: camerahalserver/1735
```

`mtk_ccd_get_buffer_fd()` menyisakan dua referensi berkas, satu milik fd
dan satu milik driver. Saat stream berhenti, `mtk_ccd_put_fd()` menutup fd
sekaligus melepas referensi driver. `mtk_ccd_buf_put()` lalu memakai buffer
itu dan melepas referensi yang sama sekali lagi.

Modul stock 165SP09 memuat pelepasan ganda yang sama. Vendor
`3e532cfb8ee7` sengaja berbeda dari stock: `mtk_ccd_put_fd()` hanya menutup
fd, dan referensi driver dilepas sekali di `mtk_ccd_buf_put()`.

[Skrip](../../../profiles/7.3/tests/camera/check-ccd.py) menjalankan fungsi
asli dengan tiruan referensi berkas. Dari tujuh skenario, enam yang memakai
fd gagal pada vendor `b8ae83074f0f`. Semuanya lulus pada `3e532cfb8ee7`
dengan GCC dan Clang, tanpa pelepasan berlebih atau kebocoran.

```bash
python3 -B "$profil/tests/camera/check-ccd.py" \
    "$lab/vendor/mediatek/kernel_modules"
```

**Di perangkat pelepasan sudah seimbang** pada
[paket 28 Desember 2026 pukul 09.53 WIB](../STATUS.md#build-7311-dengan-perbaikan-buffer-kamera).
Kamera dibuka dan ditutup sembilan kali lewat intent foto dan video:

```text
[  216.138139] mtk_ccd 1a030000.remoteproc_ccd: Free buff = 2 iova = 0x00000003eac00000 va = 00000000e6478760, queue_num = 3, f_count = 1
```

- `f_count` bernilai 1 pada semua 24 pelepasan yang terekam. Pada paket
  sebelumnya nilainya 0. Log detik 102,5–122,8 tidak terekam.
- Uji kedua mencakup foto belakang dan depan, pindah kamera serta rekam
  video 1080p. Lognya tanpa jeda sejak detik 234. Semua 15 pelepasan
  bernilai 1 dan `imbalanced put` tidak muncul.
- Total `dmabuf_dump` 208.752 kB sebelum kamera dibuka, sekitar 1.020.000
  kB saat dipakai dan 211.448 kB delapan detik setelah ditutup.

Buka kembali isu ini bila `imbalanced put` muncul atau total DMA-BUF tidak
turun setelah kamera ditutup. `f_count` di atas 1 wajar bila HAL masih
memegang buffer.

### CAM-009

**Ukuran gambar melebihi buffer saat buffer disiapkan** · Diterapkan (bukti host)

```text
[  438.899] WARNING: common/include/media/videobuf2-core.h:1220 at mtk_cam_vb2_buf_prepare+0x1b8/0x1cc [mtk_cam_isp]
mtk-cam raw 1a030000.cam_raw_a: plane size is too small:15122432<24000000
```

`mtk_cam_vb2_buf_prepare()` di `isp7_1` melaporkan buffer yang lebih kecil
dari format, lalu tetap memakai ukuran format sebagai isi buffer. Inti
videobuf2 membatasinya ke ukuran buffer dan memberi peringatan. Angka yang
sama sudah tercatat pada 6.18 saat beralih dari Foto ke Video.

Vendor `e1531e559bf0` memakai ukuran buffer dalam keadaan itu, seperti `isp7s`,
`isp7sp` dan `isp8`. Isi buffer akhirnya tidak berubah. Hanya peringatan
kernel yang hilang, sedangkan baris `plane size is too small` tetap dicatat.

[Skrip](../../../profiles/7.3/tests/camera/check-buf-prepare.py) menjalankan
fungsi asli driver dan videobuf2. Pada vendor `da143ecde716`, dua dari lima
skenario memicu peringatan. Semuanya lulus pada `e1531e559bf0` dengan common
7.3 dan 7.4.

```bash
python3 -B "$profil/tests/camera/check-buf-prepare.py" \
    "$lab/vendor/mediatek/kernel_modules" "$lab/common"
```

Objek ARM64 untuk 7.3 dan 7.4 berhasil dikompilasi tanpa peringatan baru.
[Paket 7.4 pukul 09.48 WIB](../../mainline/README.md#status) memuatnya dan
lulus ABI lokal 8/8. Uji HP dan build 7.3 **NOT RUN**.
