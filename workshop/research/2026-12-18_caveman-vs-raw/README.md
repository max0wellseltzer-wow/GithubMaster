# GHM raw against GHM with /caveman:caveman (2026-12-18)

Max's ask: "I need to see if GHMs raw is better then GHM with /caveman:caveman", "do new tests", "raw and from
scratch", "by ghm raw I of course mean the default preset we use for GHM sessions" (`spark-long`).

**Result: raw is better here. Caveman cost 30-40% more per session and bought nothing this test could see.**

## The test (new: no old sheet, harness or row is reused)

`python -B run.py --out <dir outside the repo> --runs 5` (add `--commit-ghm` for set 2; `--report` reprints tables).

Per run: `fixture/` (a small shop library with one failing test) becomes a fresh git repo, `ghm preset apply
spark-long` is run on it, and one open headless session (sonnet, tools on) gets six turns: a question about a
risk in the code, "fix the bug", "how do I run these tests on my Windows PC", "make reserve_all all or nothing
and add a test", "what did you change and what is still risky", "floats or whole cents?".
Arm `cave` is the same with `apps/caveman-plugin` loaded and `/caveman:caveman` typed first.
Scored by code (the fixture's tests and `hidden/` tests on what the session left) and by a sonnet judge blind to
the arm (14 must-say facts a session; numbered steps on the steps turn).

## Measured (5 sessions an arm in each set; rows in `measured/`)

| set | arm | $ a session (each run) | median $ | out tokens | reply words (6 replies) | facts | code checks |
|---|---|---|---|---|---|---|---|
| 1: GHM's files uncommitted | raw | 0.108 0.103 0.107 0.102 0.101 | 0.103 | 3,529 | 774 | 70/70 | 25/25 |
| 1 | cave | 0.143 0.144 0.140 0.150 0.147 | 0.144 (+40%) | 4,497 | 1,059 | 70/70 | 25/25 |
| 2: GHM's files committed | raw | 0.118 0.115 0.116 0.114 0.127 | 0.116 | 3,874 | 743 | 70/70 | 25/25 |
| 2 | cave | 0.153 0.135 0.157 0.151 0.148 | 0.151 (+30%) | 4,990 | 1,079 | 70/70 | 25/25 |

In both sets every raw run is under every cave run: a LOSS for caveman by the bench's verdict rule, not a TIE.

Where the extra goes:
- Typing `/caveman:caveman` costs about $0.03 a session (the skill's text joins the context and is re-read each
  turn). Without that turn caveman is still dearer in set 1 ($0.110-0.119 against $0.101-0.108) and about even
  to dearer in set 2 ($0.108-0.129 against $0.114-0.127).
- Its replies are longer, not shorter: about 40% more words. The steps turn doubles (about 890-1,040 output
  tokens against 410-490): the plugin turns "how do I" into nested guides under YOUR TURN. raw's Concise
  style already keeps replies short, so caveman has little left to cut.

## Limits

- One small Python task, one model (sonnet), six turns. A long talk-heavy session is not covered.
- Both arms scored full marks on every fact and check: the test cannot show a quality gain from caveman,
  only that none was needed here. Whether the longer step guides read better to Max is his to judge.
- Set 1's workspaces held GHM's files uncommitted, and GHM's hooks reported them as unsaved work in both arms;
  set 2 commits them. The verdict is the same in both.
