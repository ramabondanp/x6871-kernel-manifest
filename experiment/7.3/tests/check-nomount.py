#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Periksa integrasi NoMount terhadap header dan aturan 7.3 di lab full."""
from pathlib import Path
import re
import sys


def collapse(text):
    return re.sub(r"\s+", " ", text)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    if len(sys.argv) != 2:
        sys.exit("Pemakaian: check-nomount.py LAB_FULL")
    lab = Path(sys.argv[1]).resolve()
    common = lab / "common" if (lab / "common/fs").is_dir() else lab
    require((common / "fs").is_dir() and (common / "include/linux/fs.h").is_file(),
            "Direktori common tidak valid")

    source = (common / "fs/nomount/nomount.c").read_text()
    header = (common / "fs/nomount/nomount.h").read_text()
    kconfig = (common / "fs/nomount/Kconfig").read_text()
    makefile = (common / "fs/nomount/Makefile").read_text()
    fs_kconfig = (common / "fs/Kconfig").read_text()
    fs_makefile = (common / "fs/Makefile").read_text()
    defconfig = (common / "arch/arm64/configs/gki_defconfig").read_text()

    require(source.startswith("// SPDX-License-Identifier: GPL-2.0-only\n"),
            "SPDX nomount.c")
    require(header.startswith("/* SPDX-License-Identifier: GPL-2.0-only */\n"),
            "SPDX nomount.h")
    require(kconfig.startswith("# SPDX-License-Identifier: GPL-2.0-only\n"),
            "SPDX Kconfig")
    require(makefile.startswith("# SPDX-License-Identifier: GPL-2.0-only\n"),
            "SPDX Makefile")
    require(not re.search(r"(?<!BUILD_)BUG(?:_ON)?\(", source + header),
            "BUG/BUG_ON di NoMount")
    require(not re.search(r"\bWARN(?:_ON)?\(", source + header),
            "WARN di NoMount")

    require('source "fs/nomount/Kconfig"' in fs_kconfig, "fs/Kconfig belum memuat NoMount")
    require("obj-$(CONFIG_NOMOUNT)" in fs_makefile, "fs/Makefile belum memuat NoMount")
    require("CONFIG_NOMOUNT=y" in defconfig.splitlines(), "CONFIG_NOMOUNT tidak aktif")
    require("config NOMOUNT" in kconfig and "select KEYS" in kconfig, "Kconfig NoMount")
    require("obj-$(CONFIG_NOMOUNT) += nomount.o" in makefile, "Makefile NoMount")

    # 7.x tidak lagi memerlukan namespace ekspor VFS internal Android.
    require(re.search(r"#if LINUX_VERSION_CODE >= KERNEL_VERSION\(7, 0, 0\)", source),
            "Gerbang namespace 7.x")
    gate = source.index("#if LINUX_VERSION_CODE >= KERNEL_VERSION(7, 0, 0)")
    imports = source.index("MODULE_IMPORT_NS(")
    require(gate < imports and
            "#elif LINUX_VERSION_CODE >= KERNEL_VERSION(6, 13, 0)" in source[gate:imports],
            "Namespace 6.13-6.18 masih berlaku untuk 7.x")
    require('NOMOUNT_BASE_VERSION "24"' in header, "Versi protokol NoMount")
    require('.name = "nomount"' in source, "Nama key type NoMount")

    fs = (common / "include/linux/fs.h").read_text()
    dcache = (common / "include/linux/dcache.h").read_text()
    namei = (common / "include/linux/namei.h").read_text()
    xattr = (common / "include/linux/xattr.h").read_text()
    fscrypt = (common / "include/linux/fscrypt.h").read_text()
    cfs, cdcache, cnamei, cxattr = map(collapse, (fs, dcache, namei, xattr))

    # Hasil deteksi yang dipakai Makefile NoMount untuk 7.3.
    require(not re.search(r"\(\*\s*__get\)", xattr), "NM_HAS_XATTR__GET berubah")
    require(re.search(r"vfs_getattr_nosec([^;]*,){3}", fs),
            "NM_HAS_GETATTR_REQUEST_MASK berubah")
    iterate = [line for line in fs.splitlines()
               if re.search(r"\biterate\b", line) and "dir_context" in line]
    require(not iterate, "NM_HAS_ITERATE berubah")

    require("inode_state_read_once" in cfs and "enum inode_state_flags_enum" in cfs,
            "inode_state_read_once hilang")
    require("int (*getattr) (struct mnt_idmap *, const struct path *, struct kstat *, "
            "u32, unsigned int);" in cfs, "Prototipe getattr berubah")
    require("int (*mmap_prepare)(struct vm_area_desc *);" in cfs and
            "int generic_file_mmap_prepare(struct vm_area_desc *desc);" in cfs,
            "mmap_prepare tidak tersedia")
    require("int (*iterate_shared) (struct file *, struct dir_context *);" in cfs,
            "iterate_shared tidak tersedia")
    require("int (*d_revalidate)(struct inode *, const struct qstr *, struct dentry *, "
            "unsigned int);" in cdcache, "Prototipe d_revalidate berubah")
    require("struct dentry *lookup_one_unlocked(struct mnt_idmap *idmap, "
            "struct qstr *name, struct dentry *base);" in cnamei,
            "Prototipe lookup_one_unlocked berubah")
    require("int (*get)(const struct xattr_handler *, struct dentry *dentry, "
            "struct inode *inode, const char *name, void *buffer, size_t size);" in cxattr,
            "Prototipe xattr get berubah")
    require("fscrypt_get_inode_info(" in fscrypt, "fscrypt_get_inode_info hilang")

    config = lab / "out_bazel_7.3/m2/common/.config"
    if config.is_file():
        require("CONFIG_NOMOUNT=y" in config.read_text().splitlines(),
                "Build lab tidak memakai CONFIG_NOMOUNT=y")

    print("PASS NoMount: fs/nomount, Kconfig, gki_defconfig dan API VFS 7.3 cocok")


if __name__ == "__main__":
    try:
        main()
    except ValueError as error:
        sys.exit(f"FAIL NoMount: {error}")
