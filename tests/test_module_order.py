#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Keep the original module order command working without duplicate discovery."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).parent / "boot/test_module_order.py"), run_name="__main__")
