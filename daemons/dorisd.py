#!/usr/bin/env python3
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.dorisd.daemon import DorisDaemon

if __name__ == "__main__":
    DorisDaemon(ROOT / "glycosys" / "mods").serve()
