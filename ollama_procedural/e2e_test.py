"""Iterative E2E test: run problems through CotBuilder, print full output for review."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from ollama_procedural.cot_builder import CotBuilder
from ollama_procedural.investigation_loader import load_investigation_rows
from ollama_procedural.llm_client import LLMClient, LLMConfig

# Mix of complexity levels: simple, binary, ternary, residual
TEST_IDS = ["0031df9c", "00066667", "000b53cf"]
MODEL = "gemma4:31b-cloud"
BASE_URL = "http://localhost:11434/v1"


def main() -> None:
    print("=" * 70)
    print(f"CoT Builder E2E — {MODEL}")
    print("=" * 70)

    rows = load_investigation_rows()
    test_rows = [r for r in rows if r.id in TEST_IDS]
    test_rows.sort(key=lambda r: TEST_IDS.index(r.id))

    llm_config = LLMConfig(model=MODEL, base_url=BASE_URL)
    client = LLMClient(llm_config)

    # Connectivity check
    try:
        resp = client.chat(system_prompt="Respond with: OK", user_prompt="ping")
        print(f"✓ LLM connected: {resp.content[:20]}\n")
    except Exception as exc:
        print(f"✗ LLM not reachable: {exc}")
        sys.exit(1)

    out_dir = Path(__file__).parent / ".tmp" / "e2e-cot-builder"
    out_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")

    results = []
    for row in test_rows:
        print(f"\n{'═' * 70}")
        print(f"Problem: {row.id} | Formula: {row.chosen_formula}")
        print(
            f"Phase: {row.phase_label} | Target: {row.target} → Gold: {row.gold_answer}"
        )
        print(f"{'═' * 70}\n")

        builder = CotBuilder(row=row, client=client, llm_config=llm_config)
        cot = builder.build()

        # Print full CoT
        print(cot)
        print(f"\n{'─' * 40}")
        print(f"CoT length: {len(cot)} chars")

        ok = f"\\boxed{{{row.gold_answer}}}" in cot
        print(
            f"{'✓' if ok else '✗'} \\boxed{{{row.gold_answer}}} {'found' if ok else 'NOT found'}"
        )

        out_file = out_dir / f"{row.id}_{ts}.md"
        out_file.write_text(cot, encoding="utf-8")
        print(f"Saved: {out_file}")
        results.append((row.id, ok, len(cot)))

    # Summary
    print(f"\n{'═' * 70}")
    print("Summary")
    for rid, ok, length in results:
        print(f"  {rid}: {'✓' if ok else '✗'} ({length} chars)")
    print(f"{'═' * 70}")


if __name__ == "__main__":
    main()
