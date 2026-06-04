"""CLI for explicit bit-manipulation debug artifact export."""

from __future__ import annotations

import argparse
from datetime import UTC, datetime
from pathlib import Path
from typing import Sequence

from reasoners.bit_manipulation.batch import export_bit_debug_batch
from reasoners.bit_manipulation.debug_export import (
    _resolve_export_root,
    _sanitize_path_component,
)
from reasoners.bit_manipulation.input import (
    DEFAULT_PROBLEMS_JSONL,
    load_investigation_problems,
)


def main(argv: Sequence[str] | None = None) -> None:
    args = _parse_args(argv)
    ids = tuple(args.ids) if args.ids else None
    problems = load_investigation_problems(
        path=args.input_path,
        ids=ids,
        limit=None if ids else args.limit,
    )
    batch_id = args.batch_id or datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    artifacts_root = _resolve_export_root(args.artifacts_root)
    summary = export_bit_debug_batch(
        problems,
        batch_id=batch_id,
        export_root=artifacts_root,
        export_private=args.export_private,
    )
    batch_dir = artifacts_root / "batches" / _sanitize_path_component(batch_id)
    print(f"batch_dir={batch_dir}")
    print(
        " ".join(
            (
                f"requested={summary['total_requested']}",
                f"solved={summary['solved_count']}",
                f"skipped={summary['skipped_count']}",
                f"failed={summary['failed_count']}",
            )
        )
    )


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run bit-manipulation investigation rows with explicit artifacts."
    )
    parser.add_argument(
        "--id",
        dest="ids",
        action="append",
        default=None,
        help="Problem id to export. May be passed multiple times.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Number of canonical rows to export when --id is omitted.",
    )
    parser.add_argument(
        "--input-path",
        type=Path,
        default=DEFAULT_PROBLEMS_JSONL,
        help="Canonical bit-manipulation problems JSONL path.",
    )
    parser.add_argument(
        "--artifacts-root",
        type=Path,
        default=None,
        help=(
            "Artifact root override. Defaults to "
            "reasoners/bit_manipulation/.tmp/<timestamp>."
        ),
    )
    parser.add_argument("--batch-id", default=None)
    parser.add_argument(
        "--export-private",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Write private debug artifacts. Defaults to enabled.",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    main()
