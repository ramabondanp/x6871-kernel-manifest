<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Memilih pemeriksaan 7.3

[Status kandidat](../STATUS.md) · [Identitas target](../firmware/165SP09/README.md) · [Kontrak ABI](../ABI.md)

Mulai dari [pengujian tanpa perangkat](#pengujian-tanpa-perangkat).
Pilih prosedur sesuai perubahan dan bukti yang diperlukan.

| Perubahan atau gejala | Prosedur | Bukti yang dicari |
|---|---|---|
| Manifest, dokumentasi | Dari root manifest jalankan `python3 -B tools/check-doc-links.py` dan `python3 -B tools/run-tests.py` | Tautan dan indeks lengkap. Catat tes gagal atau dilewati. |
| Fork, seri patch, ABI | [Pin](../../../profiles/7.3/MODULES.md), [verifikasi ABI](../build/audit.md#verifikasi-abi-lokal) | Sumber tepat, impor tercakup, `report.json` sesuai paket, delta STG ditinjau |
| UAPI dan kesetaraan fitur | [Audit fitur dan UAPI](../build/audit.md#audit-fitur-dan-uapi) | JSON selisih, perintah/flag/daftar muat cocok; batas statis dicatat |
| Relink, pemulihan output | [Relink](../build/single-boot.md#relink) dan [iterasi](../build/README.md#iterasi-berikutnya) | Hash paket, aturan invalidasi, ukuran dan pembanding |
| Panic, boot ARM64 dan stres kernel | [QEMU ARM64](#qemu-arm64) | PID 1, swap ZRAM, Binder, KUnit, muat seluruh modul paket, jejak panic dan lokasi kode |
| Init, firmware, VINTF | [Host dan recovery](boot.md#pemeriksaan-firmware-m61), [VINTF](boot.md#bootloop-vintf-android-16) | Urutan muat, deteksi input, PID stabil dan boot selesai |
| MT6375 atau sensor kamera | [Uji bersama](regression.md#uji-host-mt6375-dan-suhu-kamera) | Timer, kontrak PD dan pembacaan sensor dengan runtime PM |
| Pematian daya saat baterai habis | [CHG-006](../subsystems/charging.md#chg-006) | Sinkronisasi filesystem selesai sebelum daya dimatikan |
| Audio USB digital | [AUDIO-003](../subsystems/audio.md#audio-003) | Daftar laju ALSA, tujuan permintaan dan pembatalan transfer |
| Beban saat scroll | [SCHED-003](../subsystems/scheduler.md#sched-003) | Ambang SBE per laju layar dan pelepasan permintaan CPU |
| VideoGo dan codec | [Uji laju adaptif](regression.md#vgo-001) | Ambang awal dan setelah pembaruan, hitungan decoder saat sesi ditutup |
| Kamera dan JPEG | [Teardown](../subsystems/camera.md#uji-host-teardown-jpeg) | Cleanup setelah probe gagal dan remove berulang |
| DRM, MML atau panel | [Uji silang](regression.md#layar-dan-daya) | Fence dan lock per CRTC, urutan doze dan kecerahan |
| GPUEB atau thermal | [Tabel limiter](../subsystems/gpu.md#gpu-001), [pembanding thermal](../subsystems/thermal.md#therm-001), [sensor LVTS](../subsystems/thermal.md#therm-002) | Sinkronisasi waktu, profil, clock saat aktif dan batas efektif |
| Scheduler dan Binder | [Simulasi UX](../subsystems/scheduler.md#simulasi-transsion-ux), [audit scheduler](../subsystems/scheduler.md#pemeriksaan-scheduler-dan-dvfs) | Siklus tag dan VIP, seri hook, KCFI dan layout `rq` |
| Reclaim dan VFS | [Alokasi swap](../subsystems/memory.md#uji-host-tabel-swap), [NoMount](../subsystems/nomount.md#uji-host-nomount) | Bandingkan allocator, periksa prototipe VFS dan jalankan aturan NoMount di VM sebelum uji perangkat |
| Storage dan jaringan | [Cakupan M7](regression.md#penyimpanan-dan-konektivitas) | Model UFS, transfer, firmware radio dan koneksi |

## Pengujian tanpa perangkat

Tentukan perilaku yang ingin dibuktikan, lalu pilih metode yang bisa
memicunya. Bedakan uji host yang menjalankan fungsi di ruang pengguna
dari uji VM yang menjalankan kernel di mesin virtual. Keduanya bisa
dilakukan di server cloud.

| Pertanyaan | Metode | Batas bukti |
|---|---|---|
| Apakah konfigurasi dan pemanggil masih sesuai? | Gunakan analisis statis untuk memeriksa pin, konfigurasi aktif, API dan jalur pemanggilan. | Kode yang ada di sumber belum tentu dieksekusi. |
| Bagaimana fungsi menangani masukan batas atau kegagalan? | Jalankan unit test atau [simulasi host](../../../profiles/7.3/tests/README.md#menulis-uji-regresi) dengan fungsi asli dan efek samping yang bisa diamati. | Hasil berlaku untuk masukan dan layanan yang dimodelkan. |
| Apakah akses paralel atau pelepasan objek memicu kegagalan di kernel? | Jalankan kernel di QEMU dengan beban dan pemeriksa yang sesuai. | Catat arsitektur, konfigurasi, durasi dan pengulangan. Satu putaran bersih belum menyingkirkan kemungkinan race. |
| Apakah modul cocok dengan kernel yang dikemas? | Jalankan [build penuh ARM64 dan audit lokal 8/8](../build/README.md#uji-lokal-dengan-satu-build) pada paket yang sama. | Kelulusan ABI belum membuktikan boot. |
| Apakah X6871 boot dan hardware bekerja? | [Uji boot pada slot terverifikasi](boot.md) dan uji fungsi terarah saat ada gejala. | Kaitkan hasil dengan varian dan firmware yang diuji. |

Untuk perubahan pada dokumentasi dan skrip manifest, mulai dengan tes
di akar repo. Gunakan QEMU bila perilaku bergantung pada kernel yang
sedang berjalan atau prosedur subsistem mewajibkannya. Kandidat rilis
tetap mengikuti [syarat rilis publik](../ABI.md#syarat-rilis-publik).

- **Panel RM69220.** [Simulasi panel](../subsystems/display.md#uji-host-panel-rm69220)
  dapat memeriksa perintah gamma untuk kedua sisi. Untuk memastikan
  warna layar setelah restart, amati panel fisik sebelum layar dimatikan
  dan dinyalakan kembali.
- **NoMount.** Pemeriksaan API VFS tidak menjalankan operasi berkas.
  Saat `fs/nomount` atau pin `common` berubah, ulangi
  [uji VM NoMount](../subsystems/nomount.md#uji-host-nomount). Kernel
  x86_64 di QEMU menjalankan operasi `mmap`, akses paralel dan pelepasan
  filesystem pada disk uji. Periksa reboot Android di perangkat secara terpisah.

### Mencatat hasil uji

Untuk bug, bandingkan revisi lama dan baru dengan konfigurasi, beban dan
pemicu yang sama. Catat perintah, hasil yang diharapkan dan yang diamati.
Jika gejala tidak muncul pada revisi lama, tulis **tidak tereproduksi**. Jika tes
tidak dijalankan, tulis **NOT RUN** beserta alasannya. Sebutkan langkah
di perangkat yang masih diperlukan. Simpan prosedur di halaman subsistem
dan [hasil kandidat](#mencatat-satu-kandidat) di status.

## Lingkungan uji host

Gunakan Bash dan Python 3.10+ dari [workspace tersinkronisasi](../build/README.md#menyiapkan-workspace).
Di `ws`, tetapkan `MANIFEST_ROOT` ke path absolut checkout manifest.

```bash
profil="${MANIFEST_ROOT:?Tentukan root manifest}/profiles/7.3"
export TMPDIR="$(dirname "$PWD")/tmp"
```

Daftar skrip simulasi host per subsistem beserta input utamanya ada di
[indeks simulasi 7.3](../../../profiles/7.3/tests/README.md).

Pastikan `out` menunjuk [direktori output](../build/README.md#iterasi-single-boot-kernelsu-73)
yang dipilih. Jika kosong, blok ini memakai lokasi bawaan.

```bash
out="${out:-../out-7.3}"
lab="$out/lab"
work="$out/work"
audit="$out/audit"
```

**Memeriksa kandidat yang sudah dibangun.** Gunakan langsung direktori
dari build itu. Audit memerlukan `lab` dan `work`,
sedangkan ekspor memerlukan laporan audit dari build yang sama.
Jangan menyegarkan sumber di tengah pemeriksaan kandidat.

### Menyiapkan sumber untuk simulasi

Lewati langkah ini bila lab `full` sudah sesuai pin dan konfigurasi.
Jika perlu menyelaraskan sumber, **[ekspor image](../build/ci.md#ekspor-image-boot) yang ingin disimpan dan
salin laporan audit ke luar output lebih dahulu**. Walaupun tidak
mengompilasi kernel, tahap `source` menghapus `audit/` dan dapat mengganti
`work/` atau `lab/` saat pin, patch atau toolchain berubah.

Jalankan sekali dari `ws`. Sertakan `--ccache` bila build sebelumnya memakainya.

```bash
"$profil/build.sh" source "$out"
```

Setelah pergantian pin, jalankan [build lengkap](../build/README.md#iterasi-single-boot-kernelsu-73)
sebelum menilai paket. Jangan memasangkan hasil lama dengan lab baru.

## QEMU ARM64

Dari `ws`, siapkan [variabel uji](#lingkungan-uji-host) dan paket yang
lulus [audit lokal 8/8](../build/audit.md#verifikasi-abi-lokal). Pasang
`qemu-system-arm` di Debian atau Ubuntu. [Skrip](../../../profiles/7.3/tests/boot/qemu_arm64.py)
memakai LLVM dari workspace, nolibc dan header dari lab serta
`gen_init_cpio` hasil build. QEMU menjalankan `work/dist/Image` langsung
pada mesin `virt` dengan TCG, dua vCPU, RAM 2 GiB, tanpa disk atau jaringan.
Initramfs uji terpisah berisi [PID 1](../../../profiles/7.3/tests/boot/arm64-init.c).
Skrip memeriksa pin, checksum paket dan Build ID `vmlinux` sambil memegang
kunci baca direktori build.

**MOPS dimatikan dengan `arm64.nomops`.** CPU X6871 tidak memiliki instruksi
ini, sedangkan `-cpu max` mengumumkannya. QEMU sebelum 8.2.8, 9.1.2 dan 9.2
dapat menjalankan `SETM` melewati ujung buffer dan menolkan RAM VM
([perbaikan QEMU](https://gitlab.com/qemu-project/qemu/-/commit/bab209af35037b33f7eb1b8a3737085935bec3a3)).
Gejalanya menyerupai kerusakan memori kernel secara acak. Lihat
[analisis panic 7.4](../../mainline/README.md#panic-akibat-bug-qemu).

```bash
vm="$profil/tests/boot/qemu_arm64.py"
hasil=$(mktemp -d ../qemu-arm64.XXXXXX)
python3 -B "$vm" "$out" "$hasil/boot"
python3 -B "$vm" "$out" "$hasil/stres" --mode stress --repeat 3
python3 -B "$vm" "$out" "$hasil/kasan" --mode stress --debug
python3 -B "$vm" "$out" "$hasil/sched" --mode sched --rounds 16 --repeat 3
python3 -B "$vm" "$out" "$hasil/suspend" --mode suspend --rounds 3
python3 -B "$vm" "$out" "$hasil/churn" --mode churn --rounds 64 --timeout 900 --dump
python3 -B "$vm" "$out" "$hasil/modul" --mode modules
python3 -B "$vm" "$out" "$hasil/pemuat" --mode loader
# Hanya mode ini perlu gcc-aarch64-linux-gnu dan libc6-dev-arm64-cross.
python3 -B "$vm" "$out" "$hasil/rseq" --mode kselftest
```

- **Boot** memeriksa arsitektur, rilis kernel, pemasangan devtmpfs, sysfs,
  proc dan keberadaan pemicu Single Boot. PID 1 tidak memuat pemicu.
- **Stres** menambah operasi berkas di tmpfs, swap ZRAM 128 MiB dan
  empat proses yang mengisi masing-masing 8 MiB, meminta `MADV_PAGEOUT`,
  menguji versi dan perintah masuk/keluar looper Rust Binder, lalu membaca
  ulang data. Wajib ada halaman keluar ke swap dan empat kasus `input_core`
  lulus tanpa dilewati. ZRAM dan zsmalloc berasal dari `Image`. Modul
  `kunit.ko` dan `input_test.ko` tambahan dari lab harus lolos verifikasi
  tanda tangan dengan sertifikat paket.
- **[Memori bersama ashmem](../../../profiles/7.3/tests/boot/arm64-ashmem.h)**
  diisi, dijadikan hanya-baca, lalu dipetakan ulang. Isinya harus utuh dan
  `mprotect()` untuk menulis harus ditolak. Pemetaan privat harus berupa
  memori anonim yang dapat ditulis. Android memakai pola ini saat boot.
- **[Rust Binder lintas proses](../../../profiles/7.3/tests/boot/arm64-binder.h)**
  memakai dua proses dengan pemetaan Binder terpisah. Klien memeriksa
  balasan 16 panggilan sinkron. Server memeriksa isi dan urutan 16
  transaksi satu arah, lalu berhenti tanpa menjawab panggilan terakhir.
  Klien wajib menerima `BR_DEAD_REPLY`. Pipe hanya menyampaikan kesiapan
  server dan tanda penerimaan seluruh transaksi satu arah.
- **Tekanan memori** menjalankan [uji cgroup v2](../../../profiles/7.3/tests/boot/arm64-memory.h)
  dalam mode stres. MGLRU harus aktif. Anak pertama menyentuh 28 MiB
  dengan batas RAM 16 MiB. Skrip memeriksa pemindaian halaman, penggunaan
  swap dan keutuhan data. Anak kedua, `vm-oom`, mendapat batas 8 MiB
  tanpa swap. Hanya satu OOM di `/victim` dengan PID yang cocok, SIGKILL
  dan kenaikan `oom_kill` sebesar satu yang diterima. PID 1 tetap di luar.
- **Modul dan pemulihan** juga berjalan pada tiap uji stres. Pemuatan dan
  pelepasan ZRAM serta zsmalloc harus berhasil dua kali. Kernel harus
  menolak pelepasan zsmalloc selama ZRAM memakainya. Setelah swap dimatikan,
  uji membatasi `RLIMIT_AS` untuk memicu `ENOMEM` dan memori ZRAM baru
  untuk memicu `EIO` saat menimpa satu halaman. Data lama harus tetap utuh.
  Kedua operasi wajib berhasil setelah batas dilepas. Uji ini tidak
  memerlukan `CONFIG_FAULT_INJECTION` dan tidak mencakup `failslab`.
- **[Scheduler](../../../profiles/7.3/tests/boot/arm64-sched.h)** membuat enam
  proses baru tiap putaran. Setelah semuanya siap di CPU 0, setiap proses
  berpindah 32 kali antara dua CPU. Tiap perpindahan diperiksa lewat
  `getcpu()` dan `rseq`, termasuk rentang `mm_cid`. PID 1 menunggu semua anak
  berhasil. Putaran yang macet terkena batas waktu boot. Uji ini memeriksa
  kemajuan semua proses tanpa mengukur keadilan pembagian waktu CPU.
- **[Suspend](../../../profiles/7.3/tests/boot/arm64-suspend.h)** memasang alarm
  RTC PL031 tiga detik ke depan dan menulis `freeze` ke `/sys/power/state`.
  Tiap siklus wajib mencatat masuk dan keluar `s2idle`, satu sukses tanpa
  kegagalan baru, waktu alarm tercapai dan IRQ bangun milik RTC. Uji ini
  hanya mencakup suspend virtual. Tidur dalam SoC dan konsumsi daya perlu HP.
- **[Churn](../../../profiles/7.3/tests/boot/arm64-churn.h)** mengulang bagian
  stres di sekitar pemuatan modul tanpa memulai ulang VM. Tiap putaran
  memakai swap, memicu satu OOM di `/victim`, memuat dan melepas ZRAM,
  zsmalloc serta KUnit, menjalankan Binder, lalu menghidupkan 96 proses
  bersamaan agar chunk per-CPU bertambah dan berkurang. Gunakan untuk
  memburu kegagalan yang jarang muncul. Satu putaran sekitar 4–6 detik,
  sedangkan satu boot stres sekitar 16 detik.
- **[Modul paket](../../../profiles/7.3/tests/boot/arm64-modules.h)** memuat
  modul dari `modules.load`, `single_boot_batch.load` dan
  `single_boot_post_vendor.load` di dalam `Image`, dependensi lebih dahulu.
  Jalankan mode ini setelah pin kernel, driver atau daftar modul berubah.
  Konflik nama, simbol yang hilang, oops dan init yang macet terlihat di
  sini sebelum image dipasang di HP. Satu boot sekitar 35 detik.
  - [Rencana hasil](../../../profiles/7.3/tests/boot/qemu_modules.py) memuat
    lima modul yang dilewati dan lima yang harus gagal karena DT, hardware
    atau firmware EL3 tidak ada. Modul yang bergantung padanya harus gagal
    dengan `ENOENT`. Setiap selisih menggagalkan uji, termasuk modul yang
    seharusnya gagal tetapi berhasil dimuat.
  - `packaged_modules` di laporan mencatat jumlah, selisih dan modul
    terakhir yang dimulai. Yang terakhir menunjuk penyebab panic atau macet.
  - Tanpa DT MTK, sebagian besar `probe()` tidak berjalan. Pemicu Single Boot
    diuji terpisah di mode berikut. Uji boot di HP tetap wajib.
- **Pemuat Single Boot** menjalankan mode `loader`. PID 1 memuat
  `modules.load`, lalu `single_boot_dlkm.ko` memicu
  [pemuat dua fase](../../../profiles/7.3/patches/single-boot/loader.patch) di kernel.
  - Hanya lima modul yang dilewati di atas dicabut dari salinan daftar di VM.
    Urutan, jumlah dan setiap kegagalan harus sama dengan rencana.
  - PID 1 meniru `switch_root` ke tmpfs sebelum fase 2. Modul yang disimpan
    kernel tetap harus dapat dimuat.
  - Fase 2 harus menunggu sampai `/vendor/firmware` berada di filesystem
    selain ramfs dan tmpfs. VM memakai cgroup2 kosong sebagai pengganti,
    jadi pemuatan firmware tidak diuji.
- **[Kselftest](../../../profiles/7.3/tests/boot/arm64-kselftest.h)** memakai
  sumber asli `tools/testing/selftests/rseq` dari lab. `basic_test` memeriksa
  CPU dan node. `param_test_mm_cid` menjalankan spinlock (`s`), linked list
  (`l`), buffer (`b`), salinan buffer (`m`) dan penghitung (`i`), masing-masing
  dengan `-t 12 -r 1000 -y`. Thread dalam tiap kasus berbagi ruang alamat.
  PID 1 menolak sinyal, tes yang dilewati dan status selain nol. Hanya enam
  kasus ini yang dijalankan. `kselftests_passed` mencatat kasus yang selesai.
- **Debug** mengaktifkan MTE dan mewajibkan bukti KASAN HW Tags sinkron
  di konsol. Kernel menonaktifkan KFENCE saat mode ini aktif. Gunakan juga
  putaran biasa. Mode ini tidak membangun ulang kernel atau menambah
  pemeriksa yang tidak ada di konfigurasi.
- **Batas** mencakup bootloader, ramdisk Android dan KernelSU, penerusan tag UX pada transaksi Binder sinkron dan hardware
  MTK. Uji jalur itu secara terpisah. Waktu emulasi tidak mewakili kinerja HP.

### Membaca hasil dan menguji detektor

Setiap perintah memakai direktori laporan baru di luar output build.
`--rounds` mengatur jumlah putaran dalam satu boot (1–256, bawaan 16 untuk
`sched`, 3 untuk `suspend`, 8 untuk `churn`). Sesuaikan `--timeout` untuk banyak siklus RTC.
`rounds_completed` menghitung putaran lengkap berurutan sebelum
terjadi kesalahan. `--repeat` memulai VM baru setiap kali.
`report.json` memuat identitas paket, skenario, durasi, hasil dan lokasi
kode untuk simbol kernel yang dikenali. Baca juga log serial tiap putaran.
Lokasi pemanggil ARM64 memakai alamat kembali dikurangi empat byte.
Simbol ambigu dan frame modul perlu ditelusuri dengan ELF yang sesuai.

Lulus memerlukan PID 1 dengan rilis yang benar, penanda selesai dan
`reboot: Power down` secara berurutan. [Pembaca log](../../../profiles/7.3/tests/boot/qemu_log.py)
menolak panic, oops, kegagalan pemeriksa memori, CFI, stall, hasil uji
gagal atau log tidak lengkap meski QEMU keluar dengan kode nol.
Setiap `WARNING:` baru atau tambahan menggagalkan putaran, termasuk
di CI. Acuan bawaan hanya menerima dua peringatan `debugfs_create_str`
yang tercatat pada [paket acuan](history/builds.md#build-7311-dan-uji-qemu-arm64).
Mode `modules` dan `loader` juga menerima satu `__queue_work`. Driver sentuh mendaftar
sebelum `tpd_probe()` menyiapkan antreannya karena VM tidak memiliki node sentuh.
Karena itu, kedua mode selalu gagal dengan `--strict-warnings`.
Gunakan `--strict-warnings` untuk menggagalkan
tes bila ada peringatan. `--repeat` berhenti saat gagal pertama. Batas
bawaan 180 detik per boot. Kode keluar skrip 0 berarti lulus, 1 gagal
uji, 2 kesalahan alat atau prasyarat.

Dua kontrol berikut **harus keluar dengan kode 1**. Jalankan satu per satu
dan pastikan hasilnya masing-masing `panic` dengan `Attempted to kill init!`
dan `timeout`. Kontrol pertama mengakhiri PID 1 hanya di VM.

```bash
python3 -B "$vm" "$out" "$hasil/panic" --mode panic
python3 -B "$vm" "$out" "$hasil/timeout" --timeout 1
```

### Memeriksa RAM setelah panic

`--dump` menyimpan RAM VM sebagai `ram-NN.elf` di direktori laporan saat
kernel panic atau batas waktu habis. Berkasnya tampak 2 GiB, tetapi hanya
memakan sekitar 200 MiB. Pasang `drgn` dari PyPI di virtualenv, lalu
buka dari `ws` dengan `vmlinux` dari build yang sama.

```bash
python3 -i "$profil/tests/boot/qemu_dump.py" "$hasil/churn/ram-01.elf" "$out/work/out/vmlinux"
```

[Skrip](../../../profiles/7.3/tests/boot/qemu_dump.py) mencari image kernel
dan offset KASLR di RAM karena GKI tidak memuat VMCOREINFO. Variabel `prog`
dapat dipakai untuk membaca struktur kernel lain. `--append` menambah opsi
kernel, misalnya `page_owner=on` atau `slab_debug=FZPU`.
Dump berisi seluruh memori VM. Simpan di luar repo.

### Membandingkan revisi

Simpan laporan lama di luar build. Setelah membangun revisi kedua dengan
skenario yang sama (versi QEMU, kode PID 1, header, jumlah putaran dalam VM
dan SHA-256 program kselftest bila dipakai), tambahkan
`--baseline "$hasil/stres/report.json"` pada
uji stres baru. Bagian `changes` membandingkan jumlah tiap pesan kegagalan,
peringatan dan catatan dengan putaran pertama acuan. Semua putaran acuan wajib lulus. Daftar
peringatan
putaran pertama menggantikan acuan bawaan. Peringatan yang hilang dan
perubahan catatan X.509 dilaporkan tanpa menggagalkan uji.

Jika kegagalan yang sama selalu muncul pada satu revisi `common` dan
tidak muncul pada revisi lama, gunakan [bisect](../../../profiles/7.3/tests/boot/bisect_arm64.py).
Gunakan hanya riwayat tepercaya yang lengkap antara `GOOD` dan `BAD`,
dengan pin modul tetap. Tentukan `GEJALA` sebagai potongan unik dari
satu baris `faults` yang sudah direproduksi. Mulai dari `ws` dan sediakan
ruang tambahan untuk satu build penuh di `../out-vm-bisect`.

```bash
ws=$PWD
git -C common bisect start --no-checkout "$BAD" "$GOOD"
git -C common bisect run python3 -B "$profil/tests/boot/bisect_arm64.py" "$ws" "$GEJALA"
git -C common bisect reset
```

Skrip membaca `BISECT_HEAD`, menjalankan `build.sh --pin common=SHA`
lalu uji stres melalui salinan `manifest-uji`. Jangan menjalankan build
`--pin` lain bersamaan. Tambahkan `--mode boot` atau `--debug` bila itu
pemicu semula. Git melewati kegagalan build, timeout dan gejala lain
(kode 125). Pin salah atau alat gagal menghentikan pencarian. Simpan log
tiap langkah di luar build. Uji ulang commit hasil dan induknya.

## Mencatat satu kandidat

Buat entri di [status](../STATUS.md#pin-aktif-dan-bukti-per-varian)
per kombinasi sumber dengan baris terpisah per varian. Pindahkan rekaman
yang tergantikan ke [riwayat](history/README.md) sambil mempertahankan tautan.

- Waktu UTC, manifest, tiga SHA, mode build, rilis dan Build ID.
- Nama ekspor, ukuran, SHA-256, MD5 dan lokasi bukti permanen.
- Kompilasi, audit statis, ABI lokal, pembanding STG dan ABI resmi secara terpisah.
- Model, ROM, asal bukti firmware, slot, boot, recovery, fungsi dan ID isu.

Tulis “belum diketahui” beserta bukti yang kurang. Jangan menyimpulkan
hasil varian lain dari satu log atau mengandalkan tautan CI sementara.
