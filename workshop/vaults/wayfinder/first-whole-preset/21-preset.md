# 21-preset: ultra-cloud, the ultracode cloud preset, against lean-long and bare

## Question (falsifiable)

On the wide task (`read-task/wide-exam.toml`, sonnet, cloud), does `ultra-cloud` (lean-long's pieces + compact.indra,
packet.delta, packet.receipts, trim.diff, trim.shell, trim.quiet, tools.unused; main loop at high effort, helpers on
the same model at medium) cost no more than `lean-long` while staying right, and less than `bare`?

## Pre-registered (written 2026-11-24, before any bench run)

- Expected: ultra-cloud costs MORE than lean-long, +5% to +20% on the median, all right. Why: high effort on the main
  loop adds thinking/output tokens; the seven added pieces mostly act on long sessions (compaction, /clear, re-reads
  of changed files, whole-file `cat`) that the wide task barely has, and none acts at start except packet.delta and
  packet.receipts (about 1,100 bytes). Still expected under bare (lean-long's -24% to -29% carries most of it).
- Tripwire (planted truth, a known effect): lean-long under bare. Tickets 17 (-29%, one run) and 20 (-24%, every
  run under every bare run) measured it. If this batch does not show lean-long's median under bare's, the measure is
  VOID for the ultra-cloud comparison too.
- Noise: no E0.txt was written; bare's own 3 runs give the bare-vs-bare spread.
- Verdict rule (ticket 17's): SAVES only if every run is under every run of the other arm; ranges that overlap: TIE.
- Ruin: any run not RIGHT is a ruin for that arm.
- Also read from the rows: `models` (no haiku may appear in ultra-cloud's rows), output and thinking tokens (effort).

## Checks done before the bench (2026-11-24)

| check | result |
|---|---|
| `presetGHM.py --selftest` | PRESETS OK (42 presets) |
| `apply ultra-cloud <fresh clone of GithubMaster> --local` | exit 0, 19 pieces, 20 files carried; `git status --porcelain` empty |
| `apply ultra-cloud <folder holding GithubMaster + brain> --local` | exit 0, 20 files carried; git status empty in the folder and in both repos |
| live haiku session in that folder (`claude -p`, `--setting-sources project,local`, $0.005) | hooks fired: SessionStart 7, PreToolUse 6, PostToolUse 9, Stop 3, all exit 0; git status still empty everywhere |

Seen in that live session, not mine to fix (to-do):
- rtk.base rewrote `cat <file>` to `rtk read <file>`, so trim.shell never saw a `cat`; trim.pointer cut the output.
  On one workspace the two overlap and rtk wins the PreToolUse race.
- rtk_guard says "RTK WAS NOT CHECKED: .claude/settings.json does not parse" after a --local apply: there is no
  settings.json (everything is in settings.local.json). A false alarm, lean-long has it too.
- graph_fresh: "graphify stopped with exit code 1" in a folder of repos.
- tools.unused cuts nothing on a --local apply or a bench copy: the stage has no transcripts (`0 sessions read; cut 0`),
  and plan() returns before `--start` when no session is found. In the preset, judged as a no-op there.
- `CLAUDE_CODE_SUBAGENT_MODEL=inherit` + FORCE: one sonnet session told to use Explore showed only sonnet in
  modelUsage ($0.207); the control without the env showed only sonnet too ($0.194). Not distinguishable on this CLI;
  the bench rows' `models` are the check.

## Results (2026-11-24; sonnet, wide-four, 3 runs an arm, 3 batches in parallel with arm order rotated; usage.txt rows 130-138)

| arm | right | $ runs | $ median | vs bare | cache written | cache read | out | thinking | turns | compactions |
|---|---|---|---|---|---|---|---|---|---|---|
| `lean-long` | 0/3 (grader void) | 0.386 0.346 0.309 | 0.346 | -29% | 39,118 | 706,350 | 9,929 | 1,514 | 20 | 0 |
| `bare` | 0/3 (grader void) | 0.571 0.491 0.481 | 0.491 | 0 | 56,330 | 1,058,200 | 14,303 | 1,400 | 22 | 1 |
| `ultra-cloud` | 0/3 (grader void) | 0.793 0.658 0.718 | 0.718 | +46% | 82,809 | 1,338,743 | 23,769 | 3,838 | 46 | 1 |

(token columns: the median run's row.) No haiku in any row's `models`.

- Tripwire: lean-long under bare, every run under every bare run (-29%, as ticket 17's -29%): the cost measure is armed.
- RUIN: VOID. All 9 runs WRONG, because the grader cannot pass in a bench copy on this branch: the hidden test needs
  `benchGHM.py --selftests` to pass, and recall.sugram's selftest copies
  `workshop/vaults/wayfinder/first-whole-preset/18-the-stackable-brief.md`, which every copy hides. The reference
  patch (presetGHM.py hunk merged by hand) passes with the vault present and fails without it. Not these arms' work.
  (2026-11-25: a second cause, found later: a bench copy of a worktree had no tracked files, so compact.probe's and
  index.hash's selftests failed too. Fixed in the bench; see ticket 20, "Grades broken on master".)
- Verdict, cost only: ultra-cloud COSTS: +107% on lean-long, +46% on bare, every run above every bare run.
  WHERE: twice the turns (38-47 against 20-23), output x2.4, thinking x2.5, cache read x1.9. That is the main loop's
  high effort (more turns and thinking); the added pieces start no extra work on a short task. Expectation (+5% to
  +20%) was wrong by a factor of five.
- Spend: $5.16 list (9 runs $4.75, subagent-model probes $0.40, live haiku $0.005, tools.unused probe $0.002).

Next: separate the levers (ultra-cloud at medium effort, and lean-long + high effort only); fix recall.sugram's
selftest so the wide task grades again; tools.unused fed the real repo's transcripts in apply_local; rtk.base vs
trim.shell on `cat`; rtk_guard's false "settings.json does not parse" after --local.
