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
- **Kalibrasi efuse TS6_2 tidak kosong.** Log boot paket pukul 09.53 WIB
  mencatat `count_r[15]=12204`, sebanding dengan sensor lain. Pada paket
  itu `apu2` tetap kosong, termasuk selama kamera aktif.
- **`apu2` tetap kosong saat APU bekerja.** Selama mode Potret, APU
  menyala dan interrupt `apu_ipi` naik dari 2.572 ke 2.707. Pada saat yang
  sama `apu1` membaca 54–55 °C.
- Kemungkinan yang tersisa antara lain titik sensor tidak dipindai atau
  hasilnya tidak sampai ke `LVTSMSR1`. Keduanya belum terbukti.
  Berikutnya, baca register pengendali LVTS itu saat APU menyala.

```text
[    5.169268] mt6983_update_coef_data: tc=4 tc[4].coeff.a[1]=202941 cal_data->count_r[15]=12204~~~
[ 1155.944898] mtk-apu 190e1000.apusys_rv: apu_deepidle_power_on_aputop: warm boot done (3923077ns)
```
