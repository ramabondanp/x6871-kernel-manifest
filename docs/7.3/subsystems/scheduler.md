<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Scheduler dan DVFS · X6871 7.3

[Indeks isu](../TRACKER.md) · [EEVDF upstream](../UPSTREAM.md#scheduler-eevdf) · [Bukti dan batas uji](../validation/history/drivers.md#transsion-ux)

Ikuti permintaan HAL ke `trans_sched` dan beban runnable ke `sugov_ext`. Periksa [integrasi D9](../../archive/7.3/SCHED-DVFS-D9.md#integrasi-d96) pada policy 0, 4 dan 7.

## Investigasi

### SCHED-001

**Transsion UX dan SET_TARGET** · Diterapkan (bukti host)

HAL sudah mengakses `/dev/trans_sched`. Dari 65 kegagalan
`SET_TARGET`, 59 memakai `0x4000ff` dan enam memakai `0x500440`.
Kedua tag itu belum diterima port awal.

```text
12-19 23:54:03.098  1678  1678 D uas-service: curr state: 1, new state: 2047
12-19 23:54:13.028  1678  2850 E uas-service: ioclt error: fd=4 cmd=1075336211 ux_data->pid=2377 ux_data->ux_tags=0x4000ff
12-19 23:54:15.329  1678  1700 E uas-service: ioclt error: fd=4 cmd=1075336211 ux_data->pid=3490 ux_data->ux_tags=0x500440
```

Port mempertahankan akses ioctl untuk HAL 64-bit dengan UID efektif root.
Permintaan `0x7ff` mengaktifkan UX dan pewarisan Binder (`0x3`).
`0x4000ff` memasang penanda pengirim tanpa menaikkan prioritas.
`0x400000` melepas penanda saja. `0x500440` juga meminta prioritas UX.

Untuk propagasi ke thread penerima, lihat [BINDER-001](binder.md#binder-001).

Port belum mencakup pemilihan calon penerima sebelum pengiriman,
[jalur khusus SurfaceFlinger](binder.md#surfaceflinger), penandaan thread
menurut nama, futex, lock, boost berkala dan XMU. Penyeimbangan beban
baru sebagian, lihat [SCHED-005](#sched-005). Pada uji 165SP09, periksa dua tag di atas
serta pelepasan prioritas setelah pergantian aplikasi dan saat thread
keluar. Bandingkan latensi frame, daya dan suhu pada beban yang sama.
Lihat [batas simulasi](../validation/history/drivers.md#transsion-ux).

### SCHED-002

**D9, respons governor dan migrasi task** · Dipantau

| Gejala atau pertanyaan | Pemeriksaan pertama |
|---|---|
| Frekuensi lambat mengikuti perubahan batas | Baca governor serta interval naik/turun policy 0, 4 dan 7. Bedakan permintaan `sugov_ext`, batas CPUFreq dan frekuensi yang dilaporkan driver. |
| Tersendat saat migrasi task | Bandingkan `util_avg` dan `runnable_avg` pada CPU asal dan tujuan. Catat keadaan runnable boost dan `UTIL_EST`. |
| Boost FPSGO atau clamp tidak sesuai | Cocokkan permintaan `UCLAMP_MAX` saat enqueue dengan nilai runqueue. Periksa batas thermal dan `FREQ_QOS_MAX`. |
| Pemilihan CPU lintas cluster | Cocokkan DT, mask domain `/proc/schedstat` dan cache sysfs. Model host belum membuktikan topologi fisik. |
| Gangguan setelah pergantian governor atau hotplug | Cari pembaca `sg_policy` setelah stop, termasuk CPU offline di `related_cpus`. Periksa apakah DPT v2 benar-benar aktif. |

Ikuti [diagnostik D9](../../archive/7.3/SCHED-DVFS-D9.md#diagnostik-opsional) sesuai gejala.
Bila ada hang, pelanggaran batas thermal, atau regresi berulang, isolasi
perubahan dengan membandingkan beban yang sama terhadap
[acuan sebelum D9](../../archive/7.3/SCHED-DVFS-D9.md#acuan-kode). Kembali ke pin terakhir
yang lulus bila diperlukan. Simpan data pembanding sebelum menyimpulkan
ada peningkatan performa.

| Area | Temuan | Keputusan |
|---|---|---|
| Scheduler/FPSGO | `get_turn_point_freq` port sudah memanggil `pd_util2freq` seperti SP09; integrasi D9 cocok; selisih FPSGO/LOOM dan compiler dipisahkan | Pertahankan D9; perubahan tuning perlu bukti regresi |

### SCHED-003

**Ambang beban puncak dan permintaan CPU saat scroll** · Diterapkan

Pada `mtk_sbe.ko` stock, `sbe_cpu_ctrl_init` mengisi
`sbe_loading_j_percent` dengan 20 dan `sbe_core_ctl_enable` dengan 1.
Device `8da4397f846a` mengganti batas 15 frame dengan bagian bulat
dari laju layar dikalikan persentase tersebut. Ambangnya 12, 18, 24
dan 28 frame untuk 60, 90, 120 dan 144 Hz. Mask scroll bit 16
menambah skor beban tinggi dan bit 17 menonaktifkan klasifikasi.
Port membatasi persentase pada 0–100 dan memakai 60 Hz bila laju
yang dilaporkan tidak positif.

Device `b4dbfe681814` memeriksa saklar SBE dan kebijakan `core_ctl`
sebelum meminta CPU minimum atau mengabaikan VIP. Pelepasan permintaan
lama tetap berjalan bila kebijakan berubah saat scroll. Perubahan ini
tidak memindahkan kebijakan DPTv2.

Device `098927015d27` mengikuti keputusan akhir scroll di
`sbe_calculate_dy_enhance`. Dengan riwayat bawaan enam entri, minimal
tiga scroll harus dimulai dalam 12 detik terakhir. Setelah syarat ini
terpenuhi, skor memakai semua entri yang tersimpan. Ambang beban tinggi
dan puncak naik dari tiga ke lima saat riwayat terisi. Mask bit 17
tetap menonaktifkan klasifikasi ketika skor dihitung.

Stock menghitung durasi dan periode frame dalam satuan 100 µs penuh.
Bila durasi melebihi 8.000 satuan dan ada frame, pembagi untuk rasio
jank adalah jumlah frame yang diharapkan selama scroll. Persentase
bulat harus melampaui `sbe_loading_j_percent`. Pada 60 Hz selama satu
detik, 12 frame terlambat belum memicu jalur ini dan 13 sudah memicu.
Port melewati perhitungan bila periode atau jumlah frame harapan nol.

Device `cef8efa8c38c` memakai `sbe_enhance_f` saat hint WebView atau
Flutter menonaktifkan perhitungan rescue dinamis. Nilai positif dari
scroll sebelumnya hanya berlaku saat perhitungan itu aktif.

Pada stock, `setWithoutDPTCtl` dan `unsetWithoutDPTCtl` mengubah tanda
per task. Di `cpufreq_sugov_ext.ko`, tanda itu terlihat pada trace
`mtk_effective_flt_util_with_margin`. Fungsi tetap mengembalikan -1
untuk kedua nilai tanda. Profil port menonaktifkan
`CONFIG_MTK_SCHED_FAST_LOAD_TRACKING` dan menghasilkan nilai balik yang
sama. Pertahankan tata letak task. Tinjau ulang bila ada bukti bahwa
tanda tersebut mengubah utilitas CPU pada firmware target.

Dari [lingkungan host](../validation/README.md#lingkungan-uji-host),
jalankan [uji awal frame](../../../profiles/7.3/tests/scheduler/check-sbe.py)
dan [uji akhir scroll](../../../profiles/7.3/tests/scheduler/check-sbe-scroll.py).
Argumen kedua opsional menerima modul dari `vendor_dlkm/lib/modules`
stock 165SP09. Perbandingan ini memerlukan pyelftools dan Unicorn.

```bash
python3 -B "$profil/tests/scheduler/check-sbe.py" "$lab"
python3 -B "$profil/tests/scheduler/check-sbe.py" "$lab" "$stock/mtk_sbe.ko"
python3 -B "$profil/tests/scheduler/check-sbe-scroll.py" "$lab" "$stock/mtk_sbe.ko"
```

Lihat [hasil build](../STATUS.md#build-7311-dengan-klasifikasi-scroll-sbe).
Jika muncul stutter atau kenaikan daya, bandingkan laju layar,
penghitung frame berat, permintaan CPU klaster 1 dan 2 serta
pemulihan setelah scroll berhenti dengan kondisi suhu yang sama.

### SCHED-004

**Kesetaraan `sugov_ext` dan wakeup dengan schedutil** · Diterapkan (bukti host)

Pembandingnya `cpufreq_schedutil.c` dan `fair.c` pada pin 7.3 dan 7.4.

| Commit device | Perbaikan |
|---|---|
| `b2a235f039b2` | `sugov_start()` memasang hook setelah data semua CPU siap. Sebelumnya, CPU pertama dapat membaca data CPU lain yang masih kosong dan memakai beban CPU 0. |
| `da238ab2b6b3` | Batas laju naik dan turun disalin di bawah `attr_set.update_lock`, sehingga perubahan lewat sysfs pada saat yang sama tidak tertimpa nilai lama. |
| `422a50a34b2f` | Wakeup sinkron mengabaikan task tidur yang masih tertahan di antrean oleh `DELAY_DEQUEUE`. |

Belum ada gejala di HP yang terbukti berasal dari ketiganya. Kaitannya
dengan [underflow layar di awal boot](display.md#disp-013) belum diuji.
Perubahan ini tidak ditujukan untuk menaikkan performa atau
menghemat daya.

[Uji host](../../../profiles/7.3/tests/scheduler/check-sugov-start.py) memakai
fungsi asli dari tree device dengan layanan kernel tiruan. Revisi
`b8b4fa8220d7` gagal pada ketiga kasus dan `422a50a34b2f` lulus dengan
GCC dan Clang. Uji ini tidak menjalankan CPU secara bersamaan.

```bash
python3 -B "$profil/tests/scheduler/check-sugov-start.py" "$lab"
```

Selisih yang sengaja dipertahankan karena sama dengan stock:

- Batas laju naik dan turun terpisah, serta aturan MTK untuk pemilihan
  CPU hemat energi, RT, VIP dan *newidle*.
- Wakeup task RT tidak menghindari CPU yang sibuk menangani softirq.
- `pause_cpus()` memakai satu `flags` untuk dua kunci. Pemanggilnya sudah
  mematikan IRQ sehingga tidak berdampak. Jalur pause CPU
  [berjalan di HP](#sched-006) walau log sebelumnya mencatat
  `core_ctl: en=0` dan `iso=0`.

### SCHED-005

**Pemindahan tugas UX yang mengantre** · Diterapkan (manfaat belum terbukti)

HAL stock meminta semua fitur (`0x7ff`) dan memberi tanda prioritas pada
launcher, SystemUI, keyboard dan animasi. Port sebelumnya mendahulukan
tugas itu hanya di CPU tempatnya bangun. Device `5251954bd8e8` menambah
pemindahan ke CPU lain seperti `trans_sched.ko` 165SP09. Pin aktif
memakai `3e84accf50b3` dengan perbaikan lanjutannya.

| Pemicu | Perilaku |
|---|---|
| CPU akan menganggur | Ambil tugas UX yang mengantre sebelum penyeimbang MTK berjalan |
| Tick | CPU 4–7 yang mengerjakan tugas biasa mengambil tugas UX yang mengantre |

CPU yang tugas UX satu-satunya sedang berjalan dilewati tanpa mengunci
antreannya. Lihat [ukurannya](../validation/history/drivers.md#pengurangan-kunci-sia-sia).

Tugas dapat menjadi layak UX tanpa masuk antrean lagi. CPU-nya diperiksa
ulang pada [kejadian berikut](../validation/history/drivers.md#tugas-yang-menjadi-ux-tanpa-enqueue).

| Kejadian | CPU yang diperiksa |
|---|---|
| HAL memberi atau mengubah tag | CPU tugas itu |
| Thread Binder menerima tag pengirim saat berjalan | CPU thread itu |
| Sakelar `balance` atau bit `0x200` dinyalakan | Semua CPU |
| Nilai scene berubah dan jatah waktu bisa bertambah | Semua CPU |

Tugas hanya pindah ke CPU dengan kapasitas setara atau lebih besar.
Aturan migrasi MTK, afinitas, pause CPU dan proxy execution tetap berlaku.
Jalur ini aktif bila HAL menyalakan bit `0x200`.

Tiga bagian `trans_sched.ko` 165SP09 belum tersedia dan ditunda.

| Bagian stock | Yang dilakukan | Alasan ditunda |
|---|---|---|
| `balance_on_wakeup_ux`, bit `0x8` | Dipanggil di akhir `mtk_find_energy_efficient_cpu()`. Mengganti CPU pilihan EAS bila CPU itu sudah menjalankan atau menampung tugas UX, atau menjalankan tugas realtime. | Mengubah penempatan dan daya pada tiap bangun. Memerlukan perbandingan di HP. |
| `__pull_running_task` | Menghentikan CPU lewat stopper untuk memindahkan tugas UX atau realtime yang sedang berjalan | Risiko tinggi. Menyela CPU lain dan berebut dengan active balance MTK. |
| `__newidle_pull_runnable_rt` dan `trans_select_task_rq_rt` | Memindahkan dan menempatkan tugas realtime | Dapat berbenturan dengan push dan pull RT kernel serta aturan MTK |

Buka kembali bila `pulled` terus naik di luar masa boot dan log
menunjukkan tugas UX masih menunggu lama. Mulai dari
`balance_on_wakeup_ux`.

Gejala yang dituju adalah [BOOT-003](../validation/boot.md#boot-003).
Hubungannya belum terbukti. Bandingkan dengan sakelar berikut sebagai root
pada boot dan suhu yang sebanding.

```bash
cat /sys/module/trans_sched/parameters/pulled
echo 0 > /sys/module/trans_sched/parameters/balance
```

`pulled` menghitung tugas yang dipindahkan. Nilai yang tetap nol berarti
jalur ini tidak terpakai.

Uji HP pertama memakai 7.4. Varian image dan hash partisi tidak
dicatat. Boot berhasil dan pemindahan aktif, tetapi satu log per versi
belum menunjukkan perbaikan yang jelas.

```text
newidle=2768 tick=5165
```

| Boot | Frame terlewat launcher | Frame terlewat SystemUI | Batas CPU terendah (GHz) | `ap_ntc` tertinggi |
|---|---|---|---|---|
| 7.3 paket 09.05 | 248 | 212 | 1,4/1,8/1,4 | 47,0 °C |
| 7.4 paket 08.08 | 46 | 341 | 1,4/1,8/1,4 | 47,1 °C |
| 7.4 paket 15.52 | 80 | 560 | 1,3/1,6/1,3 | 48,0 °C |
| 7.4 dengan pemindahan UX | 79 | 179 | 1,2/1,5/1,2 | 49,1 °C |

Suhu awal dan panjang log berbeda. Angka frame hanya mencakup jeda yang
dicatat Choreographer. Saat beban puncak, CPU tetap terpakai 99%.

HAL menerima 22 penolakan `0x100640` untuk dua thread animasi launcher.
Kedua thread sudah memegang tag itu, sehingga prioritasnya tidak hilang.

Lihat [hasil uji](../validation/history/drivers.md#transsion-ux-pemindahan-tugas).

## Simulasi Transsion UX

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Gunakan lab `full` sesuai pin aktif. Bila perlu,
[siapkan sumber](../validation/README.md#menyiapkan-sumber-untuk-simulasi)
sebelum simulasi. Uji Binder satu arah dan sinkron membutuhkan pin device
yang memuat konsumennya.

Siapkan Python 3 dengan `unicorn==2.1.4` dan `pyelftools==0.32`,
`ld.lld` serta compiler host dengan ASan dan UBSan. Arahkan `sp09`
ke direktori [dump 165SP09](../firmware/165SP09/SOURCES.md#dump-stock-per-rilis) yang
berisi `odm_dlkm/lib/modules/trans_sched.ko`. Untuk membandingkan kedua
firmware, atur juga `sp20` ke direktori dump 155SP20 dengan struktur
yang sama. Jika `sp20` kosong atau belum diatur, hanya 165SP09 yang diuji.

Jika mengikuti [langkah audit stock](../firmware/165SP09/SOURCES.md#ulangi-komparasi-di-server-lain),
ambil modul tersebut secara terpisah dari revisi masing-masing. Perintah
`git clone --no-checkout` di sana hanya menyiapkan repositori Git.

```bash
(
    set -euo pipefail
    modul=odm_dlkm/lib/modules/trans_sched.ko
    stock=("${sp09:?Tentukan direktori dump 165SP09}/$modul")
    if [[ -n ${sp20:-} ]]; then
        stock+=("$sp20/$modul")
    fi
    for cc in gcc clang; do
        python3 -B "$profil/tests/scheduler/check-trans-sched.py" \
            "$lab/kernel_device_modules-7.3" "${stock[@]}" --cc "$cc"
    done
)
```

[Skrip](../../../profiles/7.3/tests/scheduler/check-trans-sched.py) menjalankan
jalur ioctl, callback Binder satu arah serta sinkron dan keputusan setelah VIP
di host dengan layanan kernel tiruan. Skrip memeriksa SHA-256 modul stock lalu mengeksekusi blok ARM64
terpilih di Unicorn tanpa memuat modul ke kernel. Lihat [hasil dan batas
uji](../validation/history/drivers.md#transsion-ux) sebelum menilai [perilaku HAL](#sched-001).

### Uji antrean UX di host

`ux_enqueue()` melewati pembacaan prioritas bila
CPU sudah ditandai. Saat tick, pencarian lokal berhenti pada tugas UX
pertama yang menunggu. Pencarian untuk migrasi tetap memilih prioritas
tertinggi yang boleh pindah. Keduanya baru memeriksa tugas yang berjalan
dan donor saat akan menghapus tanda CPU.

[Uji antrean](../../../profiles/7.3/tests/scheduler/check-trans-balance.sh)
mengambil `ux_enqueue()`, `ux_source()` dan `ux_pick()` dari tree device. Jalankan dari
`ws` dengan [lingkungan uji host](../validation/README.md#lingkungan-uji-host).
Berikan tree device percobaan atau lab hasil build dengan pin uji.
Argumen kedua opsional menerima tree device sebelum optimasi.

```bash
"$profil/tests/scheduler/check-trans-balance.sh" "$lab"
HOSTCC=toolchain/bin/clang "$profil/tests/scheduler/check-trans-balance.sh" "$lab" "$lama"
```

Dengan pembanding, uji memeriksa tanda CPU, keberadaan tugas yang
menunggu di CPU lokal, pilihan tugas untuk migrasi dan jumlah panggilan
`trans_ux_priority()`. Antrean, pembaca tag dan aturan migrasi disimulasikan.
Gunakan [uji VM](#uji-konkurensi-ux-di-vm) untuk memeriksa konkurensi.

### Uji konkurensi UX di VM

[Skrip VM](../../../profiles/7.3/tests/scheduler/check-trans-sched-vm.sh)
menjalankan `trans/ux.c` dan `trans/balance.c` asli pada kernel dari pin
`common` di QEMU x86_64. Hook antrean, tick dan newidle berasal dari
penjadwal kernel itu. CPU 0–1 dianggap klaster kecil.
Sebelum beban acak, skrip mengukur waktu tunggu satu tugas UX di belakang
tugas realtime dengan pemindahan mati dan hidup. Skrip juga menghitung
kunci antrean CPU lain saat satu tugas UX berjalan di depan tugas biasa,
lalu menggeser tugas UX itu dan memastikan CPU lain mengambilnya.
Skrip memerlukan `qemu-system-x86`, `busybox-static` dan `gcc`. Angka 30
adalah lama beban dalam detik untuk tiap kernel.

```bash
"$profil/tests/scheduler/check-trans-sched-vm.sh" "$lab" 30
```

| Kernel | Pemeriksa |
|---|---|
| `kasan` | KASAN, lockdep, RCU dan kCFI |
| `kcsan` | KCSAN untuk data race |

Beban uji juga memanggil hook antrean tanpa kunci runqueue. Karena itu
laporan KCSAN tanpa pasangan akses yang dikenal dimatikan. Rust Binder,
VIP dan aturan migrasi MTK diganti model sederhana. Lihat [hasil uji](../validation/history/drivers.md#transsion-ux-pada-binder-sinkron).

## Pemeriksaan scheduler dan DVFS

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Setelah build [Single Boot](../build/README.md#iterasi-single-boot-kernelsu-73), jalankan pemeriksaan
opsional ini dari workspace yang sama.

```bash
"$profil/tests/scheduler/check-scheduler.sh" "$lab"
```

Skrip mencocokkan hash empat modul runtime dengan inventaris audit, memeriksa
simbol scheduler, EAS+, CPUFreq serta PELT, lalu membandingkan layout `rq`
GKI dengan tiga konsumen. Pemeriksaan ini memakai hasil `full` tanpa kompilasi.
Uji respons frekuensi dan migrasi tetap memerlukan [perangkat](../../archive/7.3/SCHED-DVFS-D9.md#diagnostik-opsional).

Untuk Task Turbo dan Binder, jalankan [check-task-turbo.sh](../../../profiles/7.3/tests/scheduler/check-task-turbo.sh)
atau [check-binder.sh](../../../profiles/7.3/tests/binder/check-binder.sh) dengan
argumen `"$lab"`. Keduanya membaca objek hasil build.
Skrip Binder menguji simbol dan membandingkan hash KCFI sebelas
pasangan hook dan callback pada empat modul konsumen.
Contoh dalam arsip memakai lokasi skrip lama.

## Scheduler X6871 pada profil full 7.3

Status fork: seri scheduler sudah terintegrasi pada
[pin aktif](../STATUS.md#pin-aktif-dan-bukti-per-varian).
Uraian berikut adalah catatan impor historis.
Dua patch pertama berasal dari eksperimen M3 pada `f737500ce56a`.
Gunakan [pin aktif](../../../profiles/7.3/full.lock). Patch seri ini
sudah terintegrasi di fork aktif; build menyalin fork apa
adanya dan tidak menerapkan [seri](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) lagi. Berkas patch
historis impor tersedia lewat riwayat Git. Patch ketiga dalam seri
tersebut berada setelah Rust Binder. Pertahankan checkout utama bersih.

- **0001** mengekspor dua static key lewat GPL untuk impor aktual
  scheduler dan cpufreq_sugov_ext. Ini memperluas permukaan ekspor kernel
  eksperimen dan tidak menjadikan kedua simbol bagian dari KMI resmi.
- **0002** menambahkan tiga titik panggil dan ekspor tracepoint. Registrasi
  callback vendor disediakan oleh modul profil full. Tanpa callback, jalur pemilihan CPU dan
  penghitungan utilisasi menggunakan perilaku bawaan.
- [Alokasi data task](#alokasi-data-task-arm64-m35) mengekspor ukuran data vendor
  arm64 untuk pemeriksaan saat inisialisasi scheduler.

| Hook | Sumber dan adaptasi |
|---|---|
| android_rvh_find_new_ilb | [4466871 PS4](https://android-review.googlesource.com/c/kernel/common/+/4466871/4), deklarasi dipindahkan agar cocok dengan header pin. Nilai nr_cpu_ids meneruskan pencarian bawaan. Nilai -1 dari callback MTK membatalkan kick. Uji CPU pause dan housekeeping sebelum aktivasi. |
| android_rvh_replace_next_task_fair | [4452776 PS5](https://android-review.googlesource.com/c/kernel/common/+/4452776/5), memakai rq->donor. Periksa pemilihan VIP dengan proxy execution sebelum aktivasi. |
| android_rvh_cpu_util_cfs_boost | [3870313](https://android-review.googlesource.com/c/kernel/common/+/3870313), implementasi dari [6.18 LTS](https://android.googlesource.com/kernel/common/+/3a182c7628ca5d85d08438b5772e0033a5a6b35a/kernel/sched/fair.c). INT_MAX mempertahankan perhitungan bawaan. |

[Kontrol dan notifier PELT](#multiplier-pelt-untuk-x6871-73) mengubah clock serta layout
`struct rq`. Gunakan [pemeriksaan hasil full](#pemeriksaan-scheduler-dan-dvfs)
untuk memeriksa simbol dan offset setelah audit. Perubahan
[D9](../../archive/7.3/SCHED-DVFS-D9.md) berada di repo device.

0001 adalah perubahan lokal. Lepas bila kedua impor hilang atau sudah
diekspor upstream. Untuk 0002, lepaskan tiap bagian setelah ekspor,
prototipe dan perilaku titik panggil setara pada pin baru. Change-Id
sesuai urutan tabel di atas adalah `Idb5a8bd5862f7dd1fa30fa99aec3b42214375915`,
`I55a0e7e794be77ba32c8adbff7b7eb2d914e4c52` dan
`I44588ef7980506aa62422805137a297f2730990c`.

## Alokasi data task arm64 M3.5

Patch historis `task-vendor-size.patch` ([tautan berkas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/scheduler/task-vendor-size.patch)) berada setelah Rust Binder di
[seri](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series) sejak `f737500ce56a`. Dependensi langsungnya adalah
alokasi dinamis arm64 dan [konsumen scheduler](https://github.com/ramabondanp/alps-kernel_device_modules/commit/5f2a8be).
Pada 13 Desember 2026, pencarian Gerrit untuk cabang `android18-7.3`
belum menemukan ekspor `android_task_vendor_data_size` yang setara.

Pada pin aktif patch ini sudah terintegrasi di fork; pencarian di atas
adalah kondisi Desember 2026. Bagian dari [SCHED-002](#sched-002).

| Rujukan AOSP | Status | Change-Id |
|---|---|---|
| [4503293 PS1](https://android-review.googlesource.com/c/kernel/common/+/4503293/1) · `c61941ea8a58` | Alokasi dinamis sudah masuk pin | `I0423e13019906def9056b5835d6219c824eebc9b` |
| [4478862 PS1](https://android-review.googlesource.com/c/kernel/common/+/4478862/1) · `03b3282a15d9` | Usulan guard Kconfig ditinggalkan | `Ice341f4826baf8d20a3c846d55db5ea870753c7d` |

Kernel menetapkan `arch_task_struct_size` sebelum memproses parameter
awal. Nilai yang diterima untuk `android_arch_task_struct_size` menambah
alokasi setelah `struct task_struct`. Batasnya 512 byte. Task biasa
memakai alamat `p + 1`, sedangkan `init_task` memakai buffer statis
512 byte. Ekspor GPL lokal melaporkan selisih ukuran alokasi task biasa
dengan ukuran struktur yang dikompilasi kernel. Tanpa tambahan alokasi,
hasilnya nol. Scheduler memeriksa jumlah ini sebelum memakai ekstensi.

Lepas patch ketika pin menyediakan pemeriksaan kapasitas yang setara.
Perbarui konsumen dan periksa kembali CRC, ukuran DWARF, bootarg aktual,
jalur alokasi dan penolakan nilai terlalu kecil sebelum uji perangkat.

## Task Turbo non-Binder M3.3

Patch ini sudah terintegrasi di fork aktif (lihat [seri](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/series)
sebagai riwayat impor). Jangan menerapkan ulang `task-turbo.patch`
secara manual pada salinan fork aktif; patch hanya tersedia di
riwayat Git (`570635b`). Bagian dari [SCHED-002](#sched-002).
Tiga usulan Gerrit berikut sudah masuk upstream pada `3006a2e4ab01`. Patch
historis kini hanya menyisakan hook nice dan cgroup.

| Jalur | Referensi AOSP | Change-Id | Status |
|---|---|---|---|
| Nama task | [4456548 PS2](https://android-review.googlesource.com/c/kernel/common/+/4456548/2) · `4e1d58b07c0f` | `Ica30c123be339a7ef29c727bfaa7513efced5bd1` | Upstream `d429a4adcb14`; dihapus dari patch historis |
| Antrean futex | [4449665 PS5](https://android-review.googlesource.com/c/kernel/common/+/4449665/5) · `ce2ed5b5c0e9` | `I68218b89c35b23aa5529099bb0bbbd031bdeafef` | Upstream `63bc20b5922d`; dihapus dari patch historis |
| Header futex untuk DDK | [4449666 PS4](https://android-review.googlesource.com/c/kernel/common/+/4449666/4) · `44ed37116b18` | `I31fa10ebba411834195432ffc0a321ec3e066dd5` | Upstream `436e52177b91`; dihapus dari patch historis |

Adaptasi lokal untuk nice dan cgroup mengikuti
[common 6.18](https://android.googlesource.com/kernel/common/+/3a182c7628ca5d85d08438b5772e0033a5a6b35a/).
Periksa ulang akses header saat build DDK penuh. Rincian promosi pin ada di
[AOSP-7.3.2-FOLLOWUP.md](../../archive/7.3/AOSP-7.3.2-FOLLOWUP.md).

### Konteks callback

- `__set_task_comm` (upstream `d429a4adcb14`) memanggil hook setelah
  memperbarui nama dan memanggil `perf_event_comm`. Konsumen memeriksa
  RenderThread pada grup top-app.
- `set_user_nice` menyerahkan pointer nilai sebelum validasi rentang dan
  sebelum `task_rq_lock`. Ini memungkinkan penerjemahan permintaan internal
  `0xbeef` dan `0xbeee`. Hook terkunci yang sudah ada tetap terpisah.
- `__cgroup1_procs_write` memanggil hook setelah `cgroup_attach_task`
  dan sebelum `cgroup_procs_write_finish` melepas referensi. Konsumen
  mengabaikan kegagalan dan membaca parent di bawah RCU. Jalur ini
  khusus cgroup v1.
- `__futex_queue` (upstream `63bc20b5922d`) mengisi `q->task` sebelum
  callback di bawah lock bucket. Pemindahan dibatasi pada prioritas normal
  yang sama. Pertahankan urutan RT dan PI serta perwakilan prioritas dalam
  `plist`.
- Hook rwsem yang sudah ada berjalan dengan `wait_lock` saat menyisipkan
  waiter. Pertahankan kepala dan handoff. Dahulukan waiter turbo hanya
  di belakang kepala. Gunakan satu pembacaan owner beserta bit penanda,
  ambil referensi writer di bawah RCU dan tunda tuning ke workqueue.

Uji perangkat perlu memeriksa urutan bangun, starvation, perubahan
prioritas dan migrasi cgroup saat terjadi kontensi. Audit lockdep dan
jalur gagal registrasi sebelum mengaktifkan modul untuk boot.

### Registrasi permanen setelah M3.6

Patch historis `rvh-batch.patch` ([tautan berkas](https://github.com/ramabondanp/x6871-kernel-manifest/blob/570635ba8a986cb7f847be5803feb70ea9e05826/experiment/7.3/patches/common-7.3/task-turbo/rvh-batch.patch)) adalah perubahan lokal di
`f737500ce56a` (tetap berlaku pada `3006a2e4ab01`) dengan
`CONFIG_ANDROID_VENDOR_HOOKS`. Pencarian pesan `android_rvh_probe_register`
di Gerrit `kernel/common` cabang `android18-7.3` pada 13 Desember 2026 tidak
menemukan padanan.

Pada pin aktif patch ini sudah terintegrasi di fork. Bagian dari
[SCHED-002](#sched-002).
Patch pada seri historis ini kini terintegrasi di fork. Task Turbo di device `e5cf5cd0b043`
memerlukan API ini dan keenam deklarasi restricted hook scheduler.

`android_rvh_probe_register_batch` menerima paling banyak delapan RVH
berbeda tanpa data dan tanpa fungsi registrasi tambahan. Pemanggil
wajib memasukkan RVH yang dideklarasikan dengan `DECLARE_RESTRICTED_HOOK`.
Task Turbo memeriksa tipe probe terhadap wrapper saat kompilasi.
Di bawah `tracepoints_mutex` kernel memeriksa kapasitas dua probe
per hook dan menyiapkan semua alokasi. Jika satu saja gagal, kernel
membebaskan alokasi sementara dan mempertahankan isi slot sebelumnya.

Publikasi masing-masing hook berlangsung berurutan. Pembaca tidak
mengambil mutex tersebut. Karena itu callback menunggu penanda siap
dengan pasangan release/acquire. VIP Engine hanya memiliki satu RVH
dan memasangnya terakhir lewat API biasa. Jika tahap sebelumnya gagal,
kedua modul melepas hook biasa dalam urutan terbalik dan menunggu
`tracepoint_srcu` sebelum membebaskan sumber daya. Cara ini hanya
berlaku untuk tracepoint non-faultable. Periksa ulang sifat tersebut
saat mengganti pin. Kedua modul tidak menyediakan jalur lepas.

Lepas patch bila upstream menyediakan registrasi kelompok yang aman
atau seluruh RVH terkait dapat dibatalkan dan pembacanya ditunggu.
Migrasikan konsumen bersamaan dan ulangi [uji M3.6](../../archive/7.3/BUILD-MILESTONES.md#audit-fitur-m36).

## Multiplier PELT untuk X6871 7.3

Status fork: terintegrasi pada [pin aktif](../STATUS.md#pin-aktif-dan-bukti-per-varian).
Uraian berikut adalah catatan impor historis. Bagian dari [SCHED-002](#sched-002).

Basis awal `common` adalah `f737500ce56a` setelah seri scheduler. Adaptasi
berasal dari dua perubahan AOSP android17-6.18.

| Sumber | Commit | Change-Id |
|---|---|---|
| [Kontrol multiplier PS6](https://android-review.googlesource.com/c/kernel/common/+/3860629/6) | `bc7dd5c786f5` | `Id379ff3cf07733ae63a854bc1e5af64426576788` |
| [Notifier PS7](https://android-review.googlesource.com/c/kernel/common/+/3860630/7) | `598e1ecfa6dd` | `I10e3436a986dd5dd7d375460922407666f27739d` |

Pada fork `ea657791d7f2`, nilai awal tetap 1. Berbeda dari patch awal,
kernel memanggil notifier sebelum memeriksa nilai 1, 2 atau 4.
Callback MediaTek hanya memperbarui model untuk tiga nilai tersebut.
Jika notifier menolak atau nilainya tidak valid, kernel memulihkan
nilai lama dan mempertahankan `sched_pelt_lshift`.

[Modul profil full](../../../profiles/7.3/MODULES.md) sejak commit `e70693010aa7`
bergantung pada kontrol dan notifier ini serta commit scheduler
`ff2fc9a7afa3`. Sinkronkan
clock idle DPT dengan clock PELT yang diskalakan. Pertahankan clock
eksekusi biasa untuk perhitungan waktu VIP. Jalur Gearless tetap
mengikuti konfigurasi perangkat.

Lepas patch ketika upstream menyediakan kontrol, clock dan notifier
yang setara. Audit ulang offset, migrasi task, transisi idle, perilaku
DPT dan perubahan multiplier saat runtime sebelum menyatakan paritas.

### SCHED-006

**Jam antrean dianggap basi saat CPU dijeda** · Diterapkan (bukti host)

```text
[  438.865] WARNING: kernel/sched/sched.h:1890 at dequeue_task+0x260/0x32c
move_queued_task <- __migrate_task <- drain_rq_cpu_stop [scheduler]
```

Peringatan muncul pada [paket 7.4 pukul 09.12 WIB](../../mainline/README.md#status)
saat kamera aktif. `migrate_tasks()` di `core_pause.c` memperbarui jam
antrean sekali, lalu menyimpan `RQCF_UPDATED` untuk dipulihkan setelah tiap
tugas dipindah. Penyimpanan itu berada di dalam `#ifdef CONFIG_SCHED_DEBUG`.
Opsi tersebut sudah tidak ada di 7.3 dan 7.4, sehingga pemindahan tugas
kedua memicu pemeriksaan jam. Device `b53f1f400aa8` selalu menyimpan penanda itu.

[Skrip](../../../profiles/7.3/tests/scheduler/check-pause-clock.py)
menjalankan `migrate_tasks()` dan fungsi kunci antrean asli pada dua antrean
tiruan. Pada device `a4678168c46b`, empat dari enam skenario memicu
peringatan. Semuanya lulus pada `b53f1f400aa8` dengan common 7.3 dan 7.4.

```bash
python3 -B "$profil/tests/scheduler/check-pause-clock.py" \
    "$lab/kernel_device_modules-7.3" "$lab/common"
```

Objek ARM64 untuk 7.3 dan 7.4 berhasil dikompilasi tanpa peringatan baru.
[Paket 7.4 pukul 09.48 WIB](../../mainline/README.md#status) memuatnya dan
lulus ABI lokal 8/8. Uji HP dan build 7.3 **NOT RUN**.

**Permintaan pengosongan CPU terlewat.** `try_drain_rqs()` memeriksa
permintaan sebelum ditandai tidur. Permintaan yang datang di antaranya tidak
membangunkan utas, sehingga tugas tertahan di CPU yang dijeda sampai ada
jeda berikutnya. Device `4e5e9cd2b1c0` menandai tidur lebih dulu dan mengambil
permintaan sebelum mengosongkan CPU.

[Skrip](../../../profiles/7.3/tests/scheduler/check-pause-wake.py)
menyisipkan permintaan di setiap titik fungsi asli. Device `a4678168c46b`
melewatkan permintaan pada keempat skenario, sedangkan `4e5e9cd2b1c0` tidak
melewatkan satu pun. Kasus ini belum pernah terlihat di log HP. Pemicu jeda
CPU saat kamera aktif belum ditelusuri.

```bash
python3 -B "$profil/tests/scheduler/check-pause-wake.py" \
    "$lab/kernel_device_modules-7.3"
```
