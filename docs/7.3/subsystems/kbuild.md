<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Kbuild · X6871 7.3

[Commit upstream](../UPSTREAM.md#kbuild) · [Pengukuran optimasi](#pengukuran-optimasi-kbuild) · [Riwayat build](../validation/history/README.md)

## Serialisasi `scripts` dan `scripts_unifdef`

Status fork: basis LTS pada [pin aktif](../STATUS.md#pin-aktif-dan-bukti-per-varian)
sudah memuat patch ini. Fork tidak lagi membawa salinan lokal.
Uraian berikut adalah catatan impor historis.

Patch historis `kbuild-scripts-unifdef.patch` ([tautan berkas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/kbuild/kbuild-scripts-unifdef.patch)) adalah commit upstream
`3006a2e4ab01` (`FROMLIST: kbuild: serialize scripts after scripts_unifdef`,
`Iec88f838d1227f202e1b4cad0b3c79a8811dacaf`) yang belum masuk cabang
`android18-7.3-lts` per 16 Desember 2026. Pin LTS terakhir
(`01edf3f5566f`) merge `android18-7.3` di `436e52177b`, satu commit sebelum
patch ini.

Dengan `CONFIG_HEADERS_INSTALL=y` pada konfigurasi GKI 7.3, target `prepare`
menjalankan `scripts` dan `scripts_unifdef` tanpa urutan. Bila `scripts`
membaca `scripts/.unifdef.cmd` saat `fixdep` masih menulisnya, build berhenti
dengan `scripts/.unifdef.cmd:1: *** missing separator.  Stop.`. Patch menambah
`scripts: scripts_unifdef` di blok `CONFIG_HEADERS_INSTALL`; tidak mengubah
perilaku runtime atau UTS release.

Rebase ke `eeb97cbfb69f` melepas salinan lokal karena LTS sudah
memuat `3006a2e4ab01`. Build bersih berhasil.
Selama pin aktif, `prepare-full.sh` menyalin fork apa adanya dan tidak
menerapkan patch ini lagi.

## Pengukuran optimasi Kbuild

Setiap hasil berlaku pada pin build yang ditautkan, bukan pin aktif.
Acuannya [tahap 1 dan 2](../validation/history/builds.md#build-lokal-kbuild-tahap-1-dan-2),
[tahap 3A](../validation/history/builds.md#build-lokal-kbuild-tahap-3a) dan
[tahap 3B](../validation/history/builds.md#build-lokal-kbuild-tahap-3b).

### Pengukuran Kbuild tahap 1 dan 2

Pada VM 4 vCPU, RAM 32 GiB, Android Clang r596125, Zstd 19 dan reuse
GKI aktif, M3 GKI memerlukan 1.347 detik, persiapan 273 detik, modul
1.268 detik, M4 209 detik dan M5 lokal 852 detik termasuk pembuatan
alat STG. Build dilanjutkan dari cache setelah perbaikan jalur pustaka
host. Belum ada pengukuran build penuh tanpa patch pada VM yang sama.
Log modul memuat peringatan prototipe dan format yang belum dibandingkan
dengan build sebelumnya.

Median lima putaran setelah satu pemanasan, dengan alat lama dan baru
bergantian pada masukan build yang sama. Waktu dalam detik.

| Operasi | Sebelum | Sesudah |
|---|---:|---:|
| System.map dan perakitan kallsyms, pass kedua | 4,7525 | 1,2166 |
| modpost GKI, 132 modul | 0,6165 | 0,3570 |
| modpost in-tree MGK, 152 modul | 0,1463 | 0,1143 |
| modpost OOT, 453 modul | 0,7416 | 0,4284 |
| modpost pilihan perangkat, 417 modul | 0,5808 | 0,3622 |

System.map (164.680 baris) dan objek kallsyms uji identik. Objek
Kbuild cocok setelah penghapusan informasi debug pada salinan pembanding.
Seluruh 1.154 deskriptor C pada empat pemanggilan, tabel symvers dan
`.vmlinux.export.c` cocok dengan build. Tahap OOT dan pilihan perangkat
memproses sebagian modul yang sama. Uji modpost mengisolasi cache
relokasi dan tidak mengukur percepatan evaluasi Makefile.

### Perbandingan dengan tahap 1 dan 2

Pengujian pertama menemukan deskriptor C lama pada dua kelompok
eksternal meski audit lokal lulus. Setelah perbaikan persiapan
modpost, semua perintah kompilasi deskriptor membaca `*.mod.S`.
Keempat kelompok mencakup sebagian modul yang sama.

| Kelompok | Deskriptor | Relokasi yang cocok |
|---|---:|---:|
| GKI | 132 | 3.403 |
| In-tree MGK | 152 | 4.303 |
| OOT | 453 | 16.835 |
| Pilihan perangkat | 417 | 15.053 |

Perbandingan `*.mod.o` dan `*.ko` menormalkan hash pin dalam
`scmversion` dan `vermagic`, lalu mencocokkan relokasi berdasarkan
tujuan. Isi dan tata letak `.modinfo`, `.gnu.linkonce.this_module`,
tabel ekspor PREL32, flag, CRC dasar dan versi panjang cocok.
Tabel symvers dan `.vmlinux.export.c` identik. Semua 132 modul GKI
memuat `scmversion` dan semua kelompok mempertahankan bagian BTF
di `*.ko`. Berkas ELF berbeda, antara lain karena deskriptor assembly
tidak menyertakan `.note.gnu.property`. Verifier GKI memeriksa trailer
tanda tangan pada 90 modul produksi.

Pada uji terpisah dengan daftar proteksi `mm/zsmalloc`, kedua versi
modpost menghasilkan 14 baris `PROTECT_EXPORT` yang sama. Setelah
satu simbol dikecualikan, semua 1.079 flag ekspor modul GKI cocok
dan 1.078 memiliki bit proteksi.

Median tiga putaran kompilasi serial 132 deskriptor GKI dengan Clang
r596125 turun dari 62,22 ke 2,62 detik CPU. Uji ini memakai argumen
compiler dari Kbuild, keluaran terpisah dan prioritas rendah selama
build modul eksternal. Uji tidak mencakup make, fixdep atau linking.
Total ukuran `*.mod.o.cmd` untuk empat kelompok turun dari 78.350.220
ke 889.650 byte. Waktu build penuh belum dibandingkan dalam kondisi
cache dan beban VM yang sama.

### Finalisasi modul per kelompok

[Perubahan Kbuild](../../../experiment/7.3/patches/single-boot/README.md#tahap-3b-di-fork-common)
membagi GKI, in-tree MGK, OOT dan pilihan perangkat masing-masing
menjadi 2, 2, 4 dan 4 kelompok. Pada dua tahap eksternal, indeks awal
sub-make yang teramati adalah 1, 129, 257 dan 385. Uji terpisah
juga mencakup daftar kosong dan batas 127–129 serta 256–257 entri.

Dibandingkan dengan [tahap 3A](../validation/history/builds.md#build-lokal-kbuild-tahap-3a), keempat
daftar `modules.order`, tabel symvers dan `.vmlinux.export.c` identik.
Setelah normalisasi hash pin pada metadata, 1.154 deskriptor dan
39.594 relokasi cocok. Sebagian modul masuk ke lebih dari satu daftar.
Build dan audit lokal pada VM 4 vCPU memerlukan 1.984 detik dengan
cache GKI dari tahap 3A. Durasi total tidak dapat dipakai untuk
mengukur dampak pembagian kelompok karena isi cache berbeda.

Uji terpisah memakai GNU Make 4.3 dengan empat pekerjaan, 453 objek
OOT yang sama, Clang r596125 dan LLD. Versi 3A dan 3B dijalankan
bergantian pada satu direktori. Pembuatan BTF dikecualikan dari uji
waktu ini. Objek bersama sudah tersedia. Hasil SHA-256 semua
`*.mod.o` dan `*.ko` pada uji terpisah identik di kedua versi.

| Operasi | Median 3A | Median 3B |
|---|---:|---:|
| Perakitan ulang deskriptor dan linking, 3 putaran | 6,784 dtk | 6,791 dtk |
| Pemeriksaan tanpa perubahan, 15 putaran | 63,51 ms | 31,11 ms |

Biaya pemeriksaan tanpa perubahan turun sekitar 51%. Selisih
waktu perakitan dan linking masih dalam variasi antarputaran.
