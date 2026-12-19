<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Migrasi X6871 Linux 7.3 dari 155SP20 ke 165SP09

**Pengguna wajib memperbarui firmware lengkap ke 165SP09 sebelum
memasang kandidat 7.3 seri ini.** Satu-satunya target adalah Infinix GT 20
Pro X6871 dengan firmware 165SP09. Berlaku untuk Single Boot standar
dan KernelSU, termasuk build lokal. Dukungan 155SP20 berakhir untuk
seri ini. SP20 hanya menjadi pembanding historis. Jangan tambahkan
jalur kompatibilitas, build atau matriks uji SP20 untuk profil 7.3.
Profil stabil 6.18-lts tetap terpisah.

Keputusan target sudah ditetapkan. Implementasi dan uji perangkat masih
terbuka. Lihat [papan progres](#papan-progres), [status image](STATUS.md),
[isu perangkat](TRACKER.md) dan [syarat ABI](PLAN.md#abi-lokal-x6871).

## Sebelum memasang

1. Cadangkan data. Gunakan pembaruan resmi **untuk unit dan wilayah
   perangkat**. Bila 165SP09 belum tersedia untuk unit itu, tunda
   pemasangan kernel. Jangan memaksa pindah kode OP.
2. Selesaikan pembaruan dan boot Android stock sampai UI normal.
   Pastikan slot yang akan dipakai menjalankan 165SP09. Simpan image
   boot stock dari paket yang sama dan pastikan jalur pemulihan tersedia.
3. Periksa nomor build di Setelan dan cocokkan dengan identitas di bawah.
   Jika versi, model atau asal partisi meragukan, hentikan pemasangan.
   Firmware yang lebih baru perlu pemeriksaan tersendiri.
4. Gunakan hanya kandidat yang dinyatakan siap diuji di
   [STATUS.md](STATUS.md) untuk firmware dan varian tersebut. Cocokkan SHA-256. Single Boot
   mengganti `boot` saja setelah pembaruan firmware lengkap. Memasang
   `boot.img`, DTBO atau beberapa berkas firmware secara terpisah tidak
   memperbarui seluruh perangkat ke 165SP09.

Baca properti berikut dari Android stock sebelum pemasangan.

```bash
adb shell getprop ro.product.device
adb shell getprop ro.build.display.id
adb shell getprop ro.build.version.incremental
adb shell getprop ro.boot.slot_suffix
```

| Acuan | Nilai dari dump target |
|---|---|
| Produk | `Infinix-X6871` |
| Nomor build | `X6871-16.3.0.165SP09(OP007PF001AZ)` |
| Nomor incremental perangkat | `301650028` di `tr_manifest/build.prop` |
| Firmware bawaan | Android 16, XOS 16.3.0, patch keamanan 2026-11-05 |
| Kernel bawaan | `6.12.58-android16-6`, halaman 4 KiB |

Ini acuan dump untuk dikonfirmasi pada perangkat. Nilai incremental
per partisi berbeda. Jangan menyamakan nilai dari `vendor/build.prop`
dengan nomor build akhir. Nomor versi kernel, nama ROM dan akhiran
`-rama982` saja tidak mengidentifikasi firmware. Pada ROM kustom, gunakan
bukti pembaruan stock dan asal partisi vendor aktif. Jika bukti itu tidak
tersedia, tunda uji. Kode OP lain memerlukan verifikasi tersendiri.

**Pemulihan.** Jika kandidat gagal boot, pulihkan `boot` stock 165SP09
yang sesuai pada slot yang diuji. Periksa kembali Android stock sebelum
menguji perubahan berikutnya. Jika partisi dasar bercampur, pulihkan
paket resmi lengkap yang sesuai. Jangan gunakan image SP20 atau pindah
ke slot yang belum diverifikasi sebagai jalan pintas.

## Papan progres

| Tahap | Prioritas | Hasil yang harus tersedia | Status |
|---|---|---|---|
| SP09.0 | P0 | Identitas firmware, perbandingan DT dan inventaris modul | Audit statis tersedia, konfirmasi unit terbuka |
| SP09.1 | P0 | Pemeriksaan versi, metadata paket dan acuan uji baru | Direncanakan |
| SP09.2 | P0 | Build pembanding 7.3 pada firmware target dan audit boot awal | Direncanakan |
| SP09.3 | P0 | TCPC MT6375, USB-PD, suspend dan charging | Direncanakan |
| SP09.4 | P0 | DRM, sinkronisasi daya, panel dan MML | Direncanakan |
| SP09.5 | P1 | JPEG, kamera dan flash | Direncanakan |
| SP09.6 | P1 | GPU, thermal, scheduler dan DVFS | Direncanakan |
| SP09.7 | P1 | Konektivitas, penyimpanan, recovery dan paritas modul | Direncanakan |
| SP09.8 | Integrasi | Kandidat akhir, audit independen, boot dan keputusan rilis | Direncanakan |

Mulai dari SP09.0–2. Gunakan hasilnya sebagai kontrol sebelum mengubah
driver. Pisahkan SP09.3 dan SP09.4 agar penolakan suspend oleh TCPC
bisa dibedakan dari penantian DRM. SP09.5–7 dapat diperiksa terpisah
di atas kontrol yang sama. Integrasikan perubahan yang lolos satu per satu.

Tutup setiap item dengan commit dan bukti, atau keputusan mempertahankan
implementasi yang ada beserta alasannya. Catat regresi di [TRACKER.md](TRACKER.md)
dan hasil aktual per image di [STATUS.md](STATUS.md). P0 menghalangi
kandidat bila jalur inti gagal. Naikkan temuan P1 bila berdampak pada
boot, keselamatan pengisian, stabilitas atau fungsi inti.

## SP09.0 — Kunci acuan

Lihat [analisis dan indeks modul](SP09-MODULES.md) serta [hasil DTB dan DTBO](SP09-DT.md)
untuk keputusan adaptasi per temuan. Keduanya mencatat hasil pemeriksaan
statis sebelum uji perangkat.

Gunakan [tautan per subsistem](SP09-SOURCES.md#pasangan-per-subsistem)
untuk membuka modul SP20 dan SP09 beserta source port yang sesuai.
[Langkah untuk server baru](SP09-SOURCES.md#ulangi-komparasi-di-server-lain)
mengambil kedua revisi, membandingkan inventaris dan DT gabungan, lalu
memeriksa versi serta disassembly TCPC.

| Komponen | Revisi awal |
|---|---|
| [Firmware target](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871/-/tree/e0501d9ba7213807b83b3f5963156d49d2792310) | `e0501d9ba7213807b83b3f5963156d49d2792310` |
| [Pembanding historis 155SP20](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1) | `4a74bdd85d3f`, OP008PF001AZ |
| Manifest sebelum rencana | `c1fb0340118a` |
| [Common upstream](../../experiment/7.3/local_manifest-7.3.xml) | `01edf3f5566f`, Android 18, Linux 7.3.5 LTS |
| [Modul full](../../experiment/7.3/full.lock) | Device `aae55a8d79be`, vendor `25ed5c2709f4` |

Identitas SHA-256 berikut mencakup **berkas lengkap** dalam dump.
`vendor_boot/dtb.img` adalah tabel DT di dalam vendor_boot. Hash ini
tidak berlaku untuk seluruh partisi vendor_boot atau FDT setelah ekstraksi.

| Berkas | Byte | SHA-256 |
|---|---:|---|
| `vendor_boot/dtb.img` | 336930 | `4e8b1a351931595e4d38229859193cb83651d7fa1ce2012a257b6ab315501ab7` |
| `dtbo.img` | 8388608 | `c9de634f687bef28757f7ff4bdf5ce90db26ae88d2302352c31ac321c30b8f47` |

- Ekstrak satu entri FDT per tabel. Gunakan `fdtoverlay` untuk menerapkan
  75 fragmen dari revisi yang sama. Bandingkan path dan properti
  hasilnya dengan inventaris perangkat.
- Dua fragmen overlay mengubah tiga properti. Setelah digabung, 11 path
  berubah, empat node hilang dan tidak ada node baru. Perubahan terpusat
  pada MT6375, PE5, MML dan penghapusan `iommu-test-ktf1`. Status node,
  register dan interrupt tetap. Pertahankan DTB, DTBO dan bootconfig stock.
- Inventaris stock berubah dari 608 menjadi 610 berkas di empat partisi,
  atau 546 menjadi 548 modul unik. Dari modul lama, 264 memiliki byte
  instruksi berbeda. Periksa fungsi, relokasi, ABI dan konsumen sebelum
  memilih patch. Perubahan hash saja bisa berasal dari KMI dan kompilasi.
- Simpan laporan mentah di luar Git. Perbarui [pemetaan perangkat](../hardware/DT-MAPPING.md)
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
2. Pertahankan pin common, toolchain, konfigurasi dan seri patch awal
   agar pengaruh firmware dapat diisolasi. Bangun profil `full` dari
   [workspace terpisah](BUILD.md#sinkronisasi-pertama) tanpa perubahan
   perilaku driver. Gunakan direktori baru dari root workspace Repo.

   ```bash
   set -euo pipefail
   profil="$MANIFEST_ROOT/experiment/7.3"
   JOBS=4 "$profil/build-kernelsu.sh" ../lab-sp09-0 ../work-sp09-0 ../audit-sp09-0
   (cd ../work-sp09-0/M4-experimental && sha256sum -c SHA256SUMS)
   cat ../work-sp09-0/M4-experimental/.buildinfo
   ```

3. Terapkan [syarat uji perangkat](#syarat-uji-perangkat) sebelum boot.
   Cocokkan Build ID, SHA-256 dan slot. Periksa `sys.boot_completed=1`,
   `vendor.all.modules.ready=1`, penyimpanan, jaringan dan UI. Telusuri
   kegagalan simbol, CRC, probe atau firmware baru. Jangan menyamakan
   jumlah modul stock dengan jumlah modul Single Boot.
4. Periksa [jalur firmware](BUILD.md#pemeriksaan-firmware-m61), termasuk
   Goodix, haptic, konektivitas dan Mali. Tinjau ulang kebutuhan
   [patch sementara](TRACKER.md#patch-kompatibilitas-sementara) pada
   ROM yang diuji. Jangan memperluas pengecualian SELinux atau mengubah
   versi kernel yang dilaporkan ke seluruh sistem.

**Selesai bila** kontrol lulus audit dan boot pada 165SP09. Bila gagal,
isolasi penyebabnya, buat perbaikan minimum terpisah dan ulangi audit.
Catat perubahan tersebut sebelum menjadikan kontrol sebagai pembanding.

## SP09.3 — TCPC, USB-PD dan pengisian daya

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

**Selesai bila** [simulasi MT6375](BUILD.md#uji-host-mt6375-dan-suhu-kamera)
lulus setelah mencakup timer langsung, transaksi aktif, pembatalan dan
pelepasan perangkat. Pastikan referensi dan penghitung kembali seimbang.
Saat ada regresi, bedakan [penolakan suspend](TRACKER.md#penolakan-suspend-oleh-mt6375)
dari event sah. Periksa USB data, PD, OTG dan cabut-pasang setelah resume.
Hentikan uji jika port panas, arus tidak wajar atau proteksi gagal.

## SP09.4 — DRM, daya panel dan MML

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
  `ext_params` terhadap source yang dikompilasi. Gunakan [uji panel](BUILD.md#uji-host-panel-rm69220)
  untuk urutan DSI/Iris, kecerahan dan FOD. Gunakan [tracker panel](TRACKER.md#panel-rm69220)
  bila ada gejala. Tidak ada pekerjaan khusus panel X6861, CL8 atau CL9.

**Selesai bila** tidak ada penantian baru tanpa pemulihan pada jalur yang
diubah, dan setiap pelepasan resource memiliki pasangan yang sah.

## SP09.5 — JPEG, kamera dan flash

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

- Cocokkan Mali Avalon `a16w` dengan `mali_csffw.bin` SP09. Audit
  sinkronisasi MMU, migrasi halaman, antrean KCPU, ioctl dan dump CSF.
  Verifikasi fitur yang sudah tersedia sebelum port. Tinjau perubahan
  pelacakan buffer `mtk_heap_debug` terhadap konsumen memtrack.
- Keempat profil `GameThermalEngineTypeList.xml` memakai jendela PCB
  10 detik, sampel 3 detik dan callback 6 detik. Periksa profil aktif
  sebelum menilai kebijakan thermal 20/21. Biarkan kebijakan vendor
  berada di firmware. Jangan menambah zona atau mengubah batas proteksi.
- Pertahankan [integrasi D9](SCHED-DVFS-PLAN.md#integrasi-d96).
  Verifikasi topologi MT6895, policy 0/4/7, `sugov_ext`, jalur
  `pd_util2freq` dan FPSGO. Pisahkan efek compiler dari perubahan
  algoritma. Bila performa berubah, bandingkan suhu awal, beban, waktu
  frame dan frekuensi pada firmware SP09 yang sama.

**Selesai bila** ABI GPU dan konsumen termal terpetakan serta
[pemeriksaan scheduler](BUILD.md#pemeriksaan-scheduler-dan-dvfs) lulus.
Perubahan tuning memerlukan bukti regresi tersendiri.

## SP09.7 — Boot awal, penyimpanan dan konektivitas

- Bandingkan urutan RPMB, UFS, bootdevice dan blocktag pada boot normal
  serta recovery dengan graf dependensi [daftar modul 7.3](../../experiment/7.3/devices/x6871/dlkm/).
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

Jalankan pemeriksaan berikut untuk kontrol SP09.2 dan kandidat akhir.
Ulangi pemeriksaan terdampak setiap kali sumber atau paket berubah.

### Syarat uji perangkat

- Pisahkan commit per subsistem. Commit modul langsung di cabang
  `x6871-android18-7.3`. Setelah tersedia di remote, perbarui commit
  dan tree [full.lock](../../experiment/7.3/MODULES.md). Terapkan patch
  common hanya di salinan terisolasi. Simpan asal dan author upstream.
- Jalankan [uji host](BUILD.md#pemeriksaan-firmware-m61), pemeriksaan
  struktur privat, KCFI, UAPI, `modpost`, dependensi dan CRC pada modul
  yang dikemas. Pertahankan Rust Binder dan tanda tangan GKI. Tinjau
  `stgdiff` bila pin, konfigurasi atau seri common berubah. Jangan
  memasukkan modul biner stock 6.12 ke paket 7.3.
- Verifikasi kedua varian, batas boot 64 MiB, Image mentah 115 MiB,
  identitas firmware dan checksum paket. Wajib lulus audit statis dan
  [ABI lokal 8/8](BUILD.md#verifikasi-lokal-m54), lalu ulangi pada
  [build independen](BUILD.md#build-independen-m56) dengan sumber final
  yang bersih dan daftar izin yang sama. Jangan flash keluaran mentah M4.
  Setelah verifikasi, catat hash dan status siap uji perangkat secara
  terpisah untuk setiap varian sebelum menyerahkannya kepada penguji.

### Penutupan

1. Boot kandidat yang lolos pada 165SP09. Catat varian yang benar-benar
   diuji, firmware, slot, pin, Build ID, SHA-256, MD5, hasil kedua audit
   dan batas pengujian di [STATUS.md](STATUS.md). Hasil lama SP20 tidak
   meluluskan kandidat baru.
2. Bedakan kelulusan build, boot dan fungsi. Gunakan skenario subsistem
   untuk diagnosis saat ada gejala. Bila muncul regresi, kembali ke
   kontrol SP09 yang lolos dan isolasi commit pemicu. Tunda promosi
   jika masalah inti belum tertangani.
3. Ikuti [M7–M8](PLAN.md#m6m8--uji-perangkat-dan-stabilisasi) untuk
   stabilisasi. Rilis publik tetap memerlukan **8/8 ABI resmi AOSP**
   dan [keputusan promosi](PLAN.md#promosi-setelah-m8). Catat **NOT RUN**
   bila acuan resmi belum tersedia.
