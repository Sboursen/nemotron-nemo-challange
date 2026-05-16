from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from .expressions import get_definition_key

PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"
OPERATOR_SECTION_PATTERN = re.compile(
    r"^## (?P<name>[A-Z0-9_]+)\n(?P<body>.*?)(?=^## |\Z)",
    re.MULTILINE | re.DOTALL,
)


@lru_cache(maxsize=None)
def _load_prompt_text(name: str) -> str:
    return (PROMPTS_DIR / name).read_text(encoding="utf-8").strip()


@lru_cache(maxsize=1)
def _load_operator_definitions() -> dict[str, str]:
    definitions: dict[str, str] = {}
    text = _load_prompt_text("operator_definitions.md")
    for match in OPERATOR_SECTION_PATTERN.finditer(text):
        definitions[match.group("name")] = match.group("body").strip()
    return definitions


SYSTEM_PROMPT = _load_prompt_text("system_prompt.md")
REASONER_SYSTEM_PROMPT = SYSTEM_PROMPT
OBSERVATIONS_PROMPT_TEMPLATE = _load_prompt_text("observations_prompt_template.md")
CANDIDATES_PROMPT_TEMPLATE = _load_prompt_text("candidates_prompt_template.md")
DEDUCTION_PROMPT_TEMPLATE = _load_prompt_text("deduction_prompt_template.md")
GROUNDED_REWRITE_PROMPT_TEMPLATE = _load_prompt_text("grounded_rewrite_prompt.md")


def get_operator_definition(expr: str) -> str:
    op_name = get_definition_key(expr)
    if not op_name:
        return ""

    return get_operator_definition_by_key(op_name)


def get_operator_definition_by_key(op_name: str) -> str:
    definition = _load_operator_definitions().get(op_name, "")
    if not definition:
        return ""

    return f"<definition>\n**{op_name}**: {definition}\n</definition>"


def get_operator_definitions_by_keys(op_names: tuple[str, ...]) -> str:
    rendered: list[str] = []
    for op_name in op_names:
        definition = get_operator_definition_by_key(op_name)
        if definition and definition not in rendered:
            rendered.append(definition)
    return "\n\n".join(rendered)


def _format_definition_section_by_keys(definition_keys: tuple[str, ...]) -> str:
    definition = get_operator_definitions_by_keys(definition_keys)
    return (
        definition
        if definition
        else "No operator definition is needed for this packet."
    )


def _render_prompt(template: str, **replacements: str) -> str:
    rendered = template
    for key, value in replacements.items():
        rendered = rendered.replace(f"{{{key}}}", value)
    return rendered


def build_observations_prompt(
    observation_input: dict[str, object],
    observation_packet: str,
) -> str:
    from .renderer import project_observation_input_for_prompt

    return _render_prompt(
        OBSERVATIONS_PROMPT_TEMPLATE,
        observation_input_json=json.dumps(
            project_observation_input_for_prompt(observation_input), indent=2
        ),
        observation_packet=observation_packet,
    )


def build_candidates_prompt(
    candidate_input: dict[str, object],
    candidate_packet: str,
) -> str:
    from .renderer import project_candidate_input_for_prompt

    return _render_prompt(
        CANDIDATES_PROMPT_TEMPLATE,
        candidate_input_json=json.dumps(
            project_candidate_input_for_prompt(candidate_input), indent=2
        ),
        candidate_packet=candidate_packet,
    )


def build_deduction_prompt(
    deduction_input: dict[str, object],
    deduction_packet: str,
) -> str:
    return _render_prompt(
        DEDUCTION_PROMPT_TEMPLATE,
        deduction_input_json=json.dumps(deduction_input, indent=2),
        deduction_packet=deduction_packet,
    )


def build_grounded_rewrite_prompt(problem_summary_json: str) -> str:
    return _render_prompt(
        GROUNDED_REWRITE_PROMPT_TEMPLATE,
        grounded_problem_summary_json=problem_summary_json,
    )


def build_prompt(observation_input: dict[str, object], observation_packet: str) -> str:
    return build_observations_prompt(observation_input, observation_packet)
