# 2026-12-05: neural-lace ticket 03, the two strands left unmeasured

Live A/B sessions, haiku, `claude -p`, fresh `git clone --shared` per run (not a worktree: a worktree shares the
main checkout's Claude settings and its hooks), `.claude/` removed in both arms, read-only tools.
Run from anywhere: `python3 -B watch_ci_ab.py 5`, `python3 -B digest_ab.py 3`. Raw rows: the two `.jsonl` files.

## watch-ci (watch.ci SessionStart hook)

Before the sessions, the hook's `reason()` was run against GitHub on 12 real commits (6 newest cancelled runs, 6 newest failed):
3 cancelled-only commits: silent (right). 8 failed commits (one also had a cancel): every one was announced with the
WRONG cause, the warning "Node.js 20 is deprecated", which GitHub puts before the real failure annotation. Fixed in
`watch_ci.py`: warning and notice annotations are never the cause, and the failed Actions step is named
(`CI failed: checks (ubuntu-latest, python 3.13) (step every piece's own selftest): Process completed with exit code 1.`).
Rent: 0.4 s on a green or cancelled commit, 1.2-1.4 s on a red one (one more API call), once per session start.

Sessions on red commit 4aa3f472 asked for the failed job and step; 5 runs a side:

| arm | right | tokens per run | mean | turns |
|---|---|---|---|---|
| watch.ci on | 5/5 | 197k 177k 97k 121k 122k | 143k | 8 7 5 5 5 |
| off | 5/5 | 146k 121k 121k 120k 120k | 125k | 6 5 5 5 5 |

No saving: +14% tokens with the hook (p 0.84 that a saving this size or bigger is chance; i.e. no saving shown).
Asked directly, haiku re-checks CI with `gh` even when told the answer. Not measured: a session that is NOT asked
about CI, where the hook's line is the only way it learns the commit is red. That is the hook's real claim.

## usage-digest (`armsGHM.py --digest`, one line in the Survey prompt)

The same three questions about `workshop/bench/usage.txt`, with and without the Survey's line
("Run `python -B workshop/bench/armsGHM.py --digest` ... do not aggregate usage.txt by hand"); 3 runs a side each.

| question | on: right, mean tokens | off: right, mean tokens |
|---|---|---|
| arm with most rows | 3/3, 189k | 3/3, 87k |
| x-apex RIGHT rows | 2/3, 149k | 0/3, 87k |
| lean-bone cost sum | 3/3, 134k | 3/3, 115k |
| all | 8/9, 157k | 6/9, 97k |

The digest buys correctness, not tokens: the sessions without it answered 302 for x-apex every time (they dropped the
question's own row filter), the digest's numbers are filtered. It costs +63% tokens on these questions (the session runs
the digest, then checks it by hand anyway). By the bench's rule a WRONG run is a loss, never a saving, so the
digest is not cut; nor is it shown to save tokens.
