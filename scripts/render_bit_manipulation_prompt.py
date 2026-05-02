from __future__ import annotations

import argparse
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
PROMPT_RENDERER_PATH = (
    REPO_ROOT / "reasoning" / "bit_manipulation" / "prompt_renderer.py"
)
PROMPT_RENDERER_SPEC = spec_from_file_location(
    "tonghuikang_prompt_renderer", PROMPT_RENDERER_PATH
)
if PROMPT_RENDERER_SPEC is None or PROMPT_RENDERER_SPEC.loader is None:
    raise RuntimeError(f"Unable to load module from {PROMPT_RENDERER_PATH}")
prompt_renderer = module_from_spec(PROMPT_RENDERER_SPEC)
sys.modules.setdefault(PROMPT_RENDERER_SPEC.name, prompt_renderer)
PROMPT_RENDERER_SPEC.loader.exec_module(prompt_renderer)

DEFAULT_DATASET_JSONL = prompt_renderer.DEFAULT_DATASET_JSONL
DEFAULT_SYSTEM_PROMPT_PATH = prompt_renderer.DEFAULT_SYSTEM_PROMPT_PATH
DEFAULT_FULL_PROMPT_TEMPLATE_PATH = prompt_renderer.DEFAULT_FULL_PROMPT_TEMPLATE_PATH
compose_full_prompt = prompt_renderer.compose_full_prompt
load_full_prompt_template = prompt_renderer.load_full_prompt_template
load_prompt_bundle = prompt_renderer.load_prompt_bundle
load_system_prompt = prompt_renderer.load_system_prompt


def render_prompt(
    *,
    problem_id: str,
    dataset_jsonl: Path = DEFAULT_DATASET_JSONL,
    system_prompt_path: Path = DEFAULT_SYSTEM_PROMPT_PATH,
    template_path: Path = DEFAULT_FULL_PROMPT_TEMPLATE_PATH,
) -> str:
    bundle = load_prompt_bundle(problem_id, dataset_jsonl=dataset_jsonl)
    system_prompt = load_system_prompt(system_prompt_path)
    template = load_full_prompt_template(template_path)
    return compose_full_prompt(
        template=template,
        bundle=bundle,
        system_prompt=system_prompt,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Render a full bit-manipulation prompt from one dataset row."
    )
    parser.add_argument("--problem", required=True, help="Problem id to render.")
    parser.add_argument("--dataset-jsonl", type=Path, default=DEFAULT_DATASET_JSONL)
    parser.add_argument(
        "--system-prompt-path", type=Path, default=DEFAULT_SYSTEM_PROMPT_PATH
    )
    parser.add_argument(
        "--template-path", type=Path, default=DEFAULT_FULL_PROMPT_TEMPLATE_PATH
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Optional file to write the rendered prompt to. Prints to stdout by default.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    prompt = render_prompt(
        problem_id=args.problem,
        dataset_jsonl=args.dataset_jsonl,
        system_prompt_path=args.system_prompt_path,
        template_path=args.template_path,
    )
    if args.output is None:
        print(prompt)
    else:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(prompt)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
