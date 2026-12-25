<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Migrasi X6871 Linux 7.3 dari 155SP20 ke 165SP09

**Target kernel 7.3 seri ini adalah firmware lengkap 165SP09 untuk
Infinix GT 20 Pro X6871.** Ini berlaku untuk Single Boot standar dan
KernelSU, termasuk build lokal. [Firmware 155](#uji-boot-pada-firmware-155) boleh dipakai
untuk uji boot. Profil stabil 6.18-lts tetap terpisah.

| Tujuan | Buka |
|---|---|
| Menyiapkan ponsel | [Syarat pemasangan](#sebelum-memasang), [identitas firmware](#identitas-firmware) dan [pemulihan](#pemulihan) |
| Memilih image | [Status dan hash per varian](../../STATUS.md) dan [syarat uji perangkat](MIGRATION.md#syarat-uji-perangkat) |
| Mengerjakan port 7.3 | [Tahap SP09.0–8](MIGRATION.md#papan-progres), [panduan build](../../build/README.md) dan [tracker](../../TRACKER.md) |
| Menilai perubahan stock | [Analisis driver](MODULES.md), [indeks 548 modul](MODULE-INDEX.md) dan [DTB serta DTBO](DT.md) |
| Mengulang audit | [Dump dan sumber driver](SOURCES.md) serta [langkah di server lain](SOURCES.md#ulangi-komparasi-di-server-lain) |

## Sebelum memasang

1. Cadangkan data. Gunakan pembaruan resmi **untuk unit dan wilayah
   perangkat**. Bila 165SP09 belum tersedia untuk unit itu, gunakan
   [firmware 155](#uji-boot-pada-firmware-155) hanya untuk uji boot. Jangan memaksa
   pindah kode OP.
2. Selesaikan pembaruan dan boot Android stock sampai UI normal.
   Pastikan slot yang akan dipakai menjalankan firmware itu. Simpan image
   boot stock dari paket yang sama dan pastikan jalur pemulihan tersedia.
3. Periksa nomor build di Setelan dan cocokkan dengan [identitas firmware](#identitas-firmware).
   Jika versi, model atau asal partisi meragukan, hentikan pemasangan.
   Firmware selain 155 dan 165SP09 perlu pemeriksaan tersendiri.
4. Gunakan hanya kandidat yang dinyatakan siap diuji di
   [status image](../../STATUS.md) untuk firmware dan varian tersebut.
   Cocokkan SHA-256 sebelum memasang.
5. Jalankan [pemeriksaan pra-instalasi](#pemeriksaan-pra-instalasi) pada
   perangkat atau bukti firmware yang cocok dengan slot aktif. Hanya kasus
   yang tervalidasi boleh lanjut.

Single Boot hanya mengganti `boot` dan tidak memperbarui firmware.
Memasang `boot.img`, DTBO atau beberapa berkas firmware secara terpisah
tidak memperbarui seluruh perangkat ke 165SP09.

**Verifikasi paket dan pemeriksaan pra-instalasi tidak membuktikan firmware
yang terpasang di ponsel.** Pemasangan manual lewat `fastboot` tidak
menjalankan pemeriksaan host secara otomatis. Jalankan pemeriksaan di bawah
sebelum memilih image; jangan menambahkan pemeriksaan versi yang sengaja
menggagalkan boot.

## Uji boot pada firmware 155

Seri `X6871-16.3.0.155` boleh dipakai untuk uji boot dan diagnosis.
Dasarnya [satu boot KernelSU](../../validation/history/builds.md#build-lokal-736) yang
dilaporkan pengguna. Varian biasa belum diuji di sana.

- **Fungsi perangkat belum diuji.** Driver disesuaikan dengan 165SP09.
  Periksa pengisian daya, suhu, layar dan kamera lebih dulu, lalu
  hentikan uji bila ada yang tidak normal.
- Semua partisi harus berasal dari seri 155 yang sama. Jangan mencampur
  dengan partisi 165SP09.
- Catat firmware pada setiap laporan. Hasil di 155 tidak meluluskan
  target 165SP09, dan gejala yang hanya muncul di 155 tidak menjadi
  dasar untuk menambah jalur kompatibilitas driver.

## Identitas firmware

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
`-x6871-rama982` saja tidak mengidentifikasi firmware. Pada ROM kustom, gunakan
bukti pembaruan stock dan asal partisi vendor aktif. Jika bukti itu tidak
tersedia, tunda uji. Kode OP lain memerlukan verifikasi tersendiri.

## Pemeriksaan pra-instalasi

Pemeriksa hanya membaca data. Skrip build tidak menjalankannya secara
otomatis. Pilih satu mode sesuai sumber bukti. Untuk ponsel yang terhubung,
jalankan dari host dengan ADB.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
python3 -B "$profil/tools/single-boot/check-preinstall.py" --device
```

| Mode | Sumber identitas dan slot |
|---|---|
| `--device` | Membaca properti dan `ro.boot.slot_suffix` melalui ADB. Jika diberikan, `--slot` harus cocok dengan slot aktif. |
| `--dump DIR --slot _a` | Membaca `build.prop` partisi. Nilai `--slot` wajib dan menjadi label dump. Dump yang sama bisa lulus untuk `_a` dan `_b`. |
| `--evidence FILE` | Membaca objek JSON berisi `slot` dan `properties`. Yang diperiksa adalah `slot` di tingkat teratas, bukan `properties["ro.boot.slot_suffix"]`. Opsi `--slot` menambahkan pemeriksaan kecocokan dengan nilai itu. |

**Untuk bukti offline**, pastikan asal partisi sesuai dengan slot aktif
ponsel. Cek `adb shell getprop ro.boot.slot_suffix` atau `fastboot getvar current-slot`. Gunakan `_a` untuk slot `a` dan `_b` untuk `b`. Tanpa
pemeriksaan terpisah ini, hasil lulus hanya mengonfirmasi identitas pada
bukti yang diberikan. Tunda pemasangan bila asal partisi belum pasti.

| Hasil | Arti |
|---|---|
| `LULUS` | Identitas cocok dengan target 165SP09. |
| `LULUS TERBATAS` | Firmware 16.3.0.155 dengan partisi satu seri. Hanya untuk uji boot. |
| `GAGAL` | Versi lain atau kosong, model tidak cocok, partisi campuran, atau kode OP berbeda pada 165SP09. |

ROM kustom yang mengganti nomor build juga menghasilkan `GAGAL`.
Nilai acuan ada di
[`firmware.env`](../../../../experiment/7.3/firmware.env).

## Pemulihan

Jika kandidat gagal boot, pulihkan `boot` stock dari versi firmware
yang terpasang pada slot yang diuji dengan
[perintah rollback](../../validation/boot.md#flash-dan-rollback). Periksa
kembali Android stock sebelum menguji perubahan berikutnya. Jika partisi
dasar bercampur, pulihkan paket resmi lengkap yang sesuai. Jangan gunakan
image dari versi lain atau pindah ke slot yang belum diverifikasi sebagai
jalan pintas.
