#!/usr/bin/env bash
# Every measurement for the report, into one log. Run after scripts/lab_setup.sh.
#   bash scripts/run_experiments.sh                 (writes logs/lab_full.jsonl)
#   bash scripts/run_experiments.sh logs/final.jsonl
# The log is only appended to. Use a new file name for a new set of runs and never edit it.
set -euo pipefail
cd "$(dirname "$0")/.."
LOG="${1:-logs/lab_full.jsonl}"
SECOND_MODEL="${SECOND_MODEL:-llama3.1:8b}"
CASES=eval/cases

if [ -e "$LOG" ]; then echo "$LOG already exists; give a new file name." >&2; exit 1; fi
curl -sf "${OLLAMA_URL:-http://127.0.0.1:11434}/api/version" >/dev/null || { echo "Ollama is not running: bash scripts/lab_setup.sh" >&2; exit 1; }
ollama pull "$SECOND_MODEL"

run() { python -m eval.runner --log "$LOG" "$@"; }

echo "== Main system and baseline (Tasks 3, 7)"
run --label main --repeat 3
run --label baseline --agent baseline --repeat 3
echo "== Prompting (Task 2)"
SERVICEMATE_PROMPT=v1 run --label prompt-v1
SERVICEMATE_PROMPT=v2 run --label prompt-v2
SERVICEMATE_PROMPT=v3 run --label prompt-v3
SERVICEMATE_PROMPT=v4_fewshot run --label prompt-fewshot
echo "== Temperature (Task 2(d))"
for t in 0.3 0.7; do
  run --label "temp-$t" --temperature "$t" --repeat 3 --cases $CASES/tools_react.jsonl $CASES/understanding.jsonl
done
echo "== Recovery from damaged outputs (Task 2(c))"
for mode in prose truncated bad_action; do
  run --label "recover-$mode" --corrupt "$mode" --cases $CASES/tools_react.jsonl $CASES/understanding.jsonl
done
echo "== Second model (Task 5(a))"
run --label model-2 --model "$SECOND_MODEL" --repeat 3
echo "== Optimisation: full against short tool descriptions (Task 5(b))"
SERVICEMATE_COMPACT_TOOLS=0 run --label full-tools --repeat 3
echo "== Own improvement switched off (Task 6)"
SERVICEMATE_FINISH_AFTER_CHANGE=0 run --label no-early-finish --repeat 3
echo "== Memory (Task 4)"
SERVICEMATE_SHORT_TERM=window run --label short-window
SERVICEMATE_MEMORY=append run --label memory-append --cases $CASES/memory.jsonl
python -m eval.experiments --log "$LOG"

echo "== Summary"
python -m eval.summarize "$LOG" | tee "${LOG%.jsonl}_summary.md"
python -m eval.cost "$LOG" full-tools main | tee -a "${LOG%.jsonl}_summary.md"
echo
echo "Download $LOG and ${LOG%.jsonl}_summary.md before ending the session."
