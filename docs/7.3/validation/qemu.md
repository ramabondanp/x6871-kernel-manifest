<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Uji kernel di QEMU ARM64

[Pilih uji](README.md) · [Hasil 7.3](../STATUS.md) · [Hasil 7.4](../../mainline/README.md#uji-qemu-mainline) · [Skrip uji](../../../profiles/7.3/tests/README.md)

Jalankan `Image` hasil build di mesin virtual sebelum memasangnya di HP.
Panduan ini berlaku untuk 7.3 dan [mainline](../../../profiles/mainline/README.md#uji-qemu-arm64).
Hasil uji dicatat di halaman status tiap profil.

## Memilih mode

| Mode | Yang diperiksa | Durasi | Gunakan saat |
|---|---|---|---|
| [`boot`](#boot) | PID 1, rilis kernel dan filesystem dasar | 9 detik | Setiap build |
| [`stress`](#stress) | Swap, reclaim, OOM, ashmem, Rust Binder, modul GKI dan KUnit | 16 detik | Setiap build |
| [`modules`](#modules) | Semua modul paket dan kegagalan muatnya | 35 detik | Pin kernel, driver atau daftar modul berubah |
| [`loader`](#loader) | Pemuat Single Boot dua fase di kernel | 36 detik | `loader.patch`, pin kernel atau daftar modul berubah |
| [`sched`](#sched) | Migrasi proses antar-CPU, rseq dan `mm_cid` | 9–16 detik | Scheduler berubah |
| [`suspend`](#suspend) | `s2idle` dan bangun lewat RTC | 19 detik | PM atau timer berubah |
| [`kselftest`](#kselftest) | Enam kasus rseq dari sumber kernel | 15 detik | Scheduler atau rseq berubah |
| [`churn`](#churn) | Muat ulang modul, OOM, Binder dan per-CPU berulang | 4–6 detik per putaran | Memburu kegagalan yang jarang muncul |
| [`panic`](#menguji-detektor) | Kontrol negatif untuk detektor | 10 detik | Skrip uji berubah |

Durasi berasal dari VM dua vCPU di server empat CPU. Waktu emulasi tidak
mewakili kinerja HP.

**Uji ini tidak mencakup** bootloader, ramdisk Android dan KernelSU, penerusan
tag UX pada transaksi Binder sinkron atau hardware MTK. Uji jalur itu secara
terpisah. [Uji boot di HP](boot.md) tetap wajib.

## Menjalankan uji

Dari `ws`, siapkan [variabel uji](README.md#lingkungan-uji-host) dan paket yang
lulus [audit lokal 8/8](../build/audit.md#verifikasi-abi-lokal). Pasang
`qemu-system-arm` di Debian atau Ubuntu.

```bash
vm="$profil/tests/boot/qemu_arm64.py"
hasil=$(mktemp -d ../qemu-arm64.XXXXXX)
python3 -B "$vm" "$out" "$hasil/boot"
python3 -B "$vm" "$out" "$hasil/stres" --mode stress --repeat 3
python3 -B "$vm" "$out" "$hasil/kasan" --mode stress --debug
python3 -B "$vm" "$out" "$hasil/modul" --mode modules
python3 -B "$vm" "$out" "$hasil/pemuat" --mode loader
python3 -B "$vm" "$out" "$hasil/sched" --mode sched --rounds 16 --repeat 3
python3 -B "$vm" "$out" "$hasil/suspend" --mode suspend --rounds 3
python3 -B "$vm" "$out" "$hasil/churn" --mode churn --rounds 64 --timeout 900 --dump
# Hanya mode ini perlu gcc-aarch64-linux-gnu dan libc6-dev-arm64-cross.
python3 -B "$vm" "$out" "$hasil/rseq" --mode kselftest
```

Setiap perintah memakai direktori laporan baru di luar output build.

| Opsi | Kegunaan |
|---|---|
| `--repeat N` | Memulai VM baru setiap kali. Berhenti saat gagal pertama. |
| `--rounds N` | Putaran dalam satu boot, 1–256. Bawaan 16 untuk `sched`, 3 untuk `suspend` dan 8 untuk `churn`. |
| `--timeout N` | Batas detik per boot, bawaan 180. Naikkan bila putarannya banyak. |
| `--debug` | Mengaktifkan MTE dan mewajibkan bukti KASAN HW Tags sinkron di konsol. |
| `--strict-warnings` | Menggagalkan uji bila ada `WARNING:`, termasuk yang sudah dikenal. |
| `--dump` | [Menyimpan RAM VM](#memeriksa-ram-setelah-panic) saat panic atau macet. |
| `--append OPSI` | Menambah opsi kernel, misalnya `page_owner=on` atau `slab_debug=FZPU`. |
| `--baseline BERKAS` | [Membandingkan](#membandingkan-revisi) dengan laporan sebelumnya. |

`--debug` tidak membangun ulang kernel atau menambah pemeriksa yang tidak
ada di konfigurasi. Kernel menonaktifkan KFENCE saat mode ini aktif, jadi
jalankan juga putaran biasa.

### Lingkungan VM

- [Skrip](../../../profiles/7.3/tests/boot/qemu_arm64.py) menjalankan
  `work/dist/Image` langsung pada mesin `virt` dengan TCG, dua vCPU dan RAM
  2 GiB, tanpa disk atau jaringan.
- Initramfs uji terpisah berisi [PID 1](../../../profiles/7.3/tests/boot/arm64-init.c).
  Skrip membangunnya dengan LLVM dari workspace, nolibc dan header dari lab
  serta `gen_init_cpio` hasil build.
- Pin, checksum paket dan Build ID `vmlinux` diperiksa sambil memegang
  kunci baca direktori build.
- MOPS dimatikan dengan `arm64.nomops` karena CPU X6871 tidak memilikinya
  dan [QEMU lama salah mengemulasikannya](#bug-setm-di-qemu-lama).

## Rincian mode

### `boot`

Memeriksa arsitektur, rilis kernel, pemasangan devtmpfs, sysfs dan proc
serta keberadaan pemicu Single Boot. PID 1 tidak memuat pemicu itu.

### `stress`

- **Swap.** Empat proses masing-masing mengisi 8 MiB dan meminta
  `MADV_PAGEOUT` pada swap ZRAM 128 MiB. Data dibaca ulang dan harus ada
  halaman yang keluar ke swap. Mode ini juga menguji berkas di tmpfs.
- **[Ashmem](../../../profiles/7.3/tests/boot/arm64-ashmem.h).** Memori bersama
  diisi, dijadikan hanya-baca, lalu dipetakan ulang. Isinya harus utuh dan
  `mprotect()` untuk menulis harus ditolak. Pemetaan privat harus berupa
  memori anonim yang dapat ditulis. Android memakai pola ini saat boot.
- **[Rust Binder](../../../profiles/7.3/tests/boot/arm64-binder.h).** Dua proses
  memakai pemetaan terpisah. Klien memeriksa balasan 16 panggilan sinkron.
  Server memeriksa isi dan urutan 16 transaksi satu arah, lalu berhenti tanpa
  menjawab panggilan terakhir. Klien wajib menerima `BR_DEAD_REPLY`. Pipe
  hanya menyampaikan kesiapan server dan tanda penerimaan transaksi satu arah.
- **[Tekanan memori](../../../profiles/7.3/tests/boot/arm64-memory.h).** MGLRU
  harus aktif. Anak pertama menyentuh 28 MiB dengan batas RAM 16 MiB, lalu
  skrip memeriksa pemindaian halaman, swap dan keutuhan data. Anak kedua,
  `vm-oom`, mendapat batas 8 MiB tanpa swap. Hanya satu OOM di `/victim`
  dengan PID yang cocok, SIGKILL dan kenaikan `oom_kill` sebesar satu yang
  diterima. PID 1 tetap di luar cgroup.
- **Modul dan pemulihan.** ZRAM dan zsmalloc dari `Image` harus berhasil
  dimuat dan dilepas dua kali. Kernel harus menolak pelepasan zsmalloc selama
  ZRAM memakainya. Batas `RLIMIT_AS` memicu `ENOMEM` dan batas memori ZRAM
  memicu `EIO`. Data lama harus utuh dan kedua operasi wajib berhasil setelah
  batas dilepas. Uji ini tidak memakai `CONFIG_FAULT_INJECTION` dan tidak
  mencakup `failslab`.
- **KUnit.** Semua kasus `input_core` harus lulus tanpa dilewati, yaitu empat
  kasus di 7.3 dan lima di 7.4. `kunit.ko` dan `input_test.ko` dari lab harus
  lolos verifikasi tanda tangan dengan sertifikat paket.

### `modules`

[PID 1](../../../profiles/7.3/tests/boot/arm64-modules.h) memuat modul dari
`modules.load`, `single_boot_batch.load` dan `single_boot_post_vendor.load`
di dalam `Image`, dependensi lebih dahulu. Konflik nama, simbol yang hilang,
oops dan init yang macet terlihat sebelum image dipasang di HP.

- [Rencana hasil](../../../profiles/7.3/tests/boot/qemu_modules.py) memuat lima
  modul yang dilewati dan lima yang harus gagal karena DT, hardware atau
  firmware EL3 tidak ada. Modul yang bergantung padanya harus gagal dengan
  `ENOENT`.
- Setiap selisih menggagalkan uji, termasuk modul yang seharusnya gagal
  tetapi berhasil dimuat.
- `packaged_modules` di laporan mencatat jumlah, selisih dan modul terakhir
  yang dimulai. Modul terakhir menunjuk penyebab panic atau macet.
- Tanpa DT MTK, sebagian besar `probe()` tidak berjalan.

### `loader`

PID 1 memuat `modules.load`, lalu `single_boot_dlkm.ko` memicu
[pemuat dua fase](../../../profiles/7.3/patches/single-boot/loader.patch) di kernel.

- Hanya lima modul yang dilewati mode `modules` dicabut dari salinan daftar di
  VM. Urutan, jumlah dan setiap kegagalan harus sama dengan rencana.
- PID 1 meniru `switch_root` ke tmpfs sebelum fase 2. Modul yang disimpan
  kernel tetap harus dapat dimuat.
- Fase 2 harus menunggu sampai `/vendor/firmware` berada di filesystem selain
  ramfs dan tmpfs. VM memakai cgroup2 kosong sebagai pengganti, jadi
  pemuatan firmware tidak diuji.

### `sched`

[Tiap putaran](../../../profiles/7.3/tests/boot/arm64-sched.h) membuat enam
proses. Setelah semuanya siap di CPU 0, setiap proses berpindah 32 kali antara
dua CPU. Tiap perpindahan diperiksa lewat `getcpu()` dan `rseq`, termasuk
rentang `mm_cid`. Uji ini memeriksa kemajuan semua proses tanpa mengukur
keadilan pembagian waktu CPU.

### `suspend`

[Tiap siklus](../../../profiles/7.3/tests/boot/arm64-suspend.h) memasang alarm
RTC PL031 tiga detik ke depan dan menulis `freeze` ke `/sys/power/state`. Log
wajib mencatat masuk dan keluar `s2idle`, satu sukses tanpa kegagalan baru,
waktu alarm tercapai dan IRQ bangun milik RTC. Tidur dalam SoC dan konsumsi
daya perlu HP.

### `kselftest`

[Uji ini](../../../profiles/7.3/tests/boot/arm64-kselftest.h) memakai sumber asli
`tools/testing/selftests/rseq` dari lab. `basic_test` memeriksa CPU dan node.
`param_test_mm_cid` menjalankan spinlock (`s`), linked list (`l`), buffer
(`b`), salinan buffer (`m`) dan penghitung (`i`), masing-masing dengan
`-t 12 -r 1000 -y`. Thread dalam tiap kasus berbagi ruang alamat. PID 1
menolak sinyal, tes yang dilewati dan status selain nol. `kselftests_passed`
mencatat kasus yang selesai.

### `churn`

[Tiap putaran](../../../profiles/7.3/tests/boot/arm64-churn.h) memakai swap,
memicu satu OOM di `/victim`, memuat dan melepas ZRAM, zsmalloc serta KUnit,
menjalankan Binder, lalu menghidupkan 96 proses bersamaan agar chunk per-CPU
bertambah dan berkurang. Semuanya diulang tanpa memulai ulang VM. Pakai
`--dump` agar penyebab kegagalan dapat ditelusuri.

## Membaca hasil

| Kode keluar | Arti |
|---|---|
| 0 | Lulus |
| 1 | Uji gagal |
| 2 | Alat atau prasyarat bermasalah |

`report.json` memuat identitas paket, skenario, durasi, hasil dan lokasi kode
untuk simbol kernel yang dikenali. Baca juga log serial tiap putaran.
`rounds_completed` menghitung putaran lengkap berurutan sebelum kesalahan.
Lokasi pemanggil ARM64 memakai alamat kembali dikurangi empat byte. Simbol
ambigu dan frame modul perlu ditelusuri dengan ELF yang sesuai.

Lulus memerlukan PID 1 dengan rilis yang benar, penanda selesai dan
`reboot: Power down` secara berurutan. [Pembaca log](../../../profiles/7.3/tests/boot/qemu_log.py)
menolak panic, oops, kegagalan pemeriksa memori, CFI, stall, hasil uji gagal
atau log tidak lengkap meski QEMU keluar dengan kode nol.

**Setiap `WARNING:` baru atau tambahan menggagalkan putaran**, termasuk di CI.
Yang diterima tanpa `--strict-warnings` hanya:

- Dua peringatan `debugfs_create_str` yang tercatat pada
  [paket acuan](history/builds.md#build-7311-dan-uji-qemu-arm64).
- Satu `__queue_work` pada mode `modules` dan `loader`. Driver sentuh mendaftar
  sebelum `tpd_probe()` menyiapkan antreannya karena VM tidak memiliki node
  sentuh. Karena itu, kedua mode selalu gagal dengan `--strict-warnings`.

### Menguji detektor

Dua kontrol berikut **harus keluar dengan kode 1**. Jalankan satu per satu dan
pastikan hasilnya masing-masing `panic` dengan `Attempted to kill init!` dan
`timeout`. Kontrol pertama mengakhiri PID 1 hanya di VM.

```bash
python3 -B "$vm" "$out" "$hasil/panic" --mode panic
python3 -B "$vm" "$out" "$hasil/timeout" --timeout 1
```

## Memeriksa RAM setelah panic

`--dump` menyimpan RAM VM sebagai `ram-NN.elf` di direktori laporan saat
kernel panic atau batas waktu habis. Berkasnya tampak 2 GiB, tetapi hanya
memakan sekitar 200 MiB. Pasang `drgn` dari PyPI di virtualenv, lalu
buka dari `ws` dengan `vmlinux` dari build yang sama.

```bash
python3 -i "$profil/tests/boot/qemu_dump.py" "$hasil/churn/ram-01.elf" "$out/work/out/vmlinux"
```

[Skrip](../../../profiles/7.3/tests/boot/qemu_dump.py) mencari image kernel
dan offset KASLR di RAM karena GKI tidak memuat VMCOREINFO. Variabel `prog`
dapat dipakai untuk membaca struktur kernel lain.
Dump berisi seluruh memori VM. Simpan di luar repo.

## Membandingkan revisi

Simpan laporan lama di luar build. Setelah membangun revisi kedua, jalankan
skenario yang sama dengan `--baseline "$hasil/stres/report.json"`. Versi QEMU,
kode PID 1, header, jumlah putaran dan SHA-256 program kselftest harus sama.

Bagian `changes` membandingkan jumlah tiap pesan kegagalan, peringatan dan
catatan dengan putaran pertama acuan. Semua putaran acuan wajib lulus. Daftar
peringatan putaran pertama menggantikan acuan bawaan. Peringatan yang hilang
dan perubahan catatan X.509 dilaporkan tanpa menggagalkan uji.

### Mencari commit penyebab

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

## Bug `SETM` di QEMU lama

**Emulasi QEMU 8.2.2 terbukti menolkan RAM VM dan sangat mungkin
menyebabkan panic pada satu boot stres 7.4.** Gejalanya menyerupai
kerusakan memori kernel secara acak, tetapi tidak ada bug kernel yang
ditemukan. `-cpu max` mengumumkan MOPS, sedangkan CPU X6871 tidak
memilikinya. HP tidak menjalankan jalur ini.

```text
[   16.001028][   T12] Unable to handle kernel paging request at virtual address fffffffebf797200
[   16.010344][   T12] pc : __schedule+0x980/0x113c
```

Mode `churn` memicu kegagalan lain dari jenis yang sama pada putaran
kelima. RAM VM yang disimpan menunjukkan penyebabnya.

```text
[   43.976750][    C0] IRQ stack:      [0x0000000000000000..0x0000000000004000]
[   43.979064][    C0] Kernel panic - not syncing: kernel stack overflow
```

- Kernel mengosongkan 32 KiB untuk slab dengan `setp`, `setm` dan `sete`.
  Register sisa panjang bernilai `+0x7917e980`, padahal format Option A
  mewajibkan nilai negatif atau nol. Penulisan nol sudah melewati ujung
  buffer hampir 2 GiB, menimpa `struct page` dan data per-CPU.
- QEMU 8.2.2 mengurangi sisa tahap dengan langkah yang bisa lebih besar.
  Hitungan meluap bila `SETM` terputus sesudah langkah satu byte, yaitu
  pada halaman yang pernah menjalankan kode. Kondisi itu jarang, sehingga
  sebelumnya hanya muncul pada satu dari 158 boot stres.
- Program PID 1 kecil yang memulai `SETM` 28.671 byte dari keadaan itu
  selalu menulis sampai akhir pemetaan 1 MiB dan terkena SIGSEGV.
- QEMU memperbaikinya di 8.2.8, 9.1.2 dan 9.2
  ([commit](https://gitlab.com/qemu-project/qemu/-/commit/bab209af35037b33f7eb1b8a3737085935bec3a3)).
  Karena itu [uji di QEMU 10.0.13](../../mainline/README.md#uji-qemu-mainline) tidak terdampak.
- Panic pertama tidak memiliki dump RAM. Entri tabel halaman yang kosong
  cocok dengan penulisan nol ini, tetapi hubungannya adalah kesimpulan
  dari gejala, versi QEMU dan fitur MOPS yang aktif.

Runner mematikan MOPS dengan `arm64.nomops`. [Hasil sesudahnya](../../mainline/README.md#uji-ulang-tanpa-mops)
lulus di kedua profil dengan QEMU 8.2.2 yang sama.
