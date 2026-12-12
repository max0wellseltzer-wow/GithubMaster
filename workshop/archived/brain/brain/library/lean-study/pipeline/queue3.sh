#!/bin/sh
# After queue2: the guard's project check, then timed-out rows again (bench.py reruns rows with `error`), then the helper arms under a fresh log,
# because queue2's helper rows ended in a 72-character error around a lapsed login, carry `err` and not `error`, and so would be skipped.
W="$1"
cd "$(dirname "$0")" || exit 1
P="$(pwd)"
(cd ../../../../tv-guard && ./check.bat > "$W.guardcheck.log" 2>&1; echo "GUARD-CHECK exit $?")
cd "$P" || exit 1
BENCH_SET=real python -B bench.py "$W" ../evidence/bench_queue.jsonl 2 sonnet-medium+trim sonnet-medium
BENCH_SET=real BENCH_TASKS=exec_contract_mult,guard_crash_blocks,core_relief_next,screener_jumps,forward_redteam python -B bench.py "$W" ../evidence/bench_spawn.jsonl 1 sonnet-medium+spawn-general-purpose sonnet-medium+spawn-lean-worker
echo QUEUE3-DONE
