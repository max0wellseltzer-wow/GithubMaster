#!/bin/sh
# Second benchmark queue, one job at a time, logs to evidence/bench_queue.jsonl.
# trial 1 of sonnet-medium = the live build (the mod now holds trim); trial 1 of +trim = same-config null pair against trial 0 of the lab build.
W="$1"; L=../evidence/bench_queue.jsonl
cd "$(dirname "$0")" || exit 1
BENCH_SET=real python -B bench.py "$W" $L 2 sonnet-medium+trim
BENCH_SET=real python -B bench.py "$W" $L 2 sonnet-medium
BENCH_SET=real python -B bench.py "$W" $L 1 haiku-medium
BENCH_SET=real BENCH_TASKS=exec_contract_mult,guard_crash_blocks,core_relief_next,screener_jumps,forward_redteam python -B bench.py "$W" $L 1 sonnet-medium+spawn-general-purpose sonnet-medium+spawn-lean-worker
echo QUEUE2-DONE
