# Remaining Implementation Issues

This document records the remaining issues found after verifying the build-agent claim that all previously unchecked checklist bullets were fixed.

The checklist now has zero unchecked boxes, but several implementation boundaries are still only partially fixed. Do not treat the checklist as fully complete until the issues below are resolved or the architecture/checklist is explicitly revised.

## 1. Public APIs Still Expose Formula/Gold Fallback Fields

Status: partially fixed.

Evidence:

- `runtime/models.py` still defines `RuntimeProblemRequest.final_formula`, `RuntimeProblemRequest.target_value`, and `RuntimeProblemRequest.final_answer`.
- `runtime/adapter.py` still constructs those fields, even though it now fills them with empty strings.
- `runner.py::ArtifactWritingRunner.run(...)` still accepts `final_formula`, `target_value`, and `final_answer` parameters.
- `runner.py::ArtifactWritingRunner.run(...)` still writes those values into `request.json`.
- `pipeline.py::Pipeline.run(...)` still accepts `final_formula`, `target_value`, and `final_answer` parameters and passes them toward grounding.

Why this remains an issue:

The current grounding builder no longer appears to use these fields as fallback derivation sources, which blocks the worst failure mode. However, the public-facing API and artifact schema still make room for private/gold-derived values. A caller can still pass `chosen_formula` or `gold_answer` into `runner.run(...)`, and those values can still be written to public request artifacts.

Required fix before considering complete:

- Remove `final_formula`, `target_value`, and `final_answer` from public runtime/request DTOs, or make them private-only diagnostics fields.
- Remove these parameters from `ArtifactWritingRunner.run(...)` and `Pipeline.run(...)`, or assert they are empty and never serialize them to public artifacts.
- Ensure public final answers and formulas can only come from a validated `final_answer_path` derived from materialized public columns.
- Add regression tests proving `chosen_formula` and `gold_answer` cannot appear in public request, grounding, rewrite, or final markdown artifacts.

## 2. Batch Output Still Writes Gold Labels Beside Public CoT

Status: not fully fixed.

Evidence:

- `runtime/executor.py::run_investigation_batch(...)` still writes `gold_answer` into `problems_with_cot.jsonl` alongside generated chain-of-thought/final markdown data.

Why this remains an issue:

The intended boundary is that `gold_answer` is private-only and used for validation, scoring, regression tests, or diagnostics after public derivation. Writing it beside public CoT output makes the artifact ambiguous: it is not clearly a private/eval-only artifact, and downstream consumers may treat it as part of the public reasoning output.

Required fix before considering complete:

- Remove `gold_answer` from public `problems_with_cot.jsonl`, or move it to a clearly private/eval-only artifact such as `private/eval_labels.jsonl` or `private/solver_diagnostics.jsonl`.
- Name and document any artifact containing gold labels as private/eval-only.
- Add tests that public batch outputs do not contain `gold_answer`, `chosen_formula`, or gold-derived fields.

## 3. Deduction Is Improved But Still Not Pure DTO-In

Status: partially fixed.

Evidence:

- `deduction/planner.py::plan_deduction(...)` now accepts `DeductionInputPublic`.
- `private_solver/solver.py` now passes `deduction_input` into `plan_deduction(...)`.
- However, `plan_deduction(...)` still also requires private `candidate_plans` as a keyword argument.

Why this remains an issue:

The checklist/architecture calls for public deduction to consume a DTO boundary containing visible trace, candidate output, public candidate evidence, seed lineage, and policy. Requiring private `CandidatePlan` objects means deduction still depends on private planning metadata, so the boundary is not fully DTO-in/DTO-out.

Required fix before considering complete:

- Project the private `CandidatePlan` fields required by deduction into public candidate output, public candidate evidence, seed lineage, or materialization policy.
- Make `DeductionInputPublic` or a replacement DTO the sole required input to `plan_deduction(...)`.
- If private planning metadata is intentionally required, rename/split the layer so it is not described as public DTO-only deduction.
- Add tests showing deduction decisions can be reproduced from the DTO without private `CandidatePlan` records.

## 4. Coverage Fallback Policy Still Has Loopholes

Status: partially fixed.

Evidence:

- `deduction/planner.py` now contains stricter coverage fallback decision logic.
- Excluded-row coverage fallback appears to be rejected by default.
- `private_solver/public_input_builder.py` can still enable `allow_coverage_with_excluded_rows` when `step_input.coverage_requirements` exist.
- Tests still include coverage-required materialization behavior that may not prove the candidate is needed only for bounded trace progress.

Why this remains an issue:

The target behavior is not merely "coverage fallback can materialize." The requirement is that coverage fallback materialization happens only when needed for bounded trace progress, after stronger public-evidence alternatives have been considered. The current policy is better but still permits a broad override path through `allow_coverage_with_excluded_rows`.

Required fix before considering complete:

- Define an explicit "coverage still needed for bounded progress" predicate.
- Evaluate stronger exact/strong/residual/distinct public-evidence candidates before allowing coverage fallback.
- Allow excluded-row coverage only under a narrowly documented policy, with tests proving why it is necessary.
- Add tests for both cases: coverage fallback needed and accepted, coverage fallback available but not needed and rejected/deferred.

## 5. Private Solver Injection Boundary Is Only Partially Aligned

Status: probably acceptable if the checklist is revised, but not literal.

Evidence:

- `private_solver/solver.py` now has `PrivateSolverConfig` and `PublicLayerBundle` style constructor injection.
- The actual API is still closer to `PrivateSolver(config=..., public_layers=...).solve(problem)` than the checklist wording `private_solver.solve(problem, config, public_layers)`.

Why this remains an issue:

This may be an acceptable implementation of dependency injection, but it does not literally match the checklist item. The remaining question is whether the project wants constructor injection or a function-level `solve(problem, config, public_layers)` boundary.

Required fix before considering complete:

- Either update the checklist/architecture to explicitly accept constructor injection, or change the public solver entry point to the documented call shape.
- Add tests proving runtime calls only the private solver boundary and does not directly sequence public layers.

## 6. Checklist Was Rechecked Ahead Of Full Verification

Status: process issue.

Evidence:

- The checklist now has zero unchecked `- [ ]` bullets.
- Verification still found the residual implementation issues listed above.

Why this remains an issue:

Checked boxes imply completion. If the remaining issues are considered blockers, the corresponding checklist bullets should either be unchecked again with updated notes or the checklist should link to this document as known remaining work.

Required fix before considering complete:

- Re-uncheck the checklist bullets corresponding to unresolved implementation boundaries, or explicitly annotate them as conditionally complete with links to this document.
- Do not mark architecture-boundary bullets complete based only on tests passing or fields being empty; verify that unsafe public APIs/artifacts are removed or guarded.

## Mostly Fixed Areas

The following areas looked fixed or substantially improved during verification:

- Runtime no longer directly imports `private_solver.formula_replay.build_visible_trace(...)`.
- `runtime/visible_trace.py` is marked as a compatibility re-export and not the main production path.
- `Pipeline.run_step(...)` delegates to private solver step execution instead of directly sequencing all public phases.
- `PrivateSolver.run_step(...)` no longer builds grounded summaries inside the step loop.
- `runner.py` now builds step grounding after solver completion.
- `build_grounded_problem_summary(...)` now requires a public `final_answer_path` and no longer falls back to supplied final answer/formula values.
- Candidate expression source validation was added and wired into validation/planning/evaluation.
- Raw Step 1 detector naming now maps to Step 1 detector families.
- Selector split detection now evaluates ordered true/false source assignments.
- Rewrite final-answer validation is stricter and no longer relies on simple substring presence.

## Recommended Next Verification Pass

Before declaring the checklist complete, run a focused review and test pass around:

- Runtime/request artifact leakage: `runtime/models.py`, `runtime/adapter.py`, `runner.py`, `pipeline.py`, `runtime/executor.py`.
- Deduction DTO purity: `contracts/schemas.py`, `private_solver/public_input_builder.py`, `private_solver/solver.py`, `deduction/planner.py`.
- Coverage fallback necessity: `deduction/planner.py` and `tests/test_deduction.py`.
- Public artifact leakage tests for `gold_answer`, `chosen_formula`, `final_formula`, `target_value`, and fallback `final_answer`.
