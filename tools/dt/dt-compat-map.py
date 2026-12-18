#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Petakan compatible string DT -> modul .ko yang mengklaimnya.

Alias `of:N*T*C<compatible>` di dalam .ko menunjukkan kandidat driver.
Periksa hasil probe pada perangkat untuk memastikan driver terikat.

Pakai:
    ./tools/dt/dt-compat-map.py <dir-ko> [<dir-ko> ...] > map.tsv

Output TSV: compatible<TAB>modul<TAB>dir-asal
"""

import argparse
from pathlib import Path
import subprocess


def aliases(path):
    text = subprocess.run(
        ["strings", "-a", path], stdout=subprocess.PIPE, check=True
    ).stdout.decode("utf-8", "replace")
    name = None
    comps = []
    for line in text.splitlines():
        if line.startswith("name=") and name is None:
            name = line[5:]
        elif line.startswith("alias=of:"):
            rest = line[len("alias=of:"):]
            # of:NxxxTyyyCcompatible  -> ambil setelah 'C' pertama sesudah 'T'
            t = rest.find("T")
            if t < 0:
                continue
            c = rest.find("C", t)
            if c < 0:
                continue
            comp = rest[c + 1:]
            if comp:
                comps.append(comp)
    return name or path.stem, set(comps)


def main(dirs):
    seen = set()
    for d in dirs:
        root = Path(d).resolve(strict=True)
        modules = sorted(root.rglob("*.ko"))
        if not modules:
            raise ValueError(f"tidak ada berkas .ko di {root}")
        for p in modules:
            name, comps = aliases(p)
            for comp in comps:
                seen.add((comp, name, root))
    for comp, name, root in sorted(seen):
        print(f"{comp}\t{name}\t{root}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dirs", nargs="+", type=Path)
    try:
        main(parser.parse_args().dirs)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
