from __future__ import annotations

from pathlib import Path


def test_active_runtime_docs_match_package_contract() -> None:
    package_dir = Path(__file__).resolve().parents[1]
    repo_dir = package_dir.parent

    readme = (package_dir / "README.md").read_text(encoding="utf-8")
    root_readme = (repo_dir / "README.md").read_text(encoding="utf-8")
    plan_readme = (package_dir / "plan" / "new_refactor" / "README.md").read_text(
        encoding="utf-8"
    )

    assert package_dir.name == "procedural_reasoner"
    assert "# Procedural Reasoner" in readme
    assert "`procedural_reasoner`" in readme
    assert "Ollama Procedural" not in readme
    assert "OpenAI-compatible chat-completions endpoint" in readme
    assert "not the only supported provider" in readme
    assert ".tmp/procedural-reasoner-v2/" in readme
    assert "ollama-procedural-v2" not in readme
    assert "successful rows include `procedural_cot`" in readme
    assert "failed rows include `id` and `error`" in readme
    assert (
        "filter `problems_with_cot.jsonl` to rows that contain `procedural_cot`"
        in readme
    )
    assert "run_summary.jsonl" in readme
    assert "all_llm_responses.jsonl" not in readme
    assert "phase_responses_" not in readme
    assert "rewrite call is sent without the shared system prompt" in readme
    assert "NOT(SHL_7(IN))" not in readme
    assert "uv run --frozen python -m procedural_reasoner.generator_v2" in readme
    assert "grounded_problem_summary.json" in readme
    assert "grounded_step_summary.json" in readme
    assert "rewrite_record.json" in readme
    assert "rewrite_response_raw.txt" in readme
    assert "rewrite_response_meta.json" in readme
    assert "observation_response.json" in readme
    assert "candidate_response_raw.txt" in readme
    assert "deduction_response_meta.json" in readme
    assert "3 LLM calls for each narrated reasoning step" in readme
    assert "user-only rewrite call" in readme

    assert "## Procedural Reasoner" in root_readme
    assert "uv run --frozen python -m procedural_reasoner.generator_v2" in root_readme
    assert "Ollama Procedural" not in root_readme

    assert "# Procedural Reasoner New Refactor Plan" in plan_readme
    assert "`procedural_reasoner`" in plan_readme
    assert "uv run --frozen python -m pytest procedural_reasoner/tests" in plan_readme
    assert (
        "uv run --frozen ruff check procedural_reasoner/*.py procedural_reasoner/tests/*.py"
        in plan_readme
    )
    assert "Ollama Procedural" not in plan_readme

    assert not (package_dir / "docs" / "step_prompt.md").exists()
    assert not (package_dir / ".tmp" / "e2e-test").exists()
    assert not (package_dir / ".tmp" / "e2e-cot-builder").exists()
    assert not (package_dir / "tests" / "test_phase6_docs.py").exists()

    candidates_prompt = (
        package_dir / "prompts" / "candidates_prompt_template.md"
    ).read_text(encoding="utf-8")
    assert "NOT_SHL_7(IN)" in candidates_prompt
    assert "NOT(SHL_7(IN))" not in candidates_prompt

    rewrite_prompt = (package_dir / "prompts" / "grounded_rewrite_prompt.md").read_text(
        encoding="utf-8"
    )
    assert "Grounded_Problem_Summary" in rewrite_prompt
    assert '"final_answer": "\\\\boxed{...}"' in rewrite_prompt
