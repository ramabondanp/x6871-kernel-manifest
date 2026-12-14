<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Eksperimen Single Boot X6871 untuk Linux 7.3

**M6.2 — [Boot pertama Android & sentuhan TWRP](../../docs/7.3/STATUS.md#boot-pertama-android-dan-sentuhan-twrp-m62).**
Image Single Boot `7.3.1` (`aaa7012`, 8/8 ABI lokal via relink
inkremental) berhasil boot penuh ke Android 17 dan sentuhan TWRP aktif
setelah menambahkan [seri kompatibilitas Single Boot](patches/single-boot/README.md)
(`netbpfload-uname-compat.patch`, `selinux-firmware-load-compat.patch`)
di atas [patch daftar direktori firmware](patches/common-7.3/FIRMWARE-PATHS.md).
Uji subsistem menyeluruh M7–M8 dan build independen bersih masih terbuka.

**M6.1 — [Firmware recovery](../../docs/7.3/STATUS.md#firmware-recovery-m61).**
Log recovery 7.3.1 menunjukkan probe GT9916 berhasil lalu gagal
memuat firmware. [Dua patch](patches/common-7.3/FIRMWARE-PATHS.md)
menambahkan dukungan daftar direktori ODM dan vendor.

**M5 — [Verifikasi ABI lokal 7.3.1](../../docs/7.3/PLAN.md#abi-lokal-x6871).**
[Kandidat M5.5](../../docs/7.3/STATUS.md#kandidat-m55) dan
[build independen M5.6](../../docs/7.3/STATUS.md#build-independen-m56)
lulus 8/8 lokal. [Hasil PS6](../../docs/7.3/STATUS.md#audit-sementara-m5)
6/8 hanya digunakan untuk diagnosis dan tidak menghambat M5.

**M4 — [Single Boot eksperimen](../../docs/7.3/BUILD.md#single-boot-eksperimen-m4).**
[Hasil lokal](../../docs/7.3/STATUS.md#single-boot-m4) lulus. ABI resmi
**NOT RUN**. Jangan flash atau merilis image.

**M2 — GKI arm64 dan kompilasi objek X6871.** Setelah [sinkronisasi](../../docs/7.3/BUILD.md),
jalankan dari root workspace 7.3 dengan `MANIFEST_ROOT` menunjuk ke
checkout manifest.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/build.sh" gki
"$profil/build.sh" analyze
"$profil/build.sh" objects
```

Ketiga mode menjalankan [setup](setup.sh). Mode `analyze` memeriksa
target perangkat dengan `--nobuild`. Mode `objects` memakai hasil M1
dan mengompilasi driver sampai `modules.order` sebelum `modpost`.
Lihat [hasil M1 dan M2](../../docs/7.3/STATUS.md) dan [panduan stabil 6.18](../../docs/guides/BUILD.md).

Lihat [keputusan cabang dan urutan kerja](../../docs/7.3/PLAN.md) serta
[audit terhadap kernel/common](../../docs/7.3/PORTING-ANALYSIS.md).

## Susunan profil

| Berkas M0–M2 | Fungsi |
|---|---|
| [local_manifest-7.3.xml](local_manifest-7.3.xml), [sparse-clang.xml](sparse-clang.xml) | Kunci 52 proyek dan batasi checkout Clang bila diperlukan. |
| [verify-manifest.py](verify-manifest.py) | Cocokkan manifest dan HEAD dengan pin. |
| [profile.env](profile.env), [build.sh](build.sh) | Tentukan label, overlay X6871, output dan mode build. |
| [setup.sh](setup.sh), [patches/](patches/) | Siapkan salinan aturan Motorola di workspace MGK terpisah. |
| [verify-gki.py](verify-gki.py) | Periksa biner, daftar produksi dan KUnit, lalu rekam checksum. |
| [objects.py](objects.py) | Siapkan aturan DDK dan cocokkan objek AArch64 dengan daftar X6871. |
| [Overlay X6871](devices/x6871/dlkm/) | Selaraskan staging dan daftar muat untuk profil minimum. |

### Pembagian tanggung jawab

| Komponen | Pembagian tanggung jawab |
|---|---|
| Manifest dan profil | XML mengunci revisi proyek. `profile.env` menyatukan pilihan target, label Kleaf dan lokasi hasil build untuk skrip 7.3. |
| Setup, build dan patch | Gunakan skrip dan patch khusus 7.3. Jaga checkout utama `common` tetap bersih. Terapkan patch [integrasi M3](../../docs/7.3/PLAN.md#m3--selesaikan-dependensi-scheduler-dan-binder) dan pengemasan hanya pada salinan terisolasi sesuai revisi yang dikunci. |
| Perangkat | Warisi [profil X6871](../../devices/x6871/device.env) dan daftar modul berlapis. Simpan hanya perbedaan 7.3 di `devices/x6871/` dalam direktori eksperimen. |
| Packer dan verifier | Pisahkan jalur 7.3 selama adaptasi. Tolak staging dari versi lain dan bedakan pemeriksaan M4, verifikasi lokal M5, pembanding Gerrit dan ABI resmi. |
| Alat bersama | Gunakan [parser daftar modul](../../tools/module_list.py), [audit struct privat](../../tools/check-private-structs.py) dan [pemindai CFI](../../tools/scan-cfi-tracepoints.py) dari root. Tambahkan kasus 7.3 ke [tes bersama](../../tests/) dan jalankan juga regresi 6.18. |

## Arah pengembangan M3

[Rencana M3.0–M3.6](../../docs/7.3/PLAN.md#tahapan-m3) menetapkan
`full` sebagai target utama. Gunakan `stock` untuk referensi AOSP dan
`minimal` sebagai pembanding modul. [Profil dan seri patch](../../docs/7.3/BUILD.md#profil-build-m3)
dapat disiapkan dengan `prepare-full.sh`. [Sumber modul](MODULES.md)
mengikuti commit langsung pada repo device dan vendor. Hanya salinan
`common` yang menerima patch integrasi kernel.

## Overlay modul minimum

Overlay ini tetap menjadi pembanding dan jalur cadangan. Profil lengkap
M3 memakai [daftar vendor](devices/x6871/dlkm/vendor_dlkm/full/)
dan [daftar ODM](devices/x6871/dlkm/odm_dlkm/full/) untuk memulihkan
Task Turbo, VIP Engine, helper codec dan Hiber. Modul GT9886 tetap
dikompilasi di graf DDK. X6871 memakai GT9916 dan menyediakan simbol
TUI melalui `tui-common`, sehingga staging penuh mengecualikan GT9886.
Lihat
[build M3.5](../../docs/7.3/BUILD.md#integrasi-m35).

Aturan `@include` dalam [daftar vendor](devices/x6871/dlkm/vendor_dlkm/modules.txt)
dan [daftar ODM](devices/x6871/dlkm/odm_dlkm/modules.txt) memakai jalur
relatif terhadap berkas pemanggil. Kedua partisi memiliki overlay
`modules.txt` dan `modules.load`. Entri lain mempertahankan urutan 6.18.

- Vendor melepas `task_turbo`, `vip_engine` dan `mtk-vcodec-sys-api`.
  ODM melepas `hiber`. [Status M2](../../docs/7.3/STATUS.md#modul-yang-ditunda)
  mencatat dampaknya terhadap konsumen.
- Ambil `cfg80211`, `mac80211`, `zram` dan `zsmalloc` dari GKI 7.3
  bertanda tangan. Pertahankan `cfg80211.ko` sebagai penentu fase
  pasca-vendor serta `incrementalfs.ko` sebelum diperlukan userspace.
- Untuk tahap awal, fase kedua dan on-demand, gunakan daftar dasar
  [X6871](../../devices/x6871/). M4 memakai daftar profil lengkap.

## Ruang kerja dan pemanggilan skrip

Tempatkan kedua ruang kerja di luar checkout manifest. Pisahkan juga
prebuilt, cache Bazel, staging, `--work-dir`, receipt dan hasil pengemasan.
Simpan source kernel, log, image dan artefak build di luar Git manifest.

```text
x6871-6.18/ws/
└── out_bazel_6.18_lts/
x6871-7.3/ws/
├── common/
├── kernel_device_modules-7.3/
├── vendor/mediatek/kernel_modules/
├── build/
├── prebuilts/
└── out_bazel_7.3/
```

Nama image eksperimen adalah
`boot-single-7.3-experimental-rama982.img`. Cocokkan SHA-256 dengan
[status kandidat](../../docs/7.3/STATUS.md) agar tidak tertukar dengan paket lama.
Uji perangkat eksperimental memerlukan audit statis dan **8/8 lokal**
pada kandidat final serta build independen di M5.6. Rilis memerlukan
**8/8 resmi**. [ABI sementara dari Gerrit](../../docs/7.3/STATUS.md#abi-sementara-aosp)
dapat dipakai untuk analisis. Catat pemeriksaan resmi sebagai **NOT RUN**
selama pin GKI belum memuat `abi.stg` yang sesuai.
