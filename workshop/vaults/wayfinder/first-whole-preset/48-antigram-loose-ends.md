type: result on the selftest's reach (planted bugs), no change to the matching (session g-anti, 2026-12-05)
status: done on branch g-anti, not pushed
files: `loadout/kits/remember/antigram/antigram.base/antigram.py` (bench verdict, selftest cases, one small CLI fix), this ticket

# 48 antigram loose ends: the survivors of tickets 40 and 41 judged, 0 of 0 no longer fails

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still
right, proven 5 v 5."

Why it serves the anchor: the hook stays on only if it is right, and it stays right only if its selftest fails when
it is broken. This ticket closes the holes the last two readings left open. THRESHOLD (0.38) and the matching are
unchanged: `--bench` on the frozen copy of 2026-12-04 prints the same pick and HALF B line before and after.

## Results
| Item | Before | After | Command |
|---|---|---|---|
| 1. Ticket 41's 7 surviving mutations (rebuilt from its words: 8 sites, SAME_ACT as 2) | 1 of 8 caught | 8 of 8 caught | `mut7.py` (below) |
| 2. `--bench` with no git lines | `0/0 (target under 1 in 10) FAIL`, pick None, exit 1 | `0/0 (target under 1 in 10) not judged`, pick 0.2, exit 0 | `antigram.py --bench inc.txt t` on 110 `ls` lines, one incident |
| 3. Bench with one incident held by the selftest | `max()` without default survives | caught (traceback) | `mut7.py`, mutation I3 |
| 4. `mutantsGHM.py antigram.base --sample 40` (seed 1) | 27 of 40 (68%), 13 survivors, 0 timeouts (rerun; the first run said 28 with 1 timeout, the same `--bench` site flipping) | 33 of 40 (82%): 32 by a failing selftest, 1 by timeout (the `--bench` transcripts site, which also fails on its own text when run to the end); 7 survivors, all judged equivalent or fixture | `python -B workshop/bench/mutantsGHM.py antigram.base --sample 40` |
| 4b. The 12 old survivors replanted by name | 0 of 12 caught | 5 caught, 7 judged not gaps | `mut7.py` |
| 5. Lines over 120 characters | 4 (123, 121, 133, 126) | 0 | `awk 'length > 120' antigram.py \| wc -l` |
| 6. Second reader's 12 planted bench bugs (`plant.py`) | 6 survived (P1, P5, P6, P7, P8, P10) | 2 survived, both equivalent (P8, P10) | `plant.py antigram.py` (scratchpad `skeptic/`) |
| Frozen bench, 68 files, 3167 commands | pick 0.38; B: 10/10, 0/1484, 0/27; first version 17/27 | the same, exit 0 both | `antigram.py --bench workshop/bench/incidents.txt scratchpad/ag/frozen` |
| Selftest time | 0.295 s | 0.80 to 0.92 s (3 runs, after the second reader's cases) | `time python -B antigram.py --selftest` |

`mut7.py` (scratchpad `anti/mut7.py`, not in the repo) plants 26 named mutations, one at a time, in a scratch copy and
runs `--selftest`: before 1 caught, 22 survived, 3 not applicable (sites that exist only in the new file); after 18
caught, 7 survived, 1 not applicable (the old curve site, gone).

## Item 1: ticket 41's seven, one by one
The second reader's exact mutations were not kept anywhere I found (not in the commit, the ticket or the scratchpad),
so each was rebuilt from the ticket's words.
- Heredoc not stripped in `pieces()`: new case `cat > notes.md <<'E'\necho "git commit -m probe"\nE\nls` must stay
  silent. Under the mutation the quoted string inside the heredoc is scored and matches. Caught.
- `$(` not split: new case `before_this_push=$(git push)` must match `git push`. Caught.
- Whole line not scored: already caught before this ticket, by ticket 40's bench case (`git push && ls folder .`).
  Now also held directly: a signature `git stash && git pull` must match its own line through `reply()`.
- df kept only at 5 or more: new case, a build over `abc xyz`, `abc qqq` must keep exactly `{abc: 2, "bc ": 2}`.
  Also catches the mutantsGHM survivor `c >= 2` -> `c > 2`.
- SAME_ACT without `probe`, SAME_ACT without `hc`, GIT_ACT without `reset`: new bench case on 8 lines (3 ordinary,
  an `hc` call, a `probe`, 3 git lines including `git -c x=y commit`); the counts must be 3 ordinary and 3 git.
  Each mutation gives (4, 3) or (3, 2). Caught.
- The pick rule (highest instead of lowest threshold that meets): caught by the no-git case of item 2, which needs
  the pick to be 0.2.
None was equivalent.

## Item 2: what 0 of 0 means
"Under 1 in 10" is a rate; with no git lines there is no rate, so the target is neither met nor failed. New
`verdict(k, total, target)` says PASS, FAIL or `not judged`; the HALF B line and the curve's pick both use it, and a
target not judged fails nothing (exit 0 if the judged targets pass). Unit cases: (0,0) not judged, (0,27) PASS,
(2,27) PASS, (1,10) FAIL (1 in 10 is not under 1 in 10), (3,27) FAIL. The curve's pick on half A now ignores a target
with nothing to judge, so with no git lines it picks the lowest threshold that meets the ordinary target (0.2 here).

## Item 4: the 12 survivors of the old draw, judged
| Survivor | Judgement | Now |
|---|---|---|
| `reply()`: `parts` default 0 -> 1 | equivalent: `build` always writes `parts`; an old file without it has no df either, and then both give equal weights (scores the same to 6 places for all 4 signatures on `git push --tags`) | survives |
| Frozen df fixtures `rd ` 18->19, `q -` 85->86, `de/` 801->802, ` -a` 134->135 | not code: test data. Each moves an edge score by under 0.0002 (e.g. 0.39968 -> 0.39984); none crosses 0.38 | survive |
| Curve `v >= t` -> `v > t` (half A ordinary) | real gap: no score sat exactly on a step | closed: the six counts now go through `hits()`, held by `hits([0.38, 0.37], 0.38) == 1` |
| `install.py`: `repo = Path(repo).resolve()` -> pass | equivalent for every caller here (all pass a Path; a relative one works the same while the folder is fixed). Outside this ticket's file | survives |
| `build`: df `c >= 2` -> `c > 2` | real gap | closed (item 1, df case) |
| `read_incidents`: `want` from parts[1] | equivalent: nothing reads `want` | survives |
| `main` build: `"-"` read as a folder (`True`) | equivalent unless a folder named `-` is in the working folder (ticket 40 judged the same) | survives |
| `simple()` length `>= 3` -> `> 3`; `pieces()` `>= 3` -> `>= 4` | real gap: a 3-letter part (`pwd`) was never scored | closed: signature `pwd` must match `cd /w && pwd` |

The new draw found 3 more, all closed: own recall `1 - 1e-9` -> `1 - 1.000000001` (new bench case: an incident `ls`
has no trigram, so "own recall 1/2 FAIL", exit 1); `main` build with the transcripts folder never read (`False`; the
hook's copy now runs `build` with a folder and must count 30 commands); `first_version` k 4 -> 5 (unit case: the 4
rarest of `abcdefgh` when `abc` is common are `bcd cde def efg`).

The eighth site of the new draw, `--bench` ignoring its transcripts argument (`if len(a) > 1` -> `if False`), was
counted caught only because it timed out reading the real `~/.claude/projects`; the first version of this table left it
out. It was a real gap, closed in "Second reader" below.

## Found on the way: a real bug, fixed (small, tested)
`--bench` computed `HERE.parents[4]` before reading its arguments, so a copy of the file less than 5 folders deep
(a hook in `/r/.claude/hooks/`, or any copy under `/tmp/x/`) crashed with IndexError even when both files were
given. Seen because the planted-bug runs in `/tmp` failed the unchanged selftest. Now the default is computed only
when no file is given, and the selftest runs `--bench` from the hook's copy in its temp folder. Also corrected: two
comments said `git add -A` scores 0.366; it scores 0.360 (`score()` over `REAL_DF`), still under 0.38.

## Second reader
A skeptic read the commit and planted bugs. Both findings reproduced with their own commands; both are fixed.
- **The 33 of 40 counted a timeout as caught.** The mutant `tr = Path(a[1]) if False else ...` (`--bench` reads
  `~/.claude/projects` instead of the folder it is given) passed the selftest when run alone with the real HOME
  (ANTIGRAM OK, exit 0), and with a HOME holding one small transcripts folder. Fixed in the selftest: the hook-copy
  `--bench` run must print `transcripts: 1 files, 30 shell commands,` and the command-line run `transcripts: 2 files,
  229 shell commands,`. After: that mutant fails with the real HOME (exit 1, 13.8 s to the end). mutantsGHM still
  times it out at the same site, so the 33 of 40 is 32 by a failing selftest plus 1 timeout that now also fails on its
  own text. The before is 27 of 40 on a rerun (13 survivors, that site among them), 28 when that site times out.
- **The exit ignoring the ordinary target, and HALF B's ordinary verdict against the git target, both survived.** The
  only ordinary-fail case (`ls folder`, 50 of 107) failed both targets. New case: incident `cat file42.txt -n` fires
  on 1 of 107 ordinary lines of half B, FAIL against 1 in 200, PASS against 1 in 10; git 0 of 3 PASS; must exit 1.
  Its curve row at 0.38 (`B 1/107`) is also required, which holds the curve's half B column (P7). And one more found
  in the reader's plant list: HALF B's git lines counted at a fixed 0.40 (P6) survived; new case: incident `git push
  origin master` scores 0.388 on `git push --tags origin`, so half B must say 2 of 3, not 1.
- Of the reader's 12 plants, 6 survived before (P1, P5, P6, P7, P8, P10), 2 after. P8 (`total < 1 and k == 0` for
  `not total`) is equivalent: total is a length and k is at most total. P10 (leave-one-out column with `>`) differs only
  when a leave-one-out score sits exactly on a curve step (0.20, 0.22, ... 0.60); it changes a printed column, no
  verdict. Judged equivalent for the verdicts, not closed.
- Unchanged by these: mut7 18 caught, 7 survived, 1 n/a; the frozen bench prints the same lines (exit 0); no line
  over 120.

## What is a result and what is a lead
- RESULT: each named mutation above fails the selftest after and passed it before (one run each; the selftest is
  deterministic, no clock or random input in the cases added).
- RESULT: the bench verdict for 0 of 0 and the one-incident run, each held by a planted bug.
- LEAD: 82% on mutantsGHM is one draw of 40 of 423 sites (seed 1), one of them a timeout. Other sites may hold other
  gaps.
- LEAD: the rebuilt ticket-41 mutations may not be the reader's exact ones.

## Weakest point
The `--bench` crash case is caught only when the system temp folder is shallow (`/tmp` here: the hook copy sits 4
folders deep). With a deep TMPDIR the selftest would pass the old code. The fix itself does not depend on it.

## Next decider
A full sweep, `python -B workshop/bench/mutantsGHM.py antigram.base --sample 0` (all 423 sites, about 6 minutes at
0.9 s each): every survivor judged as above. If none is a real gap, the selftest is done; else close it the same way.

## Not verified
- The second reader's exact 23 mutations (rebuilt from the ticket's description).
- A bench with zero shell incidents: `top()` still takes `max()` of no signatures and would stop; not tested, not fixed.
- The 7 remaining survivors were judged by reading and the one score check above, not by trying every input.
- The matching on real data beyond the frozen 2026-12-04 copy (unchanged code, so not rerun on live transcripts).
