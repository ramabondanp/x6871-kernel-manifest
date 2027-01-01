<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Display, DRM dan panel · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../validation/history/drivers.md#panel-rm69220)

Pada DRM v1, ikuti commit CRTC, paket CMDQ dan keluaran DSI melalui Iris ke RM69220. Bedakan keterlambatan frame dari perubahan warna atau kegagalan doze. [Perbandingan stock](../firmware/165SP09/MODULES.md#drm-cmdq-mml-dan-panel).

## Investigasi

### DISP-001

**Present fence DRM v1** · Diselidiki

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
| `ea9ac25ddfd1` | Tambahkan [pengukuran per tahap](#uji-present-fence-drm-v1) untuk menguji keterlambatan CMDQ, antrean dan lock. |

Pada [stock 165SP09](../firmware/165SP09/SOURCES.md), `llvm-objdump` memperlihatkan
dua panggilan `mtk_drm_get_cb_data` di worker pada `0x8c518` dan
`0x8c524`. Jalur VDO dapat melepas present fence sebelum lock commit.
Waktu tunggu lock saat OFF belum membuktikan fence tertahan selama itu.
Data driver stock dan port sama-sama memakai waktu callback CMDQ
(`pf_ts_type` 2). Worker karena itu tidak menunggu interupsi frame di
`mtk_check_preset_fence_timestamp`, dan urutan pelepasannya sama.
Periksa trace baru sebelum mengubah prioritas, urutan pelepasan atau
timeout PM. Kedua cacat source belum terbukti memicu empat frame tadi.

Lihat [batas simulasi dan trace sintetis](../validation/history/drivers.md#present-fence-drm-v1).
Pada [rekaman perangkat](#uji-present-fence-drm-v1), cocokkan identitas
frame dan tahap yang terlambat sebelum mengubah urutan sinyal.

### DISP-002

**Penantian daya DRM dan submit MML** · Diterapkan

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

Ulangi suspend dan resume sambil melacak commit. Pastikan jalur abort membersihkan resource dan tidak mengakses register saat suspend. Lihat [cakupan PM](../validation/history/drivers.md#penantian-daya-drm-sp094).

### Clock MML untuk adaptor M2M

`mtk-mml.ko` stock 165SP09 dapat menunda pelepasan clock untuk tugas
adaptor M2M yang selesai sebelum ambang 500 µs. Pemeriksaan ini
tidak berlaku pada adaptor DRM dan DLE. Node
`/soc/mmlsys-config@1f800000` pada DTB setelah overlay memiliki
`racing-enable` tanpa `v4l2-enable`. Pada stock dan port,
`mml_probe` melewati `mml_v4l2_dev_create` dalam kondisi ini.
Pertahankan jalur clock saat ini. Tinjau lagi bila perangkat
menunjukkan pendaftaran `mtk-mml-m2m` dan pengajuan tugas M2M.

### DISP-013

**Underflow layar di awal boot** · Diselidiki

Log [paket 7.4 pukul 15.52 WIB](../../mainline/README.md#status) memuat
underflow layar sampai detik 52. **Penyebabnya belum diketahui dan belum
ada perbaikan.** [HP tersendat setelah boot](../validation/boot.md#boot-003)
sudah terjadi sejak 6.18, sedangkan underflow ini baru terlihat di satu
boot. Keduanya dilacak terpisah.

```text
[   12.141144] [DISP][E][IRQ] OVL1_2L: frame underflow! 0 reqs are smi hang, cnt=1160
[   12.141300] [DISP][E][IRQ] RDMA0: abnormal! cnt=1160
[   51.586771] [DISP][E][IRQ] RDMA0: abnormal! cnt=5148
```

- Pada 144 Hz penghitung RDMA0 naik di setiap frame. Bila lajunya tetap,
  gangguan mulai sekitar detik 4,1. Log yang ada baru dimulai pada detik 11,9.
- Gangguan berhenti setelah CRTC dimatikan pada detik 52,2 dan tidak
  muncul lagi sampai log berakhir pada detik 121.
- Riwayat MMDVFS mencatat clock turun dari level 3 ke 1 pada detik 4,073,
  lalu naik ke level tertinggi dalam 3 ms. Waktunya berdekatan dengan awal
  gangguan, tetapi hubungan sebab akibatnya belum terbukti.
- Sejak itu clock tetap di level tertinggi dan underflow berlanjut. Clock
  yang kurang tinggi saja tidak menjelaskan gejala ini. SMI melaporkan
  bus tidak macet.

| Boot pembanding | Commit device | Rentang log | Underflow |
|---|---|---|---|
| 7.4 dengan common `368d8e24a473` | `a3c571f` | 8,5–83,6 detik | Tidak ada |
| 7.3 pukul 09.05 WIB | `b8b4fa8` | 6,8–73,2 detik | Tidak ada |
| 7.4 pukul 15.52 WIB | `422a50a` | 11,9–121,3 detik | Ada |

Selisih device dari pembanding 7.4 adalah `b8b4fa8` (domain daya) dan tiga
commit [SCHED-004](scheduler.md#sched-004). Common hanya bertambah satu
patch PSI. Satu boot per paket belum cukup untuk membedakan regresi dari
balapan waktu yang jarang terjadi. Bila underflow muncul lagi saat
[log boot diperiksa](../validation/boot.md#periksa-log-boot), bandingkan
paket 7.4 pukul 11.35 dan 15.52 WIB. Bedanya hanya tiga commit scheduler itu.

## Panel RM69220

Bandingkan urutan masuk dan keluar doze dengan [inisialisasi penuh](#disp-007).

### DISP-003

**AOD gelap dan layar sulit dibangunkan** · Diterapkan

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
FOD. Lihat [hasil dan batas verifikasi](../validation/history/drivers.md#panel-rm69220).

### DISP-004

**AOD terlalu redup** · Diterapkan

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
dan `panel_doze_disable` saat bangun. Lihat [batas uji](../validation/history/drivers.md#panel-rm69220).

### DISP-005

**Garis atau gambar bergeser saat pengisian** · Diselidiki

Garis dan gambar bergerak pernah muncul saat kecerahan turun dan FOD
ikut gagal sementara. Gangguan juga dilaporkan pada kernel stock dan
di bootloader setelah reboot paksa. Gejala ini belum cukup untuk
menyimpulkan suplai panel terputus atau satu komponen rusak.

Pada 7.3, garis kembali setelah beberapa menit memakai powerbank dan
berangsur hilang setelah kabel dicabut.

Bandingkan dengan dan tanpa kabel pada kecerahan serta mode yang sama.
Catat saat mulai dan pulih bersama [status PD](charging.md#chg-002).
Perlu rekaman yang membedakan gangguan panel dari jalur komposisi.
Lihat [pembanding SP20](#pembanding-historis-sp20).

### DISP-006

**Warna hijau saat redup atau batas warna di tengah** · Terbuka

Warna hijau di tepi layar saat redup hilang ketika kecerahan dinaikkan.
Belum ada rekaman saat kejadian yang menghubungkan kedua gejala atau
memastikan versi firmware saat itu. Bedakan perubahan warna tepi dari
batas lurus di tengah. Bandingkan foto panel dan tangkapan layar saat
menurunkan lalu menaikkan kecerahan. Periksa bank gamma dan mode aktif
sebelum mengubah LUT.

Pada satu restart dari Android, logo terlihat normal. Sejak animasi
boot, konten di separuh kiri tetap terlihat tetapi hitam tampak ungu.
Mematikan lalu menyalakan layar memulihkan warna. Saat layar normal,
GAMMA0 dan GAMMA1 sama-sama menunjukkan `SHADOW_SRAM=3`, `CFG=2` dan
`BANK=7`. Jendela LUT yang terbaca tidak mencakup bagian hitam kurva.
Belum ada dump saat gangguan atau konfirmasi firmware yang terpasang.

#### Urutan gamma 12-bit

Pada device [`16fc9777565d`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/16fc9777565d92c6f8ee1ad8dc9a6e415a5ff668),
DRM v1 mengikuti urutan CMDQ pada
[modul 165SP09](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/mediatek_drm_v1.ko).
Pada pin sebelumnya, driver mengaktifkan LUT lalu menulis seluruh
register pemilih SRAM per sisi. Hasil `llvm-objdump` pada stock menunjukkan
dua urutan berbeda.

| Jalur | Urutan pada dua sisi |
|---|---|
| Pembaruan frame | Setelah flush, pilih SRAM A dan B, lalu aktifkan LUT A dan B. |
| Pemulihan | Setiap sisi mengaktifkan LUT sendiri. Sisi kanan menjalankan flush bila perlu dan memilih SRAM kiri lalu kanan sebelum mengaktifkan LUT kanan. |

Pemilih SRAM di `0x14` memakai mask `0x3`. Aktivasi LUT di `0x20`
memakai mask `0x2`. Isi LUT, panel dan Iris tetap. Lihat
[hasil build](../validation/history/builds.md#build-lokal-736) dan [uji host](#uji-host-panel-rm69220).

Saat gejala muncul lagi, ambil foto dan dump kedua sisi sebelum layar
dimatikan, lalu ulangi setelah pulih. Periksa juga kecerahan dan mode
aktif. Satu boot normal belum cukup untuk menilai gejala yang jarang
muncul. Bandingkan dengan pin sebelumnya jika ada regresi saat bangun.

#### LUT 3D dan kanal pembaruan warna

Gejala separuh kiri dicatat pada 23 Desember 2026, sebelum `7335da0fc7df`
memperbaiki [penulisan LUT 3D](#disp-010). Entri pertama LUT 3D adalah
warna hitam dan sisi kiri ditulis lebih dulu. LUT 3D karena itu menjadi
dugaan utama, tetapi belum terbukti. Belum ada laporan gejala ini pada
image yang memuat perbaikan tersebut.

Jalur lain dibandingkan dengan `mediatek_drm_v1.ko` 165SP09 tanpa
menemukan cacat baru. Driver tidak diubah.

| Yang diperiksa | Hasil pada X6871 |
|---|---|
| Penulisan SRAM `_v2` untuk gamma dan C3D | Tidak aktif. Butuh `auto-flip`, yang tidak ada di DTB stock. Nilai bawaannya 0. |
| Pemilih kanal `disp_pq_get_cfg_clt` | Berakhir di `CLIENT_CFG` seperti driver ini. DTB stock tidak memuat `CLIENT_PQ_CFG0` dan modul panel tidak mengisi tanda `bl_opt`. |
| Antrean pembaruan warna | Sama. Pembaruan berikutnya menunggu paket frame sebelumnya melalui `cfg_done`. |
| Pemulihan LUT 3D saat layar menyala | Urutan register sama. Driver ini memulihkan kedua sisi dari sisi kanan. |
| Pemeriksaan bank LUT 3D | Stock hanya memeriksa sisi kiri. Driver ini memeriksa kedua sisi sebelum menukar bank. |

Bila gejala muncul lagi, sertakan register C3D kedua sisi dalam dump.
Bandingkan `C3D_CFG` di `0x04` dan `C3D_SRAM_CFG` di `0x74`. Bila sama,
bandingkan isi LUT di SRAM. Tutup isu ini setelah beberapa kali restart
dari Android tidak lagi menampilkan warna ungu dan gejala hijau saat
redup sudah dinilai terpisah.

### DISP-007

**Inisialisasi panel, dimming dan pemulihan kecerahan** · Diterapkan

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
memiliki jalur tulis. [Periksa node setelah boot](#uji-host-panel-rm69220)
dan cocokkan dengan aktivitas layanan pada firmware target.

Sejak `e2fb7da0b724`, inisialisasi penuh mengikuti SP09. Setelah
`0x29` dan jeda 20 ms, driver mengirim ulang `0x51` jika inisialisasi
berhasil dan kode kecerahan terakhir positif. Kode ini bisa berasal dari
jalur normal atau AOD. Dalam 12 inisialisasi terdahulu, level terakhir
nol pada 144 Hz sehingga tidak akan ada pengiriman ulang. Uji juga
level positif dan periksa kemungkinan kilatan saat bangun setelah AOD
atau FOD. Jalur bangun awal selama doze tetap seperti `381cd3a9ec01`.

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
suplai fisik. Lihat [status verifikasi](../validation/history/drivers.md#panel-rm69220).

Periksa level nol dan positif setelah init serta [cakupan dimming](../validation/history/drivers.md#mode-awal-dan-dimming).

### DISP-008

**Video lanskap dan underflow OVL** · Dipantau

Ulangi video kecil dengan komentar. Periksa posisi sebelum RSZ, perubahan FPS, kecerahan dan siklus layar. Jika status `0x5` kembali, ukur jeda commit dan frekuensi dump.

Bukti terdahulu — [RPO](../../archive/7.3/OVL-UNDERFLOW.md#offset-rpo-pada-mt6895) dan [skenario uji](../../archive/7.3/OVL-UNDERFLOW.md#verifikasi-perangkat).

### DISP-009

**Timeout fence Codec2** · Diselidiki

Korelasikan waktu fence, penutupan dekoder dan CMDQ. Hubungan kausal dengan perubahan sinkronisasi panel P4 belum terbukti.

Bukti terdahulu — [Log P2 dan P4](../../archive/7.3/BUILD-HISTORY.md#image-rujukan).

### DISP-010

**Selisih DRM v1 terhadap modul stock 165SP09** · Diterapkan

`llvm-objdump` pada modul `mediatek_drm_v1` dan `mmqos-mt6895` dari
[165SP09](../firmware/165SP09/SOURCES.md) menunjukkan enam selisih yang
aktif di MT6895. Setiap selisih diperbaiki dalam satu commit device.

| Commit device | Selisih sebelumnya dan perubahan |
|---|---|
| `eba1fe36f944` | Sembilan port `mdp_common0` tercatat di common 0. Gunakan kanal `0x11` dan `0x12` agar bandwidth MDP masuk ke common 1. |
| `fd72335ad6e9` | Token CABC dilepas setelah setiap perintah DCS. Pegang satu kali untuk seluruh rangkaian kecerahan, AOD dan HBM agar pemilihan halaman dan `0x51` tidak terpisah. |
| `fc2cbc473f85` | Konfigurasi VM command memakai `0x21`. Stock memakai `0x25`. |
| `7335da0fc7df` | Pengisian LUT 3D menulis alamat SRAM sekali. Stock menulis alamat sebelum setiap kata pada MT6895. |
| `9738ede6544b` | Argumen `LAYERING_RULE` berukuran 368 byte. Stock memakai 384 byte dengan mode warna per CRTC di `0x16c` dan `force_gpu` di `0x42` pada tiap layer. |
| `b04a1f7b6cef` | Tanda `force_gpu` dari HWC diabaikan. Layer bertanda kini dilewati saat memilih MML dan *clear layer*. |

Modul hasil build cocok dengan stock pada nomor ioctl `0xc1806445`,
urutan token di lima jalur kecerahan, data driver C3D dan kanal mmqos.
Kecocokan ini belum membuktikan penyebab gejala di perangkat.

Selisih berikut sengaja dipertahankan.

- Stock memilih tabel AOD dalam `mtk_dsi_set_backlight` hanya dari status
  CRTC. Port memeriksa status CRTC dan DSI sesuai [DISP-004](#disp-004)
  agar level pertama saat bangun tidak hilang seperti [DISP-003](#disp-003).
- Pengisian SRAM AAL sudah menulis alamat per kata seperti stock.
- `bw_ratio` larb 10, 12, 31, 32 dan 33 bernilai 8 di stock dan 0 di port.
  Nilai ini hanya dipakai saat pengaturan `COMM_OSTDL` aktif.

Pada perangkat, ulangi langkah [DISP-005](#disp-005), [DISP-006](#disp-006)
dan [DISP-008](#disp-008). Periksa juga peredupan bertahap, FOD, AOD dan
pergantian 60, 120 dan 144 Hz. Cari timeout CMDQ setelah perubahan
kecerahan karena token yang tidak dilepas akan menahan perintah berikutnya.

### DISP-011

**Pembacaan layar untuk sensor cahaya terlalu sering** · Diterapkan

Sensor cahaya berada di balik layar. Selama sensor aktif, *concurrent
writeback* (CWB) menyalin sebagian isi layar ke memori agar cahaya layar
bisa diperhitungkan. Driver sensor membaca hasilnya setiap 25 ms.

`llvm-objdump` pada `mtk_drm_cwb_monitor_thread` di `mediatek_drm_v1`
stock [165SP09](../firmware/165SP09/SOURCES.md) menunjukkan bahwa stock
hanya memproses satu dari dua frame pada 90, 120 dan 144 Hz di panel mode
video. Port memproses setiap frame. Device `91c86abe75a2` menyamakannya.
Pada 60 Hz dan panel mode perintah, semua frame tetap diproses.

Dampak pada daya dan suhu belum diukur. Pada 60 Hz tidak ada perbedaan.
Di perangkat, aktifkan kecerahan otomatis pada 120 dan 144 Hz, lalu periksa
apakah kecerahan mengikuti ruang terang dan gelap tanpa naik turun sendiri.

### DISP-012

**Mode 40 Hz berjalan di sekitar 46 Hz** · Selesai

Mode 40 Hz panel RM69220 memakai jeda vertikal (VFP) 5.100 baris. Driver
DSI membatasi VFP MT6895 pada 4.094, sedangkan data driver stock
[165SP09](../firmware/165SP09/SOURCES.md) memakai batas 32.766 (`0x7ffe`).
Saat berganti dari laju lain ke 40 Hz, VFP terpotong dan panel dipindai
lebih cepat daripada mode yang dilaporkan ke Android.

| Mode | VFP panel | Laju sebelumnya | Laju stock |
|---|---|---|---|
| 144 Hz | 40 | 144,00 Hz | 144,00 Hz |
| 120 Hz | 64 | 120,00 Hz | 120,00 Hz |
| 60 Hz | 2.584 | 60,00 Hz | 60,00 Hz |
| 40 Hz | 5.100 | 46,14 Hz | 40,00 Hz |

Laju dihitung dari clock dan total baris pada tabel mode modul panel
stock. Tabel yang sama dipakai port. Device `9de03043d7ca` memakai batas
stock. Mode 60, 120 dan 144 Hz tidak berubah.

[Uji host panel](#uji-host-panel-rm69220) kini gagal bila batas VFP berbeda
dari stock atau memotong salah satu mode.

**Laju di perangkat sesuai** pada
[paket 28 Desember 2026 pukul 09.53 WIB](../STATUS.md#build-7311-dengan-perbaikan-buffer-kamera).
Mode dipaksa lewat SurfaceFlinger, lalu interrupt DSI dihitung selama tiga
detik saat layar digulir:

| Mode | Interrupt DSI per detik |
|---|---|
| 144 Hz | 144,3 |
| 120 Hz | 119,4 |
| 60 Hz | 59,8 |
| 40 Hz | 39,9 |

Tidak ada underflow di log. Belum diketahui kapan Android memilih 40 Hz
sendiri. Buka kembali isu ini bila laju 40 Hz kembali di atas 40.

#### Pembandingan tabel data MT6895

Temuan ini berasal dari pembandingan seluruh tabel `mt6895_*` di
`mediatek_drm_v1.ko` hasil build dengan stock. Selisih lain tidak mengubah
perilaku X6871.

| Tabel | Selisih | Arti |
|---|---|---|
| `mt6895_aal_driver_data` | Tanda di `0x15` | Nama dan arti terbalik di stock. Keduanya menulis alamat SRAM per kata. |
| `mt6895_mmsys_driver_data` | Tanda di `0x7d` | Pemeriksaan segmen. Stock hanya memakainya untuk MT6878, MT6881 dan MT6897. |
| `mt6895_mipitx_data` dan versi C-PHY | Satu callback kosong tambahan | Perbedaan struct saja. |
| `mt6895_addon_*`, `mt6895_dispsys_*` dan `mt6895_mutex_mod` | Nomor komponen bergeser atau tabel lebih panjang | Stock mengenal lebih banyak komponen. Isi `dispsys_map` dan `mutex_mod` cocok tanpa memandang nomor. |

### DISP-014

**Node HBM untuk sidik jari di ROM AOSP** · Diterapkan

Device `992568255e70` menambah `/sys/kernel/tran_display/lcm_hbm_state`
dalam satu commit. Riwayat lamanya ada di cabang device `backup/work-hbm-20261231`.

| Akses | Perilaku |
|---|---|
| Tulis `1` | HBM menyala dan bertahan antarframe. Diabaikan saat layar mati atau AOD |
| Tulis `0` | HBM padam. Bila ROM tidak menulisnya, HBM padam pada frame pertama setelah 5 detik |
| Tulis angka lain | Diterima tanpa efek, sama dengan stock |
| Baca | Selalu `0xFA`, sama dengan stock |

| Paket 7.4, 31 Desember 2026 | Hasil di X6871 |
|---|---|
| 09.33 WIB, node ala stock | Sidik jari XOS berfungsi. SystemUI crash 4 kali pada boot pertama. Sidik jari ROM port gagal karena HBM padam setelah 2–32 ms |
| 09.53 WIB, HBM ditahan | Pengguna melaporkan **sidik jari ROM port berfungsi**. Di XOS SystemUI crash 6 kali pada boot pertama, lalu tiga boot berikutnya normal. Seorang pengguna melaporkan layar hitam sekali saat boot |
| 10.20 WIB | **Boot normal** di firmware 165SP09. Di ROM port, sidik jari layar menyala berfungsi. Dari layar mati gagal karena HBM ditolak pada kecerahan 0 |
| 11.09 WIB | Di ROM port, **sidik jari dari layar mati berfungsi**, termasuk pada kecerahan 0. Area sensor masih berkedip |

**Kedipan dari layar mati** berasal dari FodBridge di ROM port. Layanan itu
mematikan dan menyalakan HBM sampai tiga kali karena menunggu layar bangun,
padahal ROM hanya menyalakan panel. Kernel mengikuti tulisannya:

```
FodBridge: layar tidak dibangunkan, ulangi ke-1 +436ms
[  493.684949] panel_hbm_set_cmdq FPS=120Hz en=0, mapped_level=0, aod=0, map_index=0
[  493.714972] panel_hbm_set_cmdq FPS=120Hz en=1, mapped_level=0, aod=0, map_index=0
```

Penyebab crash SystemUI dan layar hitam **belum diketahui**. Crash yang sama
pernah tercatat tanpa node ini, tetapi yang beruntun baru terlihat pada
boot pertama paket dengan node.

Log berikut dari paket 09.33, sebelum HBM ditahan:

```
[   81.141993] lcm_hbm_state_store value=1
[   81.142438] panel_hbm_set_cmdq FPS=60Hz en=1, mapped_level=1019, aod=0, map_index=78
[   83.430573] panel_hbm_set_cmdq FPS=60Hz en=0, mapped_level=1019, aod=0, map_index=78
[   84.181431] lcm_hbm_state_store value=0
```

HBM sudah padam 0,75 detik **sebelum** `0` ditulis. `atomic_flush` menerapkan
properti `HBM_ENABLE` milik compositor pada frame berikutnya, seperti di
stock. Karena itu HBM kini ditahan sampai ROM menulis `0`.

**Versi pertama bootloop.** Versi itu diadaptasi dari
[PR #1](https://github.com/ramabondanp/alps-kernel_device_modules/pull/1) dan dicabut di device `8ea9e7a9db5c`.
Paket dengan device `396ddbd0e8e1` **bootloop di dua X6871**, sedangkan
paket 7.4 pukul 20.49 tanpa patch ini boot normal. Kernel tidak panic. SystemUI crash enam
kali dalam lima detik, lalu Android memulai ulang lewat RescueParty.

```
java.lang.IllegalStateException: should be called from the main thread. sMainLooper.threadName=main Thread.currentThread()=SysUiLng
	at com.transsion.keyguard.keyguardtheme.KeyguardThemeController.<init>(SourceFile:96)
init: Received sys.powerctl='reboot,RescueParty' from pid: 2009 (system_server)
```

| Temuan | Arti |
|---|---|
| Crash yang sama tercatat sekali pada 07.49 WIB, sebelum paket ini dibuat | Race di SystemUI sudah ada tanpa patch ini |
| Dari 512 modul di paket 7.4, hanya DRM dan panel yang berbeda | Pemicu bootloop ada di perubahan patch |
| APK SystemUI, jar framework dan APEX Transsion stock tidak memakai node ini | Di userspace stock, node hanya ditemukan di jalur uji pabrik |
| Versi ala stock juga crash beruntun pada boot pertama, tetapi boot berikutnya normal | Keberadaan node belum dapat dikesampingkan |

Versi pertama juga menyimpan permintaan HBM di CRTC, mengubah
`atomic_flush` dan memberi notifikasi sidik jari. Pemicu pastinya di antara
perubahan itu belum diketahui.

### DISP-015

**Layar abu-abu saat Iris5 aktif** · Selesai

Diuji di HP dengan paket 7.4 pukul 14.31 WIB, 31 Desember 2026 (device
`a52f980d360c`). Pengguna melaporkan **layar normal, tidak abu-abu lagi**.

**Penyebab.** HAL layar mengirim `IRIS_OSD_ENABLE` bernilai `0x41` setiap
Iris5 keluar dari bypass. Driver lalu memindah keluaran DPORT dari mode 1,
nilai firmware panel, ke mode 2. Pada paket 13.50 (device `f775caf5e8ef`),
register DPORT yang ditulis langsung menghasilkan:

| Mode DPORT | Layar pada 120 Hz |
|---|---|
| 1 | Normal |
| 0 dan 2 | Abu-abu |

**Perbaikan.** Seperti modul stock 165SP09, `iris_dom_set()` dan
`iris_dport_output_mode()` kini mengabaikan permintaan itu pada panel mode
video. Selisih lain terhadap stock juga ditutup, tetapi bukan penyebab
yang terbukti untuk layar abu-abu:

- Timing DTG ditulis ulang saat refresh rate berubah dan saat keluar bypass.
- Tegangan inti dinaikkan selama domain Iris dinyalakan.
- 144 Hz tetap di bypass, dan permintaan mode yang sama diabaikan.

**Hasil di HP.** Iris diaktifkan dengan `irisConfig 56 1 0`, laju dikunci
lewat SurfaceFlinger.

| Tahap | Mode Iris | DPORT |
|---|---|---|
| 120 Hz | Aktif | Mode 1 |
| Pindah ke 60 Hz saat aktif | Aktif | Mode 1 |
| 144 Hz | Bypass, dipilih HAL sebelum laju berganti | — |
| Kembali ke 120 Hz, diaktifkan lagi | Aktif | Mode 1 |
| Layar mati lalu nyala, diaktifkan lagi | Aktif | Mode 1 |

```
[   52.278219] IRIS_LOG I iris_dtg_setting_update(), panel_te: 120/120, ap_te: 120, vtotal: 2502 -> 2502, n2m: 0x0
[   52.328909] IRIS_LOG I iris_configure(), display: 0, type: 0x007b(123), value: 0x41(65), current Iris mode: 0
[   60.194601] IRIS_LOG I iris_dtg_setting_update(), panel_te: 60/120, ap_te: 60, vtotal: 2502 -> 5004, n2m: 0x0
```

Uji host membandingkan register DTG dengan kode mesin stock pada 912 kasus.
Video TikTok selama sekitar 20 detik pada 120 Hz dengan Iris diaktifkan
manual juga normal, tanpa underrun atau galat I2C. Tanpa pengaktifan manual,
Iris tetap bypass selama 15 detik pemantauan TikTok.

MEMC, HDR, SDR2HDR, fitur Pixelworks dari aplikasi, pemakaian lama dan
7.3 dengan pin ini **NOT RUN** di HP.

**Belum diperiksa.** HAL masih mencatat `Call setDispPQBufHandle() failed`
untuk tabel gamma, seperti pada paket 13.50. Dampaknya pada warna belum
diketahui.

### DISP-016

**Frame gen (MEMC) Iris5 tidak pernah jalan** · Dipantau

Seorang penguji memainkan Genshin Impact di ROM port dengan kernel sebelum
perbaikan ini. Frame gen terus dicoba ulang, dan sesekali muncul garis putih
serta warna abu-abu sesaat.

**Penyebab.** Frame gen dimulai dari mode RFB. HAL memintanya dengan
`IRIS_MODE_SET` 16 (`PT2RFB`) dan kembali dengan 15 (`RFB2PT`). Driver hanya
mencatat kedua permintaan itu, sehingga chip tetap di PT dan HAL menyerah.
Permintaan `FRC_PREPARE` tidak pernah dikirim.

```
[  454.659849] IRIS_LOG I iris_configure(), display: 0, type: 0x0078(120), value: 0x10(16), current Iris mode: 0
12-31 18:10:04.237  1347  1347 E IRIS_LOG_SERV: timeout in irisServiceModeSwitchFromRFB
```

**Perbaikan.** Perpindahan PT dan RFB kini dijalankan. Urutan FRC untuk
panel mode video juga disamakan dengan modul stock 165SP09.

**Uji host.** Kode mesin stock dan driver dijalankan di emulator ARM64
dengan urutan mode yang sama, lalu perintah ke chip dan status driver
dibandingkan.

| Device | Langkah yang berbeda di mode video |
|---|---|
| `a52f980d360c` | 544 dari 640 |
| `3ef4329f22e7` | 0 dari 640 |

Emulator memakai isi register buatan dan tidak menjalankan chip.

**Hasil di HP.** Penguji yang sama memakai paket 7.4 pukul 18.27 WIB,
31 Desember 2026, dan melaporkan frame gen **jalan**. Chip mencapai RFB,
masuk FRC dari 60 ke 120 fps, lalu kembali ke PT dan bypass.

```
12-31 19:05:42.723  1316  1786 D IRIS_LOG_SERV: irisSetMode: 3, RFB2FRC done, change to FRC
12-31 19:05:43.383 11744 11744 I framegen: masuk: mode=MEMC setelah 1s suhu=429 percobaan=0
[  648.587711] IRIS_LOG I iris_configure_get(), type: 0x0078(120), value: 3
```

**Garis putih sesaat.** Garis melintang muncul ketika frame gen dinyalakan.
Menurut penguji, kernel bawaan 6.12 hanya menampilkan warna abu-abu sesaat.
Garis juga dilaporkan pada percobaan lama yang tidak pernah mencapai FRC,
jadi pemicunya mungkin pergantian mode Iris dan bukan FRC. Ada dua selisih
terhadap stock yang mengganggu aliran gambar ke panel, dan keduanya sudah
diperbaiki:

| Selisih | Sebelum | Stock dan device `504133f2c150` |
|---|---|---|
| Perintah daya setelah masuk bypass | Lewat DSI, diterima panel dan bukan chip | Lewat I2C |
| Aliran gambar berhenti per 256 kata register | 6 kali | 1 kali |

Emulator ARM64 menghasilkan kiriman yang sama dengan stock pada 149 ukuran
blok register.

**Garis tipis di tepi kiri.** Foto penguji masih memperlihatkan garis tipis
sepanjang sekitar sepertiga lebar layar saat frame gen dinyalakan. Image
yang dipakai belum diketahui dan log tidak tersedia. Pengiriman perintah
di mode video lalu dibandingkan dengan kode mesin stock:

| Selisih | Sebelum | Stock | Device `75720a3f7b2b` |
|---|---|---|---|
| Antrean CMDQ | `CLIENT_CFG`, bersama frame aplikasi | `CLIENT_DSI_CFG` | Sama dengan stock |
| Tunggu akhir frame per paket | Dua kali | Satu kali | Sama dengan stock |
| Tunggu paket selesai | Ya | Tidak | Ya |

Dua selisih pertama dapat menunda paket dan membuat chip yang baru
terkonfigurasi sebagian tampil lebih lama. Hubungannya dengan garis di
foto masih dugaan. Selisih ketiga dipertahankan agar timeout tetap
menggagalkan pergantian mode, sesuai [uji kegagalan](#uji-kegagalan-iris5-di-linux-74).

Uji host `iris-send` gagal pada `4e5e9cd2b1c0` dan lulus pada `75720a3f7b2b`.
Uji kegagalan di QEMU lulus dengan KASAN dan KCSAN. [Paket 7.4
pukul 14.14 WIB](../../mainline/README.md#status) memuatnya.

**Garis saat frame gen dinyalakan.** Penguji lalu melaporkan garis masih
muncul sekelebat, hanya saat menyalakan frame gen. Log tidak mencetak versi
kernel, jadi paket yang dipakai belum terkonfirmasi. Frame gen sendiri jalan.

Menyalakan frame gen mengharuskan chip keluar dari bypass. Perintahnya
memindahkan panel dari aliran SoC ke keluaran chip. Kode mesin stock
dibandingkan dengan driver pada jalur itu:

| Selisih | Sebelum | Stock dan device `d22913bd9598` |
|---|---|---|
| Perintah keluar bypass saat panel menyala | I2C, kapan saja dalam frame | DSI, di akhir frame |
| Penerima DSI chip belum siap | Langsung dilanjutkan | Ditunggu sampai siap |
| Batas tunggu perpindahan | 30 ms | 175 ms |

Saat panel disiapkan, driver tetap memakai I2C karena gambar belum mengalir.
Stock memakai DSI di sana juga.

Model host `iris-abyp` menjalankan kode driver dengan chip tiruan. Keluaran
berpindah di tengah frame pada 83 dari 86 titik waktu di `75720a3f7b2b` dan
0 di `d22913bd9598`. Uji kegagalan di QEMU lulus dengan KASAN dan KCSAN.
[Paket 7.4 pukul 14.37 WIB](../../mainline/README.md#status) memuat
perubahan ini.

**Hasil di HP.** Penguji melaporkan garis **tidak muncul lagi**. Frame gen
menyala 2 kali dalam log tanpa timeout. Waktu dari perintah terkirim sampai
chip berpindah kini tetap, sesuai perintah yang dikirim di akhir frame:

| Log | Keluar bypass | Waktu perpindahan |
|---|---|---|
| Masih bergaris | 6 kali | 13,2–18,4 ms |
| Tanpa garis | 3 kali | 16,7 ms setiap kali |

```
[  215.931030] IRIS_LOG I send exit abyp, one_wired:0.
[  215.947769] IRIS_LOG I Exit abyp success
```

Log hanya mencatat rilis `7.4.0-android-mainline-g55336ee3ff94`, yang sama
untuk paket 14.14 dan 14.37. Jam log dan waktu perpindahan cocok dengan
paket 14.37. Percobaannya masih sedikit, jadi isu tetap dipantau.

### Uji kegagalan Iris5 di Linux 7.4

Pada pin mainline `a4678168c46b`, QEMU menguji transfer 5 dari 10 pesan.
Driver mengembalikan `-EIO` tanpa mengulang pesan yang sudah terkirim.
Jika tidak ada kemajuan, batas tetap tiga percobaan. Uji mencakup sukses
pada percobaan ketiga, timeout terakhir dan tiga hasil nol.

Setelah kegagalan penulisan mode PWIL, mode sebelumnya dipertahankan.
Status MCU baru berubah setelah daftar register berhasil dikirim.
Uji menyuntikkan timeout saat MCU mulai dan berhenti lalu mengulang
transisi. KASAN dengan lockdep dan KCSAN ketat lulus di Linux 7.4.
Uji memeriksa status perangkat lunak. Register yang sudah ditulis
sebelum kegagalan parsial tidak otomatis dikembalikan.

Device `230259f33cde` menghentikan pengiriman jika pembuatan atau flush
paket CMDQ gagal. Kegagalan alokasi dan penulisan daftar register FRC
diteruskan ke `IRIS_MODE_SET`. Jika penulisan daya gagal saat masuk bypass,
MIPI tetap menyala. Jika daya, tegangan atau pemicu DMA gagal saat keluar,
driver menghentikan urutan sebelum meminta chip keluar dari bypass.

Emulasi ARM64 fungsi `_iris_ocp_write_mult_vals` dengan ukuran paket
196 byte menghasilkan tipe DSI, panjang dan isi yang sama dengan
[modul 165SP09](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/blob/e0501d9ba7213807b83b3f5963156d49d2792310/vendor_boot/ramdisk/lib/modules/mediatek_drm_v1.ko)
untuk 150 ukuran genap dari 2 sampai 300 kata. Stock menandai
`last_command` di setiap deskriptor, sedangkan driver menandainya di
deskriptor terakhir. `iris_send_cmdq_cmds` tidak membaca penanda ini.

Untuk mengulang uji kegagalan, gunakan `ws` mainline, `TMPDIR` yang sama
dan dua kernel x86_64 Linux 7.4 dari
[`check-trans-sched-vm.sh`](../../../profiles/7.3/tests/scheduler/check-trans-sched-vm.sh).
Jalankan dari `ws` setelah menyiapkan lab mainline.

```sh
"$MANIFEST_ROOT/profiles/7.3/tests/display/check-iris-vm.sh" ../out-mainline/lab
```

Modul uji mengambil fungsi driver dari lab. QEMU menjalankan alur
PT → RFB → FRC → RFB → PT dengan transport dan GPIO tiruan. Pada percobaan
asinkron, callback workqueue sengaja ditahan sampai fungsi penyiapan
kembali. Dalam 256 percobaan, FRC terlanjur ditandai siap ketika timeout
dilaporkan. Image mempertahankan flush sinkron. Percobaan ini tidak
mengukur latensi chip, garis pada panel atau perilaku callback stock.

## Uji present fence DRM v1

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Dari workspace Repo dengan lab `full` sesuai pin aktif, jalankan simulasi
antrean dengan compiler host dan pthreads.

```bash
profil="$MANIFEST_ROOT/profiles/7.3"
python3 "$profil/tests/display/check-fence.py" "$lab"
```

Setelah audit dan boot pada X6871 165SP09, gunakan [konfigurasi 15 detik](../../../profiles/7.3/tests/display/fence.pbtxt)
untuk membandingkan animasi launcher 120 Hz dan satu siklus OFF → DOZE → ON.
Event `mtk_drm/mtk_drm_fence` hanya aktif ketika diminta.

```bash
adb shell perfetto --txt -c - -o /data/misc/perfetto-traces/x6871-fence.pftrace < "$profil/tests/display/fence.pbtxt"
adb pull /data/misc/perfetto-traces/x6871-fence.pftrace
```

Untuk mode racing, hubungkan `mml_submit` dan `mml_wake` lewat indeks
fence job sebelumnya pada CRTC yang sama. Nilai `result` masing-masing
mencatat mode dan galat callback. Ukur `mml_wait` hingga `mml_wait_end`
pada fence masuk sebelum `commit_lock`. Nilai pertama menunjukkan flag
flush awal dan nilai terakhir menunjukkan hasil wait.

Periksa hasil impor di Trace Processor. Bila event kosong, periksa
`ftrace_setup_errors` dan dukungan tracefs pada image tersebut.

```sql
SELECT ts, utid, extract_arg(arg_set_id, 'stage') AS stage,
       extract_arg(arg_set_id, 'crtc_mask') AS mask,
       extract_arg(arg_set_id, 'fence') AS fence,
       extract_arg(arg_set_id, 'result') AS result
FROM ftrace_event WHERE name = 'mtk_drm_fence' ORDER BY ts LIMIT 100;
```

Cocokkan mask 1 dan indeks fence valid, lalu batasi per transaksi.
Indeks dapat berulang. Abaikan `4294967295` saat mencari pelepasan.
Token FrameTimeline dan nomor file descriptor memiliki ruang nomor sendiri.

| Interval | Arti |
|---|---|
| `submit` → `callback` | Waktu dari sebelum flush asinkron hingga callback CPU, termasuk pengiriman, eksekusi CMDQ dan latensi IRQ. |
| `callback` → `worker` | Publikasi, antrean dan penjadwalan. Cocokkan dengan `sched_waking` serta `sched_switch`. Callback ganda dapat terlihat sebelum penyaringan. |
| `worker` → `release` | Pelepasan yang benar-benar memajukan timeline. Kolom `result` berisi besar kenaikan. Pada callback dan worker kolom ini berisi kode CMDQ. |
| `commit_lock` → `commit_locked` → `pm_wait_end` | Waktu mengambil lock global dan waktu hingga penantian PM selesai. Periksa hasil PM dan pasangan `crtc_lock` → `crtc_locked` per CRTC. |
| `worker_lock` → `worker_locked` → `worker_crtc_locked` | Pisahkan penantian lock global dan CRTC di worker. Cocokkan dengan `commit_unlock` dan `worker_unlock`. |

## Uji host penantian daya DRM v1

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Uji penantian `kernel_pm` memakai lab `full` sesuai pin aktif:

```bash
python3 -B "$profil/tests/display/check-drm-pm.py" "$lab"
```

Skrip mengekstrak helper penantian dari header DRM dan menguji resume
normal, terlambat, timeout, sinyal serta shutdown. Ia juga memeriksa
bahwa abort commit terjadi sebelum `flush_work` dan melepas prepared
planes, wakelock dilacak per CRTC, serta submit MML gagal sebelum alokasi.
Lihat [batas uji](../validation/history/drivers.md#penantian-daya-drm-sp094) dan
[temuan 165SP09](#disp-002).

## Uji host panel RM69220

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Dari `ws`, jalankan uji ini pada lab `full` setelah persiapan sumber.
Uji memerlukan Python 3 dan compiler C di host.

```bash
python3 "$profil/tests/display/check-display.py" "$lab"
```

Uji menjalankan fungsi gamma DRM v1 dengan pencatat perintah CMDQ.
Periksa alamat, nilai, mask, urutan pembaruan dan pemulihan satu
serta dua sisi. Uji juga memeriksa urutan panggilan DSI dan Iris
serta batas VFP semua mode panel di sumber. Hash tabel
inisialisasi dan alpha yang dipakai pada SP20 juga cocok dengan modul
panel [165SP09](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310)
dengan SHA-256 `ba936046ba1ea4530a9df69f4e8db7dabfd03e7e5a1d462f74ee12d4926c9646`.
Simulasi C memeriksa sysfs, notifikasi, mode awal, callback DSI,
kecerahan, FOD, AOD, kedua urutan bangun dan regulator.

Setelah boot pada 165SP09, baca ketiga node tanpa memaksa status panel.

```bash
adb shell cat /sys/kernel/tran_display/lcm_name
adb shell cat /sys/kernel/tran_display/lcm_dimming_state
adb shell cat /sys/kernel/tran_display/lcm_doze_backlight
```

Nama yang diharapkan adalah `rm69220_fhdp_dsi_vdo_dsc_csot_csot_144hz_x6871`.
Cek log ColorDisplayService jika nama kosong atau koefisien cadangan
masih dipilih. Nilai awal `dimming status:100` juga dapat muncul setelah
permintaan diproses. Satu pembacaan tidak membuktikan aktivitas HDR.
Kedua string mengikuti format stock tanpa baris baru di akhir.

Tabel doze seharusnya berisi `lcm_doze_backlight:3;5;7;27;`. Periksa bahwa
SystemUI membaca tiga level. Bandingkan AOD dalam kondisi gelap dan terang,
kemudian uji bangun lewat tombol daya dan FOD. Cocokkan permintaan LED
dengan [pemetaan AOD](#disp-004).
