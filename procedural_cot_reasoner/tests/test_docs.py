"""Documentation regression tests."""

from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PLAN_ROOT = ROOT / "plan" / "procedural_formula_blind_trace"


def test_readme_uses_correct_package_name_and_runtime_status() -> None:
    readme = (ROOT / "README.md").read_text()
    assert "procedural_cot_reasoner" in readme
    assert "no runtime modules have been copied" not in readme


def test_new_package_docs_reject_old_artifact_root_and_gemma_default() -> None:
    docs = [
        (ROOT / "README.md").read_text(),
        (PLAN_ROOT / "companion_spec.md").read_text(),
        (PLAN_ROOT / "architecture.md").read_text(),
    ]
    assert all("procedural_reasoner/.tmp" not in doc for doc in docs)
    assert all("gemma" not in doc.lower() for doc in docs)


def test_source_docs_expose_public_payload_containers_and_enabled_rewrite_default() -> (
    None
):
    companion_spec = (PLAN_ROOT / "companion_spec.md").read_text()
    assert "detector_records" in companion_spec
    assert "relation_records" in companion_spec
    assert "candidate_pattern_records" in companion_spec
    assert "candidate_relation_records" in companion_spec
    assert "rewrite toggle defaults to enabled" in companion_spec
