<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Modem, Wi-Fi, Bluetooth dan GPS · X6871 7.3

[Indeks isu](../TRACKER.md) · [Status build](../STATUS.md)

Perbandingan ini memakai `llvm-objdump` pada modul stock
[165SP09](../firmware/165SP09/SOURCES.md) dan modul hasil build.
Perubahan modem ada di repo device. Perubahan Wi-Fi dan Bluetooth ada di repo vendor.

| Bagian | Hasil |
|---|---|
| Modem | [Permintaan bandwidth DPMAIF](#md-001) mengikuti OPP stock, menunggu uji perangkat |
| Wi-Fi | Berfungsi, dengan selisih di bawah |
| Bluetooth | Selisih utama hanya pada pemulihan chip |
| GPS, FM, conninfra dan connfem | Tidak ada selisih fungsi yang perlu diperbaiki |

## Investigasi

### MD-001

**Permintaan bandwidth DRAM modem saat uplink tinggi** · Diterapkan

Pada [165SP09](../firmware/165SP09/SOURCES.md#bandwidth-modem-dpmaif),
`net-spd-ver=5` memilih tabel MT6895. Setiap detik DPMAIF menjumlahkan
laju tiap antrean. Saat uplink mencapai 450 Mbps, level 1 meminta OPP
indeks 0. Permintaan dilepas saat laju turun di bawah 225 Mbps.
Downlink sendiri tidak meminta kenaikan bandwidth pada tabel ini.

Pada device `18c20d0c685b`, `CONFIG_MTK_DVFSRC` tidak aktif sehingga
`mtk_ccci_qos_dram_update()` mengirim nol ke `icc_set_bw()` untuk
semua level. Padahal `ccci_dpmaif` sudah mendeklarasikan dependensi DDK
pada `mtk-dvfsrc` dan penyedia OOT mengekspor fungsi pembaca OPP.

Device `111cacb3043f` memakai deklarasi bersama penyedia dan konsumen
langsung. Level 0 memakai indeks 1, level 1 memakai indeks 0 dan
level -1 melepas permintaan. Jalur ICC yang gagal diperoleh diabaikan.
Konsumen opsional tetap memakai konfigurasi masing-masing. Mengaktifkan
DVFSRC secara global juga akan mengubah dependensi modul yang dimuat
lebih awal seperti `usb_boost`.

[Uji host](../validation/regression.md#penyimpanan-dan-konektivitas)
dan [hasil paket](../STATUS.md#build-7311-dengan-bandwidth-modem)
memeriksa argumen permintaan. Nilai efektif bergantung pada agregasi
ICC, firmware dan beban. Untuk verifikasi, bandingkan uplink bertahap
pada jaringan yang sama dan catat kecepatan yang dilihat modem,
perubahan level, bandwidth dan pelepasan saat idle. Lakukan juga uji
putus-sambung data dan resume. Bila jaringan tidak mencapai ambang,
catat jalur boost belum teruji. Tutup setelah transisi dan pelepasan
terkonfirmasi tanpa regresi data. Tinjau ulang deklarasi khusus bila
konfigurasi kernel sudah mewakili penyedia OOT.

### WLAN-001

**Penerimaan paket Wi-Fi tidak memakai NAPI threaded** · Diterapkan

Stock memproses paket masuk di thread NAPI tersendiri. Pada 200 Mbps ke
atas, pemrosesan ditunda sampai terkumpul 64 paket atau 1 ms. Kodenya
ada di port, tetapi daftar opsi bersama mematikannya. Vendor
`2178171aee8d` menyalakannya untuk MT6895 dengan batas yang sama.

`Kbuild.main` dari MediaTek mematikan kedua opsi untuk MT6895 tanpa
alasan tertulis. Modul stock menjadi acuan karena mengimpor
`dev_set_threaded` dan memuat parameter `NapiDelay*`. Stock memakai kernel
6.12, jadi perilakunya di 7.3 perlu diuji.

Saat Wi-Fi menyala, `ps -A` harus memuat thread `napi/dummy`. Di atas
200 Mbps, log kernel memuat `Enable NAPI Delay`. Bandingkan kecepatan dan
beban CPU dengan build sebelumnya. Matikan dan nyalakan Wi-Fi berulang.
Lepas commit ini bila data macet atau kecepatan turun.

### WLAN-002

**Mode dua pita Wi-Fi berbeda dari stock** · Ditunda

DBDC membuat Wi-Fi bekerja di dua pita sekaligus. Nilai bawaan `DbdcMode`
adalah 0 (mati) di stock dan 2 (dinamis) di port. `wifi.cfg` stock tidak
mengubahnya. **Port tetap memakai mode dinamis.**

Vendor `c30f4a369d7a` sempat mematikannya agar sama dengan stock, lalu
dilepas karena tidak ada manfaat yang ditemukan. Menurut kode driver, tanpa
DBDC hotspot dipaksa memakai saluran Wi-Fi yang tersambung dan pemindaian
tidak memakai dua pita bersamaan. Buka kembali bila ada masalah stabilitas
atau daya yang terbukti berasal dari mode dua pita.

### WLAN-003

**Memori NAPI tidak dilepas saat driver Wi-Fi dilepas** · Diterapkan

`kalNapiInit` mengalokasikan perangkat jaringan semu dengan
`alloc_netdev_dummy`, tetapi `kalNapiUninit` tidak memanggil `free_netdev`.
Vendor `01a71ebfb4d3` melepasnya setelah `netif_napi_del`. Bila Wi-Fi gagal
menyala, pembersihan dapat berjalan dua kali. Karena itu pointer dikosongkan
dan panggilan kedua langsung selesai.

Jalur ini berjalan pada `wlanRemove`. Dalam [log boot](../STATUS.md#build-7311-dengan-penyelarasan-konektivitas),
jalur itu berjalan sekali saat boot dan Wi-Fi menyala lagi tanpa error.
Mematikan Wi-Fi dari panel cepat tidak memanggilnya. Pembersihan ganda
belum terpicu di perangkat.

### WLAN-004

**Pemulihan Wi-Fi tanpa semaphore conninfra** · Diterapkan

Wi-Fi dan Bluetooth memicu coredump lewat bit berbeda di register yang
sama. Saat seluruh chip di-reset, conninfra menjalankan keduanya di thread
terpisah, sehingga perubahan salah satunya dapat hilang. [BT-001](#bt-001)
baru mengunci sisi Bluetooth. Stock mengunci keduanya.

Vendor `04a43274ab8d` menambahkan kunci yang sama di Wi-Fi. Pembaca
interupsi Wi-Fi memakai bit bangun conninfra yang sama, jadi keduanya kini
bergantian lewat mutex. Stock memakai penghitung pemakai untuk hal ini.
Pemulihan tetap berjalan bila semaphore tidak didapat.

Simulasi host dengan GCC, Clang dan sanitizer tidak kehilangan perubahan.
Tanpa semaphore Wi-Fi, sepuluh perubahan Bluetooth hilang. Jalur ini hanya
aktif saat firmware macet dan **belum terpicu di perangkat**.

### BT-001

**Pemulihan Bluetooth tanpa semaphore conninfra** · Diterapkan

Saat firmware Bluetooth macet, driver mengubah `BGF_PAD_EINT` untuk
memicu coredump. Stock membangunkan conninfra dan mengambil semaphore
perangkat keras sebelum mengubah register bersama itu. Vendor `3b20b6a4c89f`
menyamakannya dan menahan `halt_sem` sampai coredump selesai.

Port melepas semaphore hanya bila berhasil mengambilnya, sedangkan stock
selalu melepasnya. Pemulihan tetap berjalan bila semaphore tidak didapat.
Jalur ini hanya aktif saat chip macet dan belum terpicu di log yang ada.

## Selisih yang dilewati

- **Prioritas paket game Transsion.** Stock menerima perintah
  `TRANQOSCONTROL` dari framework untuk mendahulukan paket yang dikirim
  game. Daftar bawaannya hanya memuat PUBG, Mobile Legends, Free Fire dan
  Honor of Kings. Buka kembali bila ping game tersebut terbukti
  bermasalah di Wi-Fi yang padat.
- **Wi-Fi Aware versi baru, MLR, penyesuaian per aplikasi dan pelaporan
  Transsion.** Kebutuhannya di X6871 belum terbukti.
