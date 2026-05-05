from __future__ import annotations

import sys
from pathlib import Path

PROCEDURAL_DIR = Path(__file__).resolve().parents[1]

if str(PROCEDURAL_DIR) not in sys.path:
    sys.path.insert(0, str(PROCEDURAL_DIR))
