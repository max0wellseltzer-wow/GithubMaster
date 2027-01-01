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
The pieces both sets ran on: spark-long as commit 68768d7b has it, which holds these rows and was made two minutes after
the last run. The later tables ran on pieces still being written that day, so they carry no stamp.

pieces_sha: spark-long 685deeffa1b6

Where the extra goes:
- Typing `/caveman:caveman` costs about $0.03 a session (the skill's text joins the context and is re-read each
  turn). Without that turn caveman is still dearer in set 1 ($0.110-0.119 against $0.101-0.108) and about even
  to dearer in set 2 ($0.108-0.129 against $0.114-0.127).
- Its replies are longer, not shorter: about 40% more words. The steps turn doubles (about 890-1,040 output
  tokens against 410-490): the plugin turns "how do I" into nested guides under YOUR TURN. raw's Concise
  style already keeps replies short, so caveman has little left to cut.

## What of caveman is worth keeping (Max: "find something useful from caveman to add to ghm")

Three more tests, same day, same method (sonnet, 5 sessions an arm unless said, judge blind to the arm).

| test | arm | $ a session, median | vs raw | reply words | facts | verdict |
|---|---|---|---|---|---|---|
| helpers (`helpers.py`: 3 helpers survey 3 modules, 5 follow-ups) | raw | 0.226 | - | - | 65/65 | - |
| | raw + caveman.sub | 0.236 | +4% | - | 64/65 | TIE: reports no shorter (10,881 characters against 10,164) |
| talk (`talk.py`: ten questions, nothing to build) | raw (10 runs) | 0.107 | - | 1,188 | 236/240 | - |
| | raw + caveman.core --style terse | 0.107 | 0% | 1,061 | 118/120 | TIE |
| | raw + third-party plugin, ultracave | 0.110 | +3% | 649 | 120/120 | TIE on cost; half the words |
| | raw + caveman.core --style tight | 0.094 | -12% | 678 | 119/120 | WINS: 0.091-0.098, each under each raw run (0.102-0.120) |
| build (`run.py --only raw,tight --commit-ghm`) | raw | 0.111 | - | 732 | 70/70 | - |
| | raw + caveman.core --style tight | 0.108 | -3% | 547 | 70/70 | TIE; code checks 25/25 in both |

Reading:
- The plugin's ultracave rules do halve what a person must read with no fact lost. Its saving is eaten by its
  own weight: 2,741 characters at the start and 509 more on every prompt.
- `tight` is those rules cut to what did the work (two bad/good pairs, "then cut again", the never-cut list, and
  full numbered steps when the person must act), 858 characters, once at session start, nothing per prompt.
  It keeps the cut in words and turns it into money on talk; on build work it changes nothing that was measured.
- The steps guides caveman@githubmaster writes are not more complete for a beginner: six finer facts (the PATH
  box, getting the files, opening a terminal there, what success looks like, `python` not found, checking the
  install) marked on the 20 steps replies of sets 1 and 2 gave 56/60 against raw's 53/60, for twice the tokens.

## After tight went into spark-long (same day)

| test | arm | $ a session, median | vs raw | reply words | verdict |
|---|---|---|---|---|---|
| 30 turns (`long.py`, 3 sessions an arm) | raw | 0.252 | - | 1,121 / 797 / 1,469 by third | - |
| | tight, first wording | 0.205 | -18% | 685 / 366 / 814 | WINS: 0.194-0.212, each under each raw run (0.250-0.267); the rule does not fade |
| talk on haiku (`talk.py --model haiku`) | raw | 0.008 | - | 977 | - |
| | tight, first wording | 0.008 | +4% | 801 | TIE on cost; facts 118/120 against 119/120 |
| talk, sonnet, steps clause strengthened | raw | 0.109 | - | 1,163 | - |
| | tight, kept wording | 0.103 | -5% | 816 | TIE on cost (0.094-0.109 against 0.101-0.112); facts 117/120 in both |

Why the wording changed: six finer beginner facts marked on the "how do I run this on Windows" reply. The first
wording said 18 of 30 against raw's 49 of 60 (it dropped how to open a terminal in the folder and how to check the
install). The kept wording ("the person must act or asks how: these rules stop ...") said 24 of 24 judged (one
reply's judge call failed) against raw's 23 of 30, with a steps reply of 206 words against 149. On the nine other
questions the two wordings give the same reply lengths, so the 30-turn and haiku rows should carry over; they were
not run again. What the kept wording is proven to buy is reading (30% fewer words, facts and steps kept); the
money is 5% on ten questions, inside run-to-run spread.

Two runs before these are void and not kept: once the piece was in spark-long, `ghm preset apply spark-long` gave
it to the raw arm too. The harness now applies raw as spark-long without caveman.core and refuses a workspace
whose hook does not match its arm.

Also fixed on the way (they held master's checkup red, not caused here): stacks `full` and `max` read `drops`
because graphify.base+map folds graph_fresh's start hook into graph_map's; `stack deck` read `needs-deck` wherever
Deck is not installed. benchGHM now counts the first as carried and gives the second a stand-in program.

## What went into GithubMaster

- `loadout/kits/shrink/caveman/cave_line.py`: the style `tight`. `spark-long` now holds `caveman.core --style tight`.
  The `talk` stack holds it too, in place of the caveman plugin that measured a loss.
- `loadout/doctorGHM.py`: a start in a folder whose `.claude/` git has never seen is told to commit the installed
  pieces, not that another session may be writing there.
- `loadout/presets/presetGHM.py`: `apply` ends with the commit command when the repo has uncommitted files. A
  preset's own files, left uncommitted, made every session of set 1 start with "this folder already holds
  uncommitted work" and a save-point line on every prompt.
- The measured lines of caveman.core, caveman.sub and `apps/caveman-plugin/README.md`.

## Limits

- One small Python library, one model (sonnet), sessions of six to ten turns. tight's win is 5 runs against 10
  on one question sheet; a session of 50 turns or more is not covered.
- Helpers were kept in the foreground (`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`) so a turn ends with their reports.
- Both arms scored full marks on every fact and check: the test cannot show a quality gain from caveman,
  only that none was needed here. Whether the longer step guides read better to Max is his to judge.
- Set 1's workspaces held GHM's files uncommitted, and GHM's hooks reported them as unsaved work in both arms;
  set 2 commits them. The verdict is the same in both.
