<!-- SPDX-License-Identifier: GPL-2.0-only -->

# D9 — Modernisasi scheduler dan DVFS X6871 di Linux 7.3

**18 Desember 2026 · Integrasi kode D9 dan uji perangkat KernelSU D9.6 lulus.**
Build gabungan dan audit ABI lokal lulus. [Status dan identitas image](STATUS.md#image-d96)
membedakan D9.6 yang sudah diuji dari P4 sebagai rujukan boot.

Tujuan utama D9 adalah menyesuaikan `sugov_ext` dan EAS+ MT6895 dengan
perilaku scheduler common 7.3 yang relevan. Pertahankan tabel OPP,
FPSGO, Task Turbo, margin adaptif, kendali thermal dan tuning bawaan.

## Papan progres

| Tahap | Status | Keputusan atau pekerjaan berikutnya |
|---|---|---|
| [D9.0](#acuan-kode) · Acuan kode | Tersedia | Pakai revisi dan jalur di bawah. Data perangkat opsional. |
| [D9.1](#d91--pembaruan-batas-dan-deadline) · Batas frekuensi dan deadline | Kode diterapkan | `892e0e99e6f4` melewati kedua interval untuk pembaruan paksa. |
| [D9.2-1](#d92-1--latensi-transisi) · Latensi transisi | Kode diterapkan | `431810855d8a` memakai nilai bawaan common 7.3 jika 16 bit latensi bernilai nol. |
| [D9.2-2](#d92-2--kapasitas-cpu-tunggal) · Kapasitas CPU tunggal | Kode diterapkan | `c99dce575c33` memakai `max_cap` sebagai pembagi untuk pemetaan frekuensi cadangan. |
| [D9.3](#d93--prediksi-migrasi-pada-eas) · Prediksi beban EAS+ | Kode diterapkan | `1ea17fa90c11` mengoreksi kedua sinyal beban sebelum menerapkan runnable boost. |
| [D9.4](#d94--uclamp-dan-fpsgo) · Uclamp dan FPSGO | Kode diterapkan | `e81d080fd843` membandingkan batas maksimum yang sesuai saat enqueue. Urutan clamp dan tuning FPSGO tetap. |
| [D9.5](#d95--topologi-dan-siklus-governor) · Topologi dan siklus governor | Audit selesai | Pertahankan afinitas cluster MTK dan keputusan D6.1-4. |
| [D9.6](#integrasi-d96) · Integrasi | Lulus | Build gabungan, ABI lokal 8/8 dan uji perangkat KernelSU lulus. Performa belum diukur. |

## Integrasi D9.6

Lima commit device D9.1–D9.4 masuk dalam satu build dari
[pin modul](../../experiment/7.3/full.lock). D9.5 tidak memerlukan patch.
[Pemeriksaan scheduler dan DVFS](BUILD.md#pemeriksaan-scheduler-dan-dvfs)
lulus pada hasil `full`. Audit ABI lokal menggunakan ekspor build yang sama.

Untuk mengulang verifikasi, jalankan [build Single Boot KernelSU](BUILD.md#iterasi-single-boot-kernelsu-73),
periksa [delapan hasil audit](PLAN.md#abi-lokal-x6871) dan cocokkan sumber
serta identitas kedua image di [status D9](STATUS.md#image-d96).

Uji perangkat KernelSU dilakukan 18 Desember 2026 dan lulus: boot, respons
saat menggulir, perpindahan aplikasi serta pembacaan policy 0/4/7 dan domain
scheduler. Pengukuran performa masih memerlukan pembanding.

Jika terjadi hang, pelanggaran batas thermal, atau regresi berulang,
gunakan [diagnostik opsional](#diagnostik-opsional) dan [tracker](TRACKER.md).
Simpan alasan keputusan di [riwayat D9](#riwayat-keputusan).

## Acuan kode

D9.0 menggunakan hasil penelusuran sumber berikut sebagai titik awal.

| Komponen | Revisi awal |
|---|---|
| Manifest | `d5912a7` |
| Android common 7.3.5 | `01edf3f5566f` dengan [seri patch X6871](../../experiment/7.3/patches/common-7.3/series) |
| Modul device / vendor | `8d6751cb875a` / `1ae0e195893c` pada manifest `d5912a7` |

D9 melanjutkan [audit CPUFreq D5.4](../archive/7.3/MTK-COMMON-D4-D8.md#d54-cpufreq-dan-dvfs).
Commit device `b872f53d1f85` sudah memasangkan barrier pada `limits_changed`.
DT stock tidak menyediakan `dpt-info`, sehingga penelusuran dimulai dari
jalur legacy. Driver `mediatek-cpufreq-hw` menyediakan `fast_switch`.
Perubahan `bw_max` untuk `adjust_perf` di 7.3 tidak digunakan driver ini.

Nama berkas scheduler MTK di bawah relatif terhadap
`drivers/misc/mediatek/sched/` di repo device. Pembanding utama di common
adalah `kernel/sched/cpufreq_schedutil.c` dan `kernel/sched/fair.c`.

## D9.1 — Pembaruan batas dan deadline

Commit device [`892e0e99e6f4`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/892e0e99e6f41f2cf8eb86c6d18b0d1bd2f4dc1d)
mengubah `sugov/cpufreq_sugov_main.c`. Sebelumnya, perubahan batas
lolos pemeriksaan interval minimum tetapi target baru masih bisa tertunda
di pemeriksaan interval naik/turun.

| Pemicu | Perilaku setelah D9.1 |
|---|---|
| Batas minimum atau maksimum berubah | `sugov_limits()` menandai `limits_changed`. Callback yang sah memproses flag dengan barrier D5.4 dan menetapkan `need_freq_update`. |
| `cpu_bw_dl()` melampaui `bw_min` | `ignore_dl_rate_limit()` langsung menetapkan `need_freq_update` di bawah `update_lock`, mengikuti `schedutil` 7.3. |
| Beban biasa | Interval minimum dan interval naik/turun MTK tetap berlaku. Pemeriksaan workload dan permintaan DSU tetap pada urutan semula. |

Pada policy tunggal dan bersama, `cpufreq_this_cpu_can_update()` tetap
menentukan apakah CPU boleh mengirim pembaruan. Kedua pemeriksaan interval
melewatkan permintaan dengan `need_freq_update`. Governor menghapus flag
ketika menerima target di `sugov_update_next_freq()`.

MTK tetap meneruskan target mentah yang sama pada pembaruan paksa.
Misalnya, saat batas maksimum turun, `mtk_map_util_freq()` bisa memilih
OPP yang sama. CPUFreq baru membatasi target di
`cpufreq_driver_fast_switch()`. Mengabaikan target duplikat saat itu
dapat menunda penerapan batas baru.

## D9.2 — Dua jalur cadangan

### D9.2-1 — Latensi transisi

Commit device [`431810855d8a`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/431810855d8a9d1494a19b3b66197c007f41c15a)
mengubah `drivers/cpufreq/mediatek-cpufreq-hw_main.c`. Driver membaca 16 bit
terendah `REG_FREQ_LATENCY` sebelum memeriksa nilai nol. Jika bernilai nol,
termasuk saat bit atas terisi, driver langsung memakai
`CPUFREQ_DEFAULT_TRANSITION_LATENCY_NS`. Nilai hardware yang valid tetap
dikonversi dari µs ke ns dengan `NSEC_PER_USEC`.

Sebelumnya, register nol menghasilkan `CPUFREQ_ETERNAL & 0xffff` atau 65 535 µs.
Helper `cpufreq_policy_transition_delay_us()` menambah 50% dengan pembulatan
ke bawah bila `transition_delay_us` tidak ditentukan.

| Jika register nol | Latensi driver | Interval awal governor |
|---|---:|---:|
| Sebelum D9.2-1 | 65 535 µs | 98 302 µs |
| D9.2-1, sesuai common `drivers/cpufreq/mediatek-cpufreq-hw.c` | 1 000 µs | 1 500 µs |

Angka di atas hasil perhitungan. Jika fallback aktif, governor dapat
meminta perubahan frekuensi lebih sering. Dampak aktual belum diukur.
Pemeriksaan register dan setelan userspace bersifat opsional untuk
[diagnostik](#diagnostik-opsional).

### D9.2-2 — Kapasitas CPU tunggal

Commit device [`c99dce575c33`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/c99dce575c332ac68c0e353b3b2f1b8ca39f2d2b)
menyelaraskan jalur legacy `sugov_update_single_freq()` dengan `schedutil`
dan policy bersama. Fungsi ini meneruskan `max_cap` dari
`arch_scale_cpu_capacity()` ke `get_next_freq()`. Jika `mtk_map_util_freq()`
menghasilkan nol, `map_util_freq()` kini memakai kapasitas CPU sebagai
pembagi. Field privat `sg_cpu->max` dihapus karena nilainya selalu nol
setelah inisialisasi governor. Pemetaan OPP nonlinear tetap diprioritaskan.

## D9.3 — Prediksi migrasi pada EAS+

Commit device [`1ea17fa90c11`](https://github.com/ramabondanp/alps-kernel_device_modules/commit/1ea17fa90c111f28334858a20316eed8dbef5276)
menyelaraskan `util/cpu_util.c:mtk_cpu_util_next()` dengan `cpu_util()`
di common 7.3. Saat `fair.c:eenv_pd_max_util()` menilai calon CPU,
EAS+ kini mengoreksi waktu eksekusi (`util_avg`) dan waktu siap berjalan
(`runnable_avg`) secara terpisah sebelum mengambil nilai maksimum.
Sebelumnya, EAS+ hanya menambah atau mengurangi `task_util(p)` dari
maksimum kedua sinyal. Selisihnya muncul ketika task menunggu giliran CPU.

| Kasus | Koreksi sebelum `UTIL_EST` |
|---|---|
| CPU asal ketika task pindah atau `dst_cpu == -1` | Kurangi masing-masing sinyal dengan kontribusi task yang sesuai, paling rendah nol. |
| CPU tujuan baru | Tambahkan `task_util(p)` ke utilisasi dan `task_runnable(p)` ke beban runnable. |
| CPU lain, task tetap di CPU asal atau `p == NULL` | Gunakan nilai runqueue tanpa koreksi migrasi. |

Koreksi `runnable_avg` hanya berlaku saat runnable boost aktif. Jalur
langsung `sugov_get_util()` memakai `p == NULL`. Sakelar `UTIL_EST` dan
batas akhir `arch_scale_cpu_capacity(cpu) + 1` tetap mengikuti MTK.
Trace `sched_runnable_boost` membaca `rq_load` langsung dari runqueue,
termasuk saat boost mati agar nilai selalu terisi.

## D9.4 — Uclamp dan FPSGO

**Deteksi perubahan saat enqueue.** DTB stock SP20
(`4a74bdd85d3f` di repo firmware) menetapkan `legacy-api-support = <1>`
di `/soc/eas-info`. Nilai ini mengaktifkan `get_eas_hook()` pada jalur
legacy. FPSGO v8 memakai `fbt_set_per_task_cap()` untuk meminta clamp
task melalui `SCHED_FLAG_UTIL_CLAMP`. Common 7.3 menjalankan
`uclamp_rq_inc()` sebelum memanggil hook enqueue.

Untuk task dengan clamp eksplisit, `eas/sched_main.c:sched_queue_task_hook()`
membandingkan batas runqueue dengan nilai yang disimpan `sugov_ext`.
Kode lama membandingkan maksimum tersimpan dengan minimum saat ini.
Commit `e81d080fd843` membandingkan maksimum dengan maksimum. Jika
`enq_dvfs` masih aktif setelah enqueue, `mtk_hook_after_enqueue_task()`
memanggil `cpufreq_update_util()`. Governor tetap memeriksa intervalnya.

| Batas lama → baru (min, maks) | Deteksi lama | Setelah koreksi |
|---|---|---|
| (0, 1024) → (0, 1024) | Berubah | Tetap |
| (512, 512) → (512, 768) | Tetap | Berubah |

Uji terpisah di host membandingkan ekspresi C sebelum dan sesudah patch
dengan hasil yang diharapkan untuk setiap pasangan batas valid dari 0
sampai 1024 dengan langkah 64. Dari 23.409 kombinasi, versi lama salah
menandai 136 perubahan dan melewatkan 136 lainnya. Versi baru cocok
pada semua kombinasi. Uji ini tidak mengukur frekuensi atau latensi.

**Pemilihan OPP.** Pertahankan urutan berikut pada jalur bawaan.

1. `util/cpu_util.c:mtk_effective_cpu_util_total()` menggabungkan beban
   CPU dan boost I/O, menerapkan margin, lalu menjalankan
   `mtk_effective_cpu_util_with_uclamp()` per CPU. Seperti common 7.3,
   batas minimum didahulukan saat melampaui maksimum. Tanpa properti
   `version` di SP20, `init_sched_ctrl()` menonaktifkan dukungan margin
   adaptif dan DVFS grup. Jalur tanpa penyesuaian memakai `map_util_perf()`.
2. `sugov_next_freq_shared()` mengambil nilai terbesar dari CPU yang
   diperhitungkan. Misalnya, beban setelah margin 600 dan 450 dengan
   maksimum 300 dan 800 serta minimum nol menghasilkan 450 dalam kedua
   urutan. `mtk_map_util_freq()` legacy mengabaikan argumen batas CPU
   terakhir saat memetakan nilai itu ke OPP.
3. FPSGO memberi tahu `Adaptive_module_bypass()` saat boost dan memakai
   `FREQ_QOS_MAX` untuk batas frekuensi. `cpufreq_driver_fast_switch()`
   tetap membatasi permintaan sesuai policy, termasuk batas thermal
   yang disalurkan lewat CPUFreq.

**Jalur opsional.** `mtk_effective_cpu_util()` dapat menimpa maksimum
gear dengan maksimum runqueue. Pengaktif `gu_ctrl` dan `cu_ctrl` yang
ditemukan hanya C2PS di repo vendor. Profil X6871 tidak menyertakan
modul itu dalam pilihan Kleaf maupun daftar DLKM. Sakelar terpisah
`curr_task_uclamp_max_ctrl` memakai maksimum task aktif dan runqueue
serta melewati minimum bawaan jika diaktifkan lewat ioctl. Nilai awalnya
nonaktif. Keduanya dibiarkan sampai ada bukti penggunaan di perangkat.

## D9.5 — Topologi dan siklus governor

**Keputusan.** Pertahankan pemilihan CPU oleh MTK dan siklus hidup
`sugov_ext`. Audit manifest `7dc6795` memakai common `01edf3f5566f`,
device `e81d080fd843` dan vendor `1ae0e195893c`.

### Topologi yang dipakai scheduler

DTB dan DTBO stock SP20 (`4a74bdd85d3f`) memetakan CPU 0–3, 4–6
dan 7 ke tiga cluster tanpa node socket atau deskripsi cache per CPU.
Di ARM64, `drivers/base/arch_topology.c:parse_socket()` menempatkan
ketiganya dalam package 0. Parser MTK yang menyamakan package dengan
cluster hanya dikompilasi untuk ARM 32-bit.

Konfigurasi 7.3 yang diperiksa mengaktifkan `SCHED_CLUSTER`, `SCHED_MC`
dan `SCHED_CACHE`, dengan NUMA mati. Tanpa ID atau token LLC dari
firmware, `cpu_coregroup_mask()` memakai cakupan package. Domain MC
bertanda `SD_SHARE_LLC` sudah mencakup seluruh partisi. Di
`kernel/sched/topology.c`, `sd_in_multi_llcs()` membutuhkan domain LLC
tertinggi berisi lebih dari satu CPU dengan induk yang lebih luas.
Karena itu `sched_cache_active` diperkirakan mati.

Uji host menjalankan `cpu_coregroup_mask()`, `cpu_clustergroup_mask()`
dan `sd_in_multi_llcs()` dari common pada model delapan CPU. Dari 255
mask CPU tidak kosong, **0** memenuhi syarat multi-LLC dengan pemetaan
SP20. Sebagai kontrol, **201** memenuhi syarat jika setiap cluster
diberi LLC tersendiri. Model ini tidak membuktikan susunan cache fisik.
Data sysfs HP belum tersedia.

### Pemilihan CPU saat wakeup

1. `select_task_rq_fair()` di common menerima target dari hook Android
   sebelum menjalankan pemilihan bawaan. `eas/sched_main.c` memeriksa
   VIP Loom lalu Task Turbo. `select_turbo_cpu()` memerlukan task turbo
   dan `SUB_FEAT_FLAVOR_BIGCORE`. Jika target sudah valid setelah
   callback Task Turbo, hook selesai.
2. Untuk `WF_TTWU`, EAS+ mencoba memilih CPU kecuali `WF_CURRENT_CPU`
   meminta CPU saat ini dan afinitas mengizinkannya. EAS+ juga punya
   jalur cadangan saat beban berlebih. Common melanjutkan pemilihan
   jika target dari hook masih negatif.
3. `fair.c:mtk_cpus_share_cache()` membandingkan `topology_cluster_id()`
   untuk afinitas wakeup, CPU sebelumnya dan CPU yang baru dipakai.
   Common membedakan LLC (`cpus_share_cache()`) dari sumber daya cluster
   (`cpus_share_resources()`). Mengganti pemeriksaan MTK dengan kesamaan
   LLC saja akan memperluas pilihan lintas cluster tanpa bukti manfaat.

### Pergantian governor dan hotplug

`sugov_start()` memasang `sg_policy` dan hook untuk setiap CPU di
`policy->cpus`. Seperti common, `sugov_stop()` melepas hook, menunggu
RCU dan menuntaskan pekerjaan tertunda bila fast switch mati. CPUFreq
memanggil stop sebelum mengeluarkan CPU dari mask. Jika masih ada CPU
aktif, governor dimulai lagi pada mask yang tersisa.

`sugov_exit()` hanya mengosongkan pointer leader sebelum `call_rcu()`.
Pointer CPU lain bisa tertinggal. Satu-satunya pembaca melalui
`get_cpufreq_policy()` yang ditemukan di kedua repo modul adalah
`get_freq_margin()` dari `dpt_v2_get_uclamped_cpu_util()`. Profil SP20
tidak menyediakan `dpt-info` dan tidak ditemukan pemasang hook DPT v2.
Pertahankan [keputusan D6.1-4](../archive/7.3/MTK-COMMON-D4-D8.md#ditahan-ditolak-dan-known-limitation).
Jika muncul pembaca setelah stop, telusuri
seluruh `related_cpus`, termasuk CPU yang sudah offline saat exit.

## Diagnostik opsional

Gunakan hanya langkah yang menjawab gejala atau klaim yang sedang
diperiksa. Untuk keterlambatan frekuensi, mulai dari policy terdampak.
Untuk dugaan regresi performa, bandingkan beban yang sama pada revisi
sebelum dan sesudah perubahan. Pilih metrik yang relevan seperti waktu
frame, migrasi CPU atau energi per sesi. Trace, pengujian terpisah pada
60 dan 120 Hz serta benchmark A/B bukan syarat penyelesaian D9.
Klaim peningkatan performa tetap memerlukan data pembanding.

Jika perlu memeriksa D9.5 di HP, cocokkan cache tingkat terakhir dengan
nama dan mask domain dari `/proc/schedstat`. Saat DT tidak menjelaskan
cache, `cacheinfo` ARM64 dapat menganggap semua tingkat di atas L1
dipakai bersama. Nilai `llc_balancing/enabled` di debugfs hanya menunjukkan
preferensi pengguna. Keduanya belum cukup untuk menyimpulkan aktivasi.

```sh
for d in /sys/devices/system/cpu/cpu[0-9]*/cache/index*; do
    [ -r "$d/shared_cpu_list" ] || continue
    printf '%s L%s %s %s\n' "$d" "$(cat "$d/level")" \
        "$(cat "$d/type")" "$(cat "$d/shared_cpu_list")"
done
awk '/^cpu[0-9]+ / {cpu=$1} /^domain[0-9]+ / {print cpu, $1, $2, $3}' /proc/schedstat
```

Init stock meminta `sugov_ext` untuk policy 0, 4 dan 7. Baca kembali
setelah boot dan saat beban berjalan untuk mendeteksi perubahan oleh
userspace. Jalankan dari shell Android dengan akses baca sysfs.

```sh
base=/sys/devices/system/cpu/cpufreq
for n in 0 4 7; do
    p="$base/policy$n"
    echo "$p"
    for f in related_cpus affected_cpus scaling_driver scaling_governor \
             cpuinfo_transition_latency scaling_min_freq scaling_max_freq scaling_cur_freq; do
        printf '%s = ' "$f"
        cat "$p/$f"
    done
    for d in "$p/sugov_ext" "$base/sugov_ext"; do
        for f in up_rate_limit_us down_rate_limit_us; do
            if [ -r "$d/$f" ]; then
                printf '%s = ' "$d/$f"
                cat "$d/$f"
            fi
        done
    done
done
```

Catat latensi dalam ns, interval naik/turun dalam µs dan frekuensi dalam
kHz. Jika atribut tidak tersedia, tulis *tidak terbaca*. Bila governor
lain aktif, cari penyebabnya sebelum mengaitkan perilaku dengan `sugov_ext`.

Periksa event yang tersedia di tracefs. Korelasikan perubahan batas
CPUFreq dengan `sugov_ext_util`, `sugov_ext_util_freq`, `power:cpu_frequency`,
`sched_wakeup` dan `sched_migrate_task`. Bedakan permintaan governor,
target setelah pembatasan CPUFreq dan transisi yang dilaporkan driver.
Panggilan trace `sugov_ext_limits_changed` di `sugov_limits()` saat ini
berada di dalam `#if 0`. Gunakan event batas CPUFreq jika tersedia.

## Riwayat keputusan

| Tanggal UTC | Tahap | Revisi dan bukti | Keputusan | Berikutnya |
|---|---|---|---|---|
| 2026-12-17 | Perencanaan | [Acuan kode](#acuan-kode) dan audit D5.4 | Pertahankan jalur legacy MT6895 dan tuning bawaan | D9.0, rekam policy 0/4/7 |
| 2026-12-17 | Revisi rencana | Acuan awal `4a2adaf` | Jadikan pengukuran perangkat opsional dan verifikasi kandidat secara gabungan | D9.1 lalu D9.3 |
| 2026-12-17 | D9.2 | Tinjauan ulang `9d13223` terhadap common 7.3 | Masukkan kedua jalur cadangan ke urutan utama dalam dua commit terpisah | D9.1 → D9.2-1 → D9.2-2 → D9.3 |
| 2026-12-17 | D9.1 | Device `892e0e99e6f4`, tinjauan alur policy tunggal dan bersama | Pisahkan sinyal deadline dan lewati kedua interval untuk pembaruan paksa | D9.2-1 |
| 2026-12-17 | D9.2-1 | Device `431810855d8a` | Gunakan latensi bawaan CPUFreq untuk nilai nol setelah mask 16 bit | D9.2-2 |
| 2026-12-17 | D9.2-2 | Device `c99dce575c33` | Pakai kapasitas CPU untuk pemetaan cadangan pada policy tunggal | D9.3 |
| 2026-12-17 | D9.3 | Device `1ea17fa90c11`, tinjauan alur EAS+ | Koreksi utilisasi dan beban runnable secara terpisah seperti common 7.3 | D9.4 |
| 2026-12-17 | D9.4 | Device `e81d080fd843`, audit FPSGO v8 dan uji ekspresi C | Perbaiki deteksi perubahan maksimum saat enqueue dan pertahankan agregasi per CPU | D9.5 jika relevan, lalu D9.6 |
| 2026-12-17 | D9.5 | DT stock SP20, model 255 mask dan audit pembaca `sg_policy` | Pertahankan afinitas cluster dan keputusan D6.1-4 tanpa patch | D9.6 |
| 2026-12-17 | D9.6 | Build gabungan, pemeriksaan scheduler dan ABI lokal 8/8 | Integrasi kode selesai | Uji perangkat dengan P4 sebagai rujukan boot |
| 2026-12-18 | D9.6 | KernelSU `boot_a` SHA-256 `4578a1a6…`, Build ID `7f84ce16…`, policy 0/4/7 dan UI | Uji perangkat lulus; lanjutkan uji subsistem | Pembanding performa atau uji fungsional lain |
