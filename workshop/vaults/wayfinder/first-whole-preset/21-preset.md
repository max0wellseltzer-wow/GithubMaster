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

## Results

(after the runs)
