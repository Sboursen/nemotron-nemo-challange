"""Runtime CLI tests."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from ..rewrite.client import OllamaRewriteClient
from ..runtime.cli import main


def _write_fixture(path: Path) -> None:
    rows = [
        {
            "id": "row-a",
            "examples": [
                {"input_value": "00000001", "output_value": "00000010"},
                {"input_value": "00000010", "output_value": "00000100"},
                {"input_value": "00000100", "output_value": "00001000"},
            ],
            "target": "00001000",
            "gold_answer": "00010000",
            "phase_label": "phase1_base",
            "chosen_formula": "SHL1(IN)",
            "validated_correct": True,
            "formula_replay_error": None,
        },
        {
            "id": "row-b",
            "examples": [
                {"input_value": "10000000", "output_value": "00000001"},
                {"input_value": "01000000", "output_value": "10000000"},
                {"input_value": "00100000", "output_value": "01000000"},
            ],
            "target": "00010000",
            "gold_answer": "00100000",
            "phase_label": "phase1_base",
            "chosen_formula": "ROTL1(IN)",
            "validated_correct": True,
            "formula_replay_error": None,
        },
    ]
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_cli_id_writes_one_summary_row(tmp_path, monkeypatch, capsys) -> None:
    input_path = tmp_path / "problems.jsonl"
    _write_fixture(input_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "cli",
            "--id",
            "row-a",
            "--input-path",
            str(input_path),
            "--artifacts-root",
            str(tmp_path / "artifacts"),
            "--logs-root",
            str(tmp_path / "logs"),
            "--batch-id",
            "cli-id",
            "--rewrite-missing-client-policy",
            "skip",
        ],
    )
    main()
    output = capsys.readouterr().out
    assert "batch_dir=" in output
    rows = [
        json.loads(line)
        for line in (
            tmp_path / "artifacts" / "batches" / "cli-id" / "run_summary.jsonl"
        )
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert [row["id"] for row in rows] == ["row-a"]
    assert rows[0]["rewrite_mode"] == "skip"


def test_cli_limit_respects_order(tmp_path, monkeypatch) -> None:
    input_path = tmp_path / "problems.jsonl"
    _write_fixture(input_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "cli",
            "--limit",
            "1",
            "--input-path",
            str(input_path),
            "--artifacts-root",
            str(tmp_path / "artifacts"),
            "--logs-root",
            str(tmp_path / "logs"),
            "--batch-id",
            "cli-limit",
            "--rewrite-missing-client-policy",
            "skip",
        ],
    )
    main()
    rows = [
        json.loads(line)
        for line in (
            tmp_path / "artifacts" / "batches" / "cli-limit" / "problems_with_cot.jsonl"
        )
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert [row["id"] for row in rows] == ["row-a"]


def test_cli_builds_ollama_rewrite_client_from_flags(
    tmp_path, monkeypatch, capsys
) -> None:
    input_path = tmp_path / "problems.jsonl"
    _write_fixture(input_path)

    def fake_rewrite(self, *, prompt, summary) -> str:
        assert isinstance(self, OllamaRewriteClient)
        assert self.model == "nemotron-3-nano:30b-cloud"
        assert self.base_url == "http://127.0.0.1:11434"
        assert self.api_key == "test-key"
        assert self.timeout_seconds == 900.0
        assert self.max_tokens == 7200
        assert self.top_p == 0.9
        assert self.think is True
        lines = [f"# rewritten {summary.problem_id}"]
        for step_summary in summary.step_summaries:
            lines.append(step_summary.step_id)
            lines.extend(
                observation.claim_id for observation in step_summary.observations
            )
            for candidate in step_summary.candidate_summaries:
                lines.append(
                    f"{candidate.candidate_id} {candidate.decision}/{candidate.decision_basis}"
                )
            for group in step_summary.deduction_summary.groups:
                lines.append(str(group["group_id"]))
        lines.append(str(summary.final_answer_path.get("column_id", "")))
        lines.append(f"Answer: {summary.final_answer}")
        return "\n".join(lines)

    monkeypatch.setattr(OllamaRewriteClient, "rewrite_markdown", fake_rewrite)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "cli",
            "--id",
            "row-a",
            "--input-path",
            str(input_path),
            "--artifacts-root",
            str(tmp_path / "artifacts"),
            "--logs-root",
            str(tmp_path / "logs"),
            "--batch-id",
            "cli-ollama",
            "--rewrite-model",
            "nemotron-3-nano:30b-cloud",
            "--rewrite-timeout-seconds",
            "900",
            "--rewrite-api-key",
            "test-key",
            "--rewrite-top-p",
            "0.9",
        ],
    )
    main()
    assert "succeeded=1" in capsys.readouterr().out
    rows = [
        json.loads(line)
        for line in (
            tmp_path / "artifacts" / "batches" / "cli-ollama" / "run_summary.jsonl"
        )
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert rows[0]["rewrite_mode"] == "client"
