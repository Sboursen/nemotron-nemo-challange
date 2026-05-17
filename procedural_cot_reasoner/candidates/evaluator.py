"""Candidate evaluator — role-blind evaluation of each shown candidate.

Computes matched/excluded rows from the truth table, builds candidate
examples, and populates CandidateOutput.
"""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import (
    CandidateMatchedExample,
    CandidateExcludedExample,
    CandidateOutput,
    CandidateRecord,
    ObservationOutput,
)
from ..core.bit_ops import xor_bits
from ..core.evaluator import Evaluator
from .attachment import build_observation_refs, augment_refs_from_shared_claims


def evaluate_candidates(
    *,
    candidate_output: CandidateOutput,
    observation: ObservationOutput,
    columns: dict[str, list[str]],
    example_count: int,
    seed_map: dict[str, list[str]],
) -> CandidateOutput:
    """Evaluate all candidates, computing real matched/excluded rows.

    Role-blind: never decides materialize vs reject. Just reports fit.
    """
    evaluator = Evaluator(columns["IN"])
    # Load all known columns into evaluator state
    for name, values in columns.items():
        if name != "IN":
            evaluator.state[name] = values

    out_values = columns["OUT"]
    evaluated: list[CandidateRecord] = []
    cr_counter = 1

    for cand in candidate_output.candidates:
        # Evaluate candidate expression
        try:
            cand_values = evaluator.evaluate(cand.expression, step_label=None)
        except Exception:
            # If evaluation fails, mark all rows excluded
            cand_values = ["?"] * len(out_values)

        # Compute matched/excluded rows
        matched_rows: list[str] = []
        excluded_rows: list[str] = []
        matched_examples: list[CandidateMatchedExample] = []
        excluded_examples: list[CandidateExcludedExample] = []

        for row_idx in range(example_count):
            row_id = f"Row_{row_idx}"
            cand_val = cand_values[row_idx] if row_idx < len(cand_values) else "?"
            out_val = out_values[row_idx] if row_idx < len(out_values) else "?"

            if cand_val == "?":
                excluded_rows.append(row_id)
                excluded_examples.append(
                    CandidateExcludedExample(
                        row_id=row_id,
                        candidate_value=cand_val,
                        target_value=out_val,
                        why_it_fails="evaluation produced unknown",
                    )
                )
                continue

            if cand_val == out_val:
                matched_rows.append(row_id)
                if len(matched_examples) < 3:
                    matched_examples.append(
                        CandidateMatchedExample(
                            row_id=row_id,
                            candidate_value=cand_val,
                            target_value=out_val,
                            why_it_matches=f"{cand.expression} = {cand_val} matches OUT",
                        )
                    )
            else:
                diff = (
                    xor_bits(cand_val, out_val)
                    if len(cand_val) == 8 and len(out_val) == 8
                    else "?"
                )
                excluded_rows.append(row_id)
                if len(excluded_examples) < 2:
                    excluded_examples.append(
                        CandidateExcludedExample(
                            row_id=row_id,
                            candidate_value=cand_val,
                            target_value=out_val,
                            why_it_fails=f"diff = {diff}",
                        )
                    )

        # Build candidate-local CR* ref
        cr_id = ids.make_candidate_relation_id(cr_counter)
        cr_counter += 1

        # Build observation_refs via seed-first attachment
        obs_refs = build_observation_refs(
            seed_refs=seed_map.get(cand.candidate_id, []),
            observation=observation,
        )
        obs_refs = augment_refs_from_shared_claims(
            current_refs=obs_refs,
            observation=observation,
        )

        # Fit summary
        match_count = len(matched_rows)
        total_count = example_count
        if match_count == total_count:
            fit_explanation = f"perfect fit: {match_count}/{total_count} rows match"
            mat_value = "strong"
            symbolic = f"{cand.expression} == OUT for all visible rows"
        elif match_count >= total_count - 1:
            fit_explanation = (
                f"near-perfect fit: {match_count}/{total_count} rows match"
            )
            mat_value = "moderate"
            symbolic = f"{cand.expression} nearly matches OUT"
        else:
            fit_explanation = f"partial fit: {match_count}/{total_count} rows match"
            mat_value = "weak"
            symbolic = f"{cand.expression} partially matches OUT"

        evaluated.append(
            CandidateRecord(
                candidate_id=cand.candidate_id,
                label=cand.label,
                expression=cand.expression,
                seed_refs=cand.seed_refs,
                observation_refs=obs_refs,
                candidate_refs=[cr_id],
                matched_rows=matched_rows,
                excluded_rows=excluded_rows,
                matched_examples=matched_examples,
                excluded_examples=excluded_examples,
                symbolic_relation=symbolic,
                fit_explanation=fit_explanation,
                materialization_value=mat_value,
            )
        )

    return CandidateOutput(
        step_id=candidate_output.step_id,
        candidates=evaluated,
    )
