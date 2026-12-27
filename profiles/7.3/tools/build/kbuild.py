#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Turn the module declarations in the device and vendor repos into Kbuild files.

The declarations stay in BUILD.bazel and .bzl files, which use Python syntax.
They are evaluated here with a small set of functions. Bazel is not involved.
"""
import argparse
from pathlib import Path
import os
import re
import shlex
import types

KVER = "7.3"
DEVICE = f"kernel_device_modules-{KVER}"
VENDOR = "vendor/mediatek/kernel_modules"
# Private headers in common come last, after the headers of each module.
COMMON_LINUX = [f"common/{path}" for path in (
    "arch/arm64/include", "arch/arm64/include/uapi", "drivers/dma", "drivers/extcon",
    "drivers/opp", "drivers/pci", "drivers/pci/controller/dwc", "drivers/thermal",
    "drivers/ufs", "drivers/usb", "sound/usb", "include", "include/uapi", "drivers/usb/host")]
COMMON_PLAIN = ["common/arch/arm64/kvm/hyp/include", "common"]
# Vendor modules with their own Kconfig. modules.sh prepares these files.
CONFIGURED = {"gps_drv_dl_v050", "mali_kbase_mt6895_a16w", "mali_mgm_mt6895_a16w",
              "mali_prot_alloc_mt6895_a16w"}
# The user configuration disables this monitor. Its target exports nothing.
DISABLED = ":irq_monitor"


def unique(items):
    return list(dict.fromkeys(items))


def pattern(text):
    """Compile a Bazel glob. Only ** crosses directories."""
    parts = re.split(r"(\*\*/|\*\*|\*)", text)
    wild = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*"}
    return re.compile("".join(wild.get(part, re.escape(part)) for part in parts) + r"\Z")


def ignore(*_args, **_kwargs):
    return None


def fail(*message):
    raise ValueError(" ".join(map(str, message)))


class Tree:
    """Packages of one source tree, loaded when a label first refers to them."""

    def __init__(self, root, info):
        self.root = root
        self.info = info
        self.packages, self.modules, self.listing, self.includes = {}, {}, {}, {}
        self.current = []

    def files(self, package):
        if package not in self.listing:
            base, found = self.root / package, []
            for folder, dirs, names in os.walk(base):
                sub = Path(folder).relative_to(base)
                if sub.parts and {"BUILD.bazel", "BUILD"} & set(names):
                    dirs.clear()  # A nested package owns its files.
                    continue
                found += [str(sub / name) for name in names]
            self.listing[package] = sorted(found)
        return self.listing[package]

    def glob(self, include, exclude=(), **_options):
        include, exclude = ([pattern(p) for p in group] for group in (include, exclude))
        return [name for name in self.files(self.current[-1])
                if any(p.match(name) for p in include) and not any(p.match(name) for p in exclude)]

    def record(self, kind):
        def rule(name, **attrs):
            self.packages[self.current[-1]][name] = kind, attrs
        return rule

    def scope(self):
        """Names visible in both BUILD.bazel and .bzl files."""
        names = dict(glob=self.glob, print=ignore, fail=fail, struct=types.SimpleNamespace,
                     select=lambda options, **_: options.get("//conditions:default", []))
        names["native"] = types.SimpleNamespace(
            glob=self.glob, filegroup=self.record("files"), genrule=ignore,
            config_setting=ignore, package_name=lambda: self.current[-1])

        def load(path, *wanted, **renamed):
            source = self.module(path)
            for name in wanted:
                names[name] = source.get(name, ignore)
            for alias, name in renamed.items():
                names[alias] = source.get(name, ignore)
        names["load"] = load
        return names

    def module(self, label):
        if label.startswith("@mgk_info"):
            return self.info
        if label.endswith(":mgk_ddk_ko.bzl"):
            return dict(define_mgk_ddk_ko=self.record("module"))
        if label.endswith("kleaf:kernel.bzl"):
            return dict(ddk_headers=self.record("headers"))
        # The device list in registry.bzl replaces the platform wide mgk_64 lists.
        if label.startswith(("//build/", "//common", "@")) or label.endswith("/mgk_64.bzl"):
            return {}
        package, name = self.resolve(label, self.current[-1])
        path = self.root / package / name
        if path not in self.modules:
            self.modules[path] = names = self.scope()
            self.current.append(package)
            exec(compile(path.read_text(), str(path), "exec"), names)
            self.current.pop()
        return self.modules[path]

    def package(self, package):
        if package not in self.packages:
            self.packages[package] = {}
            names = self.scope()
            names.update(filegroup=self.record("files"),
                         **dict.fromkeys(("package", "exports_files", "config_setting",
                                          "genrule", "licenses"), ignore))
            path = self.root / package / "BUILD.bazel"
            self.current.append(package)
            exec(compile(path.read_text(), str(path), "exec"), names)
            self.current.pop()
        return self.packages[package]

    @staticmethod
    def resolve(label, package):
        if label.startswith("//"):
            package, _, name = label[2:].partition(":")
            return package, name or package.rsplit("/", 1)[-1]
        return package, label.removeprefix(":")

    def rule(self, target, kind):
        found = self.package(target[0]).get(target[1], (None, None))
        return found[1] if found[0] == kind else None

    def sources(self, target):
        """Expand a file, filegroup or header target into repository paths."""
        kind, attrs = self.package(target[0]).get(target[1], ("source", None))
        if kind == "source":
            return [f"{target[0]}/{target[1]}"]
        labels = attrs.get({"files": "srcs", "headers": "hdrs"}.get(kind, ""), None) or []
        return unique(path for label in labels
                      for path in self.sources(self.resolve(label, target[0])))

    def exported(self, target):
        """Include directories a target hands to its users, nearest first."""
        if target not in self.includes:
            package = target[0]
            kind, attrs = self.package(package).get(target[1], (None, {}))
            result = []
            if kind in ("headers", "module"):
                linux = attrs.get("linux_includes") if kind == "headers" else None
                own = self.folders(package, attrs.get("includes"), linux)
                result = [own] if any(own) else []
                for label in attrs.get("hdrs") or []:
                    result += self.exported(self.resolve(label, package))
                if attrs.get("module_type") == "main":
                    for label in attrs.get("ko_deps") or []:
                        result += self.exported(self.resolve(label, package))
            self.includes[target] = unique(result)
        return self.includes[target]

    @staticmethod
    def folders(package, plain, linux):
        return tuple(tuple(os.path.normpath(f"{package}/{path}") for path in paths or [])
                     for paths in (plain, linux))

    def dependencies(self, target):
        attrs = self.rule(target, "module")
        if attrs is None:
            raise ValueError(f"Modul tidak ditemukan: //{target[0]}:{target[1]}")
        return [self.resolve(label, target[0]) for label in attrs.get("ko_deps") or []
                if not label.endswith(DISABLED)]


def selected(tree, device):
    """Follow module dependencies from the runtime allowlist of the device."""
    tree.current.append(DEVICE)
    registry = tree.module(f"//{DEVICE}:kernel/kleaf/devices/registry.bzl")
    tree.current.pop()
    pending = [tree.resolve(label, DEVICE) for label in registry["DEVICE_MODULES"][device]]
    found = set()
    while pending:
        target = pending.pop()
        if target not in found:
            found.add(target)
            pending += tree.dependencies(target)
    # A main target builds its submodules in one directory.
    parts = {part for target in found
             if tree.rule(target, "module").get("module_type") == "main"
             for part in tree.dependencies(target)}
    return sorted(found - parts)


def compile_options(tree, package, attrs):
    for option in attrs.get("copts") or []:
        for name, path in (("srctree", "common"), ("DEVICE_MODULES_PATH", DEVICE)):
            option = option.replace(f"$({name})", str(tree.root / path))
        option = re.sub(r"\$\((?:location|execpath) ([^)]+)\)",
                        lambda match: str(tree.root / tree.sources(
                            tree.resolve(match[1], package))[0]), option)
        yield option.replace("$(ROOT_DIR)", str(tree.root))


def describe(tree, target):
    """Collect everything one .ko needs. Paths are relative to the package."""
    package, name = target
    attrs = tree.rule(target, "module")
    part = attrs.get("module_type") == "sub"
    headers = set(attrs.get("hdrs") or [])
    sources = attrs.get("srcs")
    if sources is None:
        tree.current.append(package)
        sources = tree.glob(["**/*.c", "**/*.h"], exclude=[".*", ".*/**"])
        tree.current.pop()

    def objects(labels):
        paths = unique(path for label in labels
                       for path in tree.sources(tree.resolve(label, package)))
        local = [path.removeprefix(package + "/") for path in paths
                 if path.startswith(package + "/") and not path.endswith(".h")]
        if any(not path.endswith(".c") for path in local):
            raise ValueError(f"Jenis sumber belum didukung pada //{package}:{name}")
        return [path[:-2] + ".o" for path in local]

    groups = [(None, True, objects(label for label in sources if label not in headers))]
    for config, choices in (attrs.get("conditional_srcs") or {}).items():
        groups += [(config, bool(value), objects(labels)) for value, labels in choices.items()]
    used = [(DEVICE, "headers"), *tree.dependencies(target)]
    used += [tree.resolve(label, package) for key in ("header_deps", "prebuilt_srcs", "hdrs")
             for label in attrs.get(key) or []]
    found = [tree.folders(package, attrs.get("includes"),
                          None if part else attrs.get("linux_includes"))]
    for other in used:
        found += tree.exported(other)
    plain, linux = (unique(path for pair in unique(found) for path in pair[side])
                    for side in (0, 1))
    flags = [f"-D{item}" for item in attrs.get("local_defines") or []]
    flags += [f"-I{tree.root / path}" for path in plain + ([] if part else COMMON_PLAIN)]
    flags += compile_options(tree, package, attrs)
    return types.SimpleNamespace(
        out=Path(attrs.get("out") or name + ".ko").with_suffix(""), groups=groups, flags=flags,
        linux=linux + ([] if part else COMMON_LINUX))


def makefile(module):
    """Kbuild lines for one module, without the include path of its directory."""
    name, folder = module.out.name, module.out.parent
    groups = [(config, value, [os.path.relpath(path, folder) for path in paths])
              for config, value, paths in module.groups]
    objects = unique(path for *_, paths in groups for path in paths)
    alone = objects == [name + ".o"]
    if not objects or (name + ".o" in objects and not alone):
        raise ValueError(f"Daftar sumber tidak valid untuk {name}.ko")
    lines = [f"obj-m += {name}.o"]
    for config, value, paths in groups:
        if alone or not paths:
            continue
        switch = f"$({config})" if config and value else "y"
        rows = [f"{name}-{switch} += {path}" for path in paths]
        lines += [f"ifeq ($({config}),)", *rows, "endif"] if config and not value else rows
    for path in objects:
        lines += [f"CFLAGS_{path} += @$(obj)/{name}.cflags",
                  f"$(obj)/{path}: $(obj)/{name}.cflags"]
    return lines


def rules(tree, target):
    """Return the Kbuild files and compiler response files of one target."""
    attrs = tree.rule(target, "module")
    if attrs.get("module_type") == "main":
        parts = [describe(tree, part) for part in tree.dependencies(target)]
        shared = unique([os.path.normpath(f"{target[0]}/{path}")
                         for path in attrs.get("linux_includes") or []] +
                        [path for part in tree.dependencies(target)
                         for pair in tree.exported(part) for path in pair[1]] + COMMON_LINUX)
    else:
        parts, shared = [describe(tree, target)], []
    makefiles, flags, include = {}, {}, {}
    for part in parts:
        folder = part.out.parent
        makefiles.setdefault(folder, []).extend(makefile(part))
        include.setdefault(folder, []).extend(part.linux)
        flags[part.out.with_suffix(".cflags")] = "".join(
            shlex.quote(flag) + "\n" for flag in part.flags)
    for folder, lines in makefiles.items():
        paths = unique(include[folder] + shared)
        lines.append("LINUXINCLUDE := " + " ".join(f"-I{tree.root / path}" for path in paths) +
                     " $(LINUXINCLUDE)")
    return makefiles, flags


def write(path, data):
    # Keep the time of unchanged files. Kbuild lists them as prerequisites.
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError(f"Symlink output tidak diizinkan {path}")
    if not path.exists() or path.read_text() != data:
        path.write_text(data)


def stage(tree, out, device, configured):
    names, entries, labels = set(), [], []
    for package, name in selected(tree, device):
        # Two packages may use the same target name.
        alias = name if name not in names else f"{name}_{Path(package).name}"
        if alias in names:
            raise ValueError(f"Nama target ganda {alias}")
        names.add(alias)
        labels.append(f"//{package}:{name}\n")
        link = out / "src" / alias
        link.parent.mkdir(exist_ok=True)
        if not link.is_symlink():
            link.symlink_to(tree.root / package)
        if link.resolve(strict=True) != (tree.root / package).resolve(strict=True):
            raise ValueError(f"Direktori sumber berbeda {link}")
        prefix = []
        if name in configured:
            include = out / "cfg" / name / "include"
            if not (include / "generated/autoconf.h").is_file():
                raise ValueError(f"Konfigurasi modul tidak ditemukan untuk {name}")
            prefix = [f"include {include}/config/auto.conf"]
        makefiles, flags = rules(tree, (package, name))
        for folder, lines in makefiles.items():
            entries.append(f"obj-m += {(Path(alias) / folder).as_posix()}/\n")
            extra = [f"LINUXINCLUDE := -I{include} $(LINUXINCLUDE)"] if prefix else []
            write(out / "rules" / alias / folder / "Kbuild",
                  "\n".join([f"# //{package}:{name}", *prefix, *lines, *extra]) + "\n")
        for path, text in flags.items():
            write(out / "obj" / alias / path, text)
    write(out / "rules/Kbuild", "".join(entries))
    write(out / "targets", "".join(labels))
    print(f"{len(labels)} target modul, {len(configured)} konfigurasi modul")


def load_tree(root, device, platform, overlays):
    info = dict(kernel_version=KVER, KERNEL_VERSION=f"kernel-{KVER}", TARGET_DEVICE=device,
                SUPPORT_PLATFORM=platform, DEFCONFIG_OVERLAYS=overlays, SOURCE_DATE_EPOCH="0",
                KERNEL_BUILD_VARIANT="user")
    return Tree(root, info)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lab", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    try:
        stage(load_tree(args.lab.resolve(), os.environ["TARGET_DEVICE"], os.environ["PLATFORM"],
                        os.environ["OVERLAYS"]),
              args.out.resolve(), os.environ["TARGET_DEVICE"], CONFIGURED)
    except (OSError, KeyError, ValueError) as exc:
        parser.exit(1, f"Gagal menyusun aturan modul: {exc}\n")
