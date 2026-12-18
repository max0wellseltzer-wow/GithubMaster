#!/bin/bash
# run2.sh ARM REP: ARM o = leanp --oneshot, ARM e = leanp --edit (headless baseline); modify-an-existing-file task
# 2026-12-18 haiku 3v3: o 17/17 x3 $0.0014 .0019 .0023 (mean .0019, 1 call each); e 17/17 x3 $0.0014 .0018 .0025 (mean .0019)
L=/home/user/GithubMaster/.claude/worktrees/agent-a115451b10e253b7f/loadout/kits/limit/run/run.lean/leanp.py
B=/home/user/GithubMaster/.claude/worktrees/agent-a115451b10e253b7f/workshop/research/2026-12-18_burst-control/bench/task2
d=/tmp/bb2/run_$1_$2
rm -rf "$d"; mkdir -p "$d"; cp "$B/inv.py.txt" "$d/inv.py"; cp "$B/TASK.md" "$d/"
cd "$d" && git init -q && git add . && git commit -qm s
T="Do what TASK.md says."
if [ "$1" = o ]; then python -B "$L" --oneshot --check "python test_inv.py" "$T" TASK.md inv.py >"$d.out" 2>"$d.err"
else python -B "$L" --edit --cost --check "python test_inv.py" "$T" >"$d.out" 2>"$d.err"; fi
echo "$1 $2 score=$(python -I "$B/hidden.py" "$d" 2>/dev/null | tail -1) $(grep -o '\[leanp[^]]*' "$d.err" | tail -1)"
