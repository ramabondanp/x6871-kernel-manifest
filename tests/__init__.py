# SPDX-License-Identifier: GPL-2.0-only
"""Let the tests import the shared tools and the 7.3 profile tools."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "profiles/7.3/tools"), str(ROOT / "tools")]
