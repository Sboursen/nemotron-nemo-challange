"""Runtime public API for the native bit-manipulation reasoner."""

from reasoners.bit_manipulation.input import (
    BitInvestigationExample,
    BitInvestigationMetadata,
    BitInvestigationProblem,
    QueryRow,
)
from reasoners.bit_manipulation.dto import BitProofDTO, build_bit_manipulation_proof_dto
from reasoners.bit_manipulation.rewrite_input import (
    BitRewriteInput,
    build_bit_rewrite_input,
    render_deterministic_fallback,
    validate_rendered_rewrite,
)
from reasoners.bit_manipulation.solver import reasoning_bit_manipulation

__all__ = [
    "BitInvestigationExample",
    "BitInvestigationMetadata",
    "BitInvestigationProblem",
    "BitProofDTO",
    "BitRewriteInput",
    "QueryRow",
    "build_bit_manipulation_proof_dto",
    "build_bit_rewrite_input",
    "render_deterministic_fallback",
    "reasoning_bit_manipulation",
    "validate_rendered_rewrite",
]
