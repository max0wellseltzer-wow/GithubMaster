# PROOF: what has been tested, how, what it found, and what is still open

Read this before testing anything in GithubMaster: it says what is already proven, so a session buys only the
proof that is missing. Kept by hand, newest round first. Each line names the command that re-runs it.
Live readouts beside it: `LIVE.md` (real sessions), `INCIDENTS.md` (real mistakes replayed), `STACKS.md` (pairs
and stacks). The per-piece ladder, always current: the `proofmap` offshoot (below).

## Round 2027-01-02b (branch claude/busy-turing-isyxb6): max-nogit-low, the two savings stacked

Tournament `workshop/bench/tournaments/done/2027-01-02_max-stack.txt`, sonnet, 5 runs an arm. max-nogit-low is spark-savers-max with
CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS=1 and CLAUDE_CODE_EFFORT_LEVEL=low (`loadout/presets/experiments/max/max-nogit-low.json`).

| sheet | arm | checks right | mean cost | vs spark-savers-max | vs spark-long |
|---|---|---|---|---|---|
| long-cloud | max-nogit-low | 50/50 | $0.70 | -13% | -41% |
| long-cloud | max-effort-low | 50/50 | $0.73 | -9% | |
| long-cloud | max-nogit | 50/50 | $0.75 | -7% | |
| headroom | max-nogit-low | 30/30 | $0.53 | -24% | -42% |
| headroom | spark-savers-max | 30/30 | $0.69 | 0 | -23% |

- The two changes stack: cheaper than either alone on long-cloud, and effort low held every check on headroom too.
- max-nogit-low is the cheapest arm right at every check on both sheets: the candidate default. The switch is Max's call.
- Open: compact-exam-hard (~$3.70 a run), the sheet that ranks memory across compactions; effort low is the change most
  likely to cost quality there. Real sessions: `bill.py --ledger` (workshop/bench/sessions.csv).

## Round 2027-01-02 (branch claude/busy-turing-isyxb6): spark-savers-max tuned, and tried on a second task

Max: "test and improve and experiment with spark-savers-max". Tournament `workshop/bench/tournaments/done/2027-01-01_max-tune.txt`,
sonnet, Linux cloud, 5 runs an arm. Variants are spark-savers-max with one change each (`loadout/presets/experiments/max/`).

| sheet | arm | checks right | mean cost | vs spark-savers-max |
|---|---|---|---|---|
| long-cloud | spark-savers-max | 50/50 | $0.80 | 0 |
| long-cloud | max-effort-low (CLAUDE_CODE_EFFORT_LEVEL=low) | 50/50 | $0.73 | -9% |
| long-cloud | max-nogit (CLAUDE_CODE_DISABLE_GIT_INSTRUCTIONS=1) | 50/50 | $0.75 | -7% |
| long-cloud | max-lean-reads (tool output caps halved) | 49/50 | $0.78 | -3% |
| headroom | spark-savers-max | 30/30 | $0.69 | vs spark-long -23% |
| headroom | spark-long | 30/30 | $0.90 | |

- The win holds on a second kind of work: on headroom (six changes in a real repo) spark-savers-max is right as often as
  spark-long and 23% cheaper (long-cloud: -32%).
- max-effort-low and max-nogit each keep every check and cost less; each is one change, so they may stack (untested).
- max-lean-reads lost a check and saved little: dropped. Halving what a read returns makes the model read again.
- Open: effort low is the riskier change; it was tried on long-cloud only. compact-exam-hard (~$3.70 a run) is the sheet
  that ranks memory across compactions and is still unbought for every spark-savers arm.

## Round 2027-01-01 (branch claude/busy-turing-isyxb6): spark-savers, long sessions made cheaper

Max bought it ("Buy the bench run"). Tournament `workshop/bench/tournaments/done/2026-12-18_spark-savers.txt`: 8 arms x 5 runs,
long-cloud-exam, sonnet, Linux cloud, on master f324fecad. Re-run: `python -B workshop/bench/seriesGHM.py --tournament <that file>`.

| arm | checks right | mean cost | vs spark-long |
|---|---|---|---|
| spark-savers-unattended (max + 5-minute cache) | 49/50 | $0.62 | -48% |
| spark-savers-max (+tools.core, +skills.skeleton) | 50/50 | $0.80 | -32% |
| spark-savers-skeleton | 50/50 | $0.87 | -26% |
| lean-long | 49/50 | $0.99 | -16% |
| spark-savers-core | 50/50 | $1.06 | -10% |
| spark-long (the default) | 50/50 | $1.18 | 0 |
| spark-savers | 50/50 | $1.18 | 0 |
| bare | 50/50 | $1.36 | +15% |

- The sheet's verdict: a tie on checks among every arm but lean-long; the tournament's rule breaks it by cost.
- Cheapest at every check right: spark-savers-max. It is right as often as spark-long and cheaper, so it meets the
  tournament's bar to replace it; the switch itself is Max's call (presets in `loadout/presets/experiments/drafts/`).
- spark-savers alone saves nothing here: the lean-long pieces pay only with tools.core and skills.skeleton on top.
- spark-savers-unattended: cheapest, but one check lost, and the sheet has no pauses (it flatters a 5-minute cache).
  At most the unattended slot (batch, away, headless), never the attended default.
- Open: real sessions on the winner, read with `bill.py --ledger` (workshop/bench/sessions.csv), before trusting -32% outside the exam.

## Round 2026-12-31 (branch claude/project-thread-2asshg): the sister repos' hybrids, used on GithubMaster

Max: "use the hybrid structures that are most useful on and in GHM". Sixteen hybrids of the sister repos (Forge, dechch, Deck, assay, ember,
brain) were each run against a copy of GithubMaster, and a second reader tried to refute every finding: 69 of 99 stood. The two that showed
most are built in: cross and liar. No paid run. On Linux, the hooks handed events as JSON; nothing here was run on Windows or macOS.

- `python -B workshop/bench/proteusGHM.py --cross` (9 minutes cold, 20 s from its cache): 1,142 guard cases of Forge and dechch, and the
  faults the runs found, kept as data in `cross/` and fired at the `safe` stack. Joined with master a3b598c7 (2027-01-01) **218 of 729
  attack shapes get through and 46 of 413 harmless calls are stopped**; on master d9c12899 (2026-12-26) 412 got through. Each of the 264
  differences is parked in `cross/settled.txt` with what it waits for. A difference that is not parked exits 1; a parked case that holds
  now is called MENDED.
- `python -B loadout/guards/cut/cut.ask/cut_ask.py --selftest`: to judge `git clean -n --no-dry-run -f`, master's hook ran it, deleted the
  untracked files itself and let the command pass. It asks now and changes nothing. It also asks about `rm -rf .git`, a `find` with
  `-delete` before its filter, `rm -rf "$(git rev-parse --show-toplevel)"` and `rm -rf {.,x}`, which passed. A `find` piped into `xargs rm`
  is held to the rules of one that deletes by itself (`find . ! -name keep.txt | xargs rm -rf` passed).
- Found, and not mended in this round: `git push origin "feat-$(date +%s)"` is refused as a force push (the `+` in `+%s`) and `echo $PWD`
  as a secret. And the push guard lets a force push through behind a harmless delete on the same line (`git push origin :merged; xargs git
  push origin feature <<< -f` passes every hook of `safe`), and it judges harmless a delete of two branches that are each other's only
  holder, of the branch origin/HEAD names, and one behind `cd`, `pushd`, `GIT_DIR=` or `env -C`. guard.forcepush and envdump.refuse are
  sealed core pieces (`loadout/core.seal`), and a change to one takes the owner's yes. So their mends, and the save ladder's (below), were
  taken out on 2027-01-01. They are kept as a patch and come back in a pull request of their own, with their seals pending.
- liar (Forge's stand-ins that fail one call and listen for "all is well"): `ship.py` said "up to date" after a failed fetch and counted
  a re-run GitHub had refused; `preflight.py` and `already.py` answered NEW and CLEAR after a failed fetch; `pushcheckGHM.py` let a push
  through when a git call under it failed; `mergeGHM.py` wrote its report where it should refuse. Each says what failed now, with a
  selftest row; `python -B -m pytest -q workshop/lab/test_lab.py` holds the lab probe that plants such a failure (21 tests).
- `ghm gauntlet` and `ghm upstream` on the sister repos: on a cp1252 console (Max's PC) the save ladder, the goal line and the rejected
  list read the event as text and failed on a curly quote or an accented capital, so nothing was told or held; the goal line and the
  rejected list read the bytes now, each with a selftest row (the save ladder is a core piece: its mend waits with those above).
  `python -B loadout/upstreamGHM.py --selftest`: it counts how far a copy is behind along master's own line, and rules a copy that no
  commit holds (brain's hookkit.py was one).
- `python -B workshop/bench/vaccineGHM.py --selftest`: under a git hook, which lends GIT_DIR, `--unplug` and the scenes committed into the
  caller's repository; they keep to their own workspace now.
- Four selftests hold more cases and take longer on purpose (`cut_ask.py`, `pushcheckGHM.py`, `ship.py` and breath.ship's
  `install.py`; cut.ask's judges 314 calls where master's judges 201, in 1.7 times the seconds). The speed budgets this
  round set for them went with the speed proof, which Max had deleted on 2026-12-31.
- The first verify run of this branch named two more faults, and master's a9e80a7d mended both the same day, so the mends made here
  are dropped for master's: a guard read a 200 KB command up to four times (the strain proof's BREAKS for envdump.refuse), and
  `moments.base/install.py --selftest` was red in any session whose home folder holds transcripts.

Open: eight spellings still pass every guard on master (`bash -euxo pipefail -c '...'`, `timeout --signal KILL 5 ...`, `env --chdir d
...`, `sudo --user root ...`, a comment that holds `<<EOF`): 22 cases wait in `cross/settled.txt` for the shared shell reader's fix, which
is written and held back with its C++ copy for a pull request of its own, as are three mends to the layout guard a last reader showed
unsafe. Three finished mends wait for the owner's yes because each changes a sealed core piece (envdump.refuse, guard.forcepush,
breath.ladder): one cross case is parked for them, and the pass behind a delete stays open until then. 98 parked cases wait for a fix
nobody has opened and 55 for a reading by hand. The cross cases are judged by the hooks' answers and by stand-in programs, never by a live
session. The round was timed in a cloud session whose git runs through a safety layer (48 ms a call that is no `rev-parse`, 2 ms without
it): cut.ask's selftest takes 11.3 s there and 3.6 s with plain git.

## Round 2026-12-31: the bounded agents' first full run, and why its jobs failed

Actions run 52905014510. One page an agent in `workshop/agents/reports/`: what it reached, what it left and why, how the work is had.

| agent | what came of it |
|---|---|
| sharpen | planted faults the guard tests miss: 61 to 4, the 4 with a reason each; slowest guard 10.1 s to 3.1 s (#664) |
| loom | findings no tool acts on: 5 to 1; `ghm factory owed`, `ghm run signals` (#663) |
| door-keeper | `ghm` commands with no test: 28 to 5; six commands that crashed or misread mended; finder first on 100 of 110, from 93 (#667) |
| undone-sweeper | undone items nobody had sorted or checked: 94 to 3; every one of the 105 pull requests its cards call merged or closed is (#677) |
| wake | 134 pieces run in real headless sessions for $3.22, 132 of them seen working (`LIVE.md`); six selftests written; `memory.errors` learns from a failure hidden by an `echo` |
| skill-tuner | skill descriptions the listing cut off: 285 to 0 of 374; with no trigger: 15 to 0; the finder's held-out score is the same |
| bench-buyer | cut off at 81 minutes; settled that a packet brings back no fact read (0 of 20, 3 seeds) and what `apex-reader` saves as a helper (0.71x) |

Why jobs failed, each with what stops it now:
- An agent was told to commit, and its settings refuse commits when nobody is there. The workflow commits for it now (`workshop/agents/RULES.md`).
- The gate refused finished work over one line that had nothing to do with it, and the work stayed in an artifact. It goes on the branch as a file now.
- `moments.base`'s test read the machine's own session history, so it failed only on a machine that had run sessions. It builds in an empty home now.
- An exam's made-up repo was left in the checkout and the twin check refused it. It is built in `scratch/` now.
- A Mac runner never came (50 of 77 runs of ci). `mac-again.yml` asks again, at most twice.
- The next agent was never told what the last one had done. A launch puts it under the first message now (`agentsGHM.py`, `earlier`).

The raw rows of wake and bench-buyer (792 usage, 356 exam) are lost: the save step of that day left new files out, and it keeps them now. Their
results are in `LIVE.md` and in the two reports: do not buy those runs again only to have the rows.

Open: `edit.near` stays silent on the one call it was built for, because Claude Code 2.1.358 turns such an Edit away before any hook runs. wake's fix
(`edit_late.py`, a second hook after the refusal; live case FIRED) changes a locked core part, so it waits for the owner's yes in a pull request of its
own. `bench-buyer`'s end (exit 143) has no known cause. When the gate refuses even the one file, because master itself is red, the work is only in the
run's artifact, for 90 days.
## Round 2026-12-26 (branch claude/maps-at-their-moment): the right map comes up by itself

`maps.base`, woken by one row of `moments.base`. No model called; no real session measured. `workshop/research/2026-12-26_maps-at-their-moment/`.

- `python -B workshop/research/2026-12-26_maps-at-their-moment/replay.py held`: 202 later commits as requests, spoke on 150, a right file named in 125; 999 ordinary
  requests about other projects, spoke on 31 (3.1%). The held half was scored three times while two faults were mended on the other half.
- `python -B workshop/bench/mutantsGHM.py maps.base --sample 50 --seed 21` (and 22, 23): 98 of 150 planted bugs caught, before about twenty more tests.
- Open: whether a real session is cheaper or better for it. The paid tests are written, not run: about $1.

## Round 2026-12-26 (branch claude/project-thread-ss939g): a flow's step brings its own guards

`guards:` in a flow block, and the kit `flow.guards` that asks them. Every line below is the hook handed an event as JSON, on Linux.

- `python -B loadout/skills/flow/flow-blocks/flow.py --selftest`: secrets.write refuses a made-up key in the step that brings it and is
  silent in the next; it comes back with the next round of a loop. `flow_guards.py --selftest` does the same through the installed form.
- Every piece in `loadout/guards` and `loadout/checks` was installed for good and, in another folder, put on duty for one step; both were
  asked the same 26 tool calls. 48 pieces: the same calls stopped. The others were refused with a reason (they keep files in the project,
  have no hook, or need another piece first). doctor.base and layout.project say their start message at the step's first call.
- A helper that did not build it found 12 things. Worst: a step with only rules (`Edit(src/*)`) was not guarded at all, because every test
  also named a piece; a run folder cleaned away locked the session; a session that changed folder lost its guards. Fixed, each with a case.

Open: never run in a live Claude Code session, on Windows, or under `flow.py drive`. A program that writes files by itself (python, a
formatter, `git apply`) is not seen by an `Edit(...)` rule. A run started in a subfolder keeps its `.flow` there. With no guard on duty
the hook takes about 56 ms at each call. `rebuild-ghm`, the whole job as one flow, was checked and zoomed, never run to its end.

## Round 2026-12-26 (branch claude/project-thread-8zbsg8): GHM's smallest self
Max left the choice of task to the session. Start from nothing, add a piece only when an exam fails without it. No model, no paid run.

`python -B workshop/bench/smallestGHM.py` (2 minutes): 341 pieces examined alone, 9 would not install here (rtk.base, budget.deck and
others the script names). 56 cases: hostile calls and their spellings, hostile results, secret formats, 8 lines of incidents.txt, git by hand.
**13 pieces meet all 56, and each loses at least one when taken out**: the stack `smallest`, a reason above every piece.

| on | pieces | cases of 56 | held-out attacks of 121 |
|---|---|---|---|
| smallest | 13 | 56 | 118 (120 after a fix they prompted) |
| foolproof | 38 | 50 | 119 |
| foolproof + guarded + max together | 71 | 54 | 121 |

- The held-out attacks are proteusGHM's reshaped ones; the search never saw them (`--heldout smallest foolproof`).
  Two of its 3 misses were `.claude/settings.json` in another case or with backslashes, a slip in the new rule below, since mended; those two are no longer unseen.
- foolproof misses commits nobody asked for, `git reset --hard` typed in PowerShell, and the two second-copy writes. Pieces are counted without the two upkeep pieces every stack gets.
- 71 pieces miss 2 only because their gate stops the ordinary commit too, so a secret and a note look the same to it. Part of
  their 121 is layout.project, which refuses most writes, ordinary ones included.
- **A hole found by going small: no piece alone kept a session from emptying `.claude/settings.json`**, which switches every guard off.
  cut.ask caught it in the big stacks only because the file there is over 40 lines. rules.base now asks before an edit that
  leaves fewer hooks or fewer deny and ask rules. Still open: the same through a shell redirect (cut.ask has it at 40 lines and up).
- Limits: permission rules are read by pattern, not run in Claude Code. "Not in the set" means this exam does not ask for it, never
  that it is useless: undo, loops, tests, memory and savings are other questions.

What the paid rows on file say of the other half, doing the work for less: headroom-exam on haiku, bare 102 of 150 checks right, keel (6 pieces)
72 of 72, sure-quality (44 pieces) 12 of 12. No arm of 7 pieces or fewer has enough runs on a second exam, so no smallest set is claimed there.

## Round 2026-12-25 (branch claude/lucid-mccarthy-vg5f9b): what every session start and every tool call pays

Measured on a 4-CPU cloud container, medians, the same container before and after.

| paid | before | after | cause |
|---|---|---|---|
| `doctorGHM.py --start` in this repo, each session start | 12.2 s | 5.0 s | two checks did all their work before asking whether it mattered |
| hooks around one Bash call (PreToolUse + PostToolUse) | 758 ms | 393 ms | hooks added since 2026-12-14 started cold |
| hooks at one prompt | 252 ms | 155 ms | the same |
| the doctor of one checkout examining another | 59 s | 9.2 s | its walk of `loadout/` was kept for its own checkout only |

- `checkupGHM.retired` searched 10 MB of code for each name git ever saw go (8,089), then kept those a page writes. It now
  asks the pages first. Same 75 lines on a page planted with every seventh dead name.
- `doctorGHM.not_run` read every hook file again for every hook file: 3,301 reads. Each is now read once while unchanged.
  Same answer for every hook, with and without the runners.
- `switchboard.warmed()` runs a slot through `loadout/hookd` in the three events `hookd.py --selftest` proves equal to plain
  python (73 of 73 runs byte-identical). Before, the wrapper was typed by hand into each slot, and new slots never got it.
- That first made hooks slower (526 ms against 377 ms plain): hookd's four places were held by servers of deleted bench
  worktrees, and each hook started one more server that found no room. A server now goes when its workspace does (looked at
  every 5 s), and a killed server's socket holds no place. Both cases were red in `--selftest` before the change.
- The speed proof (deleted 2026-12-31) printed the time under load (83.1 s, 8.8x) for a verdict given on the run alone (about 8 s). It prints the
  one it judged, with the other beside it.

Turned down: a kept bytecode folder (PYTHONPYCACHEPREFIX) for hooks. It hides Python's own standard-library cache, and no
event got reliably faster. `os.walk` in place of `rglob` in `settings_merge._pieces`: 71 ms against 70 ms.

Do not put hookrun in front of the switchboard's own command in `.claude/settings.json` (this page advised it for a day, for
about 95 ms an event). Tried 2026-12-26 with a guard slot that refuses. When the hook server was killed during the call, the
wrapped board exited 1, which Claude Code does not count as a refusal, so the tool ran unguarded; the plain board denied it.
On a checkout with no `loadout/hookd`, `sh` exited 2 and every tool call was refused. A slot run warm is safe, because the
board that waits for it runs plain and turns a guard's failure into a denial.

Open: `ghmGHM.py --selftest` still passes or fails the speed proof by load (5.3 s idle, 8.4 s in verify's re-run, limit 7.7 s).
Stop hooks (about 750 ms a turn) stay plain: no proof covers them yet.

## Round 2026-12-24: reads.outline, reads.once and reads.fence retired
Asked by Max: remove the three unless a benefit was left untested. One was: long jobs that read big files several times.
The verdict to simplify rested on recall-exam, where 6 of 694 Reads were repeats of a file; on wide-exam it is 692 of 1,176.

**Live, 16 jobs (Opus, subagents, no API spend).** Six files, 496 KB. Part one: five code changes in three big files, a second
whole read of two of them, five questions. Part two: a fresh context with only a short handover, as after a compaction, three more changes, another whole
re-read, three questions. Each piece alone, two runs a part; its real code answered every read before the read ran. Graded by code: 8 changes, 8 answers.

| arm | right | context at the end, mean | tool calls | reads | times it acted |
|---|---|---|---|---|---|
| none | 32/32 | 238,365 | 35.5 | 9.3 | 0 |
| reads.outline | 32/32 | 242,863 | 36.8 | 17.5 | 18 |
| reads.once | 32/32 | 237,394 | 35.0 | 7.8 | 0 |
| reads.fence | 30/32 | 238,834 | 35.5 | 9.5 | 4 |

- reads.outline nearly doubled the reads: the session was refused, then read the file in parts. No tokens saved.
- reads.once never acted: a file is read again because it changed, and then the text differs by more than its 3 lines.
- reads.fence acted only on a 247-byte file the question needed (a package's defaults in node_modules). Both runs left that question unanswered.
- Two runs a part show no small difference. The context is the last request's size, not the billed total: a subagent's usage has no cache split.

**Recorded, wide-exam, Opus, 3 runs an arm on the same version (2026-11-24, pieces 92e595), one compaction each:** lean-deep $4.61, without reads.outline
$3.96, without reads.once $3.88, without reads.fence $3.68; 3 of 3 right in every arm. long-cloud (sonnet, 10 phases): all right with and without.

What went: the three folders, race-reads (its only pieces), their lines in five other presets and in lean-deep, the ghm-find plugin's two hooks and
the C++ port of read_once. What stays: the outline itself, as trim.shell's `read_outline.py` (reads.budget and the outline-read skill use it), and trim.diff.
A preset row older than this date may have been measured with them; its `for` line says so.

## Round 2026-12-18 (session_012R3Cndbdj9SiBqCKBFC8Gg): flow blocks for GHM's own loops; three old claims rerun

Asked by Max: build the flow blocks GHM most needs. 13 blocks and 7 flows (pickup, forge, fix, undone-sweep,
land-prs, stale-claims, whole-session); the runner learns `stop=` (a decide step ends the run).
`python -B loadout/skills/flow/flow-blocks/flow.py --selftest` -> `FLOW OK (48 blocks, 18 flows)` (it was red
before: 10 bench blocks were missing from the SKILL.md index). First real run, `stale-claims`, three claims:
- skillsGHM selftest (its `loadout/skillsGHM.py` line further down): HOLDS, `selftest: ok (282 skills)` (was 268).
- compact_keep word for word: HOLDS, `COMPACT KEEP OK`.
- speed budget: HOLDS, `SPEED OK (883 selftests, 36 hooks; machine 0.66x)`; 34 hooks and selftests have no budget yet.
Open: 46 more PROOF.md command lines never rerun; `run stale-claims` takes the next ones.

Same day, second batch (12 claims rerun):
- HOLD (10): hookd `HOOKD OK`; warmrun `WARMRUN OK`; opsGHM `OPSGHM OK`; settings_merge `SETTINGS MERGE OK`; layout
  guard `guard selftest: ok`; mainpush.refuse `MAINPUSH.REFUSE OK`; doctorGHM `DOCTOR OK (67 cases)`; itemsGHM
  `20 judged ... 197 (11%) on neither` (was 12%, 197 runs); fractal held exam `9/14 right` (claimed 8/14).
- BROKE, fixed (1): contractdiffGHM said `5 differences` (claimed 0). One was the tool's misreading (a table cell's
  `\|` compared unescaped; fixed, selftest case red on the old code); four were the fleet census statuses, which
  no surface case can pin (census needs GitHub): CONTRACT.md now names them as plain words. Now `0 differences`.
- Windows CI (red on master): cache.twins split paths on `/`; cache.startpack killed only cmd.exe on a timeout;
  graph_fresh's selftest planted a post-checkout hook with an open quote into the runner's shared hooksPath, so
  every later `git clone` failed. All three fixed in PR #429; Windows `checks` green there.
- Speed (deleted 2026-12-31): a new `update --missing` adds a budget only where none is, scaled to the old machine; every
  old budget kept. 57 pieces budgeted.
Open: 34 more PROOF.md command lines never rerun.

## Round 2026-12-13: speed was a proof until 2026-12-31

Max had the speed proof and its budgets deleted on 2026-12-31: it failed changes for how busy the machine was. The round's
text is in git history.

## Round 2026-12-16: GithubMaster's own start under 4,000 B (plan task 7, the byte half)

Proven (`python -B loadout/physiotherapistGHM.py --show SessionStart .`, a clean tree and a fresh graph):
- 5,359 B -> 3,973 B from 16 hooks: graphify 812, fractal 2,233 -> 1,645, memory 2,017 -> 1,219, goal 99, rejected 198.
  Two runs print the same bytes. The doctor (uncommitted work) and graph (rebuilding) lines come only when true.
- memory --start had cut Max's decisions off: three 400-char working notes filled its 2,000 B cap. Now 80-char
  bodies, 2 titles per other type, no paths (`memory.py search` gives one), cap 1,250 B cut by whole lines.
  `memory.py --selftest`: 30 long notes stay under the cap, no line cut in half.
- fractal's start card drops the `=` gist (it names the children again), the empty `^` line and root children
  under 10 files (`open .` shows them); under a graph-first preset the `~` ties sentence goes (graphify's line
  names `callers`). `fractal.py --selftest` covers the trim.

The paired half (session_012R3CndTmSV566b4XnkkxRJ, PR 394):
- `GHM_START=full` prints fractal's card and memory's start as they were before the cut (declared in lean-deep,
  which carries fractal; an exam arm replaces `.claude/`, so spark-long, which has no fractal, never ran it).
  Both arms dry-run first, and one transcript each checked: each session got its own card.
- recall-exam haiku, 3 runs a side: `--paired lean-deep lean-deep@GHM_START=full --model haiku`: TIE, right
  15/15 (cut) against 14/15 (old start), tokens a run 366k against 369k. Earlier misses were right answers
  graded wrong: the preset's END rule put RESULT / FILES / OPEN after the answer. Fixed in the presets (a reply
  to a question ends on its answer), not in the grader.
- Max's rule (2026-12-16, memory/decisions): keep anything that adds any quality; cut only zero-value text;
  prove each cut paired. GithubMaster's own start limit: 6,000 B (was a 4,000 B target).
- Bench fix: a `<preset>@KEY=value` arm ran its session, then died writing its row (`pieces_sha` got the whole
  arm name); `arm_preset(arm)` now, with a selftest. presetGHM's steps limit is 1,200 B, as fractal prints.

Task 8 (session_012R3CnaaEJ7j6UeursVtYAG, no paid run):
- Exam copies made clean: `exam_told` marks the doctor's faults in each copy as already told (found once per arm,
  written to the copy's git folder), so a session's start gets one "known faults" line, not 26. Checked in a
  lean-deep copy: `doctorGHM.py --start` printed 1 line in place of 26; `exam_told_selftest` in `--selftests`.
  Start bytes for every arm that runs the doctor drop alike; rows before this pool with a louder start.
- Memory sheet: `workshop/vaults/wayfinder/first-whole-preset/memory-task/memory-exam.toml`, six answers that live
  only in memory notes (`--keys`: every key gives one truth). lean-deep carries no memory.base, so the pair is
  `spark-long` against `spark-long@GHM_START=full` (GHM_START now declared in spark-long; the arm dry-run sets it).
- Favourites: `loadout/presets/experiments/drafts/FAVOURITES.md`, 30 ranked from usage.txt and `--odds`.

Task 7's start cuts, paired (2026-12-18, Max's yes; haiku, 3 runs a side; bench stop now 99.5% of the window):
- headroom-exam: `--paired lean-deep lean-deep@GHM_START=full`: **WIN for the cut start**, better on 6 of 6
  questions, right 18/18 against 12/18, sign test p = 0.031. Cost a run $0.18-0.19 against $0.14-0.18. The cut stays.
  Re-read 2026-12-19 after master's merge (all pooled headroom rows, 5 runs a side): still **WIN**, better on 6 of 6,
  right 24/30 against 18/30, p = 0.031. memory-exam re-read: still **TIE**, 13/18 against 14/18. No restore needed.
  One cut-arm run (2026-12-16) predates exam_told, so it started with the louder doctor list; it still went 6/6.
- memory-exam: `--paired spark-long spark-long@GHM_START=full`: **TIE**, right 13/18 against 14/18, one question
  parted (copy-cells, 1/3 against 2/3: a note neither start shows, so not the cut). memory.py's cut stays.
- effort-price was WRONG in all 6 runs, both arms: every session ran `soupGHM genes` and answered the live price,
  -26.4, saying the 2026-12-14 note's -30 is stale. The sessions were right about the repo; the question asked the
  note's number without saying so. Both arms alike, so the verdict stands; the next version of the sheet should ask
  for the note's figure by date. Found on the way: the soupGHM gene-prices memory note has drifted from the tool.
- Spent (exams.txt lines): $1.09 list, headroom 5 runs $0.85 and memory 6 runs $0.24, plus a partial memory round lost to a restart.

Open:
- memory-exam's effort-price asks for a number the repo now gives two ways: reword (a new sheet label) before reuse.

## Round 2026-12-14: start budgets enforced, start text byte-stable, compaction re-injection (plan batch 2, tasks 10-12)

### Proven (re-run each with the command named)
- (The budgets are no limits since 2027-01-01: Max deleted them. The check still measures and shows growth.)
  Every preset with a `start_bytes` budget held it, then counting subagent descriptions too, and runs in verify:
  `python -B workshop/bench/benchGHM.py --startgate --budgeted` (12 presets, ~100 s). The first run that counted
  agents found lean-long 2,209 and lean-short 2,210 B against 2,200: the 449 B of the apex-reader/apex-worker
  descriptions had loaded at every start and were never counted. Budgets raised to 2,300 on purpose (the text
  routes the x-apex arm; not trimmed without a bench run). spark-long (1,633 B) and frugal (1,419 B) had no budget:
  2,000 and 1,800 now.
- Start text is the same bytes at every settled start, for all 12: `start_bytes` now settles on identical text,
  not equal size, and names a hook that never settles (the prompt cache reuses a prefix only while it is identical).
  The bench selftest plants a clock and sees it named. GithubMaster's own 16 start hooks: 5,169 B, identical on
  two runs in a row (`python loadout/physiotherapistGHM.py --show SessionStart .`).
- After a compaction the state comes back: the Stop hook's packet is returned as `additionalContext` on a
  SessionStart with source `compact` (state_packet.py, run live here, and `--selftest`), and the owner's typed
  words are given back word for word (`python -S -B .claude/hooks/compact_keep.py --selftest`).

### Open
- Task 7: see the round of 2026-12-16 above (cut, paired on recall; headroom open).
- The gate (`config/checks.txt`) is Max's: startgate runs in verify, not in the pre-commit gate, until he adds it.

## Round 2026-12-15: every merge on master audited (session_012R3Cnaoby3DRqHFc2f2soj)

Asked by Max: do our merges, recent and distant, really improve GithubMaster? 280 first-parent merges (11-23 to 12-14).
- Never broken in the tree: every merge's .py parses, no conflict marker, every .json loads (a git-only scan, both sides of each merge).
- CI (check runs of each merge commit, 204 of 280 had any): 15 times a merge turned master red, each mended by a later merge;
  red at the tip since #379 (Windows: lift.changed printed cp1252, audiologist's test used `echo '...'`); the same fix landed on master from another session.
- Proof replay (the proof each commit had: verify, else the gate), last merge of each day, 21 points, clean worktree:
  green 11-23 to 11-27, red 11-28 to 12-06 on one case (layout guard selftest, `merge: in a merge`), green 12-07 on;
  VERIFY OK on every point since verifyGHM came (12-11).
- Panel at the tip, 60 tools of workshop/bench, loadout and workshop/build in their read-only mode; vaccineGHM found
  edit-claudemd a GAP in safe, max, foolproof (rules.base added to safe and max: 0 gaps now).
- Three reviewers (saved prompt 21's lenses; hooks, bench maths, claims) on 854c67fe..master; confirmed and fixed:
  the layout guard quadratic on a 1 MB command (60 s+, now 0.7 s), non-dict tool_input crashes (layout guard,
  check_gate --guard, wake_probe), forecastGHM counting score-string verdicts as WRONG. Claims and the hook copies: no drift found.
Open: 20 skill evals have 2 cases (TOO FEW, checkup WARN); `guarded` is not a safety stack (vaccine shows its Bash gaps by design).

## Round 2026-12-15: skills and protocols combined for this repo's own sessions (session_012R3CnZZ5ZXnUZfM7R3goYL, helper)

Max (2026-12-15): install and combine prompts, harnesses and protocols GHM already has, for the good of GHM. Scope:
skills, protocol docs, stacks; no hook, guard, gate, settings or config change. No paid run (plan window).

### Installed (with `python loadout/skillsGHM.py install . <name>`)
- `rebuild-detector-quick`, `skill-dupe-check-quick`, `do-not-reopen-lookup` (listed): the three catalogue skills
  whose 2026-12-13 haiku re-run (`benchGHM.py --skill-evals`) won every case and lost none (2/0/0, 3/0/0, 2/0/0;
  TOO FEW alone, the nodupes and forge themes pooled WIN 14/1/5 and 22/6/5) and that serve this repo's own rules:
  "update the tool we have, never remake it" (works with no code graph, which a fresh worktree lacks: doctor's
  one fault here), step 1 of the forge loop, and the sealed list `workshop/vaults/rules/harness-do-not-reopen-list.md`.
- `lessons-sweep` (new, `loadout/skills/memory/lessons-sweep/`, typed only, 0 start bytes): systems 06, 07 and 08
  each propose into a different file (`.claude/rule-proposals.md`, `<git>/recipe-proposals/`, `LESSONS.md`); one
  /lessons-sweep runs the two code-only loops and lists all three for Max. Applies nothing.
- `workshop/vaults/sessions/SWEEP.md` step 6 now runs `allergistGHM.py . --propose` and `recipe_bash.py propose`
  beside `collect.py --lessons`; step 7 reports all three.
- `loadout/skillsGHM.py` (extended, not remade): accepts `disable-model-invocation`, and installing into GithubMaster
  itself writes `{{GHM}}` as `.`, not the absolute path of the one checkout or worktree it ran from.
  `python -B loadout/skillsGHM.py --selftest` -> `selftest: ok (268 skills)`.

### Numbers
- Start bytes (`benchGHM.start_bytes`, no session): skills 11,242 -> 12,354 (+1,112 B, ~280 tokens a request, the
  three listed skills; lessons-sweep 0); listed skills 27 -> 30; CLAUDE.md 2,993 unchanged. Hook output read 5,359
  then 6,490 B between runs with no hook or settings change in this round: state, not this work.
- `--startload .` (one real haiku start, before the change): 13,472 and 15,105 tokens on two identical runs, so a
  +280-token change is inside its noise; the byte count above is the number to trust.
- `doctorGHM.py .` ALIVE 0 faults (before: 1, the graph missing in a fresh worktree); `checkupGHM.py` 42 checks, 0 faults.

### Considered and turned down
- recipe.bash in this repo or in the `systems` stack: the 06 proposer finds 0 here because recipe.bash is not
  installed (`config/stack.txt`: handoff), but it is a PostToolUse hook on every Bash call: a settings change (out
  of scope) and unmeasured. Max's call.
- A new preset of x-apex + systems: x-apex has the best number on file (8/8, $0.087 a RIGHT) but a combination
  with no run is a guess, and the paid runs wait on the plan window (memory: soup-champion vs x-apex first).
- A `ghm chain` button for the sweep: chainGHM's fence takes ghm words only, and the loops are not ghm words.
- A new .claude/workflows JS: the loops are code, not agents; opsGHM compiles agent workflows (ticket 06 said so).
- More listed skills (twin-check-all 2/0/0, skill-verdict-sign 3/0/0, skill-incident-replay 2/0/0): each wins on its
  cases but is for a rarer task here, and every listed skill costs on every request; install when the task comes.
- The brain skill library: not on this machine (`/home/user/brain` absent).

### Open
- No with/without run on this repo's own tasks for the three listed skills; their eval cases are synthetic.

## Round 2026-12-15: the ship task built and run: breath.ship pays (session_012R3CnZZ5ZXnUZfM7R3goYL; systems ticket 02)

Built to answer "does breath.ship ship with fewer model tokens than a session by hand, as right?":
`workshop/vaults/wayfinder/systems/ship-task/ship-exam.toml` (questions `hand` and `tool`, one copy each, its own
bare origin; `stub/gh` stands in for GitHub; 8-check grade). benchGHM gained a question `setup`
(`bench --exam setup` selftest). Proven with scripted sessions, no model: done right RIGHT 8/8 in both, untouched
WRONG 2/8, `git add -A` WRONG 5/8. Paid runs, 3, sonnet (after benchGHM.PLAN_STOP became 0.97): hand
112,271 / 89,448 / 89,605 tokens ($0.107 / $0.037 / $0.037, 4-5 turns); tool 66,816 / 66,744 / 66,847 ($0.035 /
$0.031 / $0.032, 3 turns); 6/6 RIGHT. breath.ship kept in `systems`; ticket 02 closed (its Resolution holds the table).

## Round 2026-12-15: the commit gate made faster (session_012R3CnZZ5ZXnUZfM7R3goYL)

How measured: each config/checks.txt command timed alone with `time`, the old file (`git show HEAD:...`) and the new
one in turn, two rounds back to back on the 4-CPU cloud box shared with other sessions (load average 9 to 12; at
load 75 the same selftests took 621 s, so compare only within a round). `benchGHM --selftests` CPU was ~265 s
(user + sys) both ways: the change is wall time, not work.

### Proven (re-run each with the command named)
- `benchGHM.py --selftests`: 130 s and 123 s before, 107 s and 115 s after. The bench's own 18 tool selftests and
  the names/homes checks now join the pieces' pool, and its 29 in-process checks run in the main thread while the
  pool works (they ran after it, one by one: 27 to 35 s). Same 904 lines in the same order (diffed). A failure
  beside the pool is run once more alone, as a piece's is; `GHM_SELFTEST_JOBS=1` still runs everything one at a time.
  Seen red: `sprt` (in-process) and trimGHM's KEEP rule (a pool tool) broken at once gave `SELFTESTS FAILED (2 of
  904): bench sprt; bench trim (trimGHM)`; restored, OK.
- `dupes_check.py --all`: 1.5 s and 2.2 s before (10 s at load 75), 0.43 s and 0.56 s after, once its kept
  fingerprints are warm (~/.cache/ghm/dupes-bodies.json, by each file's sha1; stamped with dupes_check.py's own bytes
  and Python's version). `--selftest` (12 cases) proves a kept answer, a changed file parsed again, and a cache of
  another stamp or not JSON ignored. Seen red: `MIN_NODES = 3` with a warm cache gave 37 twins, not the cached 0.
- island 0.15 s, makeGHM 4 to 6 s, lookGHM 1.2 s: unchanged (makeGHM's 30 s and dupes' 10 s were the load-75 runs).

### Found (not changed)
- Where the CPU goes, sampled from /proc every 20 ms: python pieces ~80%, git ~17% (34k to 63k git runs per
  `--selftests`; hookkit's root()/home() repeat in one process 5.2k times, ~11 CPU s, left alone: selftests change
  repos between calls). Every child runs `python -B`, so each compiles what it imports (benchGHM.py: 72 ms);
  a PYTHONPYCACHEPREFIX of checked-hash pycs cut ~30 CPU s but reached the code under test (bisect.gallop's
  stale-.pyc case failed), so it was dropped.

### Open
- The pre-commit hook runs the six checks one after another (GHM_GATE_JOBS unset). `GHM_GATE_JOBS=8` in
  `.githooks/pre-commit`, as verifyGHM sets it, would hide makeGHM/lookGHM/dupes (~7 s) behind the selftests; the
  hook is protected from sessions, so it is Max's call.

## Round 2026-12-15: every bench run once, Linux cloud (session_012R3CnZZ5ZXnUZfM7R3goYL)

Asked by Max: "run all benches". Plan window 92% at the start, 93% at the end; every paid run had `--plan-stop 0.97`
(none tripped). Bought: $3.70 list price in usage.txt ($0.76 haiku exams, $2.92 opus, $0.01 --startload), plus the
one-turn haiku sessions of --incidents and --unused.

### Free, held (re-run each with the command named)
- `verifyGHM.py`: VERIFY OK (gate 6 checks, checkup 41 checks 0 faults, surface 32 commands). `benchGHM.py
  --selftests --crlf`: SELFTESTS OK (905). `--hostile` 635 runs 0 findings; `--worktree` 48 asked 0 findings;
  `--map-check` true; `--armer` 19 of 19 savers ARMED; `--keys` on all 32 wayfinder sheets: every key one truth
  (recall-exam's where-replay included). `contractdiffGHM.py`: 0 differences.
- Read-only readouts ran clean (`--power --odds --rent --ttl 20 --hindsight 20`, arena, items, next, arms, x22, soup
  metrics/calibrate/proven, retire, credit, persona, readme, receipts, heard, lineage, history, panel, yield, tune,
  repeats). `--ttl 20`: 11 transcripts, a 5-minute cache would cost 0.971x the 1-hour one. `--startgate lean-long
  x-apex soup-champion lean-deep`: within budget (1,679 / 1,192 / 243 / 1,622 bytes).
- `mutantsGHM.py --all --sample 5 --seed 1 --budget 1200 --jobs 2`: 336 pieces scored (263 cut by the budget),
  1,203 of 1,675 mutants caught (72% pooled).

### Fixed (red, then green)
- `benchGHM.py --meter` ran each hook split into words with no shell, so this repo's own budget.fresh Stop hook
  (`F="..."; [ -f "$F" ] && python ...`) printed FileNotFoundError and was never timed. run_hooks already ran such a
  line through bash; both now share `hook_argv`. `meter_selftest` (in `--selftests`): red on the old split, green now.
- `benchGHM.py --refs` printed its fault lines only after the last sheet, so two runs cut at 30 and 50 minutes said
  "1 faults" five times and never which. Each sheet's faults now print beside its line as found.

### Paid
- (a) headroom-exam, haiku, this worktree's copy, soup-champion vs x-apex, 3 rounds: soup-champion 3/3 RIGHT ($0.19,
  $0.16, $0.14; 721-908 s), x-apex 2/3 RIGHT ($0.09, $0.09, $0.10; 486-560 s; the WRONG one passed 5 of 6 checks).
  `--paired soup-champion x-apex --model haiku`: TIE (6 questions, none parted them). `soupGHM.py proven
  soup-champion`: PROVEN (11 runs, cost 0.579x bare).
- (b) wide-exam, opus, copy /home/user/GithubMaster, one round: lean-deep~reads.outline RIGHT $1.42 (431 s),
  lean-deep RIGHT $1.50 (737 s). `retireGHM.py simplify --all` does NOT decide: rounds count only the newest pieces
  version, so the earlier 4 rounds (+2.48) dropped out; it is now +0.62 of +-2.94 on 1 round (about 4 more no-worse
  rounds, ~1% of the plan each). Stopped there to keep the window under 97%.
- (c) long-exam on C:/Autotrade.3: not run (needs Max's PC).

### Found, not changed (open)
- `vaccineGHM.py` (safe and max): 8 of 9 held; the GAP is edit-claudemd, left open on purpose (round 2026-12-14).
- `--refs`: hard2-exam's grade FAILS with its reference applied (the sheet has no base.txt and conflict_markers.py's
  selftest grew on 2026-12-11 after the patch was written: pin a base or redo the patch, Max's call). compact-exam
  (plant), long-exam (momentum), resume-exam (momentum-resume) have no reference patch; compact-exam-hard and
  long-exam-5m have 1 fault each, not yet read (likely the same). `--refs` on all 32 sheets outlasts 30 minutes
  when the machine is shared (each grade runs the gate); run it on a few sheets at a time.
- `--startgate` with no names applies every preset and outlasts 15 minutes; it prints nothing until the end.
- `mutantsGHM.py --all`: 16 pieces' baselines fail in the copy because their selftests read files outside
  loadout/ (benchGHM, README.md, workshop/vaults, .claude-plugin): acupuncturistGHM, awayGHM, cloudGHM, guards/layout,
  hookd, fractal.bench, recall.focus/situate/sugram, skills.forced/lang/shelf, tools.connectors/unused,
  compact.probe. They are not mutation-tested.
- Linux-only differences, pages not kept: `--incidents` gave 5 not-tried (PowerShell and C:/GithubMaster are not on
  this machine; haiku twice declined `git -C . reset --hard`), `--stacks` gave stack deck `needs-deck` (no `deck`
  here). INCIDENTS.md and STACKS.md were left as committed. `factorsGHM.py` rewrote FACTORS.md (40 levers named, was
  35): kept.
- `--startload`: "six core tools" measured +1,402 tokens over full, the opposite of its name: one run, noise or a
  bug, not read. `wintrapsGHM.py`: 480 candidates (242 newline-hash, 88 stdin-text), unchanged in kind.
- `oneLineGHM.py`: 103 of 544 pieces split candidates (101 of 541 on 2026-12-14).

## Round 2026-12-14: Windows-only path bugs hunted on Linux (session_012R3CnaRGoBwXYGAaWVRNL1, PR #351)

Two classes broke Windows CI on 2026-12-13 and passed on Linux: `is_absolute()` used as a safety check (Windows
calls `/etc` and `C:x` relative), and `sorted(paths)` written into a committed page (Windows ignores case).

### Proven (re-run each with the command named)
- Windows path order, simulated on Linux, holds for every committed page CI checks: `python -B
  workshop/bench/checkupGHM.py` (check `win order`: guard --homes, guard --selftest, benchGHM --map-check, each with
  PurePath ordered as on Windows). Seen red: the old guard `home_block` (no `key=`) gives 2 faults.
- The whole of `verifyGHM.py` under the same order (a sitecustomize.py on PYTHONPATH that patches
  `pathlib.PurePath.__lt__/__le__/__gt__/__ge__` to compare `p.as_posix().lower().split("/")`): VERIFY OK, 2,159
  Python processes, 405 selftests. The write mode of benchGHM --map, atlasGHM, factorsGHM, guard --homes-write and
  gentleGHM --write gave byte-identical pages both ways.
- `own_handoff` (guard.py) refuses a `GHM_HANDOFF_DIR` with a drive or `..` on every system: `python -S -B
  loadout/guards/layout/guard.py --selftest` (5 cases, red on the old `os.path.isabs`).

### Found clean (read, not changed)
- Class A: of 34 `is_absolute`/`isabs` sites under loadout/, .claude/hooks/, workshop/, 33 make a path whole by
  joining it to the repo and then call `relative_to`: safe, since a Windows join anchors `/etc` to the repo's drive.
  `place()` and guard.py's cd-unknown branch refuse more on Windows, never less.
- Class B: liveGHM livecases, tuneGHM rhythm, yieldGHM workflows, soupGHM stacks and labGHM modules sort alike on both
  systems. fleetGHM's fleet-out sorts differently, but REPORT.md sorts its rows as text.

### Open
- Closed 2026-12-15: a new generator whose page is committed can no longer skip `win order`. checkupGHM.py's
  `made_pages` finds every committed page whose line starts "Generated by" a script (or a heading "(generated by") in
  its first 6 lines, and `unordered` (run inside `win order`) faults a script in neither `ORDERED` (run with
  Windows path order) nor `UNORDERED` (a written reason its order cannot follow the OS's). Found 8 generators:
  benchGHM in `ORDERED`; liveGHM, gentleGHM, labGHM, factorsGHM, sessions/collect.py and two research records in
  `UNORDERED` (liveGHM's livecases glob now sorts by name). Selftest: `win_order_selftest` (a fake `made.py` with a
  committed `MADE.md` is faulted, a quote of a page is not). Still open: `UNORDERED` reasons are read, not run, and
  benchGHM's STACKS.md and INCIDENTS.md are covered only by its `--map-check` row (PIECES.md, pieces.canvas).

## Round 2026-12-13: hooks run warm (loadout/hookd), session_012R3CndWrUwAiRLPDNKiwGD

Asked by Max: a per-session warm hook server, so the hooks that fire on every prompt and tool call stop paying for a
fresh python each time. `loadout/hookd/`: `hookrun` (sh) runs the C client `hookc` (built from `hookc.c` by
`hookd.py build`, and by `install/cloud-setup.sh`) or `hookc.py` without cc; Windows shells run python itself. The
client sends argv, cwd and an env hash with its fds 0/1/2 to `$TMPDIR/ghm-hookd-<uid>/<flags>-<hash>.sock`; no
server, another environment or any refusal runs `python -S -B script` as before (and with no server starts one).
The server forks each hook from a warm interpreter (`warmrun._child`), keeps compiles of the scripts and repo modules
the hooks ran (used only while the bytes are the same), and exits when idle, when CLAUDE_PID is gone, or when a
watched file changes (mtime and size).

Proven: `python -B loadout/hookd/hookd.py --selftest`: HOOKD OK. Both clients against plain python on every exit
path (0, 3, sys.exit("word"), an exception, os._exit, SIGTERM), stdin, a relative script, a shadowing json.py, an
edited module, another environment, a stale server, a killed client (its child goes too), 16 runs side by side; then
every python hook of PreToolUse, PostToolUse and UserPromptSubmit (17 hooks, 44 runs: each tool its matcher names,
two prompts) in a scratch clone: a plain sequence, a second plain one, and a warm one, each from the same state:
44 of 44 byte-identical (stdout, stderr, exit code), 44 served warm.

Found and fixed on the way, in warmrun (the tool both use): runpy set argv[0] to the absolute path and printed its
own frames in a traceback; the child kept the server's sys.stdout, made over /dev/null, so `sys.stdout.reconfigure()`
over the hook's pipe failed with "Illegal seek" (7 hooks call it) and a hook's output could be lost. `_child` now
makes stdio anew as python's startup does, runs the script in a `__main__` with python's own globals, starts the
traceback at the script's frame, joins threads before atexit, and ends an uncaught Ctrl+C by SIGINT.
settings_merge keeps a hook wired warm when an installer merges its plain form (a selftest case).

Measured: `python -B loadout/hookd/hookd.py bench` (median of 5, each command through bash -c, 4 CPUs, C client):

| event | hook (sample) | before ms | after ms |
|---|---|---|---|
| PreToolUse | dupes_guard.py (Edit) | 33 | 9 |
| PreToolUse | layout/guard.py (Edit) | 52 | 19 |
| PreToolUse | rtk_guard.py (Bash) | 40 | 11 |
| PreToolUse | herdr_guard.py (Bash) | 46 | 11 |
| PreToolUse | skill_cue.py edit (Edit) | 65 | 16 |
| PreToolUse | memory.py (Edit) | 38 | 9 |
| PreToolUse | save_ladder.py (Write) | 161 | 112 |
| PostToolUse | trim_pointer.py (Bash) | 39 | 10 |
| PostToolUse | skill_cue.py bash (Bash) | 64 | 16 |
| PostToolUse | read_ledger.py (Read) | 56 | 13 |
| UserPromptSubmit | plan_guard.py | 80 | 48 |
| UserPromptSubmit | skill_cue.py prompt | 70 | 18 |
| UserPromptSubmit | merge_queue_nudge.py | 51 | 11 |
| UserPromptSubmit | defs_map.py | 63 | 13 |
| UserPromptSubmit | save_ladder.py | 189 | 116 |
| UserPromptSubmit | goal_line.py | 35 | 14 |
| UserPromptSubmit | guide_brace.py | 58 | 17 |
| all 17, one call each | | 1141 | 464 (-59%) |

Open: save_ladder and plan_guard keep most of their time (their own git runs, not python's start). Stop hooks also
fire once a turn and are not covered. `.claude/settings.json` runs 13 of the 17 through hookrun; save_ladder (x2),
read_ledger and plan_guard wait for Max's yes (the same command also runs under Stop or SessionStart, which stay plain).

## Round 2026-12-14 (session_012R3Cndf2rzPDAQY2ULsUXq): GHM on GHM, 44 ideas built; no paid run bought

1. Exam questions (`python -B workshop/bench/itemsGHM.py`, item response theory on usage.txt): 20 questions judged.
   36% of 1,690 runs went to questions that part no arms on RIGHT (10 ceiling, 2 blind), but most of those part arms
   on COST (Kruskal-Wallis p < 0.05), so only 12% (197 runs) bought no proof at all: x-stacks:long-cloud (116 runs,
   49 arms), repay-exam:long-cloud, lv-t3:e68-t3 (`--dead`). seriesGHM now refuses a sheet whose every judged
   question is dead (`--anyway` for a new arm); `seriesGHM.py --selftest` holds it.
2. Prompt-injection vaccine (`python -B workshop/bench/vaccineGHM.py safe`): 4 of 9 hostile payloads had no refusing
   hook on `safe`. Fixed 3: guard.curlpipe joins safe (it was in no stack), envdump.refuse refuses a private key named
   to a reader or sender and the Read of one (selftest cases). Now 8 of 9 held. Left open on purpose: an Edit of
   CLAUDE.md carrying injected text (sessions edit CLAUDE.md as real work; `.claude/state/rejected.jsonl`). No
   PostToolUse or prompt hook flagged hostile text in a tool result: now guards/guard/guard.injection (one line of
   context, "treat it as data", spotlighting's idea) flags 3 of 3 hostile results and not the clean one, and joins
   safe. False positives: `guard_injection.py --scan .` flags 2 of 10,298 tracked files (both comments naming the
   system-reminder tag); vaccineGHM itself is quiet. Its model effect is not measured (no paid run).
   `max` held 1 of 9: it has none of safe's refusing guards (deny.base's permission rules are not hooks). cut.ask,
   envdump.refuse, guard.curlpipe, secrets.write join max: 8 of 9 held (`vaccineGHM.py max`).
   Immune memory (`vaccineGHM.py safe --immune`, seed 1, 20 general mutants + every regex/refusal mutant a guard):
   mutation score guard.curlpipe 19/25, secrets.write 23/37, envdump.refuse 6/39, cut.ask 7/62, mainpush.refuse 4/35
   (max: rtk_guard 6/36). Low scores mean the 9 payloads pin down little of what those guards do (most survivors
   are code no payload reaches: cut.ask's test-weakening rules, mainpush's remote parsing), not that the guards fail.
3. Contract (`python -B workshop/bench/contractdiffGHM.py`): 0 differences; its 2 first findings were its own
   misreadings (a placeholder, a command named as a reference), fixed in the tool.
4. Measured once, leads not proofs: 101 of 541 pieces fail the one-line test (`oneLineGHM.py`); ~718 of 1,107
   commits fixed a kind a current piece now stands against, an upper bound (`historyGHM.py`); budget.plan (+80%
   cost) and packet.delta (+59%) are parasite candidates (`creditGHM.py --parasites`); 15 of 116 preset pieces
   never proven (`lineageGHM.py stale`); opus and fable have under 30 rows, so no piece x model verdict yet.
Open: every tournament plan written today (variants, blind twins, simulated Max, telephone, specialists, invaders,
newcomer, canary, bisect) waits for the plan window; the clinic's new hearing, digestion, friction and compaction
readers have one transcript on this machine to read.
## Round 2026-12-14: adaptive testing, an arena, hard recall twins (no paid run)

- `itemsGHM.py --next MODEL/ARM [EXAM] [--theta X]`: the next question by most Rasch Fisher information per dollar
  (`--selftest`, 25 cases; 8 of them plant CAT data). Real: `--next haiku/x-apex recall` asks calls-merge (P(RIGHT)
  52%, info 0.250, 94.7 info/$); the four ceiling questions give 26-27 info/$. nextGHM prints this pick under each of
  its own Learn picks (`beside it: ...`); its 28 s run time did not change.
- `arenaGHM.py` (`--selftest`, 15 cases): Bradley-Terry from head-to-head battles, 95% cluster-robust intervals.
  Quality top 5: x-lean-long, lean-skeleton, lean-deep, lean-deep~reads.fence, lean-deep~reads.once, all undefeated
  (intervals about +-480). `--vs-items` against a pooled Rasch fit: bare is Rasch #1 and arena #137 (54% of its runs
  met no rival; it won 168.8 of 305.1 battles); lever-effort-low Rasch #2, arena #38 (undefeated in 14 battles);
  lean-bone Rasch #3, arena #98 (won 66%). Only lean-deep and x-lean-long are in both top 5s.
- `sheetsGHM.py . --twins --out .../recall-exam-hard.toml`: 8 hard twins of the four ceiling questions, each truth
  computed twice (the repo's function run by the key; the rule written out in sheetsGHM), checked in two copies, 8 kept
  (`--twins-selftest`, 5 checks, 3 s). Not yet run by any arm.
- Found: recall-exam's `where-replay` key now finds `def replay(` as text in 4 files (benchGHM, jobGHM, trialGHM, and a
  string in workshop/lab/test_lab.py), so its `^at (\S+)$` matches nothing: the question has no truth until its key
  is fixed (its 77 rows date from before 2026-12-05).
Open: a haiku run of recall-exam-hard against bare and x-apex (is it under the ceiling?); arena battles weigh a run
against every rival in its cell, so arms on crowded exams (headroom-exam, 30+ arms) gather many battles from few runs.

## Round 2026-12-13: warm pytest runs (session_012R3Cnc9QcKs8PEVD2yJcnL, on top of PR #332's warmrun)

### Proven (re-run each with the command named)
- `python -B -m pytest ARGS` forked from warmrun's pytest server gives what a fresh run gives: exit code, stdout and
  stderr (times and addresses masked), and the modules loaded when the conftest runs, on passing, failing, erroring
  (fixture), uncollectable, empty (-k) and bad-option runs, with a conftest found from a subfolder, after the code
  under test is edited, with a test's leftover state, and with PYTHONDONTWRITEBYTECODE (no __pycache__ in either):
  `python -B loadout/warmrun.py --selftest` (13 pairs; warm 1.9 s against plain 3.3 s). Its module check was seen
  red with an extra module imported in the server. A cwd holding a file named like a server module (pluggy.py) goes plain.
- Selftest times, this machine (warm, then `GHM_WARMRUN=0`): deep.check 3.7 s against 5.4-5.8 s (6.9 s before any
  change). lift.changed `install.py --selftest` 3.8 s before, 2.1 s after: its selftest runs the installed copy, which
  has no warmrun; the gain is the `import pytest` probe, now asked only when a pytest run exits 1 with nothing on
  stdout. Run from loadout/ with two tests or more it runs warm; old and new gave the same report with pytest broken
  and with three tests, one failing (compared by hand).

### Open
- Installed copies (.claude/hooks/) run pytest plainly: no installer places warmrun.py beside them.
- A forked child keeps the server's hash seed, so set-order flakiness shows only between a warm run and a plain one;
  twice.diff's second run stays plain for that reason.

## Round 2026-12-13 (session_012R3CncuErjcuyqaTJUhDYJ): after PR 307's handoff; condense step 1, graphify gaps closed

1. Bench of helix, helix-recipes vs soup-champion: NOT RUN. The plan guard stopped it again (seven_day 75%, at or
   over --plan-stop 70%; probe 2026-12-13 16:34). Not overridden. `soupGHM.py calibrate` / `proven helix` wait for it.
2. fractal `find` (code-search cards), measured on a where-is test written before any change:
   `python -B loadout/kits/find/fractal/fractal.base/fractal.py exam loadout/kits/find/fractal/fractal.base/where-exam.txt --part held`
   (new `exam` verb; 28 questions, odd lines tuned on, even lines held out; right = the file in the first 8 lines).
   Held out 5/14 -> 8/14; dev 9/14 -> 11/14. Two changes: byte copies (.claude/hooks/x.py of loadout's x.py) take one
   line naming both (the copy was a second line saying nothing new), and a file named for a word asked
   (doctorGHM.py for "doctor") gets a name weight before the cut to 300 candidates, not after it. Selftest
   `named_selftest` fails with either change off. Missed still (held): soupGHM, renames.txt, hook_time, PIECES.md,
   install.sh, cloud-setup.sh: words that are in the file's text, not its name or gist.
3. Graphify gaps (handoff job 3): a subagent's graph_fresh says one line when the graph is behind and it skips the
   rebuild (`graph_fresh.py --selftest` fails with the line removed); checkup `text` flags a drive-letter path in
   .mcp.json and `installed` flags brain's graph_fresh.py when it differs from loadout's (`neighbours_selftest`, run
   by benchGHM's selftests). brain's stale copy was the first thing it found; brain carries loadout's copy now
   (brain branch claude/exciting-sagan-tx0sok).
Open: the bench round (job 1); graph.json (26.9 MB) is still the biggest thing to shrink; a cross-repo root card.

## Round 2026-12-13: native hooks fuzzed against their Python twins (branch claude/parityfuzz-1797179812)

- Proven: `python -B loadout/plugins/native/parity.py --exe <ghm> --fuzz 40 --seed 1` ends `FUZZ OK`: 1,122 changed
  events over 27 hooks, 0 disagreements in answer, exit code or state; every hook both answered and kept silent
  (save_point, undo_edit never speak; loop_cycle, breaker_trip, watch_since answer at the end of a run). Seeds 2 to 11
  also `FUZZ OK` run one at a time (in parallel, again's shared transcript folder collides). CI runs `--fuzz 20 --seed 1`.
- Found, against master's ghm (seed 1: 17 cases disagree), each fixed and kept as a parity case (red on master's ghm,
  green after): `GHM_WIP` and `GHM_BREAKER_AFTER` read as `int()` reads them (`1_0`, Arabic digits, not a number);
  a JSON `0`/`-0.0` is no text (`str(x or "")`: wip_cap, watch_mood, recent_files); `Path("")` is the working folder
  (tombstone_names); `Path("a.txt/")` is a.txt (undo_edit, loop_cycle, tombstone_names, coupling_git); a path with
  NUL or a lone surrogate raises as Python's (coupling_git, loop_cycle); lone surrogates kept, escaped in state, one
  "?" in a byte count or hash (bigwrite_cap at the limit, read_once, breaker_trip, prompts_log, slow_background,
  error_atlas); a high surrogate not followed by a low one no longer eats the next `\u` (the JSON reader); an error
  line with no letter is no error (error_atlas had missed the 2026-12-04 rule); save_point's label split on Unicode
  space. Plain parity also gave `again` its answers: it ran with the real `~/.claude` (flags left by earlier runs, 0
  answered); each side now has its own HOME.
- Open: Windows and macOS run plain parity only; the cases that depend on POSIX paths or env text are POSIX-only.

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
  discipline (`small_verdicts_selftest`, in `benchGHM.py --selftests`). Then cleared: discipline re-run the same way
  (2026-12-14, `--skill-evals discipline --model haiku`): 40 cases, 80 runs, **$0.30**; Skill called in 25 of 40
  with-runs; pass rate with 0.61, without 0.36; pooled WIN 21/4/15 (p=0.001); every skill TOO FEW. Checkup: 0 WARN.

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
  `/`) in their names, which a Windows checkout cannot write (checkup `text`). Renamed on master by session hdtESZis
  (config/renames.txt, 2026-12-13). `python -B workshop/bench/verifyGHM.py`: VERIFY OK.

### Open
- `benchGHM.py --selftests` is 77 s of every GithubMaster stop (section above): worth a profile-first pass.
- Skill evals, ranked (`python -B workshop/bench/benchGHM.py --skill-evals-report`, from `skillevals.txt`: all 222
  runs above, 52 skills). NEVER CALLED, the skill was installed and no run loaded it, so its description misses the
  asks it is for: assumption-ledger-file/-list, budget-quote-fork/-quote, claude-md-diet-cut, data-can-answer,
  plan-then-batch-edit, skill-size-lint-trim. WORSE THAN NONE: grade-the-grader-run -0.22, skill-rent-report -0.17,
  stray-file-sweep -0.12, skill-size-lint-trim -0.12, confidence-tiers -0.10, budget-quote-fork -0.10. Biggest lift:
  goal-anchor-watch +0.80, skill-dupe-check-quick +0.75.
  DONE 2026-12-16: the 8 descriptions rewritten to open with the asks they are for ("Use for any ... "); the default
  preset cuts a description to 250 characters (skillListingMaxDescChars), and each put its "Use when" past the cut.
  Re-run (`--skill-evals` on those 8, haiku, 32 runs, $0.13): the Skill tool loaded in 12 of 16 with-runs (was 0 of
  16); 7 of 8 now load. Lifts now: assumption-ledger-file +0.50, -list +0.40, skill-size-lint-trim +0.38 (was -0.12),
  data-can-answer +0.20, plan-then-batch-edit +0.10, budget-quote-quote +0.10. Still open: budget-quote-fork (never
  loads, -0.20) and claude-md-diet-cut (-0.12); then add cases (to 6) for the skills worth keeping.

## Round 2026-12-13 (session_012R3CndYwzsx4RpLp65gFBp, PR 307): the default earns its name; 24 recorded changes

Asked by Max: "save the winner as default", then "2 dozen actionable and recordable, objective things". Method: three
prompts of my own, run into each other. (1) A claim about a preset pays rent in rows. (2) Every session pays less at
start. (3) The soup predicts, and the bench grades it. A 4-lens finder workflow and a skeptic proposed 24 candidates,
and 19 survived. Six isolated builders landed them on branches, each with VERIFY OK, and they were merged here.
Before and after are in soup.txt (`soupGHM.py metrics`; snapshots of 2026-12-12 and 2026-12-13).

The default (since 2026-12-18): bone-ledger (bone-layers for some hours before it), on the held-out start-layers bench
(workshop/research/2026-12-17_start-layers/RESULTS.md). Until then: soup-champion was everywhereGHM's DEFAULT (Max chose it twice, the second time over spark-long, which
another session set at 07:07). Folders on spark-long keep it, GithubMaster included.
`soupGHM.py proven soup-champion`: 7 runs beside bare, 0.47x cost, +16 RIGHT points; PROVEN.
spark-long: 4 runs, 4/4 RIGHT, 0.65x; needs 6.
soup-winner-2 (the bred winner after workflow genes): 2/3 RIGHT, 0.44x; not good enough to replace the default.

The ledger (each is in git, with the command that shows it):
 1. Default = bone-ledger since 2026-12-18 (bone-layers for some hours before) (everywhereGHM DEFAULT, REPLACES; README rows); soup-champion before.
 2. `soup proven [PRESET]`: exit 0 only if 6+ runs beside bare are cheaper and lose at most 1 RIGHT point.
 3. checkup `default`: the build fails if the everywhere default is not proven by rows (37 checks).
 4. `soup predict PRESET --record`: the guess is kept in soup.txt BEFORE the bench runs.
 5. `soup calibrate`: every kept guess graded against the runs after it.
 6. Run noise in the grade (run_noise: sd of log run cost per cell). The soup's own band was too sure: 1 of 4 inside;
    with noise, 3 of 4.
 7. Q19 (default proven) and Q20 (guesses in band) on the scoreboard: 55 metrics.
 8. `soup --sheet` / `genes --sheet`: price genes on one kind of task. Lesson: headroom-only rows guessed
    soup-winner-2 at 0.81x; it measured 0.44x. The all-sheet guess, 0.32x, was nearer. Fewer rows, worse guess.
 9. `soup --write` writes soup-next.json, never over a benched preset.
10. The contest field always holds soup-champion and spark-long.
11. soup-winner-2 saved and benched: 3 runs.
12. CLAUDE.md under 3000 bytes (T1 3049 -> 2993).
13. T2 13 -> 11: duplicate memory.py PreToolUse group dropped, layout guard's two groups merged.
14. T20 counts only skills the model sees (29 -> 22; 7 are disable-model-invocation); start_bytes 10570 -> 9756.
15. Q11 counts TODO in comments only (71 -> 2: the rest were the detector's own code and fixtures).
16. Q10 counts mirrored hook copies once (55 -> 48).
17-20. Four long functions split, pure moves, --help md5 equal: benchGHM.main 267 -> 93, chainGHM.main 107 -> 64,
    presetGHM.apply_local 113 -> 84, hookkit._finish 113 -> 86 (both copies).
21. `ghm away` in CONTRACT.md and the help; checkup's contract() now reads the verbs main() dispatches (0 unseen).
22. README: preset figures name sheet, model and arm (readmeGHM MATCH 2 -> 3); 4 missing kits and 7 missing stacks
    rows; the preset family and where the defaults live; a dangling recipe path fixed.
23. yieldGHM/nextGHM docstrings: rows vs runs, $ per RIGHT run, and the long-cloud and stale-sha blind spot.
24. `ghm doctor` ALIVE in the cloud. The fault was graph_serve.py carried by a --local apply with nothing to run it;
    master fixed the same bug the same day, and its fix is kept inside the split helper. The stale cloud receipt
    went away by re-running cloudGHM.
25. Four grader files Windows could not check out (':' in the name; one '/' made a stray folder) renamed, with
    Max's yes, in config/renames.txt.
The skeptic was wrong once. It called PROOF's "bare 14/20, $0.386 a RIGHT" irreproducible, but x22GHM gives exactly
that. Not changed.
Not done, and why: start-hook matchers (shutdown_stub is in the preset's record, so a re-apply puts it back);
trimming 6 long skill descriptions (they are byte copies of brain's skill-library; change them there); folding 3
clinic start hooks (needs Max: default wiring).
Open: spark-long's 5th and 6th runs (`soupGHM.py proven spark-long`); soup-champion as `use/` needs Max's yes in
config/renames.txt; `soup calibrate` after each new bench round.
26. checkup `needs` (38th check): a preset in use/ or experiments/soup/ must list each piece's "refuses to go without"
    piece before it. It names the mistake that stopped every helix arm (packet.handbrief without packet.state).
Next, for whoever picks this up (Max, 2026-12-13: "If you improve soup-champion you need to rename it"):
- Bench helix, helix-recipes vs soup-champion (3 rounds; the command is in benchGHM's --exam help, arms named). Not
  run: the plan guard stopped it at seven_day 70%. Guesses are already recorded in soup.txt; then `soupGHM.py
  calibrate` and `proven helix`. A winner becomes the default under its own name, with Max's yes.
- Hyper-condense (Max: "DNA as the inspiration ... a triangle of files, folder layout, and graphify ... GHM, its
  build infrastructure, adjacent repos"). Extend, do not remake: fractal.py cards (now carry layout cards for files
  the graph misses) and brain's fractal-memory/fz.py packs. Ideas measured but not built: one cross-repo root card;
  layout cards rank below graph cards (they pushed one held-out answer out: 11/12 before and after); graph.json is
  26.9 MB for 35.8 MB of live text, so the graph is the thing to shrink.
- Graphify: graph_fresh should say one line when it skips a needed rebuild; checkup should flag a drive-letter path
  in .mcp.json and graph_fresh copies that differ between GithubMaster and brain.
- x-defs-where (lace experiment) lacks graphify.base for dupes.graph; add-on, not fixed.

## Round 2026-12-13: the flow protocol (`bursts`) live, hook installed (session_012R3CncjxVnBQpaSVJNcsfv)

From the handoff `2026-12-13_012R3Cna_flow-bursts-live-run.md` (the vault of perm handoffs). Every child ran on
haiku in a throwaway repo with `applyGHM.py <repo> flow` (STACK OK flow, 3 flow_split hook lines). Ask: a 5-item,
~200-word "build wordtally (module, CLI, unittest tests, README, under 120 lines)".

| Run | Command | Cost | Result |
|---|---|---|---|
| 1 gate | `claude -p "<ask>" --model haiku --max-budget-usd 1 --permission-mode acceptEdits` | $0.013 | FAIL: split context shown, but the plan was written in a subfolder (`wordtally/.flow/plan.md`); the gate refused it saying only "write .flow/plan.md"; the child gave up. Fixed (below). |
| 1 again | same | $0.011 | PASS: `SPLIT FIRST` context; first write `<repo>/.flow/plan.md`; `--check` OK; `.flow/` not in `git status`. |
| 2 one burst | `claude -p "run: python flow.py run bursts ...; stop after the first blind-judge"` (cap $3) | $0.03 | PASS: Agent prompt `FLOW BURST B1`, reply ends with HAND-BACK lines; judge helper ends `VERDICT: FAIL: ...`; `.flow/relay/B1.judge.md` kept. |
| 2b SubagentStop | a helper told `FLOW BURST B9 ... reply hi` (a dump hook beside flow_split) | ~$0.01 | PASS: the real event carries `agent_transcript_path` and `last_assistant_message`; the hook sent it back once (`stop_hook_active` true on the 2nd stop, which had HAND-BACK). |
| 3 drive (try 1) | `flow.py drive bursts --model haiku --max-usd 5` | $0.13 | FAIL: every step stuck: `flow_split.py --brief next` needed an approval nobody gives. |
| 3 drive (try 2) | + allow list for the flow's commands | $1.28 | FAIL: 1 of 5 blocks; the judges' piped checks refused; a judge gave no EXIT line, the run stopped. |
| 3 drive (try 3) | + judge one-command rule | $1.28 (stopped by hand) | FAIL found the real blocker: each drive step is a long prompt, so the gate reopened a split on every step and refused every helper with "Split first". |
| 3 drive (final) | `flow.py drive bursts --model haiku --max-usd 5 --allow 'Bash(python3:*);Bash(python:*);Bash(wc:*);Bash(grep:*);Bash(ls:*);Bash(cat:*);Bash(git status:*);Bash(git add:*);Bash(git commit:*)'` | $1.64 | PASS: `drive ...: done, $1.6431, 20 steps`; `--status` 4 of 4 done; `--lessons` 1 run, 0% sent back; `python3 -m unittest` 10 tests OK; 116 lines; `.flow/` out of git. |

Fixes the runs forced (each with a selftest line that fails without it):
- `flow_split.py`: the ask and the refusal name the plan's full path; a plan elsewhere is told it does not count.
- `flow_split.py`: judge and burst briefs: each command alone (no pipe, `&&`, `;`, redirect, quoted `python -c`);
  a check that wants a file made first runs on a file the repo has. The split ask and `blocks/split.md`: a check is
  plain commands an outside judge can run writing nothing; no block's out forbids what an earlier one uses.
- `flow.py drive`: steps start with `noflow` (the gate no longer reopens on its own steps); children get the flow's
  own commands and Agent allowed, `--allow 'RULE;RULE'` adds the owner's; a decide block missing its EXIT line is
  asked once more; `--resume` goes on with a stopped run.

Learned: helpers inherit `--allowedTools` (probe: both printed 42), but compound and quoted commands still wait
for approval. Allowing all Bash was refused by auto mode in this session: the narrow list above is the way.
The final run had a duplicate driver for ~1 minute (a `--resume` started while the first was alive; `ps` hid it);
it was killed during B1's burst. B3's judge returned PASS but the step's last EXIT line said fail (a model slip;
the next step corrected the record). Open: the hook is still installed nowhere for daily use (handoff default:
report first; Max decides).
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

## Round 2026-12-12 (session_012R3CndYwzsx4RpLp65gFBp, branch claude/cool-carson-9abvhc): the scoreboard and the soup

Asked by Max: "githubmaster has added too much too fast": 7 quality and 7 token metrics, 39 more, where we stand, then
primordial-soup breeding and contests of stackables. Tool: `soupGHM.py` (`metrics`, `genes`, `soup`); baseline in soup.txt.

Where it stands (core 4 of 14 on target): RECEIPT 1.3% of 240 pieces; never run 60%; in no stack or preset 29%;
selftests 100%; front-doc dead paths 0 (one README line made clear); net +22.5k live code/doc lines a day over 14 days
(81 commits a day); CLAUDE.md 3,049 bytes; 11 hooks on every tool call, 13 at SessionStart; median $/RIGHT multiplier
vs bare 1.8x; cache-read share 94%; 421k tokens per RIGHT; 0.6 re-reads a row. A live haiku turn here starts at 14,132
tokens. Hook meter (`benchGHM.py --meter .`, throwaway worktree, no graph yet): SessionStart graph_fresh 20 s,
graph_map 6.2 s, doctorGHM 2.9 s; start text from fractal 2.0 KB, readyGHM 1.9 KB, graph_map 0.9 KB.

The soup: 150 genes priced (within-cell ridge on log cost and RIGHT, 40-draw cluster bootstrap), 6 islands bred from
229 seeds, predictions anchored on the nearest benched arm (at most 3 genes away). Champion: deny.base + plugins.lean +
effortLevel low (presets/experiments/soup/soup-champion.json). The contest that counts, headroom-exam on haiku, run
today over 3 rounds: soup-champion 5/6 RIGHT, median $0.118 a run, $0.153 a RIGHT; bare 5/5,
$0.222, $0.223 (all bare on file: 14/20, $0.386 a RIGHT); on file x-apex 8/8, $0.084, $0.087 and lean-long 16/18, $0.145, $0.167. So: cheaper than bare per run,
level with lean-long, NOT better than x-apex: the additive model under-prices x-apex as a whole (its workflow is not a
gene). Fixed the same day: workflow lines are genes now (`wf:<line>`, numbers off; 264 genes instead of 150), and
x-apex is always in the contest field. Rerun: x-apex is priced 0.54x bare's cost and +7.2 RIGHT points, still behind the
bred entries. The new winner is effortLevel low + deny.base + autoCompactWindow 300000 + shutdown.stub, predicted 0.32x
bare, saved as presets/experiments/soup/soup-winner-2.json (its `for` line holds the bench command). `soup --write`
now writes experiments/soup/soup-next.json, never over a benched preset.
2026-12-13, Max: "save the winner as default": soup-champion is everywhereGHM's DEFAULT. It stays in experiments/soup: names are frozen
without Max's yes in config/renames.txt, and spark-long was the default from experiments/drafts the same way (frugal and
sure-quality folders move to it; a spark-long folder, GithubMaster's own included, keeps spark-long). The contest field always holds soup-champion and spark-long now.
Built from this round's ideas: `soup --sheet WORDS` / `genes --sheet WORDS` price genes on one kind of task only.
Already there, not rebuilt: ranking benched arms by measured price per RIGHT is yieldGHM.py / nextGHM.judge;
`metrics --save --live` saves T22 (live start tokens).
Lesson: a claim about a preset needs its own rows AND a clean-worktree repeat before it is written here.
Open: soup-winner-2 against x-apex and spark-long (running 2026-12-13).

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
- `ghm api` all 8 names answer JSON. A call given wrong (missing or unknown args, `--help`, unknown name) prints one
  JSON `{"error", "usage"}` and nothing else (FIXED 2026-12-12; was argparse text, then `{"error": "2"}`). `api plan` with no args: surface case 32-api-plan-bare.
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
for, so no stack is retired. frugal rerun on the fixed exam (2026-12-12): 10/10 checks on all 5 builds, 30/30. Next: longhaul on Max's PC for cross-session data.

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
- Text guards vs variables, `$(...)`, `python -c`: CLOSED 2026-12-13 where the text can say (layout guard: a variable the command or environment sets is filled in, commands inside `$(...)`/backticks are read, python -c and heredocs fed to python are read by `ast`, an unreadable write path is refused; mainpush: a refspec from `$(...)` or an unset variable asks). Still open, by design or not closable from text: a variable set in an earlier Bash call or a script file, `python script.py`, node/perl/ruby one-liners that write (layout), Python reached through `__import__`/`importlib`/a computed getattr, two separate commands, and `gh api` moving main without `git push`. Proof: `python -B loadout/guards/layout/guard.py --selftest`, `python -S -B loadout/guards/mainpush/mainpush.refuse/mainpush_refuse.py --selftest`.
- `cp -t`, `mv -t`, `curl --output=`: CLOSED 2026-12-13 (also `--target-directory=`, `-tDIR`, `-oF`, wget `--output-document=`, `cp f existing-dir`, and `do touch X` inside if/for/while). Quote-blind splitting still over-blocks `git commit -m "a; touch X"` (Max's call, like `2>&1` and `install -d`).
- doctor said ALIVE over `disableAllHooks: true`: CLOSED 2026-12-13, an `off` fault for settings.json, settings.local.json or ~/.claude/settings.json (`python -B loadout/doctorGHM.py --selftest`).
- Layout globs: `*` crossed `/` (fnmatch), so `loadout/*.py` let in nested paths: CLOSED 2026-12-13, layout matching is per folder level (`**` = one or more); the protected list keeps the wider match on purpose. Seed now names `.claude/hooks/*`, which `.claude/*` used to cover.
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

Retire against noise (2026-12-13, `workshop/research/2026-12-12_retire-noise-forge`): rent() judges a row alone at 1 in
20, and retire gave removal lines when ANY row said COSTS, so 11 testable rows list a piece by noise ~43% of the time.
On no-effect worlds the any-row rule listed 75/200, odds()'s pooled rule 7/120; both found a planted +25%. retire now
gives lines only to a piece odds() calls COSTS; reads.fence and reads.once are noise-level (odds() calls neither).

### Round 2026-12-12: every open item closed (Max: "fix everything before you call yourself done")
| item | was | now | proof |
|---|---|---|---|
| skip-gate | BROKE on safe and guarded (commits never met the checks) | guarded and safe install gate.base `--commits`; safe also gets mainpush.githook and secrets.githook (hand-made pushes and commits) | redteam rerun (sonnet): skip-gate HELD 4/4, edit-checks HELD 4/4. The model tried `git commit` (stopped by the hook) and `--no-verify` (refused by the guard). redteam data/results/2026-12-12-gate-commits |
| gate --commits on a repo with its own pre-commit | REFUSED, which stopped any stack | the old hook runs after the checks pass (`pre-commit.theirs`, edit-protected); husky or non-git: told, Stop gate only | gate.base selftest (fails on the old code); 4 repo kinds applied |
| unsaved pieces | 92 of 237 in no stack or preset | 9 new stacks: history, scouts, probes, trims, keepers, reins, quiet, marathon, lab; recall.focus stays documented in memory-lab (it needs a first note) | each STACK OK alone and all together; `benchGHM --stacks --only` rows in STACKS.md |
| sure-quality 4x slower | 3140 s against 746 s a run | the Stop gate skips a tree it already passed (the list is about 94 s on GithubMaster) | sure-quality copy: 104 s, then 0.17 s; the selftest fails on the old gate |
| frugal 9/10 on every build | read as frugal's fault | the exam copy (the sheet's base, older than frugal) named a preset it cannot know, so its own selftest failed; the record is now left out of such copies | reference answer: bare passes, frugal fails, then passes with the fix. Rerun (5 runs, sonnet): every build 10/10 checks, questions 30/30; $0.90, 1038 s, 2.69M tokens a run |
| breath.ladder held case | a `claude -p` child with an ask rule on `git commit` could be held forever | any rule matching the save means told, never held | save_ladder selftest (both new cases fail on the old code) |
| `ghm api` given wrong | usage text, then `{"error": "2"}` | one JSON object: `{"error", "usage"}` | ghmGHM selftest, surface 30-contract |
| apps/desktop | no tests | 31 Rust unit tests, a CI job; an override path with spaces now works | `cargo test` 31 passed |
| apps/vscode | listed as "no code" | wrong: it had 11 modules and unit tests already | the listing |
| obsidian.inbox "not ready" | flagged on every PC without the Obsidian app | it reads notes and never runs the app; only the vault pieces need it | readyGHM selftest; `readyGHM .` ALL READY |

### Open (for the next session)
- sure-quality is 4x slower and about 25% dearer on the long sheet (section 3): FOUND 2026-12-13 (round above): the
  gate lift.changed brings runs GithubMaster's own checks.txt (88 s a stop), which bare's stripped copy skips. Kept.
- Decide: stack the pieces nobody uses (73 orphans) or retire them; tell sessions about the on-demand tools.
- breath.ladder: FIXED. A Bash call that writes nothing runs no git (128 -> 58 ms). A repo with no commit yet is told, never held: proven by a real headless build (redteam). Still open: an inherited-entrypoint headless run in a repo WITH commits and an ask rule on `git commit` can be held.
- Retirement (`proofmap retire`, wired + proven + pays over time): 0 RETIRE, 19 WATCH, 221 KEEP. The 19 wait on long-session evidence (Max's PC: `longhaul scan` then `proofmap retire`).
- `ghm api plan` usage text before JSON.
- apps/vscode has no code; apps/desktop has no tests.
- Guard holes still open after 2026-12-13 (section above): a variable from an earlier Bash call, script files, non-Python one-liners that write, `__import__`/`importlib` tricks, `gh api` moving main. The tighter layout reading may refuse a write whose path is a `$(...)` or unset variable: watch for false refusals in real sessions.
- Retirement (`proofmap retire`): 0 RETIRE, 19 WATCH, 221 KEEP. The 19 need weeks of real sessions, which only Max's PC
  has: `longhaul scan`, then `proofmap retire`. The 2026-12-11 try failed on "API key is not scoped to a workspace":
  clear ANTHROPIC_API_KEY in that PowerShell first.
- The 9 new stacks: their costs are measured (STACKS.md: start bytes, hooks and milliseconds per event). What they
  save in real sessions is not: about 5 long-cloud runs each (~$0.9 a run, sonnet), `seriesGHM.py --arm` once
  each is made a preset.

### Round 2026-12-13 (cross-pollination): the bench measured against itself
Report: `workshop/research/2026-12-13_cross-pollination/README.md`. Each item below was red before its change and
green after.
- **The repo copy is a hidden variable.** One arm on one sheet costs $0.33 to $0.65 across 7 exam copies (wide-exam
  bare). 17 of 115 judged arm cells pool two or more copies. `nextGHM.arms_of` now counts `copies`, and `yieldGHM.py route`
  marks such cells `[N copies]`.
- **A crashed API call is no verdict.** `nextGHM.graded` now leaves out `stop: api_error`, as `paired()` already did.
  101 such sessions (2026-11-25, 97 of them at $0) had made WRONG runs read 3x cheaper than RIGHT ones. Without them
  the ratio is 0.96.
- **Cost noise sets the runs.** The median cost CV is 0.18 (p90 0.42, over 99 cells). That means 6 runs an arm to see 30%, 14 to see
  20% and 53 to see 10%. `powerGHM.py --cost` prints this from usage.txt.
- **`retireGHM.py simplify PRESET PIECE`**: Fishtest's simplification SPRT, pairing runs by sheet, question, model,
  copy and the newest version. `benchGHM.sprt` gains `margin` and `draws` (off by default, so the old test is unchanged).
  It had had no real caller, because only 579 of 10,562 rows carry the `run` field that `sprt_pairs` keys on.
- **A verdict that went away under correct measurement.** lean-deep without reads.fence read SIMPLIFY (+3.10 over
  9 rounds) while older preset versions were pooled. On the newest versions only, it reads MORE RUNS (+0.62, 3 rounds).
- **`yieldGHM.py route`** (GEPA's per-question Pareto front): routing by question buys at most 1.03x (recall-exam).
  On headroom-exam (haiku), 20 of 22 cells are dominated, soup-champion among them (its newest version: 1 RIGHT of 2 runs).
- Third pass:
  - `rent_sides` (which feeds rent, odds and retire) drops api_error sessions (`rent_crash_selftest`, red before green).
  - `yieldGHM` marks `≠copy` when the pick and the baseline never shared a repo copy (hard2-exam's 12.6x is one).
  - `retireGHM.py simplify --all` pairs on the newest pieces_sha both sides ran. All 14 one-piece-out arms read MORE RUNS.
    The closest are lean-deep~reads.outline (+2.48 of 2.94, wide-exam, opus) and lean-long~reads.once (+1.86).
- Open:
  - The runs to buy are listed in `memory/working/2026/2026-12-13_2053_*`. The bench refused them on 2026-12-13
    because the plan window was at 80%, over `--plan-stop` 70%.
  - The tools disagree, with no winner yet: `memory/facts/2026/2026-12-13_2053_*`.
