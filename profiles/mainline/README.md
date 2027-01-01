<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Profil mainline X6871

**Eksperimen Linux 7.4 di atas `android-mainline`.** Profil utama tetap
[7.3](../7.3/README.md). Status, batas uji dan asal patch ada di
[panduan mainline](../../docs/mainline/README.md).

```bash
./profiles/mainline/sync.sh ../x6871-mainline
cd ../x6871-mainline/ws
"$MANIFEST_ROOT/profiles/mainline/build.sh"
```

Output bawaan `../out-mainline`. Jangan memakai workspace atau output 7.3.

Untuk mengekspor image, tetapkan `X6871_PROFILE`. Tanpa itu paket diperiksa
terhadap pin 7.3 dan ditolak.

```bash
X6871_PROFILE="$MANIFEST_ROOT/profiles/mainline" \
    python3 "$MANIFEST_ROOT/profiles/7.3/tools/image/export_boot.py" \
    ../out-mainline/work ../out-mainline/audit ../unduhan
```

## Uji tag UX pada tugas yang sudah mengantre

Jalankan dari `ws` mainline dengan GCC atau Clang yang mendukung ASan dan
UBSan. Uji ini memakai kode ioctl dan pemilihan tugas dari repo device.
Antrean CPU disimulasikan di host. Nama direktori `7.3` mengikuti lokasi
skrip uji bersama.

```bash
uji="$MANIFEST_ROOT/profiles/7.3/tests/scheduler/check-trans-sched.py"
python3 -B "$uji" kernel_device_modules-7.3 --late-tag --cc gcc
python3 -B "$uji" kernel_device_modules-7.3 --late-tag --cc toolchain/bin/clang
```

Untuk membandingkan kebijakan prioritas dengan firmware, tambahkan path
`trans_sched.ko` stock setelah direktori device. Perbandingan ini memerlukan
`ld.lld` di `PATH`, `pyelftools` dan `unicorn`.

## Uji QEMU ARM64

Setelah audit lokal 8/8, jalankan dari `ws` mainline. Skrip uji dipakai
bersama dengan 7.3. Tetapkan `X6871_PROFILE` agar pin paket diperiksa
terhadap profil mainline. Gunakan subshell agar pilihan ini tetap lokal.

```bash
(
  set -e
  export X6871_PROFILE="$MANIFEST_ROOT/profiles/mainline"
  vm="$MANIFEST_ROOT/profiles/7.3/tests/boot/qemu_arm64.py"
  hasil=$(mktemp -d ../qemu-mainline.XXXXXX)
  for mode in boot stress sched suspend churn kselftest; do
    python3 -B "$vm" ../out-mainline "$hasil/$mode" --mode "$mode" --strict-warnings
  done
  for mode in modules loader; do
    python3 -B "$vm" ../out-mainline "$hasil/$mode" --mode "$mode"
  done
)
```

Lihat [prasyarat dan cara membaca hasil](../../docs/7.3/validation/qemu.md).
Hanya `kselftest` memerlukan GCC dan libc lintas arsitektur ARM64.

## Susunan profil

| Berkas | Isi |
|---|---|
| [`full.lock`](full.lock) | Pin fork kernel cabang `x6871-android-mainline` serta repo modul device dan vendor yang sama dengan 7.3 |
| [`profile.env`](profile.env) | Seri Linux dan nama rilis kernel |
| [`abi/x6871/`](abi/x6871/) | Daftar izin impor `vmlinux` yang ditinjau untuk profil ini |
| [`build.sh`](build.sh), [`sync.sh`](sync.sh) | Memanggil skrip 7.3 dengan `X6871_PROFILE` ke direktori ini |
| [`devices/x6871/`](devices/x6871/) | Daftar modul bersama tanpa `timer-mediatek.ko`, karena Linux 7.4 memiliki driver bawaannya |
| `toolchain.lock`, `firmware.env`, `patches`, `ramdisk` | Tautan ke [profil 7.3](../7.3/README.md#susunan-direktori) |
