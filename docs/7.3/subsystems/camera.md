<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Kamera, JPEG dan flash · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../STATUS.md#jpeg-kamera-dan-flash-sp095)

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

Pengaturan `dvfsrc_therm_info` dibiarkan sesuai stock. Pada
`mtk-dvfsrc-helper.ko` SP20, `dvfsrc_register_sysfs` menguji byte
`+0x2c` dari data platform. Nilainya nol di `mt6895_data`
(`.rodata+0x1978`). Profil MT6895 juga tidak mengaktifkan
`therm_info_en`. Zona opsional seperti `mtk-master-charger` tidak
ditambahkan. Lihat [hasil uji](../STATUS.md#mt6375-dan-suhu-kamera).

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

**Foto malam hitam setelah pemrosesan** · Terbuka

Pastikan HAL membaca kode sensor. Bandingkan Malam otomatis, Super Malam dan HDR. Pisahkan dari hang pergantian mode kamera.

Bukti terdahulu — [Pemilihan model](../../archive/7.3/TRACKER-HISTORY.md#320-foto-malam-hitam) dan [AI AF](../../archive/7.3/TRACKER-HISTORY.md#319-d72-dan-kamera).

Saat preview normal, simpan foto asli, EXIF dan waktu shutter untuk
dicocokkan dengan log HAL. Periksa berkas akhir pada tiap mode.
Keberhasilan teardown JPEG tidak menjawab kualitas hasil foto.

## Uji host teardown JPEG

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Skrip mengambil fungsi JPEG langsung dari salinan sumber perangkat dan
menyimulasikan probe gagal, shutdown, remove dan remove berulang:

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
lab=../out-7.3/lab
python3 -B "$profil/tests/check-jpeg.py" "$lab/kernel_device_modules-7.3"
```

Skrip memerlukan GCC dan Clang di host serta direktori sementara di
`TMPDIR` atau `~/tmp`. Lihat [temuan 165SP09](#cam-002).
