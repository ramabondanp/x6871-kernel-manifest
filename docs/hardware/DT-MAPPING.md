<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Memetakan DTB dan DTBO X6871

[Generator](../../tools/dt/generate-dt-tables.sh) membandingkan satu build
dengan firmware bawaan. Hasilnya ditulis ke direktori baru di `$TMPDIR`.
Gunakan [inventaris lengkap](DEVICES-FULL.md) untuk mencari path node
dan [ringkasan papan](DEVICES-OVERLAY.md) untuk menelusuri fragmen.

## Acuan firmware

Path dan status pada inventaris mengacu ke
[dump X6871 SP20 di revisi `4a74bdd85d3f`](https://gitlab.com/rama-firmware-dumps/infinix/Infinix-X6871_old/-/tree/4a74bdd85d3fb6ab18e4d85700d62c9dde5a81f1).
Untuk 7.3 seri 165SP09, lihat [pasangan dump dan cara menggabungkan DT](../7.3/firmware/165SP09/SOURCES.md).
Gunakan DTB dasar, overlay dan modul stock dari **satu revisi**.
Simpan dump serta hasil analisis di luar repo manifest.

| Bahan | Lokasi di dump SP20 |
|---|---|
| DTB dasar dan DTS | `vendor_bootimg/01_dtbdump_MT6895.dtb` dan `vendor_bootdts/01_dtbdump_MT6895.dts` |
| DTBO dan DTS | `dtbo/01_dtbdump_fragment@0.dtb` dan `dtbodts/01_dtbdump_fragment@0.dts` |
| Modul stock | `vendor_boot/ramdisk/lib/modules` dan `lib/modules` di setiap partisi DLKM |

## Jalankan generator

Gunakan Bash, Python 3.10 atau lebih baru dan `strings` dari binutils.
Jalankan dari akar manifest. Atur `dump` ke checkout firmware, `ws` ke
tree yang dipakai membangun modul dan `work` ke direktori kerja Single Boot.
Pilih satu profil. Untuk 7.3, gunakan salinan sumber `full` yang sesuai
dengan staging. Untuk 6.18, gunakan workspace Kleaf dari build
[commit `257808676f48`](https://github.com/ramabondanp/x6871-kernel-manifest/tree/257808676f48c0ecb1ee1e7bd3e106faeb567581).

```bash
export TMPDIR="$HOME/tmp"
versi=7.3
: "${dump:?tentukan direktori dump}" "${ws:?tentukan sumber build}" "${work:?tentukan hasil Single Boot}"
hasil=$(./tools/dt/generate-dt-tables.sh \
  --base "$dump/vendor_bootdts/01_dtbdump_MT6895.dts" \
  --overlay "$dump/dtbodts/01_dtbdump_fragment@0.dts" \
  --tree "$ws/common" \
  --tree "$ws/kernel_device_modules-$versi" \
  --tree "$ws/vendor/mediatek/kernel_modules" \
  --src-dir "$work/stage/rd/lib/modules" \
  --stock-dir "$dump/vendor_boot/ramdisk/lib/modules" \
  --stock-dir "$dump/vendor_dlkm/lib/modules" \
  --stock-dir "$dump/odm_dlkm/lib/modules" \
  --stock-dir "$dump/system_dlkm/lib/modules") &&
printf 'Hasil pemetaan di %s\n' "$hasil"
```

Untuk repack lima image, ganti `--src-dir` dengan satu opsi per direktori
modul yang dikemas. Sertakan `system_dlkm` dari GKI pasangannya. Pencarian
`.ko` mencakup subdirektori. Hindari induk yang memuat beberapa rilis.

## Baca hasil

| Berkas | Cakupan |
|---|---|
| `all.md` | Semua node dengan `compatible`, termasuk yang dinonaktifkan. Kolom terakhir memuat status efektif. |
| `active.md` | Hanya node dengan status efektif `okay` atau `ok`. |
| `overlay.md` | Node overlay yang lolos filter dan penanda kemunculan `compatible` di DTB dasar. |
| `base.tsv`, `overlay.tsv`, `nodes.tsv` | Path asli, daftar `compatible`, status efektif dan nama DTS. |
| `aliases.tsv`, `sources.txt`, `dtsi.txt`, `modules.tsv` | Bukti alias modul, referensi sumber dan pemetaan nama modul. |

Tanpa `status`, node mewarisi status induk atau `okay` di akar. Induk
yang dinonaktifkan juga menonaktifkan turunannya. Parser membaca DTB dan
fragmen secara terpisah. Untuk memastikan keadaan sesudah overlay
diterapkan, periksa DT gabungan dan hasil probe pada perangkat.

Periksa [arti kolom Asal](DEVICES.md#ringkasan). Telusuri `MISMATCH` dan
`tidak ada` lewat alias `of:`, tabel `of_match`, driver induk dan aturan
build. Indeks sumber memakai pencocokan nama berkas dan bisa melewatkan
modul gabungan seperti Iris. Pertahankan koreksi manual saat memperbarui
inventaris. Catat hasil uji perangkat di `STATUS.md` profil terkait.

## Saring ulang tanpa memindai sumber

Gunakan direktori modul yang sama dengan saat membuat `aliases.tsv`.
Contoh untuk meninjau semua node ADSP, termasuk yang dinonaktifkan.

```bash
python3 tools/dt/dt-device-table.py --include-inactive \
  --src-dir "$work/stage/rd/lib/modules" \
  --stock-dir "$dump/vendor_boot/ramdisk/lib/modules" \
  --stock-dir "$dump/vendor_dlkm/lib/modules" \
  --stock-dir "$dump/odm_dlkm/lib/modules" \
  --stock-dir "$dump/system_dlkm/lib/modules" \
  "$hasil/nodes.tsv" "$hasil/aliases.tsv" "$hasil/sources.txt" \
  "$hasil/modules.tsv" "$hasil/dtsi.txt" adsp
```

Untuk tata letak lama di `$TMPDIR`, `dt-device-table.py` masih membaca
`KERNEL_VER` bila kedua opsi direktori dihilangkan. Gunakan nama rilis
lengkap dari `lib/modules`. Opsi eksplisit tidak memerlukan versi bawaan.
