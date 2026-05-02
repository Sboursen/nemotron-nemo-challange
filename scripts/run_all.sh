#!/usr/bin/env bash
# run_all.sh - Run the Pi nemotron-bit-reasoner extension on all example problems
# and compare results against gold answers.
#
# Usage:
#   cd references/tonghuikang
#   bash scripts/run_all.sh [version_number]
#
# Examples:
#   bash scripts/run_all.sh 3      # produces cot_v3.md for each problem
#   bash scripts/run_all.sh        # auto-increments from highest existing version

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
EXAMPLES_DIR="$REPO_ROOT/prompts/bit_manipulation_reasoners/examples"
PI_EXTENSION="$REPO_ROOT/.pi/extensions/nemotron-bit-reasoner/index.ts"
PI_TOOLS="$REPO_ROOT/scripts/pi_experiment_tools.py"

if [ ! -d "$EXAMPLES_DIR" ]; then
    echo "ERROR: Examples directory not found: $EXAMPLES_DIR" >&2
    exit 1
fi

# Color codes
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

pass=0
fail=0
error=0
total=0

echo "==============================================="
echo "  Nemotron Bit Reasoner - Batch Runner"
echo "==============================================="
echo ""

for problem_dir in "$EXAMPLES_DIR"/*/; do
    problem_id="$(basename "$problem_dir")"
    total=$((total + 1))

    # Determine version number
    if [ -n "${1:-}" ]; then
        version="$1"
    else
        # Auto-increment: find highest existing cot_v*.md
        highest=$(find "$problem_dir" -maxdepth 1 -name 'cot_v*.md' \
            | sed 's/.*cot_v\([0-9]*\)\.md/\1/' \
            | sort -rn | head -1)
        version=$(( ${highest:-0} + 1 ))
    fi

    output_file="$problem_dir/cot_v${version}.md"
    raw_json="$problem_dir/.cot_v${version}_raw.json"
    error_file="$problem_dir/error_v${version}.log"
    summary_file="$problem_dir/.cot_v${version}_summary.json"
    gold_file="$problem_dir/gold_answer.md"

    if [ ! -f "$gold_file" ]; then
        echo -e "${YELLOW}SKIP${NC} $problem_id - no gold_answer.md"
        continue
    fi

    gold_answer="$(tr -d '[:space:]' < "$gold_file")"

    echo -n "Running $problem_id (v${version})... "

    # Run Pi from the example directory with JSON mode to capture text deltas and tool events.
    pi_status=0
    (
        cd "$problem_dir"
        pi --mode json -p \
            --no-session \
            --no-context-files \
            --no-skills \
            --no-prompt-templates \
            --no-themes \
            --no-extensions \
            -e "$PI_EXTENSION" \
            --provider ollama \
            --model "ollama/nemotron-3-nano:30b-cloud" \
            --tools read,bit_ops \
            "Solve this using these two files only: problem_prompt.md v7_vocabulary.md" \
            > "$raw_json" 2> "$error_file"
    ) || pi_status=$?

    # Extract assistant text from Pi JSON events.
    if [ -f "$raw_json" ]; then
        uv run python "$PI_TOOLS" extract "$raw_json" > "$output_file" 2>/dev/null || true
    fi

    # Summarize contract, answer correctness, and visible grounding.
    boxed_answer=""
    contract_valid=0
    contract_reasons=()
    answer_correct=0
    visible_grounding_ok=0
    tool_calls=0
    thinking_events=0
    if [ -f "$output_file" ] && [ -f "$raw_json" ]; then
        pi_exit_args=()
        if [ "$pi_status" -eq 0 ]; then
            pi_exit_args=(--pi-exit-ok)
        fi

        uv run python "$PI_TOOLS" summarize \
            --raw-json "$raw_json" \
            --visible "$output_file" \
            --gold "$gold_file" \
            --summary-json "$summary_file" \
            --provider ollama \
            --model "ollama/nemotron-3-nano:30b-cloud" \
            --variant batch-run \
            --reasoning-effort-setting baseline \
            --request-patch-variant baseline \
            "${pi_exit_args[@]}"

        mapfile -t summary_lines < <(uv run python - "$summary_file" <<'PY'
from pathlib import Path
import json
import sys

summary = json.loads(Path(sys.argv[1]).read_text())
print(f"BOXED={summary['boxed_answer']}")
print(f"CONTRACT={1 if summary['visible_contract_ok'] else 0}")
print(f"ANSWER={1 if summary['answer_correct'] else 0}")
print(f"GROUNDING={1 if summary['visible_grounding_ok'] else 0}")
print(f"TOOL_CALLS={summary['bit_ops_call_count']}")
print(f"THINKING_EVENTS={summary['thinking_event_count']}")
for reason in summary['contract_reasons']:
    print(f"REASON={reason}")
for issue in summary['missing_tool_justifications']:
    print(f"GROUNDING_REASON={issue['reason']} ({issue['value']})")
PY
)

        for line in "${summary_lines[@]}"; do
            case "$line" in
                BOXED=*) boxed_answer="${line#BOXED=}" ;;
                CONTRACT=*) contract_valid="${line#CONTRACT=}" ;;
                ANSWER=*) answer_correct="${line#ANSWER=}" ;;
                GROUNDING=*) visible_grounding_ok="${line#GROUNDING=}" ;;
                TOOL_CALLS=*) tool_calls="${line#TOOL_CALLS=}" ;;
                THINKING_EVENTS=*) thinking_events="${line#THINKING_EVENTS=}" ;;
                REASON=*) contract_reasons+=("${line#REASON=}") ;;
                GROUNDING_REASON=*) contract_reasons+=("grounding: ${line#GROUNDING_REASON=}") ;;
            esac
        done
    fi

    if [ "$pi_status" -ne 0 ]; then
        echo -e "${RED}ERROR${NC} - pi exited with status $pi_status"
        error=$((error + 1))
    elif [ ! -f "$output_file" ]; then
        echo -e "${RED}ERROR${NC} - no extracted output"
        error=$((error + 1))
    elif [ "$contract_valid" != "1" ]; then
        printf -v contract_message '%s; ' "${contract_reasons[@]}"
        contract_message="${contract_message%; }"
        echo -e "${RED}ERROR${NC} - contract violation: ${contract_message}"
        error=$((error + 1))
    elif [ "$visible_grounding_ok" != "1" ]; then
        printf -v grounding_message '%s; ' "${contract_reasons[@]}"
        grounding_message="${grounding_message%; }"
        echo -e "${RED}FAIL${NC} - visible grounding failed: ${grounding_message}"
        fail=$((fail + 1))
    elif [ "$answer_correct" = "1" ]; then
        echo -e "${GREEN}PASS${NC} - $boxed_answer"
        pass=$((pass + 1))
    else
        echo -e "${RED}FAIL${NC} - got $boxed_answer, expected $gold_answer"
        fail=$((fail + 1))
    fi

    # Report output size
    if [ -f "$output_file" ]; then
        lines=$(wc -l < "$output_file")
        bytes=$(wc -c < "$output_file")
        echo "         Output: ${lines} lines, ${bytes} bytes"
        if [ "$lines" -gt 150 ]; then
            echo -e "         ${YELLOW}WARNING: output exceeds 150 lines${NC}"
        fi
    fi

    if [ -f "$summary_file" ]; then
        echo "         Tool calls: ${tool_calls} bit_ops invocations"
        echo "         Thinking events: ${thinking_events}"
    fi

    # Clean up transient analysis files.
    rm -f "$raw_json"
    rm -f "$summary_file"

    echo ""
done

echo "==============================================="
echo "  Results: ${pass}/${total} passed, ${fail} failed, ${error} errors"
echo "==============================================="

# Exit with nonzero if any failures
if [ "$fail" -gt 0 ] || [ "$error" -gt 0 ]; then
    exit 1
fi
