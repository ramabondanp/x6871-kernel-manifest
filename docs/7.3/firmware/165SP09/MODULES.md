<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Modul kernel stock X6871 dari 155SP20 ke 165SP09

**Prioritas untuk port 7.3 ada pada USB-C/PD dan penantian daya DRM.**
SP09 menambah API pelepasan referensi TCPC dan menambahkan batas waktu di
tiga jalur DRM. Perubahan lain yang perlu ditelusuri meliputi pelepasan
resource JPEG, urutan inisialisasi UFS serta pasangan driver dan firmware
GPU. [Kedua modul baru](MODULE-INDEX.md#modul-baru) berkaitan dengan perangkat lain.

[Migrasi](README.md) · [Indeks 548 modul](MODULE-INDEX.md) · [DTB dan DTBO](DT.md) ·
[Sumber per subsistem](SOURCES.md#pasangan-per-subsistem) ·
[Rencana dan progres](MIGRATION.md#papan-progres)

Ini hasil pemeriksaan statis dua dump Android 16. Kode OP berbeda,
sehingga selisih juga dapat berasal dari konfigurasi wilayah.
**Hanya firmware lengkap 165SP09 yang ditargetkan.** Bukti perangkat
dan image yang pernah diuji dicatat terpisah di [STATUS.md](../../STATUS.md).

## Keputusan adaptasi 165SP09

Pilih nomor tahap untuk membuka rencana dan kriteria selesai.
**Adaptasi** menandai perbedaan yang perlu ditangani setelah jalur aktif
dikonfirmasi. **Verifikasi** memerlukan bukti tambahan sebelum memilih
patch. **Pertahankan** memakai implementasi yang sudah sesuai.
**Lewati** mengecualikan perubahan yang tidak relevan bagi X6871.

| Tahap | Keputusan | Temuan dan tindakan |
|---|---|---|
| SP09.0–2 | Pertahankan | Bangun kernel dan modul 7.3 sebagai satu set. Gunakan ABI lokal dan firmware lengkap 165SP09. |
| [SP09.3](MIGRATION.md#sp093--tcpc-usb-pd-dan-pengisian-daya) | Adaptasi | Selaraskan [kepemilikan referensi TCPC](#usb-c-power-delivery-dan-pengisian) beserta konsumennya dan penanganan reattach MT6375. |
| [SP09.3](MIGRATION.md#sp093--tcpc-usb-pd-dan-pengisian-daya) | Verifikasi | Periksa IRQ, APDO/PPS, VDM, status suhu port dan terminasi PE5 terhadap DT dan perilaku stock. |
| [SP09.4](MIGRATION.md#sp094--drm-daya-panel-dan-mml) | Adaptasi | Tangani [batas waktu penantian daya DRM](#drm-cmdq-mml-dan-panel) per fungsi. Pastikan akses register aman dan wakelock seimbang. |
| [SP09.4](MIGRATION.md#sp094--drm-daya-panel-dan-mml) | Verifikasi | Cocokkan struktur `ext_params`, penanganan error CMDQ dan kepemilikan hasil MML. |
| [SP09.4](MIGRATION.md#sp094--drm-daya-panel-dan-mml) | Pertahankan | Gunakan panel RM69220 X6871, GT9916 dan pencarian alias MML berakhiran 0. |
| [SP09.5](MIGRATION.md#sp095--jpeg-kamera-dan-flash) | Adaptasi | Tutup kekurangan [pelepasan resource JPEG](#jpeg-kamera-dan-flash) yang dikonfirmasi pada probe gagal, remove dan shutdown. |
| [SP09.5](MIGRATION.md#sp095--jpeg-kamera-dan-flash) | Verifikasi | Cocokkan sensor, ISP, EEPROM, aktuator, flash SGM37864 dan firmware CCU dengan unit aktif. |
| [SP09.6](MIGRATION.md#sp096--gpu-thermal-dan-scheduler) | Verifikasi | Bandingkan [Mali, memtrack, FPSGO, governor dan kebijakan thermal](#gpu-cpu-dan-kebijakan-thermal) sebelum mengubah pengaturan performa. |
| [SP09.7](MIGRATION.md#sp097--boot-awal-penyimpanan-dan-konektivitas) | Verifikasi | Periksa [urutan UFS/RPMB](#penyimpanan-dan-urutan-pemuatan), dukungan block dan SCSI, firmware SOC7, [konektivitas](#konektivitas-dan-modul-lain), sentuh, audio, modem, SCP dan APU. |
| [SP09.7](MIGRATION.md#sp097--boot-awal-penyimpanan-dan-konektivitas) | Pertahankan | Gunakan helper UFS di common bila perilakunya setara. Pertahankan [firmware SP09](#firmware-pendamping) untuk GPU, radio dan kamera. |
| Lintas tahap | Lewati | Panel dan sensor varian lain, jalur MT6881, alias MT6661, Exynos HVM serta mode uji tanpa konsumen X6871. |

## Selisih yang tidak diporting

Fungsi berikut ada di modul stock tetapi tidak ada di port. Pemeriksaan
statis pada kode, DT, HAL dan framework 165SP09 tidak menemukan jalur yang
aktif di X6871. **Belum ada yang diuji di perangkat.** Buka kembali bila
ditemukan pemakai atau node DT yang aktif.

| Modul stock | Selisih | Alasan dilewati |
|---|---|---|
| `board_temp` | Uevent `TOO_HOT` dan `COOL_DOWN` | `tranhbm.jar` dan `services.jar` menerimanya, tetapi `ro.vendor.tran.hbm.thermal-patch` dan `ro.tran_temp_backlight_optimiz` tidak diatur. Kecerahan memakai `tran_board_temperature`. |
| CCCI | `/dev/ccci_ipc_tran` | `tranradionet` hanya mengirim ioctl `0x437e` dan `0x437f`. Driver stock juga tidak mengenalinya. |
| `mtk_battery_manager`, `tc_charger` | `low_power_shutdown` dan perbaikan baterai mandiri | Memerlukan `support_bat_self_repair`, yang tidak ada di DT. |
| `tc_charger` | `boostic_pwm_mode` | Perangkat `boost_ic` tidak didaftarkan modul mana pun. |
| `tc_pep50`, `tc_gauge` | Parameter PE5.0 menurut ID baterai | Memerlukan `support_multi_bat_parameter`, yang tidak ada di DT. |
| `mtu3` | `mtu3_suspend_reset_work` | Memerlukan `usb-psy-name`, yang tidak ada di DT. |
| `mtk_scp_audiocommon` | Clock dan log audio SCP | Node `mediatek,scp-audio-core` tidak ada di DT. |
| `ufs-mediatek-mod` | `irq_affinity_boost` dan catatan error Transsion | Pemakai `irq_affinity_boost` hanya `eara_io_service` untuk SoC lain. Sisanya telemetri. |
| `spmi-mtk-pmif`, `log_store` | Penanganan IRQ CRC dan pesan perangkat | Hanya mencetak log diagnostik. |
| `mtk-uart-apdma` | Callback `device_synchronize` | Port menunggu IRQ dan melepas deskriptor di `terminate_all`. |
| Display | `lcm_node` dan `lcm_hbm_state` | Hanya dibaca pengujian pabrik di `libgf_hal.so`. |

`tran_fp`, `sensorhub`, `rtc-mt6685`, `flashlight` dan `tc_gauge` tidak
memiliki selisih fungsi lain yang perlu diporting. Untuk node sentuh, lihat
[TOUCH-001](../../subsystems/touch.md#touch-001).

## Cakupan dan ABI

| Partisi | Berkas SP20 | Berkas SP09 | Berkas lama dengan perubahan kode |
|---|---:|---:|---:|
| `vendor_boot` | 237 | 238 | 80 |
| `vendor_dlkm` | 219 | 219 | 106 |
| `odm_dlkm` | 71 | 71 | 41 |
| `system_dlkm` | 81 | 82 | 64 |
| Total | 608 | 610 | 291 |

Semua 608 path lama tetap ada dan SHA-256 tiap berkas berubah. Ada 62
salinan lintas partisi pada setiap rilis. Setelah mencocokkan nama
internal dan hash, jumlah modul unik naik dari 546 menjadi 548.

- **264** modul lama berbeda byte pada seksi executable.
- **10** lainnya memiliki instruksi sama dengan perubahan pada objek
  bernama, teks, alias atau arsip yang diperiksa.
- **272** sisanya tidak menunjukkan kedua jenis perubahan tersebut.
  Pada seluruh 282 modul dengan instruksi sama, daftar relokasi panggilan
  langsung dan referensi eksternal dari kode juga sama setelah diurutkan.
  Target lokal, data anonim dan tata letak masih bisa berbeda.

| Identitas | [155SP20](SOURCES.md#dump-stock-per-rilis) | [165SP09](SOURCES.md#dump-stock-per-rilis) |
|---|---|---|
| Dump dan OP | `4a74bdd85d3f` · OP008PF001AZ | `e0501d9ba721` · OP007PF001AZ |
| Patch keamanan sistem dan vendor | 2026-09-05 | 2026-11-05 |
| Kernel modul vendor | `6.12.38-android16-5-gcc51d883045d-4k` | `6.12.58-android16-6-g32fc8147b5dc-4k` |
| Identitas build system DLKM | `gb575a0b6e647-ab14355190` | `g59d87130986d-ab15472332` |
| CRC `module_layout` | `e976b219` | `797f2b3e` |

CRC berubah untuk 3.649 nama simbol impor yang terdapat pada kedua
rilis. Himpunan `depends` tiap modul lama tetap sama walaupun impor
simbol berubah. Tiga modul menambah ekspor, yaitu `tcpc_class`,
`cdc_ncm` dan `cdc_ether`. Jangan mencampur biner antarrilis atau
memindahkan modul stock 6.12 ke 7.3. Gunakan [audit ABI lokal](../../ABI.md#abi-lokal-x6871).

## USB-C, Power Delivery dan pengisian

`tcpc_class` adalah satu-satunya modul lama dengan perubahan `version`.
SP20 dan source device `aae55a8d79be` memakai `2.0.32_MTK`. SP09
memakai `2.0.34_MTK`. Perbandingan biner menemukan 427 nama fungsi
dengan perbedaan, termasuk tujuh tambahan dan lima yang hilang.

| Bukti | Implikasi untuk SP09.3 |
|---|---|
| [TCPC Samsung MT6835](https://github.com/ramabondanp/samsung-mt6835-kernel-6.18/blob/aef3e66c196f2d8367c1c05834bcc1c1904cf490/kernel/kernel_device_modules-6.18/drivers/misc/mediatek/typec/tcpc/tcpci_core.c#L30) memakai `2.0.34_MTK`. Jalur `tcpc_aw` memakai `2.0.31_MTK`. | Periksa `tcpc` biasa. Donor memiliki `dpm_select_pdo_from_apdo`, `pd_dpm_send_pps_status` dan pemeriksaan `device_is_bound` sebelum IRQ yang sejalan dengan simbol atau impor baru SP09. |
| Catatan revisi donor di `tcpci_core.c` sekitar baris 1027 membahas SPR AVS, SinkTxNG dan retry VDM. | Periksa konfigurasi dan konsumen X6871 sebelum menyimpulkan fitur aktif. |
| SP09 mengekspor `tcpc_dev_put` yang diimpor `rt_pd_manager` dan `tcpc_mt6375`. Ada `tcpc_reattach_init_work`, `allow_otg_highv_soc` dan `enable_div2_reverse_test`. Keempat nama tidak ditemukan di dua direktori TCPC donor. | Telusuri pemilik referensi sejak lookup, kegagalan probe, reattach sampai remove. Penggantian seluruh direktori donor berisiko menghilangkan perilaku vendor. |
| MT6375 beralih ke ejaan dengan tanda hubung. Flag deteksi benda asing hilang, flag source PDO berubah dan ambang PE5 turun dari 500 ke 425. | Ikuti [hasil setelah overlay](DT.md#mt6375-dan-usb-power-delivery). Periksa negosiasi PD, cabut-pasang dan OTG tanpa menaikkan batas daya. |

`tc_trancare` menambah teks terkait suhu baterai, `port_burning` dan
efisiensi PE50. `tc_charger_framework` berubah pada jalur pencabutan
dan pengiriman data suhu. `tc_chg_type_det` menyebut
`support_pd_tcp_curr_ctrl` dan pengisian nirkabel terbalik.
`pca_tfcp_ta` kehilangan impor `tran_dev_get_prop`. Aktivasi masing-masing
jalur perlu dibuktikan pada unit X6871.

## DRM, CMDQ, MML dan panel

Relokasi AArch64 `CALL26` dan `JUMP26` di `mediatek_drm_v1.ko`
menunjukkan panggilan `schedule_timeout` pada tiga fungsi SP09.
Di SP20 ketiganya memakai `schedule`. SP09 masih memiliki penantian
lain dengan `schedule` di `mtk_atomic_commit`.

| Fungsi | Source device 7.3 di `mediatek_v2/v1` | Yang perlu diperiksa |
|---|---|---|
| `mtk_atomic_commit` | `mtk_drm_drv.c` sekitar 2234 | Keadaan daya ketika commit dilanjutkan |
| `mtk_drm_crtc_wk_lock` | `mtk_drm_crtc.c` sekitar 15251 | Keseimbangan `__pm_stay_awake` dan `__pm_relax` saat wakelock dilewati |
| `mtk_drm_ioctl_mml_gem_submit` | `mtk_drm_gem.c` sekitar 907 | Nilai balik dan kepemilikan buffer saat waktu habis |

Pesan baru untuk `kernel_pm` menyebut **10 detik**, termasuk jalur
melanjutkan commit dan melewati wakelock. Source port masih memakai
`wait_event_interruptible` dan donor Samsung v1 yang diperiksa masih
memiliki pesan lama. Bukti statis belum menunjukkan timeout pernah
terjadi pada perangkat atau menjelaskan glitch layar.

Empat fungsi tambahan DRM bernama MT6881, sedangkan DT X6871 menyebut
MT6895. CMDQ mengubah simbol penanganan error dan flush. Source port
sudah memiliki `cmdq_task_handle_error`. Fungsi `handle_comp_config_result`
dan `mml_pq_comp_config_ioctl` masih ada di source. Inlining dapat
memengaruhi kemunculan simbol MML. [Lookup tuning MML](DT.md#mml-dan-iommu)
sudah cocok dengan SP09.

| Varian | Panel menurut nama modul | SP20 | SP09 |
|---|---|---|---|
| CL9 | ILI7838E FHD+ DSI CMD DSC TM 120 Hz | Ada | Ada |
| CL8 | RM69220 FHD+ DSI VDO DSC CSOT 144 Hz | Ada | Ada |
| X6861 | RM69220 FHD+ DSI VDO DSC CSOT 144 Hz | Tidak ada | Baru |
| X6871 | RM69220 FHD+ DSI VDO DSC CSOT 144 Hz | Ada | Ada |

Kedua overlay memilih RM69220 X6871 dan menyebut Goodix GT9916.
X6861 memiliki alias DT sendiri. Daftar pemuatan memuat beberapa
varian. LI8 muncul pada nama aset Iris tanpa modul panel tersendiri.
Blob Iris LI8 dan X6871 serta XML warna X6871 tetap identik antarrilis.
Instruksi panel X6871 sama. Tiga objek `ext_params` untuk 60/120/144 Hz
masing-masing bertambah dari 67.928 ke 67.944 byte. Perubahan tata letak
struktur dapat menjelaskan tambahan 16 byte tersebut.

## JPEG, kamera dan flash

DT mengaktifkan `mediatek,jpgdec` pada `/soc/jpgdec0@17040000`.
SP09 menambah `jpeg_drv_hybrid_dec_teardown` dan
`jpeg_drv_release_resources` di `jpeg-driver`. Relokasi `jpeg_remove`
memperlihatkan `unregister_pm_notifier` serta `__pm_runtime_disable`.
Helper baru melepas interconnect, clock, mapping I/O dan IRQ, tabel OPP
serta device link.

Di `drivers/misc/mediatek/jpeg/jpeg_drv.c` port 7.3 ada dua lokasi
pendaftaran notifier sekitar baris 1407 dan 1412. `jpeg_remove` sekitar
1429 membebaskan IRQ, mengubah flag dan melepas persiapan DVFS.
Periksa kegagalan probe, remove dan shutdown, termasuk resource yang
sudah dikelola `devm`. Temuan decoder ini belum menjelaskan foto malam
yang menjadi hitam setelah diproses.

| Area | Perubahan dan batas kesimpulan |
|---|---|
| Sensor | `imgsensor` menambah entri `s5khm6sxx6861`, `gc02m3x6861`, `s5kjn1sub1907` dan `s5kjn1wide`. DTBO X6871 tetap menyebut `s5khm6sx`, `gc32e1`, `gc02m3` dan `gc02m3macro`. |
| Kalibrasi dan fokus | EEPROM menambah jalur 2A, PDAF dan LSC. `mainaf` menambah `PD9151PAF`, `main2af` menambah `CN3938VAFA`. Verifikasi sensor aktif sebelum mengadaptasi tabel. |
| ISP | `mtk-cam-isp` menambah objek tabel stagger RAWI. `ancrawsvq_cfg.json` menyebut Video SuperNight. Dampak pada foto diam belum diketahui. |
| Flash | `flashlight` memuat `flashlights_cp2155`. Di `TranFlashConfig.json`, nilai `type` SGM37864 berubah dari 2 ke 1. Setelah konversi ID berbasis satu di `flashlight-core.c`, indeks `(type,ct,part)` menjadi `(0,0,1)` sesuai DT. Periksa chip unit dan jalur HAL. |

## GPU, CPU dan kebijakan thermal

- `mali_kbase_mt6895_a16w` memuat `kbase_mmu_sync_pgd_cpu`, perbedaan
  pada migrasi halaman, `kbase_ioctl` dan antrean KCPU serta pesan dump
  fwlog CSF. Source Avalon a16w di repo vendor `25ed5c2709f4` sudah
  memuat helper sinkronisasi dan dump fwlog. Bandingkan implementasinya.
  `mtk_heap_debug` kehilangan handler kprobe proses dan FD serta teks
  EGL memtrack. Periksa konsumen memtrack.
- Jumlah nama fungsi berbeda mencapai 14 di `scheduler`, 11 di
  `trans_sched`, 10 di `cpufreq_sugov_ext` dan 25 di `fpsgo`. Pada
  `get_turn_point_freq` serta `init_freq_ceiling_floor`, SP09 memanggil
  `pd_util2freq` langsung. SP20 memperlihatkan `pd_util2opp` dan
  `em_cpu_get`. Source port `get_turn_point_freq` sudah memanggil
  `pd_util2freq`. FPSGO SP09 memuat identitas Clang 22.0.1 dan 19.0.1,
  sedangkan SP20 hanya 19.0.1. Belum ada pengukuran perubahan performa.

Di luar DT, `vendor/etc/vconfig/thermalEngine/GameThermalEngineTypeList.xml`
berubah dari versi `20260903` ke `20261013`. Semua waktu berikut dalam detik.

| Parameter | TYPE | SP20 | SP09 |
|---|---|---:|---:|
| `pcb_window_size` | 0–3 | 30 | 10 |
| `pcb_temp_sampling_period` | 0–3 | 10 | 3 |
| `call_back_period` | 0–2 | 60 | 6 |
| `call_back_period` | 3 | 30 | 6 |

WhiteList dan PowerConfig pendamping tetap sama. Berkas
`thermal_policy_20.conf` dan `thermal_policy_21.conf` muncul. Kebijakan
aktif saat runtime belum diketahui. Ukur suhu PCB, waktu frame dan
pembatasan clock pada beban yang sama sebelum mengubah governor.

## Penyimpanan dan urutan pemuatan

Pada `modules.load` normal dan recovery di `vendor_boot`, enam modul
bergeser ke belakang tujuh modul lain. Urutan relatif di dalam setiap
kelompok tetap.

| Kelompok | Urutan dalam kelompok |
|---|---|
| Lebih awal di SP09 | `tran_sd_mod`, `tran_scsi_mod`, `tran-ufshcd-pltfrm`, `tran-ufshcd-core`, `tran_mmc_block`, `tran_block`, `low_latency_sched` |
| Menyusul di SP09 | `rpmb`, `rpmb-mtk`, `ufs-mediatek-mod`, `ufs-mediatek-dbg`, `tran-proc-bootdevice-mod`, `blocktag` |

- `tran-ufshcd-core` memuat `ufshcd_pm_qos_update`,
  `ufshcd_mcq_sqe_search`, `tran_ufshcd_force_error_recovery` dan
  `THGJFJT1E45BATP`. Common `01edf3f5566f` sudah memiliki dua fungsi
  pertama di `drivers/ufs/core/ufshcd.c` dengan `pm_qos_mutex` dan
  `ufs-mcq.c`. Cocokkan model UFS sebelum menerapkan quirk.
- `ufs-mediatek-mod` menyebut `mediatek,ufs-disable-vufs18-lpm`.
  Properti ini tidak ditemukan pada DT SP09. Periksa urutan probe
  aktual sebelum mengubah pemuatan.
- `tran_block` memuat `bio_alloc_cache_prune` dan
  `blk_zone_append_update_request_bio`. Instruksi `tran_scsi_mod`,
  `tran_mmc_block` dan `low_latency_sched` berubah. Periksa fungsi yang
  sudah tersedia di common sebelum memindahkan perubahan.

## Konektivitas dan modul lain

| Area | Temuan |
|---|---|
| WLAN | `wlan_drv_gen4m_6895` menambah tiga fungsi offset daya antena HQA. Efek pada pemakaian harian belum diketahui. `cfg80211` menambah `cfg80211_allowed_random_address`. Instruksi `mac80211` berubah. |
| Bluetooth | Instruksi `conninfra` dan jalur Bluetooth GKI termasuk HCI, L2CAP dan SMP berubah. |
| PMIC | Alias `mt6661-3` dan `mt6661-4` muncul untuk AUXADC dan suhu PMIC. Tidak ditemukan nama MT6661 di DTB dan DTBO SP09. |
| Sentuh dan audio | GT9916 berubah ukuran pada jalur proc dan akses data. `tran_audio_typec` memuat `water_src_current`. Sebagian perubahan Goodix, audio, CCCI dan SCP menyangkut uaccess atau `copy_to_user`. |
| APU | Tabel `rt_int_sta_offset` muncul di `apusys`. Fungsi aktif pada unit belum dipastikan. |
| System DLKM | `exynos-hvm.ko` masuk daftar pemuatan dengan alias `samsung,exynos-hvm` tanpa kecocokan DT. `cdc_ncm` menambah tujuh ekspor dan `cdc_ether` dua. Alias USB baru mencakup `8087:095a` di `cdc_ncm` dan `23f2:0003` di `ftdi_sio`. Identitas crate dan toolchain memengaruhi simbol Rust Binder. |

## Firmware pendamping

Sembilan berkas berikut berubah di `vendor/firmware`. Ukuran yang sama
tetap dapat memuat byte berbeda.

| Nama | Byte SP20 | Byte SP09 |
|---|---:|---:|
| `WIFI_RAM_CODE_soc7_0_1b_1.bin` | 1312172 | 1318204 |
| `WIFI_RAM_CODE_soc7_0_1c_1.bin` | 1138616 | 1143112 |
| `firmware_slm_567.bin` | 134144 | 134144 |
| `lib3a.ccu` | 1544888 | 1544992 |
| `mali_csffw.bin` | 282624 | 282624 |
| `soc7_0_ram_bt_1b_1_hdr.bin` | 625604 | 625652 |
| `soc7_0_ram_mcu_1b_1_hdr.bin` | 149464 | 148932 |
| `soc7_0_ram_wmmcu_1b_1_hdr.bin` | 482640 | 483632 |
| `soc7_0_ram_wmmcu_1c_1_hdr.bin` | 482640 | 483632 |

`git_sha` Mali bergeser dari `d39012e54da2` ke `10c221caa2a8`.
Kedua `mtk_ccuv.ko` memuat `lib3a.ccu_dummy` dengan isi sama dan DT
menyatakan `secured=yes`. Dump SP20 tidak memuat `firmware/ccu.img`
di lokasi pembanding. Perubahan `lib3a.ccu` saja belum membuktikan
firmware CCU yang dijalankan ikut berubah. Gunakan pasangan firmware
165SP09 saat menguji driver.

## Keputusan integrasi SP09.7

| Area | Temuan | Keputusan |
|---|---|---|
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

### Modul berlisensi Proprietary

Menurut `modinfo`, hanya empat modul stock yang berlisensi `Proprietary`.
Isinya dibaca dari biner stock. Tidak ada kode biner yang disalin.

| Modul | Fungsi | Keputusan |
|---|---|---|
| `fpsgo.ko` | Menghitung kebutuhan CPU tiap frame | Pengganti terbuka tersedia, lihat [FPSGO](../../subsystems/fpsgo.md) |
| `perf_common_v.ko` | Menyusun data performa untuk trace | Versi GPL sudah ada di repo device dan dimuat |
| `task_turbo_v.ko` | Memilih proses yang diberi prioritas VIP saat CPU penuh, layar disentuh, kamera aktif atau aplikasi dibuka | Tidak dibuat |
| `game.ko` | Engine Cooler dan penghitung frekuensi Loom | Tidak dibuat |

- **`task_turbo_v`**: pemilih otomatis hanya berjalan jika `enable_tt_vip`
  bernilai 1. Bawaan `vip_engine` stock adalah 2 dan DTB/DTBO stock tidak
  memuat `vip-enable`. Pemberian VIP dasar dan pewarisan Binder sudah
  tersedia di `vip_engine`.
- **`game`, Loom**: penghitung frekuensi hanya dipasang untuk hwcode
  `0x1471`, `0x1598` dan `0x6899`. X6871 melaporkan `hw_code:0x1172`,
  sehingga bagian ini juga tidak aktif di stock.
- **`game`, Engine Cooler**: mengganti `sched_yield` berulang pada thread
  game terberat dengan tidur singkat. Bawaan `engine_cooler_enable` adalah
  -1 dan hanya aktif jika layanan performa Android menulis nilai positif.

Nilai `enable_tt_vip` dan `engine_cooler_enable` di perangkat belum dibaca.
Tinjau ulang keputusan jika nilainya 1 saat dipakai atau saat bermain game.

Verifikasi perangkat untuk GPU, thermal, memtrack, model UFS, UFS PM QoS,
Wi-Fi/Bluetooth flavor b, dan konsumen modul GKI belum dijalankan.
