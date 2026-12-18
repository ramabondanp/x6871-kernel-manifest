#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Drop ack_headers entries that do not exist in the pinned 6.18 GKI tree.

The 6.12 port lists 4k+ GKI headers used by MTK out-of-tree code.  Linux 6.18
moved/removed some of them; leaving the labels in `ack_headers.bzl` makes Bazel
fail with "no such target".  Run after syncing the 6.18 workspace:

    python3 tools/kleaf/audit-6.18-ack-headers.py --gki common \
        --headers kernel_device_modules-6.18/kernel/kleaf/ack_headers.bzl

Review the report before running the same command with --apply.
"""

import argparse
from pathlib import Path
import re

from gki_618 import gki_tree, write_bzl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gki", type=gki_tree, default="common")
    ap.add_argument("--headers", type=Path,
                    default="kernel_device_modules-6.18/kernel/kleaf/"
                            "ack_headers.bzl")
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    pat = re.compile(r'^\s*"//common:([^"]+)"')
    kept, missing = [], []
    matched = 0
    with args.headers.open() as f:
        for line in f:
            m = pat.search(line)
            if not m:
                kept.append(line)
                continue
            path = m.group(1)
            if (args.gki / path).is_file():
                matched += 1
                kept.append(line)
            else:
                missing.append(path)

    print(f"missing in {args.gki}: {len(missing)}")
    for p in missing[:50]:
        print("  " + p)
    if len(missing) > 50:
        print(f"  ... and {len(missing) - 50} more")
    if args.apply and missing:
        if not matched:
            ap.error("no matching headers, refusing to remove every //common label")
        write_bzl(args.headers, "".join(kept))
        print(f"updated {args.headers}: {len(kept)} lines")


if __name__ == "__main__":
    main()
