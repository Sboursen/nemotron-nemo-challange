"""Semantic step-state records shared across rendering layers."""

from __future__ import annotations

import re
from dataclasses import dataclass

from .candidates import VisibleCandidate

_SECTION_PATTERN = re.compile(
    r"^#### (?P<name>Observations|Candidates|Deduction|Chosen Candidate)\n(?P<body>.*?)(?=^#### |\Z)",
    re.MULTILINE | re.DOTALL,
)


def _step_suffix(step_number: int) -> str:
    if step_number < 1:
        raise ValueError("step_number must be positive")

    chars: list[str] = []
    index = step_number
    while index > 0:
        index -= 1
        chars.append(chr(ord("A") + (index % 26)))
        index //= 26
    return "".join(reversed(chars))


def _split_top_level_args(text: str) -> tuple[str, ...]:
    if not text:
        return ()

    args: list[str] = []
    current: list[str] = []
    depth = 0
    for char in text:
        if char == "," and depth == 0:
            arg = "".join(current).strip()
            if arg:
                args.append(arg)
            current = []
            continue
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        current.append(char)

    tail = "".join(current).strip()
    if tail:
        args.append(tail)
    return tuple(args)


def _extract_source_expressions(expression: str) -> tuple[str, ...]:
    open_paren = expression.find("(")
    close_paren = expression.rfind(")")
    if open_paren < 0 or close_paren <= open_paren:
        return ()
    return _split_top_level_args(expression[open_paren + 1 : close_paren])


def _normalize_reference_name(source_expression: str) -> str:
    if source_expression == "IN":
        return source_expression
    if source_expression.startswith("Step "):
        return source_expression.replace(" ", "_")
    return source_expression


def _build_definition_identity(
    operator: str,
    amount: int | None,
) -> tuple[str, str, int | None, bool, tuple[str, ...]]:
    is_negated = operator.startswith("NOT_")
    base_operator = operator.removeprefix("NOT_")
    operator_key = f"{operator}_{amount}" if amount is not None else operator
    definition_key = operator_key
    definition_keys = (definition_key,)
    return base_operator, definition_key, amount, is_negated, definition_keys


@dataclass(frozen=True)
class StepIdentity:
    step_number: int
    token: str
    display_label: str
    diff_key: str


@dataclass(frozen=True)
class CandidateRecord:
    label: str
    expression: str
    values: tuple[str, ...]
    operator: str
    base_operator: str
    amount: int | None
    is_negated: bool
    definition_key: str
    definition_keys: tuple[str, ...]
    source_labels: tuple[str, ...]
    source_expressions: tuple[str, ...]
    is_on_formula: bool
    consumed_node_ids: tuple[int, ...]
    source_node_ids: tuple[int, ...]
    evidence_bundle: object | None = None


@dataclass(frozen=True)
class ObservationRecord:
    step: StepIdentity
    target_expression: str
    evidence_bundle: object


@dataclass(frozen=True)
class CandidateEvaluationRecord:
    label: str
    expression: str
    fit: str
    observation_refs: tuple[str, ...]
    candidate_refs: tuple[str, ...]
    matched_examples: tuple[dict[str, object], ...]
    excluded_examples: tuple[dict[str, object], ...]
    limitations: str


@dataclass(frozen=True)
class DeductionRecord:
    deduction: str
    chosen_expression: str


@dataclass(frozen=True)
class CompactionRecord:
    observations: str
    candidates: str
    deduction: str
    chosen_expression: str
    raw_markdown: str


def build_step_identity(step_number: int) -> StepIdentity:
    suffix = _step_suffix(step_number)
    token = f"Step_{suffix}"
    return StepIdentity(
        step_number=step_number,
        token=token,
        display_label=f"Step {suffix}",
        diff_key=f"Diff_{token}_OUT",
    )


def build_candidate_record(
    candidate: VisibleCandidate,
    *,
    evidence_bundle: object | None = None,
) -> CandidateRecord:
    source_expressions = _extract_source_expressions(candidate.expression)
    base_operator, definition_key, amount, is_negated, definition_keys = (
        _build_definition_identity(candidate.operator, candidate.amount)
    )
    return CandidateRecord(
        label=candidate.label,
        expression=candidate.expression,
        values=tuple(candidate.values),
        operator=candidate.operator,
        base_operator=base_operator,
        amount=amount,
        is_negated=is_negated,
        definition_key=definition_key,
        definition_keys=definition_keys,
        source_labels=tuple(
            _normalize_reference_name(source_expression)
            for source_expression in source_expressions
        ),
        source_expressions=tuple(
            _normalize_reference_name(source_expression)
            for source_expression in source_expressions
        ),
        is_on_formula=candidate.is_on_formula,
        consumed_node_ids=candidate.consumed_node_ids,
        source_node_ids=candidate.source_node_ids,
        evidence_bundle=evidence_bundle,
    )


def parse_compaction_record(
    markdown: str,
    *,
    expected_chosen_expression: str | None = None,
    candidate_expressions: set[str] | None = None,
) -> CompactionRecord:
    sections = {
        match.group("name"): match.group("body").strip()
        for match in _SECTION_PATTERN.finditer(markdown.strip())
    }
    candidates = sections.get("Candidates")
    observations = sections.get("Observations")
    deduction = sections.get("Deduction")
    chosen_block = sections.get("Chosen Candidate")
    if not observations or not candidates or not deduction or not chosen_block:
        raise ValueError(
            "Compacted response must contain observations, candidates, deduction, and chosen sections"
        )

    chosen_expression = chosen_block.strip()
    if chosen_expression.startswith("`") and chosen_expression.endswith("`"):
        chosen_expression = chosen_expression[1:-1].strip()
    if not chosen_expression:
        raise ValueError("Compacted response chosen candidate must be non-empty")
    if (
        expected_chosen_expression is not None
        and chosen_expression != expected_chosen_expression
    ):
        raise ValueError(
            "Compacted response chosen candidate must match the preferred expression"
        )
    if (
        candidate_expressions is not None
        and chosen_expression not in candidate_expressions
    ):
        raise ValueError(
            "Compacted response chosen candidate must match one of the shown candidate expressions"
        )

    return CompactionRecord(
        observations=observations,
        candidates=candidates,
        deduction=deduction,
        chosen_expression=chosen_expression,
        raw_markdown=markdown,
    )
