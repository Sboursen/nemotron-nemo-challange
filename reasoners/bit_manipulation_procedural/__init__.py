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
from .solver_next_v2 import reasoning_bit_manipulation_procedural_next_v2
from .solver_next_v2 import solve_bit_manipulation_procedural_next_v2
from .solver_next_v4 import reasoning_bit_manipulation_procedural_next_v4
from .solver_next_v4 import solve_bit_manipulation_procedural_next_v4
from .solver_next_v4 import solve_bit_manipulation_procedural_next_v4_batch
from .solver_next_v3 import reasoning_bit_manipulation_procedural_next_v3
from .solver_next_v3 import solve_bit_manipulation_procedural_next_v3
from .solver_next_v3 import solve_bit_manipulation_procedural_next_v3_batch
from .solver_next_v5 import reasoning_bit_manipulation_procedural_next_v5
from .solver_next_v5 import solve_bit_manipulation_procedural_next_v5
from .solver_next_v5 import solve_bit_manipulation_procedural_next_v5_batch
from .solver_next_v6 import reasoning_bit_manipulation_procedural_next_v6
from .solver_next_v6 import solve_bit_manipulation_procedural_next_v6
from .solver_next_v6 import solve_bit_manipulation_procedural_next_v6_batch
from .solver_next_v7 import reasoning_bit_manipulation_procedural_next_v7
from .solver_next_v7 import solve_bit_manipulation_procedural_next_v7
from .solver_next_v7 import solve_bit_manipulation_procedural_next_v7_batch

__all__ = [
    "ProceduralResult",
    "reasoning_bit_manipulation_procedural",
    "reasoning_bit_manipulation_procedural_next",
    "reasoning_bit_manipulation_procedural_next_v2",
    "reasoning_bit_manipulation_procedural_next_v4",
    "reasoning_bit_manipulation_procedural_next_v3",
    "reasoning_bit_manipulation_procedural_next_v5",
    "reasoning_bit_manipulation_procedural_next_v6",
    "reasoning_bit_manipulation_procedural_next_v7",
    "solve_bit_manipulation_procedural",
    "solve_bit_manipulation_procedural_next",
    "solve_bit_manipulation_procedural_next_v2",
    "solve_bit_manipulation_procedural_next_v4",
    "solve_bit_manipulation_procedural_next_v4_batch",
    "solve_bit_manipulation_procedural_next_v3",
    "solve_bit_manipulation_procedural_next_v3_batch",
    "solve_bit_manipulation_procedural_next_v5",
    "solve_bit_manipulation_procedural_next_v5_batch",
    "solve_bit_manipulation_procedural_next_v6",
    "solve_bit_manipulation_procedural_next_v6_batch",
    "solve_bit_manipulation_procedural_next_v7",
    "solve_bit_manipulation_procedural_next_v7_batch",
]
