<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana pembaruan MTK common X6871 di Linux 7.3

Keputusan 15 Desember 2026 (diperbarui setelah analisa D8) · **D1 + D2 selesai di modul (31 commit, 8/8 ABI lokal PASS, D2 belum uji boot perangkat) · D8 ditutup: pertahankan `a16w` · D3–D7 terbuka**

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
**Langkah berikutnya** adalah meninjau
**[D3](#d3-modem-5g-dan-konektivitas)** (Modem 5G+, Conninfra/ConnFEM, BT,
GPS, dan WLAN Gen4m). Pisahkan pengujian per subsistem agar dampak setiap
perubahan bisa ditelusuri.

## Peta kerja (D1–D8)

D1–D8 mengelompokkan seluruh subsistem aktif X6871 untuk mendukung
[M7–M8](PLAN.md). Setiap tahap dapat selesai dengan keputusan mempertahankan
implementasi lokal.

| Tahap | Fokus (Prioritas Modul Aktif X6871) | Bukti yang menentukan keputusan |
|---|---|---|
| [D1](#d1-perbaikan-bug-terverifikasi-dan-driver-umum) | **D1a + D1b selesai (`715adc54251f`, 22 commit, 8/8 lokal, boot 7.3.2 PASS)** | Bug memori/lock/race teratasi dan perilaku jalur X6871 terverifikasi tanpa regresi |
| [D2](#d2-storage-usbtype-c-dan-buspmic-inti) | **D2.1–D2.3 selesai di modul (`e18bd02fd975`, 9 commit, 8/8 lokal kriteria aktif, belum uji boot)** | I/O storage, pengisian PD, OTG/gadget, suspend/resume, dan bus sensor/touch stabil |
| [D3](#d3-modem-5g-dan-konektivitas) | Modem 5G+ (ECCCI/DPMAIF/MDDP), Conninfra/ConnFEM, BT, GPS, WLAN Gen4m | 5G+ dual SIM, data, transfer, hotspot/P2P, dan pemulihan pasca-suspend tetap berfungsi |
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

1. **Modem 5G+ (`ccci_md_all.ko`, `ccci_dpmaif.ko`, `ccci_util_lib.ko`,
   `mddp.ko`, `ccmni.ko`):** selain fix `port_proxy.c` dan `mddp` di D1a,
   tinjau sinkronisasi suspend `ccci_pm_event()`/`wait_pm_resume()` di
   `md_sys1_platform.c` serta perbaikan DPMAIF v3 (saring `CONFIG_MTK_SRIL_SUPPORT`
   dan SoC non-MT6895). Uji panggilan, data 5G+ dual SIM, mode pesawat, dan
   pemulihan pasca-suspend.
2. **Conninfra dan pendukung (`conninfra.ko`, `connfem.ko`, `connscp.ko`,
   `connadp.ko`, `btif_drv.ko`, `fmradio_drv_connac2x.ko`):** 5 dari 35 path
   donor bernama MT6895 di `conninfra` berbeda. Pisahkan perbaikan diagnostik
   `mt6895_consys_reg.c` dari perubahan tipe hasil remap EMI di `mt6895_pos*`.
   Periksa typedef `emi_mng.h`, seluruh implementasi yang ditautkan, dan KCFI
   bersama. Tinjau juga parser DT/konfigurasi RF `connfem.ko`.
3. **Bluetooth dan GPS (`bt_drv_6895.ko`, `gps_drv_dl_v050.ko`, `gps_pwr.ko`,
   `gps_scp.ko`):** uji terpisah, lalu uji bersamaan dengan Wi-Fi (pairing,
   streaming audio, waktu lock posisi, dan pemulihan pasca-suspend).
4. **WLAN Gen4m terakhir (`wlan_drv_gen4m_6895.ko`,
   `wmt_chrdev_wifi_connac2.ko`):** 141 berkas lokal terpetakan berbeda dari
   donor. Pertahankan NVRAM, firmware, dan HAL X6871. Bandingkan asosiasi,
   transfer dua arah, hotspot, P2P, dan WoWLAN.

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

**Keputusan (15 Desember 2026): D8 ditutup — pertahankan `a16w`.** Analisis
statis stock X6871 (`X6871-16.3.0.155SP20(OP008PF001AZ)`, commit
`4a74bdd85d3f`) dan donor Samsung MT6835 (`aef3e66c196f`) menunjukkan donor
`a17` bukan pengganti langsung untuk X6871.

| Aspek | Stock X6871 | Lokal `a16w` | Donor `a17` |
|---|---|---|---|
| Rilis DDK / UK API | `r54p1-11eac0 (UK version 1.38)` | `r54p1-11eac0`, `BASE_UK_VERSION_MINOR 38` | `r56p0-14bet0`, `BASE_UK_VERSION_MINOR 39` |
| Header firmware CSF | `0.3` (`bytes[4..5] = 03 00`, magic `0xC3F13A6E`, `git_sha d39012e5…`) | `FIRMWARE_HEADER_VERSION_MINOR 3` | `FIRMWARE_HEADER_VERSION_MINOR 4` |
| Platform | DTB `/mali@13000000`, `mediatek,mali` + `arm,mali-valhall`, `ged-supply`, `operating-points-v2` | `platform/mt6895` + `mt6895.fragment` | Tidak ada `platform/mt6895`/`mt6895.fragment`; daftar platform hanya `mt6953`, `mt6991`, `mt6993`, `mt6995` |
| Bukti berkas | `mali_kbase_mt6895_a16w.ko` SHA-256 `f5725a9a…`; `mali_csffw.bin` SHA-256 `fb3201df…`; `libGLES_mali.so` SHA-256 `c91148dc…` (`1.5 Valhall-"r54p1-11eac0"`) | Modul 7.3 hasil build: `version r54p1-11eac0 (UK version 1.38)` | 262 berkas berbeda dari `a16w`; tidak ada `mali_csffw.bin` header `0.4` di tree donor |

Temuan yang menutup evaluasi:

1. **Firmware CSF tidak kompatibel dengan stock.** Driver `a17` memeriksa
   `version_major == 0` dan `version_minor == 4` dengan perbandingan exact
   (`Firmware header version %d.%d not understood` → `-EINVAL`), sedangkan
   `vendor/firmware/mali_csffw.bin` stock X6871 berheader `0.3`; `a16w` lokal
   memang memeriksa versi `0.3`. Mengganti ke `a17` akan membuat probe GPU
   gagal memuat firmware stock. Donor tidak menyertakan blob firmware `0.4`
   pengganti.
2. **Platform `mt6895` tidak ikut di donor.** Donor `a17` tidak memiliki
   `platform/mt6895`, `config/fragment/mt6895.fragment`,
   `mtk_platform_devfreq_governor.c`, maupun `mtk_platform_devfreq_thermal.c`
   yang dipakai konfigurasi X6871; API `mtk_platform_common` juga berubah
   (fungsi baru/penghapusan). Penggantian memerlukan port platform dan
   verifikasi GED/DVFS/thermal, bukan sekadar menyalin direktori.
3. **UAPI/userspace stock belum terbukti kompatibel.** `BASE_UK_VERSION_MINOR`
   naik `38 → 39`; donor menghapus ioctl legacy (`SET_LIMITED_CORE_COUNT`,
   `DISJOINT_QUERY`, serta `HWCNT_READER_SETUP` pada changelog header), mengubah
   beberapa struct UAPI (`mali_base_gpu_thread_props`/`mali_gpu_props` menambah
   `num_active_granularity`, `base_fence` → `kbase_fence`), dan menambah field
   bergantung konfigurasi. Handshake `min_t()` memang dapat menegosiasikan
   minor 1.38, tetapi itu bukan bukti kompatibilitas biner dengan
   `libGLES_mali.so`/`vulkan.mali.so` stock.
4. **Port 7.3 belum siap.** Donor `a17` masih memakai `system_wq` di
   `mali_kbase_pm_driver.c`, `mali_kbase_csf.c`, dan
   `mali_kbase_csf_firmware.c`, serta `alloc_workqueue(..., 0, ...)` di CSF
   KCPU/reset; perbaikan lokal 7.3 `e8d1217da5ec` dan `373c51c28a58` belum ada
   di `a17` dan harus diport ulang.

Karena firmware CSF, platform, dan kompatibilitas userspace stock tidak
terpenuhi, `a16w` tetap dipakai (termasuk fix workqueue 7.3 `e8d1217da5ec` dan
`373c51c28a58`). D8 dapat dibuka kembali hanya jika tersedia firmware CSF
`0.4` resmi yang cocok untuk X6871, port platform `mt6895` lengkap, dan bukti
kompatibilitas ioctl/userspace stock pada build terpisah dengan uji grafis,
suspend/resume, serta pemantauan suhu.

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
