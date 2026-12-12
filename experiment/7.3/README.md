<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Eksperimen Single Boot X6871 untuk Linux 7.3

**M1 — GKI arm64 dan analisis X6871.** Setelah [sinkronisasi](../../docs/7.3/BUILD.md),
jalankan dari root workspace 7.3 dengan `MANIFEST_ROOT` menunjuk ke
checkout manifest.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/build.sh" gki
"$profil/build.sh" analyze
```

Kedua mode menjalankan [setup](setup.sh). Mode `analyze` memeriksa
target perangkat dengan `--nobuild`. Kompilasi driver menyusul di M2.
Lihat [hasil M1](../../docs/7.3/STATUS.md) dan [panduan stabil 6.18](../../docs/guides/BUILD.md).

Lihat [keputusan cabang dan urutan kerja](../../docs/7.3/PLAN.md) serta
[audit terhadap kernel/common](../../docs/7.3/PORTING-ANALYSIS.md).

## Susunan profil

| Berkas M0–M1 | Fungsi |
|---|---|
| [local_manifest-7.3.xml](local_manifest-7.3.xml), [sparse-clang.xml](sparse-clang.xml) | Kunci 52 proyek dan batasi checkout Clang bila diperlukan. |
| [verify-manifest.py](verify-manifest.py) | Cocokkan manifest dan HEAD dengan pin. |
| [profile.env](profile.env), [build.sh](build.sh) | Tentukan label, overlay X6871, output dan mode build. |
| [setup.sh](setup.sh), [patches/](patches/) | Siapkan salinan aturan Motorola di workspace MGK terpisah. |
| [verify-gki.py](verify-gki.py) | Periksa biner, daftar produksi dan KUnit, lalu rekam checksum. |

### Tahap selanjutnya

| Komponen | Pembagian tanggung jawab |
|---|---|
| Manifest dan profil | XML mengunci revisi proyek. `profile.env` menyatukan pilihan target, label Kleaf dan lokasi hasil build untuk skrip 7.3. |
| Setup, build dan patch | Gunakan skrip dan patch khusus 7.3. Jaga checkout utama `common` tetap bersih. Terapkan patch pengemasan hanya pada salinan terisolasi sesuai revisi yang dikunci. |
| Perangkat | Warisi [profil X6871](../../devices/x6871/device.env) dan daftar modul berlapis. Simpan hanya perbedaan 7.3 di `devices/x6871/` dalam direktori eksperimen. |
| Packer dan verifier | Pisahkan jalur 7.3 selama adaptasi. Tolak staging dari versi lain dan bedakan verifikasi eksperimen M4 dari verifikasi resmi M5. |
| Alat bersama | Gunakan [parser daftar modul](../../tools/module_list.py), [audit struct privat](../../tools/check-private-structs.py) dan [pemindai CFI](../../tools/scan-cfi-tracepoints.py) dari root. Tambahkan kasus 7.3 ke [tes bersama](../../tests/) dan jalankan juga regresi 6.18. |

## Contoh overlay modul minimum

Contoh untuk `experiment/7.3/devices/x6871/dlkm/vendor_dlkm/modules.txt`.
Parser menghitung jalur `@include` relatif terhadap berkas pemanggil.

```text
@include ../../../../../../devices/x6871/dlkm/vendor_dlkm/modules.txt
-task_turbo.ko
-vip_engine.ko
-cfg80211.ko
-mac80211.ko
```

Untuk `experiment/7.3/devices/x6871/dlkm/odm_dlkm/modules.txt` gunakan
daftar ODM sebagai dasar.

```text
@include ../../../../../../devices/x6871/dlkm/odm_dlkm/modules.txt
-hiber.ko
-zram.ko
-zsmalloc.ko
```

Selaraskan pula `modules.load`, target Bazel, `ko_deps` dan konsumen
modul opsional. Ambil `cfg80211`, `mac80211`, `zram` dan `zsmalloc`
bertanda tangan dari GKI 7.3. Pertahankan `cfg80211.ko` sebagai penentu
fase pasca-vendor. Pastikan `incrementalfs.ko` bertanda tangan ikut
dimuat sebelum diperlukan userspace.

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

Nama image eksperimen yang direncanakan adalah
`boot-single-7.3-experimental-rama982.img`. **Jangan flash artefak M4.**
Uji perangkat memerlukan audit statis dan hasil ABI resmi **8/8 PASS**
pada set final di M5. Catat pemeriksaan ABI sebagai **NOT RUN** jika
`abi.stg` yang sesuai belum ada.
