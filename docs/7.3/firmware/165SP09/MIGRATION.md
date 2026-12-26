<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Rencana migrasi X6871 ke 165SP09

**Target Linux 7.3 adalah firmware lengkap 165SP09.** Sebelum menguji
image, periksa [identitas dan slot perangkat](README.md#sebelum-memasang),
[status kandidat](../../STATUS.md) dan [syarat uji perangkat](#syarat-uji-perangkat).

[Firmware 155](README.md#uji-boot-pada-firmware-155) boleh dipakai untuk uji boot. Jangan
tambahkan jalur kompatibilitas, build atau matriks uji khusus untuknya.

## Papan progres

| Tahap | Prioritas | Hasil yang harus tersedia | Bukti dan batas |
|---|---|---|---|
| [SP09.0](#sp090--kunci-acuan) | P0 | Identitas firmware, perbandingan DT dan inventaris modul | [Identitas unit perlu konfirmasi](README.md#identitas-firmware) |
| [SP09.1](#sp091--persyaratan-firmware-dan-paket) | P0 | Pemeriksaan versi, metadata paket dan acuan uji baru | [Paket dan pra-instalasi](../../STATUS.md#target-165sp09-dan-paket) |
| [SP09.2](#sp092--bangun-kontrol-dan-periksa-boot-awal) | P0 | Build pembanding 7.3 pada firmware target dan audit boot awal | [Kontrol historis](../../validation/history/builds.md#kontrol-sp092) |
| [SP09.3](#sp093--tcpc-usb-pd-dan-pengisian-daya) | P0 | TCPC MT6375, USB-PD, suspend dan charging | [TCPC dan PE5](../../validation/history/drivers.md#tcpc-dan-pengisian-sp093) |
| [SP09.4](#sp094--drm-daya-panel-dan-mml) | P0 | DRM, sinkronisasi daya, panel dan MML | [DRM PM](../../validation/history/drivers.md#penantian-daya-drm-sp094) dan [panel](../../validation/history/drivers.md#panel-rm69220) |
| [SP09.5](#sp095--jpeg-kamera-dan-flash) | P1 | JPEG, kamera dan flash | [JPEG, kamera dan flash](../../validation/history/drivers.md#jpeg-kamera-dan-flash-sp095) |
| [SP09.6](#sp096--gpu-thermal-dan-scheduler) | P1 | GPU, thermal, scheduler dan DVFS | [GPU, thermal dan scheduler](../../validation/history/drivers.md#gpu-thermal-dan-scheduler-sp096) |
| [SP09.7](#sp097--boot-awal-penyimpanan-dan-konektivitas) | P1 | Konektivitas, penyimpanan, recovery dan paritas modul | [UFS dan konektivitas](../../validation/history/drivers.md#boot-penyimpanan-dan-konektivitas-sp097) |
| [SP09.8](#sp098--integrasi-dan-keputusan-rilis) | Integrasi | Kandidat akhir, audit paket, boot dan keputusan rilis | [Integrasi parsial](../../validation/history/builds.md#build-tcpc-dan-trace-mml-sp098) · [Kandidat final belum diputuskan](../../STATUS.md#pin-aktif-dan-bukti-per-varian) |

Mulai dari SP09.0–2. Gunakan hasilnya sebagai kontrol sebelum mengubah
driver. Pisahkan SP09.3 dan SP09.4 agar penolakan suspend oleh TCPC
bisa dibedakan dari penantian DRM. SP09.5–7 dapat diperiksa terpisah
di atas kontrol yang sama. Integrasikan perubahan yang lolos satu per satu.

Tutup setiap item dengan commit dan bukti, atau keputusan mempertahankan
implementasi yang ada beserta alasannya. Daftarkan regresi di [indeks isu](../../TRACKER.md)
dan hasil aktual per image di [STATUS.md](../../STATUS.md). P0 menghalangi
kandidat bila jalur inti gagal. Naikkan temuan P1 bila berdampak pada
boot, keselamatan pengisian, stabilitas atau fungsi inti.

## SP09.0 — Kunci acuan

Gunakan [dump stock](SOURCES.md#dump-stock-per-rilis) dan
[revisi awal driver](SOURCES.md#sumber-kernel-dan-driver) untuk mengulang
audit. Untuk build baru, catat [pin aktif](../../../../experiment/7.3/full.lock).
Cocokkan [SHA-256 kedua image](SOURCES.md#sha-256-dtb-dan-dtbo) sebelum
[mengekstrak dan menggabungkan DT](SOURCES.md#gabungkan-dtb-dan-dtbo).

- Ekstrak satu entri FDT per tabel. Gunakan `fdtoverlay` untuk menerapkan
  75 fragmen dari revisi yang sama. Bandingkan path dan properti
  hasilnya dengan inventaris perangkat.
- [Dua fragmen overlay](DT.md#tiga-perubahan-pada-dtbo) mengubah tiga properti. Setelah digabung, 11 path
  berubah, empat node hilang dan tidak ada node baru. Perubahan terpusat
  pada MT6375, PE5, MML dan penghapusan `iommu-test-ktf1`. Status node,
  register dan interrupt tetap. Pertahankan DTB, DTBO dan bootconfig stock.
- [Inventaris stock](MODULES.md#cakupan-dan-abi) berubah dari 608 menjadi 610 berkas di empat partisi,
  atau 546 menjadi 548 modul unik. Dari modul lama, 264 memiliki byte
  instruksi berbeda. Periksa fungsi, relokasi, ABI dan konsumen sebelum
  memilih patch. Perubahan hash saja bisa berasal dari KMI dan kompilasi.
- Simpan laporan mentah di luar Git. Perbarui [pemetaan perangkat](../../../hardware/DT-MAPPING.md)
  dengan identitas SP09 yang jelas. Pertahankan asal data historis 6.18.

**Selesai bila** identitas dan slot perangkat stock tercatat, pasangan
DT sesuai, serta inventaris memisahkan modul wajib, opsional, bawaan
kernel dan khusus varian lain.

## SP09.1 — Persyaratan firmware dan paket

- Catat target 165SP09 di profil eksperimen dan `.buildinfo` kedua varian.
  Tampilkan di panduan, hasil pengemasan dan catatan distribusi. Verifier
  paket harus menolak metadata hilang, salah perangkat atau berbeda target.
  Jangan mengubah profil perangkat bersama hanya untuk menetapkan SP09.
- Siapkan pemeriksaan pra-instalasi baca-saja terhadap perangkat atau bukti
  firmware yang cocok dengan slot aktif. Uji contoh SP09 yang cocok, SP20,
  versi kosong, model salah, kode OP belum diverifikasi dan partisi campuran.
  Hanya kasus yang tervalidasi boleh lanjut. Build tanpa perangkat tetap
  dapat berjalan. Verifikasi paket tidak membuktikan versi firmware ponsel.
- Pemasangan manual lewat fastboot tidak menjalankan pemeriksaan host
  secara otomatis. Sampaikan batas ini sebelum pengguna memilih image.
  Jangan menambahkan pemeriksaan versi yang sengaja menggagalkan boot.
- Audit ulang acuan di `check-display.py`, `display.c` dan `tcpc-camera.c`
  terhadap simbol, tabel dan relokasi SP09. Bila nilainya sama, dokumentasikan
  bukti kesamaan. Jangan menggunakan offset SP20 tanpa verifikasi atau
  menambah opsi untuk mempertahankan perilaku khusus SP20.

**Selesai bila** target paket dapat diperiksa, hasil negatif ditolak dan
seluruh data pembanding aktif dapat ditelusuri ke SP09.

## SP09.2 — Bangun kontrol dan periksa boot awal

1. Rekam identitas stock 165SP09, slot, daftar modul termuat, urutan
   `modules.load` normal dan recovery, firmware serta kegagalan probe.
   Pisahkan Android stock dari ROM lain di atas firmware yang sama.
2. **Kontrol historis SP09.2.** Gunakan manifest `8b14a16b6c96` untuk
   [kontrol awal](../../validation/history/builds.md#kontrol-sp092) dengan common `01edf3f5566f`,
   device `e2fb7da0b724` dan vendor `25ed5c2709f4`. Dari root manifest,
   buka checkout terpisah di direktori baru agar workspace aktif tetap utuh.

   ```bash
   set -euo pipefail
   mkdir ../kontrol-sp092
   git worktree add --detach ../kontrol-sp092/manifest 8b14a16b6c96168a7da74eafd2e0feb104c609b7
   cd ../kontrol-sp092/manifest
   ```

   Ikuti [sinkronisasi pada revisi kontrol](https://github.com/ramabondanp/x6871-kernel-manifest/blob/8b14a16b6c96168a7da74eafd2e0feb104c609b7/docs/7.3/BUILD.md#sinkronisasi-pertama)
   sampai checkout dan verifikasi. Dari `ws` yang baru, gunakan skrip
   revisi itu dengan tiga jalur baru untuk lab, work dan laporan.

   ```bash
   "$profil/build-kernelsu.sh" ../lab-sp092 ../work-sp092 ../audit-sp092
   cat ../work-sp092/M4-experimental/.buildinfo
   cat ../audit-sp092/report.json
   ```

3. **Pembanding aktif.** Di shell terpisah, gunakan [workspace aktif](../../build/manual.md#sinkronisasi-pertama)
   dan atur `MANIFEST_ROOT` ke checkout manifest aktif. Jalankan dari
   `ws` tanpa perubahan driver. Catat pin dan hasil audit secara terpisah
   dari kontrol historis.

   ```bash
   set -euo pipefail
   profil="$MANIFEST_ROOT/experiment/7.3"
   "$profil/build-kernelsu.sh"
   cat ../out-7.3/work/M4-experimental/.buildinfo
   cat ../out-7.3/audit/report.json
   ```

4. Terapkan [syarat uji perangkat](#syarat-uji-perangkat) sebelum boot.
   Cocokkan Build ID, SHA-256 dan slot. Periksa `sys.boot_completed=1`,
   `vendor.all.modules.ready=1`, penyimpanan, jaringan dan UI. Telusuri
   kegagalan simbol, CRC, probe atau firmware baru. Jangan menyamakan
   jumlah modul stock dengan jumlah modul Single Boot.
5. Periksa [jalur firmware](../../validation/boot.md#pemeriksaan-firmware-m61), termasuk
   Goodix, haptic, konektivitas dan Mali. Tinjau ulang kebutuhan
   [patch sementara](../../TRACKER.md#patch-kompatibilitas-sementara) pada
   ROM yang diuji. Jangan memperluas pengecualian SELinux atau mengubah
   versi kernel yang dilaporkan ke seluruh sistem.

**Selesai bila** kontrol lulus audit dan boot pada 165SP09. Bila gagal,
isolasi penyebabnya, buat perbaikan minimum terpisah dan ulangi audit.
Catat perubahan tersebut sebelum menjadikan kontrol sebagai pembanding.

## SP09.3 — TCPC, USB-PD dan pengisian daya

[Analisis TCPC](MODULES.md#usb-c-power-delivery-dan-pengisian) · [MT6375](DT.md#mt6375-dan-usb-power-delivery) · [Ambang PE5](DT.md#pengisian-pe5)

**Pisahkan perubahan menjadi tiga kelompok.**

1. **Inti TCPC.** Bandingkan `2.0.32_MTK` lokal dengan `2.0.34_MTK`
   stock dan [donor Samsung MT6835](https://github.com/ramabondanp/samsung-mt6835-kernel-6.18/blob/aef3e66c196f2d8367c1c05834bcc1c1904cf490/kernel/kernel_device_modules-6.18/drivers/misc/mediatek/typec/tcpc/tcpci_core.c#L1027).
   Gunakan direktori `tcpc`. Tinjau antrean event, penguncian RX,
   kesiapan perangkat sebelum IRQ, APDO/PPS, retry VDM dan kontrak PD.
   Pertahankan penanganan alarm kedaluwarsa langsung dari `dba60751dcc4`.
2. **Integrasi Transsion.** Telusuri `tcpc_dev_put` dari lookup hingga
   remove dan jalur gagal di `tcpc_mt6375` dan `rt_pd_manager`. Audit
   `tcpc_reattach_init_work`, pembatalan work, notifikasi dan penghitung
   suspend. Periksa `allow_otg_highv_soc` dan `enable_div2_reverse_test`
   melalui konsumen stock sebelum mengambil keputusan. Jangan mengaktifkan
   mode uji atau menyalin kebijakan spesifik Samsung.
3. **Papan dan charger.** Baca `dpm-caps` aktif dan dua source PDO
   `0x26019032`, `0x260190c8`. Verifikasi flag peran daya/data dan
   komunikasi USB. Tegangan dan arus sumber tetap 5 V pada 0,5 A dan 2 A.
   Kebijakan akhir `0x21` berasal dari overlay. Periksa hilangnya
   `attempt-enter-dp-mode` dan flag deteksi benda asing di konektor.
   Deteksi air dan tipe kabel tetap diminta. Jangan memaksa flag lama.

Untuk PE5, validasi pembacaan `idvchg_term=425`, `idvchg_pps_term=1200`
dan `project_power=45` dari DT. Pada rasio 2:1, sembilan baris FFC
menghasilkan ambang 425 mA di jalur RFC/PPS yang diperiksa. Periksa
pendaftaran `tc_pep50` dan pembacaan properti saat berjalan. Tinjau
`tc_trancare`, suhu akhir, status port panas, efisiensi PE50 dan
pelepasan charger. Jangan menaikkan daya atau menanam angka DT di C.

**Selesai bila** [simulasi MT6375](../../validation/regression.md#uji-host-mt6375-dan-suhu-kamera)
lulus setelah mencakup timer langsung, transaksi aktif, pembatalan dan
pelepasan perangkat. Pastikan referensi dan penghitung kembali seimbang.
Saat ada regresi, bedakan [penolakan suspend](../../subsystems/charging.md#chg-001)
dari event sah. Periksa USB data, PD, OTG dan cabut-pasang setelah resume.
Hentikan uji jika port panas, arus tidak wajar atau proteksi gagal.

## SP09.4 — DRM, daya panel dan MML

[Analisis DRM dan panel](MODULES.md#drm-cmdq-mml-dan-panel) · [Alias MML](DT.md#mml-dan-iommu)

- Bandingkan relokasi `schedule_timeout` dan pesan batas 10 detik stock
  dengan `wait_event_interruptible` di DRM v1. Pisahkan `mtk_atomic_commit`,
  `mtk_drm_crtc_wk_lock` dan `mtk_drm_ioctl_mml_gem_submit`. Tentukan
  prasyarat melanjutkan commit, melewati wakelock atau mengembalikan
  kesalahan per jalur. Periksa kepemilikan fence, buffer, kunci dan
  pasangan ambil/lepas wakelock saat timeout, sinyal dan shutdown.
- Uji host untuk resume normal, terlambat dan tidak datang. Jangan
  meneruskan akses register ketika domain daya belum tersedia. Timeout
  stock belum membuktikan penyebab hang di perangkat.
- Verifikasi `mml_color0` di `0x1f80d000` dan `mml_tdshp0` di `0x1f80b000`.
  Alias SP09 cocok dengan pencarian PQ lokal. Jangan menambah fallback
  nama lama. Cocokkan penanganan error CMDQ dan kepemilikan hasil MML
  sebelum mengubah jalur yang sudah tersedia.
- Pertahankan panel `144hz_x6871` dan Goodix GT9916. Periksa ukuran
  `ext_params` terhadap source yang dikompilasi. Gunakan [uji panel](../../subsystems/display.md#uji-host-panel-rm69220)
  untuk urutan DSI/Iris, kecerahan dan FOD. Gunakan [tracker panel](../../subsystems/display.md#panel-rm69220)
  bila ada gejala. Tidak ada pekerjaan khusus panel X6861, CL8 atau CL9.

**Selesai bila** tidak ada penantian baru tanpa pemulihan pada jalur yang
diubah, dan setiap pelepasan resource memiliki pasangan yang sah.

## SP09.5 — JPEG, kamera dan flash

[Analisis kamera](MODULES.md#jpeg-kamera-dan-flash) · [Firmware CCU](MODULES.md#firmware-pendamping)

- Audit `jpeg-driver` pada probe parsial, gagal mendaftarkan IRQ, operasi
  aktif saat shutdown dan remove berulang. Petakan fungsi stock
  `jpeg_drv_hybrid_dec_teardown` serta `jpeg_drv_release_resources`.
  Seimbangkan notifier PM, runtime PM, clock, IRQ, mapping, OPP, interconnect
  dan device link. Jangan melepas resource terkelola `devm` dua kali.
- Verifikasi `camera0` dan konversi suhu S5KHM6SX saat stream aktif,
  SCP menguasai bus dan runtime PM berhenti. Pertahankan kode modul
  kamera untuk HAL. Sensor tambahan X6861 dan JN1 tidak dipilih DT X6871.
- Cocokkan `TranFlashConfig.json` untuk SGM37864 dengan indeks
  `type=0, ct=0, part=1` sesudah konversi ID. Tentukan chip yang dipakai
  oleh unit sebelum mengubah driver. Periksa jalur CCU aman dan
  `lib3a.ccu_dummy` sebelum mengaitkan perubahan `lib3a.ccu` dengan foto.

**Selesai bila** audit cleanup dan simulasi jalur gagal lulus. Bila gejala
kamera kembali, pisahkan decode JPEG, pergantian mode, foto malam setelah
pemrosesan, flash dan Video SuperNight.

## SP09.6 — GPU, thermal dan scheduler

Periksa [GPU-001](../../subsystems/gpu.md#gpu-001) untuk ABI memori,
[GPU-002](../../subsystems/gpu.md#gpu-002) untuk respons firmware dan
[THERM-001](../../subsystems/thermal.md#therm-001) untuk pembatasan otomatis.
Bandingkan perubahan satu per satu dengan kontrol.

[Analisis GPU dan thermal](MODULES.md#gpu-cpu-dan-kebijakan-thermal) · [Cakupan Transsion UX](../../subsystems/scheduler.md#sched-001)

- Cocokkan Mali Avalon `a16w` dengan `mali_csffw.bin` SP09. Audit
  sinkronisasi MMU, migrasi halaman, antrean KCPU, ioctl dan dump CSF.
  Verifikasi fitur yang sudah tersedia sebelum port. Tinjau perubahan
  pelacakan buffer `mtk_heap_debug` terhadap konsumen memtrack.
- Keempat profil `GameThermalEngineTypeList.xml` memakai jendela PCB
  10 detik, sampel 3 detik dan callback 6 detik. Periksa profil aktif
  sebelum menilai kebijakan thermal 20/21. Biarkan kebijakan vendor
  berada di firmware. Jangan menambah zona atau mengubah batas proteksi.
- Pertahankan [integrasi D9](../../../archive/7.3/SCHED-DVFS-D9.md#integrasi-d96).
  Verifikasi topologi MT6895, policy 0/4/7, `sugov_ext`, jalur
  `pd_util2freq` dan FPSGO. Pisahkan efek compiler dari perubahan
  algoritma. Bila performa berubah, bandingkan suhu awal, beban, waktu
  frame dan frekuensi pada firmware SP09 yang sama.

**Selesai bila** ABI GPU dan konsumen termal terpetakan serta
[pemeriksaan scheduler](../../subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs) lulus.
Perubahan tuning memerlukan bukti regresi tersendiri.

## SP09.7 — Boot awal, penyimpanan dan konektivitas

[Urutan muat](MODULES.md#penyimpanan-dan-urutan-pemuatan) · [Konektivitas](MODULES.md#konektivitas-dan-modul-lain) · [Indeks modul](MODULE-INDEX.md)

- Bandingkan urutan RPMB, UFS, bootdevice dan blocktag pada boot normal
  serta recovery dengan graf dependensi [daftar modul 7.3](../../../../experiment/7.3/devices/x6871/dlkm/).
  Pastikan penyedia tersedia sebelum konsumen. Pertahankan PM QoS dan
  pencarian MCQ di common 7.3 bila setara. Cocokkan quirk UFS dengan
  model sebenarnya. Jangan memasukkan fork storage stock 6.12.
- Periksa pemuatan firmware SOC7 untuk varian Wi-Fi, Bluetooth dan MCU
  yang dipilih perangkat. Audit cfg80211, HAL dan data seluler bila ada
  kegagalan. Simbol pengaturan antena HQA tidak cukup untuk mengubah
  daya radio pengguna.
- Catat keputusan untuk modul baru `exynos-hvm` dan panel X6861 yang
  tidak memiliki pasangan DT aktif. Tinjau juga driver opsional, audio,
  sensor, NFC, haptic, SCP/APU, PMIC dan akses recovery. Pertahankan
  fitur X6871 yang punya konsumen nyata. Periksa dependensi dan urutan
  pelepasan pada profil `minimal`.

**Selesai bila** selisih modul memiliki alasan yang tercatat, daftar
muat tervalidasi dan tidak ada penyedia kritis yang hilang.

## SP09.8 — Integrasi dan keputusan rilis

[TCPC dan trace MML](../../validation/history/builds.md#build-tcpc-dan-trace-mml-sp098)
mewakili integrasi parsial pada pin lama. Nilai ulang [kedua varian](../../STATUS.md)
setelah perubahan pin dan verifikasi [boot serta recovery](../../validation/boot.md).

Jalankan pemeriksaan berikut untuk kontrol SP09.2 dan kandidat akhir.
Ulangi pemeriksaan terdampak setiap kali sumber atau paket berubah.

### Syarat uji perangkat

- Pisahkan commit per subsistem. Commit modul langsung di cabang
  `x6871-android18-7.3`. Setelah tersedia di remote, perbarui commit
  dan tree [full.lock](../../../../experiment/7.3/full.lock).
- Untuk `common`, pertahankan asal dan author upstream saat commit di
  [fork](../../build/manual.md#seri-patch-dan-pembaruan-pin), lalu perbarui pin XML.
  Biarkan skrip memasang seri Single Boot di salinan terisolasi. Jangan
  menerapkan ulang seri impor fork.
- Jalankan [uji host](../../validation/boot.md#pemeriksaan-firmware-m61), pemeriksaan
  struktur privat, KCFI, `modpost`, dependensi dan CRC pada modul
  yang dikemas. Perbandingan header UAPI memakai sumber lab sesuai
  [audit fitur dan UAPI](../../build/audit.md#audit-fitur-dan-uapi); pemeriksaan
  ini statis dan tidak menjalankan driver. Pertahankan Rust Binder dan
  tanda tangan GKI. Tinjau
  `stgdiff` bila pin fork, konfigurasi atau seri Single Boot berubah. Jangan
  memasukkan modul biner stock 6.12 ke paket 7.3.
- Verifikasi kedua varian, batas boot 64 MiB, Image mentah 115 MiB,
  identitas firmware dan checksum paket. Wajib lulus audit statis dan
  [ABI lokal 8/8](../../build/audit.md#verifikasi-lokal-m54), lalu ikuti
  [verifikasi satu build](../../build/README.md#uji-lokal-dengan-satu-build)
  untuk semua perubahan termasuk kandidat final. Jangan flash keluaran mentah M4.
  Setelah verifikasi, catat hash dan status siap uji perangkat secara
  terpisah untuk setiap varian sebelum menyerahkannya kepada penguji.

### Penutupan

1. Boot kandidat yang lolos pada 165SP09. Catat varian yang benar-benar
   diuji, firmware, slot, pin, Build ID, SHA-256, MD5, hasil audit paket
   dan batas pengujian di [STATUS.md](../../STATUS.md). Hasil pada firmware 155
   tidak meluluskan target ini.
2. Bedakan kelulusan build, boot dan fungsi. Gunakan skenario subsistem
   untuk diagnosis saat ada gejala. Bila muncul regresi, kembali ke
   kontrol SP09 yang lolos dan isolasi commit pemicu. Tunda promosi
   jika masalah inti belum tertangani.
3. Ikuti [M7–M8](../../PLAN.md#m6m8--uji-perangkat-dan-stabilisasi) untuk
   stabilisasi. Rilis publik mengikuti [syarat rilis](../../ABI.md#syarat-rilis-publik),
   sedangkan pemindahan tooling mengikuti [keputusan promosi](../../PLAN.md#menjadikan-73-profil-utama).
   Catat ABI resmi sebagai **NOT RUN** bila belum diperiksa.
