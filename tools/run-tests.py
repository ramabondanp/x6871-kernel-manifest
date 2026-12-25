#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Run the manifest unit tests in parallel processes."""
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
import io
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def groups(suite):
    """Split test classes, except those that share setUpClass or a module fixture."""
    result = {}
    for case in cases(suite):
        cls = type(case)
        shared = (cls.setUpClass.__func__ is not unittest.TestCase.setUpClass.__func__ or
                  hasattr(sys.modules[cls.__module__], "setUpModule"))
        key = f"{cls.__module__}.{cls.__qualname__}" if shared else case.id()
        result.setdefault(key, []).append(case.id())
    return list(result.values())


def run(names):
    stream = io.StringIO()
    # Commands started by a test write to the real descriptors. Keep that
    # output apart and show it only for a failing group.
    with tempfile.TemporaryFile() as output:
        os.dup2(output.fileno(), 1)
        os.dup2(output.fileno(), 2)
        suite = unittest.defaultTestLoader.loadTestsFromNames(names)
        result = unittest.TextTestRunner(stream, buffer=True).run(suite)
        output.seek(0)
        log = output.read().decode(errors="replace") + stream.getvalue()
    ok = result.wasSuccessful() and result.testsRun == len(names)
    return ok, result.testsRun, [f"{case.id()}: {why}" for case, why in result.skipped], log


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", nargs="?", default="tests", help="tests or one of its subdirectories")
    parser.add_argument("-j", "--jobs", type=int, default=len(os.sched_getaffinity(0)))
    args = parser.parse_args()
    os.chdir(ROOT)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(ROOT))
    start = time.monotonic()
    # A module that fails to import becomes a _FailedTest, which cannot be
    # loaded again by name. Report it here instead of losing it in a worker.
    loader = unittest.TestLoader()
    suite = loader.discover(args.folder, top_level_dir=str(ROOT))
    if loader.errors:
        sys.exit("\n".join(loader.errors))
    work = groups(suite)
    expected = sum(map(len, work))
    if not expected:
        sys.exit(f"Tidak ada tes di {args.folder}")
    total, failed, skipped = 0, 0, []
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for future in as_completed([pool.submit(run, names) for names in work]):
            ok, count, skips, log = future.result()
            total += count
            skipped += skips
            if not ok:
                failed += 1
                print(log, file=sys.stderr)
    for line in sorted(skipped):
        print(f"SKIP {line}")
    print(f"{total}/{expected} tes, {failed} kelompok gagal, {len(skipped)} dilewati, "
          f"{time.monotonic() - start:.0f} dtk")
    sys.exit(bool(failed) or total != expected)


if __name__ == "__main__":
    main()
