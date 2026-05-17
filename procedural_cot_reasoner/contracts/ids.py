"""ID namespace helpers for the procedural formula-blind reasoner.

Frozen public namespaces from companion_spec.md:
- P*  — public observation pattern evidence
- R*  — public observation relation evidence
- C*  — pattern claims
- H*  — operation hypotheses
- S*  — candidate seeds
- CP* — candidate-local pattern evidence
- CR* — candidate-local relation evidence
- D*  — deduction decisions
- G*  — materialization groups
- Step_n_Cand_m — candidate identifiers
"""

from __future__ import annotations

import re

# Compiled patterns for ID validation
_PATTERN_ID_RE = re.compile(r"^P\d+$")
_RELATION_ID_RE = re.compile(r"^R\d+$")
_CLAIM_ID_RE = re.compile(r"^C\d+$")
_HYPOTHESIS_ID_RE = re.compile(r"^H\d+$")
_SEED_ID_RE = re.compile(r"^S\d+$")
_CANDIDATE_PATTERN_ID_RE = re.compile(r"^CP\d+$")
_CANDIDATE_RELATION_ID_RE = re.compile(r"^CR\d+$")
_DECISION_ID_RE = re.compile(r"^D\d+$")
_GROUP_ID_RE = re.compile(r"^G\d+$")
_CANDIDATE_ID_RE = re.compile(r"^Step_\d+_Cand_\d+$")
_STEP_ID_RE = re.compile(r"^Step_\d+$")

# Public observation evidence namespaces
OBSERVATION_REF_NAMESPACES = {"P", "R", "C", "H"}
# Candidate-local ref namespaces
CANDIDATE_REF_NAMESPACES = {"CP", "CR"}
# All allowed ref prefixes for observation_refs in candidate output
CANDIDATE_OBSERVATION_REF_PREFIXES = {"C", "H", "P", "R"}


def make_pattern_id(n: int) -> str:
    return f"P{n}"


def make_relation_id(n: int) -> str:
    return f"R{n}"


def make_claim_id(n: int) -> str:
    return f"C{n}"


def make_hypothesis_id(n: int) -> str:
    return f"H{n}"


def make_seed_id(n: int) -> str:
    return f"S{n}"


def make_candidate_pattern_id(n: int) -> str:
    return f"CP{n}"


def make_candidate_relation_id(n: int) -> str:
    return f"CR{n}"


def make_decision_id(n: int) -> str:
    return f"D{n}"


def make_group_id(n: int) -> str:
    return f"G{n}"


def make_candidate_id(step_number: int, cand_number: int) -> str:
    return f"Step_{step_number}_Cand_{cand_number}"


def make_candidate_label(cand_number: int) -> str:
    return f"Candidate {cand_number}"


# Validation helpers


def is_valid_pattern_id(ref: str) -> bool:
    return bool(_PATTERN_ID_RE.match(ref))


def is_valid_relation_id(ref: str) -> bool:
    return bool(_RELATION_ID_RE.match(ref))


def is_valid_claim_id(ref: str) -> bool:
    return bool(_CLAIM_ID_RE.match(ref))


def is_valid_hypothesis_id(ref: str) -> bool:
    return bool(_HYPOTHESIS_ID_RE.match(ref))


def is_valid_seed_id(ref: str) -> bool:
    return bool(_SEED_ID_RE.match(ref))


def is_valid_candidate_pattern_id(ref: str) -> bool:
    return bool(_CANDIDATE_PATTERN_ID_RE.match(ref))


def is_valid_candidate_relation_id(ref: str) -> bool:
    return bool(_CANDIDATE_RELATION_ID_RE.match(ref))


def is_valid_decision_id(ref: str) -> bool:
    return bool(_DECISION_ID_RE.match(ref))


def is_valid_group_id(ref: str) -> bool:
    return bool(_GROUP_ID_RE.match(ref))


def is_valid_candidate_id(ref: str) -> bool:
    return bool(_CANDIDATE_ID_RE.match(ref))


def is_valid_step_id(ref: str) -> bool:
    return bool(_STEP_ID_RE.match(ref))


def is_valid_observation_ref(ref: str) -> bool:
    """Check if a ref belongs to a public observation namespace (P*, R*, C*, H*)."""
    return any(
        ref.startswith(prefix) and ref[len(prefix) :].isdigit()
        for prefix in CANDIDATE_OBSERVATION_REF_PREFIXES
    )


def is_valid_candidate_ref(ref: str) -> bool:
    """Check if a ref belongs to a candidate-local namespace (CP*, CR*)."""
    return is_valid_candidate_pattern_id(ref) or is_valid_candidate_relation_id(ref)


def get_ref_namespace(ref: str) -> str | None:
    """Extract the namespace prefix from a ref string."""
    for prefix in ("CP", "CR"):
        if ref.startswith(prefix) and ref[len(prefix) :].isdigit():
            return prefix
    for prefix in ("P", "R", "C", "H", "S", "D", "G"):
        if ref.startswith(prefix) and ref[len(prefix) :].isdigit():
            return prefix
    return None


def sort_ref_key(ref: str) -> tuple[str, int]:
    """Sort key for deterministic ref ordering."""
    ns = get_ref_namespace(ref)
    if ns is None:
        return (ref, 0)
    suffix = ref[len(ns) :]
    return (ns, int(suffix) if suffix.isdigit() else 0)
