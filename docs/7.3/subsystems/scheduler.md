<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Scheduler dan DVFS · X6871 7.3

[Indeks isu](../TRACKER.md) · [Bukti dan batas uji](../STATUS.md#transsion-ux)

Ikuti permintaan HAL ke `trans_sched` dan beban runnable ke `sugov_ext`. Periksa [integrasi D9](../../archive/7.3/SCHED-DVFS-D9.md#integrasi-d96) pada policy 0, 4 dan 7.

## Investigasi

### SCHED-001

**Transsion UX dan SET_TARGET** · Diterapkan

HAL sudah mengakses `/dev/trans_sched`. Dari 65 kegagalan
`SET_TARGET`, 59 memakai `0x4000ff` dan enam memakai `0x500440`.
Kedua tag itu belum diterima port awal.

```text
12-19 23:54:03.098  1678  1678 D uas-service: curr state: 1, new state: 2047
12-19 23:54:13.028  1678  2850 E uas-service: ioclt error: fd=4 cmd=1075336211 ux_data->pid=2377 ux_data->ux_tags=0x4000ff
12-19 23:54:15.329  1678  1700 E uas-service: ioclt error: fd=4 cmd=1075336211 ux_data->pid=3490 ux_data->ux_tags=0x500440
```

Port mempertahankan akses ioctl untuk HAL 64-bit dengan UID efektif root.
Permintaan `0x7ff` mengaktifkan UX dan Binder satu arah (`0x3`).
`0x4000ff` memasang penanda pengirim tanpa menaikkan prioritas.
`0x400000` melepas penanda saja. `0x500440` juga meminta prioritas UX.

Untuk propagasi ke thread penerima, lihat [BINDER-001](binder.md#binder-001).

Port belum mencakup pewarisan UX Binder sinkron, pemilihan calon penerima
sebelum pengiriman, jalur khusus SurfaceFlinger, futex, lock, boost berkala,
penyeimbangan beban dan XMU. Pada uji 165SP09, periksa dua tag di atas
serta pelepasan prioritas setelah pergantian aplikasi dan saat thread
keluar. Bandingkan latensi frame, daya dan suhu pada beban yang sama.
Lihat [batas simulasi](../STATUS.md#transsion-ux).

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

## Simulasi Transsion UX

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Dari root workspace Repo, gunakan lab `full` yang sudah diselaraskan
dengan pin aktif. Perubahan Binder satu arah membutuhkan pin device
yang memuat konsumennya. Siapkan sumber tanpa kompilasi kernel.

```bash
profil="$MANIFEST_ROOT/experiment/7.3"
"$profil/build-kernelsu.sh" --prepare-only
lab=../out-7.3/lab
```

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
        python3 -B "$profil/tests/check-trans-sched.py" \
            "$lab/kernel_device_modules-7.3" "${stock[@]}" --cc "$cc"
    done
)
```

[Skrip](../../../experiment/7.3/tests/check-trans-sched.py) menjalankan
jalur ioctl, callback Binder satu arah dan keputusan setelah VIP
di host dengan layanan kernel tiruan. Skrip memeriksa SHA-256 modul stock lalu mengeksekusi blok ARM64
terpilih di Unicorn tanpa memuat modul ke kernel. Lihat [hasil dan batas
uji](../STATUS.md#transsion-ux) sebelum menilai [perilaku HAL](#sched-001).

## Pemeriksaan scheduler dan DVFS

Untuk perintah host, gunakan Bash dari `ws` dan [siapkan variabel profil](../validation/README.md#lingkungan-uji-host).

Setelah build [Single Boot](../BUILD.md#iterasi-single-boot-kernelsu-73) atau `build-full.sh "$lab" audit`, jalankan pemeriksaan
opsional ini dari workspace Repo yang sama.

```bash
"$profil/tools/checks/check-scheduler.sh" "$lab"
```

Skrip mencocokkan hash empat modul runtime dengan inventaris audit, memeriksa
simbol scheduler, EAS+, CPUFreq serta PELT, lalu membandingkan layout `rq`
GKI dengan tiga konsumen. Pemeriksaan ini memakai hasil `full` tanpa kompilasi.
Uji respons frekuensi dan migrasi tetap memerlukan [perangkat](../../archive/7.3/SCHED-DVFS-D9.md#diagnostik-opsional).

Untuk diagnosis terpisah Task Turbo dan Binder, siapkan aturan DDK profil
`minimal` lebih dulu. Jalankan `"$profil/tools/checks/check-scheduler.sh" --m2 "$lab"`
agar objek diagnosis tersedia di `$lab/out`, lalu gunakan
[check-task-turbo.sh](../../../experiment/7.3/tools/checks/check-task-turbo.sh) atau
[check-binder.sh](../../../experiment/7.3/tools/checks/check-binder.sh) dengan argumen `"$lab"`.
Skrip Binder menguji simbol dan membandingkan hash KCFI sembilan
pasangan hook dan callback pada empat modul konsumen.
Contoh dalam arsip memakai lokasi skrip lama.
