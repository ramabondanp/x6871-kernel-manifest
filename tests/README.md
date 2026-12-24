<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Unit test manifest X6871

Jalankan dari akar repo manifest. Tes memakai berkas repo dan direktori
sementara, tanpa memerlukan hasil build kernel atau perangkat.
Pastikan `ccache` dan `clang` tersedia di `PATH` agar tes invalidasi cache
saat header berubah ikut berjalan. Jika salah satunya tidak ditemukan,
`unittest` menandai tes tersebut sebagai `skipped`.

**Batas saat ini:** dengan ccache 4.9.1 dari Ubuntu 24.04, tes itu gagal
karena ccache ikut menghitung direktori kerja sehingga objek M3 tidak
dipakai ulang oleh M4. Workflow belum memasang `ccache` sampai opsi
`--ccache` diperbaiki.

```bash
export TMPDIR="$HOME/tmp"
mkdir -p "$TMPDIR"
python3 -B -m unittest discover -s tests
```

[Workflow pemeriksaan](../.github/workflows/checks.yml) menjalankan seluruh tes
ini di setiap push. Untuk satu kelompok, ganti `tests` dengan direktori yang sesuai, misalnya
`python3 -B -m unittest discover -s tests/boot`.

| Direktori | Cakupan |
|---|---|
| [build/](build/) | Pin manifest, pemisahan profil, Kleaf, GKI dan dependensi modul `full` |
| [boot/](boot/) | Urutan dan staging modul, repack, Single Boot, KernelSU dan cache |
| [audit/](audit/) | Paket, ABI, KCFI, kesetaraan fitur dan layout runqueue scheduler |
| [docs/](docs/) | Tautan Markdown, [ID, tahap dan indeks isu 7.3](docs/test_issues_73.py), [pin 7.3](docs/test_pins_73.py), pemetaan DT dan inventaris perangkat keras |

Akhiran `_618` dan `_73` menunjukkan profil yang diuji. Beri nama tes baru
sesuai fungsi yang diperiksa. Simpan `__init__.py` di tiap subdirektori
agar `unittest discover` menemukan tesnya.

Simulasi host yang membutuhkan salinan build `full` beserta indeksnya ada
di [`experiment/7.3/tests/`](../experiment/7.3/tests/README.md).

## Audit 7.3

| Pemeriksaan | Tes |
|---|---|
| Pemetaan hook Rust Binder dan impor wajib tiap konsumen | [feature_parity](audit/test_feature_parity_73.py) |
| Cakupan KCFI Binder pada M3 dan M5 serta validasi hash callback | [full_modules](build/test_full_modules_73.py) |
| Paket, cakupan KCFI, perbandingan simbol dan dependensi boot (M5) | [abi_package](audit/test_abi_package_73.py) |
| ABI lokal dari build aktif (M5.4) | [abi_local](audit/test_abi_local_73.py) |
| Kecocokan layout `struct rq` dengan modul konsumen (M5.5) | [rq_layout](audit/test_rq_layout_73.py) |
| Reproduksi acuan lama dan cakupan simbol M5.3 | [historical_baseline](audit/test_historical_baseline_73.py) dan [historical_scope](audit/test_historical_scope_73.py) |
| Metadata target 165SP09 dan verifier paket | [target_package](audit/test_target_package_73.py) |
| Pemeriksaan pra-instalasi baca-saja 165SP09 | [preinstall](boot/test_preinstall_73.py) |
| Integrasi patch NoMount dan API VFS 7.3 | [nomount](build/test_nomount_73.py) |

Untuk menguji firmware, init dan pemuatan tertunda pada salinan build
`full`, ikuti [pemeriksaan host 7.3](../docs/7.3/validation/boot.md#pemeriksaan-firmware-m61).
Verifikasi ABI tetap dijalankan pada modul yang dikemas.
