---
name: save-gate
description: "Verdict on finished work: SAVE, MERGE, LOOP AGAIN or DROP, by a checklist with evidence. Use when a work loop ends, before a commit or PR, or asked 'is it ready'."
---

# Save gate: good enough to keep?

One checklist, the same every time, with evidence on every line. It ends in one verdict. It never merges:
MERGE means ready for the owner, who merges.

## The checklist

Fill each line with OK, NO, or N/A, and the evidence (a command and its output, a file and line). A line
with no evidence is NO.

```
SAVE GATE: <the work, one line>
1. tests:     <the test command> -> <its last lines>                          OK/NO
2. gate:      <the repo's gate, e.g. python -B workshop/bench/verifyGHM.py> -> <VERIFY OK or the failure>   OK/NO
3. first-hand: <path to LANDED.md> exists, and its "one change" is done or named below   OK/NO
4. no bloat:  +<added> -<removed> lines; each new file, option or flag was needed: <why, one line each>   OK/NO
5. asks:      every ask of the owner DONE: <the list, or the ask-ledger file>   OK/NO
6. risks:     <what could break, and who would notice>                         OK/NO (NO only if unnamed)
7. leftovers: no temp files, stray processes, or debug prints of this work left (`git status --short`)   OK/NO
VERDICT: SAVE | MERGE | LOOP AGAIN | DROP
WHY: <one line>
EXIT: pass | fail | drop
```

## The verdict

- **SAVE** (exit pass): lines 1 to 7 OK. Commit it, if the owner's rules allow commits here.
- **MERGE** (exit pass): SAVE, and the work is whole: nothing left on the ask list, docs and contract match.
  Mark it ready for the owner; never merge or push to the main branch yourself.
- **LOOP AGAIN** (exit fail): any NO that one more round can fix. Name the one thing the next round must fix.
- **DROP** (exit drop): the approach is wrong, or the cost is past its worth. Say what was learned, so it
  is not tried again blind; undo the change, or keep it on a branch, as the owner's rules say.

The last line of the reply is `EXIT: <pass|fail|drop>`: the flow runner reads it (`flow.py done --exit ...`,
or `drive` from the reply).

## Rules

- Run the commands now; do not copy results from earlier in the session. Code changed since then.
- Never grade by exit code alone: read the output. A gate that printed a failure and exited 0 is NO.
- Bloat is a NO even when everything passes: a new file, option or flag the goal did not need.
- Two LOOP AGAIN verdicts for the same reason in a row: say so; the next one should be DROP or a new approach.

## When

Decide if the work is good enough to SAVE (commit), MERGE (ready for the owner), LOOP AGAIN, or DROP, by a fixed checklist with evidence on every line; prints one verdict and the exit a flow reads (pass, fail, drop). Use at the end of a work loop, before a commit or a pull request, or when the user asks if it is ready.
