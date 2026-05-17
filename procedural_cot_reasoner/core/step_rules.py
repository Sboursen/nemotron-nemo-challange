"""Step rule set — single owner of step legality.

Implements the frozen v1 step rule set from companion_spec.md:
- Step_1 is unary-only
- Step_2+ is composition-only
- Unary search never reopens after Step_1
- Step_2+ must not generate unary wrappers over composite expressions
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

# Frozen Step-1 unary vocabulary
UNARY_OPERATORS = frozenset({"SHL", "SHR", "ROTL", "NOT"})
FUSED_NEGATED_UNARY_PREFIXES = frozenset({"NOT_SHL", "NOT_SHR", "NOT_ROTL"})

# Frozen Step-2+ composition vocabulary
COMPOSITION_OPERATORS = frozenset({"XOR", "AND", "OR", "MAJ", "CHOICE"})

# ROTR normalization: ROTR_k → ROTL_{8-k}
# ROTR is never a primary public family.

StepKind = Literal["unary", "composition"]


@dataclass(frozen=True)
class StepIdentity:
    """Identifies a step in the solving pipeline."""

    step_number: int

    @property
    def step_id(self) -> str:
        return f"Step_{self.step_number}"

    @property
    def step_kind(self) -> StepKind:
        return "unary" if self.step_number == 1 else "composition"

    @property
    def is_unary(self) -> bool:
        return self.step_number == 1

    @property
    def is_composition(self) -> bool:
        return self.step_number >= 2


def parse_step_id(step_id: str) -> StepIdentity:
    """Parse 'Step_n' into a StepIdentity."""
    if not step_id.startswith("Step_"):
        raise ValueError(f"Invalid step_id format: {step_id}")
    try:
        n = int(step_id[5:])
    except ValueError as exc:
        raise ValueError(f"Invalid step number in {step_id}") from exc
    if n < 1:
        raise ValueError(f"Step number must be >= 1, got {n}")
    return StepIdentity(step_number=n)


def is_legal_unary_operator(op: str) -> bool:
    """Check if an operator is a legal Step-1 unary operator."""
    base = op.split("_", 1)[0]
    return base in UNARY_OPERATORS


def is_legal_composition_operator(op: str) -> bool:
    """Check if an operator is a legal Step-2+ composition operator."""
    return op in COMPOSITION_OPERATORS


def is_legal_operator_for_step(op: str, step: StepIdentity) -> bool:
    """Check if an operator is legal for a given step."""
    if step.is_unary:
        return is_legal_unary_operator(op)
    return is_legal_composition_operator(op)


def normalize_rotr(operator: str, amount: int) -> tuple[str, int]:
    """Normalize ROTR_k → ROTL_{8-k}.

    Returns (normalized_operator, normalized_amount).
    """
    if operator == "ROTR":
        return "ROTL", (8 - amount) % 8
    return operator, amount


def get_step_kind(step_id: str) -> StepKind:
    """Get the step kind for a step_id string."""
    return parse_step_id(step_id).step_kind


def validate_expression_for_step(
    expression: str,
    step: StepIdentity,
) -> list[str]:
    """Validate that an expression is legal for a step.

    Returns a list of error messages (empty if valid).
    """
    errors: list[str] = []

    # Extract the outer operator from the expression
    paren_idx = expression.find("(")
    if paren_idx == -1:
        errors.append(f"Expression '{expression}' has no operator call")
        return errors

    op_full = expression[:paren_idx]
    base_op = op_full.split("_", 1)[0]

    if step.is_unary:
        if base_op not in UNARY_OPERATORS:
            errors.append(
                f"Step_1 requires unary operator, got '{base_op}' in '{expression}'"
            )
    else:
        if base_op not in COMPOSITION_OPERATORS:
            errors.append(
                f"Step_{step.step_number} requires composition operator, "
                f"got '{base_op}' in '{expression}'"
            )

    return errors
