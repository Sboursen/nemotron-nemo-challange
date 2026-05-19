"""CLI for running investigation rows through procedural_cot_reasoner."""

from __future__ import annotations

import argparse
from pathlib import Path

from ..investigation_loader import (
    DEFAULT_INVESTIGATION_PATH,
    load_investigation_problems,
    select_investigation_problems,
)
from ..rewrite.adapter import RewriteConfig
from ..rewrite.client import OllamaRewriteClient
from ..runner import ArtifactWritingRunner
from .executor import run_investigation_batch


def main() -> None:
    args = _parse_args()
    problems = load_investigation_problems(args.input_path)
    selected = select_investigation_problems(
        problems,
        problem_id=args.id,
        limit=None if args.id else args.limit,
    )
    artifacts_root = args.artifacts_root
    batch_root = artifacts_root / "batches" if artifacts_root is not None else None
    runner = ArtifactWritingRunner(
        rewrite_config=RewriteConfig(
            enabled=args.rewrite_enabled,
            missing_client_policy=args.rewrite_missing_client_policy,
            max_tokens=args.rewrite_max_tokens,
            temperature=args.rewrite_temperature,
        ),
        rewrite_client=_build_rewrite_client(args),
        artifacts_root=artifacts_root,
        logs_root=args.logs_root,
    )
    summary = run_investigation_batch(
        selected,
        runner=runner,
        batch_id=args.batch_id,
        batch_root=batch_root,
    )
    print(f"batch_dir={summary.batch_dir}")
    print(
        f"attempted={summary.attempted} succeeded={summary.succeeded} failed={summary.failed}"
    )


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run validated bit-manipulation investigation rows."
    )
    parser.add_argument("--id", dest="id", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--input-path", type=Path, default=DEFAULT_INVESTIGATION_PATH)
    parser.add_argument("--artifacts-root", type=Path, default=None)
    parser.add_argument("--logs-root", type=Path, default=None)
    parser.add_argument("--batch-id", default=None)
    parser.add_argument(
        "--rewrite-enabled",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Enable rewrite after grounding. Defaults to enabled; use --no-rewrite-enabled to disable.",
    )
    parser.add_argument(
        "--rewrite-missing-client-policy",
        choices=("error", "skip"),
        default="error",
    )
    parser.add_argument(
        "--rewrite-model",
        default=None,
        help="Ollama model name for markdown rewrite, for example nemotron-3-nano:30b-cloud.",
    )
    parser.add_argument(
        "--rewrite-base-url",
        default="http://127.0.0.1:11434",
        help="Ollama or OpenAI-compatible base URL used when --rewrite-model is set.",
    )
    parser.add_argument(
        "--rewrite-api-key",
        default="ollama",
        help="Bearer token for the rewrite chat-completions endpoint.",
    )
    parser.add_argument(
        "--rewrite-timeout-seconds",
        type=float,
        default=900.0,
        help="Ollama rewrite request timeout in seconds.",
    )
    parser.add_argument("--rewrite-max-tokens", type=int, default=7200)
    parser.add_argument("--rewrite-temperature", type=float, default=0.2)
    parser.add_argument("--rewrite-top-p", type=float, default=0.95)
    parser.add_argument(
        "--rewrite-think",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Allow model thinking during rewrite. Defaults to enabled; use --no-rewrite-think to disable.",
    )
    return parser.parse_args()


def _build_rewrite_client(args: argparse.Namespace) -> OllamaRewriteClient | None:
    if args.rewrite_model is None:
        return None
    return OllamaRewriteClient(
        model=args.rewrite_model,
        base_url=args.rewrite_base_url,
        api_key=args.rewrite_api_key,
        timeout_seconds=args.rewrite_timeout_seconds,
        temperature=args.rewrite_temperature,
        top_p=args.rewrite_top_p,
        max_tokens=args.rewrite_max_tokens,
        think=args.rewrite_think,
    )


if __name__ == "__main__":
    main()
