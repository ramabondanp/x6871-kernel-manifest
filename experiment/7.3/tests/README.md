<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Simulasi host 7.3

Direktori ini memuat simulasi dan pemeriksaan host yang **membutuhkan salinan build**
(`lab`). Tanpa lab, berkas di sini hanya dapat diperiksa secara statis:
sintaks Bash/Python, pasangan skrip dengan sumber C, dan path relatif.
Prosedur bersama, variabel `profil`, `lab`, `work` dan `audit`, serta
pemilihan pemeriksaan ada di [matriks validasi](../../../docs/7.3/validation/README.md).

Unit test lintas profil yang tidak memerlukan lab tetap berada di
[`tests/`](../../../tests/README.md) akar repo manifest.

```bash
cd "$MANIFEST_ROOT"
export TMPDIR="$HOME/tmp"
python3 -B tools/run-tests.py
```

Setiap skrip membuka sumber C pendamping lewat `Path(__file__).with_name(...)`
atau `dirname "$0"`. Jalankan skrip di tempatnya dan pertahankan pasangan
skrip serta C dalam satu subdirektori. Jangan menyalin skrip ke luar
direktori ini.

## Subdirektori

| Direktori | Berkas | Input utama |
|---|---|---|
| [binder/](binder/) | `check-defer.py`, `check-binder.sh` | Lab dan toolchain Rust untuk antrean reply Binder. `check-binder.sh` memerlukan objek dari `check-scheduler.sh --m2`. |
| [boot/](boot/) | `check-firmware.py`, `check-vintf-uname.sh`, `vintf-uname.c` | Firmware menerima `$lab/common`. VINTF menerima `$work` dari M4. |
| [camera/](camera/) | `check-jpeg.py`, `jpeg-sim.c` | `$lab/kernel_device_modules-7.3` |
| [charging/](charging/) | `check-tcpc-lifecycle.py`, `tcpc-lifecycle.c`, `tcpc-notifier.c`, `check-mtu3-pd.py`, `mtu3-pd.c` | `$lab` |
| [display/](display/) | `check-display.py`, `display.c`, `gamma.c`, `check-drm-pm.py`, `drm-pm.c`, `check-fence.py`, `fence.c`, `fence.pbtxt` | Skrip menerima `$lab`. `fence.pbtxt` dipakai Perfetto saat merekam di perangkat, bukan sebagai input skrip. |
| [integration/](integration/) | `check-tcpc-camera.py`, `tcpc-camera.c` | `$lab` untuk uji gabungan TCPC dan sensor kamera |
| [integration/](integration/) | `check-dpmaif.py`, `dpmaif.c` | `$lab` untuk permintaan DRAM modem MT6895 |
| [integration/](integration/) | `check-videogo.py`, `videogo.c` | `$lab` untuk uji VideoGo dan codec |
| [integration/](integration/) | `check-usb-audio.py`, `usb-audio.c` | `$lab` untuk format PCM dan pemulihan USB Audio |
| [memory/](memory/) | `check-swap.sh`, `swap-reclaim.c` | `$lab` dan [`swap-reclaim-reserve.patch`](memory/swap-reclaim-reserve.patch) sebagai pembanding varian tanpa cadangan tabel |
| [scheduler/](scheduler/) | `check-init.py`, `init.c`, `check-trans-sched.py`, `trans-sched-host.c`, `trans-sched.c`, `check-scheduler.sh`, `check-task-turbo.sh` | Init Task Turbo dan VIP memakai `$lab`. Transsion UX memakai tree device dan `trans_sched.ko` stock 165SP09. [Pemeriksaan scheduler dan DVFS](../../../docs/7.3/subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs) memakai hasil build `full`. |
| [scheduler/](scheduler/) | `check-sbe.py`, `sbe.c` | `$lab` dan opsional `mtk_sbe.ko` stock 165SP09 untuk [SCHED-003](../../../docs/7.3/subsystems/scheduler.md#sched-003) |
| [vfs/](vfs/) | `check-nomount.py` | `$lab` |
| [vfs/](vfs/) | `check-nomount-vm.sh`, `nomount-vm.c`, `nomount-vm-init.sh`, `nomount-vm.config` | `$lab` dan QEMU x86_64 untuk [VFS-001](../../../docs/7.3/subsystems/nomount.md#vfs-001) |

Rincian input, prosedur per subsistem dan batas uji ada di
[halaman subsistem](../../../docs/7.3/subsystems/) serta
[validasi boot](../../../docs/7.3/validation/boot.md) dan
[regresi](../../../docs/7.3/validation/regression.md).

## Catatan

- Simulasi runtime belum diulang pada reorganisasi ini karena lab tidak
  tersedia; verifikasi hanya statis dan melalui unit test akar repo.
- Simulasi mengompilasi cuplikan sumber kernel dengan compiler host. Hasil
  lulus tidak menggantikan build kernel, audit ABI lokal 8/8 atau uji boot.
- Jalankan kedua varian bila skrip membandingkan dua perilaku, misalnya
  `memory/check-swap.sh` dan `scheduler/check-trans-sched.py` dengan GCC
  serta Clang, lalu bandingkan pada input yang sama.
