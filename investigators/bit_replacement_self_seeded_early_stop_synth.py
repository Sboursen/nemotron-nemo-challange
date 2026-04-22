"""Synthetic-data entrypoint copied from early-stop investigator.

This keeps a dedicated investigator path for synthetic workflows without touching
the canonical early-stop implementation.
"""

from __future__ import annotations

from pathlib import Path
import sys

_THIS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_THIS_DIR))
sys.path.insert(0, str(_THIS_DIR.parent))

from bit_replacement_self_seeded_early_stop import (  # noqa: E402,F401
    BitTracker,
    N_BITS,
    StageCatalog,
    analyze_problem,
    build_next_stage,
    build_run_summary,
    build_stage_zero,
    finalize_tracker,
    load_problem_ids,
    main,
    make_bit_trackers,
    mask_from_bits,
    observe_bit_at_stage,
    tracker_report,
)


if __name__ == "__main__":
    main()
