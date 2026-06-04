from __future__ import annotations

import json
from pathlib import Path

from reasoners.bit_manipulation.cli import main
from reasoners.bit_manipulation.debug_export import EXPORT_BASE

from .test_public_api import EXPECTED_TARGET_ANSWERS


def test_cli_exports_single_problem_with_batch_records(tmp_path: Path, capsys) -> None:
    artifacts_root = tmp_path / "artifacts"

    main(
        [
            "--id",
            "0031df9c",
            "--batch-id",
            "cli-test",
            "--artifacts-root",
            str(artifacts_root),
        ]
    )

    output = capsys.readouterr().out
    assert f"batch_dir={artifacts_root / 'batches' / 'cli-test'}" in output
    assert "requested=1 solved=1 skipped=0 failed=0" in output
    public_dir = artifacts_root / "public" / "0031df9c"
    batch_dir = artifacts_root / "batches" / "cli-test"
    assert (public_dir / "rendered_cot.md").is_file()
    assert (batch_dir / "run_summary.jsonl").is_file()
    solved = _read_jsonl(batch_dir / "solved.jsonl")
    assert solved[0]["boxed_final_answer"] == (
        f"\\boxed{{{EXPECTED_TARGET_ANSWERS['0031df9c']}}}"
    )


def test_cli_can_skip_private_artifacts(tmp_path: Path) -> None:
    artifacts_root = tmp_path / "artifacts"

    main(
        [
            "--id",
            "0031df9c",
            "--batch-id",
            "public-only",
            "--artifacts-root",
            str(artifacts_root),
            "--no-export-private",
        ]
    )

    assert (artifacts_root / "public" / "0031df9c" / "bit_proof_dto.json").is_file()
    assert not (artifacts_root / "private" / "0031df9c").exists()


def test_cli_default_artifacts_root_is_package_tmp_timestamp(
    capsys, monkeypatch
) -> None:
    monkeypatch.setattr(
        "reasoners.bit_manipulation.debug_export.datetime",
        _FixedDatetime,
    )

    main(["--id", "0031df9c", "--batch-id", "timestamped"])

    expected_root = EXPORT_BASE / "20260405T060708Z"
    output = capsys.readouterr().out
    assert f"batch_dir={expected_root / 'batches' / 'timestamped'}" in output
    assert (expected_root / "public" / "0031df9c" / "rendered_cot.md").is_file()


def _read_jsonl(path: Path) -> list[dict[str, object]]:
    return [json.loads(line) for line in path.read_text().splitlines()]


class _FixedDatetime:
    @staticmethod
    def now(_tz):
        from datetime import datetime

        return datetime(2026, 4, 5, 6, 7, 8)
