<!-- SPDX-License-Identifier: GPL-2.0-only -->

# Droidspaces pada Linux 7.3

[Status](../STATUS.md#pin-aktif-dan-bukti-per-varian) · [Kontrak ABI](../ABI.md#abi-lokal-x6871) · [Panduan build](../build/README.md)

Fork common `x6871-android18-7.3` memuat kebutuhan kernel
[Droidspaces](https://github.com/ravindu644/Droidspaces-OSS) sesuai
[Kernel-Configuration.md](https://github.com/ravindu644/Droidspaces-OSS/blob/main/Documentation/Kernel-Configuration.md).
Perubahan ada di fork sejak pin 7.3.5 `82c5d92de595` dan tetap ada pada
[pin aktif](../STATUS.md#pin-aktif-dan-bukti-per-varian) sebagai
[`5725e6e232cc`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/5725e6e232cc1b0ebec47bb5b6c64026701a533a) dan [`4298eea9e9d5`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/4298eea9e9d52d5457abbbe50a21e696630352df).

**Status:** sumber dan opsi Kconfig sudah diterapkan; resolusi Kconfig
`gki_defconfig` arm64 lulus. Fork pada pin `82c5d92de595` sudah dibangun
dan lulus audit ABI lokal **8/8** pada 22 Desember 2026; lihat
[riwayat validasi](../validation/history/builds.md#build-droidspaces). Uji boot dan
uji fungsi perangkat **belum dijalankan**. ABI resmi AOSP **NOT RUN**.
Profil 7.3 masih memakai ABI lokal.

## Isi fork

| Commit | Isi |
|---|---|
| [`816fc6afa1cf`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/816fc6afa1cfb9c26f41a856a9d0378ee7fe6fe1) | `ANDROID: sched: make SYSVIPC task_struct fields kABI-safe`. Memindahkan `sysvsem` dan `sysvshm` ke awal `task_struct` di dalam union `__kabi_ignored`. |
| [`82c5d92de595`](https://github.com/ramabondanp/android_kernel_common-7.3/commit/82c5d92de5957d285e70f99c974d8adc69f18390) | `ANDROID: arm64: gki: enable kernel features for Droidspaces`. Menghapus `# CONFIG_PID_NS is not set` dan menambahkan opsi GKI panduan dalam bentuk `savedefconfig`. |

Patch kABI mengikuti [patch GKI 6.12+ Droidspaces](https://github.com/ravindu644/Droidspaces-OSS/blob/main/Documentation/resources/kernel-patches/GKI/kernel-6.12/001.GKI-6.12-or-above-fix_sysvipc_kabi.patch).
Dua penyesuaian gaya: `__packed` menggantikan `__attribute__((packed))`,
dan deklarasi lama dihapus alih-alih dikomentari. Nama field tetap
`sysvsem` dan `sysvshm`.

## Opsi GKI

| Kebutuhan | Opsi | Tindakan di 7.3 |
|---|---|---|
| IPC | `SYSVIPC`, `POSIX_MQUEUE` | Ditambahkan |
| Namespace | `PID_NS`, `IPC_NS` | `# CONFIG_PID_NS is not set` dihapus; `PID_NS`, `IPC_NS`, `UTS_NS` dan `NET_NS` aktif lewat default. `NAMESPACES` sudah aktif |
| Akses perangkat | `DEVTMPFS` | Ditambahkan |
| NAT IPv4 | `NETFILTER_XT_MATCH_ADDRTYPE` | Ditambahkan; NAT, masquerade, TCPMSS, routing dan `NF_CONNTRACK` sudah aktif |
| NAT IPv6 | `IP6_NF_NAT`, `IP6_NF_TARGET_MASQUERADE` | Ditambahkan |
| Macvlan | `MACVLAN` | Ditambahkan |
| Container tanpa hak istimewa | `USER_NS` | Ditambahkan |
| UFW | `NETFILTER_XT_MATCH_RECENT` | Ditambahkan; `IP_NF_TARGET_REJECT`, `IP6_NF_TARGET_REJECT` dan `NETFILTER_XT_TARGET_LOG` sudah aktif |
| Fail2Ban | `IP_SET`, `IP_SET_HASH_IP`, `IP_SET_HASH_NET`, `NETFILTER_XT_SET` | Ditambahkan |
| NixOS | `TMPFS_POSIX_ACL`, `TMPFS_XATTR` | `TMPFS_POSIX_ACL` ditambahkan; `TMPFS_XATTR` terpilih olehnya |
| Batas CPU dan proses | `CFS_BANDWIDTH`, `CGROUP_PIDS` | Sudah aktif; tidak diubah |
| Batas memori | `MEMCG`, `MEMCG_SWAP` | `MEMCG` sudah aktif. `MEMCG_SWAP` dan `MEMCG_SWAP_ENABLED` tidak ada di Kconfig 7.3; `swapaccount=` hanya opsi usang |
| Cgroup, seccomp, loop, ext4, overlay, FUSE, TUN, veth, bridge | `CGROUPS`, `SECCOMP`, `BLK_DEV_LOOP`, `EXT4_FS`, `OVERLAY_FS`, `FUSE_FS`, `TUN`, `VETH`, `BRIDGE` | Sudah aktif |

`CONFIG_CGROUP_DEVICE`, `CONFIG_BRIDGE_NETFILTER` dan `CONFIG_NF_TABLES`
tetap nonaktif karena tidak ada di daftar GKI panduan. Jangan menambah opsi
lain tanpa memeriksa dampaknya ke ABI lokal.

`CONFIG_USER_NS` membuat `make_kuid` dan `make_kgid` menjadi fungsi
eksternal di `uidgid.h`. Lima modul debug MTK dan `mtk_hcp_isp71.ko`
mengimpor keduanya bersama `init_user_ns`; ketiganya tercakup
[daftar izin lokal](../ABI.md#abi-lokal-x6871).

`gki_defconfig` disimpan dalam bentuk keluaran `savedefconfig`. Opsi yang
aktif lewat default atau `select`, termasuk `CONFIG_PID_NS`, `CONFIG_IPC_NS`
dan `CONFIG_TMPFS_XATTR`, tidak dicantumkan tetapi tetap bernilai `y` pada
`.config` hasil resolusi. Jangan menghasilkan ulang berkas dengan gcc host;
opsi bergantung toolchain seperti `CONFIG_RUST`, `CONFIG_CFI` dan
`CONFIG_KASAN_HW_TAGS` hanya terlihat pada build AOSP dengan Clang dan Rust.

## Verifikasi

| Pemeriksaan | Status |
|---|---|
| Build kernel dan modul 7.3, audit ABI lokal | **8/8 lokal** pada 22 Desember 2026; rincian di [riwayat validasi](../validation/history/builds.md#build-droidspaces) |
| Pembanding STG terhadap build sebelumnya | Belum dijalankan; runner CI tidak membawa `previous.stg` |
| Pasang pada firmware lengkap 165SP09 dan jalankan **Settings > Requirements > Check Requirements** di aplikasi Droidspaces | Belum dijalankan |
| Boot dan uji fungsi perangkat | Belum dijalankan |
