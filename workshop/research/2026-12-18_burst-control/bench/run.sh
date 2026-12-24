#!/bin/bash
# run.sh ARM REP: a fresh repo, the job, the hidden score, the cost lines
L=/home/user/GithubMaster/.claude/worktrees/burst-note/loadout/kits/limit/run/run.lean/leanp.py
d=/tmp/bb/run_$1_$2
rm -rf "$d"; mkdir -p "$d"; cp /tmp/bb/spec.md "$d"/
cd "$d" && git init -q && git add . && git commit -qm s
python -B "$L" --edit --cost --job /tmp/bb/job_$1.txt >"$d.out" 2>"$d.err"
echo "$1 $2 score=$(python -I /tmp/bb/hidden.py "$d" 2>/dev/null | tail -1) $(grep -o '\[leanp \$[0-9.]*' "$d.err")"
grep '^\[burst' "$d.err" | sed "s/^/   /"
