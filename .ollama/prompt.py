from __future__ import annotations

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
SYSTEM_PROMPT_PATH = prompt_renderer.DEFAULT_SYSTEM_PROMPT_PATH
FULL_PROMPT_TEMPLATE_PATH = prompt_renderer.DEFAULT_FULL_PROMPT_TEMPLATE_PATH
REQUIRED_DATASET_FIELDS = prompt_renderer.REQUIRED_DATASET_FIELDS
ExamplePair = prompt_renderer.ExamplePair
PromptBundle = prompt_renderer.PromptBundle
compose_shared_full_prompt = prompt_renderer.compose_full_prompt
load_shared_full_prompt_template = prompt_renderer.load_full_prompt_template
load_prompt_bundle = prompt_renderer.load_prompt_bundle
load_shared_system_prompt = prompt_renderer.load_system_prompt


def load_system_prompt(path: Path = SYSTEM_PROMPT_PATH) -> str:
    return load_shared_system_prompt(path)


def load_full_prompt_template(path: Path = FULL_PROMPT_TEMPLATE_PATH) -> str:
    return load_shared_full_prompt_template(path)


def compose_full_prompt(
    *, system_prompt: str, template: str, bundle: PromptBundle
) -> str:
    return compose_shared_full_prompt(
        template=template,
        bundle=bundle,
        system_prompt=system_prompt,
    )
