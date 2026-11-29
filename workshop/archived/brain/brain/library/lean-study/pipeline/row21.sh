#!/bin/sh
# Row 21, both arms: does a background helper cost hidden agent_summary calls, and does CLAUDE_CODE_FORK_SUBAGENT=0 stop them?
# Max runs this himself, since the classifier refuses a session launching it: ! sh brain/library/lean-study/pipeline/row21.sh
# About 5 minutes an arm. Each arm is a real claude; b24 stops itself under 300 MB free.
cd /c/Autotrade || exit 1
PYLIB=${B23_PYLIB:-C:/Users/Max/AppData/Local/Temp/claude/C--Autotrade/5a7400e9-09f7-4ae3-9473-441cb62c14f7/scratchpad/pylib}
WORK=${TEMP:-/tmp}/row21_work
OUT=brain/library/lean-study/evidence/b24_summaries.jsonl
for arm in default forkoff; do
  B23_PYLIB="$PYLIB" python -B brain/library/lean-study/pipeline/b24_summaries.py "$WORK" "$arm" "$OUT" || exit 1
done
echo "Results in $OUT. Tell Claude: row 21 is done."
