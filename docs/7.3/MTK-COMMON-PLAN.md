<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana pembaruan MTK common X6871 di Linux 7.3

Keputusan 15 Desember 2026 (diperbarui setelah promosi pin AOSP `3006a2e4ab01`) · **D1–D3.1 selesai di modul (38 commit, 8/8 ABI lokal PASS; boot D3 PASS boot-only, D3.1 ikut boot PASS saat promosi pin `3006a2e4ab01`) · D8 ditutup: pertahankan `a16w` · D4–D7 terbuka**

Semua perubahan dari donor Samsung MT6835 dikembangkan dan diuji **di 7.3
terlebih dahulu**. Selama D1–D8, cabang stabil 6.18-lts hanya menjadi
pembanding. Setelah seluruh tahap selesai, kita bisa mempertimbangkan
backport per perubahan. Tidak ada backport otomatis.

**Status terkini:** **[D1](#d1-perbaikan-bug-terverifikasi-dan-driver-umum)**
(22 commit, `cb1bc85`..`715adc54251f`, sudah teruji boot Android 17 pada `7.3.2`),
**[D2](#d2-storage-usbtype-c-dan-buspmic-inti)** (9 commit atomik,
`28368a3`..`e18bd02fd975`), dan **[D3](#d3-modem-5g-dan-konektivitas)** (3 commit
atomik, `9c41382`..`21be439` device, `08408dc` vendor) sudah diterapkan di
`alps-kernel_device_modules` (`x6871-android18-7.3`) dan lulus build penuh
`7.3.2` + **8/8 ABI lokal** (D1 dengan kriteria M5.3 saat audit; D2/D3
diverifikasi ulang dengan kriteria ABI build `full` aktif). Kandidat D3 sudah
**boot PASS (boot-only)**; D2 tercakup pada boot D3. **Tindak lanjut kernel
D3.1** (`d7e5713`, `4c3b74d`, `ddb3e94`, `edd0f40`) selesai, dibangun ulang
dalam build penuh pada pin `3006a2e4ab01`, dan lulus **8/8 ABI lokal**;
kandidat promosi `7.3.2 + D3.1 + 3006a2e4ab01` juga **boot PASS** menurut
konfirmasi pengguna (rincian log belum dilampirkan). Kriteria fungsional
D3/D2 ditunda/dilonggarkan sampai muncul bug jelas. Kriteria ABI lokal aktif
memakai ABI build `full` terbaru + allowlist `x6871.raw`
([`PLAN.md`](PLAN.md#abi-lokal-x6871)); checkpoint berikutnya wajib memakai
kriteria aktif.
**D8 ditutup:** evaluasi stock X6871 dan donor Samsung `a17` menunjukkan `a17`
tidak kompatibel dengan firmware CSF stock (header `0.3` vs `0.4`) dan tidak
membawa platform `mt6895`; `a16w` (`r54p1-11eac0`, UK API 1.38) dipertahankan
(lihat [D8](#d8-evaluasi-mali-a17)).
**[D4](#d4-fabric-multimedia-co-processor-dan-apusys)** masih terbuka.

## Peta kerja (D1–D8)

D1–D8 mengelompokkan seluruh subsistem aktif X6871 untuk mendukung
[M7–M8](PLAN.md). Setiap tahap dapat selesai dengan keputusan mempertahankan
implementasi lokal.

| Tahap | Fokus (Prioritas Modul Aktif X6871) | Bukti yang menentukan keputusan |
|---|---|---|
| [D1](#d1-perbaikan-bug-terverifikasi-dan-driver-umum) | **D1a + D1b selesai (`715adc54251f`, 22 commit, 8/8 lokal, boot 7.3.2 PASS)** | Bug memori/lock/race teratasi dan perilaku jalur X6871 terverifikasi tanpa regresi |
| [D2](#d2-storage-usbtype-c-dan-buspmic-inti) | **D2.1–D2.3 selesai di modul (`e18bd02fd975`, 9 commit, 8/8 lokal kriteria aktif; boot tercakup pada D3)** | I/O storage, pengisian PD, OTG/gadget, suspend/resume, dan bus sensor/touch stabil |
| [D3](#d3-modem-5g-dan-konektivitas) | **D3 prioritas 1–3 selesai di modul (`21be439`, `08408dc`, 3 commit, 8/8 lokal kriteria aktif, boot PASS boot-only); tindak lanjut kernel D3.1 selesai (4 commit) dan ikut boot PASS pada promosi pin `3006a2e4ab01`** · Modem 5G+ (ECCCI/DPMAIF/MDDP), Conninfra/ConnFEM, ConnSCP/ConnADP/BTIF, BT, GPS, FM, WLAN Gen4m | 5G+ dual SIM, data, transfer, hotspot/P2P, dan pemulihan pasca-suspend tetap berfungsi |
| [D4](#d4-fabric-multimedia-co-processor-dan-apusys) | CMDQ/GCE, IOMMU, SMI, MMQOS, DMA-BUF Heaps, SCP/VCP, APUSYS | Jalur multimedia/SVP, co-processor SCP/VCP, dan NPU berjalan tanpa fault atau leak |
| [D5](#d5-daya-thermal-gpu-gedgpueb-fpsgosbe-dan-cpufreq) | Thermal/Power Throttling, GPU GED/GPUEB, FPSGO/SBE/Game, CPUFreq | Manfaat terukur tanpa regresi latensi, daya, atau suhu *(ADSP nonaktif di X6871 dilewati)* |
| [D6](#d6-scheduler-task-turbo-dan-vip) | Scheduler, Task Turbo, VIP | Kebijakan punya pemakai nyata dan lolos uji scheduler serta Rust Binder |
| [D7](#d7-display-mdpmml-video-dan-kamera) | DRM, MML, MDP legacy, VCodec, Kamera | Fungsi panel RM69220, Iris5, kamera, OIS, dan codec terjaga |
| [D8](#d8-evaluasi-mali-a17) | **Ditutup — pertahankan `a16w` (`r54p1-11eac0`, UK 1.38)** | Stock X6871 cocok `a16w` + firmware CSF header `0.3`; donor `a17` (`r56p0-14bet0`, UK 1.39) menuntut firmware header `0.4` dan tidak membawa platform `mt6895` |

## Acuan perbandingan dan filter cakupan

| Komponen | Revisi |
|---|---|
| Donor privat Samsung A15x, MT6835, Linux 6.18.21 | `ramabondanp/samsung-mt6835-kernel-6.18` di `aef3e66c196f` |
| GKI 7.3 aktif (`common`, pin AOSP `7.3.2`) | `3006a2e4ab01` (sebelumnya `3859d07ba248`; acuan awal `7.3.1`: `f737500ce56a`) |
| Device dan vendor 7.3 (awal → pasca-D1 → pasca-D2 → pasca-D3 → pasca-D3.1) | `e93d6f1d083c` → `715adc54251f` → `e18bd02fd975` → `21be439108fb` dan `373c51c28a58` → `08408dc02803` → `4c3b74deb2f4` dan `edd0f40f9536` |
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
`90` pasangan KCFI (`0` mismatch), dan **8/8 ABI lokal PASS**; boot 7.3.2 PASS
(hash image lihat [`STATUS.md`](STATUS.md#image-rujukan)):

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
lokal PASS**; boot 7.3.2 PASS), sementara 3 berkas audio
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
M5.3 saat audit; boot tercakup pada D3 (boot-only) — hash image lihat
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

**Hasil penerapan 15 Desember 2026.** Tiga prioritas D3 diterapkan sebagai
tiga commit atomik: `9c41382` (ConnSCP retry bound), `21be439` (RPC/CCMNI IMS
flag), dan `08408dc` (FM `own_lock`, vendor). Ketiganya lulus build penuh
`7.3.2`, audit statis, dan **8/8 ABI lokal** dengan kriteria aktif; dump STG
identik dengan kandidat D2 sehingga tidak ada perubahan ABI. Kandidat D3 sudah
**boot PASS (boot-only)** pada 15 Desember 2026 (rincian di bawah); kandidat
lain di bawah tetap berstatus tinjau, tahan, atau lewati sesuai keputusan
masing-masing. **Tindak lanjut:** dua temuan FM dan dua `WARNING` boot
ditangani di D3.1 (lihat [Tindak lanjut kernel D3.1](#tindak-lanjut-kernel-d31)).

| Urutan | Perubahan yang diterapkan | Kriteria penerimaan di perangkat |
|---|---|---|
| 1. FM | Lepas `own_lock` saat `conninfra_ready` gagal pada keluarga `0x6983` (`08408dc`, vendor). | Setelah timeout, operasi FM berikutnya masih bisa mengambil lock dan menyalakan radio. |
| 2. ConnSCP | Batasi pengulangan kirim data IPI: 60 kegagalan lalu `CONN_TIMEOUT` (`9c41382`, device). | Pengirim menerima galat, worker kembali memproses pesan, dan WiFi/BT pulih setelah SCP siap. |
| 3. RPC/CCMNI | Setel `ioctl_or_rpc = 0` saat pemetaan TX kembali dari Q1 ke Q0; pengecualian ioctl `2` dipertahankan (`21be439`, device). | Pemilihan prioritas ACK/VIP kembali berfungsi dan pengaturan eksplisit lewat ioctl tetap berlaku. |

**Hasil build dan audit D3.** Commit `9c41382`..`21be439` (device) dan
`08408dc` (vendor) lulus build penuh `7.3.2` dari direktori terpisah
(`full-d3`), Single Boot standar + KernelSU (`single-d3`), `502` modul,
`3/3` private struct, `97` pasangan KCFI `0` mismatch, `72/72` unit test,
dan **8/8 ABI lokal** dengan kriteria aktif (`18.060` ekspor STG konsisten,
`3.961` cakupan lokal, `0` CRC mismatch, `0` non-KMI). Dump `candidate.stg`
identik dengan kandidat D2 (`2ed14af…`), sehingga tidak ada perubahan ABI.
**Uji boot D3 (15 Desember 2026):** log boot varian KernelSU menunjukkan
`sys.boot_completed=1` pada 32,98 dtk, `502/502` modul termuat, dan tidak ada
panic/Oops/BUG/hung task. Jalur normal terlihat pada FM probe family
`0x6983`/host `0x6895` (tanpa timeout), ConnSCP `conap_scp_init DONE` +
`conap ready` (tanpa `ipi_send fail`), serta `ccmni0`→queue3 dan
`ccmni1`/`ccmni2`→queue0 dengan trafik `ccmni1`. Timeout FM, kegagalan IPI, dan
transisi Q1→Q0 tidak terpicu; kriteria fungsional D3 ditunda/dilonggarkan
sampai muncul bug jelas. Hash image D3 di
[`STATUS.md`](STATUS.md#image-rujukan).

**Dasar pemeriksaan (analisis pasca-D2).** Bandingkan GKI `3859d07ba248`,
device `e18bd02fd975`, vendor `373c51c28a58` dengan donor MT6835
`aef3e66c196f` serta DTB dasar SP20 `4a74bdd85d3f`.
Untuk **17/17 modul** di bawah, Build ID ELF hasil M2 cocok dengan modul
di staging Single Boot dan SHA-256 staging cocok dengan
`M4-experimental/modules.json`. Daftar muat memuat sembilan modul di
`single_boot_batch.load` dan delapan di `single_boot_post_vendor.load`.
Ini membuktikan isi paket. Pemuatan di perangkat dan kondisi galat masih
perlu diuji.

Daftar objek `.mod`, dependensi `.cmd`, opsi kompilasi dan simbol ELF menjadi
acuan untuk menelusuri pemanggil. Hitungan selisih membandingkan isi blob
Git pada jalur relatif yang sama di kedua revisi. Angka tambahan menghitung
berkas yang hanya ada pada satu sisi. Hitungan direktori mencakup juga
platform yang tidak dibangun untuk X6871.

| Subsistem dan modul | Konfigurasi X6871 | Selisih terhadap donor |
|---|---|---|
| Modem (`ccci_md_all.ko`, `ccci_dpmaif.ko`, `ccci_util_lib.ko`, `mddp.ko`, `ccmni.ko`) | DTB `ap-plat-info=0x1aef` (6895), `md-generation=0x189a` (6298), tanpa `ccci-ctrl-mtcmos`. DPMAIF v3, `plat-info=6895`, `dpmaif-cap=0x4a` (TXBUSY_STOP/HWTXCSUM/USE_RESV_MEM), `net-spd-ver=5`. SRIL dan CCCI_DUMP nonaktif. | `eccci` 75 beda (+2 donor), `mddp` 11, `ccmni` 2, `ccci_util` 12 |
| Conninfra/ConnFEM (`conninfra.ko`, `connfem.ko`) | Connv2 MT6895, ADIE `0x6637`, `tcxo_support = "false"`. Pembacaan GPS EMI di conninfra dan driver GPS terpisah. | `conninfra` 91 beda (+370 donor), termasuk 5/34 di `mt6895`. `connfem` 12 beda (+2 donor) |
| ConnSCP/ConnADP/BTIF (`connscp.ko`, `connadp.ko`, `btif_drv.ko`) | DTB `mediatek,mt6895-conn_scp`, `ipi-mbox-size=0x40`. Modul memanggil `mtk_ipi_send`. BTIF memakai DMA/PAD. | `conn_scp` 8 beda, `connectivity` 7 (+2 donor), `conn_md` 3, `btif` 3 |
| BT, GPS, FM (`bt_drv_6895.ko`, `gps_drv_dl_v050.ko`, `gps_pwr.ko`, `gps_scp.ko`, `fmradio_drv_connac2x.ko`) | BT dari `bt/mt66xx`. GPS v050 dengan `GPS_DL_GET_INFO_FROM_NODE=1` dan `GPS_DL_HAS_MCUDL=0`. FM `CFG_FM_CONNAC2=1`, `family-id=0x6983`, `host-id=0x6895`. | `bt` 53 beda (+26 donor, 57 lokal), `gps` 145 (+17 donor), `fmradio` 31 (+1 donor) |
| WLAN (`wlan_drv_gen4m_6895.ko`, `wmt_chrdev_wifi_connac2.ko`) | Gen4m `SOC7_0`, `CONNAC2X2`, HIF AXI, NAN. Ada 180 sumber aktif setelah mengecualikan `ddk_modinfo.o` hasil generasi. | `gen4m` 450 beda (+198 donor, 8 lokal). Dari 180 sumber aktif, 139 berbeda dan 2 absen di donor. Pertahankan driver lokal. |

### Kandidat modem 5G+

| Berkas | Bukti dan batas penerapan | Keputusan |
|---|---|---|
| `eccci/port/port_rpc.c`, `ccmni/ccmni.c` | `ccci_rpc_remap_queue()` sudah menulis `hwqno = MD_HW_NORMAL_Q` saat kembali ke Q0. Setelah Q1, `ioctl_or_rpc` masih `1`. Akibatnya `ccmni_select_queue()` memilih Q0 secara tetap dan melewati klasifikasi ACK/VIP meski `MODEM_CAP_DATA_ACK_DVD` aktif. | **Diterapkan (`21be439`).** Flag `ioctl_or_rpc` disetel ke `0` di cabang Q0 di bawah lock; pengecualian ioctl bernilai `2` dipertahankan. `ccmni.c` tidak diubah karena reset di `ccmni_close()`/probe sudah ada. Uji perangkat belum dijalankan. |
| `eccci/fsm/ccci_fsm_ee.c`, `modem_sys1.c` | `CONFIG_DEVICE_MODULES_MTK_DEVAPC=m`. Pada STOP saat masuk mode pesawat, `devapc_dump_adv_cb()` dapat menandai DAPC. Jika MD tidak tidur, `md1_sleep_timeout_proc()` dapat menyetel `en_flight_timeout`. Ketika kedua flag aktif, `fsm_ee_cmd_deinit()` masih berisi `BUG_ON(1)` pada objek ARM64. | Tinjau terpisah. Donor menonaktifkan panic dan masih mencatat log. Pastikan dump tersimpan dan modem dapat pulih sebelum mengubah kebijakan galat. |
| `eccci/fsm/md_sys1_platform.c` | Jalur runtime PM berlaku karena `CONFIG_PM=y`, legacy clk PG nonaktif dan `ccci_ctrl_mtcmos` bernilai nol. Donor memasang notifier suspend dan memanggil `wait_pm_resume()` sebelum get/put serta saat inisialisasi MTCMOS. Setelah 300 × 100 ms fungsi tetap melanjutkan operasi. | Tahan. Ukur tumpang tindih transisi daya dengan suspend dan dampak waktu tunggu sekitar 30 detik per pemanggilan. |
| `eccci/hif/ccci_dpmaif_drv_com.c`, `ccci_dpmaif_com.c` | `ccci_drv_ul_add_wcnt()` lokal membatasi dua fase masing-masing 1.600.000 iterasi. Sebelum menulis DRB, timeout menghasilkan `HW_REG_CHK_FAIL`. Setelah menulis, lokal mencatat log lalu mengembalikan sukses. Donor memulai ulang `local_clock()` per fase, memeriksa ambang 5 ms setiap 1.000 iterasi, dan mengembalikan galat pada keduanya. | Tahan. Galat fase kedua kini dapat menghentikan antrean TX dan memanggil `dpmaif_force_md_assert()`. Evaluasi durasi polling dan perubahan penanganan galat secara terpisah. |
| `eccci/hif/ccci_dpmaif_com.c` | Donor memindahkan dump timer 10 detik ke `traffic_work_struct`. Worker menjadwalkan ulang timer, sedangkan jalur stop masih memakai `timer_delete()` tanpa membatalkan pekerjaan tertunda. Guard clock `atomic_cmpxchg()` merupakan perubahan lain. | Tinjau urutan stop, pembatalan worker dan restart sebelum memindahkan dump. Uji kegagalan transisi clock secara terpisah. |
| `eccci/hif/ccci_dpmaif_drv_v3.c`, `ccci_dpmaif_com.c` | `dpmaif-cap=0x4a` memilih `drv3_isr` untuk satu RXQ. Donor memindahkan pemrosesan galat panjang RX ke `drv3_isr_thread` melalui FIFO dan `request_threaded_irq()`. Perubahan mask LRO dan `drv3_isr0/1` khusus dua RXQ tidak berlaku. | Tahan sampai ada bukti latensi IRQ dan pengujian urutan ACK serta pemulihan RX pada satu antrean. |
| `eccci/fsm/modem_sys1.c` | Donor menghapus status pending MD_WDT dengan `irq_set_irqchip_state()` sebelum `request_irq()`. | Tahan sampai log probe menunjukkan interupsi lama benar-benar tertinggal. |
| `mddp/ctrl/mddp_dev.c` | Donor menghitung `rb_len` dari panjang string beserta terminator dan memeriksa `log->str`. Namun `mddp_dev_rb_enqueue_tail()` melepas lock sebelum pemanggil mengambilnya kembali untuk menghitung ukuran dan memangkas daftar. | Tinjau panjang log dan sinkronisasi secara terpisah. Belum ada bukti seluruh operasi ring buffer terlindungi. |
| `mddp/filter/mddp_filter_v4.c` | Saat `mddp_connection_base_activated_s` aktif, donor melewati seluruh hook postrouting IPv4 dengan `NF_ACCEPT`. Pemeriksaan IPv6 lokal hanya di cabang TCP. Nilai awal `true` dapat berubah menjadi `false` setelah negosiasi fitur `MDDP_WH_CONNECTION_BASED` dengan modem. | Tahan sampai mode hasil negosiasi diketahui. Bandingkan offload hotspot IPv4/IPv6 untuk TCP dan UDP. |

### Kandidat conninfra, connfem, connscp, dan btif

| Berkas | Bukti dan batas penerapan | Keputusan |
|---|---|---|
| `conn_scp/conap_scp/conap_scp_core.c`, `conap_scp_ipi.c` | Setelah persetujuan TX, `_send_msg()` mengulang tanpa batas saat pengiriman data gagal dan `sent_len` tidak maju. Satu panggilan IPI dapat mencoba enam kali dengan jeda 20 ms setiap gagal. Batas 60 kegagalan donor berarti sekitar 7,2 detik untuk jeda saja jika semua percobaan IPI gagal. | **Diterapkan (`9c41382`).** Kegagalan data dibatasi 60 kali lalu mengembalikan `CONN_TIMEOUT`. Worst case sekitar 9,3 dtk (termasuk TX accept 2 dtk), di bawah `MSG_OP_TIMEOUT` 20 dtk; worker tidak lagi macet tanpa batas. `conap_scp_ipi.c`, `msg_thread.c`, dan filter `conn_wifi_off` tidak diubah. Uji perangkat belum dijalankan. |
| `conn_scp/conap_scp/msg_thread.c` | `MSG_OP_TIMEOUT` bernilai 20.000 ms, tetapi `msg_evt_put_op_to_active()` menunggu completion selama 5 detik lalu tetap menunggu `op_state` turun bila worker sedang bekerja. Donor menyimpan `timeoutValue` sebelum wake dan mengubah pelepasan referensi untuk operasi asinkron. | Batas tunggu completion saja tidak menghentikan pengiriman yang macet. Tinjau kepemilikan referensi pada enqueue gagal, operasi asinkron, dan timeout secara terpisah. |
| `conninfra/.../platform/emi_mng.c` | Conninfra lokal mencari `/gps@18c00000` dan membaca u64. DTB dasar memakai `/soc/gps@18c00000`, `emi-addr = <0x00>` (u32) dan `emi-size = <0x100000>`. Driver GPS v050 sendiri membaca u32 dari node perangkat lewat `gps_dl_get_reserved_memory_lk()`. Remap MT6895 hanya menulis alamat GPS jika nilainya bukan nol. | Ketidakcocokan pembaca terbukti. Periksa DT setelah LK dan bandingkan alamat serta ukuran dari kedua driver sebelum menyimpulkan kegagalan GPS. Bila diperlukan, dukung kedua jalur dan lebar properti, validasi pasangan alamat/ukuran lalu lepaskan referensi node. |
| `conninfra/.../core/conninfra_core.c` | Dalam `opfunc_power_on_internal()`, pemeriksaan rentang `drv_status` mendahului `core_lock`. Pemeriksaan apakah driver sudah menyala dan transisi daya sudah di dalam lock. Donor memindahkan validasi status ke dalam lock. | Perbaikan konsistensi penguncian. Uji jalur power-on dan pemulihan chip bersamaan. Belum ada bukti power-on ganda. |
| `conninfra/.../platform/consys_hw.c` | Donor memeriksa `drv_type` sebelum mengakses `g_adie_chipid`. Pemanggil lokal menggunakan tipe konstan atau hasil konversi `connv2_detect_adie_chipid()` yang memeriksa masukan. | Pemeriksaan defensif berprioritas rendah. |
| `conninfra/base/osal.c` | Donor memeriksa `pState` di `osal_wait_for_event_bit_set/clr()`. Kedua fungsi ada dalam modul, tetapi tidak ditemukan pemanggil di conninfra lokal. | Lewati untuk X6871. |
| `conninfra/.../debug_utility/coredump/connsys_coredump.c`, `adaptor/coredump/conndump_netlink.c/.h` | BT dan WLAN memanggil `connsys_coredump_deinit()`. Lokal membebaskan konteks tanpa menghapus referensi netlink. Donor menambah `conndump_netlink_unregister()`, status atomik dan penguncian. | Tinjau urutan penghentian pengiriman, pelepasan konteks dan registrasi ulang. Uji coredump BT/WLAN berulang. |
| `conninfra/.../platform/mt6895/mt6895_consys_reg.c`, `mt6895_pos.c` | Log level abnormal kehilangan argumen `__func__` dan `level`. Format untuk ukuran dan alamat di donor menjadi `%llx` dan `%08lx` sesuai tipe. | Perbaikan diagnostik terpisah tanpa mengubah tipe callback remap EMI. |
| `btif/common/btif_dma_plat.c` | `hal_btif_dma_hw_init()` lokal menjalankan hard reset bila warm reset gagal. Donor selalu melakukan hard reset DMA RX/TX dan mengubah penghitungan `flush_irq_counter`. | Pertahankan lokal sampai ada bukti register tidak kembali normal. Uji audio dan transfer BT jika kebijakan reset berubah. |

### Kandidat Bluetooth, GPS, dan FM

| Berkas | Bukti dan batas penerapan | Keputusan |
|---|---|---|
| `fmradio/plat/conn_infra.c` | `fm_register_plat()` hanya mengganti operasi dengan SMC untuk host `0x6886` atau `0x6897` pada keluarga ini. Host `0x6895` memakai `drv_set_own()`. Setelah mengambil `own_lock`, kegagalan polling `conninfra_ready` pada keluarga `0x6983` langsung mengembalikan `false` tanpa unlock. | **Diterapkan (`08408dc`).** `FM_UNLOCK(fm_wcn_ops.own_lock)` ditambahkan di cabang timeout. Guard `is_power_on` donor dan perubahan lain tidak diambil. Uji perangkat belum dijalankan. |
| `fmradio/core/fm_module.c`, `fm_main.c` | Donor menginisialisasi sejumlah struktur ioctl dengan nol serta memeriksa `FM_PWR_RX_ON` untuk mono/stereo, PAMD, kapasitansi dan hitungan RDS. | Tinjau per ioctl dengan HAL stock. Pertahankan UAPI, volume dan format RDS lokal. |
| `bt/mt66xx/btif/btmtk_mt66xx.c` | `btmtk_intcmd_wmt_tssi_cfg()` ada dalam modul, tetapi power-on memanggilnya hanya untuk ADIE `0x6631`. Jalur `conninfra_get_ic_info(CONNSYS_ADIE_CHIPID)` pada MT6895 memakai `consys_adie_detection_mt6895()` yang mengembalikan `ADIE_6637`. | Lewati perubahan parser TSSI khusus 6631 untuk X6871. |
| `bt/mt66xx/btmtk_main.c` | Perubahan pembersihan `rom_patch` di `btmtk_load_rom_patch_766x()` hanya dipilih oleh `is_mt7663()`. | Lewati untuk MT6895. |
| `gps/data_link/linux/gps_dl_procfs.c` | `x` bertipe `int`, sedangkan `ARRAY_SIZE` berbasis `sizeof` bertipe unsigned. Nilai negatif gagal pada pembandingan sebelum pengindeksan. Objek ARM64 mengonfirmasi pemeriksaan unsigned untuk rentang 0–9. | **Cabut temuan akses di luar batas untuk indeks negatif.** Syarat `x >= 0` donor hanya memperjelas maksud pada build ini. |
| `gps/data_link/linux/gps_dl_info_node.c` | Pada v050, objek ADIE `v050_1` dan `v050_3` merujuk setter ADIE. Tidak ditemukan pemanggil setter ECID pada objek v050. Pembaca dan penulis `driver/gpsdl_chip_info` berbagi buffer serta panjang tanpa lock. | Tinjau sinkronisasi saat inisialisasi ADIE dan pembacaan node. Pertahankan format keluaran lokal. |
| `gps/data_link/hw/gps_dl_hw_power_ctrl.c` | Pada transisi daya DSP L1/L5, `gps_dl_hw_gps_dsp_is_off_done()` membaca suhu lewat `conninfra_spi_read(SYS_SPI_TOP, ...)`. Donor meniadakan pembacaan TOP untuk menghindari konflik semaphore WiFi, tetapi mempertahankan pembacaan GPS RF. | Uji GPS dan WiFi bersamaan saat DSP tidur/bangun. Tunggu bukti kegagalan semaphore pada X6871 sebelum mengurangi diagnostik. |
| `gps/data_link/hw/gps_dl_hw_gps.c` | `gps_dl_hw_dep_save_dma_status_struct()` di `plat/v050/gps_dl_hw_dep_dma.c` menulis kesembilan field sebelum status dipakai dalam loop. | Lewati `memset` tambahan karena seluruh field sudah diisi pada v050. |
| `gps/gps_scp/gps2scp.c` | `conap_scp_register_drv()` mengembalikan `-EEXIST` jika slot GPS sudah aktif, tanpa mengganti callback. `gps2scp_close()` dapat membatalkan registrasi tanpa menghitung jumlah pembuka. | Tahan perubahan yang menganggap `-EEXIST` sukses. Bedakan buka ulang setelah restart SCP dari dua pembuka bersamaan dan uji urutan penutupan. |

### Kandidat WLAN Gen4m (terbatas)

| Berkas | Bukti dan batas penerapan | Keputusan |
|---|---|---|
| `wlan/core/gen4m/nic/nic_rxd_v2.c` | `nic_rxd_v2_sanity_check()` lokal memeriksa `!IS_NAMP` lalu `IS_NDATA` sebelum `IS_FRAG`. Donor mendahulukan fragmen agar masuk ke `nicRxDeFragMPDU`. Penyalinan timestamp Group2 merupakan perubahan lain. | Tinjau hanya urutan klasifikasi RX dengan uji fragmen dan agregasi. Pertahankan pemeriksaan paket lokal. |
| `wlan/core/gen4m/chips/soc7_0/soc7_0.c` | `wake_up_conninfra_off()` lokal sudah melakukan polling. Donor memeriksa pembacaan balik dan menambah hingga 10 pengulangan setelah percobaan awal. Pemeriksaan ROM-done donor juga menerima status dari register kedua. | Tahan sampai ada bukti kegagalan wakeup. Ukur latensi tambahan dan validasi register ROM-done secara terpisah. |
| `wlan/core/gen4m/os/linux/gl_coredump.c` | Objek AXI ikut dibangun. Namun `mt66xx_chip_info_soc7_0` hanya mengatur jenis EMI ke `EMI_ALLOC_TYPE_CONNINFRA`, tanpa tabel `rsvMemWiFiMisc`. Dengan `coredump2_size == 0`, fungsi melewati penyalinan EMI2. | **Lewati guard EMI2 untuk SOC7_0.** Coredump conninfra yang dipakai BT/WLAN tetap ditinjau terpisah. |

### Di-skip atau dipertahankan lokal

| Subsistem | Bagian yang dilewati | Alasan |
|---|---|---|
| Modem | SRIL/CIQ/rmnet, KTF, TC10, DPSW/PMIC/RF LP dan wakelock khusus 6993/6995, HRT debug, LRO/2RXQ/HW UDP GRO, MDDP RX reorder/multi-host SMEM, dump-buffer DT, `mdee_dumper_v6` | Fitur khusus donor, memerlukan dukungan firmware/DT tambahan, atau tidak aktif pada X6871. MD 6298 memakai dumper v5. `ENABLE_WQ_GRO` dan `CONFIG_MTK_CCCI_DUMP` nonaktif. |
| Conninfra/ConnFEM | Rename `tcxo_support` ke `tcxo-support`, perubahan tipe callback remap EMI, platform 6993/6995/6835 dan API ConnFEM v3 termasuk `connfem_subsys_cfg` | Pertahankan nama properti stock. Nilai stock dan default keduanya `false`. Tipe lokal `unsigned int` cocok dengan callback. API ConnFEM v3 mengubah kontrak dengan ruang pengguna. |
| ConnSCP/ConnADP/BTIF | TASAR, `conn_update_drv_status`, perubahan `power_throttling` dan prototipe `conn_md` | Belum ada bukti manfaat pada ADIE 6637 dan jalur daya X6871. |
| BT/GPS/FM | `bt/linux_v2`, refactor `USE_CONN2AP_IRQ`, guard `BT_SSPM_TIMER` dan FPGA, platform 6953/6995, `gps_mcudl`, dump v06x, volume 32 level, `FM_IOCTL_SET_ATJ` dan event RDS RTP | Jalur MT6895 memakai `USE_CONN2AP_IRQ=1`, `BT_SSPM_TIMER=0x1c011008`, `SUPPORT_BIN2IMG=0` dan GPS v050. Pertahankan volume 16 level, UAPI dan event HAL stock. |
| WLAN | Penggantian Gen4m secara menyeluruh, SOC8_0, MT6657/MT7999, `gen4m_ext`, API baru, MLO/RTWT/TWT/NAN/WonderTap/USB zero-copy/P2P2 dan HIF baru | 141/180 sumber aktif berbeda atau absen. Pertahankan NVRAM, firmware dan HAL X6871. |

### Tindak lanjut kernel D3.1

Review D3 menemukan dua cacat tambahan pada `own_lock` FM, satu loop BTIF
dormant, dan tiga early-return lock yang tidak aktif di X6871. Log boot D3
(15 Desember 2026) menambahkan dua `WARNING` kernel: trace event `mtu3` dan
`cache_parity`. Empat perbaikan diterapkan sebagai commit atomik
(`d7e5713`, `4c3b74d` device; `ddb3e94`, `edd0f40` vendor), lulus build
ulang dalam build penuh `full-p73` + Single Boot `single-p73`, dan **8/8 ABI
lokal** dengan `candidate.stg` identik D3 (`2ed14af…`). Kandidat promosi
`7.3.2 + D3.1 + 3006a2e4ab01` dinyatakan boot PASS oleh pengguna; rincian log
belum dilampirkan.

| Berkas | Temuan terverifikasi | Status |
|---|---|---|
| `drivers/usb/mtu3/mtu3_trace.h` | Event `mtu3_gadget_ep_enable`/`_disable`/`_set_halt` mencetak `&__entry->gpd_ring->dma`; validator trace memicu `TRACE EVENT ERROR ... double dereference` dan `WARNING` saat modul dimuat. | **Diterapkan (`d7e5713`).** `dma_addr_t gpd_ring_dma` disimpan saat assignment dan dicetak tanpa dereference pointer; format trace `.ko` hasil build sudah memakai `REC->gpd_ring_dma`. Ikut boot kandidat promosi PASS (konfirmasi pengguna; rincian `WARNING` belum dari log). |
| `drivers/misc/mediatek/sda/cache-parity.c` | `devm_request_irq()` v2/v3 memakai `IRQF_ONESHOT` tanpa thread handler; `__setup_irq()` memicu `WARNING`. | **Diterapkan (`4c3b74d`).** Flag dihapus dari dua registrasi non-threaded. Ikut boot kandidat promosi PASS (konfirmasi pengguna; rincian `WARNING` belum dari log). |
| `fmradio/plat/conn_infra.c` | `drv_set_own()` memakai ulang `i` untuk polling `hw_id` lalu `conninfra_ready` (family `0x6983`). Bila `hw_id` timeout tetapi `conninfra_ready` sukses lebih awal, cek `i == MAX_SET_OWN_COUNT` sesudah blok itu terlewat dan fungsi dapat mengembalikan `true` meski `conn_id` tidak cocok. | **Diterapkan (`ddb3e94`).** Status `hw_id_ok` eksplisit; kegagalan diproses sebelum poll `conninfra_ready`. |
| `fmradio/plat/conn_infra.c` | Retry `FM_LOCK` memakai `i == MAX_SET_OWN_COUNT` sebagai kriteria gagal. Bila lock didapat pada percobaan terakhir, `i` sudah mencapai batas dan fungsi mengembalikan `false` tanpa unlock. | **Diterapkan (`edd0f40`).** Cek memakai `ret`; berlaku untuk `drv_set_own()` dan `fm_smc_set_own()`. |
| `fmradio/plat/conn_infra.c` | `drv_host_pre_on()` (family tak dikenal) dan `fm_smc_spi_hopping_on/off()` (host `0x6886`/`0x6897`) early return setelah `set_own()` sukses tanpa `clr_own()`. | **Di-skip.** Tidak aktif di X6871; dicatat untuk host SMC/family lain. |
| `drivers/misc/mediatek/btif/common/mtk_btif.c` | `btif_tx_worker()` dapat mengulang tanpa batas saat `_btif_send_data()` mengembalikan 0. Worker `SINGLE_CTX` tidak dijadwalkan dengan `BTIF_TX_CTX=BTIF_TX_USER_CTX` pada X6871. | **Di-skip/dormant.** Tinjau bila konfigurasi TX diubah. |

### Rencana uji perangkat (ditunda)

Boot D3 sudah PASS (boot-only); uji fungsional D3/D2 ditunda/dilonggarkan
sampai muncul bug jelas. Daftar berikut dipertahankan untuk dijalankan saat
prioritas uji fungsional dibuka kembali.

1. Perbaikan D3/D3.1 sudah menjadi commit atomik dan lolos build `full` 7.3.2
   (`3006a2e4ab01`), `check-private-structs.py` `3/3`, KCFI `0` mismatch, serta
   **8/8 ABI lokal** dengan [kriteria aktif](PLAN.md#abi-lokal-x6871); lihat
   hasil di atas dan [`STATUS.md`](STATUS.md). Kandidat promosi sudah boot
   PASS menurut konfirmasi pengguna; pastikan rincian `WARNING` kernel
   (`mtu3`, `cache_parity`) dari log bila tersedia. Kandidat yang masih
   berstatus tinjau/tahan belum diterapkan.
2. Uji tiga prioritas sesuai tabel di atas. Untuk FM, periksa juga tune,
   RDS dan volume. Untuk ConnSCP, bandingkan waktu tunggu pemanggil dan
   selesainya worker. Untuk RPC, uji IMS, data 5G+ dual SIM dan transisi
   Q0 → Q1 → Q0 dengan dan tanpa pengaturan ioctl.
3. Sebelum mengubah jalur modem lain, ukur latensi TX/RX DPMAIF, periksa
   pemulihan modem setelah mode pesawat dan suspend/resume, serta catat
   mode offload hasil negosiasi saat hotspot aktif.
4. Bandingkan GPS EMI pada DT saat boot dengan nilai dari kedua driver.
   Uji waktu hingga posisi pertama, tidur/bangun GPS bersamaan dengan WiFi,
   baca node info GPS saat inisialisasi ADIE dan buka ulang GPS setelah
   restart SCP.
5. Uji pairing dan audio BT, asosiasi dan transfer WiFi dua arah,
   hotspot/P2P, WoWLAN, suspend/resume serta coredump BT/WLAN. Pertahankan
   DTB/DTBO, firmware, NVRAM dan HAL stock selama perbandingan.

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
