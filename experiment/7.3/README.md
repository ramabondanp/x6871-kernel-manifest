<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Eksperimen Single Boot X6871 untuk Linux 7.3

Direktori ini menyimpan profil build, patch terisolasi, packer, dan verifier
untuk eksperimen X6871 di atas `kernel/common` cabang `android18-7.3-lts`
(manifest dasar tetap `common-android18-7.3`) tanpa mengubah jalur stabil
[`6.18-lts`](../../docs/guides/BUILD.md).

- **Status uji terkini & hash image rujukan:** [`docs/7.3/STATUS.md`](../../docs/7.3/STATUS.md)
- **Isu aktif, patch kompatibilitas, & *known limitation*:** [`docs/7.3/TRACKER.md`](../../docs/7.3/TRACKER.md)
- **Panduan build & verifikasi lokal 8/8:** [`docs/7.3/BUILD.md`](../../docs/7.3/BUILD.md)
- **Rencana M0–M8 & kebijakan ABI lokal:** [`docs/7.3/PLAN.md`](../../docs/7.3/PLAN.md)
- **Alur sumber modul (`full.lock`):** [`MODULES.md`](MODULES.md)

## Perintah cepat (profil `full` + Single Boot)

Setelah [sinkronisasi workspace](../../docs/7.3/BUILD.md#sinkronisasi-pertama),
jalankan dari root workspace 7.3 dengan `MANIFEST_ROOT` menunjuk ke checkout
manifest:

```bash
set -euo pipefail
profil="$MANIFEST_ROOT/experiment/7.3"
lab=../full-73
work=../single-73
audit=../audit-local-73
# Sesuaikan dengan jumlah CPU; build D3 memakai 24 di mesin 96 vCPU.
export JOBS=24

# 1. Siapkan salinan terisolasi common + modul full.lock
"$profil/prepare-full.sh" "$lab"

# 2. Bangun GKI eksperimen, modul in-tree MGK, dan modul OOT X6871
for tahap in gki prepare objects in-tree link runtime; do
    "$profil/build-full.sh" "$lab" "$tahap"
done

# 3. Kemas Single Boot 64 MiB
"$profil/tools/build-single-boot.sh" --experimental "$lab" "$work"

# 4. Verifikasi ABI lokal 8/8 terhadap ABI build full terbaru
"$profil/tools/audit-m5.sh" --local "$lab" "$work" "$audit"
# Saat pin/konfigurasi/seri patch common berubah, sertakan candidate.stg build
# sebelumnya untuk diagnostik stgdiff: ... "$audit" ../audit-lama/candidate.stg
```

Untuk [iterasi KernelSU dengan cache](../../docs/7.3/BUILD.md#iterasi-single-boot-kernelsu-73),
gunakan [`tools/build-kernelsu.sh`](tools/build-kernelsu.sh) sejak build
pertama. Jalankan dari root Repo dengan lab dan work tersendiri.

```bash
JOBS=4 "$profil/tools/build-kernelsu.sh" --incremental --development \
    ../lab-lts ../work-lts ../audit-01
```

Pada iterasi berikutnya, pakai lab dan work yang sama serta direktori
audit baru. Jalur ini mengemas kedua varian, menjalankan audit M3 sekali
di dalam M4 dan memeriksa ABI lokal 8/8.

Untuk profil pembanding `minimal` (M1–M2 via `build.sh gki/analyze/objects`),
lihat arsip prosedur di
[`docs/archive/7.3/BUILD-MILESTONES.md`](../../docs/archive/7.3/BUILD-MILESTONES.md).

Catatan clean build: `audit` tidak mewajibkan GKI `stock`; menjalankan
`build.sh gki` sekali akan menambahkan laporan selisih ekspor `stock` vs `full`.
`audit-m5.sh` otomatis memanggil `build.sh stg` bila `stg`/`stgdiff` belum ada,
dan `build-single-boot.sh` tidak lagi mewajibkan `ABI_PROVISIONAL` (opsional
untuk pembanding diagnostik Gerrit PS6).

Catatan pengujian: unit test Python lintas profil berada di
[`tests/`](../../tests/) pada root repo manifest dan dijalankan dari root
dengan `python3 -B -m unittest discover -s tests`. Direktori [`tests/`](tests/)
di sini berisi pemeriksaan host (firmware, init, defer) yang membutuhkan
salinan build `full`; lihat
[`BUILD.md`](../../docs/7.3/BUILD.md#pemeriksaan-firmware-m61).

## Susunan direktori

| Berkas / Direktori | Fungsi |
|---|---|
| [`local_manifest-7.3.xml`](local_manifest-7.3.xml), [`sparse-clang.xml`](sparse-clang.xml) | Kunci 52 proyek AOSP/OOT dan opsi checkout Clang hemat ruang. |
| [`full.lock`](full.lock), [`MODULES.md`](MODULES.md) | Pin SHA commit & tree repo modul device/vendor untuk profil `full`. |
| [`profile.env`](profile.env) | Variabel profil 7.3 (target, overlay, output, dan helper validasi modul). |
| [`prepare-full.sh`](prepare-full.sh), [`build-full.sh`](build-full.sh) | Penyiapan salinan terisolasi dan build penuh GKI + MGK + OOT. |
| [`build.sh`](build.sh), [`setup.sh`](setup.sh) | Jalur pembanding M1–M2 (`stock`/`minimal`), setup salinan aturan MGK, dan `build.sh stg` untuk biner `stg`/`stgdiff`. |
| [`tools/`](tools/) | Packer Single Boot (`build-single-boot.sh`, `relink.sh`, `stage.py`, `pack.py`, `finish.sh`; mendukung `--with-kernelsu` / `--kernelsu-ramdisk`), verifier Single Boot/lokal (`verify-single-boot.py`, `audit-m5.sh`, `verify-m5.py`), verifier GKI/full/manifest (`verify-manifest.py`, `verify-gki.py`, `verify-full.py`, `objects.py`), pemeriksaan per subsistem (`check-scheduler.sh`, `check-task-turbo.sh`, `check-binder.sh`, `check-rq-layout.py`, `compare-uapi.py`, `verify-feature-parity.py`), dan alat historis M5.2/M5.3 (`check-m5-baseline.py`, `review-m53.py`). |
| [`ramdisk/`](ramdisk/) | Ramdisk LZ4 KernelSU 7.3 (`kernelsu-ramdisk-7.3.lz4`) dan `SHA256SUMS` untuk varian `boot-single-7.3-experimental-rama982-kernelsu.img`. |
| [`patches/`](patches/) | Patch aturan MGK, [seri integrasi `common-7.3`](patches/common-7.3/series) (11 patch), dan [seri `single-boot`](patches/single-boot/README.md) (3 patch). |
| [`abi/x6871/`](abi/x6871/), [`abi-m5.sha256`](abi-m5.sha256) | Allowlist impor `vmlinux` non-KMI X6871 yang ditinjau (`x6871.raw`, `consumers.tsv`, checksum di Git); `abi-m5.sha256` adalah checksum historis reproduksi M5.2/M5.3. |
| [`devices/x6871/dlkm/`](devices/x6871/dlkm/) | Overlay daftar modul X6871 untuk profil `full` dan pembanding `minimal`. |
| [`tests/`](tests/) | Skrip pemeriksaan host firmware/init/defer yang membutuhkan salinan build `full`; unit test Python lintas profil ada di [`tests/`](../../tests/) root repo. |

## Pembagian tanggung jawab

| Komponen | Pembagian tanggung jawab |
|---|---|
| Manifest dan profil | XML mengunci revisi proyek. `profile.env` dan `full.lock` menyatukan target, label Kleaf, dan pin modul profil `full`. |
| Setup, build, dan patch | Jaga checkout utama `common` tetap bersih. Terapkan patch integrasi `common-7.3` dan lapisan `single-boot` hanya pada salinan terisolasi. |
| Perangkat | Warisi [profil X6871](../../devices/x6871/device.env) dan daftar modul berlapis; simpan hanya selisih 7.3 di `devices/x6871/` dalam direktori ini. |
| Packer dan verifier | Pisahkan jalur 7.3 dari 6.18. Bedakan verifikasi lokal 8/8 (`--local`), pembanding diagnostik Gerrit PS6, dan ABI resmi AOSP (wajib 8/8 untuk rilis). |
| Alat bersama | Gunakan [`module_list.py`](../../tools/module_list.py), [`check-private-structs.py`](../../tools/check-private-structs.py), dan [`scan-cfi-tracepoints.py`](../../tools/scan-cfi-tracepoints.py) dari root, serta jalankan regresi 6.18 + 7.3 lewat `tests/`. |

## Ruang kerja terpisah

Tempatkan ruang kerja 7.3 di luar checkout manifest dan terpisah penuh dari
6.18 (prebuilt, cache Bazel, staging, `--work-dir`, dan artefak image):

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

Nama image eksperimen adalah `boot-single-7.3-experimental-rama982.img`.
Selalu cocokkan SHA-256 dengan [`docs/7.3/STATUS.md`](../../docs/7.3/STATUS.md).
Uji perangkat eksperimental memerlukan audit statis dan **8/8 lokal**; rilis
publik tetap memerlukan **8/8 ABI resmi AOSP** setelah KMI 1 tersedia.
