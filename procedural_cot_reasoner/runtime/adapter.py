"""Adapter from investigation DTOs to runner requests."""

from __future__ import annotations

from ..private_solver import PrivateSolver
from ..private_solver.solver import PrivateSolverConfig
from .models import InvestigationProblem, RuntimeProblemRequest


def build_runtime_problem_request(
    problem: InvestigationProblem,
) -> RuntimeProblemRequest:
    solver_result = PrivateSolver(config=PrivateSolverConfig(validate=True)).solve(
        problem
    )
    steps = solver_result.step_inputs
    if not steps:
        raise ValueError(
            f"Investigation problem {problem.id} produced no runtime steps"
        )
    return RuntimeProblemRequest(
        problem_id=problem.id,
        target_input=problem.target,
        steps=steps,
        final_formula="",
        target_value="",
        final_answer="",
        original_prompt=problem.original_prompt,
    )
