#!/bin/sh
# Rows 22, 23, 24: baseline, replication with a null pair, the config variants never run. One run at a time; bench.py waits for 500 MB free.
# usage: sh queue4.sh <scratch path>. Restartable: bench.py skips what its log holds.
W="$1"
cd "$(dirname "$0")" || exit 1
# row 22: regress refuses under 700 MB free, so wait for it, an hour at most
i=0
while [ $i -lt 60 ]; do
  python -B regress.py --save-baseline > "$W.regress.log" 2>&1
  rc=$?
  [ $rc -ne 2 ] && break
  i=$((i + 1))
  sleep 60
done
echo "REGRESS exit $rc after $i waits"
# row 23: n=3, null pair, the fast real tasks
FAST=exec_stale_halt,exec_contract_mult,guard_crash_blocks,core_relief_next,forward_redteam
BENCH_SET=real BENCH_TASKS=$FAST python -B bench.py "$W.rep" ../evidence/bench_replicate.jsonl 3 sonnet-medium sonnet-medium+null sonnet-low sonnet-high sonnet-medium+lean-worker haiku-medium
echo REPLICATE-DONE
# row 24: item 4, easy set
python -B bench.py "$W.easy" ../evidence/bench.jsonl 1 opus-low sonnet-high+think4k sonnet-nothink sonnet-high+lean-worker
echo EASY-DONE
# row 24: item 3, hard set
BENCH_SET=hard python -B bench.py "$W.hard" ../evidence/bench_hard.jsonl 1 sonnet-medium+trim sonnet-medium+nointerleave sonnet-medium+think4k sonnet-nothink sonnet-high+lean-worker haiku-medium opus-medium+trim opus-medium+nointerleave
echo QUEUE4-DONE
