#!/bin/bash
# run3.sh ARM(O|L) REP: task 2. O = leanp --oneshot, L = live --edit --job
L=/home/user/GithubMaster/loadout/kits/limit/run/run.lean/leanp.py
B=/home/user/GithubMaster/workshop/research/2026-12-18_burst-control/bench
d=/tmp/bb3/run_$1_$2; rm -rf "$d"; python -B $B/mk3.py "$d"; cd "$d"
if [ $1 = O ]; then python -B "$L" --oneshot --check "python test_tally.py" "Do what spec3.md says in tally.py." spec3.md tally.py test_tally.py >"$d.out" 2>"$d.err"
else printf 'Do what spec3.md says in tally.py; run python test_tally.py.\n' > /tmp/bb3/job.txt; python -B "$L" --edit --cost --job /tmp/bb3/job.txt >"$d.out" 2>"$d.err"; fi
echo "$1 $2 score=$(python -I $B/hidden3.py "$d" 2>/dev/null | tail -1) $(grep -o '\[leanp.*' "$d.err" | tail -1)"
