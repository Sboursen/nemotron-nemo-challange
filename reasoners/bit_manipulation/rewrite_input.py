"""Public rewrite-input packaging and deterministic fallback rendering."""

from __future__ import annotations

import re
from dataclasses import dataclass, fields, is_dataclass
from typing import Any, Mapping

from reasoners.bit_manipulation.disclosure import validate_public_disclosure
from reasoners.bit_manipulation.dto import BitProofDTO, BitProofRow
from reasoners.bit_manipulation.errors import BitReasonerFailure, BitReasonerHardFail


@dataclass(frozen=True)
class RewriteColumnPlanNode:
    dto_kind: str
    column_id: str
    step_id: str
    expression: str
    source_refs: tuple[str, ...]
    is_root: bool


@dataclass(frozen=True)
class RewriteRowValue:
    dto_kind: str
    row_id: str
    row_role: str
    input_value: str
    computed_value: str
    output_value: str | None


@dataclass(frozen=True)
class RewritePatternBundleSummary:
    dto_kind: str
    bundle_id: str
    evidence_ids: tuple[str, ...]
    operator_supported: str
    expression: str
    required_families: tuple[str, ...]
    present_families: tuple[str, ...]
    missing_families: tuple[str, ...]
    support_level: str
    coverage_summary: Mapping[str, int]
    selected_slice_count: int
    omitted_slice_count: int
    omitted_reason: str | None


@dataclass(frozen=True)
class RewriteColumnValidationSummary:
    dto_kind: str
    candidate_id: str
    column_id: str
    computation_valid: bool
    all_support_rows_computed: bool
    query_row_computed: bool
    local_evidence_ids: tuple[str, ...]
    comparison_ids: tuple[str, ...]
    composition_evidence_refs: tuple[str, ...]
    root_comparison_id: str | None
    root_all_support_rows_match: bool | None
    mismatched_support_rows: tuple[str, ...]
    support_level_counts: Mapping[str, int]


@dataclass(frozen=True)
class RewriteOperationIntroduction:
    dto_kind: str
    introduction_id: str
    step_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    linked_observation_ids: tuple[str, ...]
    signature_match: str | None
    introduction_role: str


@dataclass(frozen=True)
class RewriteOmissionSummary:
    dto_kind: str
    omitted_row_detail_count: int
    omitted_bit_detail_count: int
    omitted_pattern_slice_count: int
    omitted_validation_detail_count: int
    omitted_composition_detail_count: int
    omitted_reasons: tuple[str, ...]


@dataclass(frozen=True)
class RewriteMaterializationSummary:
    dto_kind: str
    candidate_id: str
    column_id: str
    expression: str
    operator: str
    source_refs: tuple[str, ...]
    visible_pattern_observations: tuple[Any, ...]
    phase_13_record_order: tuple[str, ...]
    operation_pattern_validation_target: Any | None
    computed_support_values: tuple[RewriteRowValue, ...]
    computed_query_value: str
    operation_pattern_validation: Any | None
    root_output_validation_target: Any | None
    root_output_validation: Any | None
    visible_trace_delta: Any
    pattern_bundles: tuple[RewritePatternBundleSummary, ...]
    operation_introduction: RewriteOperationIntroduction | None
    validation: RewriteColumnValidationSummary
    omitted_detail: RewriteOmissionSummary


@dataclass(frozen=True)
class RewriteFrontierSummary:
    dto_kind: str
    step_id: str
    candidate_ids: tuple[str, ...]
    visible_sources_before: tuple[str, ...]
    composition_evidence_ids: tuple[str, ...]
    omitted_composition_evidence_count: int
    omitted_reason: str | None


@dataclass(frozen=True)
class RewriteStep:
    dto_kind: str
    step_id: str
    visible_columns_before: tuple[str, ...]
    frontier_summary: RewriteFrontierSummary | None
    materializations: tuple[RewriteMaterializationSummary, ...]
    visible_columns_after: tuple[str, ...]


@dataclass(frozen=True)
class RewriteFinalAnswerPath:
    dto_kind: str
    source: str
    step_id: str
    root_column_id: str
    root_expression: str
    computed_query_value: str
    final_answer: str
    boxed_final_answer: str


@dataclass(frozen=True)
class RewriteTargetFormulaReplayStep:
    dto_kind: str
    step_id: str
    column_id: str
    expression: str
    source_refs: tuple[str, ...]
    source_values: Mapping[str, str]
    computed_value: str


@dataclass(frozen=True)
class RewriteTargetFormulaReplay:
    dto_kind: str
    row_id: str
    input_value: str
    steps: tuple[RewriteTargetFormulaReplayStep, ...]
    final_column_id: str
    final_answer: str


@dataclass(frozen=True)
class RewriteValidationSummary:
    dto_kind: str
    root_column_id: str
    root_expression: str
    all_support_rows_match: bool
    final_answer: str
    boxed_final_answer: str
    disclosure_validated: bool
    deterministic_order_validated: bool
    pruning_preserved_required_fields: bool
    support_level_counts: Mapping[str, int]
    omitted_detail_counts: Mapping[str, int]
    validation_warnings: tuple[str, ...]


@dataclass(frozen=True)
class RewriteValidationContract:
    dto_kind: str
    required_step_ids: tuple[str, ...]
    required_column_ids: tuple[str, ...]
    required_materialization_ids: tuple[str, ...]
    required_evidence_ids: tuple[str, ...]
    required_root_column_id: str
    required_final_answer: str
    required_boxed_final_answer: str
    require_exactly_one_boxed_answer: bool
    require_ordered_steps: bool
    require_no_private_fields: bool
    forbidden_terms: tuple[str, ...]


@dataclass(frozen=True)
class BitRewriteInput:
    dto_kind: str
    support_rows: tuple[BitProofRow, ...]
    query_row: BitProofRow
    target_input: str
    column_plan: tuple[RewriteColumnPlanNode, ...]
    steps: tuple[RewriteStep, ...]
    root_column_id: str
    target_formula_replay: RewriteTargetFormulaReplay
    final_answer_path: RewriteFinalAnswerPath
    final_answer: str
    boxed_final_answer: str
    validation_summary: RewriteValidationSummary
    rewrite_contract: RewriteValidationContract


BOXED_RE = re.compile(r"\\boxed\{([^{}]+)\}")
STRICT_ANSWER_LINE_RE = re.compile(r"(?im)^\s*Answer\s*:")
BINARY_ANSWER_NEAR_LABEL_RE = re.compile(
    r"(?is)\b(?:answer|final|result|output|prediction)\b[^\n]{0,80}\b[01]{8}\b|"
    r"\b[01]{8}\b[^\n]{0,80}\b(?:answer|final|result|output|prediction)\b"
)
PUBLIC_ID_RE = re.compile(
    r"\b(?:candidate_\d+|(?:Row|Step|Col|PE|PB|VE|CE|CMP|P|C|H|S|CP|CR|D|G)_?\d+)\b"
)
PLACEHOLDER_CANDIDATE_ID_RE = re.compile(r"\bcandidate_[A-Za-z]+\b")
LEGACY_ID_RE = re.compile(r"\b(?:P|C|H|S|CP|CR|D|G)\d+\b")
FORBIDDEN_RENDER_TERMS = (
    "problem_id",
    "chosen_formula",
    "formula_dag",
    "canonical_key",
    "node_id",
    "artifact_metadata",
    "artifact_path",
    "artifact",
    "formula_provenance",
    "validated_correct",
    "gold_answer",
    "prediction",
    "query OUT",
    "target OUT",
    "private",
    ".tmp/",
    "debug",
)


def build_bit_rewrite_input(dto: BitProofDTO) -> BitRewriteInput:
    try:
        validate_public_disclosure(dto)
        rewrite_input = _build_rewrite_input(dto)
        _validate_rewrite_input(rewrite_input)
        return rewrite_input
    except (TypeError, ValueError, AttributeError) as exc:
        raise BitReasonerHardFail(
            BitReasonerFailure(
                problem_id=getattr(dto, "problem_id", None),
                code="rewrite_input_packaging_failed",
                stage="rewrite_input",
                message="Could not package public rewrite input.",
                details={"error": str(exc)},
            )
        ) from exc


def serialize_bit_rewrite_input(rewrite_input: BitRewriteInput) -> dict[str, Any]:
    payload = _serialize(rewrite_input)
    if not isinstance(payload, dict):
        raise TypeError("BitRewriteInput serialization did not produce a dict.")
    return payload


def render_deterministic_fallback(rewrite_input: BitRewriteInput) -> str:
    lines = [
        "# Bit manipulation proof",
        "",
        "## Support rows",
        "| row | IN | OUT |",
        "| --- | --- | --- |",
    ]
    lines.extend(
        f"| {row.row_id} | {row.input_value} | {row.output_value} |"
        for row in rewrite_input.support_rows
    )
    lines.extend(
        [
            "",
            "## Target",
            f"target_input: {rewrite_input.target_input}",
            "",
            "## Column plan",
        ]
    )
    lines.extend(
        f"- {node.step_id} materializes {node.column_id} = {node.expression} from "
        f"{', '.join(node.source_refs)}"
        for node in rewrite_input.column_plan
    )
    lines.extend(["", "## Steps"])
    for step in rewrite_input.steps:
        visible = ", ".join(step.visible_columns_before) or "IN"
        lines.append(f"### {step.step_id}")
        lines.append(f"Visible before: {visible}")
        if step.frontier_summary is not None:
            evidence = (
                ", ".join(step.frontier_summary.composition_evidence_ids) or "none"
            )
            lines.append(f"Composition evidence available: {evidence}")
        io_observations = _step_visible_io_observations(step)
        if io_observations:
            lines.append("### Visible Observations From Visible Trace")
            lines.extend(
                _render_visible_io_observation(
                    observation, rewrite_input.support_rows
                )
                for observation in io_observations
            )
        if not io_observations:
            for materialization in step.materializations:
                observations = (
                    ", ".join(
                        f"{observation.observation_id}:{observation.family}"
                        for observation in materialization.visible_pattern_observations
                    )
                    or "none"
                )
                lines.append(f"  Visible pattern observations: {observations}")
                for bundle in materialization.pattern_bundles:
                    lines.append(
                        "  Pattern bundle "
                        f"{bundle.bundle_id}: families {', '.join(bundle.present_families) or 'none'}, "
                        f"support {bundle.support_level}."
                    )
                if materialization.operation_introduction is not None:
                    introduction = materialization.operation_introduction
                    lines.append(
                        "  Operation introduction "
                        f"{introduction.introduction_id}: introduce {introduction.column_id} = "
                        f"{introduction.expression} from {', '.join(introduction.source_refs)}."
                    )
                if materialization.operation_pattern_validation_target is not None:
                    target = materialization.operation_pattern_validation_target
                    lines.append(
                        "  Operation-pattern validation target: "
                        f"{target.validation_scope} via {target.operation_introduction_ref}."
                    )
        for materialization in step.materializations:
            linked_observations = _linked_visible_observations(materialization)
            lines.append(
                f"#### {_candidate_label(materialization.candidate_id)} "
                f"({materialization.candidate_id}) materializes "
                f"{materialization.column_id} = {materialization.expression}."
            )
            if linked_observations:
                lines.append(
                    f"  Linked visible observations: {'; '.join(linked_observations)}."
                )
            support_values = ", ".join(
                f"{value.row_id}->{value.computed_value}"
                for value in materialization.computed_support_values
            )
            lines.append(f"  Support computations: {support_values}")
            lines.append(
                "  Query_Row computation: "
                f"{rewrite_input.target_input}->{materialization.computed_query_value}"
            )
            if materialization.operation_pattern_validation is not None:
                result = materialization.operation_pattern_validation.result
                observation_ids = _render_linked_observation_ids(materialization)
                lines.append(
                    "  Operation-pattern validation result: "
                    f"realized={result.all_observed_bits_realized}, "
                    f"observations={', '.join(observation_ids)}."
                )
            if materialization.root_output_validation_target is not None:
                root_target = materialization.root_output_validation_target
                lines.append(
                    "  Root-output validation target: "
                    f"{root_target.root_column_id} must match "
                    f"{root_target.visible_target_ref}."
                )
            if materialization.root_output_validation is not None:
                root_result = materialization.root_output_validation
                lines.append(
                    "  Root-output validation result: "
                    f"all_support_rows_match={root_result.all_support_rows_match}."
                )
            validation = materialization.validation
            lines.append(
                "  Validation: "
                f"computed={validation.computation_valid}, "
                f"support_rows={validation.all_support_rows_computed}, "
                f"query={validation.query_row_computed}."
            )
        if io_observations:
            for materialization in step.materializations:
                for bundle in materialization.pattern_bundles:
                    lines.append(
                        "  Pattern bundle "
                        f"{bundle.bundle_id}: families {', '.join(bundle.present_families) or 'none'}, "
                        f"support {bundle.support_level}."
                    )
    composition_ids = tuple(
        evidence_id
        for step in rewrite_input.steps
        if step.frontier_summary is not None
        for evidence_id in step.frontier_summary.composition_evidence_ids
    )
    if composition_ids:
        lines.extend(["", "## Composition observations"])
        lines.append(f"Composition evidence ids: {', '.join(composition_ids)}")
    mismatch_text = ", ".join(
        rewrite_input.validation_summary.all_support_rows_match
        and ()
        or rewrite_input.validation_summary.validation_warnings
    )
    if not mismatch_text:
        mismatch_text = "none"
    lines.extend(
        [
            "",
            "## Root validation",
            f"Root {rewrite_input.root_column_id} = "
            f"{rewrite_input.validation_summary.root_expression}",
            "All support rows match: "
            f"{rewrite_input.validation_summary.all_support_rows_match}",
            f"Mismatches: {mismatch_text}",
            "",
            "## Target evaluation",
            f"Applying {rewrite_input.root_column_id} to target_input "
            f"{rewrite_input.target_input} gives {rewrite_input.final_answer}.",
            "",
            "## Final answer",
            rewrite_input.boxed_final_answer,
        ]
    )
    return "\n".join(lines)


def _candidate_label(candidate_id: str) -> str:
    match = re.fullmatch(r"candidate_(\d+)", candidate_id)
    if match is None:
        return candidate_id
    return f"Candidate {match.group(1)}"


def _step_visible_io_observations(
    step: RewriteStep,
) -> tuple[tuple[str, str, str, str], ...]:
    return tuple(
        observation
        for materialization in step.materializations
        for observation in _visible_io_observations(materialization)
    )


def _render_visible_io_observation(
    observation: tuple[str, str, str, str], support_rows: tuple[BitProofRow, ...]
) -> str:
    column_id, expression, observation_id, family = observation
    match = re.fullmatch(r"(?P<invert>NOT_)?(?P<direction>SHR|SHL)_(?P<shift>\d+)\(IN\)", expression)
    if match is None:
        return f"- {observation_id} | {family} | {column_id} = {expression}"
    shift = int(match.group("shift"))
    input_bit = shift + 1 if match.group("direction") == "SHR" else 1
    output_bit = 1 if match.group("direction") == "SHR" else shift + 1
    expected_label = f"IN[b{input_bit}]"
    if match.group("invert"):
        expected_label = f"NOT {expected_label}"
    rows: list[str] = [
        f"{observation_id} | {family} | {column_id} = {expression}",
        f"Check: OUT[b{output_bit}] = {expected_label}",
        "| row | OUT bit | expected from IN | status |",
        "| --- | --- | --- | --- |",
    ]
    matches = 0
    total = 0
    for row in support_rows:
        if row.output_value is None:
            continue
        output_value = _bit_at(row.output_value, output_bit)
        input_value = _bit_at(row.input_value, input_bit)
        if output_value is None or input_value is None:
            continue
        expected = _invert_bit(input_value) if match.group("invert") else input_value
        matched = output_value == expected
        matches += int(matched)
        total += 1
        status = "match/true" if matched else "mismatch/false"
        rows.append(f"| {row.row_id} | {output_value} | {expected} | {status} |")
    if total == 0:
        return f"- {observation_id} | {family} | {column_id} = {expression}"
    support = "complete" if total and matches == total else "partial"
    rows.insert(2, f"Support status: {support} ({matches}/{total})")
    return "\n".join(rows)


def _bit_at(value: str, bit_label: int) -> str | None:
    index = len(value) - 1 - bit_label
    if index < 0 or index >= len(value):
        return None
    return value[index]


def _invert_bit(value: str) -> str:
    return "0" if value == "1" else "1"


def _linked_visible_observations(
    materialization: RewriteMaterializationSummary,
) -> tuple[str, ...]:
    io_observations = _visible_io_observations(materialization)
    if io_observations:
        return tuple(
            f"{observation_id} | {family}"
            for _, _, observation_id, family in io_observations
        )
    if materialization.operation_introduction is None:
        return ()
    family_by_id = {
        observation.observation_id: observation.family
        for observation in materialization.visible_pattern_observations
    }
    return tuple(
        f"{observation_id} | {family_by_id.get(observation_id, 'visible_pattern')}"
        for observation_id in materialization.operation_introduction.linked_observation_ids
    )


def _render_linked_observation_ids(
    materialization: RewriteMaterializationSummary,
) -> tuple[str, ...]:
    io_observation_ids = tuple(
        observation_id
        for _, _, observation_id, _ in _visible_io_observations(materialization)
    )
    if io_observation_ids:
        return io_observation_ids
    if materialization.operation_pattern_validation is None:
        return ()
    return materialization.operation_pattern_validation.result.linked_observation_ids


def _visible_io_observations(
    materialization: RewriteMaterializationSummary,
) -> tuple[tuple[str, str, str, str], ...]:
    if materialization.source_refs != ("IN",):
        return ()
    match = re.fullmatch(
        r"(?:NOT_)?(?:SHR|SHL|ROTR|ROTL)_(\d+)\(IN\)", materialization.expression
    )
    if match is None:
        return ()
    shift = match.group(1)
    families = {
        observation.family
        for observation in materialization.visible_pattern_observations
    }
    if "shifted_slice_equality" in families:
        family = "shifted_bit_equality"
    elif "inverted_shifted_slice_equality" in families:
        family = "inverted_shifted_bit_equality"
    else:
        return ()
    return (
        (
            materialization.column_id,
            materialization.expression,
            f"IO_VPO_{shift}",
            family,
        ),
    )


def validate_rendered_rewrite(
    rendered: str, rewrite_input: BitRewriteInput
) -> tuple[str, ...]:
    errors: list[str] = []
    stripped = rendered.strip()
    if not stripped:
        errors.append("rendered output must be non-empty")
        return tuple(errors)
    if stripped.startswith("{") or stripped.startswith("["):
        errors.append("rendered output must not be JSON-shaped")
    boxed = BOXED_RE.findall(rendered)
    if not boxed:
        errors.append("rendered output must include a boxed answer")
    elif len(boxed) != 1:
        errors.append("rendered output must contain exactly one boxed answer")
    elif f"\\boxed{{{boxed[0]}}}" != rewrite_input.boxed_final_answer:
        errors.append("boxed answer must match locked final answer")
    else:
        boxed_end = rendered.rfind(rewrite_input.boxed_final_answer) + len(
            rewrite_input.boxed_final_answer
        )
        if _contains_answer_like_text(rendered[boxed_end:], rewrite_input.final_answer):
            errors.append("boxed answer must be the last answer-like expression")
    if STRICT_ANSWER_LINE_RE.search(rendered):
        errors.append("rendered output must not include a strict Answer line")
    lowered = rendered.lower()
    forbidden = [
        term
        for term in rewrite_input.rewrite_contract.forbidden_terms
        if _contains_forbidden_render_term(lowered, term.lower())
    ]
    if forbidden:
        errors.append(f"rendered output contains forbidden terms: {forbidden}")
    known_ids = _known_public_ids(rewrite_input)
    for public_id in (
        *PUBLIC_ID_RE.findall(rendered),
        *PLACEHOLDER_CANDIDATE_ID_RE.findall(rendered),
    ):
        if public_id not in known_ids or LEGACY_ID_RE.fullmatch(public_id):
            errors.append(f"rendered output contains unknown public alias: {public_id}")
            break
    if rewrite_input.rewrite_contract.require_ordered_steps:
        _validate_ordered_coverage(rendered, rewrite_input, errors)
    return tuple(errors)


def render_validated_fallback(rewrite_input: BitRewriteInput) -> str:
    rendered = render_deterministic_fallback(rewrite_input)
    errors = validate_rendered_rewrite(rendered, rewrite_input)
    if errors:
        raise BitReasonerHardFail(
            BitReasonerFailure(
                problem_id=None,
                code="rewrite_input_packaging_failed",
                stage="rewrite_input",
                message="Deterministic fallback render failed validation.",
                details={"errors": errors},
            )
        )
    return rendered


def _build_rewrite_input(dto: BitProofDTO) -> BitRewriteInput:
    boxed_final_answer = dto.final_answer_path.boxed_final_answer
    steps = tuple(_rewrite_step(step) for step in dto.steps)
    required_evidence_ids = tuple(dict.fromkeys(_evidence_ids(steps)))
    final_answer_path = RewriteFinalAnswerPath(
        dto_kind="public",
        source=dto.final_answer_path.source,
        step_id=dto.final_answer_path.step_id,
        root_column_id=dto.final_answer_path.root_column_id,
        root_expression=dto.final_answer_path.root_expression,
        computed_query_value=dto.final_answer_path.computed_query_value,
        final_answer=dto.final_answer_path.final_answer,
        boxed_final_answer=boxed_final_answer,
    )
    return BitRewriteInput(
        dto_kind="public",
        support_rows=dto.support_rows,
        query_row=dto.query_row,
        target_input=dto.query_row.input_value,
        column_plan=tuple(
            RewriteColumnPlanNode(
                dto_kind="public",
                column_id=node.column_id,
                step_id=node.step_id,
                expression=node.expression,
                source_refs=node.source_refs,
                is_root=node.is_root,
            )
            for node in dto.column_plan
        ),
        steps=steps,
        root_column_id=dto.root_column_id,
        target_formula_replay=_rewrite_target_formula_replay(dto.target_formula_replay),
        final_answer_path=final_answer_path,
        final_answer=dto.final_answer,
        boxed_final_answer=boxed_final_answer,
        validation_summary=RewriteValidationSummary(
            dto_kind="public",
            root_column_id=dto.validation_summary.root_column_id,
            root_expression=dto.final_answer_path.root_expression,
            all_support_rows_match=dto.validation_summary.all_support_rows_match,
            final_answer=dto.final_answer,
            boxed_final_answer=boxed_final_answer,
            disclosure_validated=True,
            deterministic_order_validated=True,
            pruning_preserved_required_fields=True,
            support_level_counts=dto.validation_summary.support_level_counts,
            omitted_detail_counts=dto.validation_summary.omitted_public_evidence_counts,
            validation_warnings=dto.validation_summary.validation_warnings,
        ),
        rewrite_contract=RewriteValidationContract(
            dto_kind="public",
            required_step_ids=tuple(step.step_id for step in dto.steps),
            required_column_ids=tuple(node.column_id for node in dto.column_plan),
            required_materialization_ids=tuple(
                materialization.candidate_id
                for step in dto.steps
                for materialization in step.materializations
            ),
            required_evidence_ids=required_evidence_ids,
            required_root_column_id=dto.root_column_id,
            required_final_answer=dto.final_answer,
            required_boxed_final_answer=boxed_final_answer,
            require_exactly_one_boxed_answer=True,
            require_ordered_steps=True,
            require_no_private_fields=True,
            forbidden_terms=FORBIDDEN_RENDER_TERMS,
        ),
    )


def _rewrite_target_formula_replay(replay: Any) -> RewriteTargetFormulaReplay:
    return RewriteTargetFormulaReplay(
        dto_kind="public",
        row_id=replay.row_id,
        input_value=replay.input_value,
        steps=tuple(
            RewriteTargetFormulaReplayStep(
                dto_kind="public",
                step_id=step.step_id,
                column_id=step.column_id,
                expression=step.expression,
                source_refs=step.source_refs,
                source_values=step.source_values,
                computed_value=step.computed_value,
            )
            for step in replay.steps
        ),
        final_column_id=replay.final_column_id,
        final_answer=replay.final_answer,
    )


def _rewrite_step(step: Any) -> RewriteStep:
    frontier = None
    if step.candidate_frontier_validation is not None:
        frontier = RewriteFrontierSummary(
            dto_kind="public",
            step_id=step.candidate_frontier_validation.step_id,
            candidate_ids=step.candidate_frontier_validation.candidate_ids,
            visible_sources_before=step.candidate_frontier_validation.visible_columns_before,
            composition_evidence_ids=tuple(
                evidence.evidence_id
                for evidence in step.candidate_frontier_validation.composition_evidence
            ),
            omitted_composition_evidence_count=(
                step.candidate_frontier_validation.omitted_composition_evidence_count
            ),
            omitted_reason=step.candidate_frontier_validation.omitted_reason,
        )
    return RewriteStep(
        dto_kind="public",
        step_id=step.step_id,
        visible_columns_before=step.visible_columns_before,
        frontier_summary=frontier,
        materializations=tuple(
            _rewrite_materialization(materialization)
            for materialization in step.materializations
        ),
        visible_columns_after=step.visible_columns_after,
    )


def _rewrite_materialization(materialization: Any) -> RewriteMaterializationSummary:
    support_values = tuple(
        RewriteRowValue(
            dto_kind="public",
            row_id=row.row_id,
            row_role="support",
            input_value=row.source_values.get("IN", ""),
            computed_value=row.computed_value,
            output_value=_comparison_output(materialization, row.row_id),
        )
        for row in materialization.computed_column.row_values
        if not row.is_query_row
    )
    query_value = next(
        row.computed_value
        for row in materialization.computed_column.row_values
        if row.is_query_row
    )
    return RewriteMaterializationSummary(
        dto_kind="public",
        candidate_id=materialization.candidate_id,
        column_id=materialization.column_id,
        expression=materialization.expression,
        operator=materialization.operator,
        source_refs=materialization.source_refs,
        visible_pattern_observations=(
            materialization.hypothesis.visible_pattern_observations
        ),
        phase_13_record_order=_phase_13_record_order(materialization),
        operation_pattern_validation_target=(
            materialization.validation.operation_pattern_validation.target
            if materialization.validation.operation_pattern_validation is not None
            else None
        ),
        computed_support_values=support_values,
        computed_query_value=query_value,
        operation_pattern_validation=(
            materialization.validation.operation_pattern_validation
        ),
        root_output_validation_target=(
            materialization.validation.root_output_validation_target
        ),
        root_output_validation=materialization.validation.root_output_validation,
        visible_trace_delta=materialization.visible_trace_delta,
        pattern_bundles=tuple(
            _rewrite_pattern_bundle(bundle)
            for bundle in materialization.hypothesis.pattern_bundles
        ),
        operation_introduction=_rewrite_operation_introduction(
            materialization.operation_introduction
        ),
        validation=_rewrite_validation(materialization.validation),
        omitted_detail=RewriteOmissionSummary(
            dto_kind="public",
            omitted_row_detail_count=sum(
                len(row.bit_calculations)
                for row in materialization.computed_column.row_values
            ),
            omitted_bit_detail_count=sum(
                len(row.bit_calculations)
                for row in materialization.computed_column.row_values
            ),
            omitted_pattern_slice_count=sum(
                bundle.coverage.omitted_slice_count
                for bundle in materialization.hypothesis.pattern_bundles
            ),
            omitted_validation_detail_count=sum(
                len(comparison.row_comparisons)
                for comparison in materialization.validation.comparisons
            ),
            omitted_composition_detail_count=len(
                materialization.validation.composition_evidence_refs
            ),
            omitted_reasons=tuple(
                reason
                for reason in (
                    *(
                        bundle.coverage.omitted_reason
                        for bundle in materialization.hypothesis.pattern_bundles
                    ),
                    "full bit calculations omitted",
                )
                if reason
            ),
        ),
    )


def _phase_13_record_order(materialization: Any) -> tuple[str, ...]:
    records = ["visible_trace_before"]
    if materialization.hypothesis.visible_pattern_observations:
        records.append("visible_pattern_observations")
    if materialization.operation_introduction is not None:
        records.append("operation_introduction")
    if materialization.validation.operation_pattern_validation is not None:
        records.append("operation_pattern_validation_target")
    records.append("materialization")
    if materialization.validation.operation_pattern_validation is not None:
        records.append("operation_pattern_validation")
    if materialization.validation.root_output_validation_target is not None:
        records.append("root_output_validation_target")
    if materialization.validation.root_output_validation is not None:
        records.append("root_output_validation")
    records.append("visible_trace_delta")
    return tuple(records)


def _rewrite_operation_introduction(
    introduction: Any,
) -> RewriteOperationIntroduction | None:
    if introduction is None:
        return None
    return RewriteOperationIntroduction(
        dto_kind="public",
        introduction_id=introduction.introduction_id,
        step_id=introduction.step_id,
        column_id=introduction.column_id,
        expression=introduction.expression,
        operator=introduction.operator,
        source_refs=introduction.source_refs,
        linked_observation_ids=introduction.linked_observation_ids,
        signature_match=introduction.signature_match,
        introduction_role=introduction.introduction_role,
    )


def _rewrite_pattern_bundle(bundle: Any) -> RewritePatternBundleSummary:
    return RewritePatternBundleSummary(
        dto_kind="public",
        bundle_id=bundle.bundle_id,
        evidence_ids=bundle.evidence_ids,
        operator_supported=bundle.operator_supported,
        expression=bundle.expression,
        required_families=bundle.required_families,
        present_families=bundle.present_families,
        missing_families=bundle.missing_families,
        support_level=bundle.support_level,
        coverage_summary={
            "applicable_row_count": bundle.coverage.applicable_row_count,
            "applicable_bit_count": bundle.coverage.applicable_bit_count,
            "exact_row_count": bundle.coverage.exact_row_count,
            "matched_bit_count": bundle.coverage.matched_bit_count,
            "mismatched_bit_count": bundle.coverage.mismatched_bit_count,
        },
        selected_slice_count=max(0, len(bundle.coverage.supported_slices))
        if hasattr(bundle.coverage, "supported_slices")
        else 0,
        omitted_slice_count=bundle.coverage.omitted_slice_count,
        omitted_reason=bundle.coverage.omitted_reason,
    )


def _rewrite_validation(validation: Any) -> RewriteColumnValidationSummary:
    support_level_counts: dict[str, int] = {}
    for evidence in validation.local_structural_evidence:
        _increment(support_level_counts, evidence.support_level)
    for comparison in validation.comparisons:
        for summary in comparison.slice_summary:
            _increment(support_level_counts, summary.support_level)
    return RewriteColumnValidationSummary(
        dto_kind="public",
        candidate_id=validation.candidate_id,
        column_id=validation.column_id or "",
        computation_valid=(
            validation.computation.all_support_rows_computed
            and validation.computation.query_row_computed
        ),
        all_support_rows_computed=validation.computation.all_support_rows_computed,
        query_row_computed=validation.computation.query_row_computed,
        local_evidence_ids=tuple(
            evidence.evidence_id for evidence in validation.local_structural_evidence
        ),
        comparison_ids=tuple(
            comparison.comparison_id for comparison in validation.comparisons
        ),
        composition_evidence_refs=validation.composition_evidence_refs,
        root_comparison_id=(
            validation.root_outcome.comparison_id
            if validation.root_outcome is not None
            else None
        ),
        root_all_support_rows_match=(
            validation.root_outcome.all_support_rows_match
            if validation.root_outcome is not None
            else None
        ),
        mismatched_support_rows=(
            validation.root_outcome.mismatched_rows
            if validation.root_outcome is not None
            else ()
        ),
        support_level_counts=support_level_counts,
    )


def _comparison_output(materialization: Any, row_id: str) -> str | None:
    for comparison in materialization.validation.comparisons:
        if comparison.role != "root_required":
            continue
        for row in comparison.row_comparisons:
            if row.row_id == row_id:
                return row.right_value
    return None


def _validate_rewrite_input(rewrite_input: BitRewriteInput) -> None:
    payload = serialize_bit_rewrite_input(rewrite_input)
    if "problem_id" in payload:
        raise ValueError("BitRewriteInput must omit problem_id.")
    if rewrite_input.query_row.output_value is not None:
        raise ValueError("Rewrite query row must not expose OUT.")
    if rewrite_input.boxed_final_answer != f"\\boxed{{{rewrite_input.final_answer}}}":
        raise ValueError("Rewrite input changed the locked answer.")
    if rewrite_input.final_answer != rewrite_input.target_formula_replay.final_answer:
        raise ValueError("Rewrite input final answer must come from target replay.")
    if any(
        "OUT" in step.source_values
        for step in rewrite_input.target_formula_replay.steps
    ):
        raise ValueError("Target formula replay must not use query-row OUT.")
    keys = _all_keys(payload)
    forbidden_keys = {
        "problem_id",
        "chosen_formula",
        "gold_answer",
        "prediction",
        "artifact_metadata",
        "computed_column",
        "bit_calculations",
    }
    leaked = keys & forbidden_keys
    if leaked:
        raise ValueError(f"Rewrite input contains forbidden fields: {sorted(leaked)}")


def _validate_ordered_coverage(
    rendered: str, rewrite_input: BitRewriteInput, errors: list[str]
) -> None:
    final_index = rendered.rfind(rewrite_input.boxed_final_answer)
    step_spans: dict[str, tuple[int, int]] = {}
    cursor = -1
    discovered_spans = _step_context_spans(
        rendered, rewrite_input.rewrite_contract.required_step_ids, final_index
    )
    for step_id in rewrite_input.rewrite_contract.required_step_ids:
        matching_span = next(
            (
                (start, end)
                for candidate_id, start, end in discovered_spans
                if candidate_id == step_id and start > cursor
            ),
            None,
        )
        if matching_span is None:
            errors.append(f"rendered output omitted required step {step_id}")
            return
        start, end = matching_span
        index = rendered.find(step_id, cursor + 1, end)
        if index == -1:
            errors.append(f"rendered output omitted required step {step_id}")
            return
        cursor = index
        step_spans[step_id] = (start, end)
    required_column_ids = set(rewrite_input.rewrite_contract.required_column_ids)
    required_materialization_ids = set(
        rewrite_input.rewrite_contract.required_materialization_ids
    )
    for step in rewrite_input.steps:
        step_span = step_spans.get(step.step_id)
        if step_span is None:
            continue
        for materialization in step.materializations:
            if materialization.column_id in required_column_ids and not _id_in_span(
                rendered, materialization.column_id, step_span
            ):
                errors.append(
                    "rendered output omitted required column "
                    f"{materialization.column_id} from producing step {step.step_id}"
                )
                return
            if (
                materialization.candidate_id in required_materialization_ids
                and not _id_in_span(rendered, materialization.candidate_id, step_span)
            ):
                errors.append(
                    "rendered output omitted required materialization "
                    f"{materialization.candidate_id} from producing step {step.step_id}"
                )
                return
    for evidence_id in rewrite_input.rewrite_contract.required_evidence_ids:
        index = rendered.find(evidence_id)
        if (index == -1 or index > final_index) and not _evidence_has_allowed_summary(
            rendered, rewrite_input, evidence_id, final_index
        ):
            errors.append(f"rendered output omitted required evidence {evidence_id}")
            return


def _step_context_spans(
    rendered: str, step_ids: tuple[str, ...], final_index: int
) -> tuple[tuple[str, int, int], ...]:
    end_of_render = final_index if final_index != -1 else len(rendered)
    heading_matches = [
        (match.group("step_id"), match.start())
        for match in re.finditer(r"(?m)^#{1,6}\s+(?P<step_id>Step_\d+)\b", rendered)
        if match.group("step_id") in step_ids and match.start() < end_of_render
    ]
    starts = heading_matches or [
        (step_id, rendered.find(step_id))
        for step_id in step_ids
        if 0 <= rendered.find(step_id) < end_of_render
    ]
    return tuple(
        (
            step_id,
            start,
            starts[index + 1][1] if index + 1 < len(starts) else end_of_render,
        )
        for index, (step_id, start) in enumerate(starts)
    )


def _id_in_span(rendered: str, public_id: str, span: tuple[int, int]) -> bool:
    start, end = span
    index = rendered.find(public_id, start, end)
    return index != -1


def _contains_answer_like_text(text: str, final_answer: str) -> bool:
    if not text.strip():
        return False
    if re.search(rf"(?<![01]){re.escape(final_answer)}(?![01])", text):
        return True
    return BINARY_ANSWER_NEAR_LABEL_RE.search(text) is not None


def _contains_forbidden_render_term(lowered: str, term: str) -> bool:
    if term == "artifact":
        return re.search(r"(?<![a-z0-9_])artifacts?(?![a-z0-9_])", lowered) is not None
    return term in lowered


def _evidence_has_allowed_summary(
    rendered: str,
    rewrite_input: BitRewriteInput,
    evidence_id: str,
    final_index: int,
) -> bool:
    if evidence_id.startswith(("PE_", "PB_")):
        return _pattern_evidence_has_summary(
            rendered, rewrite_input, evidence_id, final_index
        )
    if evidence_id.startswith(("VE_", "CMP_")):
        return _validation_evidence_has_summary(
            rendered, rewrite_input, evidence_id, final_index
        )
    if evidence_id.startswith("CE_"):
        return _composition_evidence_has_summary(
            rendered, rewrite_input, evidence_id, final_index
        )
    return False


def _pattern_evidence_has_summary(
    rendered: str,
    rewrite_input: BitRewriteInput,
    evidence_id: str,
    final_index: int,
) -> bool:
    for step in rewrite_input.steps:
        for materialization in step.materializations:
            for bundle in materialization.pattern_bundles:
                if (
                    evidence_id != bundle.bundle_id
                    and evidence_id not in bundle.evidence_ids
                ):
                    continue
                if _summary_before_final(
                    rendered,
                    final_index,
                    bundle.bundle_id,
                    "families",
                    "support",
                ):
                    return True
    return False


def _validation_evidence_has_summary(
    rendered: str,
    rewrite_input: BitRewriteInput,
    evidence_id: str,
    final_index: int,
) -> bool:
    for step in rewrite_input.steps:
        for materialization in step.materializations:
            validation = materialization.validation
            if (
                evidence_id not in validation.local_evidence_ids
                and evidence_id not in validation.comparison_ids
                and evidence_id != validation.root_comparison_id
            ):
                continue
            if _summary_before_final(
                rendered,
                final_index,
                materialization.candidate_id,
                "Validation:",
                "computed=",
            ):
                return True
    return False


def _composition_evidence_has_summary(
    rendered: str,
    rewrite_input: BitRewriteInput,
    evidence_id: str,
    final_index: int,
) -> bool:
    for step in rewrite_input.steps:
        if step.frontier_summary is None:
            continue
        if evidence_id not in step.frontier_summary.composition_evidence_ids:
            continue
        if _summary_before_final(
            rendered,
            final_index,
            step.step_id,
            "Composition evidence",
        ):
            return True
    return False


def _summary_before_final(
    rendered: str, final_index: int, *required_terms: str
) -> bool:
    search_area = rendered[:final_index]
    return all(term in search_area for term in required_terms)


def _known_public_ids(rewrite_input: BitRewriteInput) -> set[str]:
    return {
        "Query_Row",
        *(row.row_id for row in rewrite_input.support_rows),
        *(step.step_id for step in rewrite_input.steps),
        *(node.column_id for node in rewrite_input.column_plan),
        *(
            materialization.candidate_id
            for step in rewrite_input.steps
            for materialization in step.materializations
        ),
        *rewrite_input.rewrite_contract.required_evidence_ids,
    }


def _evidence_ids(steps: tuple[RewriteStep, ...]) -> tuple[str, ...]:
    ids: list[str] = []
    for step in steps:
        if step.frontier_summary is not None:
            ids.extend(step.frontier_summary.composition_evidence_ids)
        for materialization in step.materializations:
            for bundle in materialization.pattern_bundles:
                ids.append(bundle.bundle_id)
                ids.extend(bundle.evidence_ids)
            ids.extend(materialization.validation.local_evidence_ids)
            ids.extend(materialization.validation.comparison_ids)
            ids.extend(materialization.validation.composition_evidence_refs)
            if materialization.validation.root_comparison_id is not None:
                ids.append(materialization.validation.root_comparison_id)
    return tuple(ids)


def _all_keys(value: Any) -> set[str]:
    keys: set[str] = set()
    if isinstance(value, dict):
        keys.update(value)
        for child in value.values():
            keys.update(_all_keys(child))
    elif isinstance(value, list):
        for child in value:
            keys.update(_all_keys(child))
    return keys


def _increment(counts: dict[str, int], key: str) -> None:
    counts[key] = counts.get(key, 0) + 1


def _serialize(value: Any) -> Any:
    if is_dataclass(value):
        return {
            field.name: _serialize(getattr(value, field.name))
            for field in fields(value)
        }
    if isinstance(value, tuple | list):
        return [_serialize(item) for item in value]
    if isinstance(value, Mapping):
        return {str(key): _serialize(item) for key, item in value.items()}
    return value
