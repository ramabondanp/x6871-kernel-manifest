<!-- SPDX-License-Identifier: GPL-2.0-only -->

# CI, server sementara dan ekspor 7.3

[Jalur utama](README.md) · [Single Boot](single-boot.md) · [Audit](audit.md)

## Pemeriksaan manifest

[Workflow pemeriksaan](../../../.github/workflows/checks.yml) hanya berjalan
jika dimulai manual dari tab Actions. Workflow memeriksa tautan dokumentasi
dan menjalankan [unit test manifest](../../../tests/README.md), tanpa membangun
kernel. Jalankan pemeriksaan yang sama sebelum push:

```bash
python3 tools/check-doc-links.py
python3 -B tools/run-tests.py
```

## GitHub Actions

Buka **Actions → X6871 Single Boot → Run workflow** setelah
[workflow](../../../.github/workflows/build-x6871.yml) tersedia di cabang
default. Pilih cabang manifest dan profil. Bawaannya `7.3`, sedangkan
`mainline` membangun [eksperimen 7.4](../../mainline/README.md). Workflow
hanya berjalan manual dan memakai runner GitHub Ubuntu 24.04 sementara.

Runner menjalankan audit lokal ELF tanpa membuat dump STG. Perbandingan
tipe lintas versi tersedia melalui [diagnostik manual](audit.md#diagnostik-stg).
Setelah audit ABI lokal 8/8 lulus, workflow mengunggah dua artefak ZIP
terpisah dengan kompresi level 9. Nama artefak mengikuti nama image di
dalamnya. GitHub menambahkan `.zip` saat diunduh.

- Standar — `boot-x6871-rama982-<versi>-<YYYYMMDD-HHMM>.img.zip`
- KernelSU — `boot-x6871-rama982-<versi>-<YYYYMMDD-HHMM>-ksu.img.zip`

Ekstrak ZIP dan cocokkan SHA-256 image dengan ringkasan run. Hasil ini belum
membuktikan boot di perangkat atau kesesuaian firmware yang terpasang.

Opsi `qemu` nonaktif secara bawaan. Aktifkan untuk menjalankan uji
[stres](../validation/qemu.md#stress) dan
[muat modul](../validation/qemu.md#modules) setelah unggahan kedua image.
Kedua uji tetap dijalankan walau yang pertama gagal. Peringatan baru
menggagalkan workflow. Artefak `qemu-arm64` berisi konsol serial dan
laporan JSON tiap mode, termasuk saat tes gagal. Periksa status akhir
sebelum menilai hasil.

## Server sementara

Pasang [dependensi](README.md#menyiapkan-workspace) lebih dulu, lalu
jalankan dari root manifest. Sediakan sekitar
[**25 GiB ruang kosong**](#pemakaian-disk).

```bash
set -euo pipefail
export MANIFEST_ROOT="$PWD"
profil="$MANIFEST_ROOT/profiles/7.3"
"$profil/sync.sh" ../x6871-7.3
cd ../x6871-7.3/ws
"$profil/build.sh"
```

[Pengatur job](../../../profiles/7.3/tools/build/resources.py) memakai CPU
affinity, kuota cgroup dan nilai terkecil antara RAM host dan batas cgroup.
Pada mesin dengan paling banyak empat CPU atau RAM sampai 9 GiB, job
dibatasi menurut RAM. Pada host lain semua CPU efektif dipakai sampai
32 job. `--low-resource` menerapkan batas mesin kecil pada host besar.

| RAM pada mesin kecil | Job maksimum |
|---|---:|
| Di bawah 3,5 GiB | 1 |
| 3,5 sampai 5,5 GiB | 2 |
| 5,5 sampai 7 GiB | 3 |
| 7 GiB atau lebih | 4 |

`JOBS` mengesampingkan pilihan otomatis dan juga mengatur Zstd serta
verifikasi paket. Jika kehabisan memori saat menautkan `vmlinux`, mulai
dengan `JOBS=2`. Skrip tidak mengubah swap server.

### Pemakaian disk

Diukur pada 1 Januari 2027 di container Ubuntu 24.04 kosong dengan profil
`mainline`, 4 CPU dan RAM 16 GiB. Pemakaian puncak **17,3 GiB**.

| Bagian | Ukuran |
|---|---:|
| Sumber common, device dan vendor | 3,0 GiB |
| Toolchain | 1,1 GiB |
| `out/lab` | 9,6 GiB |
| `out/work` | 3,5 GiB |

Anjuran 25 GiB memberi ruang untuk paket sistem dan ekspor image.
Sinkronisasi memakan 4 menit dan build pertama 20 menit. `sync.sh` sudah
memakai `--depth=1` untuk ketiga repo sumber. Profil 7.3 belum diukur di
container. Output 7.3 pada mesin kerja sekitar 14 GiB.

## Ekspor image boot

Setelah memenuhi [syarat uji lokal atau final](../ABI.md#abi-lokal-x6871), ekspor
salinan untuk diunduh ke direktori di luar paket. Perintah ini
memeriksa audit lokal 8/8 dan kecocokan SHA-256 daftar isi paket.
Catat jenis verifikasi dan hash setiap varian di [status](../STATUS.md).
Variabel `profil`, `work` dan `audit` mengacu pada build yang sama.
Siapkan seperti di [alur utama](README.md#iterasi-single-boot-kernelsu-73)
atau tetapkan langsung:

```bash
profil="$MANIFEST_ROOT/profiles/7.3"
out="${out:-../out-7.3}"
work="$out/work"
audit="$out/audit"
```

```bash
python3 "$profil/tools/image/export_boot.py" "$work" "$audit" ../unduhan
```

Sertakan SHA-256 lengkap yang dicetak untuk setiap salinan. Contoh nama
untuk kernel 7.3.5 yang dikemas pada 20 Desember 2026 pukul 16.41 WIB:

- `boot-x6871-rama982-7.3.5-20261220-1641.img`
- `boot-x6871-rama982-7.3.5-20261220-1641-ksu.img`

Versi berasal dari `kernel_release` dan waktu dari `packed_utc` di
`.buildinfo`. Nama berkas memakai WIB, sedangkan `.buildinfo` tetap UTC.
Salinan yang diekspor sebelum 25 Desember 2026 pukul 10.00 WIB masih
memakai UTC pada namanya. Jalankan ulang audit lokal setelah pengemasan
ulang. Paket lama tanpa waktu pengemasan perlu dikemas dan diaudit ulang.

Ekspor ulang dengan isi sama memakai nama yang sama. Jika nama sudah
dipakai untuk isi berbeda, skrip menambahkan delapan digit heksadesimal
awal SHA-256 sebelum `.img`. Paket di `work/dist` tidak berubah.
