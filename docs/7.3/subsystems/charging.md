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
`pe5`. Batas daya dan DT tetap mengikuti stock.

Device `0dbc39ad6060` mempertahankan `explicit_contract` setelah
Source_Capabilities baru, membersihkan work, notifier baterai, thread,
workqueue dan wakeup TCPC sebelum `device_unregister`, serta
menyelesaikan pelepasan semua port di `rt_pd_manager_remove_helper`.
Uji host `check-tcpc-lifecycle.py` lulus dengan GCC dan Clang.

#### Respons konfigurasi USB saat kontrak PD aktif

Pada [165SP09](../firmware/165SP09/SOURCES.md#kontrak-pd-pada-ep0),
`usb0@11201000` tidak memiliki `typec-name` dan `typec-port-name`.
Akibatnya `mtu3_is_usb_pd()` mengembalikan `-EOPNOTSUPP` saat
`SET_ADDRESS`. Status kontrak juga bisa berubah setelah alamat ditetapkan.

Device `18c20d0c685b` membaca `explicit_contract` pada permintaan standar
`GET_DESCRIPTOR(CONFIGURATION)` di `11201000.usb0`. Saat kontrak aktif,
MTU3 memasang bit self-powered dan menulis nol ke `bMaxPower` pada salinan
awal paket pertama. Buffer permintaan, konfigurasi gadget dan batas arus
pengisian tetap utuh. Pembacaan delapan byte hanya memuat perubahan bit.
Jalur ini mengandalkan antrean sinkron dari callback setup gadget komposit.

MTU3 dimuat lebih awal. Karena itu `tcpc_mt6375` bergantung pada `mtu3`
dan menyediakan penanda kontrak port 0 setelah inisialisasi IRQ di MT6895.
Spinlock melindungi pembacaan dan pencabutan referensi sebelum pelepasan
atau shutdown. Tanpa penanda, EP0 mengirim respons gadget apa adanya.

Setelah [uji host](../validation/regression.md), bandingkan enumerasi
USB data pada stock dan kandidat dengan host yang sama. Catat status
kontrak saat permintaan, termasuk setelah cabut-pasang dan resume.
Tanpa kontrak, periksa nilai awal dari configfs. Dengan kontrak, periksa
bit 0x40 dan `bMaxPower=0` untuk pembacaan sembilan byte serta deskriptor
lengkap. Verifikasi juga ADB, MTP dan OTG. Lepas jalur khusus ini bila
dukungan native memberikan hasil yang sama pada kedua kondisi.

#### Urutan BC1.2, TFCP dan attach PD

Pada 165SP09, `pd_put_cc_attached_event` dan `typec_handle_pd_wait_bc12`
menunggu jenis USB dari `charger` dan hasil deteksi `tfcp_adapter` sebelum
mengirim event sink ke mesin PD. Deteksi selesai belum berarti adaptor
mendukung pengisian cepat.

Device `163be6f42004` memakai timer 50 ms untuk sink dan debug accessory
sink di MT6375 dengan referensi `charger` ke `tc_chgtype`. Inisialisasi PD
tetap berjalan bila charger terlambat terdaftar. Peran source langsung
diteruskan. Pencabutan membatalkan timer dan pemeriksaan ulang mengabaikan
tick lama jika timer untuk sambungan baru sudah aktif.

- Tunggu jenis USB sampai 20 pemeriksaan, sekitar 1 detik. Seperti stock,
  lanjutkan jika adaptor TFCP belum terdaftar dan syarat USB terpenuhi.
- Jika TFCP belum selesai, batasi **total** penantian hingga 40 pemeriksaan
  per sambungan, sekitar 2 detik. Ini batas percobaan 7.3 untuk mencegah
  timer terus menahan suspend. Di jalur stock yang diperiksa, angka 20
  hanya membatasi penantian jenis USB. Saat batas total tercapai, driver
  mencatat `TFCP detection timed out` dan meneruskan event.
- `tcpc_class` bergantung pada `tc_adapter_class`. Modul `pca_tfcp_ta`
  tetap dapat terdaftar belakangan. Callback deteksi memakai penguncian
  yang sama dengan unregister. Setiap lookup melepas referensinya.

Bandingkan dengan device `e81e8c015b4f` pada adaptor bawaan, USB-PD/PPS
dan USB data. Catat waktu ke kontrak pertama, kejadian batas waktu,
perubahan peran, cabut-pasang cepat, OTG dan suspend setelah kabel lepas.
Periksa [CHG-001](#chg-001) bila PM kembali menolak suspend. Uji host
tidak mengukur waktu negosiasi fisik.

#### Perubahan yang masih ditunda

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
- Nilai dasar `SENDER_RESPONSE`, `SOURCE_START` dan `VSAFE5V_DELAY` pada
  [SP09](../firmware/165SP09/SOURCES.md#audit-acuan-uji-host) masing-masing
  25, 40 dan 80 ms. Port mempertahankan 24, 20 dan 20 ms sampai ada
  bukti regresi perangkat. `UFP_FLOW_DELAY` sudah sama, 300 ms.
- Telemetri `tc_trancare`/`tranlog` (`port_burning`, efisiensi PE50,
  `tbat_end`). Source dan daftar muat 7.3 belum memuat provider
  `port_burn`; menambah properti numerik sebagian berisiko salah
  sasaran.

Uji perangkat USB data, PD, OTG, cabut-pasang setelah resume dan
suspend/resume belum dijalankan.

Catat perubahan peran dan kontrak saat sambung, lepas, lalu sambung ulang. Bila muncul garis layar, pisahkan reproduksi [DISP-005](display.md#disp-005).

### CHG-003

**Pemadaman setelah charger dicabut saat ponsel mati** · Diterapkan

Dalam mode pengisian saat ponsel mati (KPOC), `kpoc_power_off_check`
memanggil `ksys_sync_helper` sampai 20.000 kali tanpa jeda sebelum
mematikan perangkat. Thread pengisian tertahan selama itu dan pemasangan
ulang charger tidak membatalkan pemadaman.

Device `707b226b5f0e` memakai delayed work seperti `kpoc_power_off_work_func`
di `tc_charger_framework` [165SP09](../firmware/165SP09/SOURCES.md). Uevent
dikirim tiap 2 detik dan perangkat mati setelah 30 detik. Pemadaman batal
jika VBUS atau tipe charger terdeteksi lagi. Dua hal berbeda dari stock:

- Work membaca tipe charger langsung. `tc_is_charger_on` di stock juga
  menjalankan proses pasang dan cabut sehingga dapat berbenturan dengan
  thread pengisian.
- Wakeup source ditahan selama hitung mundur agar suspend tidak menunda
  pemadaman.

Simulasi host dengan fungsi dari sumber lulus untuk pemadaman, pembatalan
dan penundaan saat suspend. Pada perangkat, cabut charger saat ponsel mati
dan pastikan mati dalam sekitar 30 detik. Ulangi dengan memasangnya lagi
sebelum waktu habis.

### CHG-004

**Bypass charging tetap mengisi baterai** · Diterapkan

DT 165SP09 mengaktifkan `support_allround_bypass`. Di stock, nilai `1` pada
`bypass_charger` menghentikan PE5, mencegahnya mulai lagi dan membatasi
arus baterai ke 300 mA. Port hanya mengenal antarmuka lama yang membaca
`1` sebagai satu persen, sehingga PE5 tetap berjalan pada arus minimum.

Device `9001f8b117b7` membaca properti itu dan menerima nilai `0` dan `1`.
PE5 dihentikan dari thread pengisian yang juga memulainya. Batas 300 mA
dilepas saat kabel dicabut. Stock membiarkannya tertinggal untuk
pengisian berikutnya. Papan tanpa properti ini tetap memakai antarmuka lama.

Log perangkat yang ada tidak merekam penulisan ke node ini. Nilai yang
dikirim framework saat bypass dinyalakan dari menu game belum diketahui.
Pada perangkat, bandingkan arus baterai sebelum dan sesudah menulis `1`
saat PE5 aktif. Tulis `0` dan pastikan PE5 kembali berjalan.

Selisih lain yang ditunda: stock menulis ulang register `0x0b` HL7139A
bila bit FET pelindung VBUS hilang. Bit itu aktif secara bawaan dan driver
tidak mematikannya. Tinjau kembali bila log PE5 menunjukkan bit itu hilang
atau pengisian cepat sering terputus.

### CHG-005

**Panjang pesan netlink baterai tidak diperiksa** · Diterapkan (bukti host)

`mtk_bm_netlink_handler` di `mtk_battery_manager.ko` memakai `ret_data_len`
dari pengirim sebagai ukuran buffer balasan. Nilai yang terlalu kecil
membuat balasan ditulis melewati buffer. Panjang pesan masuk juga tidak
diperiksa. Fungsi yang sama di stock 165SP09 memiliki celah serupa.

| Device | Perubahan |
|---|---|
| `2e11c13d7e52` | Buffer permintaan dan balasan selalu berukuran penuh. Pesan pendek diisi nol, dan pesan tanpa header lengkap ditolak. |
| `eae173c18958` | `instance_id` 1 ditolak bila baterai kedua tidak ada. Sebelumnya perintah log dan PID membaca pointer NULL. |

Bentuk pesan berikut dibaca dari `libfgauge_gm30.so` stock 165SP09, MD5
`24cc4d9b9d00ef8a30fa01f1e0b1f9f6`. Semuanya tetap diterima.

| Jenis | Isi pesan | `ret_data_len` |
|---|---:|---:|
| Bilangan | 36 byte | 4 |
| Data berpotongan | 2.092 byte | 2.060 |
| Log | 33 byte ditambah panjang teks | 2.060 |

**Jangan memakai `nlmsg_ok()` di sini.** Daemon membulatkan `nlmsg_len` ke
kelipatan empat tanpa mengirim byte tambahannya, sehingga banyak pesan log
yang sah akan ditolak. Driver memakai jumlah byte yang diterima.

[Donor Samsung MT6835](../firmware/165SP09/SOURCES.md#donor-samsung) hanya
menolak pesan pendek dan `ret_data_len` di atas `AFW_MSG_MAX_LEN`, tanpa
batas bawah.

Uji host GCC dan Clang dengan sanitizer menjalankan kode lama dan baru.
Kode lama gagal pada tujuh kasus rusak. Kode baru lulus semuanya dan tetap
menjawab ketiga bentuk pesan stock.

Policy SELinux stock melarang aplikasi biasa membuka `netlink_socket`.
Beberapa layanan sistem dan vendor selain `fuelgauged` diizinkan. Belum ada
gejala yang dikaitkan dengan celah ini. **Fungsi baterai belum diuji di
perangkat dengan perubahan ini.**

Device `f5d14953ae9b` membatasi indeks dan ukuran data di dalam pesan untuk
enam perintah baca dan tulis. Pemeriksaan itu terpisah dari panjang pesan.

### CHG-006

**Data belum tersimpan saat daya dimatikan karena baterai habis** · Diterapkan (bukti host)

Pada SOC 1% ke bawah, `mtk_low_battery_throttling.ko` memeriksa tegangan
setiap 20 detik. Daya dimatikan setelah empat pemeriksaan berturut-turut
berada di level terendah. X6871 memakai jalur ini karena DT tidak memuat
`pt-shutdown-enable`, dan driver lalu mengaktifkannya.

Port memanggil `orderly_poweroff(true)`. Android tidak memiliki
`/sbin/poweroff`, sehingga kernel memulai sinkronisasi asinkron dan
langsung mematikan daya. Data yang belum ditulis bisa hilang.

Device `4c00478a9fd8` mengikuti urutan stock 165SP09. Driver menunggu
sinkronisasi filesystem selesai, kecuali saat suspend berlangsung, lalu
memanggil `__hw_protection_trigger` dengan batas paksa 10 detik.

Uji host GCC dan Clang menjalankan `pt_check_power_off` asli dengan
[skrip ini](../../../profiles/7.3/tests/charging/check-pt-poweroff.py).
Kode lama gagal karena tidak ada sinkronisasi. Kode baru juga lulus saat
tegangan pulih, saat suspend dan pada mode pengisian ketika ponsel mati.
**Pematian daya di perangkat belum diuji (NOT RUN).**
