<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Alat manifest X6871

Skrip build 7.3 ada di [profil 7.3](../profiles/7.3/README.md). Direktori
ini berisi alat umum dan bagian yang dipakai profil. Alat khusus 6.18
tersedia di [commit `257808676f48`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/257808676f48c0ecb1ee1e7bd3e106faeb567581).

| Tujuan | Alat | Panduan |
|---|---|---|
| Memetakan DTB dan DTBO stock ke driver | [dt/generate-dt-tables.sh](dt/generate-dt-tables.sh) | [Masukan dan hasil pemetaan](../docs/hardware/DT-MAPPING.md) |
| Menyaring ulang tabel DT | [dt/dt-device-table.py](dt/dt-device-table.py) | [Filter tanpa pemindaian ulang](../docs/hardware/DT-MAPPING.md#saring-ulang-tanpa-memindai-sumber) |
| Membangun pemicu loader Single Boot | [single-boot/](single-boot/), dipanggil skrip 7.3 | [Relink dan isi paket](../docs/7.3/build/single-boot.md) |
| Memeriksa modul sebelum flash | [Struktur privat](check-private-structs.py) dan [callback KCFI](scan_cfi_tracepoints.py) | [Audit lokal 7.3](../docs/7.3/build/audit.md#verifikasi-abi-lokal) |
| Mencari gangguan layar dan kegagalan kernel di log HP | [check-boot-log.py](check-boot-log.py) | [Periksa log boot](../docs/7.3/validation/boot.md#periksa-log-boot) |

## Pemeliharaan

- Edit skrip di [dt/](dt/). Symlink relatif di akar `tools/`
  mempertahankan perintah lama.
- [module_list.py](module_list.py) menangani daftar modul lintas profil.
  Pertahankan urutan entri dan [uji hasil ekspansi](../tests/boot/test_module_order.py).
- Jalankan [unit test](../tests/README.md) dengan [run-tests.py](run-tests.py) dan periksa
  tautan dengan [check-doc-links.py](check-doc-links.py).
- [module_abi.py](module_abi.py) hanya berisi fungsi pembaca modul
  untuk verifier 7.3. Jalankan tes 7.3 setelah mengubahnya, `module_list.py`
  atau `single-boot/`.
