type: result (wave 4, second half, of ticket 19's primary set: cards 45, 56, 63, 64, 81, 82, 88)
status: open (7 cards classed; 1 built, 2 selftests made harder, 1 bench measure added; 3 OPEN with a named decider; no paid run spent)
files: `loadout/kits/remember/memory/memory.cloud/` (new), `loadout/kits/shrink/trim/trim.diff/` (selftest, `--real`), `loadout/kits/test/lift/lift.changed/` (selftest), `workshop/bench/repeatsGHM.py` (new)

# 34: cards wave 4b

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

No card in this wave cuts billed tokens by a measured amount against bare. None was run 5 v 5. Paid spend: $0.00 (no `claude -p` run; `ANTHROPIC_API_KEY` is not set). Every number below comes from a command run in this session (the command is named), or is quoted with its file. Form is ticket 24's.

## The seven cards
State before = ticket 19 "Built so far" and the page named. Receipt = the real-data check run for this card, in this session.

| Card | Name | State before | Bin now | Piece or why not | Receipt (real data, this session) |
|---|---|---|---|---|---|
| 45 | `recall.edges` | not built (ticket 19: experiment 03 "no support") | OPEN-WITH-DECIDER | not built. Experiment 03 (`19-small-experiments.md`, row 03) put the answer passage in a 20-passage context, haiku, n=10 a cell: both ends 2/10, first 1/10, last 5/10, middle 3/10, 11/40 overall: not separable. `recall.focus` never builds a 20-passage context | `focus.build` (the packer on `workshop/vaults/languages/longrun.md`) over the `perm handoffs` vault (909 sections), budget 1,000, on the 6 real prompts of 8 to 40 words in this machine's transcripts: 2 contexts held 2 passages, 2 held 3, 2 held 4. A lead (n=6): a "middle" exists in 4 of 6 and holds 1 or 2 passages |
| 56 | `memory.cloud` | untouched | UNMEASURABLE-AS-STATED | built: `loadout/kits/remember/memory/memory.cloud/` (Stop hook; names memory files not committed and commits touching them not pushed; a systemMessage, no token in the context; never commits). No billed token is saved, so the goal's number cannot say anything about it | `memory_cloud.py --say . workshop/vaults/wayfinder` on this worktree with this ticket written and uncommitted: "1 memory file not committed (workshop/vaults/wayfinder/first-whole-preset/34-cards-wave-4b.md)". `git clone` of the same worktree: the file is not there (ls: no such file). That is the card's kill test ("memory is lost in a fresh clone") shown on a real file |
| 63 | `trim.chunk` | untouched | OPEN-WITH-DECIDER | not built. Nearest: `trim.same` (exact repeat of a shell output), `trim.novel` (shell lines already in context), `trim.diff` (a changed Read), `reads.once` (COSTS, `TESTS.md` line `[reads]`). Free kill test run first, `repeatsGHM.py` (new): see below | 28 transcripts: results of 400 bytes or more that equal an earlier result of the same session: Bash 0 of 1,069, Read 0 of 116, Grep 0 of 12, WebFetch 0 of 15. Lines already seen earlier in the session: Bash 8.0% of line bytes, Read 10.7%, Grep 1.4% |
| 64 | `trim.diff` | built 2026-11-24 (ticket 19) | OPEN-WITH-DECIDER | built before; selftest made harder this round (below) | `trim_diff.py --real <repo> 100`, the last 100 commits of this repo: 339 modified text files, the hook acted on 294, the diff rebuilt the new file exactly in 294 of 294, 8,570,764 -> 1,412,318 bytes (6.1x). brain: 30 files, 24 acted, 24 of 24 exact, 519,348 -> 86,195 (6.0x). In this machine's 28 transcripts: 123 Reads, 2 were a repeat of the same file, offset and limit, both changed, none unchanged (`rd.py`, scratch) |
| 81 | `sleep.runner` | untouched | UNMEASURABLE-AS-STATED | not built: it needs the `sleep` kit, which does not exist under `loadout/kits/` (the five groups: find, shrink, remember, limit, test). A new family is not mine to make. Also: one piece registers a SessionEnd hook (`shutdown.stub`), so a runner would have one client | `grep -rln SessionEnd loadout`: 3 files, all `shutdown.stub` and `shutdown.stub+ask`; `.claude/settings.json`: none |
| 82 | `sleep.index` | untouched | UNMEASURABLE-AS-STATED | not built: same missing kit. Also no token effect: `index.trigram` is built on demand and costs a session nothing at start (its docstring) | `trigram_index.py build .` on this repo: 1,028 files in 1.61 s. A changed-only rebuild could save at most that. Files that differ over the last 10 commits: 36 of 1,034 tracked (`git diff --name-only HEAD~10 HEAD`) |
| 88 | `lift.changed` | built 2026-11-24 (ticket 19) | UNMEASURABLE-AS-STATED | built before; selftest made harder this round. Its floor ("no rise on the headroom task") needs a headroom task on a repo that has `test_*.py` files; none exists: this repo has 3 `test_*.py` files and a change to `benchGHM.py` picks 0 of them (`changed_tests.py --dry --changed workshop/bench/benchGHM.py`) | brain, each of its 22 commits' files given as `--changed` (`--dry`, nothing run): 19 commits had files; 0 tests picked for 13 of them, 1 or 2 for 4 (1, 2, 1, 2), 21 and 12 for 2; 39 picks of 19 x 32 = 608 possible (6.4%). Not run: the picked tests; a missed failing test is not measured |

## What was built or changed, and how it was shown to fail

| Piece | Change | Selftest, before and after | Mutations (`python -B workshop/bench/mutantsGHM.py <piece> --sample 0`) |
|---|---|---|---|
| `memory.cloud` | new in the existing `memory` kit: `memory_cloud.py`, `install.py` | selftest on two temp repos and a bare remote: silent when pushed; a file outside the memory folders; a tracked edit; a new note; the same set twice in one session; another session; more than 3 names; a commit not pushed; a commit touching no memory; the folders of `config/memory-types.txt`; not a git repo; broken events; a non-Stop event; HEAD and the index unchanged. `install.py --selftest` also checks the Stop wiring | 91 sites, 70 caught (77%); the 21 left are mostly `install.py` lines and boundaries (`>` to `>=`). First run, before the selftest had the non-Stop case and the first-said-once fix: 68 of 91 |
| `trim.diff` | `trim_diff.py --real <repo> [commits]` (real data), a diff applier, new selftest cases (edges of the half rule, a third and a half; tools and shapes that must pass untouched; a text over the cap; no `startLine`; a plain start must not forget; the ledger folder; a planted git commit read before and after), the installer's selftest checks the three hooks | 86 sites, 52 caught (60%) before; 157 sites, 125 caught (80%) after | the 3 first survivors of the old run, now killed: the half rule moved to a third, a non-Read tool let through, the ledger folder ignored |
| `lift.changed` | selftest: `--changed` by an absolute path, a path from a subfolder and a package's `__init__.py`; outside git, a hidden folder's test not chosen | 121 sites, 88 caught (73%) before; 129 sites, 103 caught (80%) after | before: `rel()` (the path rule `--changed` uses), the `__init__.py` rule and the outside-git listing survived |
| `repeatsGHM.py` | new bench measure, no piece; `--selftest` | 4 planted faults in a scratch copy outside the repo, each fails the selftest: a whole repeat not counted, the 20-character floor removed, the seen-lines memory kept for the last result only (the first version of the selftest let this one live; a result between two like ones was added), the per-session reset moved out | `mutantsGHM.py` cannot score a bench file (its baseline copy has no `loadout/`), so the four were planted by hand |

`lift.changed` after: 129 sites, 103 caught (80%); survivors in `changed_tests.py` went from 20 to 10. Killed now: `rel()` for a path inside the repo, the `__init__.py` rule, the `found` fallback. Left: `rel()` for a path outside the repo, the pytest-or-script branch, the tail length 15, the outside-git listing's `is not None` test.

## The five-bin tally (7 cards)
- SAVES-NEW: 0
- SAVES-KNOWN: 0
- COSTS: 0
- UNMEASURABLE-AS-STATED: 4 (56, 81, 82, 88)
- OPEN-WITH-DECIDER: 3 (45, 63, 64)

## Deciders (cheapest first)
| Card | Decider | Paid? |
|---|---|---|
| 63 | `python -B workshop/bench/repeatsGHM.py` on Max's own transcripts (ticket 15 counts about 400). If whole repeats of results of 400 bytes or more are fewer than one in ten for every tool but Bash, the card dies (`trim.same` has Bash). Here: 0 of 143 outside Bash (0 of 1,212 with it) | no |
| 64 | `ultra-cloud~trim.diff` against `ultra-cloud`, 5 v 5 (`25-the-frontier.md` line 400: 5 sessions still to run; "no receipt yet", rows only inside `ultra-cloud`). The premise is rare on this machine: 2 changed re-reads in 123 Reads, so a long task that edits and re-reads is what must be tested | yes, over $1: not run |
| 45 | edgepack again at 3 or 4 passages (what `recall.focus` builds) and n=30 a cell, haiku; at 2 to 4 passages a "middle" barely exists, so it may die on the premise | yes, count of calls only: 4 cells x 30 = 120 haiku calls; dollars not measured, not run |

## Single point of failure
Card 63's free kill test and card 64's premise count rest on 28 transcripts on this machine, most of them headless bench runs of 7 to 30 turns. They contain no long interactive session of Max's. Zero whole repeats in 1,212 big results is the strongest thing in this ticket and is still one machine's bench.

## Repairs and leads, filed apart
- `mutantsGHM.py` seems to score only the hook file's own selftest: lines of `install.py` (hook wiring, copy, merge) survive in all three pieces even after `install.py --selftest` checks the wiring. Cause not read. Open.
  - Read 2026-12-04: the tool does not have this fault. `score()` plants mutants in every `.py` of the piece and runs every file with `def selftest(` on each one (docstring: "each piece's selftest files"), so a mutant in `install.py` is judged by `install.py --selftest` in the copy. Measured on `lift.changed` (smallest of the three), `--sample 0`, seed 1: before and after are the same, 129 sites, 103 caught, 26 survived (`install.py` 35 caught, 16 survived; `changed_tests.py` 68 caught, 10 survived). The survivors in `install.py` are real gaps in that selftest or lines it cannot see: `bad += [...] * (cond)` lines replaced by `pass` when the checked thing is right anyway, `or` to `and` in two conditions, `shutil.rmtree` cleanups. Not a tool fault, so the tool is unchanged. A selftest case was added to `mutantsGHM.py --selftest` (a two-file piece: `hook.py` with no selftest, `install.py` with the only one) so that scoring only the hook file's selftest would fail it.
- `memory.cloud` was not run as a live Stop hook: this repo has no `config/memory-types.txt` and no `memory/` folder, so the hook stays silent here, correctly. The real check used `--say` with a named folder, which runs the same two functions.

## Not verified
- Whether any stack with these pieces saves billed tokens against bare: no 5 v 5 round, no paid run (paid spend: $0.00).
- `lift.changed`: that the tests it picks are the ones that would have failed; its added time on a real task; its 0 picks for 13 of 19 brain commits may be right or may be a missed import by string.
- `trim.diff`: an edit made after a diff-read in a live session (the card's kill test). The rebuild check proves the bytes, not the model's next edit.
- `memory.cloud` on a branch with an upstream, for real (the unpushed count is selftested on a temp bare remote only; this worktree has no upstream); and in a cloud container.
- `recall.edges`: experiment 03 was read from its page, not rerun; the 6-prompt count is a lead.
- `sleep.*`: whether a `sleep` kit should exist at all is Max's call; not built.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: trim_diff.py --real over the last 100 commits: 339 modified text files, hook acted on 294, rebuilt exactly 294 of 294, 8,570,764 -> 1,412,318 bytes
  Later reading: FIXED 2026-11-30. On the new master 2 of 224 rebuilds were not exact: where the old text had no final newline and the new one had, the diff's rows ran together and the last line was lost. The diff now carries git's own no-newline marker and the rebuilder reads it; three selftest cases added. The same command now prints: rebuilt exactly 224 of 224.
- Claim: lift.changed: 'this repo has 3 test_*.py files'
  Later reading: 'At 2026-11-28 this repo had 3 test_*.py files; at b7f376a8 it has 36 tracked, and a change to workshop/bench/benchGHM.py still picks 0.'
- Claim: grep -rln SessionEnd loadout: 3 files, all shutdown.stub and shutdown.stub+ask
  Later reading: 'grep -rln SessionEnd loadout at b7f376a8: 6 files; loadout/plugins/ghm-guide/hooks.json also registers a SessionEnd hook, so the one-client argument for sleep.runner must be rechecked.'
- Claim: 'the five groups' under loadout/kits/ are find, shrink, remember, limit, test
  Later reading: 'The five job groups from commit b26a1381 are find, shrink, remember, limit, test. At b7f376a8 loadout/kits also has guide, mirror and watch, plus hookkit.py.'
- Claim: '1,034 tracked' files in this repo
  Later reading: '1,034 tracked files at 2026-11-28; 9,233 at b7f376a8.'
- Claim: '36 of 1,034 tracked' files differ over the last 10 commits (git diff --name-only HEAD~10 HEAD)
  Later reading: 'At 2026-11-28 HEAD, 36 of 1,034 tracked files differed over the last 10 commits. At b7f376a8, 147 of 9,233.'
- Claim: trigram_index.py build . on this repo: 1,028 files in 1.61 s
  Later reading: 'At 2026-11-28, 1,028 files in 1.61 s. At b7f376a8, 9,131 files in about 16 s (scratch clone).'

