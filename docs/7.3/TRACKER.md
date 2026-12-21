<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Isu dan batas verifikasi 7.3

**Prioritas · [Audit kandidat](BUILD.md#uji-lokal-dengan-satu-build) dan uji regresi subsistem**

Periksa [status kandidat](STATUS.md) dan [bukti uji sebelumnya](STATUS.md#status-uji-perangkat-dan-subsistem)
sebelum menelusuri gejala. [Riwayat teknis](../archive/7.3/TRACKER-HISTORY.md)
menyimpan kutipan log, commit perbaikan dan keputusan sebelumnya.

## Transsion UX

HAL sudah mengakses `/dev/trans_sched`. Dari 65 kegagalan
`SET_TARGET`, 59 memakai `0x4000ff` dan enam memakai `0x500440`.
Kedua tag itu belum diterima port awal.

```text
12-19 23:54:03.098  1678  1678 D uas-service: curr state: 1, new state: 2047
12-19 23:54:13.028  1678  2850 E uas-service: ioclt error: fd=4 cmd=1075336211 ux_data->pid=2377 ux_data->ux_tags=0x4000ff
12-19 23:54:15.329  1678  1700 E uas-service: ioclt error: fd=4 cmd=1075336211 ux_data->pid=3490 ux_data->ux_tags=0x500440
```

Port mempertahankan akses ioctl untuk HAL 64-bit dengan UID efektif root.
Permintaan `0x7ff` mengaktifkan UX dan Binder satu arah (`0x3`).
`0x4000ff` memasang penanda pengirim tanpa menaikkan prioritas.
`0x400000` melepas penanda saja. `0x500440` juga meminta prioritas UX.

Pada [jalur Binder satu arah](../../experiment/7.3/patches/common-7.3/binder/RUST-BINDER.md#binder-satu-arah),
pengirim bertanda dapat meneruskan permintaan ke proses dengan UID
10001–10998. Setelah pengiriman berhasil, thread penerima tanpa kelas UX
memakai tag pemimpin proses tujuan atau nilai cadangan `0x523`, ditambah
bit berbagi `0x10000`. Tag sementara dilepas saat kembali mengambil kerja
proses, saat thread dilepas atau saat mode dimatikan. Tag eksplisit HAL
tetap diutamakan. VIP tetap mengambil keputusan lebih dahulu saat wakeup.

Port belum mencakup pewarisan UX Binder sinkron, pemilihan calon penerima
sebelum pengiriman, jalur khusus SurfaceFlinger, futex, lock, boost berkala,
penyeimbangan beban dan XMU. Pada uji 165SP09, periksa dua tag di atas
serta pelepasan prioritas setelah pergantian aplikasi dan saat thread
keluar. Bandingkan latensi frame, daya dan suhu pada beban yang sama.
Lihat [batas simulasi](STATUS.md#transsion-ux).

## MT6375 dan suhu kamera

### Penolakan suspend oleh MT6375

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

### Suhu kamera utama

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
ditambahkan. Lihat [hasil uji](STATUS.md#mt6375-dan-suhu-kamera).

## TCPC dan pengisian 165SP09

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
  sudah dicatat di [audit acuan](sp09/SOURCES.md#audit-acuan-uji-host),
  tetapi perubahan belum diterapkan tanpa bukti regresi perangkat.
- Telemetri `tc_trancare`/`tranlog` (`port_burning`, efisiensi PE50,
  `tbat_end`). Source dan daftar muat 7.3 belum memuat provider
  `port_burn`; menambah properti numerik sebagian berisiko salah
  sasaran.

Uji perangkat USB data, PD, OTG, cabut-pasang setelah resume dan
suspend/resume belum dijalankan.

## Present fence DRM v1

Trace sebelum perubahan memuat empat frame terlambat berlabel
`Display HAL` dengan penyelesaian SurfaceFlinger tepat waktu. Pada 120 Hz,
jeda antar-wakeup IRQ worker `signal_fence` di sekitar akhir frame adalah
16,70–16,77 ms. Worker mendapat CPU dalam 32–138 µs. Satu `AtomicCommit`
selama 8,258 ms mencakup tidur D 7,521 ms. Saat OFF, worker mengalami
tidur D 141,059 ms. Fungsi pemblokir dan identitas fence belum diketahui.

```text
Ftrace event failed: dma_fence/dma_fence_init
Ftrace event failed: dma_fence/dma_fence_signaled
Ftrace event unknown: drm/drm_vblank_event
```

| Commit device | Perubahan |
|---|---|
| `39d227623bda` | Simpan indeks present sekali. Lewati backup, vote daya dan pelepasan untuk `U32_MAX`. Sebelumnya callback dapat membaca nilai sisa alokasi. |
| `fd0116a4d96f` | Alokasikan entri bersama frame dan keluarkan kepala FIFO di bawah spinlock. Pencarian lama membandingkan padding struct dan bisa membebaskan alamat yang salah saat tidak ada kecocokan. |
| `ea9ac25ddfd1` | Tambahkan [pengukuran per tahap](BUILD.md#uji-present-fence-drm-v1) untuk menguji keterlambatan CMDQ, antrean dan lock. |

Pada [stock 165SP09](sp09/SOURCES.md), `llvm-objdump` memperlihatkan
dua panggilan `mtk_drm_get_cb_data` di worker pada `0x8c518` dan
`0x8c524`. Jalur VDO dapat melepas present fence sebelum lock commit.
Waktu tunggu lock saat OFF belum membuktikan fence tertahan selama itu.
Periksa trace baru sebelum mengubah prioritas, urutan pelepasan atau
timeout PM. Kedua cacat source belum terbukti memicu empat frame tadi.

## Penantian daya DRM 165SP09

Stock SP09 memakai `schedule_timeout` dengan batas 10 detik pada
`mtk_atomic_commit`, `mtk_drm_crtc_wk_lock` dan
`mtk_drm_ioctl_mml_gem_submit`. Setelah batas itu stock melanjutkan
commit, tetap mengambil wakelock walau log menyebut “skip wakelock”,
dan tetap melanjutkan submit MML. Port sebelumnya menunggu tanpa batas
dan melanjutkan akses register saat domain daya masih suspend.

Device `e0b0dd249788` menambahkan penantian berbatas untuk ketiga jalur.
Commit yang gagal menunggu dibatalkan sebelum `flush_work`, kunci CRTC
dan akses register; prepared planes dilepas dan `commit.lock` serta
hotplug state dikembalikan. Jalur shutdown aktif juga melepas prepared
planes. Wakelock dilacak per CRTC sehingga acquire yang gagal tidak
menyebabkan `__pm_relax` atau penghitung negatif. Submit MML kembali
dengan galat sebelum alokasi. Sinyal yang datang saat domain masih
suspend kini menghasilkan galat; stock mengabaikan sinyal sampai timeout.

Batas pemeriksaan:

- Penantian `mtk_atomic_commit` untuk flush MML tetap memakai `schedule`
  tanpa timeout di stock dan port; hanya aktif pada jalur MML.
- Jalur AOD dan `mtk_drm_crtc_atomic_resume` kini berhenti bila wakelock
  gagal diambil, tetapi pemeriksaan status daya pada pemanggil lain di
  luar tiga fungsi belum diklaim lengkap.
- Pelepasan wakelock dengan `poll_power_cnt` negatif tetap menurunkan
  penghitung tanpa `__pm_relax` seperti stock; belum diuji perangkat.
- Handler CMDQ port memuat jalur error `cmdq_task_handle_error` seperti
  SP09 dan alias `mml_color0`/`mml_tdshp0` cocok dengan DT. Ukuran
  `ext_params` panel port 66.408 B, berbeda dari stock SP09 67.944 B dan
  SP20 67.928 B; jangan mencampur modul panel/DRM stock dengan port.
- Timeout stock belum membuktikan penyebab hang atau glitch di perangkat.

## Pemulihan resource JPEG 165SP09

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
  di [audit acuan](sp09/SOURCES.md#audit-acuan-uji-host).
- `TranFlashConfig.json` SP09 mengubah `type` SGM37864 dari 2 ke 1;
  setelah konversi ID `(0,0,1)` cocok dengan DT, sedangkan OCP81375
  tetap `(0,0,0)`. Chip unit belum dikonfirmasi.
- Jalur CCU aman memakai `lib3a.ccu_dummy` dan SMC; `lib3a.ccu` berbeda
  antara rilis dan `firmware/ccu.img` hanya ada di dump SP09, tetapi
  pemakainya belum terbukti statis.

Batas: remove saat decode aktif, shutdown dan probe ulang belum diuji
perangkat. Referensi `of_find_device_by_node()` untuk device larb masih
disimpan tanpa `put_device()` seperti source lama.

## Panel RM69220

### AOD gelap dan layar sulit dibangunkan

Pada `179af7855857`, driver mengandalkan callback khusus AOD untuk
mengatur kecerahan selama doze. Tabel inisialisasi mengirim `51 00 00`.
Jalur LED biasa kemudian menyimpan level baru dan kembali sebelum
menulis `0x51`. Jika level untuk membangunkan layar masuk sebelum
`panel_doze_disable`, level itu juga hilang. Callback keluar dari doze
hanya menghapus penanda AOD.

Contoh urutan permintaan dari log perangkat, tanpa identitas image
yang bisa dicocokkan dengan commit modul.

```text
[  537.665140] leds_mtk led_debug_log(387) :[Light] Set lcd-backlight directlyT:535.975,L:12 L:12 map:12    T:537.665,L:1062 L:1062 map:1062
[  537.707650] [LCM] panel_doze_disable enter
```

Commit `381cd3a9ec01` mengirim level melalui jalur LED yang sama selama
doze. Pertahankan pengujian kedua urutan saat bangun, termasuk setelah
FOD. Lihat [hasil dan batas verifikasi](STATUS.md#panel-rm69220).

### AOD terlalu redup

Pada tiga rekaman, SystemUI gagal membaca tabel doze melalui
`/sys/kernel/tran_display/lcm_doze_backlight` dengan `ENOENT`. Contoh
saat layar masuk doze pada 7.3.5.

```text
DozeBrightnessController: AutoBrightnessHelper init levels count = 0 brightnessConfigArray=[-1] luxThresholdsConfigArray=[10, 10]
android.hardware.lights-service.mediatek: write 12 to /sys/class/leds/lcd-backlight/brightness, result: 0
lcm_setbacklight_cmdq level = 12, mapped_level = 13 dimming_status = 100
```

Pada SP20, DTBO fragment 19 menetapkan `doze_backlight = <3 5 7 27>`.
Modul DRM menerbitkan tabel ini dan menyediakan jalur khusus AOD.
Disassembly `panel_set_aod_light_mode` dengan `llvm-objdump` menunjukkan
kode panel 62 untuk input 1–99, 87 untuk 100–299 dan 344 mulai 300.
Angka dalam DTBO adalah konfigurasi untuk Android. Kode DCS di atas
berlaku untuk input yang sampai ke callback panel.

Device `aae55a8d79be` menerbitkan tabel dari node panel aktif. DRM v1
memakai callback AOD RM69220 X6871 dalam paket CMDQ yang sama hanya
untuk level positif ketika DSI dan CRTC sama-sama dalam doze. Level nol,
permintaan setelah CRTC keluar doze dan kegagalan callback tetap
mengikuti jalur biasa. Periksa khususnya urutan CRTC, permintaan LED
dan `panel_doze_disable` saat bangun. Lihat [batas uji](STATUS.md#panel-rm69220).

### Garis dan gambar bergerak

Garis dan gambar bergerak pernah muncul saat kecerahan turun dan FOD
ikut gagal sementara. Gangguan juga dilaporkan pada kernel stock dan
di bootloader setelah reboot paksa. Gejala ini belum cukup untuk
menyimpulkan suplai panel terputus atau satu komponen rusak.

Pada 7.3, garis kembali setelah beberapa menit memakai powerbank dan
berangsur hilang setelah kabel dicabut. Warna hijau di tepi layar saat
redup hilang ketika kecerahan dinaikkan. Belum ada rekaman saat kejadian
yang menghubungkan kedua gejala atau memastikan versi firmware saat itu.

#### Adaptasi panel 165SP09

Perbandingan dengan [modul stock 165SP09](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310)
memakai `llvm-objdump` dan emulasi ARM64. Pada device `aae55a8d79be`,
perintah kecerahan sebelum konversi Iris cocok dengan stock untuk
5.120 level naik lalu turun di luar AOD. Log terdahulu menunjukkan
Android memilih koefisien cadangan dan mengalami masalah memuat komponen
HDR. Log tersebut tidak membuktikan bahwa HDR aktif saat gangguan.

```text
12-18 23:27:02.810  2181  2181 W TranClassInfo: java.lang.ClassNotFoundException: com.transsion.display.tranhbm.TranHBMComponentImpl
12-18 23:27:14.799  2181  2365 W ColorDisplayService: getStringArray: zzzz_config_eyecare_level_to_coefficients no matching items for mPanelName= (read lcm_name), fallback to original 6 items
```

| Commit device | Perubahan yang diuji di host |
|---|---|
| `4d3ff6334dc8` | Sediakan nama driver melalui `lcm_name` meski tabel doze tidak tersedia. |
| `f0c63b3e6355` | Terima 0 atau 1024 untuk status 0 dan notifikasi 6, serta 1 atau 2048 untuk status 1 dan notifikasi 5 di `lcm_dimming_state`. Simpan permintaan yang masuk saat perintah sebelumnya dikirim. |
| `f6ac8a4c6c9f` | Pada halaman awal, kirim `2F 00` untuk 144 Hz, `2F 05` untuk 120 Hz dan `2F 06` untuk 60 Hz. Cabang 40 Hz memakai kode 60 Hz tanpa menambah mode baru. |

[Init stock](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor/etc/init/hw/init.mt6895.rc#L450)
mengatur akses dimming. [Layanan HDR](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/system_ext/framework/tranhbm.jar)
memiliki jalur tulis. [Periksa node setelah boot](BUILD.md#uji-host-panel-rm69220)
dan cocokkan dengan aktivitas layanan pada firmware target.

Sejak `e2fb7da0b724`, inisialisasi penuh mengikuti SP09. Setelah
`0x29` dan jeda 20 ms, driver mengirim ulang `0x51` jika inisialisasi
berhasil dan kode kecerahan terakhir positif. Kode ini bisa berasal dari
jalur normal atau AOD. Dalam 12 inisialisasi terdahulu, level terakhir
nol pada 144 Hz sehingga tidak akan ada pengiriman ulang. Uji juga
level positif dan periksa kemungkinan kilatan saat bangun setelah AOD
atau FOD. Jalur bangun awal selama doze tetap seperti `381cd3a9ec01`.

Pada kedua jalur gamma, stock memilih bank sebelum
mengaktifkan LUT. Port membalik urutan per sisi. Pertahankan urutan
port sampai ada bukti yang mengaitkan perubahan bank dengan batas warna
lurus di tengah layar. Kurva kecerahan dan tegangan tetap.

#### Pembanding historis SP20

Pembanding memakai modul ARM64 dari `vendor_boot` X6871 SP20
(`4a74bdd85d3f`), varian panel `144hz_x6871`. Hasil pembacaan dengan
`llvm-objdump` mendasari perubahan berikut.

| Jalur | Perilaku yang perlu diperiksa |
|---|---|
| Daya | Nyalakan DVDD dan VCI sebelum konfigurasi DSI. Lepas VCI lalu DVDD setelah ULPS dan pemadaman DSI. Pertahankan VDDI untuk sentuhan. |
| I²C 6 | ID 0x00 melewati penulisan RDIS. ID 0x04 dan 0x33 mengubah bit kanal terkait. Periksa juga sensor kamera yang berbagi pengendali. |
| Kecerahan dan FOD | Input 4095 menghasilkan 3315. Alpha tetap mulai pada 3316. Saat keluar dari HBM dalam AOD pada kode 363 ke atas, periksa jeda CMDQ 35 ms sebelum peredupan kembali aktif. |
| Perubahan refresh rate | Cocokkan indeks mode Iris sebelum pengiriman perintah panel pada jalur HFP dan VFP. Pantau timeout CMDQ dan underflow OVL. |

Jika gangguan kembali, catat waktu, kecerahan, mode layar, kondisi FOD,
audio dan log yang tersedia. Bandingkan tangkapan layar dengan foto
panel. Log permintaan daya tidak mengukur tegangan. Jika gangguan
bertahan sejak bootloader, periksa juga panel, konektor, Iris dan
suplai fisik. Lihat [status verifikasi](STATUS.md#panel-rm69220).

## Audit modul SP09.6–7

Audit statis membandingkan modul stock SP09 dengan source dan build
aktif. Tidak ada patch source atau daftar muat minimum yang terbukti dari
audit:

| Area | Temuan | Keputusan |
|---|---|---|
| Mali Avalon `a16w` | `kbase_mmu_sync_pgd_cpu` ada di source; migrasi halaman sengaja dimatikan untuk kernel ≥6.18; CSF port lebih baru; hook telemetri `tranmem`/GED tidak punya konsumen terbukti | Pertahankan source; verifikasi `mali_csffw.bin` SP09 dan log `ged`/fault |
| `mtk_heap_debug` | Stock SP09 menghapus kprobe proses/FD yang ada di SP20; port memuat kprobe dan kedua penanda EGL untuk memtrack | Pertahankan; verifikasi registrasi kprobe dan output `/proc` di perangkat |
| Thermal | `GameThermalEngineTypeList.xml` SP09 memakai jendela PCB 10 s, sampel 3 s, callback 6 s; `thermal_policy_20/21` baru dan terobfuskasi | Biarkan kebijakan di firmware; ukur TYPE aktif dan suhu sebelum tuning |
| Scheduler/FPSGO | `get_turn_point_freq` port sudah memanggil `pd_util2freq` seperti SP09; integrasi D9 cocok; selisih FPSGO/LOOM dan compiler dipisahkan | Pertahankan D9; perubahan tuning perlu bukti regresi |
| UFS dan penyimpanan | `disable-mcq` dan `rtff-mtcmos` ditangani; PM QoS dan quirk `THGJFJT1E45BATP` tersedia di common 7.3; fork storage stock 6.12 tidak diperlukan | Pertahankan common 7.3 dan `ufs-mediatek-mod`; verifikasi model UFS |
| Daftar muat | Urutan storage relatif sama dengan stock; `modules.load` tidak topologis tetapi `modules.dep` dan closure valid; tidak ada penyedia kritis hilang | Pertahankan daftar; jangan menambah urutan kosmetik |
| Firmware SOC7 | DT memilih `flavor-bin = "b"` sehingga varian `1b_1` digunakan, bukan `1c_1` | Gunakan firmware lengkap SP09; hash SP09 dicatat di laporan audit |
| Modul baru/varian | `exynos-hvm` beralias `samsung,exynos-hvm` tanpa DT X6871; panel X6861/CL8/CL9 tidak dipilih DT X6871 | Lewati dan catat; hanya X6871 yang dimuat |

Perbedaan `modules.load` menggantikan modul proprietary Transsion
(`tran_*`, `tc_trancare`, `fpsgo`, `game`, `task_turbo_v`) dan varian
panel/storage dengan padanan port. `cfg80211`, `mac80211`, `zram`,
`zsmalloc`, `wonder`, `incrementalfs`, `gpio-shared-proxy`, `tcp_bbr`
dan `coresight*` adalah perubahan daftar GKI 7.3, bukan penghapusan fitur
X6871. Perubahan daya antena HQA di WLAN adalah telemetri/QA dan bukan
bukti perubahan daya radio pengguna; jangan mengubah daya radio.

Verifikasi perangkat untuk GPU, thermal, memtrack, model UFS, UFS PM QoS,
Wi-Fi/Bluetooth flavor b, dan konsumen modul GKI belum dijalankan.

## Alokasi tabel swap

Pada log awal 7.3.5 dengan halaman 4 KiB, tiga alokasi order 0 gagal di
`swap_cluster_alloc_table` saat `shrink_folio_list` mencoba memindahkan
halaman ke swap. Satu terjadi di `kswapd0` dan dua saat proses aplikasi
melakukan reclaim langsung. Cuplikan dari kejadian kedua berikut memakai
waktu sejak boot.

```text
[  179.030387] ThreadPoolForeg: page allocation failure: order:0, mode:0xc0de0(GFP_KERNEL|__GFP_HIGH|__GFP_ZERO|__GFP_COMP|__GFP_NOMEMALLOC), nodemask=(null),cpuset=top-app,mems_allowed=0
[  179.030451] swap_cluster_alloc_table+0x58/0x1bc
[  179.030463] shrink_folio_list+0x7a4/0x10f8
[  179.030483] __alloc_pages_direct_reclaim+0x80/0x130
[  179.030623] Free swap  = 6639060kB
```

| Detik | Proses | Swap bebas (KiB) | Cache halaman bebas CPU lokal, DMA32 + Normal (KiB) |
|---|---|---:|---:|
| 114,27 | `kswapd0` | 7.472.776 | 7.856 + 812 |
| 179,03 | `ThreadPoolForeg` | 6.639.060 | 8.488 + 676 |
| 491,25 | `onPool-worker-5` | 5.884.620 | 944 + 820 |

Tabel swap memerlukan RAM. Saat reclaim, `PF_MEMALLOC` mencegah rekursi
di `__alloc_pages_slowpath` dan `__GFP_NOMEMALLOC` membatasi akses ke
cadangan darurat. Statistik diambil sesudah kegagalan. Jumlah halaman
di cache per CPU (PCP) memberi peluang untuk mencoba lagi, tanpa
menjamin bahwa halaman tersebut memenuhi syarat alokasi.

Pada boot berikutnya di 155SP20 dengan mitigasi PCP, kegagalan
terulang saat reclaim langsung. Setelah kegagalan, kedua zona mencatat
`local_pcp:0kB`. Zona Normal hanya memiliki 2.208 KiB bebas dengan
minimum 7.316 KiB. DMA32 memiliki 15.732 KiB bebas, di bawah cadangan
4.904 halaman (19.616 KiB) untuk alokasi dari Normal. Menguras PCP
lokal tidak menjamin ada halaman yang dapat digunakan. Nama thread
Binder menunjukkan konteks pemanggil saat page fault.

```text
[   87.304606] binder:2804_1: page allocation failure: order:0, mode:0xc0de0(GFP_KERNEL|__GFP_HIGH|__GFP_ZERO|__GFP_COMP|__GFP_NOMEMALLOC), nodemask=(null),cpuset=foreground,mems_allowed=0
[   87.304731] swap_cluster_alloc_table+0x44/0x218
[   87.304754] shrink_folio_list+0x7a4/0x10f8
[   87.304975] lowmem_reserve[]: 0 4904 4904
[   87.305068] Free swap  = 6854972kB
```

### Urutan patch swap

[Seri awal fork](../../experiment/7.3/patches/common-7.3/series) di atas
AOSP `01edf3f5566f` mengikuti urutan Linux 7.3.y untuk melindungi interval
ketika allocator melepas kunci. Log tidak membuktikan adanya balapan
akses. Pencarian Gerrit AOSP untuk `swap_cluster_alloc_table` dan
`mm/swapfile.c` di `android18-7.3-lts` tidak menemukan perubahan terkait
dengan Change-Id atau patch set untuk diambil.

| Urutan | Asal | Tujuan |
|---|---|---|
| 1 | [d55d8e8fc2eb](https://github.com/gregkh/linux/commit/d55d8e8fc2eb496a4946baa2f6ebd85e15505c7b) dari `f6f10d976c8a` | Lewati relokasi cluster yang belum memiliki tabel. |
| 2 | [751dddec9ed1](https://github.com/gregkh/linux/commit/751dddec9ed1d6185b58463815a9ff8e2b339e45) dari `103e9222968e` | Siapkan tabel pendamping sebelum menerbitkan tabel utama. |
| 3 | [704da61cdb93](https://github.com/gregkh/linux/commit/704da61cdb9398662662df3190f3c9ffa97c3363) dari `afc0507d6e15` | Periksa ulang kepemilikan cluster dan terbitkan tabel setelah mengambil kembali kunci. Memerlukan langkah 2. |
| 4 | [Patch lokal X6871](../../experiment/7.3/patches/common-7.3/mm/swap-reclaim-reserve.patch) | Cadangkan tabel swap dan memcg selama inisialisasi kernel untuk alokasi atomik yang gagal saat reclaim. Menggantikan drain PCP. |

Pada X6871, 32 halaman tabel dan 32 tabel memcg memerlukan 160 KiB
di luar overhead allocator. Kedua pool dipakai bersama lintas perangkat
swap. Setiap pengambilan memakai `mempool_alloc_preallocated` tanpa
menunggu dan membersihkan isi sebelum publikasi. Tabel utama baru
kembali ke pool setelah masa tenggang RCU. Pool dapat terisi kembali
dari tabel yang dilepas. Bila pool kosong atau gagal dibuat, jalur
retry biasa dan peringatan kegagalan akhir tetap berlaku.

Lepas masing-masing backport bila sudah ada pada pin. Lepas patch lokal
bila upstream menangani tekanan ini atau biaya memori melebihi manfaat.
Bandingkan jumlah kegagalan dengan stack yang sama, PSI memori, latensi
reclaim dan kejadian LMKD pada durasi serta beban serupa. Periksa juga
peringatan inisialisasi `swap: no cluster`. Lihat [batas uji](../archive/7.3/STATUS-HISTORY.md#tabel-swap).

## Scheduler dan DVFS

| Gejala atau pertanyaan | Pemeriksaan pertama |
|---|---|
| Frekuensi lambat mengikuti perubahan batas | Baca governor serta interval naik/turun policy 0, 4 dan 7. Bedakan permintaan `sugov_ext`, batas CPUFreq dan frekuensi yang dilaporkan driver. |
| Tersendat saat migrasi task | Bandingkan `util_avg` dan `runnable_avg` pada CPU asal dan tujuan. Catat keadaan runnable boost dan `UTIL_EST`. |
| Boost FPSGO atau clamp tidak sesuai | Cocokkan permintaan `UCLAMP_MAX` saat enqueue dengan nilai runqueue. Periksa batas thermal dan `FREQ_QOS_MAX`. |
| Pemilihan CPU lintas cluster | Cocokkan DT, mask domain `/proc/schedstat` dan cache sysfs. Model host belum membuktikan topologi fisik. |
| Gangguan setelah pergantian governor atau hotplug | Cari pembaca `sg_policy` setelah stop, termasuk CPU offline di `related_cpus`. Periksa apakah DPT v2 benar-benar aktif. |

Ikuti [diagnostik D9](../archive/7.3/SCHED-DVFS-D9.md#diagnostik-opsional) sesuai gejala.
Bila ada hang, pelanggaran batas thermal, atau regresi berulang, isolasi
perubahan dengan membandingkan beban yang sama terhadap
[acuan sebelum D9](../archive/7.3/SCHED-DVFS-D9.md#acuan-kode). Kembali ke pin terakhir
yang lulus bila diperlukan. Simpan data pembanding sebelum menyimpulkan
ada peningkatan performa.

## Regresi lain yang perlu dipantau

| Topik | Tindakan bila muncul gejala | Bukti |
|---|---|---|
| Foto malam hitam | Pastikan HAL membaca kode sensor. Bandingkan Malam otomatis, Super Malam dan HDR. Pisahkan dari hang pergantian mode kamera. | [Pemilihan model](../archive/7.3/TRACKER-HISTORY.md#320-foto-malam-hitam) dan [AI AF](../archive/7.3/TRACKER-HISTORY.md#319-d72-dan-kamera) |
| Video lanskap dan layar | Ulangi video kecil dengan komentar. Periksa posisi sebelum RSZ, perubahan FPS, kecerahan dan siklus layar. Jika status `0x5` kembali, ukur jeda commit dan frekuensi dump. | [RPO](../archive/7.3/OVL-UNDERFLOW.md#offset-rpo-pada-mt6895) dan [skenario uji](../archive/7.3/OVL-UNDERFLOW.md#verifikasi-perangkat) |
| Timeout fence Codec2 | Korelasikan waktu fence, penutupan dekoder dan CMDQ. Hubungan kausal dengan perubahan sinkronisasi panel P4 belum terbukti. | [Log P2 dan P4](../archive/7.3/BUILD-HISTORY.md#image-rujukan) |
| Workqueue 7.3 | Perbaikan sudah masuk kedua repo modul. Cek ulang flag lokalitas di `sensorhub` dan pemakaian antrean lama di `trace_mmstat` bila ada WARNING. | [Audit workqueue](../archive/7.3/TRACKER-HISTORY.md#3-isu-audit-modul--reproduksi) |
| Daya dan memori | Pisahkan peringatan `mtk-scpsys`, clk dan regulator saat probe kamera dari kegagalan alokasi. Catat proses, order, waktu dan dampak. | [Boot D4](../archive/7.3/TRACKER-HISTORY.md#312-warning-boot-d4-mtk-scpsysclkregulator-dan-alokasi-sbe) |
| Recovery | Bila sentuhan atau haptic gagal, periksa urutan lokasi firmware ODM dan vendor sebelum mengubah driver. | [Pemeriksaan firmware](BUILD.md#pemeriksaan-firmware-m61) |

## Bootloop VINTF Android 16

`system_server` memanggil `VintfObject.verifyBuildAtBoot()` dari
`ActivityManager`. Saat menyusun matriks framework, `libvintf` mencoba
memetakan `android18` dari rilis kernel ke level FCM di luar rentang
yang didukung. Proses menerima SIGABRT dan Android memulai ulang framework.

```text
12-20 14:35:21.289  1771  1850 F libvintf: RuntimeInfo.cpp:210] Convert Android 18 to level '' goes out of bounds. Fix by editing RuntimeInfo::gkiAndroidReleaseToLevel
12-20 14:35:22.041  2675  2675 F DEBUG   : pid: 1771, tid: 1850, name: ActivityManager  >>> system_server <<<
12-20 14:35:22.041  2675  2675 F DEBUG   : uid: 1000
```

[Mode VINTF](../../experiment/7.3/patches/single-boot/README.md#4-vintf-uname-compatpatch)
memilih jalur versi numerik. Perubahan nama thread atau proses dapat
membuatnya tidak berlaku. Pada kedua ROM periksa pesan
`single_boot: VINTF compat release`, hasil verifikasi VINTF,
kestabilan PID `system_server` dan `sys.boot_completed=1`. Bandingkan
dengan mode dimatikan. Lihat [status verifikasi](STATUS.md#vintf-android-16-dan-17).

## NoMount

[NoMount](NOMOUNT.md) menambahkan redirection path VFS tanpa membuat
mount. Sumber diambil dari
[maxsteeel/nomount](https://github.com/maxsteeel/nomount) commit
`cd1cc93` (protokol kernel 24) dan dibangun built-in melalui
[patch common](../../experiment/7.3/patches/common-7.3/nomount/nomount.patch).
Pada 7.3 impor namespace VFS Android dilewati karena simbol sudah
diekspor tanpa namespace; `-fno-stack-protector` hulu dihapus agar
hardening GKI tetap aktif.

Patch tidak mengubah DTB/DTBO, daftar muat, UAPI atau ekspor KMI.
Aturan disimpan di RAM dan hanya dapat dikirim pemilik
`CAP_SYS_ADMIN`; NoMount bukan batas keamanan dan dapat menyembunyikan
berkas dari alat userspace.

Batas uji saat ini:

- Boot teramati pada pin SLUB (lihat [status](STATUS.md#boot-pin-slub));
  uji fungsi lengkap, suspend/resume dan pemulihan setelah reboot paksa
  belum dijalankan. Hasil build dan audit ada di
  [status](STATUS.md#nomount).
- Periksa `dmesg | grep NoMount`, `nm version`, aturan
  tambah/whiteout/opaque, pengecualian UID, pelepasan aturan dan
  ketiadaan `WARN`/`BUG`. Bandingkan `/proc/mounts` sebelum dan sesudah
  aturan dipasang.
- Dentri persisten 7.3 (`DCACHE_PERSISTENT`, misalnya procfs `self`)
  belum dimodelkan. Uji teardown superblock, `d_splice_alias` direktori
  dan `mmap_prepare` ext4/f2fs sebelum mengandalkan aturan pada
  pseudo-fs.
- Siapkan image `boot` stock untuk pemulihan bila boot gagal.

Lepas patch bila NoMount mendukung 7.3 sebagai LKM GKI tanpa patch
`common`, atau bila perubahan pin mengubah API VFS. Sebelum melepas,
ulangi build penuh, audit lokal 8/8 dan boot perangkat (boot saat ini hanya bukti awal, bukan validasi fungsi).

## Patch kompatibilitas sementara

| Patch | Cakupan dan syarat pelepasan |
|---|---|
| [netbpfload](../../experiment/7.3/patches/single-boot/netbpfload-uname-compat.patch) | Android 17 menolak kombinasi versi Tethering APEX dan kernel. Penyesuaian `uname` terbatas pada `netbpfload` dan `netd` dengan euid 0. Lepas ketika ROM Android 18 (27Q2+) atau APEX mendukung 7.3. |
| [SELinux firmware](../../experiment/7.3/patches/single-boot/selinux-firmware-load-compat.patch) | Pengecualian Single Boot terbatas pada pemuatan firmware. Lepas ketika policy dan konteks vendor mengizinkan `firmware_load` saat enforcing. |
| [Kbuild](../../experiment/7.3/patches/common-7.3/kbuild/KBUILD.md) | Tinjau serialisasi `scripts_unifdef` setiap kali pin common berubah. Ikuti uji pelepasan di catatan patch. |

[Catatan bringup M6](../archive/7.3/TRACKER-HISTORY.md#2-blocker-bringup-yang-sudah-diselesaikan-m61m62)
memuat penyebab kegagalan boot dan pemuatan firmware. Untuk pengujian
lebih luas gunakan [checklist M7–M8](../archive/7.3/TRACKER-HISTORY.md#4-known-limitation--cakupan-uji-m7m8)
dan [kriteria promosi](PLAN.md#promosi-setelah-m8).
