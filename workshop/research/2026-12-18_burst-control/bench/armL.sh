#!/bin/bash
# the shipped leanp --oneshot on the dur.py task
L=/home/user/GithubMaster/.claude/worktrees/burst-note/loadout/kits/limit/run/run.lean/leanp.py
for r in 1 2 3; do
d=/tmp/bb/run_L_$r
rm -rf "$d"; mkdir -p "$d"; cp /tmp/bb/spec.md "$d"/
(cd "$d" && python -B "$L" --oneshot --check "python test_dur.py" "Write dur.py and test_dur.py from spec.md." spec.md >"$d.out" 2>"$d.err")
echo "L $r score=$(python -I /tmp/bb/hidden.py "$d" 2>/dev/null | tail -1) $(grep -o '\[leanp oneshot.*' "$d.err")"
done
