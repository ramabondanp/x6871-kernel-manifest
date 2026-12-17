<!-- SPDX-License-Identifier: GPL-2.0-only -->

# X6871 · Isu dan batas verifikasi 7.3

**Prioritas · [Verifikasi scheduler dan DVFS D9.6 di perangkat](SCHED-DVFS-PLAN.md#diagnostik-opsional)**

[Status dan hash image](STATUS.md) memisahkan kandidat dari paket yang
sudah diuji. Gunakan daftar berikut untuk menentukan pemeriksaan saat
ada gejala. [Riwayat teknis](../archive/7.3/TRACKER-HISTORY.md) menyimpan
kutipan log, commit perbaikan, dan keputusan sebelumnya.

## Scheduler dan DVFS

| Gejala atau pertanyaan | Pemeriksaan pertama |
|---|---|
| Frekuensi lambat mengikuti perubahan batas | Baca governor serta interval naik/turun policy 0, 4 dan 7. Bedakan permintaan `sugov_ext`, batas CPUFreq dan frekuensi yang dilaporkan driver. |
| Tersendat saat migrasi task | Bandingkan `util_avg` dan `runnable_avg` pada CPU asal dan tujuan. Catat keadaan runnable boost dan `UTIL_EST`. |
| Boost FPSGO atau clamp tidak sesuai | Cocokkan permintaan `UCLAMP_MAX` saat enqueue dengan nilai runqueue. Periksa batas thermal dan `FREQ_QOS_MAX`. |
| Pemilihan CPU lintas cluster | Cocokkan DT, mask domain `/proc/schedstat` dan cache sysfs. Model host belum membuktikan topologi fisik. |
| Gangguan setelah pergantian governor atau hotplug | Cari pembaca `sg_policy` setelah stop, termasuk CPU offline di `related_cpus`. Periksa apakah DPT v2 benar-benar aktif. |

Ikuti [diagnostik D9](SCHED-DVFS-PLAN.md#diagnostik-opsional) sesuai gejala.
Bila ada hang, pelanggaran batas thermal, atau regresi berulang, isolasi
perubahan dengan membandingkan beban yang sama terhadap
[acuan sebelum D9](SCHED-DVFS-PLAN.md#acuan-kode). Kembali ke pin terakhir
yang lulus bila diperlukan. Simpan data pembanding sebelum menyimpulkan
ada peningkatan performa.

## Regresi lain yang perlu dipantau

| Topik | Tindakan bila muncul gejala | Bukti |
|---|---|---|
| Foto malam hitam | Pastikan HAL membaca kode sensor. Bandingkan Malam otomatis, Super Malam dan HDR. Pisahkan dari hang pergantian mode kamera. | [Pemilihan model](../archive/7.3/TRACKER-HISTORY.md#320-foto-malam-hitam) dan [AI AF](../archive/7.3/TRACKER-HISTORY.md#319-d72-dan-kamera) |
| Video lanskap dan layar | Ulangi video kecil dengan komentar. Periksa posisi sebelum RSZ, perubahan FPS, kecerahan dan siklus layar. Jika status `0x5` kembali, ukur jeda commit dan frekuensi dump. | [RPO](../archive/7.3/OVL-UNDERFLOW.md#offset-rpo-pada-mt6895) dan [skenario uji](../archive/7.3/OVL-UNDERFLOW.md#verifikasi-perangkat) |
| Timeout fence Codec2 | Korelasikan waktu fence, penutupan dekoder dan CMDQ. Hubungan kausal dengan perubahan sinkronisasi panel P4 belum terbukti. | [Log P2 dan P4](../archive/7.3/BUILD-HISTORY.md#image-rujukan) |
| Workqueue 7.3 | Perbaikan sudah masuk kedua repo modul. Cek ulang flag lokalitas di `sensorhub` dan pemakaian antrean lama di `trace_mmstat` bila ada WARNING. | [Audit workqueue](../archive/7.3/TRACKER-HISTORY.md#3-isu-audit-modul--reproduksi) |
| Daya dan memori | Pisahkan peringatan `mtk-scpsys`, clk dan regulator saat probe kamera dari kegagalan alokasi. Catat proses, order, waktu dan dampak. | [Boot D4](../archive/7.3/TRACKER-HISTORY.md#312-warning-boot-d4-mtk-scpsysclkregulator-dan-alokasi-sbe) |
| Recovery | Bila sentuhan atau haptic gagal, periksa urutan lokasi firmware ODM dan vendor sebelum mengubah driver. | [Pemeriksaan firmware](BUILD.md#pemeriksaan-firmware-m61) |

## Patch kompatibilitas sementara

| Patch | Cakupan dan syarat pelepasan |
|---|---|
| [netbpfload](../../experiment/7.3/patches/single-boot/netbpfload-uname-compat.patch) | Android 17 menolak kombinasi versi Tethering APEX dan kernel. Penyesuaian `uname` terbatas pada `netbpfload` dan `netd` dengan euid 0. Lepas ketika ROM Android 18 (27Q2+) atau APEX mendukung 7.3. |
| [SELinux firmware](../../experiment/7.3/patches/single-boot/selinux-firmware-load-compat.patch) | Pengecualian Single Boot terbatas pada pemuatan firmware. Lepas ketika policy dan konteks vendor mengizinkan `firmware_load` saat enforcing. |
| [Kbuild](../../experiment/7.3/patches/common-7.3/kbuild/KBUILD.md) | Tinjau serialisasi `scripts_unifdef` setiap kali pin common berubah. Ikuti uji pelepasan di catatan patch. |

[Catatan bringup M6](../archive/7.3/TRACKER-HISTORY.md#2-blocker-bringup-yang-sudah-diselesaikan-m61m62)
memuat penyebab kegagalan boot dan pemuatan firmware. Untuk pengujian
lebih luas gunakan [checklist M7–M8](../archive/7.3/TRACKER-HISTORY.md#4-known-limitation--cakupan-uji-m7m8)
dan [kriteria promosi](PLAN.md#promosi-setelah-m8).
