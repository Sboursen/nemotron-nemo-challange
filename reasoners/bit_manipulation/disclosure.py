"""Disclosure validation for public bit-manipulation proof payloads."""

from __future__ import annotations

import re
from dataclasses import fields, is_dataclass
from typing import Mapping

from reasoners.bit_manipulation.errors import BitReasonerFailure, BitReasonerHardFail


FORBIDDEN_PUBLIC_FIELDS = {
    "chosen_formula",
    "formula_provenance",
    "formula_dag",
    "formula_node_id",
    "node_id",
    "canonical_key",
    "gold_answer",
    "prediction",
    "correct",
    "validated_correct",
    "formula_replay_error",
    "artifact_metadata",
    "artifact_path",
    "artifact_uri",
    "artifact_file",
    "file_path",
    "filepath",
    "path",
    "parser_id",
    "parser",
    "raw_jsonl",
    "raw_jsonl_metadata",
    "jsonl_path",
    "source_metadata",
    "source_path",
    "source_line",
    "line_number",
    "line",
    "pattern_claims",
    "deduction",
    "search",
    "transformation_note",
    "search_hint",
    "claim_summary",
    "relationship_text",
    "mechanism_hint",
    "explanatory_note",
    "why_it_matches",
    "private_debug",
}
FORBIDDEN_PUBLIC_KEY_SUBSTRINGS = (
    "artifact",
    "debug",
    "leakage",
    "private",
    "raw_jsonl",
    "parser_id",
)
FORBIDDEN_PUBLIC_SCALAR_TERMS = (
    ".tmp/",
    "artifact_metadata",
    "canonical_key",
    "chosen_formula",
    "debug",
    "dto_kind='private'",
    'dto_kind="private"',
    "gold_answer",
    "private",
    "raw_jsonl",
    "validated_correct",
)

_ROW_RE = re.compile(r"^Row_[1-9][0-9]*$")
_STEP_RE = re.compile(r"^Step_[1-9][0-9]*$")
_COLUMN_RE = re.compile(r"^Col_([1-9][0-9]*)$")
_CANDIDATE_RE = re.compile(r"^candidate_[1-9][0-9]*$")
_EVIDENCE_RE = re.compile(r"^(PE|PB|VE|CE|CMP)_[1-9][0-9]*$")
_LEGACY_RE = re.compile(
    r"^(?:Step_[0-9]+_Cand_.*|CP.*|CR.*|P.*|C[0-9].*|H.*|S[0-9].*|D.*|G.*)$"
)
_PUBLIC_ALIAS_KEYS = {
    "row_id",
    "step_id",
    "column_id",
    "candidate_id",
    "bundle_id",
    "evidence_id",
    "root_column_id",
    "root_comparison_id",
    "added_column_id",
    "subject_ref",
    "pattern_target_ref",
    "result_column_id",
    "computed_column_ref",
    "evidence_ids",
    "evidence_refs",
    "comparison_id",
    "comparison_ref",
    "composition_evidence_refs",
    "validation_ref",
    "left_ref",
    "right_ref",
    "ref_id",
    "required_source_columns",
    "illegal_sources",
    "source_refs",
    "visible_columns_before",
    "visible_columns_after",
}
_PUBLIC_DTO_LIST_KEYS = {
    "support_rows",
    "column_plan",
    "steps",
    "materializations",
    "computed_rows",
    "row_values",
    "pattern_bundles",
    "local_structural_evidence",
    "comparisons",
    "composition_evidence",
    "row_results",
}
_PUBLIC_DTO_OBJECT_KEYS = {
    "query_row",
    "target_formula_replay",
    "final_answer_path",
    "validation_summary",
    "candidate_frontier_validation",
    "hypothesis",
    "computed_column",
    "validation",
    "operation_introduction",
    "visible_trace_delta",
    "source_visibility",
    "computation",
    "root_outcome",
    "root_output_validation_target",
    "root_output_validation",
}
_VISIBLE_OBSERVATION_REQUIRED_KEYS = {
    "dto_kind",
    "observation_id",
    "step_id",
    "visible_columns_before",
    "family",
    "visible_sources",
    "visible_target",
    "role_binding",
    "public_evidence_slices",
    "public_evidence_bits",
}
_VISIBLE_OBSERVATION_FORBIDDEN_FIELDS = {
    "operation",
    "operator",
    "expression",
    "candidate_id",
    "candidate_ref",
    "candidate_refs",
    "result",
    "result_value",
}
_VISIBLE_OBSERVATION_FORBIDDEN_KEY_SUBSTRINGS = (
    "aggregate",
    "coverage",
    "mismatch",
    "ranking",
    "rejected",
    "score",
    "stat",
    "threshold",
)


def validate_public_disclosure(dto: object) -> None:
    payload = _to_plain(dto)
    if not isinstance(payload, dict):
        _fail("Root proof payload must be an object.")
    if payload.get("dto_kind") != "public":
        _fail("Root BitProofDTO must have dto_kind='public'.")

    _reject_forbidden_content(payload)
    _validate_public_dto_kinds(payload)
    _validate_rows(payload)
    _validate_ids(payload)
    _validate_unique_public_ids(payload)
    _validate_structure(payload)
    _validate_references(payload)


def validate_public_visible_pattern_observation(observation: object) -> None:
    payload = _to_plain(observation)
    if not isinstance(payload, dict):
        _fail("Visible pattern observation must be an object.")
    if payload.get("dto_kind") != "public":
        _fail("Visible pattern observation must have dto_kind='public'.")

    _reject_forbidden_content(payload)
    _reject_visible_observation_forbidden_content(payload)
    _validate_visible_observation_schema(payload)


def _to_plain(value: object) -> object:
    if is_dataclass(value):
        return {
            field.name: _to_plain(getattr(value, field.name)) for field in fields(value)
        }
    if isinstance(value, tuple | list):
        return [_to_plain(item) for item in value]
    if isinstance(value, Mapping):
        return {str(key): _to_plain(item) for key, item in value.items()}
    return value


def _reject_forbidden_content(value: object) -> None:
    if isinstance(value, dict):
        if value.get("dto_kind") == "private":
            _fail("Public proof payload contains dto_kind='private'.")
        if "dto_kind" in value and value.get("dto_kind") != "public":
            _fail("Public proof payload contains a non-public dto_kind.")
        forbidden = sorted(key for key in value if _is_forbidden_public_key(key))
        if forbidden:
            _fail(f"Public proof payload contains forbidden fields: {forbidden}")
        for key, child in value.items():
            if (
                key == "query_row"
                and isinstance(child, dict)
                and child.get("OUT") is not None
            ):
                _fail("Query row must not expose OUT.")
            _reject_forbidden_content(child)
    elif isinstance(value, list):
        for child in value:
            _reject_forbidden_content(child)
    elif isinstance(value, str):
        normalized = value.lower()
        if any(term in normalized for term in FORBIDDEN_PUBLIC_SCALAR_TERMS):
            _fail("Public proof payload contains forbidden scalar content.")


def _is_forbidden_public_key(key: str) -> bool:
    normalized = key.lower()
    return normalized in FORBIDDEN_PUBLIC_FIELDS or any(
        token in normalized for token in FORBIDDEN_PUBLIC_KEY_SUBSTRINGS
    )


def _reject_visible_observation_forbidden_content(value: object) -> None:
    if isinstance(value, dict):
        forbidden = sorted(
            key for key in value if _is_forbidden_visible_observation_key(key)
        )
        if forbidden:
            _fail(f"Visible pattern observation contains forbidden fields: {forbidden}")
        for child in value.values():
            _reject_visible_observation_forbidden_content(child)
    elif isinstance(value, list):
        for child in value:
            _reject_visible_observation_forbidden_content(child)
    elif isinstance(value, str) and _CANDIDATE_RE.fullmatch(value):
        _fail("Visible pattern observation must not expose candidate ids.")


def _is_forbidden_visible_observation_key(key: str) -> bool:
    normalized = key.lower()
    return normalized in _VISIBLE_OBSERVATION_FORBIDDEN_FIELDS or any(
        token in normalized for token in _VISIBLE_OBSERVATION_FORBIDDEN_KEY_SUBSTRINGS
    )


def _validate_visible_observation_schema(payload: dict[str, object]) -> None:
    missing = sorted(_VISIBLE_OBSERVATION_REQUIRED_KEYS - set(payload))
    if missing:
        _fail(f"Visible pattern observation missing required fields: {missing}")
    for key in (
        "observation_id",
        "step_id",
        "family",
        "visible_target",
    ):
        if not isinstance(payload.get(key), str) or not payload[key]:
            _fail(
                f"Visible pattern observation field {key} must be a non-empty string."
            )
    if not isinstance(payload.get("visible_columns_before"), list):
        _fail("visible_columns_before must be a list.")
    if not isinstance(payload.get("visible_sources"), list):
        _fail("visible_sources must be a list.")
    if not isinstance(payload.get("role_binding"), dict):
        _fail("role_binding must be a public object.")
    if payload["role_binding"].get("dto_kind") != "public":
        _fail("role_binding must have dto_kind='public'.")
    for key in ("public_evidence_slices", "public_evidence_bits"):
        value = payload.get(key)
        if not isinstance(value, list):
            _fail(f"{key} must be a list.")
        for item in value:
            if not isinstance(item, dict) or item.get("dto_kind") != "public":
                _fail(f"{key} entries must have dto_kind='public'.")
            if item.get("observation_id") != payload["observation_id"]:
                _fail(f"{key} entries must reference their observation id.")


def _validate_public_dto_kinds(payload: dict[str, object]) -> None:
    def visit(value: object, *, key: str | None, requires_dto_kind: bool) -> None:
        if isinstance(value, dict):
            if requires_dto_kind and value.get("dto_kind") != "public":
                _fail(
                    f"Public schema object {key or '<root>'} must have dto_kind='public'."
                )
            for child_key, child in value.items():
                visit(
                    child,
                    key=child_key,
                    requires_dto_kind=child_key in _PUBLIC_DTO_OBJECT_KEYS,
                )
        elif isinstance(value, list):
            item_requires_dto_kind = key in _PUBLIC_DTO_LIST_KEYS
            for child in value:
                visit(child, key=key, requires_dto_kind=item_requires_dto_kind)

    visit(payload, key="BitProofDTO", requires_dto_kind=True)


def _validate_rows(payload: dict[str, object]) -> None:
    support_rows = payload.get("support_rows")
    query_row = payload.get("query_row")
    if not isinstance(support_rows, list) or not support_rows:
        _fail("BitProofDTO must include support rows.")
    expected = [f"Row_{index}" for index in range(1, len(support_rows) + 1)]
    actual = [row.get("row_id") for row in support_rows if isinstance(row, dict)]
    if actual != expected:
        _fail("Support rows must use Row_1..Row_N ids.")
    for row in support_rows:
        if not isinstance(row, dict) or row.get("row_role") != "support":
            _fail("Support rows must be public support row objects.")
        if row.get("output_value") is None:
            _fail("Support rows must include output_value.")
    if not isinstance(query_row, dict):
        _fail("BitProofDTO must include a query row.")
    if query_row.get("row_id") != "Query_Row" or query_row.get("row_role") != "query":
        _fail("Query row must use Query_Row with row_role='query'.")
    if query_row.get("output_value") is not None:
        _fail("query row output_value must be None.")


def _validate_structure(payload: dict[str, object]) -> None:
    if payload.get("root_column_id") != payload.get("final_answer_path", {}).get(
        "root_column_id"
    ):
        _fail("Final answer path must reference the DTO root column.")
    if payload.get("final_answer") != payload.get("final_answer_path", {}).get(
        "final_answer"
    ):
        _fail("Final answer path must preserve the locked final answer.")
    if payload.get("final_answer_path", {}).get("source") != "target_formula_replay":
        _fail("Final answer path must use target formula replay.")
    root_column_id = payload.get("root_column_id")
    root_columns = [
        node
        for node in payload.get("column_plan", [])
        if isinstance(node, dict) and node.get("column_id") == root_column_id
    ]
    if not root_columns or root_columns[0].get("is_root") is not True:
        _fail("Root column must be a public planned root column.")


def _validate_ids(payload: dict[str, object]) -> None:
    for key, value in _walk(payload):
        if key not in _PUBLIC_ALIAS_KEYS:
            continue
        values = value if isinstance(value, list) else [value]
        for item in values:
            if isinstance(item, str):
                _validate_id_or_ref(item)


def _validate_unique_public_ids(payload: dict[str, object]) -> None:
    seen: dict[str, str] = {}
    for label, public_id in _public_id_definitions(payload):
        if public_id in seen:
            _fail(
                "Duplicate public evidence/comparison id: "
                f"{public_id} ({seen[public_id]} and {label})"
            )
        seen[public_id] = label


def _public_id_definitions(value: object) -> tuple[tuple[str, str], ...]:
    definitions: list[tuple[str, str]] = []
    if isinstance(value, dict):
        evidence_id = value.get("evidence_id")
        if isinstance(evidence_id, str) and _EVIDENCE_RE.fullmatch(evidence_id):
            definitions.append(("evidence_id", evidence_id))
        bundle_id = value.get("bundle_id")
        if isinstance(bundle_id, str) and _EVIDENCE_RE.fullmatch(bundle_id):
            definitions.append(("bundle_id", bundle_id))
        comparison_id = value.get("comparison_id")
        if (
            isinstance(comparison_id, str)
            and _EVIDENCE_RE.fullmatch(comparison_id)
            and _is_comparison_definition(value)
        ):
            definitions.append(("comparison_id", comparison_id))
        for child in value.values():
            definitions.extend(_public_id_definitions(child))
    elif isinstance(value, list):
        for child in value:
            definitions.extend(_public_id_definitions(child))
    return tuple(definitions)


def _is_comparison_definition(value: dict[str, object]) -> bool:
    return any(
        key in value
        for key in (
            "role",
            "left_ref",
            "right_kind",
            "row_comparisons",
            "slice_summary",
        )
    )


def _validate_id_or_ref(value: str) -> None:
    if value in {"IN", "OUT", "Query_Row"}:
        return
    if any(
        regex.fullmatch(value)
        for regex in (_ROW_RE, _STEP_RE, _COLUMN_RE, _CANDIDATE_RE, _EVIDENCE_RE)
    ):
        return
    if _LEGACY_RE.fullmatch(value):
        _fail(f"Forbidden legacy/private id family: {value}")
    _fail(f"Unknown public id family: {value}")


def _validate_references(payload: dict[str, object]) -> None:
    row_ids = {row["row_id"] for row in payload["support_rows"]}
    row_ids.add("Query_Row")
    column_ids = {node["column_id"] for node in payload.get("column_plan", [])}
    step_ids = {step["step_id"] for step in payload.get("steps", [])}
    evidence_ids, comparison_ids = _collect_public_evidence_ids(payload)
    root_column_id = payload.get("root_column_id")
    root_comparison_ids = _root_comparison_ids(payload)
    summary = payload.get("validation_summary", {})
    if isinstance(summary, dict):
        _require_ref(
            summary.get("root_comparison_id"), root_comparison_ids, "root comparison"
        )
    visible: set[str] = set()
    for step in payload.get("steps", []):
        if not isinstance(step, dict):
            _fail("Steps must be objects.")
        if step["step_id"] not in step_ids:
            _fail("Step id reference is invalid.")
        if tuple(step["visible_columns_before"]) != tuple(
            sorted(visible, key=_column_sort)
        ):
            _fail("Visible columns before a step are inconsistent.")
        wave_columns = [mat["column_id"] for mat in step.get("materializations", [])]
        step_candidate_ids = {
            mat["candidate_id"]
            for mat in step.get("materializations", [])
            if isinstance(mat, dict) and isinstance(mat.get("candidate_id"), str)
        }
        frontier_evidence_by_id = _frontier_evidence_by_id(step)
        for materialization in step.get("materializations", []):
            if materialization["column_id"] not in column_ids:
                _fail("Materialization references an unknown column.")
            candidate_id = materialization.get("candidate_id")
            for source_ref in materialization["source_refs"]:
                if source_ref != "IN" and source_ref not in visible:
                    _fail("Materialization source ref is not visible before the step.")
                if source_ref in wave_columns:
                    _fail("Materialization source ref uses same-wave candidate output.")
            computed = materialization.get("computed_column", {})
            for row_value in computed.get("row_values", []):
                if row_value.get("row_id") not in row_ids:
                    _fail("Computed row references an unknown row.")
            delta = materialization.get("visible_trace_delta", {})
            if delta.get("added_column_id") != materialization["column_id"]:
                _fail("Visible trace delta must add the materialized column.")
            hypothesis = materialization.get("hypothesis", {})
            if isinstance(hypothesis, dict):
                validation_ref = hypothesis.get("validation_ref")
                if validation_ref is not None:
                    _require_ref(validation_ref, evidence_ids, "hypothesis validation")
                _require_refs(
                    hypothesis.get("evidence_refs", []),
                    evidence_ids | comparison_ids,
                    "hypothesis evidence",
                )
            validation = materialization.get("validation", {})
            if isinstance(validation, dict):
                for comparison in validation.get("comparisons", []):
                    _validate_comparison_refs(
                        comparison,
                        candidate_id,
                        visible,
                        step_candidate_ids,
                    )
                _require_refs(
                    validation.get("composition_evidence_refs", []),
                    evidence_ids,
                    "composition evidence",
                )
                for ref in validation.get("composition_evidence_refs", []):
                    evidence = frontier_evidence_by_id.get(ref)
                    if evidence is None:
                        _fail("Composition evidence ref does not resolve in the step.")
                    if not _composition_involves_candidate(evidence, candidate_id):
                        _fail(
                            "Composition evidence ref is not scoped to the candidate."
                        )
                root_outcome = validation.get("root_outcome")
                if root_outcome is not None:
                    if not isinstance(root_outcome, dict):
                        _fail("Root outcome must be an object.")
                    _require_ref(
                        root_outcome.get("comparison_id"),
                        root_comparison_ids,
                        "root outcome comparison",
                    )
                    if root_outcome.get("root_column_id") != root_column_id:
                        _fail("Root outcome must reference the DTO root column.")
                    if materialization["column_id"] != root_column_id:
                        _fail(
                            "Root outcome must be attached to the root materialization."
                        )
        visible.update(wave_columns)
        if tuple(step["visible_columns_after"]) != tuple(
            sorted(visible, key=_column_sort)
        ):
            _fail("Visible columns after a step are inconsistent.")


def _collect_public_evidence_ids(
    payload: dict[str, object],
) -> tuple[set[str], set[str]]:
    evidence_ids: set[str] = set()
    comparison_ids: set[str] = set()
    for key, value in _walk(payload):
        if key in {"evidence_id", "bundle_id"} and isinstance(value, str):
            evidence_ids.add(value)
        elif key == "comparison_id" and isinstance(value, str):
            comparison_ids.add(value)
            evidence_ids.add(value)
    return evidence_ids, comparison_ids


def _root_comparison_ids(payload: dict[str, object]) -> set[str]:
    root_column_id = payload.get("root_column_id")
    root_ids: set[str] = set()
    for step in payload.get("steps", []):
        if not isinstance(step, dict):
            continue
        for materialization in step.get("materializations", []):
            if (
                not isinstance(materialization, dict)
                or materialization.get("column_id") != root_column_id
            ):
                continue
            validation = materialization.get("validation", {})
            if not isinstance(validation, dict):
                continue
            for comparison in validation.get("comparisons", []):
                if (
                    isinstance(comparison, dict)
                    and comparison.get("role") == "root_required"
                    and comparison.get("right_kind") == "OUT"
                    and isinstance(comparison.get("comparison_id"), str)
                ):
                    root_ids.add(comparison["comparison_id"])
    return root_ids


def _frontier_evidence_by_id(step: dict[str, object]) -> dict[str, dict[str, object]]:
    frontier = step.get("candidate_frontier_validation")
    if not isinstance(frontier, dict):
        return {}
    return {
        evidence["evidence_id"]: evidence
        for evidence in frontier.get("composition_evidence", [])
        if isinstance(evidence, dict) and isinstance(evidence.get("evidence_id"), str)
    }


def _composition_involves_candidate(
    evidence: dict[str, object], candidate_id: object
) -> bool:
    return any(
        isinstance(source, dict)
        and source.get("ref_kind") == "candidate"
        and source.get("ref_id") == candidate_id
        for source in evidence.get("source_refs", [])
    )


def _validate_comparison_refs(
    comparison: object,
    candidate_id: object,
    visible_columns_before: set[str],
    step_candidate_ids: set[str],
) -> None:
    if not isinstance(comparison, dict):
        _fail("Comparison must be an object.")
    if comparison.get("left_ref") != candidate_id:
        _fail(
            f"Unresolved or illegal comparison left_ref: {comparison.get('left_ref')}"
        )
    right_kind = comparison.get("right_kind")
    right_ref = comparison.get("right_ref")
    if right_kind == "OUT":
        if right_ref is not None:
            _fail(f"Unresolved or illegal comparison right_ref: {right_ref}")
    elif right_kind == "visible_column":
        _require_ref(right_ref, visible_columns_before, "comparison right")
    elif right_kind == "candidate_frontier":
        valid_frontier_refs = step_candidate_ids - {candidate_id}
        _require_ref(right_ref, valid_frontier_refs, "comparison right")
    else:
        _fail(f"Unknown comparison right_kind: {right_kind}")


def _require_refs(value: object, valid_refs: set[str], label: str) -> None:
    refs = value if isinstance(value, list) else [value]
    for ref in refs:
        if ref is not None:
            _require_ref(ref, valid_refs, label)


def _require_ref(value: object, valid_refs: set[str], label: str) -> None:
    if not isinstance(value, str) or value not in valid_refs:
        _fail(f"Unresolved public {label} ref: {value}")


def _walk(value: object) -> tuple[tuple[str, object], ...]:
    pairs: list[tuple[str, object]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            pairs.append((key, child))
            pairs.extend(_walk(child))
    elif isinstance(value, list):
        for child in value:
            pairs.extend(_walk(child))
    return tuple(pairs)


def _column_sort(column_id: str) -> int:
    match = _COLUMN_RE.fullmatch(column_id)
    return int(match.group(1)) if match else 0


def _fail(message: str) -> None:
    raise ValueError(message)


def hard_fail_disclosure(message: str) -> None:
    raise BitReasonerHardFail(
        BitReasonerFailure(
            problem_id=None,
            code="disclosure_validation_error",
            stage="disclosure_validation",
            message=message,
            details={},
        )
    )
