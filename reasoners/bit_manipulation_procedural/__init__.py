"""Standalone procedural reasoner package for bit-manipulation tasks.

This package is intentionally separate from Tong's heuristic
``reasoners.bit_manipulation`` module. The procedural solver is specified as a
byte-level, phase-driven state machine and should not depend on the legacy
per-bit lattice search.
"""

from .solver import ProceduralResult, reasoning_bit_manipulation_procedural
from .solver import solve_bit_manipulation_procedural
from .solver_next import reasoning_bit_manipulation_procedural_next
from .solver_next import solve_bit_manipulation_procedural_next

__all__ = [
    "ProceduralResult",
    "reasoning_bit_manipulation_procedural",
    "reasoning_bit_manipulation_procedural_next",
    "solve_bit_manipulation_procedural",
    "solve_bit_manipulation_procedural_next",
]
