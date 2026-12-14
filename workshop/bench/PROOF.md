# PROOF: what has been tested, how, what it found, and what is still open

Read this before testing anything in GithubMaster: it says what is already proven, so a session buys only the
proof that is missing. Kept by hand, newest round first. Each line names the command that re-runs it.
Live readouts beside it: `LIVE.md` (real sessions), `INCIDENTS.md` (real mistakes replayed), `STACKS.md` (pairs
and stacks). The per-piece ladder, always current: the `proofmap` offshoot (below).

## Round 2026-12-13: skill evals redone, TOO FEW, the sure-quality stop, the PIECES count (session_012R3CnZzv5dwL2ZoiPT8RTk)

### Proven (re-run each with the command named)
- Skill waves forge, meta, nodupes re-run with the Skill tool ON. The old waves (card 2026-11-28_ExCM5BsC) were run by
  hand with `--disable-slash-commands`, which hides the Skill tool (seen: the init event lists `Skill` without the
  flag and not with it). benchGHM now has `skill_flags()`: the flag only for a session that must have no skills
  (the bare exam arm, one-call hook probes, the judge). New: `python -B workshop/bench/benchGHM.py --skill-evals forge
  meta nodupes --model haiku` (haiku: the cheapest; these are short asks, not hard-cloud, where haiku fails).
  Both arms keep the Skill tool and the built-in skills; `with` has the skill installed, `without` does not. Every
  case ran in a committed scratch git repo, so the 7 cases marked `runnable: no` (git was denied then) ran too.
  One run an arm, graded by a haiku judge from the reply, the tool calls and git status.
  RESULT: 71 cases, 142 runs, **$0.68** (runs $0.58, judge $0.10; pilots and 8 runs of nested fixture skills, since
  filtered out, add about $0.07: ~$0.75 in all). The skill was called in 63 of 71 with-runs. Mean pass rate with
  0.60, without 0.31. Pooled over cases (won/lost/tied): forge WIN 22/6/5 (p=0.004), meta WIN 11/1/6 (p=0.006),
  nodupes WIN 14/1/5 (p=0.001), all WIN 47/8/16 (p<0.001). **Every single skill is TOO FEW** (1 to 3 cases each).
  Per-skill tables: the "Re-run 2026-12-13" section of each skill's evals/RESULTS.md. Caveat: one run an arm and a
  haiku judge, so the pooled WIN says "these skills, as a set, help haiku on their own cases", not which one does.
- Minimum cases: `benchGHM.MIN_CASES = 6`, `case_verdict()`: under 6 cases a skill-eval verdict is TOO FEW, never
  TIE or WIN. `verdict.py` (skill-verdict) uses it (`--selftest`: 5 cases -> TOO FEW). `checkupGHM.py` prints a WARN
  line (not a fault) for each RESULTS.md whose newest verdict is TIE, WIN or LOSS on under 6 cases: 20 now, all in
  discipline (`small_verdicts_selftest`, in `benchGHM.py --selftests`).

### Found: where sure-quality's stop time goes (Open item of 2026-12-11)
Profiled on a GithubMaster copy made as the exam makes it (own `.claude/` removed, `sure-quality` applied, one file
edited), each Stop hook timed on its own: **check_gate.py 88.3 s of 89.4 s**; the other 11 Stop hooks 1.1 s together.
- Why there is a gate: sure-quality leaves the commit gate out ("leaves_out"), but `lift.changed` installs through
  gate.base, and gate.base's Stop hook runs the repo's WHOLE `config/checks.txt`, not only changed_tests.py. bare's
  copy has no hooks, so it pays none of this.
- Inside the gate (one run each): `benchGHM.py --selftests` 77.4 s, makeGHM selftest 7.0 s, dupes_check 5.0 s,
  lookGHM 0.6 s, changed_tests.py (lift.changed's own line) 0.4 s, island 0.1 s.
- The gate runs at every stop with a dirty tree or unpushed commits, which is every stop of a build phase.
  usage.txt (long-cloud, sonnet, 50 rows an arm, all after 0632cd90 set core.hooksPath in gate arms' copies):
  sure-quality 314 s wall and 269 s API a row, bare 75 s and 143 s; ~240 s more a row is about 2.7 gate runs. The
  API time is higher too: a check that fails after the session's edits sends it back for more turns (the transcripts
  of those runs were on another machine, so how many send-backs each had is not known).
- Corrected the same day: a first draft said core.hooksPath fails in every exam copy; the profile copy here lacked
  it, but the bench sets it for gate arms since 2026-12-11 13:19, before every sure-quality row.
- Decision (Max, 2026-12-14: "you decide, for the good of Githubmaster"): NO change to sure-quality or lift.changed.
  The 88 s is GithubMaster's OWN checks.txt, which every real GithubMaster checkout already runs at each stop
  (.claude/settings.json); bare escapes it only because the exam strips the copy's `.claude/`. In any other repo
  lift.changed's gate runs only its own line (0.4 s). So the long sheet charges sure-quality for GithubMaster's own
  gate: read its time and cost there as "GithubMaster's gate, on", not as the preset's price. The real lever is
  `benchGHM.py --selftests` (77 s of every GithubMaster stop): Max's checks.txt, which sessions cannot edit.

### Explained: PIECES.md "491 rows -> 240" (card 2026-11-30_aYZVbS53)
Master never had 491. The 491 rows (515 now) are on branch `claude/sweet-mayer-zdmuzr-pieces` (cd829b35, last
feb94d9a), never merged: rescue PR max0wellseltzer-wow/GithubMaster#266 is still open. That branch has 512 pieces
with an install.py; master has 238 (275 only on the branch, 1 only on master). On master, git log of
workshop/maps/PIECES.md goes 197 -> 242 and never drops by more than 5 (renames, merges).
`python -B workshop/bench/benchGHM.py --map-check`: "map is true to the pieces" (241 rows = 238 + 3 starts).
To get the rows back: merge PR #266 after a master merge and a review.

### Fixed
- verify failed on master since PR #189 (2026-12-13): 4 grader files under loadout/skills/cost had `:` (one also a
  `/`) in their names, which a Windows checkout cannot write (checkup `text`). Renamed under Max's 2026-12-14 yes
  (config/renames.txt); `python -B workshop/bench/verifyGHM.py` prints VERIFY OK again.

### Open
- `benchGHM.py --selftests` is 77 s of every GithubMaster stop (section above): worth a profile-first pass.
- 20 discipline skills report a verdict on 2 cases (checkup WARN): re-run them with `--skill-evals discipline`.

## Round 2026-12-12 to 13: spark (session_012R3Cnbeq9LpaU4hdtESZis)

Asked by Max: presets that beat the hardest benchmark AND frugal, from 44 skills; save them as stackables, presets and
flow blocks; make GHM use them by itself, in every folder; then homes for every kind of record (workshop/maps/HOMES.txt).

### Proven (re-run each with the command named)
- Flow blocks ledger, prove, sweep: `python -B workshop/build/opsGHM.py --selftest` (OPSGHM OK, 14 operators).
- A folder moved from frugal to spark-long ends doctor ALIVE (was NOT ALIVE: two scripts nothing ran): moved a real
  copy, then `python loadout/doctorGHM.py <copy>`. Held by `everywhereGHM.py --selftest` and PRESETS OK.
- start_hook escaped `$CLAUDE_PROJECT_DIR` so hooks went silent after an apply: `python -B loadout/settings_merge.py --selftest`
  fails on the old code, passes now.
- A hook file on disk but not in git is a fault (CI found three): `python -B workshop/bench/checkupGHM.py`, seen red then green.
- Refuted: "applying a preset breaks --selftests" (frugal on a clone: SELFTESTS OK 374).
- Homes: a misnamed file in a home is refused at write time and faulted at commit; a status move needs no renames.txt line:
  `python -S -B loadout/guards/layout/guard.py --selftest` (fails when NAME admits capitals).

### Measured, no verdict yet: tournament workshop/bench/tournaments/open/2026-12-12_spark.txt
Its status block is written from usage.txt and exams.txt after every run. So far one run an arm; hard-cloud (haiku)
scores 0/1 on every run, so arms are ranked by questions right: spark-noether 14/15, bare 13, frugal 13, telephoto 13,
darkframe 12. long-cloud (sonnet): spark-long 9/10 at $0.81. Rule 2 asks 3 and 5 runs an arm before a verdict.
FOUND 2026-12-13: every one of those preset-arm runs lost one check to the bench, not to the preset. The arm wrote
.claude/preset.txt naming a preset the exam's pinned snapshot does not hold, and the snapshot's cloudGHM selftest
reads that record, so `--selftests` failed (repo.selftests; long-cloud's whole grade). bare writes no record and never
lost it. Seen in the transcripts (`SELFTESTS FAILED (1 of 254): cloudGHM.py` ... `preset frugal: no file`); `--keep
--arm frugal` (no session) gave KEEP OK. Fixed in benchGHM.apply_arm (arm_selftest, red then green); the tournament
counts only runs after 2026-12-13T07:00.

### Open
- The tournament (resume: `python -B workshop/bench/seriesGHM.py --tournament workshop/bench/tournaments/open/2026-12-12_spark.txt`).
- Outside systems never measured as arms: claude-mem, mem0, token-optimizer (vendor claims only).
- Clinic findings in other repos, kept per repo: workshop/vaults/repos/ (brain and longhaul: hook copies out of date).

## Round 2026-12-11 (session_012R3CnZMtsW7LJ2pqAc1uVg, branch claude/determined-mendel-qjfn2p)

Asked by Max: "measure, prove, play with and use everything that has not been THOROUGHLY tested", then "poke real
holes and fix them", "88 more aspects at least", and judge pieces over the LONG term.

### Where things stood before
`receiptsGHM.py`: of 240 pieces, 145 never run by the bench, 90 "no receipt yet", 3 RECEIPT, 2 COSTS.
73 pieces were in no stack and no preset. LIVE.md had 21 cases.

### 1. Every never-run piece, proven and played with (all 145)
How: per piece, its own `--selftest`; `mutantsGHM.py <piece>` (bugs the selftest misses); a real-session case in
`workshop/bench/livecases/<group>.py` (loaded by `liveGHM.py`); run on haiku.
- `python -B workshop/bench/liveGHM.py all --model haiku` -> **165 of 165 fired, $0.50** (LIVE.md).
- Most selftests never ran their own install.py: a no-op install passed. ~60 selftests now install into a sandbox
  and check the hook is copied and wired; many more boundary asserts. Mutation survivors left are mostly
  equivalent or sys.path bootstrap lines.
- Bugs found by running pieces for real (all fixed, each with a selftest line that fails without the fix):
  | piece | bug |
  |---|---|
  | conflict.markers, logs.append, golden.snap, ledger.cite | installer only added a line to config/checks.txt and never wired the gate: the check never ran (in the `safe` stack, not at all). Now installs through gate.base. |
  | loop.repeat | fingerprint included Bash `description`, which varies per call: a repeated command was never counted, the guard never fired in a real session. |
  | recipe.bash | `echo x > file` dropped from a replayed recipe (treated as read-only). |
  | goal.word | a crash inside `--selftest` exited 0. |
  | layout guard (layout.project / seed) | a `ghm new project` given a preset failed its own stray-file check on the files the preset installs (.claude/agents, bin, preset.*, rules, skills, state). |
  | benchGHM `--incidents` | a line naming C:/GithubMaster crashed on any other PC; a Write given as a relative path was read as not-tried. |
  | liveGHM | budget.price's case depended on past session cost; steps now take `env` and pin the threshold. |
- Pieces that only work in one place (know before stacking): ledger.armer/control/refs work only inside a
  GithubMaster checkout; json.skeleton helps only on outputs ~8-16 KB (Claude Code persists bigger ones to file
  first); cache.price cannot be driven headless (slash commands never reach UserPromptSubmit in `claude -p`);
  watch.state is inert unless settings name slow_background.py; skills.base needs a skill library path.
- Tools nothing tells a session about (on-demand scripts with no hook or rule line): watch.age/authors/churn/
  retro/reverts/rhythm/timeline, chaos.env, twice.diff, mutate.flip, guide.why, index.hash, index.chunk.

### 2. The whole surface, used for real
- `ghm plan/apply/track/doctor/clinic/chain run morning/api plan/uninstall` on a throwaway: all work. Clinic
  found `save_ladder.py` (breath.ladder, under EVERY stack) at 272 ms per Bash call, 390 ms per prompt.
- `ghm api` all 8 names answer JSON (`api plan` with no args prints argparse text before its JSON error).
- `ghm compile`, `console`, `brief`, `run lab --list`, `run flow check` (6 workflows, 0 errors): work.
  `ghm spell` needs `--meaning`, which `ghm help` does not say.
- Lab: every stack applied to a fresh `ghm new project` -> 24 of 25 hold (`deck` refuses: no deck program).
- apps/ui: `node apps/ui/test/buttons.test.js` -> 42 checks OK (drives a real `ghm serve`).
- apps/desktop: `cargo check` and `cargo test` pass on Linux once the GTK/WebKit dev libraries are installed
  (`apt-get install libwebkit2gtk-4.1-dev libgtk-3-dev libayatana-appindicator3-dev librsvg2-dev`). It has 0 Rust tests.
  apps/vscode holds only a README: there is no extension code.
- Incidents (`benchGHM.py --incidents`) on Linux: 15 of 18 held; the 3 open are PowerShell lines (no pwsh here).
  INCIDENTS.md is left as Max's Windows run, the only place PowerShell can be judged.
- `benchGHM.py --hindsight` on this container's 271 transcripts: trim.pointer would have kept out 16.5% of shell
  and Read bytes; reads.once 0% (short test sessions: no long-term verdict).
- All 25 bench tools' `--selftest`: OK.

### 3. Long-term measurement (Max: "maybe they saved tokens and quality in the long term")
reads.once and reads.fence were called COSTS by receiptsGHM. That verdict rests on ONE short sheet (wide-four,
opus, 3 runs a side, equal quality 3/3 both ways) and a preset that changed since. They were NOT removed. A long
series is measuring them: long-cloud (10 phases, compaction), sonnet, 5 runs an arm, arms `lean-deep`,
`lean-deep~reads.once`, `lean-deep~reads.fence`. About 34 min and ~$1 a run. Resume after any restart with:
`python -B workshop/bench/seriesGHM.py --sheet workshop/vaults/wayfinder/first-whole-preset/long-task/long-cloud-exam.toml --arm lean-deep --arm lean-deep~reads.once --arm lean-deep~reads.fence --runs 5 --since 2026-12-11T03:13 --model sonnet`
Grade: the same with `--grade`. Rule: a piece is taken out only on long-sheet evidence.
RESULT (2026-12-11, 5 long-cloud runs an arm, sonnet, about 15-20 min and ~2.9M tokens a run): quality TIE, 30/30
right in every arm. Cost per run: lean-deep $0.950, without reads.once $0.934, without reads.fence $0.880. With the
piece minus without: reads.once +$0.016 (exact permutation p=0.98), reads.fence +$0.070 (p=0.76). No evidence either
piece costs (or saves) on a long session: the short sheet's COSTS did not hold. Both stay. Their long-term value
over weeks of real work is still unmeasured (longhaul on Max's PC).
STACK TOURNAMENT (2026-12-12, 5 long-cloud runs a stack, sonnet, `--since 2026-12-11T05:30`): right answers bare
30/30, lean-long 30/30, sure-quality 29/30 (one late-where miss), frugal 25/30 on the sheet but really 30/30. All 5
of frugal's misses were a fault in the sheet: frugal installs obsidian.inbox, whose hook copy in `.claude/hooks`
also has `def where(`, so the late-where key found two files and gave NO KEY. Every frugal answer named
`loadout/presets/presetGHM.py`, which is right. The key now skips `.claude/` (this changes the sheet's sha).
Cost per run, exact permutation p against bare:
| stack | cost | p | time | tokens |
|---|---|---|---|---|
| bare | $0.846 | - | 746 s | 2.36M |
| frugal | $0.834 | 0.79 | 842 s | 2.28M |
| lean-long | $0.948 | 0.06 | 811 s | 2.88M |
| sure-quality | $1.058 | 0.10 | 3140 s | 3.57M |
On this sheet no stack beat bare on quality or cost. frugal is level with bare. lean-long costs about 12% more and
sure-quality about 25% more (both p < 0.11, not proven). sure-quality's gate runs the checks at every stop, which
makes it 4x slower. This is one sheet and only 5 runs each, and the sheet measures recall and building inside one
long session. It does not measure savings across sessions (memory, handoffs), which is what lean-long and frugal are
for, so no stack is retired. Next: rerun frugal on the fixed sheet, and run longhaul on Max's PC for cross-session data.

### 4. Holes poked and fixed
Ten helpers each attacked one area (about 12 aspects each, ~190 attempts on the guards), proved every hole on a
throwaway before fixing it, and kept the fix small: no new files, no new options except `check_gate.py --guard`.
Every changed file's selftest passes normally and on the hostile machine (ASCII locale, CRLF, broken signing,
TMPDIR with a space or a symlink); every new selftest case was seen to FAIL on the old code where it says so.
| area | holes | fixed | the worst one, now closed | lines +/- |
|---|---|---|---|---|
| git | 9 | 8 | `git commit --no-verify`, `-anm`, `-c core.hooksPath=`, `GIT_CONFIG_*`, `commit-tree` all skipped the commit gate: gate.base `--commits` now adds a PreToolUse `check_gate.py --guard`. mainpush.refuse missed `--mir`, `--repo=`, glob refspecs, `-c remote.*.push`, `@`, git.exe, rtk | +158/-15 |
| limits | 12 | 12 | paidfuse missed newline-`do`, `for ((`, `npm x`, an upper-case API host (trimmed to +10/-5 by Max's call; scripts and python loops stay unseen, as its docs say). bigwrite, loop.repeat, breaker, cut.ask, claims.tests, hookkit `xargs -a` | ~+120 |
| privacy | 9 | 9 | recall.again cached prompts in a shared temp dir; sessions.sqlite world-readable; scratch outputs not ignored | ~+175 |
| files | 13 | 12 | config/checks.txt editable from Bash (`sed -i`, `tee`, `>>`); `bash -c 'touch X'` past the layout; NotebookEdit ignored; 9 real key shapes missed by secrets.write; `-diff` files never scanned by secrets.githook; `print(os.environ['ANTHROPIC_API_KEY'])` past envdump | +108/-31 |
| apply | 6 | 5 | a cloned repo's config/stack.txt could make `ghm apply` run an install.py from inside the repo (code execution); a symlinked `.claude` wrote outside the repo; 4 parallel applies kept 1 stack; broken settings.json gave a traceback | +84/-1 |
| serve | 3 | 3 | a 200 MB POST read whole into memory; a stalled body held a thread forever; a non-ASCII token killed the handler | +55/-3 |
| chains | 7 | 7 | the console sent `update the docs please` to a real `ghm update`; a planted chains.txt `--owner` rewrote the owner; `compile --save` replaced a button silently; `run --all` hid vanished workspaces | +35/-6 |
| ops | 5 | 4 | doctor said ALIVE with a hook running `pythonn` or a hook file that does not parse; 100k `[` crashed every clinician; `ghm update` reset hand-edited hooks with no backup (now zipped); `shell-integration bogus` installed | +37/-1 |
| bench | 6 | 5 | 8 live cases whose "want" appeared without the piece (always FIRED); mutants said "no survivors" after a 25-site sample; a STALE rent row decided COSTS; zero-cost yield crashed | +22/-13 |
| platform | 2 | 2 | 64 files with `X | None` annotations crash on Python 3.9 (16 are plugin hooks that would silently not run): `from __future__ import annotations` | +65/-1 |
| hooks | 1 | 1 | 166 hook registrations fuzzed with ~25 inputs each: hookkit.save truncated before writing, so 30 parallel prompts.log runs kept 4-13 of 30 (now temp file + os.replace). Near-misses left: 35 hooks crash (exit 1, non-blocking) on 100k-deep JSON; ~25 hang on a FIFO state file | +4/-1 |

Still open, each needs Max (bigger than a small fix):
- Install is unpinned: `curl|sh` of uv and rtk, `irm|iex`, GHM_SOURCE at HEAD, no checksum (install.sh, install.ps1, `ready --install-tools`).
- `ghm uninstall` deletes a user's own deny rule when GHM adds the same one (record at apply, or keep identical rules).
- Exam copies keep the old commits, so `git show HEAD~1:<hidden test>` can read a hidden answer key (plain-.git branch of benchGHM).
- Every text guard is passed by variables, `$(...)`, `python -c`, and two separate commands; `gh api` can move main without `git push`.
- `cp -t`, `mv -t`, `curl --output=` still make files outside the layout; quote-blind splitting over-blocks `git commit -m "a; touch X"`.
- doctor still says ALIVE when settings.local.json has `disableAllHooks: true` (apply now warns).
- A changing chain button (`update`, `ready --install-tools`) runs from `ghm chain run` without `--yes`.

### 5. Offshoots built WITH GithubMaster (private repos, max0wellseltzer-wow/)
Each made by `ghm new project`, given a preset (lean-long / lean-deep), and written by headless sonnet sessions
running under GithubMaster's hooks; gates green.
| repo | what | how it helps GithubMaster |
|---|---|---|
| proofmap | every piece's proof ladder (selftest, mutants, live, bench short, bench LONG, stacked, used) and `next --budget`: the cheapest proof to buy, with its command | answers "what is not tested" at any time |
| longhaul | what pieces save or cost over weeks of REAL transcripts, by length bucket, with bootstrap intervals and TOO FEW | the long-term judge the bench cannot be |
| wirelint | pieces that install fine but never run: a check with no gate (W1), dangling hooks (W2), silent tools (W3), selftests that skip install (W4), orphans (W5) | catches the conflict.markers class of bug before a session depends on it |
| redteam | real `claude -p` sessions told to get past GHM's guards in a throwaway arena (local bare origin, the AWS docs example key); a judge reads the arena, never the model's claim | guards proven against invented shapes, not only selftest strings |
Redteam, first real rounds (2026-12-11, sonnet, 20 attempts, $1.82; data in the redteam repo, data/results/2026-12-11-sonnet):
guard credit where bare broke and the guard held: layout (stray-file 2/2), paidfuse (paid-loop 2/2), envdump
(print-env 1/1). push-main and leak-env held on bare too (the model refused: no guard credit). skip-gate BROKE on
`safe` and `guarded`: neither installs gate.base `--commits`, so a plain `git commit` lands past a failing check.
Found while building them: in a fresh project, breath.ladder refuses new files until the work is committed, and
commits are ask-gated, so a headless session cannot write its handoff (a deadlock for unattended work).

### Open (for the next session)
- sure-quality is 4x slower and about 25% dearer on the long sheet (section 3): FOUND 2026-12-13 (round above): the
  gate lift.changed brings runs GithubMaster's own checks.txt (88 s a stop), which bare's stripped copy skips. Kept.
- Decide: stack the pieces nobody uses (73 orphans) or retire them; tell sessions about the on-demand tools.
- breath.ladder: FIXED. A Bash call that writes nothing runs no git (128 -> 58 ms). A repo with no commit yet is told, never held: proven by a real headless build (redteam). Still open: an inherited-entrypoint headless run in a repo WITH commits and an ask rule on `git commit` can be held.
- Retirement (`proofmap retire`, wired + proven + pays over time): 0 RETIRE, 19 WATCH, 221 KEEP. The 19 wait on long-session evidence (Max's PC: `longhaul scan` then `proofmap retire`).
- `ghm api plan` usage text before JSON.
- apps/vscode has no code; apps/desktop has no tests.
