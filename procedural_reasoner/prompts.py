from __future__ import annotations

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
COMPACTING_PROMPT_TEMPLATE = _load_prompt_text("compacting_prompt.md")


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


def _observation_definition_note() -> str:
    return "No operator definition is available in this phase because the next operator has not been selected yet."


def _candidate_definition_note() -> str:
    return "No global operator definition is provided here. Use any per-candidate definition blocks inside the candidate packet instead."


def _render_prompt(template: str, **replacements: str) -> str:
    rendered = template
    for key, value in replacements.items():
        rendered = rendered.replace(f"{{{key}}}", value)
    return rendered


def build_observations_prompt(
    truth_table: str, target_step_label: str, target_expr: str
) -> str:
    return _render_prompt(
        OBSERVATIONS_PROMPT_TEMPLATE,
        truth_table=truth_table,
        target_step_label=target_step_label,
        target_expr=target_expr,
        definition_section=_observation_definition_note(),
    )


def build_candidates_prompt(
    observations_json: str,
    candidate_packet: str,
    target_step_label: str,
    target_expr: str,
) -> str:
    return _render_prompt(
        CANDIDATES_PROMPT_TEMPLATE,
        observations_json=observations_json,
        candidate_packet=candidate_packet,
        target_step_label=target_step_label,
        target_expr=target_expr,
        definition_section=_candidate_definition_note(),
    )


def build_deduction_prompt(
    observations_json: str,
    candidates_json: str,
    candidate_packet: str,
    preferred_candidate_label: str,
    preferred_candidate_expression: str,
    preferred_candidate_definition_keys: tuple[str, ...],
) -> str:
    return _render_prompt(
        DEDUCTION_PROMPT_TEMPLATE,
        observations_json=observations_json,
        candidates_json=candidates_json,
        candidate_packet=candidate_packet,
        preferred_candidate_label=preferred_candidate_label,
        preferred_candidate_expression=preferred_candidate_expression,
        definition_section=_format_definition_section_by_keys(
            preferred_candidate_definition_keys
        ),
    )


def build_compacting_prompt(
    observation_response: str,
    candidate_response: str,
    deduction_response: str,
) -> str:
    return _render_prompt(
        COMPACTING_PROMPT_TEMPLATE,
        observation_response=observation_response,
        candidate_response=candidate_response,
        deduction_response=deduction_response,
    )


def build_prompt(truth_table: str, target_step_label: str, target_expr: str) -> str:
    return build_observations_prompt(truth_table, target_step_label, target_expr)
