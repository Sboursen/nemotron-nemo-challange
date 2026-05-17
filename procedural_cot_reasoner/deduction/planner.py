"""Deduction planner — materialization decisions.

This is the first role-aware phase. It consumes CandidateOutput and decides
which candidates to materialize vs reject.

Decision order from companion_spec.md:
1. Materialize if perfect fit (mandatory for visible-trace coverage)
2. Materialize if distinct visible-trace value (near-perfect fit)
3. Materialize if useful_ambiguity (non-dominated, cap=2 per slot)
4. Reject otherwise
"""

from __future__ import annotations

from ..contracts import ids
from ..contracts.schemas import (
    CandidateDecision,
    CandidateOutput,
    DeductionOutput,
    MaterializationGroup,
    SymbolicJustification,
)
from .ambiguity import DominanceComparator
from .trace_value import VisibleTraceValue, find_redundant_groups

# Maximum ambiguity materializations per step
MAX_AMBIGUITY_MATERIALIZATIONS = 2


def plan_deduction(
    candidate_output: CandidateOutput,
    *,
    columns: dict[str, list[str]] | None = None,
    example_count: int = 0,
) -> DeductionOutput:
    """Build deduction output with materialize/reject decisions.

    Processes candidates in shown order.
    """
    candidates = candidate_output.candidates

    # Precompute trace values for redundancy detection
    trace_vals: list[VisibleTraceValue] = []
    if columns and "OUT" in columns:
        for cand in candidates:
            # Use matched values from the evaluator
            trace_vals.append(
                VisibleTraceValue(
                    candidate_id=cand.candidate_id,
                    values=tuple(cand.matched_rows),
                )
            )

    redundant_groups = find_redundant_groups(trace_vals) if trace_vals else []
    redundant_with: dict[str, list[str]] = {}
    for group in redundant_groups:
        for cid in group:
            redundant_with[cid] = [g for g in group if g != cid]

    # Phase 1: Classify candidates
    decisions: list[CandidateDecision] = []
    materialized_ids: list[str] = []
    rejected_ids: list[str] = []
    groups: list[MaterializationGroup] = []

    # Collect all matched/excluded sets for dominance checks
    candidate_fits: dict[str, tuple[set[str], set[str]]] = {}
    for cand in candidates:
        candidate_fits[cand.candidate_id] = (
            set(cand.matched_rows),
            set(cand.excluded_rows),
        )

    ambiguity_count = 0
    decision_counter = 1
    group_counter = 1

    for cand in candidates:
        dec_id = ids.make_decision_id(decision_counter)
        decision_counter += 1

        matched = set(cand.matched_rows)
        excluded = set(cand.excluded_rows)
        total_rows = len(matched) + len(excluded)

        # Decision logic
        if total_rows > 0 and len(excluded) == 0:
            # Perfect fit → materialize (mandatory)
            decision = CandidateDecision(
                decision_id=dec_id,
                candidate_id=cand.candidate_id,
                decision="materialize",
                decision_basis="strong_fit",
                observation_refs=cand.observation_refs,
                candidate_refs=cand.candidate_refs,
                supported_rows=cand.matched_rows,
                excluded_rows=cand.excluded_rows,
                justification=(
                    f"{cand.label} matches all visible rows — mandatory materialization"
                ),
            )
            materialized_ids.append(cand.candidate_id)

            # Create a single-best-path group
            gid = ids.make_group_id(group_counter)
            group_counter += 1
            groups.append(
                MaterializationGroup(
                    group_id=gid,
                    candidate_ids=[cand.candidate_id],
                    group_basis="single_best_path",
                    observation_refs=cand.observation_refs,
                    candidate_refs=cand.candidate_refs,
                    justification=f"{cand.label} is the sole perfect-fit candidate",
                )
            )

        elif total_rows > 0 and len(excluded) <= 1:
            # Near-perfect fit with distinct trace value
            # Check if non-dominated
            others = [
                fit for cid, fit in candidate_fits.items() if cid != cand.candidate_id
            ]
            is_nd = DominanceComparator.is_non_dominated(matched, excluded, others)

            if is_nd and ambiguity_count < MAX_AMBIGUITY_MATERIALIZATIONS:
                decision = CandidateDecision(
                    decision_id=dec_id,
                    candidate_id=cand.candidate_id,
                    decision="materialize",
                    decision_basis="useful_ambiguity",
                    observation_refs=cand.observation_refs,
                    candidate_refs=cand.candidate_refs,
                    supported_rows=cand.matched_rows,
                    excluded_rows=cand.excluded_rows,
                    justification=(
                        f"{cand.label} is non-dominated with near-perfect fit — "
                        f"useful ambiguity preservation"
                    ),
                )
                materialized_ids.append(cand.candidate_id)
                ambiguity_count += 1
            else:
                decision = CandidateDecision(
                    decision_id=dec_id,
                    candidate_id=cand.candidate_id,
                    decision="reject",
                    decision_basis="weaker_than_alternatives",
                    observation_refs=cand.observation_refs,
                    candidate_refs=cand.candidate_refs,
                    supported_rows=cand.matched_rows,
                    excluded_rows=cand.excluded_rows,
                    justification=(
                        f"{cand.label} is dominated or ambiguity cap reached"
                    ),
                )
                rejected_ids.append(cand.candidate_id)

        elif cand.candidate_id in redundant_with:
            decision = CandidateDecision(
                decision_id=dec_id,
                candidate_id=cand.candidate_id,
                decision="reject",
                decision_basis="redundant",
                observation_refs=cand.observation_refs,
                candidate_refs=cand.candidate_refs,
                supported_rows=cand.matched_rows,
                excluded_rows=cand.excluded_rows,
                justification=(
                    f"{cand.label} is behaviorally redundant with "
                    f"{', '.join(redundant_with[cand.candidate_id])}"
                ),
            )
            rejected_ids.append(cand.candidate_id)

        else:
            # Weak fit → reject
            decision = CandidateDecision(
                decision_id=dec_id,
                candidate_id=cand.candidate_id,
                decision="reject",
                decision_basis="row_failures",
                observation_refs=cand.observation_refs,
                candidate_refs=cand.candidate_refs,
                supported_rows=cand.matched_rows,
                excluded_rows=cand.excluded_rows,
                justification=(f"{cand.label} fails on {len(excluded)} row(s)"),
            )
            rejected_ids.append(cand.candidate_id)

        decisions.append(decision)

    # Build ambiguity group if multiple candidates were materialized for ambiguity
    ambiguity_mat = [
        d
        for d in decisions
        if d.decision == "materialize" and d.decision_basis == "useful_ambiguity"
    ]
    if len(ambiguity_mat) >= 2:
        gid = ids.make_group_id(group_counter)
        group_counter += 1
        groups.append(
            MaterializationGroup(
                group_id=gid,
                candidate_ids=[d.candidate_id for d in ambiguity_mat],
                group_basis="useful_ambiguity_set",
                observation_refs=[],
                candidate_refs=[],
                justification=(
                    "these candidates form the useful ambiguity set — "
                    "non-dominated and worth preserving"
                ),
            )
        )

    # Build symbolic justification
    mat_labels = [
        next(c.label for c in candidates if c.candidate_id == cid)
        for cid in materialized_ids
    ]
    symbolic = SymbolicJustification(
        observation_refs=[],
        candidate_refs=[],
        statement=(
            f"Materialized: {', '.join(mat_labels) or 'none'}. "
            f"Rejected: {len(rejected_ids)} candidate(s)."
        ),
    )

    return DeductionOutput(
        step_id=candidate_output.step_id,
        materialized_candidate_ids=materialized_ids,
        rejected_candidate_ids=rejected_ids,
        candidate_decisions=decisions,
        materialization_groups=groups,
        symbolic_justification=symbolic,
    )
