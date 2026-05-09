import sys
from pathlib import Path

# Add ollama_procedural to path
sys.path.insert(
    0,
    str(
        Path(
            "/home/enai/Projects/kaggle/nemotron-mrc/references/tonghuikang/ollama_procedural"
        ).resolve()
    ),
)

from cot_builder import CotBuilder
from investigation_loader import load_investigation_rows

rows = load_investigation_rows()
row = next(r for r in rows if r.id == "00066667")

builder = CotBuilder(row=row, client=None)
cot = builder.build()
print(cot)
