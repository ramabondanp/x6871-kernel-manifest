<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Simulasi host 7.3

Direktori ini memuat simulasi dan pemeriksaan host yang **membutuhkan salinan build**
(`lab`). Tanpa lab, berkas di sini hanya dapat diperiksa secara statis:
sintaks Bash/Python, pasangan skrip dengan sumber C, dan path relatif.
Prosedur bersama, variabel `profil`, `lab`, `work` dan `audit`, serta
pemilihan pemeriksaan ada di [matriks validasi](../../../docs/7.3/validation/README.md).

Unit test yang tidak memerlukan lab tetap berada di
[`tests/`](../../../tests/README.md) akar repo manifest. Perintah
`python3 -B tools/run-tests.py` dari akar manifest hanya menjalankan
kelompok itu. Jalankan simulasi di bawah secara terpisah dari `ws`.

Setiap skrip membuka sumber C pendamping lewat `Path(__file__).with_name(...)`
atau `dirname "$0"`. Jalankan skrip di tempatnya dan pertahankan pasangan
skrip serta C dalam satu subdirektori. Jangan menyalin skrip ke luar
direktori ini.

## Subdirektori

| Direktori | Berkas | Input utama |
|---|---|---|
| [binder/](binder/) | `check-defer.py`, `check-binder.sh` | `$lab`. `check-defer.py` memakai `rustc` dari `ws/toolchain`. |
| [boot/](boot/) | `qemu_arm64.py`, `qemu_log.py`, `qemu_modules.py`, `qemu_vm.py`, `qemu_dump.py`, `arm64-init.c`, `arm64-ashmem.h`, `arm64-binder.h`, `arm64-churn.h`, `arm64-kselftest.h`, `arm64-memory.h`, `arm64-modules.h`, `arm64-sched.h`, `arm64-suspend.h`, `bisect_arm64.py` | [QEMU ARM64](../../../docs/7.3/validation/qemu.md) dengan paket hasil audit lokal dan direktori laporan baru. |
| [boot/](boot/) | `check-firmware.py` | Menerima `$lab/common`. |
| [boot/](boot/) | `stall.pbtxt` | Konfigurasi Perfetto untuk merekam [awal boot di perangkat](../../../docs/7.3/validation/boot.md#boot-003), bukan input skrip. |
| [camera/](camera/) | `check-jpeg.py`, `jpeg-sim.c` | `$lab/kernel_device_modules-7.3` |
| [camera/](camera/) | `check-ccd.py`, `ccd-ref.c` | `$lab/vendor/mediatek/kernel_modules` atau checkout vendor. Memeriksa referensi dma-buf saat buffer kamera dilepas. |
| [camera/](camera/) | `check-buf-prepare.py`, `buf-prepare.c` | Tree vendor dan common untuk [CAM-009](../../../docs/7.3/subsystems/camera.md#cam-009) |
| [charging/](charging/) | `check-tcpc-lifecycle.py`, `tcpc-lifecycle.c`, `tcpc-notifier.c`, `check-mtu3-pd.py`, `mtu3-pd.c` | `$lab` |
| [charging/](charging/) | `check-pt-poweroff.py` | `$lab/kernel_device_modules-7.3` untuk [CHG-006](../../../docs/7.3/subsystems/charging.md#chg-006) |
| [display/](display/) | `check-display.py`, `display.c`, `gamma.c`, `hbm.c`, `iris.c`, `iris-send.c`, `iris-abyp.c`, `check-drm-pm.py`, `drm-pm.c`, `check-fence.py`, `fence.c`, `fence.pbtxt` | Skrip menerima `$lab`. `fence.pbtxt` dipakai Perfetto saat merekam di perangkat, bukan sebagai input skrip. |
| [gpu/](gpu/) | `check-mali.py`, `mali.c` | `$lab/vendor/mediatek/kernel_modules` atau checkout vendor untuk [GPU-004](../../../docs/7.3/subsystems/gpu.md#gpu-004) |
| [integration/](integration/) | `check-tcpc-camera.py`, `tcpc-camera.c` | `$lab` untuk uji gabungan TCPC dan sensor kamera |
| [integration/](integration/) | `check-dpmaif.py`, `dpmaif.c` | `$lab` untuk permintaan DRAM modem MT6895 |
| [integration/](integration/) | `check-videogo.py`, `videogo.c` | `$lab` untuk uji VideoGo dan codec |
| [integration/](integration/) | `check-usb-audio.py`, `usb-audio.c` | `$lab` untuk format PCM dan pemulihan USB Audio |
| [memory/](memory/) | `check-swap.sh`, `swap-reclaim.c` | `$lab` dan [`swap-reclaim-reserve.patch`](memory/swap-reclaim-reserve.patch) sebagai pembanding varian tanpa cadangan tabel |
| [power/](power/) | `check-genpd-idle.py`, `genpd-idle.c`, `genpd-idle-init.c` | Direktori output build yang memuat `lab` dan `work/dist/Image`, serta `qemu-system-aarch64` dan `pahole`. Memakai flag dari `init_scp()` di `mtk-scpsys.c` dan memeriksa bahwa domain menganggur dimatikan. |
| [scheduler/](scheduler/) | `check-init.py`, `init.c`, `check-trans-sched.py`, `trans-sched-host.c`, `trans-sched.c`, `check-scheduler.sh`, `check-task-turbo.sh` | Init Task Turbo dan VIP memakai `$lab`. Transsion UX memakai tree device dan `trans_sched.ko` stock 165SP09. [Pemeriksaan scheduler dan DVFS](../../../docs/7.3/subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs) memakai hasil build `full`. |
| [scheduler/](scheduler/) | `check-trans-balance.sh`, `trans-balance.c` | Tree device dan opsional tree pembanding untuk [uji antrean UX](../../../docs/7.3/subsystems/scheduler.md#uji-antrean-ux-di-host) |
| [scheduler/](scheduler/) | `check-trans-sched-vm.sh`, `trans-sched-vm.c`, `trans-sched-vm-init.c`, `trans-balance-vm.c`, `trans-hooks-vm.c`, `trans-sched-vm.config` | `$lab` dan QEMU x86_64 untuk [uji konkurensi UX](../../../docs/7.3/subsystems/scheduler.md#uji-konkurensi-ux-di-vm) |
| [scheduler/](scheduler/) | `check-sugov-start.py`, `sugov-start.c` | `$lab` atau tree device untuk [SCHED-004](../../../docs/7.3/subsystems/scheduler.md#sched-004) |
| [scheduler/](scheduler/) | `check-pause-clock.py`, `pause-clock.c` | Tree device dan common untuk [SCHED-006](../../../docs/7.3/subsystems/scheduler.md#sched-006) |
| [scheduler/](scheduler/) | `check-pause-wake.py`, `pause-wake.c` | Tree device untuk [SCHED-006](../../../docs/7.3/subsystems/scheduler.md#sched-006) |
| [scheduler/](scheduler/) | `check-sbe.py`, `sbe.c` | `$lab` dan opsional `mtk_sbe.ko` stock 165SP09 untuk [SCHED-003](../../../docs/7.3/subsystems/scheduler.md#sched-003) |
| [scheduler/](scheduler/) | `check-psi-proxy.py`, `psi-proxy.c`, `psi-proxy-init.c` | Direktori output build yang memuat `lab` dan `work/dist/Image`, serta `qemu-system-aarch64`. Memeriksa PSI saat proxy execution menidurkan tugas yang menunggu memori. |
| [thermal/](thermal/) | `check-lvts.py`, `lvts.c` | `$lab/kernel_device_modules-7.3`, `soc_temp_lvts.ko` stock 165SP09 dan `pyelftools` untuk [THERM-002](../../../docs/7.3/subsystems/thermal.md#therm-002) |
| [vfs/](vfs/) | `check-nomount.py` | `$lab` |
| [vfs/](vfs/) | `check-nomount-vm.sh`, `nomount-vm.c`, `nomount-vm-init.sh`, `nomount-vm.config` | `$lab` dan QEMU x86_64 untuk [VFS-001](../../../docs/7.3/subsystems/nomount.md#vfs-001) |

Rincian input, prosedur per subsistem dan batas uji ada di
[halaman subsistem](../../../docs/7.3/subsystems/) serta
[validasi boot](../../../docs/7.3/validation/boot.md) dan
[regresi](../../../docs/7.3/validation/regression.md).

## Menulis uji regresi

1. Cari skrip untuk subsistem di tabel. Tambahkan kasus di sana bila
   pemicu dan inputnya sama. Untuk skrip baru, cantumkan dependensi,
   argumen dan cara menjalankannya di indeks dan halaman subsistem.
2. Ambil fungsi dari sumber di `lab`. Hentikan tes bila fungsi atau
   konfigurasi yang dicari tidak ditemukan. Buat pembanding hanya di
   direktori sementara di bawah `$TMPDIR`. Pertahankan isi `lab`,
   `work` dan `audit`.
3. Simulasikan hanya layanan yang diperlukan. Misalnya,
   [gamma.c](display/gamma.c) merekam alamat dan nilai perintah CMDQ
   dari fungsi DRM asli. Periksa hasil normal, kondisi batas serta
   pemulihan setelah gagal. Hentikan skrip dengan kode keluar selain
   nol bila hasil menyimpang.
4. Pastikan kasus uji mendeteksi perilaku yang salah. Jalankan masukan
   yang sama pada pembanding dan kandidat. Bila membandingkan hasil
   GCC dan Clang, jalankan kedua varian dengan tiap compiler.

### Contoh panel dan swap

Dari `ws`, [siapkan variabel dan lab](../../../docs/7.3/validation/README.md#lingkungan-uji-host)
sesuai pin. Pilih skrip yang relevan. Contoh ini menjalankan keduanya.

```bash
(
    set -eu
    for cc in gcc "$PWD/toolchain/bin/clang"; do
        HOSTCC="$cc" python3 -B "$profil/tests/display/check-display.py" "$lab"
        HOSTCC="$cc" "$profil/tests/memory/check-swap.sh" "$lab"
    done
)
```

Uji panel memeriksa perintah dan status saat mode kecerahan tinggi
(HBM) dinyalakan dan dimatikan. [Uji swap](memory/check-swap.sh)
membandingkan alokasi dengan dan tanpa cadangan tabel pada salinan
`mm/swapfile.c`. Kedua varian harus memenuhi ekspektasi masing-masing.

### Menjalankan kernel di VM

Untuk memeriksa kernel hasil relink, ikuti [uji ARM64 dan deteksi panic](../../../docs/7.3/validation/qemu.md).
Untuk perilaku VFS khusus NoMount,
ikuti [prasyarat dan perintah NoMount](../../../docs/7.3/subsystems/nomount.md#uji-host-nomount).
Skrip `check-nomount.py` memeriksa sumber. Skrip `check-nomount-vm.sh`
menjalankan kernel uji di QEMU dan membuat ulang image disk serta log
di `$TMPDIR/nomount-vm/`. Simpan bukti yang diperlukan sebelum mengulang.
Gunakan disk uji terpisah dari data host. Tetapkan batas waktu dan
periksa penanda selesai, hasil tiap kasus serta log kernel sebelum
menyatakan lulus.
