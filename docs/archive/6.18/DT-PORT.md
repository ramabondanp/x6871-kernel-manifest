<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Riwayat pemetaan driver X6871 dari 6.12 ke 6.18

Catatan ini menjelaskan hasil awal di [inventaris perangkat](../../hardware/DEVICES-FULL.md).
Lihat [status 6.18](../../6.18/STATUS.md) dan [status 7.3](../../7.3/STATUS.md)
untuk bukti pengujian pada tiap profil.

## Lampu flash dan layar

Pada `frag@53`, DTBO memakai `mediatek,ocp81375_v4l2` dan
`mediatek,sgm37864_v4l2`. Modul stock memuat alias bersufiks `_v4l2`.
Sumber awal 6.12 hanya mencocokkan nama tanpa sufiks, sehingga lampu
flash dan senter tidak berfungsi. Tabel `ocp81375_of_table`,
`sgm37864_of_table` dan `aw36515_of_table` kemudian menerima kedua
bentuk. Periksa alias modul hasil build bila gejala ini muncul lagi.

Pada `frag@45`, berkas `iris_i2c.c` dan `iris_i3c.c` masuk ke
`mediatek_drm_v1.ko`. Kedua baris [Pixelworks Iris](IRIS-RE.md)
dikoreksi setelah menelusuri aturan build.

## Node tanpa pasangan langsung

Tujuh node pada pemetaan awal berlabel `tidak ada`. Penelusuran konsumen
menjelaskan fungsi masing-masing.

| Node | Hasil penelusuran |
|---|---|
| `/tran_sensor_cust` | Dukungan `mediatek,tran_sensor` masuk lewat port `sensorhub.ko`. Lihat [analisis SCP](SENSORHUB-RE.md) dan [implementasi host](SENSORHUB-PLAN.md). |
| `frag@37/tc_trancare` | Modul stock meneruskan telemetri pengisian daya ke `transsion_tranlog.ko`. `tc_charger_framework` menyediakan `battery_health_percent`, `battery_health_level` dan `tran_battery_cycle`. |
| `frag@37/tc_adapter_control` | `tc_misc_intf.c` mencari node data ini dengan `of_find_compatible_node`. Pengisi daya juga memakainya di `tc_basic_charger.c` dan `tc_auto_test.c`. |
| `frag@31` | DT memakai `tc_pe5`, sedangkan driver `tc_pep50.ko` di stock dan hasil port memakai `tc,pe5`. |
| `frag@73` | Pengendali EINT induk menangani `mediatek,md1_sim1_hot_plug_eint-eint`. |
| `/spmi@1c804000/mtee_svp/MTEE` | Flag `mediatek,mtk_svp_on_mtee_support` untuk TEE dan userspace. |
| `/spmi@1c804000/mtee_svp/SecureVideoPath` | Flag `mediatek,mtk_sec_video_path_support` untuk TEE dan userspace. |

## Batas pemetaan awal

Parser lama melewatkan nama node seperti `mminfra-debug@0x1e827000`.
Akibatnya satu baris memakai path induk `/soc` dan 206 path berikutnya
kehilangan awalan `/soc`. Pemetaan awal juga menghitung semua 978 entri
sebagai aktif. Inventaris kini memisahkan status dari hasil pencarian
driver dan mempertahankan seluruh entri untuk perbandingan.
