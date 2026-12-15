<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana pembaruan MTK common X6871 di Linux 7.3

Keputusan 15 Desember 2026 (diperbarui setelah analisa D3) · **D1 + D2 selesai di modul (31 commit, 8/8 ABI lokal PASS, D2 belum uji boot perangkat) · D8 ditutup: pertahankan `a16w` · D3 dianalisa (belum ada patch; kandidat terverifikasi tercatat) · D4–D7 terbuka**

Semua perubahan dari donor Samsung MT6835 dikembangkan dan diuji **di 7.3
terlebih dahulu**. Selama D1–D8, cabang stabil 6.18-lts hanya menjadi
pembanding. Setelah seluruh tahap selesai, kita bisa mempertimbangkan
backport per perubahan. Tidak ada backport otomatis.

**Status terkini:** **[D1](#d1-perbaikan-bug-terverifikasi-dan-driver-umum)**
(22 commit, `cb1bc85`..`715adc54251f`, sudah teruji boot Android 17 pada `7.3.2`)
dan **[D2](#d2-storage-usbtype-c-dan-buspmic-inti)** (9 commit atomik,
`28368a3`..`e18bd02fd975`) sudah diterapkan di `alps-kernel_device_modules`
(`x6871-android18-7.3`) dan lulus build penuh `7.3.2` + **8/8 ABI lokal**
(D1 dengan kriteria M5.3 saat audit; D2 sudah diverifikasi ulang dengan
kriteria ABI build `full` aktif; kandidat D2 belum diuji boot di perangkat).
Kriteria ABI lokal aktif memakai ABI build `full` terbaru + allowlist
`x6871.raw` ([`PLAN.md`](PLAN.md#abi-lokal-x6871)); checkpoint berikutnya wajib
memakai kriteria aktif.
**D8 ditutup:** evaluasi stock X6871 dan donor Samsung `a17` menunjukkan `a17`
tidak kompatibel dengan firmware CSF stock (header `0.3` vs `0.4`) dan tidak
membawa platform `mt6895`; `a16w` (`r54p1-11eac0`, UK API 1.38) dipertahankan
(lihat [D8](#d8-evaluasi-mali-a17)).
**Hasil D3:** analisa **[D3](#d3-modem-5g-dan-konektivitas)** (Modem 5G+,
Conninfra/ConnFEM, ConnSCP/ConnADP/BTIF, BT, GPS, FM, dan WLAN Gen4m) selesai
tanpa perubahan kode modul. Kandidat perbaikan nyata untuk jalur X6871 sudah
dipisahkan dari perubahan khusus SoC/Samsung dan kandidat WLAN/ConnFEM yang
dipertahankan lokal; belum ada kandidat yang di-patch atau diuji di perangkat.
**Langkah berikutnya** adalah memutuskan implementasi kandidat D3 secara
atomik atau meninjau **[D4](#d4-fabric-multimedia-co-processor-dan-apusys)**
sesuai prioritas, dengan pengujian per subsistem agar dampak setiap perubahan
bisa ditelusuri.

## Peta kerja (D1–D8)

D1–D8 mengelompokkan seluruh subsistem aktif X6871 untuk mendukung
[M7–M8](PLAN.md). Setiap tahap dapat selesai dengan keputusan mempertahankan
implementasi lokal.

| Tahap | Fokus (Prioritas Modul Aktif X6871) | Bukti yang menentukan keputusan |
|---|---|---|
| [D1](#d1-perbaikan-bug-terverifikasi-dan-driver-umum) | **D1a + D1b selesai (`715adc54251f`, 22 commit, 8/8 lokal, boot 7.3.2 PASS)** | Bug memori/lock/race teratasi dan perilaku jalur X6871 terverifikasi tanpa regresi |
| [D2](#d2-storage-usbtype-c-dan-buspmic-inti) | **D2.1–D2.3 selesai di modul (`e18bd02fd975`, 9 commit, 8/8 lokal kriteria aktif, belum uji boot)** | I/O storage, pengisian PD, OTG/gadget, suspend/resume, dan bus sensor/touch stabil |
| [D3](#d3-modem-5g-dan-konektivitas) | **Dianalisa — belum ada patch modul; kandidat terverifikasi di [D3](#d3-modem-5g-dan-konektivitas)** · Modem 5G+ (ECCCI/DPMAIF/MDDP), Conninfra/ConnFEM, ConnSCP/ConnADP/BTIF, BT, GPS, FM, WLAN Gen4m | 5G+ dual SIM, data, transfer, hotspot/P2P, dan pemulihan pasca-suspend tetap berfungsi |
| [D4](#d4-fabric-multimedia-co-processor-dan-apusys) | CMDQ/GCE, IOMMU, SMI, MMQOS, DMA-BUF Heaps, SCP/VCP, APUSYS | Jalur multimedia/SVP, co-processor SCP/VCP, dan NPU berjalan tanpa fault atau leak |
| [D5](#d5-daya-thermal-gpu-gedgpueb-fpsgosbe-dan-cpufreq) | Thermal/Power Throttling, GPU GED/GPUEB, FPSGO/SBE/Game, CPUFreq | Manfaat terukur tanpa regresi latensi, daya, atau suhu *(ADSP nonaktif di X6871 dilewati)* |
| [D6](#d6-scheduler-task-turbo-dan-vip) | Scheduler, Task Turbo, VIP | Kebijakan punya pemakai nyata dan lolos uji scheduler serta Rust Binder |
| [D7](#d7-display-mdpmml-video-dan-kamera) | DRM, MML, MDP legacy, VCodec, Kamera | Fungsi panel RM69220, Iris5, kamera, OIS, dan codec terjaga |
| [D8](#d8-evaluasi-mali-a17) | **Ditutup — pertahankan `a16w` (`r54p1-11eac0`, UK 1.38)** | Stock X6871 cocok `a16w` + firmware CSF header `0.3`; donor `a17` (`r56p0-14bet0`, UK 1.39) menuntut firmware header `0.4` dan tidak membawa platform `mt6895` |

## Acuan perbandingan dan filter cakupan

| Komponen | Revisi |
|---|---|
| Donor privat Samsung A15x, MT6835, Linux 6.18.21 | `ramabondanp/samsung-mt6835-kernel-6.18` di `aef3e66c196f` |
| GKI 7.3 aktif (`common`, pin AOSP `7.3.2`) | `3859d07ba248` (acuan awal `7.3.1`: `f737500ce56a`) |
| Device dan vendor 7.3 (awal → pasca-D1 → pasca-D2) | `e93d6f1d083c` → `715adc54251f` → `e18bd02fd975` dan `373c51c28a58` |
| Device dan vendor 6.18 | `a1c44ef086a3` dan `277ebdd3672a` |

Bandingkan `kernel/kernel_device_modules-6.18/` dan
`vendor/mediatek/kernel_modules/` donor dengan kedua repo modul lokal.
Gunakan [`full.lock`](../../experiment/7.3/full.lock) untuk menetapkan revisi
aktual sebelum setiap tahap. Pertahankan DTB/DTBO, firmware SP20, antarmuka
ruang pengguna, dan perilaku stock X6871 sebagai acuan.

**Hasil pemetaan ulang 502 modul terpaket X6871 (`M4-experimental/modules.json`):**
- Terdapat **1.200 berkas `.c`** lintas **134 subsistem** (setelah menyaring
  hunk khusus Samsung/Transsion/SoC lain/API 7.3) dan **37 berkas header** di
  `include/*.h` yang berbeda dari donor.
- **Audit header wajib ikut diperiksa:** perubahan struct, enum, atau prototipe
  di 37 berkas `include/*.h` harus ditinjau bersama seluruh modul pemakainya
  agar tidak memicu selisih ABI atau KCFI.
- **Hal yang wajib disaring / dilewati untuk X6871:**
  - Blok khusus Samsung (`CONFIG_SEC_*`, `CONFIG_BATTERY_SAMSUNG`,
    `CONFIG_DRV_SAMSUNG`, `CONFIG_PDIC_*`, `CONFIG_USB_NOTIFY`,
    `CONFIG_MTK_SRIL_SUPPORT`, `CONFIG_KUNIT`/`CONFIG_KTF_TEST_*`).
  - Blok fitur/SoC di luar MT6895 (`mt6991`/`mt6993`/`mt6995`/`mt6878`/
    `mt6835`/`mt6886`, `CONFIG_HYPER_SOS`, `CONFIG_MTK_PKVM_*`, SMMUv3).
  - Modul dengan hardware nonaktif atau tidak ada di DTB stock X6871
    ([`DEVICES.md`](../hardware/DEVICES.md#perangkat-penting)): **ADSP**
    (`adsp.ko`, `adsp-v2.ko`, `mtk-vow.ko` — ketiga node ADSP berstatus
    `disabled` di DTB stock), `ps5170.ko`, dan `rt4831a_drv.ko`.
  - Adaptasi Linux 7.3 lokal (`timer_delete`, `WQ_PERCPU`/`WQ_UNBOUND`,
    `system_percpu_wq`/`system_dfl_wq`, `register_syscore`, Rust Binder,
    `V4L2_PIX_FMT_MT_AV1`, `devm_drm_panel_alloc`) serta kustomisasi
    Transsion (`tran_sensor`, `tc_charger_framework`, `iris5`, `goodix`,
    `aw22xxx`, `fs1599`, `rfg-mtk-tran-conf-diff`).

## D1 Perbaikan bug terverifikasi dan driver umum

### D1a Bugfix terverifikasi prioritas tinggi (modul aktif X6871)

Seluruh 9 kelompok temuan berikut telah diterapkan dalam **15 commit atomik**
di `alps-kernel_device_modules` (`x6871-android18-7.3`, `cb1bc85`..`d005194d1949`),
lulus `checkpatch.pl`, build penuh `502` modul, `3/3` `check-private-structs.py`,
`90` pasangan KCFI (`0` mismatch), dan **8/8 ABI lokal PASS** (belum diuji boot
di perangkat; hash image lihat [`STATUS.md`](STATUS.md#image-rujukan)):

| Urutan | Modul & Berkas | Ringkasan Perbaikan & Commit (`alps-kernel_device_modules`) |
|---|---|---|
| 1 | `cmdq-sec-drv.ko` · `cmdq-sec-helper.c` | **Heap buffer overflow** `cmdq_sec_pkt_set_data_meta_count()`: ganti `sizeof(*sec_data)` ke `sizeof(struct cmdq_sec_addr_meta)` (`cb1bc85`). |
| 2 | `ccci_md_all.ko` · `port_proxy.c` | **UAF & open race:** `atomic_cmpxchg` di `port_dev_open()`, cek `if (!count)`, dan *bounce buffer* + `skb_pull()` dalam `rx_skb_list.lock` pada *partial read* (`4f84609`). |
| 3 | `mddp.ko` · `mddpwh_sm.c`, `mddp_sm.c` | Cek batas `md_msg->data_len > MDFPM_TTY_BUF_SZ`, perbaikan batas `snprintf` di `print_unexpected_id()`, dan validasi `buffer_len` (`915272f`). *(Hunk `app->reset_cnt` di `mddp_sm.c` tidak di-port karena jalur lokal `mddpwh_sm.c` sudah menangani reset count + notifikasi WLAN.)* |
| 4 | `clk-common.ko`, `fhctl.ko` · `clkchk.c`, `clk-fhctl-debug.c` | Guard `in_interrupt() \|\| irqs_disabled()` di `clkchk_get_all_clk()` (`0411d19`) dan batas lebar `%31s`/`%8x` pada `sscanf` debugfs FHCTL (`a257444`). |
| 5 | `mtu3.ko` · `mtu3.h`, `mtu3_gadget.c` | Pelacakan `mreq->status` di bawah `mtu->lock` untuk mencegah *double enqueue* serta penguncian cek `mtu->gadget_driver` di `mtu3_gadget_start()` (`f7f1400`). |
| 6 | `mtk_md_power_throttling.ko`, `mtk_battery_oc_throttling.ko` | Perluasan cakupan `md_thl_lock` & `md_temp_lock` + unlock cabang `else` (`8951966`) dan cek NULL `if (!oc_thd) return -ENOMEM;` (`7df9de1`). |
| 7 | `thermal_interface.ko`, `thermal_trace.ko` | Inisialisasi seluruh 10 slot `eas_previous_temp[0..9] = 25000` (`2495c6e`) dan serialisasi akses timer/sysfs dengan `thermal_trace_data.lock` (`4ea30ce`). |
| 8 | `mtk_sec_heap.ko`, `gz_tz_system.ko` · `mtk_heap_priv.h`, `mtk_sec_heap_main.c`, `kree_mem.c` | Pencocokan `direction` + `tab_id` di `get_iova_cache()` (`250eec0`) dan penanganan OOM `add_shm_list_node()` beserta cleanup list penuh (`797237d`). |
| 9 | `pinctrl-mtk-v2.ko`, `pinctrl-mtk-common-v2_debug.ko`, `device-apc-common.ko`, `aee_hangdet.ko` | Cek `pinmux < 0` + `!hw->base` + NULL `gdesc`/`parent` (`7abff10`), mutex registrasi callback & mask IRQ violation nonaktif (`194f681`), serta `DEFINE_RAW_SPINLOCK(hrtimer_lock)` (`d005194`). |

### D1b Kandidat driver umum (LPM, baterai, audio ASoC, SensorHub)

Seluruh kandidat D1b sudah diaudit penuh terhadap donor `aef3e66c196f`: **7
perbaikan nyata** diterapkan sebagai **7 commit atomik** (`68b5ce8`..`715adc54251f`,
lulus `checkpatch.pl` 0 error/0 warning, build penuh `502` modul, `3/3`
`check-private-structs.py`, `90` pasangan KCFI `0` mismatch, dan **8/8 ABI
lokal PASS**; belum diuji boot di perangkat), sementara 3 berkas audio
dipertahankan lokal berdasarkan bukti audit:

| Urutan | Kandidat | Keputusan & Commit (`alps-kernel_device_modules`) |
|---|---|---|
| 1 | `mtk-lpm-legacy.ko` · `mtk_lp_sysfs_procfs.c` | **Diterima (`68b5ce8`):** tambah `++*ppos;` di `mtk_lp_sysfs_procfs_seq_next()` agar sesuai kontrak `seq_file` saat baca pendek/EOF. Isi node tidak berubah. |
| 2 | `mtk_battery_manager.ko`, `mt6375-battery.ko` · `mtk_battery_coulomb_service.c`, `mtk_battery_interface.c`, `mt6375-gauge.c` | **Diterima selektif (`c9b3dd1`, `c2d5791`, `11db394`):** baca ulang `GAUGE_PROP_COULOMB` setelah callback melepas/mengambil mutex, lindungi reset `is_under_shutdown_voltage` dengan `sdc->lock`, dan kembalikan error saat `regmap_raw_read()` gagal di `coulomb_get()`. *(Dilewati: `CONFIG_BATTERY_SAMSUNG*`/`CONFIG_SEC_FACTORY`, fitur `openrg` ZCV latch, dan penghapusan clear `FG_ZCV_DET_EN`; kalibrasi Transsion & `tc_charger_framework` utuh.)* |
| 3 | `audio_ipi.ko`, `snd-soc-mtk-common.ko`, `snd-soc-mtk-scp-ultra.ko`, `snd-soc-mt6368.ko` | **`audio_ipi_dma.c` diterima (`d2ffa9a`):** `AUDIO_OPENDSP_USE_CM4_A` aktif lewat SCP; perbaiki `else if` → `if` normalisasi `write_idx` dan cegah underflow `uint32_t` di `audio_region_free_space()`. **Dipertahankan lokal:** `mtk-afe-fe-dai.c` (lokal sudah mematikan memif aktif sebelum free dan sudah memakai `afe->irq_alloc_lock`; `irqs_lock` donor dead code), `mtk-scp-ultra-platform-driver.c` (rewrite 1.105 baris yang mengubah ABI kcontrol/notifier/uevent Elliptic SP20), dan `mt6368.c` (donor menghapus rute `RCV_MUX_PLAYBACK_R_DAC`). |
| 4 | `sensorhub.ko` · `ready.c` | **Diterima (`51eeb2b`):** pindahkan `scp_wdt_reset(0)` ke luar `sensor_ready_lock` via `bool do_scp_reset` agar tidak memanggil `scp_awake_lock()` dalam konteks spinlock/IRQ-disabled; `WQ_PERCPU` 7.3 tetap dipertahankan. |
| 5 | `sensorhub.ko` · `sensor_list.c` | **Diterima (`715adc5`):** bebaskan `buffer` lewat label `out:` (`kfree(buffer)`) pada jalur error maupun sukses di `__sensor_list_get_list_v2()`. Jalur v1, `tran_sensor.c`, dan `SENSOR_TYPE_SENSOR_MAX = 106` tetap utuh. |

Pertahankan `tran_sensor.c`, `SENSOR_TYPE_SENSOR_MAX = 106`, pelacakan ACK, dan
perbaikan workqueue 7.3 (`57422f8260f5`, `e93d6f1d083c`) pada SensorHub,
`ts_scp_common`, `cpudvfs`, dan `trace_mmstat`.

## D2 Storage, USB/Type-C, dan bus/PMIC inti

Seluruh subsistem D2.1–D2.3 telah diaudit penuh terhadap donor `aef3e66c196f`
dan **9 perbaikan nyata** telah diterapkan sebagai **9 commit atomik** di
`alps-kernel_device_modules` (`x6871-android18-7.3`, `28368a3`..`e18bd02fd975`,
lulus `checkpatch.pl` 0 error/0 warning, build penuh `502` modul pada `7.3.2`,
`3/3` `check-private-structs.py`, `97` pasangan KCFI `0` mismatch, `70/70` unit
test, dan **8/8 ABI lokal PASS** (kriteria aktif; sebelumnya juga lulus kriteria
M5.3 saat audit; kandidat D2 belum diuji boot di perangkat — hash image lihat
[`STATUS.md`](STATUS.md#image-rujukan)):

| Sub-tahap | Modul & Berkas | Keputusan & Commit (`alps-kernel_device_modules`) |
|---|---|---|
| D2.1 | `ufs-mediatek-mod.ko` · `ufs-mediatek.c` | **Diterima (`28368a3`):** bersihkan `MCQ_INTR_EN_MSK` tanpa syarat di `ufs_mtk_config_mcq()`, keluar segera bila `ufshcd_system_suspend()` gagal, lindungi transisi LPM vreg & RTFF MTCMOS dengan `!ufshcd_is_ufs_dev_active(hba)` (tetap menjaga `host->phy_dev` PM lokal), dan validasi `snprintf()` di `ufs_mtk_vreg_fix_vcc()`. *(Dilewati: `ber_work`/HS-G6 UFS 5.0, `ufs_noc_clki`, `phy-mtk-ufs.c`, dan penghapusan inisialisasi `MTK_MCQ_INVALID_IRQ`.)* |
| D2.1 | `ufs-mediatek-mod.ko` · `ufs-mediatek-rpmb.c` | **Diterima (`1201d35`):** perpanjang timeout tunggu `luns_added` dari `10 * HZ` ke `30 * HZ` dan tambahkan retry `TEST_UNIT_READY` pada `UNIT_ATTENTION` lewat `ufs_mtk_test_rpmb_ready()` pasca-registrasi RPMB. *(Hook 7.3 `scsi_cmnd` & `hrtimer_setup` dipertahankan.)* |
| D2.2 | `tcpc_class.ko` · `tcpci_event.c`, `tcpci_typec.c`, `tcpm.c` | **Diterima (`4d54fff`):** bebaskan `pd_event` saat antrean penuh pada `__pd_put_cc_attached_event()` via `__pd_put_free_event()`, lindungi pembacaan `pd_wait_pr_swap_complete` dan `typec_during_direct_charge` dengan `tcpc->access_lock`, jaga `typec_enable_vconn()` saat peran VCONN bukan source, kunci `pd_port->pd_lock` di `tcpm_inquire_pd_charging_policy_default()`/`tcpm_reset_pd_charging_policy()`, serta cek `payload != NULL` di `tcpm_dpm_bk_copy_data()`. *(Dilewati: poll `device_is_bound()` di `tcpci_core.c` karena bukan simbol KMI maupun allowlist `x6871.raw`.)* |
| D2.2 | `tcpc_mt6375.ko` · `tcpc_mt6375.c` | **Diterima (`e7d8e2b`):** atur pin CC non-aktif ke `TYPEC_CC_OPEN` saat `typec_attached_src` di `mt6375_set_cc()`, dan batalkan `wd_polling_dwork` sebelum mengaktifkan proteksi air di `mt6375_set_water_protection()`. *(Dilewati: `wait_event_interruptible` tanpa cek `-ERESTARTSYS`, `vbus_dischg_gpio`, hook `CONFIG_PDIC_*`/`CONFIG_VBUS_NOTIFIER`, `ps5170.ko`; `system_percpu_wq`, `MODULE_IMPORT_NS("IIO_CONSUMER")`, dan `tc_charger_framework` utuh.)* |
| D2.2 | `mtu3.ko` · `mtu3_host.c` | **Diterima (`4a97f97`):** perbaiki overwrite bitmask `check_clk =` → `|=` `SSUSB_U3_MAC_RST_B_STS` di `ssusb_host_enable()`, tambahkan cek `max_speed_host` & `ssusb_check_clocks()` di `ssusb_host_resume()`, lindungi `pdev->dev.driver` sebelum `to_platform_driver()`, serta lepas refcount `put_device()`/`of_node_put()` di `ssusb_get_host_rscs()`. |
| D2.2 | `xhci-mtk-hcd-v2.ko` · `xhci-mtk.c`, `xhci-sideband.c` | **Diterima (`5e46fcb`):** nolkan buffer stack sebelum `copy_from_user()` di `xhci_mtk_testmode_write()` dan cek `!sb->vdev` di bawah `sb->mutex` pada `xhci_sideband_add_endpoint_()`. |
| D2.3 | `i2c-mt65xx.ko` · `i2c-mt65xx.c` | **Diterima (`3140c10`):** tunda `dma_unmap_single()` ke jalur `dma_unmap:` setelah reset controller saat timeout/ACKERR dengan `i2c_put_dma_safe_msg_buf(..., ret == 0)` pada jalur baca, pindahkan kepemilikan `kfree(dma_multi_wr_buf)` ke `mtk_i2c_transfer()`, hapus blok duplikat `dma_set_mask()`, dan matikan runtime PM/autosuspend pada jalur error `mtk_i2c_probe()`. |
| D2.3 | `rtc-mt6685.ko` · `rtc-mt6685.c` | **Diterima (`01c9b00`):** kembalikan `false` (bukan kode error negatif yang menjadi `true`) pada `bool mtk_rtc_check_set_time()`, simpan dan pulihkan `alm->time` serta hitung `scheduled`/`p_alm.time` dari timestamp sebelum offset di `mtk_rtc_set_alarm()`, dan kunci `rtc_shutdown_lock` saat mengosongkan `rtc_is_shutdown` di `mtk_rtc_probe()`. |
| D2.3 | `clk-common.ko` · `clkchk.c` | **Diterima (`e18bd02`):** lengkapi guard `in_interrupt() \|\| irqs_disabled()` untuk cabang `clkdbg_pvd_clks` di `get_all_provider_clks()`, cek `IS_ERR_OR_NULL()` untuk `c_hw`/`c_name`/`p_name`/`comp_name`, dan ubah `chk_and_dump_enabled_clks()` mengembalikan `bool` agar `clk_chk_dev_pm_suspend()` tidak mengulang suspend bila tidak ada clock aktif yang cocok. |
| D2.3 | `spi-mt65xx.ko`, `spmi-mtk-pmif.ko`, `mtk-spmi-pmic.ko`, `8250_mtk.ko`, `mtk-uart-apdma.ko`, `clk-pll.c`, `mt6375.c` | **Dipertahankan lokal:** selisih donor khusus SoC baru (`fifo_cnt_thr`, PMIC MT6661/MT6667/MT6377/MP1161, rewrite besar UART/SPMI) sementara adaptasi 7.3 (`irq_domain_create_linear`, `.determine_rate`) dan jalur GT9916 SPI / PMIC MT6895 sudah bersih. |

Pengujian perangkat M7 untuk D2 berfokus pada I/O acak UFS & RPMB/FBE,
pengisian cepat PD/PE/HL7139A, ADB/MTP & OTG host, bus I2C/SPI (GT9916,
MT6375, Iris5, FS15xx, NFC, kamera), alarm RTC, dan suspend/resume berulang.

## D3 Modem 5G+ dan konektivitas

**Keputusan (15 Desember 2026): analisa D3 selesai; belum ada kode modul yang
diubah.** Pembanding: source aktif `full.lock` pasca-D2 (`e18bd02fd975`
device, `373c51c28a58` vendor) terhadap donor Samsung MT6835
`aef3e66c196f`, dengan acuan stock X6871 `4a74bdd85d3f`. Seluruh kandidat di
bawah **belum di-patch, belum di-build ulang, dan belum diuji di perangkat**.

**Ringkasan keputusan per subsistem**

| Subsistem | Bukti jalur aktif X6871 | Selisih donor | Keputusan |
|---|---|---|---|
| Modem (`ccci_md_all.ko`, `ccci_dpmaif.ko`, `ccci_util_lib.ko`, `mddp.ko`, `ccmni.ko`) | DTB stock `mddriver`: `ap-plat-info=0x1aef` (6895), `md-generation=0x189a` (6298), tanpa `ccci-ctrl-mtcmos`; `dpmaif-ver=3`, `plat-info=6895`, `dpmaif-cap=0x4a` (TXBUSY_STOP/HWTXCSUM/USE_RESV_MEM; tanpa LRO/2RXQ/HW UDP GRO), `net-spd-ver=5`; `CONFIG_MTK_SRIL_SUPPORT` dan `CONFIG_MTK_CCCI_DUMP` off | `eccci` 75 berkas beda (+2 khusus donor), `mddp` 11, `ccmni` 2, `ccci_util` 12 | Ambil kandidat terpilih; saring SRIL/KTF/TC10/SoC baru dan fitur yang butuh kapabilitas/firmware baru |
| Conninfra/ConnFEM (`conninfra.ko`, `connfem.ko`) | Platform `mt6895` memakai `emi_mng` GPS EMI dari `/soc/gps@18c00000` (`emi-addr` 32-bit), `core_lock`, dan `consys_hw_detect_adie_chipid`; DT stock `consys@18000000` memakai `tcxo_support = "false"` | `mt6895` 5/34 berkas beda (format/static/tipe); `conninfra` 91 berkas ada beda + 370 baru; `connfem` 12 beda + 2 file baru (`connfem_subsys_cfg.*`) | Ambil perbaikan kecil yang terverifikasi; tolak rename properti DT, tipe remap kosmetik, dan API/UAPI ConnFEM v3 |
| ConnSCP/ConnADP/BTIF (`connscp.ko`, `connadp.ko`, `btif_drv.ko`) | `connscp` memakai `conap_scp` + `msg_thread`; `btif_drv` memakai DMA/PAD BTIF; tidak ada platform baru yang relevan | `conn_scp` 8, `connectivity` 7 (`+2` `conn_tasar`), `conn_md` 3, `btif` 3 | Ambil perbaikan loop/timeout/state ConnSCP; tolak TASAR/Samsung dan perubahan kosmetik |
| BT, GPS, FM (`bt_drv_6895.ko`, `gps_drv_dl_v050.ko`, `gps_pwr.ko`, `gps_scp.ko`, `fmradio_drv_connac2x.ko`) | `bt_drv_6895` dibangun dari `bt/mt66xx` (bukan `bt/linux_v2`); GPS v050 dengan `GPS_DL_GET_INFO_FROM_NODE=1` dan `GPS_DL_HAS_MCUDL=0`; DT FM stock `family-id=0x6983`, `host-id=0x6895` | BT 75 beda (+25 donor, 57 hanya lokal); GPS 194 beda (+13 donor); FM 31 beda (+1 donor) | Ambil fix terbatas yang aktif di jalur 6895/v050/family `0x6983`; tolak fitur chip baru, perubahan volume/RDS/UAPI, dan `bt/linux_v2` |
| WLAN Gen4m (`wlan_drv_gen4m_6895.ko`, `wmt_chrdev_wifi_connac2.ko`) | `wlan_drv_gen4m_6895`: `SOC7_0`, `CONNAC2X2`, HIF AXI, NAN; 180 berkas sumber aktif, 141 berbeda/absen di donor (139 beda + 2 absen) | Donor membawa `SOC8_0`, MT6657/MT7999, `gen4m_ext`, dan banyak fitur/API baru; 463 berkas yang ada berbeda | **Pertahankan lokal** demi NVRAM, firmware, dan HAL X6871; hanya usulkan kandidat kecil yang terikat jalur SOC7_0/AXI |

### Kandidat modem 5G+

| Berkas | Temuan terverifikasi | Tindak lanjut |
|---|---|---|
| `eccci/fsm/md_sys1_platform.c` | `ccci_pm_event()` + `wait_pm_resume()` menunggu PM resume sebelum `pm_runtime_get_sync/put_sync` di `md_cd_power_on/off` dan dummy MTCMOS. Aktif di X6871 karena `ccci-ctrl-mtcmos` tidak ada di DT dan legacy clk PG off (`CONFIG_COMMON_CLK_PG_LEGACY*` tidak aktif). | Kandidat prioritas: mencegah race power-on/off MD dengan suspend/resume sistem. Uji mode pesawat dan suspend berulang. |
| `eccci/hif/ccci_dpmaif_drv_com.c` | `ccci_drv_ul_add_wcnt()` memakai timeout 1.600.000 iterasi busy-poll untuk `drb_add`; donor mengganti kedua loop menjadi batas 5 ms dengan `local_clock()`. | Kandidat prioritas: membatasi latensi polling saat hardware tidak siap. Uji data 5G+/error path. |
| `eccci/hif/ccci_dpmaif_com.c` | Timer `dpmaif_traffic_monitor_func` (interval 10 detik) menjalankan dump di softirq; donor memindahkan dump ke `traffic_work_struct` workqueue. Donor juga menambah guard transisi `dpmaif_set_clk()` dengan `atomic_cmpxchg(&dpmaif_clock_on, ...)`. | Kandidat: hindari pekerjaan panjang di timer context dan enable/disable clock ganda. |
| `eccci/fsm/modem_sys1.c` | `irq_set_irqchip_state(md->md_wdt_irq_id, IRQCHIP_STATE_PENDING, false)` ditambahkan sebelum `request_irq` MD_WDT. | Kandidat kecil: membersihkan IRQ watchdog pending basi saat probe. |
| `eccci/fsm/ccci_fsm_ee.c` | `fsm_ee_cmd_deinit()` masih memanggil `BUG_ON(1)` saat `md_dapc_ke_occurred` dan `en_flight_timeout` (jalur `CONFIG_DEVICE_MODULES_MTK_DEVAPC=m`); donor menghapus `BUG_ON` dan mempertahankan log. | Kandidat: hilangkan panic kernel di jalur EE/DAPC; memang sesuai aturan kualitas OOT (tanpa `BUG_ON` baru). |
| `eccci/port/port_rpc.c` | Saat `ccci_rpc_remap_queue()` memetakan ulang TX ke `LHIF_HWQ_AP_UL_Q0`, donor menulis `channel->ioctl_or_rpc = 0`; lokal membiarkan flag IMS (`1`) tertinggal sehingga `ccmni_select_queue()` tetap memakai `hwqno` lama. | Kandidat: reset state queue normal saat remap balik ke Q0. Uji IMS/data. |
| `eccci/hif/ccci_dpmaif_drv_v3.c`, `ccci_dpmaif_com.c` | Donor menambahkan `isr_errlog_fifo`, `rxq_isr_thread`, `request_threaded_irq`, dan memindahkan `ccci_irq_rx_lenerr_handler()` ke threaded IRQ; mask poll LRO mengembalikan `bool`. Aktif untuk DPMAIF v3. | Kandidat menengah: perlu uji data + injeksi error/interrupt sebelum diterima. |
| `mddp/ctrl/mddp_dev.c` | Ring buffer `mddp_enqueue_dstate/md_log`: donor menambah cek `log->str == NULL`, menghitung `rb_len = strlen(log->str)+1`, dan mengunci seluruh update ukuran/trim list. | Kandidat: perbaiki UAF/overflow panjang log diagnostik dan race ring buffer. |
| `mddp/filter/mddp_filter_v4.c` | Donor menambahkan early return `NF_ACCEPT` saat `mddp_connection_base_activated_s` di `mddp_nfhook_postrouting_v4` (sejalan dengan pemeriksaan di filter v6). | Kandidat menengah: perlu verifikasi mode MDDP stock (connection-base default true) lewat uji hotspot/offload sebelum diterapkan. |

### Kandidat conninfra, connfem, connscp, dan btif

| Berkas | Temuan terverifikasi | Tindak lanjut |
|---|---|---|
| `conninfra/.../platform/emi_mng.c` | `emi_mng_get_gps_emi()` hanya mencari `/gps@18c00000` dan membaca `emi-addr` sebagai u64; DT stock X6871 menaruh node di `/soc/gps@18c00000` dengan `emi-addr = <0x00>` (32-bit) dan `emi-size = <0x100000>`. Lokal gagal menemukan node/properti sehingga alamat EMI GPS tidak terisi. Donor menambah fallback `/soc/gps@18c00000` dan fallback baca u32. | **Kandidat prioritas**, bukti DT langsung; uji GPS start/stop dan log EMI GPS. |
| `conninfra/.../core/conninfra_core.c` | `opfunc_power_on_internal()` memeriksa `drv_status` di luar `core_lock`; donor memindahkan pengecekan abnormal di bawah lock dan unlock sebelum return error. | Kandidat prioritas: perbaiki race status driver saat power on bersamaan. |
| `conninfra/.../platform/consys_hw.c` | `consys_hw_detect_adie_chipid()` mengindeks `g_adie_chipid[drv_type]` tanpa batas; donor menambah `drv_type >= CONNDRV_TYPE_MAX` check. | Kandidat kecil/hardening. |
| `conninfra/base/osal.c` | `osal_wait_for_event_bit_set/clr()` memakai `test_bit(..., pState)` tanpa cek `pState`; donor menambah `pState` pada guard. | Kandidat kecil/hardening. |
| `conninfra/.../debug_utility/coredump/connsys_coredump.c`, `adaptor/coredump/conndump_netlink.c/.h` | `connsys_coredump_deinit()` membebaskan `ctx` tanpa memberi tahu netlink context; donor menambah `conndump_netlink_unregister()` serta atomic status + lock/mutex pada init/send netlink coredump. | Kandidat menengah: cegah dangling `coredump_ctx` dan race init/send netlink; perlu uji capture coredump. |
| `conninfra/.../platform/mt6895/mt6895_consys_reg.c`, `mt6895_pos.c` | Format string `pr_info("%s level[%d] unexpected value.")` kehilangan argumen; `%zx` dipakai untuk `unsigned long long size`; `%08x` dipakai untuk alamat `unsigned long` di `mt6895_pos.c`. Donor memperbaiki argumen/format (`%llx`, `%08lx`). | Kandidat diagnostik kecil; tidak mengubah alur. |
| `conn_scp/conap_scp/conap_scp_core.c` | `_send_msg()` melakukan `continue` tanpa batas saat `conap_scp_ipi_send_data()` gagal (`sent_len` tidak maju => loop tak berujung); donor menambah `retry=60` dan return `CONN_TIMEOUT`. Handler `conn_state_event_handler()` hanya mengirim `conn_wifi_off`/menghapus bit bila bit WiFi aktif. | **Kandidat prioritas** untuk `connscp.ko`; uji SCP init/restart dan event WiFi/BT on/off. |
| `conn_scp/conap_scp/msg_thread.c` | Donor menambah cek `ctx`/`op` NULL dan menyimpan `curr_timeoutValue` sebelum wake untuk kondisi cleanup setelah wait. | Kandidat kecil: hardening race timeout. |
| `btif/common/btif_dma_plat.c` | `hal_btif_dma_hw_init()` lokal hanya hard reset RX/TX DMA bila warm reset gagal (`count >= 10`); donor selalu melakukan hard reset setelah warm reset dan menghitung `flush_irq_counter` di luar cabang valid-size. | Kandidat kecil/behavioral; verifikasi dengan uji BT audio/transfer sebelum diterima. |

### Kandidat Bluetooth, GPS, dan FM

| Berkas | Temuan terverifikasi | Tindak lanjut |
|---|---|---|
| `bt/mt66xx/btif/btmtk_mt66xx.c` | Parser `btmtk_intcmd_wmt_tssi_cfg()` menulis `cmd[len++]` dua kali di dalam loop yang hanya menjaga `len < MAX_CMD_LEN` di kondisi loop; bisa menulis satu byte melewati `cmd[MAX_CMD_LEN]`. Donor menambah cek `len + 2 > MAX_CMD_LEN` dan clamp akhir. Kode ini ada di `bt_drv_6895.ko` (dipanggil saat power-on bila `adie_id == 0x6631`). | Kandidat overflow buffer; uji BT on/off dengan konfigurasi TSSI. |
| `bt/mt66xx/btmtk_main.c` | Error path `rom_patch_len <= PATCH_INFO_SIZE` pada `btmtk_load_rom_patch_766x()` langsung `return -EINVAL` tanpa membebaskan `rom_patch`; donor memakai `goto err1`. | Dilewati untuk X6871: fungsi hanya dipilih untuk chip `is_mt7663()`, bukan jalur 6895 (dicatat sebagai bug latent non-X6871). |
| `fmradio/plat/conn_infra.c` | Pada `family_id == 0x6983` (nilai `family-id` DT stock X6871), kegagalan polling `conninfra_ready` di `drv_set_own()` langsung `return false` tanpa `FM_UNLOCK(fm_wcn_ops.own_lock)`; donor menambah unlock. Donor juga menambah guard `ei->is_power_on` agar `drv_set_own()` tidak menulis CR sebelum conninfra on (varian SMC juga dijaga). | **Kandidat prioritas** untuk `fmradio_drv_connac2x.ko`; uji FM power on/off + kegagalan ready. |
| `fmradio/core/fm_module.c`, `fm_main.c` | Banyak struct lokal ioctl tidak diinisialisasi sebelum dipakai/di-copy balik ke userspace; donor memberi `= {0}`. Beberapa ioctl (`fm_monostereo_get/set`, `fm_pamd_get`, `fm_caparray_get`, hitungan RDS) ditambah guard status `FM_PWR_RX_ON`. | Kandidat hardening; adaptasikan per-ioctl tanpa menyalin `FM_IOCTL_SET_ATJ` atau perubahan volume/RDS. |
| `gps/data_link/linux/gps_dl_procfs.c` | `gps_dl_procfs_write()` mengindeks `g_gps_dl_proc_test_func_list[x]` setelah cek `ARRAY_SIZE > x`; `x` negatif pembacaan dari userspace menyebabkan out-of-bounds. Donor menambah `x >= 0`. | Kandidat keamanan kecil; butuh mode debug `gpsdl_dbg` aktif. |
| `gps/data_link/linux/gps_dl_info_node.c` | Saat `GPS_DL_GET_INFO_FROM_NODE=1` (aktif di v050), buffer `g_gps_dl_get_info` ditulis dari setter ECID/ADIE dan dibaca lewat proc tanpa lock; donor menambah sleepable lock (init/read/write/remove) dan memformat ulang di bawah lock, plus info versi FW. | Kandidat race data info node; uji baca/tulis node `driver/gpsdl_chip_info`. |
| `gps/data_link/hw/gps_dl_hw_power_ctrl.c` | Jalur dump/power GPS (berkas no-ATF v050 yang aktif) memanggil `gps_dl_hw_gps_dump_top_rf_temp_cr()`; donor menonaktifkan panggilan itu dengan alasan sinkronisasi conninfra SE agar tidak membuat WiFi gagal mengambil semaphore. | Kandidat prioritas lintas subsistem; uji GPS + WiFi bersamaan dan EE dump. |
| `gps/data_link/hw/gps_dl_hw_gps.c` | `dma_status` lokal tidak di-zero sebelum loop `gps_dl_hw_save_dma_status_struct()`; donor menambah `memset(&dma_status, 0, sizeof(dma_status))`. | Kandidat kecil; memastikan field yang tidak diisi tetap deterministik. |
| `gps/gps_scp/gps2scp.c` | `gps2scp_open()` menganggap `-EEXIST` dari `conap_scp_register_drv(DRV_TYPE_GPS, ...)` sebagai kegagalan `-EAGAIN`; donor mengembalikan sukses bila driver sudah terdaftar. Aktif di `gps_scp.ko`. | Kandidat: perbaiki reopen setelah SCP restart. |

### Kandidat WLAN Gen4m (terbatas)

| Berkas | Temuan terverifikasi | Tindak lanjut |
|---|---|---|
| `wlan/core/gen4m/nic/nic_rxd_v2.c` | Pemeriksaan `HAL_MAC_CONNAC2X_RX_STATUS_IS_NAMP` dilakukan sebelum `IS_FRAG`; donor menempatkan `IS_FRAG` lebih dulu agar fragmen masuk `nicRxDeFragMPDU` (komentar: precedence FRAGMENT harus di atas NAMP). Juga menyalin `u4Timestamp` dari Group2. | Kandidat kecil jalur RX 6895; uji transfer/AMPDU/fragmen. |
| `wlan/core/gen4m/chips/soc7_0/soc7_0.c` | `wake_up_conninfra_off()` lokal langsung gagal pada error pertama; donor mencoba hingga 10 kali dan memeriksa pembacaan balik CR wakeup. Polling ROM-done donor menerima nilai `CONNSYS_ROM_DONE_CHECK` dari dua register status. | Kandidat kecil jalur `SOC7_0`; uji WiFi firmware download/power-on berulang. |
| `wlan/core/gen4m/os/linux/gl_coredump.c` | Saat membaca blok `rsvMemWiFiMisc` ke buffer EMI2, lokal tidak memeriksa apakah `pos + size` melewati `coredump2_size`; donor menambah cek batas `end` sebelum `kalMemCopyFromIo`. | Kandidat keamanan buffer coredump AXI; adaptasi ke API `getWifiMiscRsvEmi(chip_info, idx)` lokal. |

### Di-skip atau dipertahankan lokal

| Subsistem | Bagian yang dilewati | Alasan |
|---|---|---|
| Modem | `CONFIG_MTK_SRIL_SUPPORT`/CIQ/rmnet, `CONFIG_KTF_TEST_ECCI`/sysfs test, `MTK_TC10_FEATURE_*`, `md_cd_dpsw_setting_mt6995`, PMIC voter/RF LP khusus 6993/6995, `ccci_keep_wakelock` 6995, `HRT_DBG_SHARE_MEMORY`, UDP LRO/HW UDP GRO, perubahan `mddp` RX reorder/multi-host SMEM, `ccci_util` dump-buffer DT, `mdee_dumper_v6` (hanya untuk `md_gen >= 6299`; X6871 `6298` memakai v5) | Khusus Samsung/SoC baru/fitur debug, butuh firmware atau DT kapabilitas baru (`dpmaif-cap=0x4a` tidak punya bit LRO/2RXQ/HW UDP GRO), atau mati pada konfigurasi X6871 (`ENABLE_WQ_GRO` tidak didefinisikan; `CONFIG_MTK_CCCI_DUMP` off) |
| Conninfra/ConnFEM | Rename `tcxo_support` -> `tcxo-support`, tipe return remap EMI `unsigned int` -> `int` pada `emi_mng.h`/`mt6895_pos*` (lokal sudah konsisten), entri platform 6993/6995/6835, API ConnFEM v3 (`CONNFEM_API_VERSION 3`, `CONNFEM_TYPE_SKU_LEGACY`, `connfem_subsys_cfg`, truth-table usage set, UNII/TRX/TX/RX mode) | Rename DT akan memutus properti stock `tcxo_support = "false"`; tipe lokal cocok dengan typedef dan tidak ada mismatch KCFI (semua implementasi lokal `unsigned int`); API/uapi ConnFEM v3 mengubah kontrak userspace X6871; `strncpy` donor kalah dari `memcpy_and_pad`/`strscpy_pad` lokal |
| ConnSCP/ConnADP/BTIF | `conn_tasar`, binding TASAR, `conn_update_drv_status`, perubahan `power_throttling` (dukungan ADIE donor hanya beda di luar 6631/6635/6637; log `print_flag`), `conn_md` hanya prototipe | Fitur Samsung/baru atau tidak ada bukti dampak pada ADIE/power path X6871 |
| BT/GPS/FM | `bt/linux_v2` (tidak dikompilasi ke `bt_drv_6895.ko`), `USE_CONN2AP_IRQ` refactor dan guard `BT_SSPM_TIMER` (6895: `BT_SSPM_TIMER=0x1c011008`, `USE_CONN2AP_IRQ=1`, perilaku sama), `btmtk_get_fw_version` FPGA guard (tidak dikompilasi untuk 6895 karena `SUPPORT_BIN2IMG=0`), parameter/platform 6953/6995, `gps_mcudl`/v060/v062/v061, `gps_dl_hw_util` tabel dump v06x, `FM_VOL_MAX 15->31` + `FM_VOL` config + tabel volume 32 level, `FM_IOCTL_SET_ATJ`, `fm_rds_parser` RTP/`RDS_EVENT_RTP_TAG`, family FM `0x6953`, `SPI_CRTL` typo di `fm_wmt_spi_clock_switch` | Bukan jalur aktif X6871 (`gps_mcudl` tidak dibangun; `GPS_DL_HAS_MCUDL=0`; `bt/linux_v2` tidak dipakai; FM family stock `0x6983` memakai jalur `CFG_FM_CONNAC2`), atau mengubah UAPI/volume/RDS/event userspace yang harus diuji dengan HAL stock |
| WLAN | Sinkronisasi donor wholesale, flag/fitur `SOC8_0`, MT6657/MT7999, `gen4m_ext`, perubahan NVRAM/firmware/HAL, perubahan API/struct dan fitur besar (MLO/RTWT/TWT/NAN/WonderTap/USB zero-copy/P2P2/new HIF) | 141/180 berkas sumber aktif berbeda/absen dan donor membawa generasi driver/fitur lebih baru; mempertahankan lokal menjaga NVRAM, firmware, dan HAL X6871 |

### Rencana uji (belum dijalankan)

1. **Modem:** panggilan dan data 5G+ dual SIM, mode pesawat, suspend/resume
   berulang, throughput/error path DPMAIF, trigger EE/DAPC, remap RPC IMS ke
   queue normal, dan cek log `Waiting to PM enter resume`.
2. **Conninfra/ConnSCP:** WiFi/BT/GPS/FM on/off berurutan, suspend/resume
   conninfra, capture coredump/netlink, log GPS EMI `emi_addr`/`emi_size`,
   inisialisasi/restart SCP, dan event WiFi/BT off berulang.
3. **BT/GPS/FM:** pairing dan streaming audio BT, TTFF/lock GPS sendirian dan
   bersamaan WiFi (memastikan dump top RF temperature tidak mengganggu
   semaphore), baca/tulis node `gpsdl_chip_info` bersamaan, `gpsdl_dbg` dengan
   perintah negatif, FM tune/RDS/volume dengan HAL stock, dan `gps_scp` reopen.
4. **WLAN:** asosiasi, transfer dua arah, hotspot/P2P, WoWLAN,
   suspend/resume, download/power-on `SOC7_0`, dan baca coredump AXI; NVRAM,
   firmware, dan HAL X6871 tidak diubah.
5. **Sebelum uji perangkat:** setiap kandidat yang diterapkan harus menjadi
   commit atomik terpisah mengikuti [alur modul](../../experiment/7.3/MODULES.md),
   lolos build full `7.3.2`, `check-private-structs.py`, audit KCFI, dan
   **8/8 ABI lokal** dengan kriteria aktif. Belum satu pun langkah ini
   dijalankan untuk D3.

## D4 Fabric multimedia, co-processor, dan APUSYS

1. **CMDQ/GCE, IOMMU, SMI, MMQOS, dan DMA-BUF Heaps (`mtk-cmdq-drv-ext.ko`,
   `cmdq-sec-drv.ko`, `mtk_iommu.ko`, `iommu_secure.ko`, `mtk-smi.ko`,
   `mmqos-common.ko`, `system_heap.ko`, `mtk_sec_heap.ko`, `mtk-mminfra-*.ko`,
   `mtk-mm-monitor-controller.ko`):** tinjau perbaikan konkurensi, timeout
   interruptible di `cmdq-sec-helper.c`, validasi return `mmqos-vcp.c`, dan
   penanganan error/fault IOMMU/SMI. Lewati jalur pKVM/SMMUv3/`CONFIG_HYPER_SOS`.
2. **SCP, VCP, dan SoC (`scp.ko`, `vcp.ko`, `mtk-mmdvfs-v3.ko`, `mtk-mbox.ko`,
   `mtk-scpsys.ko`, `mtk-dvfsrc-helper.ko`, `mtk_slbc.ko`):** pastikan
   kompatibilitas penuh dengan firmware `scp.img`/VCP stock SP20 serta
   konsumen aktif (SensorHub, Touch, OIS, Elliptic, VDEC/VENC, MML).
3. **APUSYS (`apusys.ko`, `apu_top.ko`):** tinjau perbaikan penguncian
   `gtable_lock` di `apummu_mgt.c` serta penanganan error `dma_fence_signal`
   dan penghapusan leak alamat pointer kernel di trace `mdw_cmd.c`.

## D5 Daya, thermal, GPU GED/GPUEB, FPSGO/SBE, dan CPUFreq

- **Thermal dan Power Throttling (`thermal_interface.ko`, `soc_temp_lvts.ko`,
  `pmic_temp.ko`, `mtk_*_throttling.ko`, `mtk_peak_power_budget.ko`,
  `mtk_pbm.ko`):** evaluasi perbaikan di luar fix D1a dengan menjaga batas
  daya stock dan properti Transsion (`rfg-mtk-tran-conf-diff`).
- **GPU GED dan GPUEB (`ged.ko`, `mtk_gpu_hal.ko`, `mtk_gpu_qos.ko`,
  `mtk_gpueb.ko`):** tinjau perbaikan DVFS/event/hal di `ged` serta pemanggil
  `gpueb_timesync_update` pada platform aktif (pisahkan perubahan penguncian
  dari perubahan tipe hasil init). Uji beban GPU dan suspend/resume berulang.
- **FPSGO, SBE, dan Game (`mtk_fpsgo_v8.ko`, `mtk_sbe.ko`, `mtk_game.ko`,
  `mtk_perf_ioctl.ko`):** bandingkan distribusi waktu frame dan wakeup pada
  beban sama. Periksa urutan kerja lintas CPU sebelum mengganti single-thread
  workqueue (`max_active = 1` saja tidak menjamin serialisasi global).
- **CPUFreq dan DVFS (`cpudvfs.ko`, `mediatek-cpufreq-hw.ko`):** verifikasi
  satuan frekuensi, tabel OPP, dependensi firmware, dan pertahankan binding DT
  stock serta `WQ_PERCPU` pada `pf_ctrl.c`.
- **ADSP (`adsp.ko`, `adsp-v2.ko`, `mtk-vow.ko`) — Dilewati di X6871:**
  ketiga node ADSP berstatus `disabled` di DTB stock X6871
  ([`DEVICES.md`](../hardware/DEVICES.md#perangkat-penting)), sehingga tidak
  perlu di-port untuk X6871.

## D6 Scheduler, Task Turbo, dan VIP

Dari 47 nama registrasi hook langsung pada direktori scheduler donor, 45
ditemukan di ekspor tracepoint 7.3 awal. Periksa prototipe, konteks lock,
urutan pemanggilan, dan konfigurasi sebelum mengadopsi kebijakan baru.

| Hook yang berbeda | Keputusan awal |
|---|---|
| `android_rvh_update_deadline` | Donor memakai `mtk_scenario_policy/src/camera_policy.c`. Tinjau bila pemicu kebijakan kamera tersedia dan ada bukti masalah latensi. Ukur dampak terhadap EEVDF dan preemption. |
| `android_vh_dump_throttled_rt_tasks` | Lewati selama `CONFIG_RT_GROUP_SCHED` nonaktif. |

Evaluasi `sched_hook_ctrl`, `sched_knob_ctrl`, HAL, dan `gear_hint` beserta
konsumen masing-masing. Pertahankan hook Rust Binder, urutan registrasi,
dan cleanup Task Turbo serta VIP lokal. Jalankan uji M7 untuk CPU pause,
NOHZ, migrasi, PELT 1/2/4, VIP, transaksi Binder, dan freeze/thaw.
Jika perlu mengubah GKI, periksa AOSP Gerrit dan ikuti
[aturan seri patch](BUILD.md#seri-patch-dan-pembaruan-pin).

## D7 Display, MDP/MML, video, dan kamera

Pisahkan perubahan framebuffer dan fence DRM (`mediatek_drm_v1.ko`) dari
perubahan MML (`mtk-mml.ko`), **MDP legacy (`mdp_drv_mt6895.ko`, aktif di
`modules.load`; pertahankan fix off-by-one `63388444bc46`)**, codec
(`mtk-vcodec-*.ko`, `mtk_jpeg.ko`), dan framework kamera (`mtk-cam-isp.ko`,
`imgsensor.ko`, `mtk_imgsys_*.ko`, `camera_eeprom_v4l2.ko`). Pertahankan
jalur DDP, panel RM69220, Iris5, sensor, EEPROM, dan kalibrasi X6871. Uji
perubahan refresh rate, layar mati/nyala, pemutaran dan perekaman video,
pergantian kamera, fokus, dan OIS. Verifikasi kompatibilitas ioctl dengan
HAL stock sebelum menerima perubahan.

## D8 Evaluasi Mali A17

**Keputusan setelah tinjauan ulang — pertahankan `a16w` di X6871.**
Ada dua penghalang independen untuk mengganti driver secara langsung.
Target build `a17` tidak mencakup MT6895. Sekalipun platform sudah diport,
loader CSF `a17` akan menolak firmware SP20 sebelum negosiasi UK dengan
userspace. Perubahan minor UK sendiri belum membuktikan kegagalan aplikasi.

| Acuan yang diperiksa | Bukti |
|---|---|
| Stock X6871 `X6871-16.3.0.155SP20(OP008PF001AZ)`, `4a74bdd85d3f` | `mali_kbase_mt6895_a16w.ko` (`f5725a9a…`) melaporkan `r54p1-11eac0`, UK 1.38. `libGLES_mali.so` (`c91148dc…`) memuat string rilis yang sama. `vulkan.mali.so` bergantung pada pustaka ini. Hash di sini memakai SHA-256. |
| Build 7.3.2 D2, `common` `3859d07ba248`, device `e18bd02fd975`, vendor `373c51c28a58` | Ketiga modul Mali di staging sesuai `modules.json`. `mali_kbase_mt6895_a16w.ko` dimuat lewat `single_boot_post_vendor.load` dan melaporkan DDK serta UK yang sama dengan stock. |
| Samsung MT6835 `aef3e66c196f`, direktori `mali_avalon/a17` | `r56p0-14bet0`, UK 1.39. Perbandingan berdasarkan path relatif tanpa deteksi rename mencatat 209 berkas berubah, 38 hanya di `a16w`, dan 27 hanya di `a17`. |

### Firmware dan waktu kegagalan

DTB dasar stock `/mali@13000000` memuat `mediatek,mali`, `arm,mali-valhall`,
`ged-supply` dan `operating-points-v2`, tanpa properti `firmware-name`.
Berkas default `vendor/firmware/mali_csffw.bin` (`fb3201df…`, Git SHA
`d39012e5…`) memiliki magic `0xC3F13A6E` dan byte 4–5 `03 00` (minor, mayor).
Di `csf/mali_kbase_csf_firmware.c`, `kbase_csf_firmware_load_init()`
membandingkan kedua angka secara persis. Header ini lolos syarat versi
`a16w` (0.3) dan menghasilkan `-EINVAL` pada `a17` (0.4).

Kedua driver menunda pemuatan firmware. Di `mali_kbase_core_linux.c`,
`kbase_open()` memanggil `kbase_device_firmware_init_once()` sebelum membuat
konteks file. Penulisan kebijakan daya juga bisa memicu inisialisasi lebih
dulu. Jadi probe platform yang berhasil belum membuktikan GPU dapat dipakai.
Donor tidak menyertakan `mali_csffw.bin` pengganti. Mengubah byte versi
atau melonggarkan pemeriksaan tidak membuktikan kompatibilitas protokol.

### Platform dan workqueue

- `BUILD.bazel` untuk `a17` hanya mendaftarkan `mt6953`, `mt6991`, `mt6993`
  dan `mt6995`. Direktori ini tidak memiliki `platform/mt6895`,
  `mt6895.fragment`, `mtk_platform_devfreq_governor.c` atau
  `mtk_platform_devfreq_thermal.c`. Ketiga objek platform, governor dan
  thermal terkompilasi pada D2. Modul akhir memuat `mtk_devfreq_governor_init`
  dan `mtk_devfreq_thermal_get_real_power`.
- Varian terpisah `a17_jm` memang menyertakan kedua berkas devfreq dan
  sumber loader CSF 0.3. Targetnya hanya `mt6835` dengan `MALI_USE_CSF=0`.
  X6871 memakai `CONFIG_MALI_CSF_SUPPORT=y` dan `CONFIG_MALI_REAL_HW=y`.
  Kode yang tidak aktif di JM tidak memvalidasi jalur CSF X6871.
- Pada pin 7.3, `kernel/workqueue.c` masih mengekspor `system_wq` dengan
  peringatan deprekasi. Alokasi tanpa `WQ_PERCPU` atau `WQ_UNBOUND` memicu
  `WARN_ONCE` dan memilih `WQ_PERCPU`. Untuk port mendatang, tinjau jalur
  PM, CSF, reload firmware, KCPU dan reset terhadap perbaikan lokal
  `e8d1217da5ec` dan `373c51c28a58`. Ini risiko runtime, bukan bukti
  kegagalan link.

### UAPI arm64 dan pengguna stock

Probe Clang r596125 (`--target=aarch64-linux-gnu`) membandingkan nilai
`KBASE_IOCTL_*` dari `mali_kbase_ioctl.h` termasuk header CSF, serta layout
record melalui `-fdump-record-layouts-complete`. Profil dasar mengikuti
opsi X6871 dengan tes unit, SLC dinamis V2, pemaksaan halaman besar dan
optimisasi IRQ nonaktif.

| Pemeriksaan | Hasil |
|---|---|
| Nomor ioctl dan layout | 57 perintah di `a16w`, 53 di `a17`. Seluruh 53 nilai bersama dan 50 layout bernama `kbase_ioctl_*` yang sama tetap identik. |
| Handler | `DISJOINT_QUERY` dan `SET_LIMITED_CORE_COUNT` hilang dari dispatch `a17`. Makro `HWCNT_READER_SETUP` dan `HWCNT_SET` juga hilang dari header, tetapi keduanya sudah tidak ditangani di dispatch CSF `a16w`. |
| Pustaka stock | Dari pemanggilan langsung `ioctl@plt` di `libGLES_mali.so` arm64, 42 kode KBASE unik dapat dicocokkan ke kedua header. Tidak terlihat dua perintah yang kehilangan handler. Cakupan ini tidak mencakup semua pemanggilan tidak langsung atau klien lain. |
| Opsi konfigurasi donor | `CONFIG_MALI_MTK_SLC_DYNAMIC_POLICY_V2=y` mengubah `MEM_IMPORT` dari `0xc0188016` ke `0xc0288016` serta `MEM_ALLOC_EX` dari `0xc040803b` ke `0xc048803b`. Keduanya dipakai pustaka stock dengan kode lama. `CONFIG_MALI_MTK_ACCELERATION_STRUCTURE_FORCE_LARGE_PAGE=y` sendiri juga mengubah `MEM_ALLOC_EX`. |
| Tipe dan properti | `base_fence` dan `kbase_fence` sama-sama 8 byte dengan offset 0 dan 4. `mali_base_gpu_thread_props` bertambah dari 24 ke 32 byte. `GET_GPUPROPS` mengirim pasangan kunci/nilai dengan properti baru `NUM_ACTIVE_GRANULARITY`, sehingga kompatibilitas parser perlu diuji. |

Handshake dapat memilih UK 1.38 melalui `min_t()` jika mayor cocok.
**Batas bukti** — pengujian hanya mencakup artefak D2, analisis statis dan
kompilasi header. Driver `a17` belum dibangun atau diuji pada perangkat.
Buka kembali D8 bila ada pasangan driver CSF dan firmware resmi yang sesuai
untuk X6871, port MT6895 lengkap, serta bukti kompatibilitas userspace stock.
Uji grafis GLES/Vulkan, GED/DVFS, suhu dan suspend/resume pada build terpisah
sesuai syarat [verifikasi 7.3](BUILD.md#verifikasi-lokal-m54).

## Kriteria selesai dan keputusan backport

1. **Sebelum port**, catat pin, pemanggil aktif, kondisi pemicu, hasil
   pembanding, dan cara mengulang uji. Gunakan varian Single Boot dan
   firmware yang sama. Pisahkan satu perubahan perilaku per commit.
2. **Untuk setiap checkpoint yang mengubah kode**, ikuti
   [alur modul](../../experiment/7.3/MODULES.md), perbarui pin dan tree,
   lalu periksa build full, modpost, dependensi, CRC, layout, KCFI, serta
   paket boot dan recovery. Wajib lulus
   [ABI lokal 8/8](BUILD.md#verifikasi-lokal-m54) sebelum uji perangkat.
   Jangan mengubah allowlist `x6871.raw` untuk meloloskan kandidat; perubahan
   allowlist harus ditinjau dan di-commit tersendiri.
3. **Setelah uji**, catat bukti dan alasan keputusan di
   [`TRACKER.md`](TRACKER.md) serta hasil perangkat di [`STATUS.md`](STATUS.md).
   Terima hanya perubahan yang manfaatnya terbukti tanpa regresi. Batalkan
   perubahan yang gagal. Kandidat yang menunggu bukti tetap terbuka sampai
   ada keputusan eksplisit untuk menerima atau melewatinya.
4. **Sesudah semua D1–D8 ditutup**, ulangi
   [build independen bersih](BUILD.md#build-independen-m56) untuk seri
   akhir dan verifikasi regresi gabungan. Ikuti [`PLAN.md`](PLAN.md) untuk
   syarat stabilisasi dan rilis publik.
5. **Baru setelah itu**, pertimbangkan backport ke 6.18-lts. Pilih per
   commit berdasarkan kebutuhan nyata pada cabang stabil, dependensi, dan
   risiko. Jika disetujui, adaptasikan terhadap API 6.18 dan jalankan
   build, audit ABI, dan uji perangkat 6.18 secara terpisah.
