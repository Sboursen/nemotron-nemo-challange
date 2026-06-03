# Bit Reasoner Additional Checklist

This checklist tracks the remaining implementation and verification work after settling the canonical input source, module plan, hard-fail policy, artifact policy, test matrix, and old-internals reuse strategy.

Use this file to drive implementation. Deferred CoT-specific planning lives in `cot_implementation_planning_checklist.md`.

## Research Checklist

DTO schema finalization:

- [x] Define canonical `BitProofDTO` fields and ordering.
- [x] Define canonical `BitProofRow` for support rows and query row.
- [x] Define canonical `BitInvestigationProblem` public/private split.
- [x] Define `ColumnPlanNode` public shape.
- [x] Define split Step_1 unary and Step_2+ composition `PatternFamily` literal values.
- [x] Define `SupportLevel` literal values and exact semantics.
- [x] Define candidate id lifecycle: creation, per-step scope, materialization mapping, and uniqueness.
- [x] Define evidence id lifecycle: pattern evidence, bundle evidence, validation evidence, composition evidence.
- [x] Define row id format and stable row ordering.
- [x] Decide no DTO versioning field or migration layer for the first implementation.
- [x] Define serialization format: frozen dataclasses plus explicit dict/list serialization.
- [x] Define required vs optional fields for every major DTO object.
- [x] Define stable ordering rules for rows, bits, slices, evidence records, materializations, and validations.

Column-plan lowering:

- [x] Specify exact formula DAG traversal order.
- [x] Specify stable `Col_N` assignment rules.
- [x] Specify deduping of equivalent subexpressions.
- [x] Specify behavior for repeated operands such as `XOR(Col_1,Col_1)`.
- [x] Specify behavior for formula root `IN` with no operation.
- [x] Specify behavior for root formula that is a single unary leaf.
- [x] Specify behavior for constants if they appear in future formula DAGs.
- [x] Confirm `MAJ` remains a single ternary materialization in v1.
- [x] Confirm `CHOICE` remains a single ternary materialization in v1.
- [x] Define canonical expression rendering for every lowered public column.

Pattern-generation algorithms:

- [x] Define exact `same_slice_equality` generation.
- [x] Define exact `inverted_slice_equality` generation.
- [x] Define exact `shifted_slice_equality` generation.
- [x] Define exact `inverted_shifted_slice_equality` generation.
- [x] Define exact `constant_region` generation.
- [x] Define how Step_1 splits shift-body, fill-edge, and wraparound evidence.
- [x] Define how `constant_region` differentiates shift vs rotate while staying evidence-only.
- [x] Define `XOR` branch detection for condition-zero follow and condition-one invert.
- [x] Define symmetric `XOR` orientation behavior and whether both orientations are emitted.
- [x] Define `AND` branch detection for force-zero and follow.
- [x] Define `OR` branch detection for follow and force-one.
- [x] Define `CHOICE` selector split evidence.
- [x] Define `MAJ` consensus evidence.
- [x] Define fallback `truth_table_signature_pattern` generation and compact counts.
- [x] Define fallback `xor_difference_pattern` generation.
- [x] Define fallback `one_support_intersection_pattern` generation.
- [x] Define fallback `zero_support_intersection_pattern` generation.

Support-level policy:

- [x] Map old thresholds to new `direct`, `partial`, `diagnostic`, and `fallback` support levels.
- [x] Decide whether old `MIN_APPLICABLE_BITS = 12` remains a default evidence threshold.
- [x] Decide whether old `MIN_APPLICABLE_ROWS = 3` remains a default evidence threshold.
- [x] Decide whether old `MIN_EXACT_ROWS = 1` remains a default evidence threshold.
- [x] Decide how mismatched bits affect support level.
- [x] Decide how missing branch coverage affects support level.
- [x] Decide how coincidental constants affect support level.
- [x] Decide how fallback-family use affects bundle support level.

Evidence compactness and exhaustiveness:

- [x] Decide whether the public DTO stores full visible table snapshots or replayable deltas.
- [x] Decide what row/bit matrix is always emitted in full.
- [x] Decide what slice evidence can be summarized.
- [x] Decide max slices per evidence family.
- [x] Decide max local structural evidence records per candidate.
- [x] Decide whether every bit gets a `PatternBitEvidence` record even when covered by slices.
- [x] Decide whether every bit gets a validation `BitCalculation` record.
- [x] Decide how much evidence `rewrite_input.py` receives versus what remains in public DTO only.
- [x] Decide whether private debug artifacts can contain fuller matrices than public rewrite input.

Validation signal algorithms:

- [x] Define provisional v1 `constant_region` local structural evidence for computed candidates.
- [x] Define provisional v1 `stable_slice_value` local structural evidence.
- [x] Define provisional v1 `one_support_region` and `zero_support_region` local structural evidence.
- [x] Define provisional v1 thresholds for `sparse_region` and `dense_region`.
- [x] Define how to choose local slices without prose or search framing.
- [x] Define comparison target selection: support-row `OUT`, visible columns, same-frontier candidates.
- [x] Define deterministic same-frontier comparison emission and cap/pruning policy.
- [x] Define when non-root comparison to `OUT` is diagnostic-only but still useful.
- [x] Define how old residual/redundancy/complementarity measurements map to structured validation data.
- [x] Document preliminary real-problem validation-signal experiments and provisional threshold findings.
- [x] Document requirement for an implementation-time detector calibration loop covering validation signals and prior pattern detectors.

Candidate-frontier composition evidence:

- [x] Define how private formula prior chooses candidate groups without leaking future result ids.
- [x] Define candidate-with-visible-source composition evidence, including visible `IN` and visible `Col_N` sources.
- [x] Define candidate-with-candidate composition evidence.
- [x] Define ternary composition grouping for `CHOICE`.
- [x] Define ternary composition grouping for `MAJ`.
- [x] Define how to avoid trying every operation over every pair.
- [x] Define whether composition evidence is emitted only for formula-adjacent groups.
- [x] Define whether composition evidence can be absent without weakening materialization.
- [x] Define `composition_evidence_refs` assignment and linking to `ColumnValidation`.
- [x] Define max composition evidence records per step.
- [x] Document accepted-artifact probe results for formula-adjacent frontier composition opportunities.

Rewrite input contract:

- [x] Define v1 `rewrite_input.py` output shell and locked-answer fields; deferred CoT packet shape remains in the CoT checklist.
- [x] Decide whether the first public API returns deterministic template text, LLM rewrite text, or a structured rewrite payload plus locked answer.
- [x] Define evidence ordering passed to the rewrite layer.
- [x] Define evidence pruning for rewrite input without changing public DTO integrity.
- [x] Define final-answer immutability checks after rewrite.
- [x] Define rewrite failure fallback.
- [x] Define whether deterministic non-prose solver output can be converted to minimal text outside the procedural solver.

CoT rewrite contract:

CoT-specific planning is deferred and tracked separately in `cot_implementation_planning_checklist.md` so this checklist can remain implementation-focused.

Artifact and debug policy:

- [x] Define public proof DTO path if saved.
- [x] Define private debug artifact path if saved.
- [x] Define batch failure summary path.
- [x] Define debug-on-default setting.
- [x] Define whether `reasoning.py` saves public DTOs during normal execution.
- [x] Define whether skipped problems write skip records.
- [x] Define how much private formula DAG/debug data is allowed.
- [x] Define strict isolation between rewrite input and private debug data.

Test matrix:

- [x] Define tiered test matrix and first implementation readiness order.
- [x] Decide to keep exact CoT template tests deferred until the CoT contract resumes.
- [x] Decide explicit pytest targets are required because default pytest discovery points at `.claude`.
- [ ] Tier 0 API smoke: package exports `reasoning_bit_manipulation` from `reasoners/bit_manipulation/__init__.py`.
- [ ] Tier 0 API smoke: `reasoning_bit_manipulation(problem)` returns `None` for hard-failed rows at the public boundary.
- [ ] Tier 0 API smoke: successful API output contains exactly one authoritative `\boxed{...}`.
- [ ] Tier 0 API smoke: normal `reasoning.py` compatibility preserves `None -> rule_unknown` and writes no DTO/debug artifacts.
- [ ] Tier 1 input: canonical JSONL loading.
- [ ] Tier 1 input: artifact `target` normalization to `target_input`.
- [ ] Tier 1 input: deterministic problem selection by id and limit.
- [ ] Tier 1 input: missing formula hard-fail.
- [ ] Tier 1 input: invalid row schema and malformed binary strings hard-fail.
- [ ] Tier 1 errors: typed hard-fail codes convert to API `None`.
- [ ] Tier 1 bit ops: exact 8-bit `NOT`, `SHL`, `SHR`, `ROTL`, `AND`, `OR`, `XOR`, `MAJ`, and `CHOICE`.
- [ ] Tier 1 bit ops: invalid bit strings and invalid shift amounts fail loudly.
- [ ] Tier 1 formula: compact operator parsing such as `SHL1(IN)` and underscored `SHL_1(IN)`.
- [ ] Tier 1 formula: formula parsing and canonicalization.
- [ ] Tier 1 formula: top-level infix ` XOR ` parses then canonicalizes to normal `XOR(left,right)` AST form.
- [ ] Tier 1 formula: `ROTR` to `ROTL` normalization.
- [ ] Tier 1 formula: `CH` to `CHOICE` normalization.
- [ ] Tier 1 formula: fused negated unary rendering such as `NOT_SHL_7(IN)`.
- [ ] Tier 1 formula: bare `IN` root and formula constants hard-fail in v1.
- [ ] Tier 1 column plan: wave grouping.
- [ ] Tier 1 column plan: stable `Col_N` numbering.
- [ ] Tier 1 column plan: equivalent subexpression deduping.
- [ ] Tier 1 column plan: repeated operands remain explicit.
- [ ] Tier 1 source policy: Step_2+ allows visible `IN` as a composition source, including `XOR(Col_1,IN)`.
- [ ] Tier 1 source policy: reject `OUT`, diff columns, private aliases, inline nested expressions, unknown/future columns, and same-wave candidate sources.
- [ ] Tier 2 fixture `0031df9c`: unary root `ROTL6(IN)`, expected answer `00110100`, expected `Step_1`.
- [ ] Tier 2 fixture `00066667`: binary root `XOR(SHL1(IN),NOT(SHL7(IN)))`, expected answer `10010111`, expected `Step_1`, `Step_2`.
- [ ] Tier 2 fixture `000b53cf`: `CHOICE(SHL1(IN),SHR1(IN),ROTL2(IN))`, expected answer `01000011`.
- [ ] Tier 2 fixture `01d894fb`: `AND(SHL2(IN),ROTL3(IN))`, expected answer `11000000`.
- [ ] Tier 2 fixture `004ef7c7`: nested multi-wave formula, expected answer `11111111`.
- [ ] Tier 2 fixture `01e395d0`: three-wave trace with `SHR_4(IN)`, `ROTL_3(IN)`, `NOT_SHL_7(IN)`, `XOR(Col_2,Col_3)`, `OR(Col_1,Col_4)`, expected answer `01011101`.
- [ ] Tier 2 fixture `0ec17d2e`: stress formula with reused subexpressions, expected root `Col_8`, expected answer `00111111`.
- [ ] Tier 3 DTO/disclosure: DTO schema dataclasses serialize stably.
- [ ] Tier 3 DTO/disclosure: every public DTO object has `dto_kind="public"`.
- [ ] Tier 3 DTO/disclosure: disclosure validator rejects nested `dto_kind="private"`.
- [ ] Tier 3 DTO/disclosure: no query-row `OUT` leakage.
- [ ] Tier 3 DTO/disclosure: no future-column leakage.
- [ ] Tier 3 DTO/disclosure: no private formula-node id or canonical structural key leakage.
- [ ] Tier 3 DTO/disclosure: no formula provenance, hidden/gold answer, prediction, replay metadata, or prose fields in DTO.
- [ ] Tier 3 final answer: root column matches every support-row `OUT`.
- [ ] Tier 3 final answer: final answer path equals root computed query value.
- [ ] Tier 4 evidence: Step_1 pattern evidence.
- [ ] Tier 4 evidence: Step_2+ behavioral pattern evidence.
- [ ] Tier 4 evidence: fallback evidence summarization.
- [ ] Tier 4 evidence: candidate calculation.
- [ ] Tier 4 evidence: local structural evidence.
- [ ] Tier 4 evidence: local structural evidence threshold variants on accepted artifact samples.
- [ ] Tier 4 evidence: detector calibration loop aggregate reporting for validation signals.
- [ ] Tier 4 evidence: detector calibration loop aggregate reporting for Step_1 and Step_2+ pattern detectors.
- [ ] Tier 4 evidence: exact-same-slice duplicate suppression in local structural evidence.
- [ ] Tier 4 evidence: single-bit support-region suppression while preserving single-bit density evidence.
- [ ] Tier 4 evidence: composition evidence.
- [ ] Tier 4 evidence: candidate-frontier composition evidence for candidate-candidate binary groups.
- [ ] Tier 4 evidence: candidate-frontier composition evidence for candidate-visible-column groups.
- [ ] Tier 4 evidence: candidate-frontier composition evidence for candidate-`IN` groups.
- [ ] Tier 4 evidence: `CHOICE` candidate-frontier composition role preservation.
- [ ] Tier 4 evidence: `MAJ` candidate-frontier composition role preservation.
- [ ] Tier 4 evidence: `MAX_COMPOSITION_EVIDENCE_PER_STEP = 4` cap accounting.
- [ ] Tier 4 evidence: composition evidence can be absent without weakening materialization.
- [ ] Tier 5 rewrite/fallback: `BitRewriteInput` packaging shape and stable ordering.
- [ ] Tier 5 rewrite/fallback: rewrite pruning preserves public DTO integrity and omission metadata.
- [ ] Tier 5 rewrite/fallback: deterministic fallback render contains exactly one boxed answer.
- [ ] Tier 5 rewrite/fallback: optional LLM rewrite validation rejects JSON-shaped output.
- [ ] Tier 5 rewrite/fallback: optional LLM rewrite validation rejects missing boxed answer.
- [ ] Tier 5 rewrite/fallback: optional LLM rewrite validation rejects duplicate or conflicting boxed answers.
- [ ] Tier 5 rewrite/fallback: optional LLM rewrite validation rejects unknown public aliases, forbidden raw ids, and forbidden private/artifact language.

## Exploration Checklist

Old input/loading code:

- [x] Inspect `procedural_cot_reasoner/investigation_loader.py` tests for edge cases worth preserving.
- [x] Inspect `procedural_cot_reasoner/tests/test_investigation_loader.py` and map expected failures to new hard-fail codes.
- [x] Confirm whether existing runner calls already pass `InvestigationProblem` objects or raw problem rows.

Old formula/column plan code:

- [x] Inspect `core/formula.py` and `core/dag.py` for canonicalization edge cases.
- [x] Inspect formula parser tests for compact operator syntax like `SHL1(IN)`.
- [x] Inspect old handling of nested `NOT(SHL_k(IN))` and fused public forms.
- [x] Inspect old behavior for repeated subexpressions.
- [x] Inspect old behavior for commutative canonicalization in nested formulas.

Old detector code:

- [x] Inspect `observation/slice_patterns.py` for slice grouping algorithms.
- [x] Inspect `observation/detectors.py` for branch applicability rules.
- [x] Inspect `observation/claim_builder.py` for family-to-operator mappings.
- [x] Inspect `observation/unary_grouping.py` for Step_1 grouping concepts.
- [x] Inspect `tests/test_observation.py` for pattern examples to port as new tests.

Old validation code:

- [x] Inspect `candidates/evaluator.py` for row comparison and XOR-diff data.
- [x] Inspect `candidates/local_evidence.py` for local structural evidence families.
- [x] Inspect `tests/test_candidates.py` for computed-column validation expectations.
- [x] Inspect `grounding/final_answer.py` for final answer invariants.
- [x] Inspect `tests/test_grounding.py` for final-answer path tests.

Old validator and runtime code:

- [x] Inspect `contracts/validator.py` for reference-integrity checks to reimplement.
- [x] Inspect `runtime/visible_trace.py` for useful trace display concepts without prose fields.
- [x] Inspect `runtime/adapter.py` for API expectations from runner/reasoning integration.
- [x] Inspect `tests/test_runtime_adapter.py` and `tests/test_runner.py` for integration behavior.

Old rewrite code:

- [x] Inspect `rewrite/adapter.py` for answer-immutability guardrails.
- [x] Inspect `tests/test_rewrite.py` for rewrite-output validation ideas.
- [x] Decide which rewrite ideas belong downstream and which are out of scope for procedural solver docs.

## Implementation Checklist

Scaffold:

- [ ] Create `reasoners/bit_manipulation/__init__.py`.
- [ ] Create `reasoners/bit_manipulation/input.py`.
- [ ] Create `reasoners/bit_manipulation/errors.py`.
- [ ] Create `reasoners/bit_manipulation/bit_ops.py`.
- [ ] Create `reasoners/bit_manipulation/formula.py`.
- [ ] Create `reasoners/bit_manipulation/column_plan.py`.
- [ ] Create `reasoners/bit_manipulation/trace.py`.
- [ ] Create `reasoners/bit_manipulation/patterns.py`.
- [ ] Create `reasoners/bit_manipulation/calculation.py`.
- [ ] Create `reasoners/bit_manipulation/validation.py`.
- [ ] Create `reasoners/bit_manipulation/disclosure.py`.
- [ ] Create `reasoners/bit_manipulation/dto.py`.
- [ ] Create `reasoners/bit_manipulation/rewrite_input.py`.
- [ ] Create `reasoners/bit_manipulation/solver.py`.
- [ ] Create `reasoners/bit_manipulation/tests/`.

Input implementation:

- [ ] Implement `DEFAULT_PROBLEMS_PATH`.
- [ ] Implement JSONL loader.
- [ ] Implement row normalization.
- [ ] Implement accepted-row validation.
- [ ] Implement deterministic problem selection by id and limit.
- [ ] Implement typed hard-fail conversion for input errors.

Core implementation:

- [ ] Implement exact bit operations.
- [ ] Implement expression/operator parser.
- [ ] Implement formula AST parser.
- [ ] Implement formula evaluator.
- [ ] Implement public expression renderer.
- [ ] Implement formula replay check against support rows.
- [ ] Implement public column plan lowering.
- [ ] Implement visible trace state and deltas.

Proof implementation:

- [ ] Implement DTO schema dataclasses.
- [ ] Implement native `OperationHypothesis` descriptors for planned formula materializations.
- [ ] Implement pattern evidence generation.
- [ ] Implement candidate calculation.
- [ ] Implement validation evidence generation.
- [ ] Implement materialization.
- [ ] Implement candidate-frontier validation.
- [ ] Implement root outcome.
- [ ] Implement final answer path.
- [ ] Implement disclosure validator.
- [ ] Implement rewrite input packaging.

Integration:

- [ ] Implement `reasoning_bit_manipulation(problem)` public API.
- [ ] Confirm compatibility with `references/tonghuikang/reasoning.py` import.
- [ ] Implement adapter normalization so `reasoning_bit_manipulation(problem)` accepts the existing `reasoners.store_types.Problem` object from `reasoning.py` and internal tests can pass `BitInvestigationProblem` directly.
- [ ] Ensure failures return `None` at API boundary.
- [ ] Preserve structured failure details only in opt-in debug/export mode; normal API returns `None` without writing artifacts.

Verification:

- [ ] Add unit tests for each module.
- [ ] Add small integration tests from representative `problems.jsonl` rows.
- [ ] Run targeted tests with explicit package paths, not bare pytest.
- [ ] Run `uv run --frozen pytest reasoners/bit_manipulation/tests -q` from `references/tonghuikang/`.
- [ ] Run `uv run --frozen ruff format reasoners/bit_manipulation` from `references/tonghuikang/`.
- [ ] Run `uv run --frozen ruff check reasoners/bit_manipulation` from `references/tonghuikang/`.
- [ ] Confirm no root-repo unrelated changes are staged when committing under nested repo.
