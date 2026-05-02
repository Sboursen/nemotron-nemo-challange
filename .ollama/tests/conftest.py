from __future__ import annotations

import sys
from pathlib import Path

OLLAMA_DIR = Path(__file__).resolve().parents[1]
if str(OLLAMA_DIR) not in sys.path:
    sys.path.insert(0, str(OLLAMA_DIR))

SCRIPTS_DIR = OLLAMA_DIR.parent / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))
