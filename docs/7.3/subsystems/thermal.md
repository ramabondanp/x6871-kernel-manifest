<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Thermal dan throttling · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../validation/history/drivers.md#gpu-thermal-dan-scheduler-sp096)

Pada X6871, bedakan sensor baterai, PCB, SoC dan GPU. Catat profil
ThermalEngine yang aktif, kebijakan yang dipilih dan permintaan ke
[POWERHAL](gpu.md#gpu-002) sebelum menilai clock. Batas CPU dari
kebijakan game diterapkan lewat [FPSGO](fpsgo.md#fpsgo-001).

## Investigasi

### THERM-001

**Throttling GPU otomatis saat baterai panas** · Diselidiki

| Area | Temuan | Keputusan |
|---|---|---|
| Thermal | `GameThermalEngineTypeList.xml` SP09 memakai jendela PCB 10 s, sampel 3 s, callback 6 s; `thermal_policy_20/21` baru dan terobfuskasi | Biarkan kebijakan di firmware; ukur TYPE aktif dan suhu sebelum tuning |

Laporan frekuensi tinggi saat baterai mencapai 45 °C disertai penurunan
batas manual. Suhu baterai sendiri belum menentukan ambang GPU. Nilai
`THRESHOLD` HAL adalah ambang. Cari sampel suhu aktual dan status
throttling secara terpisah. Lihat [kebijakan stock](../firmware/165SP09/MODULES.md#gpu-cpu-dan-kebijakan-thermal).

1. Bandingkan stock dan kandidat pada firmware, aplikasi, adegan,
   durasi, kecerahan, kondisi pengisian dan suhu awal sebanding. Matikan
   pengaturan batas manual. Jangan menonaktifkan proteksi.
2. Dari host, simpan `adb shell dumpsys thermalservice` dan logcat
   ThermalEngine serta PowerHAL dengan waktu yang cocok dengan
   [sampel GPU](gpu.md#gpu-001). Bedakan `defaultScene` dan mode game.
3. Periksa urutan perubahan target, `THERMAL_AP`, `THERMAL_EB`, batas
   PPM efektif, clock STACK saat aktif dan waktu frame. Catat juga
   pembatasan CPU. Pisahkan kasus tanpa permintaan dari kasus batas
   tercatat tetapi clock bertahan di luar rentang.

Tentukan komponen yang berbeda sebelum mengubah driver. Untuk menutup
isu, tunjukkan perilaku kebijakan dan respons clock yang dapat diulang
tanpa VTools pada perangkat yang teridentifikasi.

### THERM-002

**Zona `apu2` membaca sensor yang salah** · Diterapkan (bukti host)

Sensor kedua pada kontroler AP1 di LVTS MT6895 adalah TS6_2 di masukan 2.
Driver selalu mengurutkan titik ukur ke masukan 0 sampai 3, sehingga yang
dibaca adalah masukan 1. Hasilnya lalu dihitung dengan kalibrasi TS6_2.
Zona `apu2` dan nilai maksimum `soc_max` ikut terpengaruh. Besar selisih
suhunya belum diukur.

| Kontroler AP1 | Titik 0 | Titik 1 | `LVTSTSSEL` |
|---|---|---|---|
| Stock 165SP09 | masukan 0 | masukan 2 | `0x10101210` |
| Port sebelumnya | masukan 0 | masukan 1 | `0x13121110` |

Device `5aa93512a555` menyimpan pilihan masukan per kontroler dan
memakainya untuk pembacaan suhu serta kalibrasi RC. Kontroler lain tetap
memakai urutan semula. Zona, ambang dan DT tidak berubah.

[Skrip](../../../profiles/7.3/tests/thermal/check-lvts.py) menjalankan
fungsi inisialisasi asli lalu mencocokkan setiap sensor dengan tabel di
`soc_temp_lvts.ko` stock. Jalankan dari `ws` dengan
[variabel profil](../validation/README.md#lingkungan-uji-host) dan `sp09`
yang berisi direktori dump 165SP09.

```bash
python3 -B "$profil/tests/thermal/check-lvts.py" \
    "$lab/kernel_device_modules-7.3" \
    "$sp09/vendor_dlkm/lib/modules/soc_temp_lvts.ko"
```

**Belum terbukti di perangkat.** Pada paket 28 Desember 2026 pukul 09.05
WIB, `apu2` selalu menjawab `No data available` sedangkan `apu1` membaca
44–57 °C. Gejala yang sama tercatat di [6.18](../../archive/6.18/TRACKER-HISTORY.md)
sebelum perbaikan ini ada.

- Galat itu muncul saat `LVTSMSR1` bernilai nol. Driver lalu mengembalikan
  `THERMAL_TEMP_INVALID` dan inti thermal mengubahnya menjadi `ENODATA`.
- Kemungkinan yang belum diperiksa adalah kalibrasi efuse TS6_2 yang
  kosong atau sensor yang tidak dialiri daya. Keduanya belum terbukti.
- Bukti yang diperlukan adalah log boot awal: `count_r[15]` dari
  `mt6983_update_coef_data`, indeks 15 pada `[COUNT_RC_NOW]` dan baris
  `data_idx`. Nilai `count_r` nol menunjuk ke efuse. Bila tidak nol,
  bandingkan `apu2` saat NPU dibebani.
