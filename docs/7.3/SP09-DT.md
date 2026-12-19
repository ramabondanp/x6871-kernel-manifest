<!-- SPDX-License-Identifier: GPL-2.0-only -->

# DTB dan DTBO stock X6871 untuk pembaruan 165SP09

**Pertahankan pasangan DTB dan DTBO stock 165SP09.** Setelah overlay,
perubahan efektif terpusat pada USB-C MT6375, ambang pengisian PE5,
alamat yang ditemukan lewat alias tuning MML dan penghapusan satu node
uji IOMMU. Tidak ada perubahan alamat register. Perbandingan ini memakai
155SP20 hanya sebagai acuan historis. Kode OP kedua dump berbeda.

[Laporan modul](SP09-MODULES.md) · [Sumber dan reproduksi](SP09-SOURCES.md) ·
[Rencana dan progres](SP09-PLAN.md#papan-progres) · [Status image](STATUS.md)

## Keputusan adaptasi 165SP09

| Tahap | Keputusan | Tindakan pada port 7.3 |
|---|---|---|
| SP09.0 | Pertahankan | Gunakan DTB, DTBO dan bootconfig dari pembaruan lengkap 165SP09. |
| SP09.3 | Adaptasi | Selaraskan integrasi TCPC dengan kebijakan SP09 pada jalur yang terbukti berbeda. Gunakan `dpm-caps` aktif dan periksa konsumen flag PD. |
| SP09.3 | Verifikasi | Periksa deteksi benda asing, air dan kabel, peran USB, negosiasi PD dan permintaan masuk DisplayPort. Jangan memaksa flag lama. |
| SP09.3 | Pertahankan | Ambil ambang PE5 dari DT. Hindari menanam nilai di driver. |
| SP09.3 | Verifikasi | Pastikan `tc_pep50` terikat, nilai 425 terbaca dan jalur FFC yang dihitung benar-benar digunakan. |
| SP09.4 | Pertahankan | Pencarian `mml_color0` dan `mml_tdshp0` sudah memilih blok yang sesuai. |
| SP09.4–7 | Lewati | Tidak perlu memulihkan node uji IOMMU, alias lama atau mengubah profil panel dan sensor berdasarkan selisih ini. |

## Cara membandingkan pohon

Dari [dua dump terkunci](SP09-SOURCES.md#dump-stock-per-rilis), ambil
`vendor_boot/dtb.img` dan `dtbo.img`. Setiap tabel Android menyimpan
satu entri FDT pada offset 64 byte dengan ukuran halaman 2.048 byte.
Kedua `dtbo.img` berukuran 8 MiB dan memiliki footer AVB.
Masing-masing overlay berisi 75 fragmen dan merujuk 67 simbol eksternal.
Semua nama tersebut tersedia dalam `__symbols__` DTB pasangannya.

Gabungkan setiap pasangan satu rilis dengan `fdtoverlay` seperti pada
[langkah reproduksi](SP09-SOURCES.md#ulangi-komparasi-di-server-lain).
Perbandingan memakai path absolut, nama properti dan nilai biner FDT.
Urutan properti dan anak diperiksa terpisah. Hasil ini mendahului
perubahan dinamis bootloader dan belum diverifikasi pada perangkat SP09.

| Lapisan | Node SP20 → SP09 | Properti SP20 → SP09 | Node hilang / baru | Properti hilang / baru / berubah |
|---|---:|---:|---:|---:|
| DTB dasar | 1.430 → 1.429 | 8.140 → 8.128 | 4 / 3 | 42 / 30 / 9 |
| DTBO | 592 → 592 | 1.943 → 1.942 | 0 / 0 | 1 / 0 / 2 |
| Gabungan | 1.756 → 1.752 | 9.660 → 9.635 | 4 / 0 | 42 / 17 / 4 |

Hitungan mencakup root dan metadata. Penggantian ejaan dihitung sebagai
satu properti hilang dan satu baru. Properti milik node yang dihapus
ikut dihitung. CPU boot, tabel reservasi memori dan nilai `status`,
`reg`, `interrupts` serta `phandle` tetap. Perbedaan urutan setelah
overlay ada di cabang MT6375, termasuk `dfp-d`. Parser lokal memilih
`dpm-caps` berdasarkan nama.

### Tiga perubahan pada DTBO

| Fragmen | Properti | SP20 | SP09 |
|---|---|---|---|
| `fragment@31` → `/pe5` | `idvchg_term` | 500 | 425 |
| `fragment@35` → `tcpc/dpm-caps` | `attempt-enter-dp-mode` | Ada | Hilang |
| `fragment@35` → `tcpc/pd-data` | `pd,source-pdo-data` | `0x19032 0x190c8` | `0x26019032 0x260190c8` |

`fragment@41` juga menargetkan MT6375 dan isinya tetap. Beberapa
perubahan DTB dasar tertimpa overlay. Contohnya, kebijakan pengisian
`0x31` di DTB SP09 menjadi `0x21`. Identitas VDO, daftar sink PDO dan
kapabilitas extended sumber serta sink akhirnya sama di kedua pohon.

### Sebelas path yang berubah setelah overlay

`T` di tabel berarti `/soc/i2c@11280000/mt6375@34/tcpc`.
Empat nilai yang berganti tanpa perubahan nama ialah ambang PE5,
source PDO dan dua properti `compatible` MML.

| Path | Hasil pada SP09 |
|---|---|
| `/pe5` | Ambang `idvchg_term` turun 75. |
| `T` | Nama properti dinormalkan, flag FOD dan beberapa opsi lama dihapus, dua nilai waktu eksplisit muncul. |
| `T/displayport` | Empat properti lama hilang, termasuk `1st_connection` dan `2nd_connection`. |
| `T/displayport/dfp_d` | Node lama dengan penetapan pin C/D/E/F dihapus. |
| `T/displayport/ufp_d` | Node kosong dihapus. |
| `T/dpm-caps` | Permintaan otomatis masuk DP hilang. |
| `T/dpm_caps` | Node lama dan sepuluh properti dihapus. |
| `T/pd-data` | `pd,country_nr` hilang dan flag kedua entri source PDO berubah. |
| `/soc/iommu-test-ktf1` | Node uji beserta referensi `iommus` dihapus. |
| `/soc/mml-color0@1f80d000` | Alias tuning COLOR0 mendapat akhiran 0. |
| `/soc/mml-tdshp0@1f80b000` | Alias tuning TDSHP0 mendapat akhiran 0. |

Profil CPU, GPU, thermal, memori, panel, sentuh dan sensor kamera
tidak berubah di pohon gabungan. [Kebijakan vendor dan firmware](SP09-MODULES.md)
dapat berubah secara terpisah.

## MT6375 dan USB Power Delivery

Acuan pembacaan adalah `drivers/misc/mediatek/typec/tcpc/` pada device
`aae55a8d79be`. SP20 memuat cabang dengan garis bawah dan tanda hubung
secara bersamaan. `pd_core.c` memilih `dpm-caps` lebih dahulu. Hilangnya
`attempt_discover_cable` dari `dpm_caps` saja belum menunjukkan perubahan
kebijakan aktif. Parser MT6375 menerima `tcpc,role-def` dan `tcpc,role_def`.

- **Deteksi benda asing di konektor USB-C.** SP20 memuat `tcpc,en_fod`.
  SP09 tidak memuat `tcpc,en_fod` maupun `tcpc,en-fod`. Pada jalur
  `tcpc_mt6375.c` sekitar baris 2299, 2330 dan 2525–2551, flag
  `TCPC_FLAGS_FOREIGN_OBJECT_DETECTION` tidak disetel dan probe mencoba
  membersihkan `FOD_SNK_EN`. Ini hanya menjelaskan satu jalur proteksi
  konektor. FOD di sini berbeda dari sensor sidik jari di layar.
- **Deteksi air dan kabel.** `tcpc,en-wd` serta `tcpc,en-ctd` tetap ada
  setelah normalisasi ejaan. Sepuluh ambang SBU sama. Opsi lama
  `en_wd_polling_only` dan `en_wd_sbu_polling` hilang dan tidak dibaca
  parser yang diperiksa. `wd,wd0-tdet` dan `wd,wd0-tsleep` kini bernilai
  eksplisit 3 dan 1, sama dengan nilai bawaan. Parser hanya membacanya
  bila `en_floatgnd` aktif. Flag itu tidak ada di kedua pohon.
- **DisplayPort.** `pd_dpm_core.c` sekitar baris 1488 dan 2163 memakai
  `attempt-enter-dp-mode` untuk penemuan perangkat. SP09 menghapus
  permintaan ini. Cabang `dfp-d` tetap mengatur pin C/D/E. Dukungan
  keluaran video fisik belum dapat disimpulkan.

| Parameter | SP20 | SP09 |
|---|---|---|
| `pd,charging-policy` setelah overlay | `0x21` | `0x21` |
| Sink PDO | `0x190c8 0x190c8` | `0x190c8 0x190c8` |
| Source PDO setelah overlay | `0x19032 0x190c8` | `0x26019032 0x260190c8` |
| Source PDO menurut inisialisasi port 7.3 | `0x26019032 0x190c8` | `0x26019032 0x260190c8` |

Mask `0x26000000` mengatur bit 29, 26 dan 25 untuk peran daya ganda,
komunikasi USB dan peran data ganda. `pd_core.c` sekitar baris 513–563
menambahkan flag tersebut pada PDO pertama sehingga perbedaan setelah
inisialisasi tinggal PDO kedua. Profil sumber tetap 5 V pada 0,5 A dan
2 A ketika ponsel menyuplai daya. Angka ini tidak menunjukkan kenaikan
daya pengisian baterai.

## Pengisian PE5

`fragment@31` menetapkan `compatible` pada `/pe5` menjadi `tc_pe5`.
Kedua `tc_pep50.ko` stock memakai alias `tc,pe5` dan tercantum dalam
daftar muat `odm_dlkm`. Ejaan berbeda ini sudah ada di SP20. Pada 7.3,
`platform_match` dapat mencocokkan nama `pe5` bila pencocokan OF gagal.
Pastikan driver yang terikat pada perangkat SP09 sebelum menilai ambang.

| Parameter | SP20 | SP09 |
|---|---:|---:|
| `idvchg_term` | 500 | 425 |
| `idvchg_pps_term` | 1200 | 1200 |
| `project_power` | 45 | 45 |
| `support_spec` | `0 0 0 1 0` | `0 0 0 1 0` |

Indeks 3 di `tc_algorithm_class.h` adalah `SUPPORT_SPEC_2_1`.
`tc_pe5_pps_intf.c` memakai rasio 2. Saat memperbarui tahap RFC/PPS,
`tc_pe5.c` sekitar baris 774–787 menghitung
`max(ffc_term / conversion_ratio, idvchg_term)` untuk step FFC.

| Baris | `ffc_term` | Dibagi 2 | Ambang SP20 (mA) | Ambang SP09 (mA) |
|---|---:|---:|---:|---:|
| 0–2 | 686 | 343 | 500 | 425 |
| 3–5 | 700 | 350 | 500 | 425 |
| 6–8 | 850 | 425 | 500 | 425 |

Pada jalur ini ambang turun 75 mA atau 15% di semua baris. Penghentian
tahap PE5 dapat terjadi lebih lambat ketika arus menurun dan kondisi
lain terpenuhi. Waktu pengisian, panas dan arus akhir belum diukur.

## MML dan IOMMU

| Blok | Alamat | Alias tuning SP20 → SP09 |
|---|---|---|
| COLOR0 | `0x1f80d000` | `mediatek,mml-tuning-mml_color` → `mediatek,mml-tuning-mml_color0` |
| TDSHP0 | `0x1f80b000` | `mediatek,mml-tuning-mml_tdshp` → `mediatek,mml-tuning-mml_tdshp0` |

`compatible` utama MT6895 tetap. Kedua `mediatek_drm_v1.ko` stock
memiliki string berakhiran 0. Di port 7.3, `mtk_disp_pq_helper.c`
sekitar baris 232–249 dan 324–331 mencari nama lengkap dengan
`of_find_compatible_node`. Pada SP20 kedua pencarian tidak menemukan
node. Pada SP09 masing-masing menemukan satu blok sepanjang `0x1000`.
COLOR1 dan TDSHP1 masih memakai alias lama. Pertahankan pencarian
spesifik blok 0 agar tidak memilih blok kedua. Hasil ini hanya
memverifikasi pencarian resource tuning PQ.

Penghapusan `/soc/iommu-test-ktf1` tidak mengubah pemetaan IOMMU
klien lain. Biarkan node pengujian tersebut tetap di luar profil.

## Lampiran pemeriksaan

<details>
<summary>Ukuran dan SHA-256 empat payload FDT</summary>

Hash berikut mencakup entri hasil ekstraksi. Hash berkas lengkap
target ada di [rencana migrasi](SP09-PLAN.md).

| Rilis | Payload | Byte | SHA-256 |
|---|---|---:|---|
| SP20 | DTB | 337252 | `17117bf87a9e9a357601e28e6700f97b6804d42239f024f441dd5e0c8273c3e9` |
| SP20 | DTBO | 94253 | `534711b45d1a18a7e62f01e35104ee6d625595296570492d729807975de8ea34` |
| SP09 | DTB | 336866 | `e94dc07e1f030d3ef89d3308323e61cd5687080566f9d204872e6de52eb7909c` |
| SP09 | DTBO | 94219 | `910bc80db58ecd78918c487ac308c4ab7661240defdf59fc8483d5674df781d0` |

</details>

<details>
<summary>Seluruh 63 perubahan properti pada pohon gabungan</summary>

`T` mewakili `/soc/i2c@11280000/mt6375@34/tcpc`. Tanda — berarti
properti tidak ada. `true` adalah flag tanpa data. Sel numerik ditulis
dalam heksadesimal. Dua string `compatible` dipisahkan dengan koma
di luar tanda kutip kode. Node kosong `T/displayport/ufp_d` yang hilang
tidak menyumbang properti.

**`/pe5`**

| Properti | SP20 | SP09 |
|---|---|---|
| `idvchg_term` | `0x1f4` | `0x1a9` |

**`T`**

| Properti | SP20 | SP09 |
|---|---|---|
| `tcpc,en-ctd` | — | `true` |
| `tcpc,en-wd` | — | `true` |
| `tcpc,en_ctd` | `true` | — |
| `tcpc,en_fod` | `true` | — |
| `tcpc,en_wd` | `true` | — |
| `tcpc,en_wd_polling_only` | `true` | — |
| `tcpc,en_wd_sbu_polling` | `true` | — |
| `tcpc,notifier_supply_num` | `0x3` | — |
| `tcpc,role-def` | — | `0x5` |
| `tcpc,role_def` | `0x5` | — |
| `tcpc,rp-level` | — | `0x0` |
| `tcpc,rp_level` | `0x0` | — |
| `tcpc,vconn-supply` | — | `0x1` |
| `tcpc,vconn_supply` | `0x1` | — |
| `tcpc-dual,supported_modes` | `0x0` | — |
| `wd,sbu-aud-ubound` | — | `0x640` |
| `wd,sbu-calib-init` | — | `0x4b0` |
| `wd,sbu-ph-auddev` | — | `0x64` |
| `wd,sbu-ph-lbound` | — | `0x378` |
| `wd,sbu-ph-lbound1-c2c` | — | `0xb22` |
| `wd,sbu-ph-ubound1-c2c` | — | `0xc4e` |
| `wd,sbu-ph-ubound2-c2c` | — | `0xed8` |
| `wd,sbu-pl-bound` | — | `0xc8` |
| `wd,sbu-pl-lbound-c2c` | — | `0x44c` |
| `wd,sbu-pl-ubound-c2c` | — | `0xa28` |
| `wd,sbu_aud_ubound` | `0x640` | — |
| `wd,sbu_calib_init` | `0x4b0` | — |
| `wd,sbu_ph_auddev` | `0x64` | — |
| `wd,sbu_ph_lbound` | `0x378` | — |
| `wd,sbu_ph_lbound1_c2c` | `0xb22` | — |
| `wd,sbu_ph_ubound1_c2c` | `0xc4e` | — |
| `wd,sbu_ph_ubound2_c2c` | `0xed8` | — |
| `wd,sbu_pl_bound` | `0xc8` | — |
| `wd,sbu_pl_lbound_c2c` | `0x44c` | — |
| `wd,sbu_pl_ubound_c2c` | `0xa28` | — |
| `wd,wd0-tdet` | — | `0x3` |
| `wd,wd0-tsleep` | — | `0x1` |

**`T/displayport`**

| Properti | SP20 | SP09 |
|---|---|---|
| `1st_connection` | `dfp_d` | — |
| `2nd_connection` | `dfp_d` | — |
| `signal,dp_v13` | `true` | — |
| `usbr20_not_used` | `true` | — |

**`T/displayport/dfp_d`**

| Properti | SP20 | SP09 |
|---|---|---|
| `pin_assignment,mode_c` | `true` | — |
| `pin_assignment,mode_d` | `true` | — |
| `pin_assignment,mode_e` | `true` | — |
| `pin_assignment,mode_f` | `true` | — |

**`T/dpm-caps`**

| Properti | SP20 | SP09 |
|---|---|---|
| `attempt-enter-dp-mode` | `true` | — |

**`T/dpm_caps`**

| Properti | SP20 | SP09 |
|---|---|---|
| `attempt_discover_cable` | `true` | — |
| `attempt_discover_id` | `true` | — |
| `attempt_enter_dp_mode` | `true` | — |
| `dr_check` | `0x0` | — |
| `local_dr_data` | `true` | — |
| `local_dr_power` | `true` | — |
| `local_no_suspend` | `true` | — |
| `local_usb_comm` | `true` | — |
| `local_vconn_supply` | `true` | — |
| `pr_check` | `0x0` | — |

**`T/pd-data`**

| Properti | SP20 | SP09 |
|---|---|---|
| `pd,country_nr` | `0x0` | — |
| `pd,source-pdo-data` | `0x19032 0x190c8` | `0x26019032 0x260190c8` |

**`/soc/iommu-test-ktf1`**

| Properti | SP20 | SP09 |
|---|---|---|
| `compatible` | `mediatek,mm-iommu-test-ktf1` | — |
| `iommus` | `0x5c 0xf` | — |

**`/soc/mml-color0@1f80d000`**

| Properti | SP20 | SP09 |
|---|---|---|
| `compatible` | `mediatek,mt6895-mml_color`, `mediatek,mml-tuning-mml_color` | `mediatek,mt6895-mml_color`, `mediatek,mml-tuning-mml_color0` |

**`/soc/mml-tdshp0@1f80b000`**

| Properti | SP20 | SP09 |
|---|---|---|
| `compatible` | `mediatek,mt6895-mml_tdshp`, `mediatek,mml-tuning-mml_tdshp` | `mediatek,mt6895-mml_tdshp`, `mediatek,mml-tuning-mml_tdshp0` |

</details>
