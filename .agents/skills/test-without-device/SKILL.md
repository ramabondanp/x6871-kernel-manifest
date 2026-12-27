---
# SPDX-License-Identifier: GPL-2.0-only
name: test-without-device
description: >-
  Pilih, buat dan jalankan uji regresi X6871 tanpa HP. Gunakan saat
  menyelidiki bug, menguji patch kernel atau driver, atau menilai bukti
  simulasi host dan QEMU sebelum meminta uji perangkat.
---

# Uji X6871 tanpa perangkat

## Tentukan apa yang perlu dibuktikan

1. Baca [aturan pengujian](../../../AGENTS.md#9-pengujian-dan-pelaporan)
   dan pilih profil aktif. Catat revisi sumber dan pastikan jalur yang
   diubah aktif pada konfigurasi X6871. Rumuskan pemicu, gejala dan satu
   hasil yang akan membedakan perilaku benar dari perilaku salah.
2. Cari uji yang sudah ada di [matriks validasi](../../../docs/7.3/validation/README.md)
   dan [indeks simulasi](../../../profiles/7.3/tests/README.md). Ikuti
   persyaratan subsistem. Untuk skrip yang memakai lab, cocokkan pin dan
   konfigurasi dengan revisi yang hendak diuji.
   [Menyiapkan ulang sumber](../../../docs/7.3/validation/README.md#menyiapkan-sumber-untuk-simulasi)
   dapat menghapus laporan audit sebelumnya.

## Jalankan uji yang sesuai

- Untuk skrip dan pengemasan, jalankan [unit test](../../../tests/README.md)
  terkait. Uji masukan rusak atau tidak lengkap serta keadaan output
  setelah perintah gagal.
- Untuk logika driver, [uji fungsi asli di host](../../../profiles/7.3/tests/README.md#menulis-uji-regresi).
  Catat bagian yang disimulasikan. Periksa efek samping seperti urutan
  perintah, perubahan status dan pelepasan sumber daya.
- Bila gejala bergantung pada mekanisme kernel, pertimbangkan QEMU.
  Gunakan kernel dari revisi yang diuji, konfigurasi minimal yang
  mengaktifkan jalur itu dan disk sementara. Contoh
  [NoMount](../../../docs/7.3/subsystems/nomount.md#uji-host-nomount)
  memakai KASAN untuk akses memori, lockdep untuk penguncian dan kCFI
  untuk panggilan tidak langsung. Untuk kasus lain, pertimbangkan KCSAN
  untuk data race atau UBSAN untuk perilaku tak terdefinisi bila didukung.
  Periksa opsi yang aktif di `.config` dan log kernel tamu.
- Jika pemicu membutuhkan hardware, uji bagian yang bisa dipisahkan.
  Sebutkan pengamatan spesifik yang masih diperlukan di X6871. Hindari
  menyimpulkan performa, suhu atau daya ponsel dari waktu eksekusi VM.

## Bandingkan dan laporkan

Untuk perbaikan bug, ulangi pemicu pada revisi lama dan baru dalam
kondisi yang sama. Untuk kegagalan sporadis, catat berapa kali gejala
muncul dari seluruh percobaan, durasi dan jeda buatan yang digunakan.
Simpan kasus yang dapat diulang sebagai uji regresi.

[Laporkan hasil](../../../docs/7.3/validation/README.md#mencatat-hasil-uji)
per metode dengan revisi, perintah, hasil dan batas bukti. Pisahkan kasus
yang tidak tereproduksi dari tes yang belum dijalankan. Bila alat tidak
tersedia, lanjutkan pemeriksaan lain dan catat yang tersisa. Untuk kandidat
perangkat, ikuti [audit satu build](../../../docs/7.3/build/README.md#uji-lokal-dengan-satu-build)
dan [uji boot X6871](../../../docs/7.3/validation/boot.md).
