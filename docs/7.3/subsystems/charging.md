<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Pengisian, TCPC dan suspend · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../validation/history/drivers.md#tcpc-dan-pengisian-sp093)

MT6375 meneruskan event melalui TCPC ke pengelola PD. Kaitkan status kontrak dan timer dengan [DT dan kebijakan pengisian](../firmware/165SP09/MODULES.md#usb-c-power-delivery-dan-pengisian).

## Investigasi

### CHG-001

**Penolakan suspend oleh MT6375** · Diterapkan

Dalam sembilan percobaan `s2idle`, satu terhenti dengan `ccci_fs`
aktif. Delapan lainnya terhenti pada tahap persiapan TCPC selama
sekitar 52 detik. Berikut cuplikan kernel 7.3.5 sebelum perbaikan.

```text
[  232.236956] mt6375-tcpc 11280000.i2c:mt6375@34:tcpc: PM: device_prepare(): mt6375_tcpc_check_suspend_pending [tcpc_mt6375] returns -16
[  232.236985] mt6375-tcpc 11280000.i2c:mt6375@34:tcpc: PM: not prepared for power transition: code -16
```

Di SP20, `tcpc_class.ko` memeriksa `suspend_pending`, `pending_event`
dan bit timer di `tcpm_check_suspend_pending`. Ketiganya tetap dapat
menghasilkan `-EBUSY`. Log lama tidak menyebut pemeriksaan mana yang gagal.

Stock menggunakan `alarm_start_relative`. Di pin 7.3, `alarm_start_timer`
mengembalikan `false` jika waktu sudah lewat dan callback tidak dijadwalkan.
Timer `TYPEC_RT_TIMER_PE_IDLE` memakai jeda nol. Waktu respons PD juga
bisa habis setelah dikurangi durasi I/O. Mengabaikan hasil itu membuat
event hilang dan penghitung suspend tertahan. Device `dba60751dcc4`
meneruskan kedaluwarsa langsung ke antrean timer yang sama. Alarm mode
daya rendah tidak mengambil atau melepas hitungan milik operasi lain.

Untuk uji perangkat, bandingkan suspend tanpa kabel dan setelah melepas
USB. Periksa pengisian, negosiasi PD dan OTG setelah bangun. Jika masih
ditolak, bedakan transaksi TCPC aktif, event PD dan timer tertunda
sebelum menilai dampaknya pada baterai.

Lihat [bukti alarm](../validation/history/drivers.md#mt6375-dan-suhu-kamera) dan [simulasi bersama kamera](../validation/regression.md#uji-host-mt6375-dan-suhu-kamera).

### CHG-002

**Kontrak USB-PD, PE5 dan pelepasan TCPC** · Diterapkan

DT gabungan SP09 memakai `dpm-caps` aktif, `pd,charging-policy=0x21`,
source PDO `0x26019032` dan `0x260190c8`, tanpa
`attempt-enter-dp-mode` dan tanpa flag deteksi benda asing. Kedua source
PDO adalah fixed 5 V untuk 0,5 A dan 2 A; negosiasi mempertahankan peran
daya/data dan USB comm. Deteksi air serta tipe kabel tetap diminta lewat
`tcpc,en-wd` dan `tcpc,en-ctd`. Jangan memaksa flag DP/FOD lama.

PE5 membaca `idvchg_term=425`, `idvchg_pps_term=1200` dan
`project_power=45` dari DT. Pada rasio konversi 2:1, sembilan baris FFC
menghasilkan batas 425 mA pada jalur RFC/PPS; `idvchg_pps_term` hanya
dipakai untuk log. `tc_pep50` terikat melalui fallback nama platform
`pe5`; DT dan source pengisian tidak diubah.

Device `0dbc39ad6060` mempertahankan `explicit_contract` setelah
Source_Capabilities baru, membersihkan work, notifier baterai, thread,
workqueue dan wakeup TCPC sebelum `device_unregister`, serta
menyelesaikan pelepasan semua port di `rt_pd_manager_remove_helper`.
Uji host `check-tcpc-lifecycle.py` lulus dengan GCC dan Clang.

Yang belum diport atau perlu keputusan terpisah:

- Model refcount `tcpc_dev_put`, `tcpc_reattach_init_work` dan
  `kmemdup` drv_data ala stock. Konsumen lookup di X6871 lebih dari dua
  modul; tanpa penyeimbangan referensi, model ini berisiko menahan
  referensi permanen. Belum ada kebutuhan runtime unbind yang terbukti.
- Poll `device_is_bound()` sebelum IRQ ala SP09. Simbol tidak ada di KMI
  atau daftar izin lokal; DT X6871 tanpa `pko-sync-state` dan urutan
  muat memakai `tcpci_late_sync`.
- Revisi discard/retry VDM 2.0.34 dan refactor APDO/PPS-source,
  `allow_otg_highv_soc`, serta `enable_div2_reverse_test`. Mode uji
  terakhir tidak punya konsumen di X6871 dan tidak diaktifkan.
- Paritas tabel timer dan konfigurasi PD (`SENDER_RESPONSE`,
  `SOURCE_START`, `SAFE5V_DELAY`, `UFP_FLOW_DELAY`). Nilai stock SP09
  sudah dicatat di [audit acuan](../firmware/165SP09/SOURCES.md#audit-acuan-uji-host),
  tetapi perubahan belum diterapkan tanpa bukti regresi perangkat.
- Telemetri `tc_trancare`/`tranlog` (`port_burning`, efisiensi PE50,
  `tbat_end`). Source dan daftar muat 7.3 belum memuat provider
  `port_burn`; menambah properti numerik sebagian berisiko salah
  sasaran.

Uji perangkat USB data, PD, OTG, cabut-pasang setelah resume dan
suspend/resume belum dijalankan.

Catat perubahan peran dan kontrak saat sambung, lepas, lalu sambung ulang. Bila muncul garis layar, pisahkan reproduksi [DISP-005](display.md#disp-005).
