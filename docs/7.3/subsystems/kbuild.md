<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Serialisasi `scripts` dan `scripts_unifdef`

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
