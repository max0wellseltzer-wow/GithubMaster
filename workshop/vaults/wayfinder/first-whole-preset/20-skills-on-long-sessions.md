type: experiment (every saving skill, listed and forced, on the long task)
status: closed 2026-12-26
blocked-by: 19 (the long task), 13 (the language stackables)

# Every skill Max named, and dozens more, tested on long sessions

## Max's words (verbatim, 2026-11-24)

- "should we add any of these skills to one of our constant workflows made and operated by a stackable? We still
  have yet to reach even half our usage and context saving and memory access potential"
- "Literally all of them need to be tested for longer session-project-contexts All of them and a few more"
- "okay test all the skills I listen and dozens more"
- His answers: model **sonnet**; cost **measured first** (one bare run, then he sets the cap); this page **saved**.

## Why "listed" is not enough

A skill copied into a repo (`skills.lang`) is only listed at start: Claude may use it or not. `race-indra` (+2%
against bare, round 1) is that case. A skill is **constant** only when a hook applies it every time, as
`CAVEMAN_DEFAULT_MODE` does for caveman. So each skill is tested in two forms where it can be:

- **listed**: the skill is there, Claude chooses (`skills.lang --skill <name>`, or the plugin installed).
- **forced**: a stackable's hook applies it with no choice (per skill below).

## The arms (about 45; each against `bare` and `lean-long`, stacked on `lean-long` unless named)

**A. The 12 skills Max named, listed and forced**

| Skill | Listed form | Forced form (a stackable to build) |
|---|---|---|
| caveman ultracave | `lean-long` as it is | already forced (env) |
| caveman megacave | caveman plugin | `CAVEMAN_DEFAULT_MODE=megacave` (env) |
| caveman off | - | `lean-long` with the mode off: does caveman pay at all? |
| sutra | `skills.lang --skill sutra` | `lang.sutra`: SessionStart puts sutra's rules in context, for what Claude writes for Claude |
| sutra-glyph | `skills.lang --skill sutra-glyph` | `glyph.tables`: a big table or log read is answered as an image (ticket 13 #12) |
| indra | `skills.lang --skill indra` | `compact.indra`: PreCompact writes indra L0 and L1 (ticket 13 #4) |
| indra-corpus | `skills.lang --skill indra-corpus` | `memory.archive`: old sessions kept as indra text plus images (ticket 13 #13) |
| longrun | `skills.lang --skill longrun` | `recall.focus`: a small context built per question (ticket 13 #2) |
| ops-lean | `skills.lang --skill ops-lean` | `packet.handbrief` (built; not proven) |
| receipt-cage | `skills.lang --skill receipt-cage` | `handoff.sealed`: a handoff's claims checked by script (ticket 13 #21) |
| braid | `skills.lang --skill braid` | `agents.braid`: subagents return BRAID lines (ticket 13 #6) |
| learn | account skill | none: it teaches, it saves nothing. Tested listed only, as a control for listing cost |
| token-optimizer | its plugin, if it installs in the cloud | none known; its own hooks are its forced form |

**B. More forced stackables from ticket 13** (none built): `fractal.sutra` (#10), `agents.sutra` / `agents.cave`
(#15), `lang.glossary` (#9), `receipts` (#11), `trim.tests` (#17), `think.braid` (#18), `lang.routing` (#22),
`stop.decider` (#8), `ledger.branch` (#7), `recall.meaning` (#3), `memory.graded` (#14, card 57), `rules.lazy` (#20).

**C. The 14 presets never run**: `lean-deep`, `lean-lang`, the eight `cross-*`, the six `heir-*` (ticket 17).

## The steps

1. **The long task** (done 2026-11-24): `long-task/long-cloud-exam.toml`. One session does the wide task's four
   changes, then five questions are asked as later turns of that same session (`then` in `exam()`), about files
   read early and about its own work. Window 100,000. RIGHT only when all six checks pass; each row says how many
   passed. `--keep` OK: the repo as committed fails it, the wide task's reference patch passes it.
2. **Measure** (done 2026-11-24): one bare sonnet run, RIGHT, 6/6 checks, **$0.57** list, 1,550,994 tokens,
   787 s, one compaction. The work turn was $0.486; each late question $0.013-0.025 (cached context). Found on
   the way: `--resume` reports the whole session so far, so the first count summed to $3.16; `late_turn()` now
   takes each turn's own share, and the six rows were corrected (marked `corrected`). Reading: one compaction
   is not yet a long session; see "Open" below. Max sets the cap from this price.
3. **Build** each forced stackable in B and A: selftest, dupes and island checks, listed in PIECES.md.
4. **Screen**: one run per arm on the long task. Leads, not results.
5. **Finals**: the ten cheapest that stayed right, and bare, three runs each. A winner: every run under every
   bare run, range apart from the runner-up (ticket 17's rule).
6. **Into `lean-long`**: only winners, only on Max's yes ("the preset always always always wins").

## Kill tests (written before any run)

- An arm that drops any check (work or a late answer) that `lean-long` passes is cut, whatever it saves.
- A forced form that costs more than its listed form is cut; the listed form stays only if it beat `lean-long`.
- A stackable whose hook is slower than 1 second at start is cut (`cache.lint` measures it).

2b. **Made longer** (done 2026-11-24, on Max's "Make it longer"; cap **$250**, his): `then` items can be work
   (`build = true`, graded after the session by their own part of `long-task/hidden_test_more.py`). The sheet
   now has the four changes, then three more (`applyGHM.py --stacks-with`, `readyGHM.py --programs`,
   `settings_merge.py --hooks`) and seven questions taking turns: 10 checks. Bare sonnet: RIGHT, 10/10,
   **$0.88**, two compactions. At that price the whole plan is about $70-100, inside the cap.

## Plugins (Max, 2026-11-24: "yes install both and a dozen others that have any chance at all at cutting down
## on usage or helping claude at usage efficiently recalling memory"; the baseline "should be like my PC or
## better then my PC")

- Found: caveman was not installed in the cloud, so `CAVEMAN_DEFAULT_MODE=ultracave` did nothing in every cloud
  row before 2026-11-24 (lean-long's included). Installed here (container only): caveman 4.2.0, token-optimizer,
  context7. Checked: a bench session (`--setting-sources project,local`) loads only plugins its repo switches
  on, so `bare` stays bare; with caveman on, its SessionStart hook prints `CAVEMAN MODE ACTIVE — mode: ultracave`.
- New piece `plugins.on`: switches named plugins on in a repo's own settings (warns when one is not installed).
- Baseline `t20-pc`: lean-long plus caveman and context7 switched on, as on Max's PC. Every `t20-*` arm is
  `t20-pc` plus one lever. `lean-long` itself stays an arm: it measures what caveman and context7 add.
- Arms now (26): `t20-pc`; listed and forced for each of the 8 languages (16); `t20-compact-indra`,
  `t20-indra-both`, `t20-force-four`, `t20-force-sutra-indra`; caveman `off`, `lite`, `full`, `megacave`;
  `t20-tokenopt`.
- The dozen others (searched 2026-11-24, each repo's marketplace file read; claims are the authors'): installed
  here and switched off at user level (so they never load in a working session), each switched on by its own
  arm `t20-plug-<name>` = t20-pc + that plugin: context-mode (mksglu), token-reducer (richard5mith),
  tokeneconomizer (microsoft), codebase-memory (DeusData), claude-mem (thedotmack), basic-memory
  (basicmachines-co), context-optimizer (egorfedorov, `cco`), llmdoc (TokenRollAI), claude-token-reducer
  (Madhan230205), mattpocock-skills, superpowers (obra), and from the official marketplace serena,
  pyright-lsp, remember, claude-md-management, session-report. `t20-pc-full`: every plugin Max's PC has on
  that installs here (token-optimizer, tokeneconomizer, superpowers, mattpocock-skills).
- Ruled out: effort-optimizer (no marketplace), llm-tldr (no marketplace), claude-context (OpenAI key),
  lumen (needs Ollama), ooples token-optimizer (same name as alexgreensh's), memsearch (bge-m3 download).
- Screened as installed, no setup step run: basic-memory (`/bm-setup`), llmdoc (docs first), tokeneconomizer
  and claude-mem (learn from earlier sessions) may need runs of their own to show what they can do.

## Results (2026-11-24; sonnet, long task, list $; spent $66.80 of the $250 cap, all 816 rows in usage.txt)

**Screening** (45 arms, one run each): every arm 9/9 on the later checks; after the grade fix every arm
10/10. Cost spread -17% to +25% against bare. The ten cheapest went to finals with bare and t20-pc.

**Finals** (3 runs each, arm order rotated, run 3 at a time; all 36 runs 10/10):

| Arm | Runs ($) | Median | vs bare | Every run under every bare run |
|---|---|---|---|---|
| t20-compact-indra | 0.721 0.725 0.773 | 0.725 | -25% | yes |
| lean-long | 0.752 0.739 0.684 | 0.739 | -24% | yes |
| t20-cave-off | 0.723 0.754 0.823 | 0.754 | -22% | yes |
| t20-list-receipt-cage | 0.759 0.745 0.878 | 0.759 | -22% | no |
| t20-list-sutra-glyph | 0.838 0.770 0.683 | 0.770 | -21% | yes |
| t20-pc (Max's PC: caveman ultracave + context7) | 0.837 0.795 0.771 | 0.795 | -18% | yes |
| t20-list-braid | 0.839 0.817 0.738 | 0.817 | -16% | yes |
| t20-force-longrun | 0.855 0.786 0.832 | 0.832 | -14% | yes |
| t20-plug-madhan-reducer | 0.848 0.770 0.860 | 0.848 | -13% | yes |
| t20-force-sutra-indra | 1.007 0.739 0.852 | 0.852 | -12% | no (one run compacted twice) |
| t20-plug-claude-mem | 0.869 0.947 0.817 | 0.869 | -11% | no |
| bare | 0.971 0.870 1.052 | 0.971 | 0 | - |

Reading, by ticket 17's rule (every run under every bare run, and a range apart from the runner-up, or a tie):
- **lean-long beats bare** again, on a longer task: -24%, every run under every bare run.
- **lean-long beats t20-pc**: ranges apart (lean-long at most 0.752, t20-pc at least 0.771). On this task the
  setup of Max's PC (caveman ultracave and context7 on) costs about 8% more than lean-long without them.
- **No skill, language or plugin beat lean-long**: compact-indra's median is 2% lower, ranges overlap: a tie.
  sutra+indra forced, longrun forced, claude-mem and claude-token-reducer cost more than lean-long.
- Not tested by this task: what Max reads. Caveman shortens replies to a person; the bench has none to read.

## Resolution

Done as asked: every skill Max named, listed and forced, and dozens more plugins and settings ran on the long task
(45 arms screened, 12 in the finals, 816 rows; "Results" above). None beat lean-long; compact-indra tied. Step 6 took
only winners into the preset, so there was nothing to add and nothing for Max to say yes to: the "step 6 waits on Max"
in this page's head held it open for a month over no question (closed 2026-12-26). compact.indra, the tie, is in
sure-quality since 2026-11-29. Not tested then: replies a person reads (caveman.core was, on 2026-12-18:
`workshop/research/2026-12-18_caveman-vs-raw`).

## Deep mine of the 816 rows and their transcripts (2026-11-25; Max: "Do a deep scan and a deep mine")

- **No listed skill, plugin skill, MCP tool or subagent was ever used.** In all 45 arms and 816 turns the
  transcripts hold 0 Skill calls, 0 MCP calls, 0 Task calls. The Skill tool was offered and the skill listed
  (`sutra`, 22 caveman skills...). A listed skill costs its listing and buys nothing on this kind of work.
- **Where the money goes is the start, re-read every turn.** Cache reads are about half the bill in every arm.
  First-turn cache write (the start's size): lean-long 36k, caveman off 41k, t20-pc 45k (caveman's rules and
  skill list, context7's tools), forced sutra+indra 45k. The arms that lost added start, not turns.
- **Caveman did not shorten output here**: t20-pc wrote 22.1k output tokens a run, lean-long 20.8k. Its
  saving, if any, is in replies a person reads, which this task has none of.
- **Reads go around the Read tool**: of 3,029 Bash calls, 28% read a file (`cat`, `sed -n`, `head`: 853),
  against 212 Read calls. About 80% of file reads never meet a Read hook (reads.once, reads.outline, the Read
  output cap). A read saver for long work has to act on Bash too.
- **Only Bash, Read, Edit and Grep were called.** lean-long still starts with 25 tools; 13 are app tools newer
  than tools.lean (ListConnectors, SearchMcpRegistry, ShowOnboardingRolePicker, SuggestPluginInstall...).
  `tools.lean --more` denies them: start 17.8k to 15.5k tokens (probe, haiku, twice). Arm `t20-tools-more`.
- bare compacted 2-3 times a run, every lean-long-family arm once: half of bare's extra cost.

## Grades broken on master (found 2026-11-25 by the deep scan; fixed in the same commit)

- A bench copy of a worktree was `git init`ed with no file tracked. The selftests of compact.probe and
  index.hash (both landed 2026-11-24 after 18:37 UTC) read tracked files, so `--selftests` failed in every
  copy, and every grade that runs it failed whatever the answer: from 2026-11-24 21:58 every wide-task row is
  WRONG (bare and lean-long on sonnet, which passed it every time before), and all 30 rows of 21-syn. Those
  verdicts say nothing about the sessions. Fixed: the copy is committed once. The wide reference patch, which no
  longer applied on master, was rebuilt; `--refs` holds for wide-four, wide-resume and e7's plain sheet.
- `--keep` and `--refs` were two keepers of the same grades: keep() is now refs().

## Screening fault (2026-11-24, found and fixed the same hour)

- The four-change grade failed in every screened arm (9/10): hidden_test_wide.py counts a preset once per time
  it names a piece, and the plugin arms named `plugins.on` twice. The sessions' work was not at fault. Fixed by
  one `plugins.on` line per preset; `--keep` OK again. Rows before the fix: read the nine later checks only.
  Lesson: run `--keep` after every batch of new presets, not only new pieces.
- Bare's row is under the sheet's earlier label (3fc634c98c8a) and a repo without the t20 presets: rerun in finals.

## Traps known before the first run

- Checked 2026-11-24, not a trap: a headless bench session in the cloud (`claude -p`, `--setting-sources
  project,local`) lists 22 built-in skills and none of the account's `anthropic-skills:*`. Bare is bare.
- The old long task (`long-exam.toml`) needs `C:/Autotrade.3`; it cannot run in the cloud.
- Round 1 rows are one run each: a lead, never a winner.
