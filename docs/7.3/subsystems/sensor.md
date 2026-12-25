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
