<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Unit test manifest X6871

Jalankan dari akar repo manifest. Tes memakai berkas repo dan direktori
sementara, tanpa memerlukan hasil build kernel atau perangkat.

```bash
export TMPDIR="$HOME/tmp"
mkdir -p "$TMPDIR"
python3 -B tools/run-tests.py
```

[Workflow pemeriksaan](../.github/workflows/checks.yml) menjalankan seluruh tes
ini saat dimulai manual. Untuk satu kelompok, ganti `tests` dengan direktori
yang sesuai, misalnya `python3 -B tools/run-tests.py tests/boot`.
[Skrip ini](../tools/run-tests.py) membagi tes ke semua CPU. Keluaran hanya
ditampilkan untuk kelompok yang gagal. Batasi proses dengan `-j N`.
`python3 -B -m unittest discover -s tests` tetap dapat dipakai.

| Direktori | Cakupan |
|---|---|
| [build/](build/) | Pin, toolchain, generator Kbuild, output, GKI dan dependensi modul |
| [boot/](boot/) | Urutan dan staging modul, Single Boot, KernelSU dan cache |
| [audit/](audit/) | Paket, ABI, KCFI dan layout runqueue scheduler |
| [docs/](docs/) | Tautan Markdown, [ID, tahap dan indeks isu 7.3](docs/test_issues_73.py), [pin 7.3](docs/test_pins_73.py), pemetaan DT dan inventaris perangkat keras |

Akhiran `_73` menunjukkan profil yang diuji. Beri nama tes baru
sesuai fungsi yang diperiksa. Simpan `__init__.py` di tiap subdirektori
agar `unittest discover` menemukan tesnya.

Simulasi host yang membutuhkan salinan build `full` beserta indeksnya ada
di [`profiles/7.3/tests/`](../profiles/7.3/tests/README.md).

## Audit 7.3

| Pemeriksaan | Tes |
|---|---|
| Aturan Kbuild dari deklarasi modul | [kbuild](build/test_kbuild_73.py) |
| Bagian yang dibangun ulang, `--pin` dan perlindungan output | [output](build/test_output_73.py) |
| Cakupan KCFI Binder pada modul dan image serta validasi hash callback | [full_modules](build/test_full_modules_73.py) |
| Paket, cakupan KCFI, perbandingan simbol dan dependensi boot | [abi_package](audit/test_abi_package_73.py) |
| ABI lokal dari build aktif, daftar izin dan konsumennya | [abi_local](audit/test_abi_local_73.py) |
| Kecocokan layout `struct rq` dengan modul konsumen | [rq_layout](audit/test_rq_layout_73.py) |
| Metadata target 165SP09 dan verifier paket | [target_package](audit/test_target_package_73.py) |
| Pemeriksaan pra-instalasi baca-saja 165SP09 | [preinstall](boot/test_preinstall_73.py) |
| Pola gangguan layar, panic dan CFI pada dmesg HP | [boot_log](boot/test_boot_log.py) |
| Boot ARM64, panic, waktu habis, peringatan baru, Binder, OOM, modul, rencana muat paket, pemuat Single Boot, churn, penyimpanan RAM, pemulihan dan bisect | [qemu_arm64](boot/test_qemu_arm64_73.py) |
| Integrasi patch NoMount dan API VFS 7.3 | [nomount](build/test_nomount_73.py) |

Untuk menguji firmware, init dan pemuatan tertunda pada salinan build
`full`, ikuti [pemeriksaan host 7.3](../docs/7.3/validation/boot.md#pemeriksaan-firmware-m61).
Verifikasi ABI tetap dijalankan pada modul yang dikemas.
