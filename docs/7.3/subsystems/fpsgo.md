<!-- SPDX-License-Identifier: GPL-2.0-only -->

# FPSGO · X6871 7.3

[Indeks isu](../TRACKER.md) · [Status build](../STATUS.md#build-fpsgo-terbuka)

FPSGO mengatur tenaga CPU untuk thread game pada setiap frame dan
memberi target FPS ke GPU. Kerangkanya ada di `mtk_fpsgo_v8`. Dua
perhitungan pentingnya berada di `fpsgo.ko` stock, yang berlisensi
`Proprietary` menurut `modinfo` dan sumbernya tidak dirilis. Port tidak
memuat modul itu. Penggantinya ditulis dari kerangka dan header yang
terbuka, tanpa memakai hasil bongkaran modul stock.

| Perhitungan | Pengganti | Saklar |
|---|---|---|
| Waktu CPU per frame | [FPSGO-001](#fpsgo-001) | `/sys/kernel/fpsgo/xgf/xgf_union_enable` |
| Target FPS game | [FPSGO-002](#fpsgo-002) | `/sys/kernel/fpsgo/fstb/fstb_cap_enable` |

Kedua saklar menyala sejak boot. Tulis `0` untuk mematikan. Pengganti
hanya dipakai selama tidak ada modul lain yang mengisi hook FPSGO.

### Batas waktu klaster tengah

`mtk_fpsgo_v8.ko` stock 165SP09 menginisialisasi `limit_target_t_middle`
ke 1 saat modul dimuat. Pengujian kapasitas klaster tengah pada
`fbt_cal_target_time_ns` memerlukan jalur RL aktif. Modul `fpsgo.ko`
stock mengimpor `notify_rl_ko_is_ready` dan `fbt_cal_target_time_fp`.
Tidak ada pengimpor langsung keduanya di [paket 7.3.11](../STATUS.md#build-7311-dengan-usb-audio-dan-sbe).
Tinjau lagi bila ada penyedia RL yang aktif.

### Ioctl data performa

`mtk_perf_ioctl.ko` stock mengenal `0x40206701`, yang tidak ada di port.
Pada firmware 165SP09 tidak ditemukan pustaka yang mengirimnya, sehingga
ioctl itu tidak ditambahkan. Lihat [cakupan pemindaian](../validation/history/drivers.md#frame-daya-dan-regresi-sp09).

## Investigasi

### FPSGO-001

**CPU tidak diatur per frame saat bermain game** · Dipantau

`xgf_runtime` selalu `cpu_runtime:0` di perangkat. FBT berhenti sebelum
menghitung, sehingga dorongan tenaga dan batas dari kebijakan thermal
lewat FPSGO tidak pernah diterapkan ke thread game.

Commit device `0550fddab50e` mengukur lama waktu saat minimal satu
thread penting berjalan di CPU. Thread yang dihitung adalah thread
render, thread yang dipilih lewat XGF dan maksimal tiga thread lain yang
paling sibuk di proses yang sama. Menjumlahkan semua thread akan
menghitung kerja paralel dua kali. Memakai thread tersibuk saja akan
melewatkan kerja yang berpindah antarthread.

Batas yang diketahui:

- SBE memakai jendela waktu sendiri dan tetap berperilaku seperti
  sebelumnya. Render UI tidak ikut dihitung.
- `ema2`, `extra_sub` dan pengaturan otomatis RL atau PowerRL tidak
  tersedia.
- Biaya pencatatan perpindahan thread belum diukur.

### FPSGO-002

**Target FPS mengikuti layar, bukan setelan game** · Dipantau

Genshin Impact yang disetel 45 FPS tetap mendapat target 60. Dengan
FPSGO-001 saja, FBT menganggap semua frame terlambat dan `max_blc`
tertahan di 87.

```text
11957  0x2b0d00000001  o.GenshinImpact  45  60  0  2  12552615  (2,1)
1  87  11957  0x2b0d00000001  359291804772
```

Commit device `c2996bf0f0d3` memakai 30, 35, 40, 45, 60, 90 atau 120 FPS
sebagai target jika nilainya di bawah refresh rate dan FPS game stabil
di sana selama enam jendela satu detik. Target dilepas saat FPS naik
melewatinya atau turun jauh di bawahnya. Refresh rate dicoba lagi selama
satu detik setiap 5 sampai 30 detik, jadi `targetFPS` 60 sesekali adalah
hal wajar. GED menerima target yang sama untuk GPU.

Pada simulasi host, game berat yang FPS-nya kebetulan mendatar ikut
ditahan sekitar 8 sampai 12 detik per 4 menit.

## Hasil uji perangkat

Genshin Impact pada setelan 45 FPS, diam di satu tempat, kedua saklar
diubah bersama. Setiap kondisi diukur dua kali bergantian dengan
cuplikan tiap dua detik pada [build ini](../STATUS.md#build-fpsgo-terbuka).

| Rata-rata | Mati | Menyala, target 45 | Menyala, percobaan 60 |
|---|---|---|---|
| Cuplikan | 16 | 12 | 4 |
| FPS | 44,9 | 44,8 | 44,8 |
| CPU kecil | 0,71 GHz | 0,80 GHz | 0,83 GHz |
| CPU tengah | 2,29 GHz | 0,72 GHz | 1,88 GHz |
| CPU besar | 1,38 GHz | 0,66 GHz | 2,30 GHz |
| Waktu GPU per frame | 12,8 ms | 17,3 ms | 13,6 ms |
| `max_blc` | 0 | 25–48 | 87 |

**Dampak pada suhu belum terbukti.** Suhu baterai turun dari 42,3 ke
41,0 °C sepanjang uji pada kedua kondisi. Frekuensi berasal dari cuplikan
`scaling_cur_freq`, bukan rekaman penuh.

Untuk menutup kedua isu:

1. Bandingkan sesi 10 sampai 15 menit dengan suhu awal, adegan dan
   kecerahan yang sama. Catat suhu, FPS dan patah-patah. Ikuti juga
   [langkah THERM-001](thermal.md#therm-001).
2. Uji setelan 60 FPS dan game di atas 60 FPS. Pastikan target tidak
   tertahan di bawah kemampuan game.
3. Uji game lain, termasuk pergantian setelan FPS saat bermain.

Lepas pengganti ini jika sumber resmi untuk kedua hook tersedia.
