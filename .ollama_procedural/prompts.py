from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from expressions import get_definition_key

DOCS_DIR = Path(__file__).resolve().parent / "docs"
OPERATOR_SECTION_PATTERN = re.compile(
    r"^## (?P<name>[A-Z0-9_]+)\n(?P<body>.*?)(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)


@lru_cache(maxsize=None)
def _load_text(name: str) -> str:
    return (DOCS_DIR / name).read_text(encoding="utf-8").strip()


@lru_cache(maxsize=1)
def _load_operator_definitions() -> dict[str, str]:
    definitions: dict[str, str] = {}
    for match in OPERATOR_SECTION_PATTERN.finditer(
        _load_text("operator_definitions.md")
    ):
        definitions[match.group("name")] = match.group("body").strip()
    return definitions


SYSTEM_PROMPT = _load_text("system_prompt.md")
CONCLUSION_SYSTEM_PROMPT = _load_text("conclusion_prompt.md")


def get_operator_definition(expr: str) -> str:
    op_name = get_definition_key(expr)
    if not op_name:
        return ""

    definition = _load_operator_definitions().get(op_name, "")
    if not definition:
        return ""

    return f"<definition>\n**{op_name}**: {definition}\n</definition>"


def build_prompt(truth_table: str, target_step_label: str, target_expr: str) -> str:
    definition = get_operator_definition(target_expr)
    return f"""### Current Truth Table

{truth_table}

Selected step label: `{target_step_label}`
Selected step expression: `{target_expr}`

{definition}

Use the exact three phases from the system prompt:
1. observations from the current trace
2. candidate next operations
3. deduction for the selected step

In Phase 2, include `{target_expr}` as one of the candidates.
In Phase 3, explain why `{target_step_label}: {target_expr}` is justified by the current trace without treating it as already proven or inevitable.
"""


def build_final_summary_prompt(truth_table: str) -> str:
    return f"""The bit-manipulation trace is now complete. Here is the final truth table:

{truth_table}

Please provide a final analytical summary and verification that the solution has been correctly found."""
