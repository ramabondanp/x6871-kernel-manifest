<!-- SPDX-License-Identifier: GPL-2.0-only -->

# D9 — Modernisasi scheduler dan DVFS X6871 di Linux 7.3

**Status awal · 17 Desember 2026 (UTC)** — Analisis sumber selesai.
Implementasi, build dan pengukuran D9 belum dimulai. Langkah berikutnya
adalah mengumpulkan data acuan D9.0 untuk ketiga kebijakan CPUFreq.

Tujuannya agar CPU merespons perubahan batas frekuensi tepat waktu dan
EAS+ memperkirakan beban migrasi dengan benar. Pertahankan `sugov_ext`,
tabel frekuensi dan kapasitas MT6895, FPSGO, Task Turbo, margin adaptif
dan kendali thermal. Gunakan setelan bawaan selama membandingkan algoritma.

## Papan progres

| Tahap | Prioritas | Status | Bukti untuk mengambil keputusan |
|---|---|---|---|
| D9.0 · Data acuan | Awal | Belum mulai | Governor, batas, latensi, topologi dan trace per policy |
| D9.1 · Pembaruan wajib | P0 | Menunggu D9.0 | Jeda dari perubahan batas ke target dan frekuensi aktual |
| D9.2 · Latensi dan kapasitas | P0 / P1 | Bersyarat | Nilai register nol atau jalur pemetaan cadangan terbukti terpakai |
| D9.3 · Prediksi beban EAS+ | P1 | Menunggu D9.0 | Perbandingan prediksi CPU asal dan tujuan untuk task yang sama |
| D9.4 · Uclamp dan FPSGO | P1 | Bersyarat | Batas gear aktif, nilai setelah clamp dan OPP yang dipilih |
| D9.5 · Penempatan dan siklus governor | P2 | Ditahan | Topologi LLC, jalur hook aktif atau pembaca setelah governor berhenti |
| D9.6 · Evaluasi akhir | Akhir | Menunggu kandidat | Perbandingan A/B dan keputusan per perubahan |

Prioritas menunjukkan urutan investigasi. Tutup kandidat dengan alasan
jika syaratnya tidak terpenuhi. Catat perubahan status di tabel dan
tambahkan bukti ke [riwayat keputusan](#riwayat-keputusan).

## Acuan kode

| Komponen | Revisi awal |
|---|---|
| Manifest | `d5912a7` |
| Android common 7.3.5 | `01edf3f5566f` dengan [seri patch X6871](../../experiment/7.3/patches/common-7.3/series) |
| Modul device / vendor | `8d6751cb875a` / `1ae0e195893c` sesuai [full.lock](../../experiment/7.3/full.lock) |

D9 melanjutkan [audit CPUFreq D5.4](MTK-COMMON-PLAN.md#d54-cpufreq-dan-dvfs).
Commit device `b872f53d1f85` sudah memasangkan barrier pada `limits_changed`.
DT stock tidak menyediakan `dpt-info`, sehingga penelusuran dimulai dari
jalur legacy. Driver `mediatek-cpufreq-hw` menyediakan `fast_switch`.
Perubahan `bw_max` untuk `adjust_perf` di 7.3 tidak digunakan driver ini.

Nama berkas scheduler MTK di bawah relatif terhadap
`drivers/misc/mediatek/sched/` di repo device. Pembanding utama di common
adalah `kernel/sched/cpufreq_schedutil.c` dan `kernel/sched/fair.c`.

## D9.0 — Rekam kondisi awal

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

## D9.1 — Pembaruan batas dan deadline

Di `sugov/cpufreq_sugov_main.c`, `sugov_should_update_freq()` meloloskan
perubahan batas. Namun `sugov_update_next_freq()` memeriksa interval
naik/turun sebelum `need_freq_update`. Selain itu, `ignore_dl_rate_limit()`
memakai `limits_changed` untuk kenaikan kebutuhan SCHED_DEADLINE.

- Ukur kasus batas maksimum turun, minimum naik dan bandwidth deadline
  meningkat di dalam interval pembatas. Bandingkan policy bersama dan tunggal.
- Bila pembaruan tertunda, pisahkan sinyal deadline dari perubahan batas
  seperti di `schedutil`. Izinkan pembaruan wajib pada callback yang sah
  berikutnya. Pertahankan kedua interval untuk perubahan beban biasa.
- Periksa kasus target mentah tetap sama saat batas berubah. CPUFreq
  menerapkan batas di `cpufreq_driver_fast_switch()` setelah pemetaan MTK.
  Melewatkan pemanggilan driver hanya karena target mentah sama bisa
  menghilangkan pembaruan batas. Periksa juga permintaan paksa vendor.

## D9.2 — Dua jalur cadangan

**Latensi transisi.** Di `drivers/cpufreq/mediatek-cpufreq-hw_main.c`,
register `REG_FREQ_LATENCY` bernilai nol menghasilkan `~0U & 0xffff`.
Helper `cpufreq_policy_transition_delay_us()` menambah 50% dengan pembulatan
ke bawah bila `transition_delay_us` tidak ditentukan.

| Jika register nol | Latensi driver | Interval awal governor |
|---|---:|---:|
| MTK saat ini | 65 535 µs | 98 302 µs |
| Pembanding common `drivers/cpufreq/mediatek-cpufreq-hw.c` | 1 000 µs | 1 500 µs |

Angka ini hasil perhitungan. Konfirmasi nilai register dan kemungkinan
override userspace sebelum mengusulkan `CPUFREQ_DEFAULT_TRANSITION_LATENCY_NS`.
Pertahankan nilai hardware yang valid.

**Kapasitas CPU tunggal.** `sugov_update_single_freq()` menghitung
`max_cap` tetapi meneruskan `sg_cpu->max` yang belum diisi pada jalur
legacy. Jika `mtk_map_util_freq()` menghasilkan nol, `map_util_freq()`
memakai kapasitas itu sebagai pembagi. Periksa keterjangkauan jalur ini
dan evaluasi penggunaan `max_cap` seperti upstream, terpisah dari latensi.

## D9.3 — Prediksi migrasi pada EAS+

`util/cpu_util.c:mtk_cpu_util_next()` mengambil maksimum `util_avg` dan
`runnable_avg` sebelum mengoreksi kontribusi task. Common 6.18 dan 7.3
mengoreksi kedua nilai secara terpisah, lalu mengambil maksimum.

Bandingkan hasil untuk CPU asal, tujuan, CPU lain dan kasus tanpa migrasi
di `fair.c:eenv_pd_max_util()`. Pertahankan sakelar runnable boost,
`UTIL_EST` dan batas kapasitas khusus MTK selama eksperimen. Jalur langsung
`sugov_get_util()` memakai task kosong sehingga koreksi migrasi ini terutama
memengaruhi pilihan CPU oleh EAS+. Ukur perubahan pilihan CPU dan energi.

## D9.4 — Uclamp dan FPSGO

`mtk_effective_cpu_util()` dapat menimpa batas gear dengan batas runqueue.
Telusuri `gu_ctrl`, `cu_ctrl`, clamp task aktif, margin adaptif dan
`mtk_effective_cpu_util_with_uclamp()` sampai pemilihan OPP. Jalur legacy
`sugov/nonlinear_opp_cap.c:mtk_map_util_freq()` memakai utilisasi yang
sudah diproses dan mengabaikan argumen min/max.

Bandingkan beban satu CPU dan beberapa CPU dengan clamp berbeda dalam
satu policy. Periksa apakah batas hilang sebelum agregasi. Hindari
menerapkan clamp dua kali atau memakai batas CPU terakhir untuk seluruh
cluster. Catat interaksi dengan boost FPSGO dan batas thermal.

## D9.5 — Topologi dan siklus governor

- Petakan domain last-level cache (LLC) dari `shared_cpu_list` di sysfs
  dan cocokkan dengan `kernel/sched/topology.c`. Aktivasi `sched_cache`
  memerlukan beberapa domain LLC. Jumlah policy CPUFreq saja tidak cukup.
  Telusuri kapan Task Turbo atau EAS+ memilih CPU di `eas/sched_main.c`
  dan kapan scheduler umum melanjutkan pemilihan.
- Pertahankan keputusan D6.1-4 untuk `sugov_exit()` selama belum ada
  pembaca aktif setelah stop. Jika ditemukan, periksa umur pointer
  `sg_policy` di semua CPU terkait saat pergantian governor dan hotplug.

## D9.6 — Evaluasi dan keputusan

Bandingkan acuan dengan satu perubahan per kandidat. Gunakan varian boot,
ROM, setelan daya, suhu awal dan beban yang sama. Ulangi skenario pada
60 dan 120 Hz secara terpisah. Catat jumlah pengulangan dan variasi hasil.

| Skenario | Ukuran pembanding |
|---|---|
| Buka aplikasi, scroll dan pindah aplikasi | Waktu frame p50/p95/p99, frame terlambat, migrasi antarcluster |
| Game dengan FPSGO dan beban latar | Waktu frame, waktu di tiap OPP, energi per sesi, suhu dan awal throttling |
| Perubahan QoS dan thermal | Jeda perubahan batas ke transisi, kepatuhan terhadap batas baru |
| Idle, layar mati/nyala dan resume | Konsumsi saat idle, frekuensi yang tertahan, peringatan kernel |

Untuk kandidat perangkat, ikuti [panduan build](BUILD.md) dan
[kebijakan ABI lokal](PLAN.md#abi-lokal-x6871). Commit perubahan modul
langsung di repo sumber, perbarui pin manifest dan pisahkan patch common
jika diperlukan. Catat hasil build dan audit ABI lokal 8/8 beserta
status perangkat di [STATUS.md](STATUS.md). Tautkan bukti dari sini.

Terima perubahan bila masalah sasaran teratasi dan tidak muncul regresi
berulang pada beban kontrol. Jika hasil masih dalam variasi acuan, tandai
belum konklusif. Jika batas thermal dilanggar, terjadi hang atau muncul
regresi konsisten, kembalikan kandidat ke pin terakhir yang lolos.

## Riwayat keputusan

| Tanggal UTC | Tahap | Revisi dan bukti | Keputusan | Berikutnya |
|---|---|---|---|---|
| 2026-12-17 | Perencanaan | [Acuan kode](#acuan-kode) dan audit D5.4 | Pertahankan jalur legacy MT6895 dan tuning bawaan | D9.0, rekam policy 0/4/7 |
