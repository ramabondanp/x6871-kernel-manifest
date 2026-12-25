<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Alat manifest X6871

Gunakan [panduan build 6.18](../docs/6.18/guides/BUILD.md) untuk profil stabil
dan [skrip profil 7.3](../experiment/7.3/README.md) untuk eksperimen.

| Tujuan | Alat | Panduan |
|---|---|---|
| Memetakan DTB dan DTBO stock ke driver | [dt/generate-dt-tables.sh](dt/generate-dt-tables.sh) | [Masukan dan hasil pemetaan](../docs/hardware/DT-MAPPING.md) |
| Menyaring ulang tabel DT | [dt/dt-device-table.py](dt/dt-device-table.py) | [Filter tanpa pemindaian ulang](../docs/hardware/DT-MAPPING.md#saring-ulang-tanpa-memindai-sumber) |
| Memeriksa header dan daftar modul GKI 6.18 | [Audit header](kleaf/audit-6.18-ack-headers.py) dan [generator daftar GKI](kleaf/gen-6.18-gki-modules.py) | [Pemeliharaan Kleaf](../docs/6.18/guides/BUILD.md#konfigurasi-dan-perubahan-gki) |
| Membuat Single Boot 6.18-lts | [build-single-boot.sh](build-single-boot.sh) dan [staging](single-boot/stage-single-boot.py) | [Pengemasan dan verifikasi](../docs/6.18/guides/BUILD.md#build-single-boot) |
| Menyiapkan `vendor_boot`, `vendor_dlkm` dan `odm_dlkm` untuk 6.18 | [vendor_boot](repack/repack-vendor-boot-latest.sh), [staging recovery](repack/stage-recovery-modules.py) dan [DLKM](repack/repack-dlkm-latest.sh) | [Repack lima image](../docs/6.18/guides/BUILD.md#repack-5-image) |
| Memeriksa modul sebelum flash | [KMI/ABI](verify-kmi-abi.py), [struktur privat](check-private-structs.py) dan [callback KCFI](scan-cfi-tracepoints.py) | [Audit stabil](../docs/6.18/guides/BUILD.md#verifikasi-sebelum-flash) dan [audit lokal 7.3](../docs/7.3/build/audit.md#verifikasi-lokal-m54) |

## Pemeliharaan

- Edit skrip di [dt/](dt/), [kleaf/](kleaf/) atau [repack/](repack/).
  Symlink relatif di akar `tools/` mempertahankan perintah lama.
- [module_list.py](module_list.py) menangani daftar modul lintas profil.
  Pertahankan urutan entri dan [uji hasil ekspansi](../docs/6.18/guides/BUILD.md#uji-urutan-daftar-modul-x6871).
- Jalankan [unit test](../tests/README.md) dengan [run-tests.py](run-tests.py) dan periksa
  tautan dengan [check-doc-links.py](check-doc-links.py).
