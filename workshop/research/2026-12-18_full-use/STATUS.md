# Status of the 77 ideas (2026-12-18, end of the build)

Proof for the whole set, run after the last edit: `python -B workshop/bench/verifyGHM.py` → VERIFY OK (5 proofs);
the commit gate → GATE OK (7 checks); `ghm` surface → SURFACE HOLDS (32 commands); Deck `unittest discover` →
1,240 tests OK. Per-idea proof lines (selftest command → its output): `build-A.md` … `build-F.md` in this folder.

**Baseline, Cycle 0** (`python -B workshop/bench/fulluseGHM.py`): **28.1 % used** (in a stack 44 %, benched 41 %,
hooks that ran 52 %, skills invoked 0 %, Deck features 3.5 %). Max's "10 %" was a guess; this is the measured number
every later change is judged by.

| # | Status | Where |
|---|---|---|
| 1 | BUILT, opt-in | `kits/limit/cache/cache.startpack` (one start entry, parallel, byte cap, stable-first; dedupe gain measured ~0, so the gain is the cap, ledger and demotion) |
| 2 | EXTENDED | `cache.hookbytes --ledger`; startpack writes `~/.githubmaster/startbytes.tsv` |
| 3, 47 | BUILT | `cache_startpack.py demote [--rent] [--apply]` (proposal unless --apply; 5-start floor) |
| 4 | EXTENDED | `skills.shelf --bytes` (here: 49 skills 17,570 B; 11 shelved save 4,697 B per request) |
| 5 | WIRED | `.claude/settings.json`: save_ladder, plan_guard, read_ledger now through hookd (HOOKD OK: byte-identical) |
| 6 | EXTENDED | `reads.hash --advise` (advise, never block) |
| 7 | ALREADY BUILT | `trim.pointer` (6,000 B cap); bench of other caps in build-B.md |
| 8, C8 | BUILT | `kits/find/graphify/graphify.route` (fresh graph only; 1-in-20 grep twin ledger) |
| 9 | BUILT | `kits/find/reads/reads.deckx` |
| 10 | BUILT, opt-in | `cache_startpack.py --list .claude/compactpack.txt --hook` |
| 11 | EXTENDED | `subagent_start.py`: 4,155 → 2,709 B per helper |
| 12 | ALREADY DONE | helpers on haiku/sonnet; `agents_models.py` reports it |
| 13, 24, 60 | DISCARDED | Crucible pass in IDEAS.md |
| 14 | EXTENDED | `cache.twins --lines` (4 repeated lines, all in agent files) |
| 15, 17, 18, 22, 23 | BUILT | `kits/loom/bridge/bridge.deck/loom_deck.py` findings/memory/handoff/pulse/rejected (dry unless --go) |
| 16 | EXTENDED | `chainGHM.py`: `deck <brief\|board\|…>` steps; writes need a second click |
| 19 | BUILT | `workshop/bench/touchGHM.py` |
| 20 | BUILT | `loadout/skills/setup/librarian-install` |
| 21 | EXTENDED | `ghm plan … --measured` (opt-in: the bench row changes when STACKS.md is rebuilt) |
| 25 | BUILT | `kits/loom/bus/bus.base` (events.jsonl, lock, rotation) |
| 26 | EXTENDED | `graph_fresh.py`: no start wait when the post-commit hook rebuilds (20.3 s → 0.06 s in a fresh clone) |
| 27 | BUILT | `install/cloud-setup.sh --shim`, step in `cloudGHM.py`; `checks/doctor/doctor.cloud` |
| 28 | EXTENDED | `pluginGHM.py` + `plugins/ghm-lean/mcp.json` |
| 29-40 | BUILT | 12 skills under `loadout/skills/` (ticked in BACKLOG.md section N) |
| 41 | BUILT | `apps/mcp/ghm_mcp.py` (`ghm mcp`; 7 tools, 2,142 B listing); `kits/find/route/route.door` registers it |
| 42 | EXTENDED | `meter.glance`: tokens, leak %, Deck task, guard trips |
| 43 | BUILT | `kits/shrink/briefs/briefs.style` (ghm-lean output style) |
| 44 | BLOCKED | PreModelSwitch carries no effort field to hooks |
| 45 | EXTENDED | `goal_line.py`: first sentence kept as the goal when none is set |
| 46 | BUILT | `kits/limit/tools/tools.allowmine` |
| 48 | EXTENDED | agent output caps + `route.returncap` reads each agent's own cap |
| 49 | BUILT | `checks/rerun/rerun.ci` |
| 50 | EXTENDED | `atlasGHM.py --snapshot` (publishing it is a scheduled job, not set up) |
| 51 | PARTLY | morning/day-start buttons exist; scheduling them is Max's call |
| 52 | BUILT | `workshop/lab/subjects/worktree.py` |
| 53 | EXTENDED | `rejected.py` Stop step (not wired into this repo's settings: opt-in) |
| 54 | EXTENDED | `shutdown_stub.py` SessionEnd upkeep (5 s cap each, side by side) |
| 55 | BUILT | `ghm fit` → `workshop/bench/fitGHM.py` |
| 56 | EXTENDED | `ghm prune` → `retireGHM.py unheard` |
| 57, 61 | EXTENDED | `armsGHM.py ab next/read`, `armsGHM.py live` |
| 58, C2 | EXTENDED | `vaccineGHM.py --replay`, `--novel` (found a JWT gap; fixed in `secrets.write`: novel 2/2) |
| 59 | EXTENDED | `atlasGHM.py` verdict colours, stacks-together ring |
| 62 | DESIGN-ONLY | tray is red on doctor faults; `api status` now has `clinic_findings`; the Rust side is untested here |
| 63 | BUILT | `ghm sync` → `apps/mcp/ghm_sync.py` (cross-machine part needs Max's PCs) |
| 64, 76 | BUILT | `workshop/bench/minerGHM.py` (incident rows; writes only with --write) |
| 65-71 | BUILT | `loadout/skills/health/ghm-strings` |
| 72, 73 | BUILT | `kits/loom/bridge/bridge.deck/day.chains.txt`: day-start, day-end, rent-day; `ghm compile` phrases |
| 74 | PROPOSAL for Max | freeze new pieces for two weeks; measure with fulluseGHM, startbytes, startpack demote |
| 75 | DONE | `frugal` is the golden default (Max, 2026-12-10); `ghm fit` keeps it as the base |
| 77 | BUILT | `workshop/bench/fulluseGHM.py` (the baseline above) |
| C1 | EXTENDED | `cache.unused --acted` (prompt-genome ledger) |
| C3 | EXTENDED | `forecastGHM.py score --curve` |
| C4 | BUILT | `workshop/bench/ladderGHM.py` (P-1..P5 for 553 pieces) |
| C5 | EXTENDED | `ghm brief` gains `Stuck:` (one gate; stop and ask) |
| C6 | BUILT | `kits/guide/protocol/protocol.style` (Crucible, Controlled Fire, Keystone output styles + Stop check) |
| C7 | DESIGN-ONLY | spirit audit per stack: needs C4's ladder per stack first |
| Ablate | BUILT | `cache_startpack.py ablate`: all 15 start hooks off would save 4,229 B and 29.8 s; 10 say nothing at a fresh start |

New stack `loom` (opt-in, on top of frugal): bench row 1,695 B at start, holds ✓.

**Switched on 2026-12-18 (Max: "approved", "do it all to full completion")**: PR #416 merged; this repo's 16 SessionStart
hooks now run behind cache.startpack (`.claude/startpack.txt`, one SessionStart entry); `rejected.py` and
`loom_deck.py --hook` are Stop hooks; day-start, day-end and rent-day ship as chain starters.
**Left for Max**: `ghm chain on day-start <ws>` on your PC (triggers are per machine); scheduling `loom_deck.py findings --go`
and `atlasGHM.py --snapshot`; decide #74.
