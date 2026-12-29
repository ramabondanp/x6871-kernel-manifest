<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Sensorhub · X6871 7.3

[Indeks isu](../TRACKER.md) · [Status build](../validation/history/builds.md#build-perbaikan-alokasi-sensor)

`hf_manager` menyediakan perangkat dan ioctl sensor untuk HAL.
`sensorhub` meneruskan perintahnya ke SCP dan membaca data sensor.

## Investigasi

### SENSOR-001

**Kegagalan alokasi memori tidak ditangani** · Diterapkan

Beberapa jalur menulis ke hasil `kzalloc()` tanpa memeriksanya. Bila
memori habis, kernel mengakses pointer NULL. Satu ioctl juga tidak
membebaskan buffer permintaan saat buffer balasan gagal dibuat.

| Commit device | Perubahan |
|---|---|
| `d82b9bfa34b8` | `sensorhub` mengembalikan `-ENOMEM` saat perintah sensor atau buffer debug gagal dialokasikan. |
| `4637de4a82f3` | `hf_manager` melepas `manager_lock` dan meneruskan `-ENOMEM` ke pembaca procfs. |
| `e69c4165d18d` | `hf_manager_ioctl_request_cust_data()` membebaskan kedua buffer di jalur keluar yang sama. |

Temuan berasal dari pembacaan sumber, bukan dari crash di perangkat.
Perilaku saat memori cukup tidak berubah. Jalur gagal belum diuji dengan
injeksi kegagalan alokasi. Pada perangkat, pastikan sensor tetap terbaca
dan `/proc/hf_manager` dapat dibuka.

### SENSOR-002

**Sensor cahaya terbaca 0 karena kalibrasi kosong** · Dipantau

Pada satu X6871 dengan kernel 7.4, sensor `stk35f62_als` membaca 0 lux di
kamar dan hanya 4 lux saat disenter. Pengguna lain dengan kernel yang sama
melaporkan sensornya normal. Tidak ada perubahan kernel untuk isu ini.

HAL membaca kalibrasi dari `HWMON_ALS_NUMBER27_BIT32` di `nvdata`, lalu
`sensorhub` meneruskannya ke SCP. Isinya nol pada boot 7.3 dan 7.4:

```text
mainals nvram read1: 0, 0, 0, 0, 0, 0, 0, 0, 0, 0.
```

Pengiriman kecerahan, RGB dan tiga blok kalibrasi ke SCP tidak mencatat
kegagalan. Tanggal berkas sama dengan `FILE_VER`, sedangkan sebagian besar
berkas sensor lain lebih lama. `libnvram` stock membuat ulang berkas dengan
nilai bawaan bila berkas hilang atau versinya tidak cocok. Pergantian
firmware diduga menjadi pemicunya, tetapi isi sebelumnya tidak diketahui.

#### Uji skala

Berkas berisi 27 angka `s32` dan dua byte penutup, yaitu `0xaa` dan
checksum. Menurut `TranGetAlsConfig()` pada HAL stock 165SP09, angka 1–2
adalah blok skala. Angka 3–20 berselang-seling untuk dua blok koefisien.
Untuk uji ini, kedua skala diisi sama dan koefisien dibiarkan nol. Berkas
dipasang dengan bind mount saat boot tanpa menulis ke `nvdata`.

| Skala | Cahaya di kamar |
|---:|---|
| 0 (berkas asli) | 0 lux |
| 100 | 89–110 lux |
| 10000 | sekitar 12.000 lux |
| 100000 | sekitar 120.000 lux |

SCP memakai skala itu secara hampir linear. Hasil ini mendukung kalibrasi
kosong sebagai penyebab, bukan sensor rusak. Jalur SCP untuk nilai nol
belum dibongkar ulang.

#### Penanganan

- Periksa baris `mainals nvram read` di logcat sebelum mencurigai driver.
- Nilai 100 hanya perkiraan untuk ponsel ini, bukan kalibrasi pabrik.
  Jangan menyalin kalibrasi dari ponsel lain atau menulis ke `nvdata`.
- **NOT RUN:** perbandingan dengan kernel stock, alat ukur cahaya dan
  isi berkas di ponsel lain. Kecerahan otomatis pada 120 dan 144 Hz juga
  belum diuji ([DISP-011](display.md#disp-011)).
- Buka kembali penelusuran kernel bila sensor tetap 0 dengan kalibrasi
  yang terisi, atau bila kernel stock memberi hasil berbeda pada berkas
  yang sama.
