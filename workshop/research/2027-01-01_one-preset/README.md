# One preset for every session: evidence and brainstorm (2027-01-01)

Max, 2027-01-01: "you need to brain storm and imageneer quite a bit more before we start on the creative and really
important stackable stacking and preset crafting". So the ideas below are not built;
one draft preset is, at the end. No default has changed in the code.
Max, same day: "literally everything in the session must become a permanent workflow usable by ghm". The last section
is its first draft.

## Where usage went: this PC's transcripts, 16 days to 2027-01-01

2,360 requests, 152 transcript files. Weighted by assumed list prices, Opus 5 / Fable 10 / Sonnet 3 / Haiku 1 per
million input tokens; how the weekly meter itself weighs them is not known. Cloud sessions are not in these files.

| Finding | Share of spend |
|---|---|
| Writing the cache / reading it / output | 49% / 35% / 16% |
| Requests carrying over 100k of context | 58% |
| Cache rebuilt (idle 5-60 min 12.0, within 5 min 4.9, idle over 60 min 4.1) | 21% |
| One robot, `C:\ghm-agents` `agent-pr-lander`, 2026-12-29 and 30: 111 Opus requests, 5.3M tokens of 5-minute cache writes (writes alone) | about 12% |
| Helpers on small models | 1.1% |
| Ten biggest sessions | 71% |

The robot is probably most of the "idle 5-60 min" row: it is nearly all of the 5-minute cache writes. Not proven.
Median session start: 25,905 tokens.

## Cloud against local

- Official docs (claude-code-on-the-web): cloud sessions share rate limits with all other use of the account. No
  compute or hook charge was found on the page. That is "not found", not "there is none".
- Official docs (costs): moving work into hooks is listed as a way to spend less. What a hook prints into context costs.
- No measured winner. The race is frozen and unrun in worktree `sharp-bun-725829`, `scratch/race/FROZEN.md`.

## Presets

| Preset | Evidence |
|---|---|
| `keel` (the default in code) | measured 0.536x bare on headroom (haiku, 6 runs, all right), before its repairs of 2026-12-24 and not run again since. Three-session exam, 8 paired rounds: mean 8.75 of 9 at $0.0229 a task, against bone-ledger's 8.12 at $0.0285. No runs on long-cloud, recall or hard-cloud |
| `evo-g2`, best whole-bench one of the five bred on 2026-12-31 | predicted 0.57x bare; never run as a whole |
| `evo-long-cloud` | predicted 0.80x; aims at an exam keel has never sat |

## Rules on trial (330 refusals, 344 forced extra turns, same 16 days)

Counts only. Whether each refusal was right has not been judged. Rows come from GHM, deck, brain and plugins alike;
Autotrade's own `tv-guard` (21 refusals of discarded changes) is left alone.

| Rule | Count | Suspicion |
|---|---|---|
| Protected-file stop: a guarded file changed while the session was open, "by this session, another session or Max" | 77 forced turns | the top one; can stop a session for somebody else's edit. Keep the protection, name only this session's edits |
| `review.diff`: an independent review before ending | 53 forced turns | found real gaps in this page; too dear for small text changes |
| `escape-proof`, run from several copies | about 123 refusals | the biggest single source of retries |
| `lift.decider`, a Falsifier line on every prompt | 39 forced turns | its reminder comes even when nothing is being changed |
| layout guard, "cannot read the path" | 24 | refuses ordinary variables |
| uncommitted-changes stop | at least 28 | pushes toward commits nobody asked for |
| `deep.check` | 17 | reports its own timeout as a fault |
| keel: skills, web and helpers off by default; `config/tools-kept.txt` gives one back two starts later | every keel session | contradicts what Max now wants |
| Superpowers and Vercel start texts | about 8 KB and 13 KB a start | carried in sessions that use neither |

Not on trial: what protects secrets, deletions, git history, real money and Max's own files.

## Ideas, each with its attack

1. **Harbor.** GitHub merges; Claude wakes only for a red check or a conflict. Needs required checks, or it merges
   broken work. Auto-merge is off on the repo today.
2. **Tide.** Was: hand off near 100k. Corrected the same day: compact.window's replay of Max's sessions found
   compacting at 160,000 up to 10.9 points worse than at 300,000, and idle rebuilds 10.4% of all cost. So: a late mark
   and idle compaction on. This PC's user settings have 150,000 and idle compaction off.
3. **Ladder** (from Ember). Small model first, tests judge, climb on failure. The ember repo's own README claims
   26.8x-38.6x on 4 exams. Wastes the first try on hard work, and needs tests.
4. **Library.** About 22 skills on a shelf, one router line in context, a skill's text at its moment. Fails if the
   router misses.
5. **Mites** (from Ember). Learned routes, prompt words to file, run by code. Misroute as code moves.
6. **Rule court.** Every rule keeps a score of right and needless refusals. Someone must judge "needless" honestly.
7. **Night shift.** Code alone refreshes maps, notes and scores while nobody works.
8. **Garden.** Bred presets challenge the default in scheduled bouts; a winner needs runs, which cost.
9. **Wonder.** One odd, relevant idea at a natural break, never mid-task. Pure cost if ignored, so it is counted.

## Unmerged branches and sister repos

24 of 132 unmerged branches were opened, 108 judged by title only. The useful ones reached master the same day: #647
(byte ceiling), #652 (maps that answer at five moments and renew themselves), #694, #715. Still open: #705, #720, #723.

Sister repos, by a helper's reading of their pages; no number below was checked again here:

| Find | Number, and its limit | Use |
|---|---|---|
| ember, test-gated Haiku to Opus ladder | 14 to 39x cheaper than plain Opus on 4 small exams, 3 runs each; bare Haiku alone 30 to 36x; one exam a loss (2 of 3 right) | opt-in trial, headless Python only |
| deck, fresh start for long sessions | 48% of input cost on 33 sessions, method not read | check the method first |
| forge, `gate.still` (no repeat send-back) | 57% less, run not read | check its branch, then take |
| deck `bench/tri/` | false savings cut from 5-7% to 1.3-1.7% | for the bench, not the preset |
| longhaul | no result found; it prices each piece from real transcripts | to judge keel-harbor after the race |

No saving measured in a cloud session was found. Not looked at: most sister-repo code, older GHM backups on C:, and
cloud sessions' own transcripts (listing them is denied in settings).

## The workflow, first draft

1. Spend by cause, from transcripts. 2. Official docs for what is charged. 3. Live sessions on the same question, so
nothing is built twice. 4. Presets by measured, then predicted. 5. Count every rule's refusals. 6. Ideas, then attack
them. 7. The owner picks. 8. Build, bench, and only then change the default.

Learned doing it: one commit at a time on a 4 GB PC (three at once ran for hours; one alone hit the gate's one-hour
limit at the default 8 selftests side by side; `GHM_SELFTEST_JOBS` lowers that). Fetch master again before a long merge:
the branches wanted here had landed by the time the first merge's checks ended. Check the commit email before the first
commit, not at the push.

## Draft one: `keel-harbor` (`loadout/presets/experiments/drafts/keel-harbor.json`), and the fault it found

keel, plus web search, 22 skills on disk named by one line, and merges by background script. Installed in a throwaway
repo it wires up: web tools on, Skill and Agent off, 1h cache, window 333,000, idle compaction on. No model has run it.

Fault, in plain `keel` too: a preset's steps (`.claude/preset.md`) are shown only to the session that installs it
(`everywhereGHM.py` `hook_output`) or by `fractal.base`, which keel leaves out. With keel applied to a throwaway repo,
none of its five SessionStart hooks printed the steps. So later sessions run keel's hooks and limits without its words,
and the first draft's shelf and merge lines never arrived. Not known: whether the sessions keel was measured on saw the steps.

Fixed in the draft the same day, not in plain keel: `start.layers --with steps,shelf` shows the steps at every start and
names the skills that are on the machine (2.4 KB of start text here, all 22 found). A container without the brain repo
beside it lacks most of them and is told so.

## Rolled out, 2027-01-01

Max: "every new session and most old sessions must have the new default preset applied at your will". So a PC
turns it on with `everywhereGHM.py on keel-harbor`. The default in the code, which the cloud follows, stays keel: checkupGHM
faults a default no bench rows prove, and that rule is Max's (2026-12-18). Its saving is not known. What it costs over keel: about 2 KB of start text, and the web tools' definitions (about
1,000 tokens a request) that keel leaves out. Undo: `everywhereGHM.py on`. It takes
out keel-harbor's hooks and style and puts keel's web block back. A web block in a repo's shared `.claude/settings.json`
(brain has one) is the repo's own and stays. A PC on the default moves a keel-harbor folder back to keel, so switch on each PC.

Added the same day, from PR 735's tournament (long-cloud-exam, sonnet, 5 runs a preset): `skills.skeleton`. With it
spark-savers-core went from $1.06 to $0.80 and spark-savers from $1.18 to $0.87, each 50 of 50 right both ways. Whether
it saves as much on top of keel is not measured. Race next on that exam: keel-harbor, keel, spark-savers-max.

Found on the way: this PC's GHM copy (`~/.githubmaster/home`) dated from 2026-12-26, and brain and deck still recorded
`sure-quality` and `frugal`. Folders on `spark-long` (GithubMaster itself) keep it: that is a choice made there.

Changed with it: `review.diff` asks from 80 written lines, not 20 (28 of its 65 real asks were for fewer than 80;
that count was made apart from the 53 forced turns above, and why they differ was not traced). What
the higher mark misses has not been measured.
