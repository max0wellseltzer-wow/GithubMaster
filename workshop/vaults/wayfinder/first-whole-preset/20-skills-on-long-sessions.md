type: experiment (every saving skill, listed and forced, on the long task)
status: open (written 2026-11-24 by cloud session 012R3Cnc on Max's yes; step 1 built, step 2 running)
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

## Open

- The long task compacted once and its late questions cost cents: memory savers have little to save on it.
  A longer form: `then` items that are work too (more changes, each with its own hidden test and reference),
  so one session compacts several times. Max's call (it raises the price per run).

## Traps known before the first run

- Checked 2026-11-24, not a trap: a headless bench session in the cloud (`claude -p`, `--setting-sources
  project,local`) lists 22 built-in skills and none of the account's `anthropic-skills:*`. Bare is bare.
- The old long task (`long-exam.toml`) needs `C:/Autotrade.3`; it cannot run in the cloud.
- Round 1 rows are one run each: a lead, never a winner.
