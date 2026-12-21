<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Migrasi X6871 Linux 7.3 dari 155SP20 ke 165SP09

**Perbarui firmware lengkap Infinix GT 20 Pro X6871 ke 165SP09 sebelum
memasang kernel 7.3 seri ini.** Syarat ini berlaku untuk Single Boot
standar dan KernelSU, termasuk build lokal. Seri ini tidak mendukung
155SP20. Profil stabil 6.18-lts tetap terpisah.

| Tujuan | Buka |
|---|---|
| Menyiapkan ponsel | [Syarat pemasangan](#sebelum-memasang), [identitas firmware](#identitas-firmware) dan [pemulihan](#pemulihan) |
| Memilih image | [Status dan hash per varian](../STATUS.md) dan [syarat uji perangkat](PLAN.md#syarat-uji-perangkat) |
| Mengerjakan port 7.3 | [Tahap SP09.0–8](PLAN.md#papan-progres), [panduan build](../BUILD.md) dan [tracker](../TRACKER.md) |
| Menilai perubahan stock | [Analisis driver](MODULES.md), [indeks 548 modul](MODULE-INDEX.md) dan [DTB serta DTBO](DT.md) |
| Mengulang audit | [Dump dan sumber driver](SOURCES.md) serta [langkah di server lain](SOURCES.md#ulangi-komparasi-di-server-lain) |

## Sebelum memasang

1. Cadangkan data. Gunakan pembaruan resmi **untuk unit dan wilayah
   perangkat**. Bila 165SP09 belum tersedia untuk unit itu, tunda
   pemasangan kernel. Jangan memaksa pindah kode OP.
2. Selesaikan pembaruan dan boot Android stock sampai UI normal.
   Pastikan slot yang akan dipakai menjalankan 165SP09. Simpan image
   boot stock dari paket yang sama dan pastikan jalur pemulihan tersedia.
3. Periksa nomor build di Setelan dan cocokkan dengan [identitas firmware](#identitas-firmware).
   Jika versi, model atau asal partisi meragukan, hentikan pemasangan.
   Firmware yang lebih baru perlu pemeriksaan tersendiri.
4. Gunakan hanya kandidat yang dinyatakan siap diuji di
   [status image](../STATUS.md) untuk firmware dan varian tersebut.
   Cocokkan SHA-256 sebelum memasang.
5. Jalankan [pemeriksaan pra-instalasi](#pemeriksaan-pra-instalasi) pada
   perangkat atau bukti firmware yang cocok dengan slot aktif. Hanya kasus
   yang tervalidasi boleh lanjut.

Single Boot hanya mengganti `boot` setelah pembaruan firmware lengkap.
Memasang `boot.img`, DTBO atau beberapa berkas firmware secara terpisah
tidak memperbarui seluruh perangkat ke 165SP09.

**Verifikasi paket dan pemeriksaan pra-instalasi tidak membuktikan firmware
yang terpasang di ponsel.** Pemasangan manual lewat `fastboot` tidak
menjalankan pemeriksaan host secara otomatis. Jalankan pemeriksaan di bawah
sebelum memilih image; jangan menambahkan pemeriksaan versi yang sengaja
menggagalkan boot.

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

Pemeriksaan ini baca-saja: hanya membaca properti atau berkas bukti, tidak
menulis ke perangkat, dan tidak memanggil `fastboot`. Pemeriksaan tidak
dipanggil oleh skrip build sehingga build tanpa perangkat tetap berjalan.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
python3 -B "$profil/tools/checks/check-preinstall.py" --device
python3 -B "$profil/tools/checks/check-preinstall.py" --dump DIR --slot _a
```

Mode `--device` membaca slot aktif dan properti Android melalui `adb shell
getprop`; hanya mode ini yang mengetahui slot aktif dari perangkat itu
sendiri. Untuk dump firmware, `--dump` membaca berkas `build.prop` partisi
dan `--slot` wajib berisi slot aktif yang dicocokkan; periksa nilainya dengan
`adb shell getprop ro.boot.slot_suffix` atau `fastboot getvar current-slot`.
Mode `--evidence FILE` menerima bukti JSON berisi `slot` dan `properties`
dengan kunci properti yang sama.

**Batas mode offline:** `--dump` dan `--evidence` hanya mencocokkan slot
yang tertulis pada bukti dengan slot yang diberikan pengguna lewat
`--slot` (atau nilai `slot` pada evidence). Pemeriksaan tidak dapat
mengetahui slot aktif ponsel dari dump itu sendiri. Dump SP09 yang sama
lulus dengan `--slot _a` maupun `--slot _b` selama slot pada bukti tidak
bertentangan dengan `--slot`; evidence slot `_b` tanpa `--slot` juga
lulus sebagai identitas SP09. Karena itu, sebelum memakai hasil offline
untuk pemasangan, pastikan `--slot` benar-benar slot aktif ponsel dari
perintah di atas — keliru memilih slot membuat hasil offline tidak
menggambarkan perangkat. Pemeriksaan hanya meloloskan identitas 165SP09
untuk kombinasi slot yang disediakan itu. Contoh yang ditolak: 155SP20,
versi kosong, model salah, kode OP belum diverifikasi, partisi campuran,
dan evidence/pemeriksaan dengan slot yang bertentangan terhadap
`--slot`. Nilai acuan ada di
[`firmware.env`](../../../experiment/7.3/firmware.env).

## Pemulihan

Jika kandidat gagal boot, pulihkan `boot` stock 165SP09
yang sesuai pada slot yang diuji. Periksa kembali Android stock sebelum
menguji perubahan berikutnya. Jika partisi dasar bercampur, pulihkan
paket resmi lengkap yang sesuai. Jangan gunakan image SP20 atau pindah
ke slot yang belum diverifikasi sebagai jalan pintas.
