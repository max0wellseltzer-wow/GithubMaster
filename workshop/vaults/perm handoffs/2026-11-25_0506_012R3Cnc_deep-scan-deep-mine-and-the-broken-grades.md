# Handoff: deep scan, deep mine, and the grades that were broken on master (2026-11-25, cloud session 012R3Cnc)

Written in the vault on Max's word (he typed `/handoff`, which is not installed in cloud sessions, so it was
written by hand). It follows `2026-11-25_0221_012R3Cnc_skills-and-plugins-on-long-sessions.md`. It points; the
files hold the state.

## Start here

1. Branch `claude/sleepy-volta-v7j4by`, draft pull request 25 on `max0wellseltzer-wow/GithubMaster`, not merged
   (pull request 14, ticket 20 part 1, is merged). `git log origin/master..origin/claude/sleepy-volta-v7j4by`.
2. Read ticket 20 (`workshop/vaults/wayfinder/first-whole-preset/20-skills-on-long-sessions.md`), sections
   "Deep mine" and "Grades broken on master".
3. Work in a worktree; the commit gate now runs on commit (4 checks, about 2 minutes).

## Max's words this round (verbatim)

- "do all the work you have not done this session. Do a deep scan and a deep mine"
- "/handoff"

## Done

| What | Where | Proof |
|---|---|---|
| **Every grade that runs `--selftests` failed on master, whatever the answer.** A bench copy of a worktree was `git init`ed with nothing tracked; compact.probe's and index.hash's selftests read tracked files. From 2026-11-24 21:58 every wide row is WRONG (sonnet, which always passed it), all 30 rows of 21-syn too. Fixed: the copy is committed once | `workshop/bench/benchGHM.py` (exam, after `git init`) | `--refs` on wide-exam, wide-resume, e7 plain: fail as committed, pass with the reference |
| The wide reference patch no longer applied on master; rebuilt by hand-merging with master's `stale()` in `rent()` | `read-task/reference/wide-four.patch` | as above; long-cloud `--keep` OK |
| One keeper: `keep()` is now `refs()`; refs takes a `reference` patch list and grades later work in `then`; `same.txt` may name a patch in another folder. Twins removed: a second wide-four patch, e7's stale rent-csv patch | benchGHM.py; `e7-prompts/reference/same.txt`; `long-task/reference/` | selftests 101/101 |
| `tools.lean --more`: also denies 13 app tools no long-task turn called; start 17.8k to 15.5k tokens | `loadout/kits/tools/tools.lean/install.py`; arm `t20-tools-more` | probe twice; race running |
| Deep mine (ticket 20): 0 Skill, MCP or subagent calls in 816 turns; the start re-read every turn is about half the bill; caveman did not shorten output; 80% of file reads are Bash (`sed -n`, median 45 lines; only 28 whole `cat`s, so trim.shell would rarely act) | ticket 20 | the transcripts in `/tmp/exam-transcripts` (gone with the container) |
| Notes added to 21-syn and 21-preset: their WRONG verdicts were the grade, not the sessions | those tickets | dated 2026-11-25 |

Closed without runs: plugins with setup done (0 MCP calls in every plugin arm; setup cannot make Claude call a
tool it ignores). "The bench exits 0 when a preset's piece refuses": no longer true on `--exam` (exit 1, tested).

## Running when this was written (rows land in `workshop/bench/usage.txt`; commit them)

| Run | Arms | Sheet |
|---|---|---|
| tools cut race | `t20-tools-more` and `lean-long`, 3 runs each | long-cloud-exam.toml (new label: its `reference` line changed) |
| never-run presets | lean-deep, lean-lang, 8 `cross-*`, 6 `heir-*`, 1 run each | long-cloud-exam.toml |
| 21-syn on sonnet | lean-long, syn-focus-brief, syn-indra-receipts, syn-delta-brief, bare, 3 runs each | read-task/wide-resume-exam.toml |
| full bench | every pair, stacks, selftests; then `--map` (PIECES.md) | - |

To read them: group rows by `arm` for the sheet label, sum `cost_list_usd` per run (a run = phase 1 and the rows
after it), and compare by ticket 17's rule (every run under every run of the other side). Spent before this
round: $66.80 of Max's $250 cap; this round adds about $35-40.

## Open (from the deep scan; whose)

Session's: the great loadout (handoff 2026-11-24_2230, steps 1-5: take the skills apart one by one, a
`skills.finder`, connectors, the census map); a headroom task bare passes about 3 in 10; ticket 19 wave 2;
21-preset's to-dos (tools.unused on `--local`, graph_fresh in a folder of repos, rtk.base and trim.shell on the
same `cat`); 21-e1 follow-ups; ticket 21 wave 2; a second reader for cards 003-010; e7 `trip.toml` needs its
own reference (its grade wants the tripwire file too). Mine's evidence for the skills work: in bench tasks no
skill is ever invoked, so a skill race on the long task measures only listing cost.

Max's: lean-long's caveman and context7 (A/B/C/D, Claude's pick A); test caveman on replies he reads; push the
4,000+ skill library and merge brain PR 6; ticket 12 (start context); connectors to sign in; a start budget
number for `--startgate`.

## Traps this round paid for

- After master moves, run `--refs`/`--keep` before any paid run: master had broken every wide grade for hours.
- A grade that runs `--selftests` inherits every piece's selftest: a piece whose selftest needs the vault or
  tracked files breaks every task. The hidden folders (`hide`) are left out of each copy.
- A sheet's text sets its label; `reference` lines are in the text, so editing one splits the rows. `same.txt`
  (beside the sheet, not in it) points a question to another patch without changing the sheet.
- `nohup` runs do not notify the session; a background `while pgrep ...` loop does.
