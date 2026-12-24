# 2026-12-05: neural-lace ticket 03, the two strands left unmeasured

Live A/B sessions, haiku, `claude -p`, fresh `git clone --shared` per run (not a worktree: a worktree shares the
main checkout's Claude settings and its hooks), `.claude/` removed in both arms, read-only tools.
Run from anywhere: `python3 -B watch_ci_ab.py 5`, `python3 -B digest_ab.py 3`. Raw rows: the two `.jsonl` files.

## watch-ci (watch.ci SessionStart hook)

Before the sessions, the hook was run against GitHub on 12 real commits (the 6 newest cancelled runs and the 6 newest
failed ones, 2026-12-05; `python3 -B cause_check.py`, output in `cause_check.txt`, old rule against new):
3 cancelled-only commits: silent (right). 9 commits with a failed job (3 of them from the cancelled list): the old rule
announced every one with the WRONG cause, the warning "Node.js 20 is deprecated", which GitHub puts before the real failure annotation. Fixed in
`watch_ci.py`: warning and notice annotations are never the cause, and the failed Actions step is named
(`CI failed: checks (ubuntu-latest, python 3.13) (step every piece's own selftest): Process completed with exit code 1.`).
Rent (`python3 -B hook_rent.py 4aa3f472caf8`, the hook as installed, in a clone): 1.4 s the first start on a red
commit, 0.1-0.2 s when silent; `reason()` alone took 0.4-0.7 s on green or cancelled commits and 1.1-1.3 s on red ones.

Sessions on red commit 4aa3f472 asked for the failed job and step; 5 runs a side:

| arm | right | tokens per run | mean | turns |
|---|---|---|---|---|
| watch.ci on | 5/5 | 197k 177k 97k 121k 122k | 143k | 8 7 5 5 5 |
| off | 5/5 | 146k 121k 121k 120k 120k | 125k | 6 5 5 5 5 |

No saving: +14% tokens with the hook (`odds.py`: p 0.17 that the hook costs this much more by chance, so the
extra is not shown either). The 'on' runs that took 7-8 turns were re-checking CI with `gh` after being told. Not measured: a session that is NOT asked
about CI, where the hook's line is the only way it learns the commit is red. That is the hook's real claim.

## usage-digest (`armsGHM.py --digest`, one line in the Survey prompt)

The same three questions about `workshop/bench/usage.txt`, with and without the Survey's line
("Run `python -B workshop/bench/armsGHM.py --digest` ... do not aggregate usage.txt by hand"); 3 runs a side each.

| question | on: right, mean tokens | off: right, mean tokens |
|---|---|---|
| arm with most rows | 3/3, 189k | 3/3, 87k |
| x-apex RIGHT rows | VOID | VOID |
| lean-bone cost sum | 3/3, 134k | 3/3, 115k |
| the two graded | 6/6, 161k | 6/6, 101k |

The x-apex question is void: 8 of its rows have `sheet: ""` (`odds.py` prints the two counts). The prompt said rows that "have a `sheet` field"
(302 RIGHT, what every 'off' run answered); the key and the digest count only a non-empty sheet (294). Both readings
are fair, so the question grades nothing. An independent review found this; the first write-up wrongly counted it as
the digest buying right answers (8/9 vs 6/9).

On the two questions that grade: same answers, +59% tokens with the digest line (`odds.py`: p 0.006 that the digest
costs this much more by chance). The session runs the digest, then checks it by hand anyway. On these questions the
digest loses. Not measured: a real Survey, where the agent aggregates many arms at once; the questions here are single
counts that `python -c` answers in one call.
