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
