# Handoff backlog audit, 2026-11-01

17 notes had `Status: OPEN`. 8 closed today (evidence below), 9 stay OPEN (8 audited plus the live 0858_0f77bdf2, untouched). Evidence = commit, file, or a later note. Who: C = Claude can do it, M = needs Max.

## Closed today
| Note | State | Why |
|---|---|---|
| 2026-10-29_0350_a693ecbd | CLOSED | Picked up by f1a8053c note; SLOP push done (4 repos private), Atlas v2 landed 49ce4785. Chrome E2E and ZETA carried by f1a8053c. |
| 2026-10-29_1452_29d4322f | CLOSED | Library catalog committed 5ecfba4e (catalog.jsonl 80,017 lines, fetched.tsv present). Optional fetch_texts 3 GB cap decision: M. |
| 2026-10-30_1210_8b63673c | CLOSED | Replaced by 1305 note, same session. Pulse count question answered below. |
| 2026-10-30_1305_8b63673c | CLOSED | copy_handoff.ps1 rebuilt (1810 note, 9bb2dd45). Whether /handoff may stay installed: M. |
| 2026-10-30_1453_ac5d97f1 | CLOSED | All 8 asks have commits (7597b2b8, 746ab0b5, 2b810444 exist). 11-15 usage check is carried by 1530/1810. Stop-hook for handoff_on_stop.ps1: M, only if asked. |
| 2026-10-31_1152_0219dacf | CLOSED | Handoff cancelled; replaced by 1652 note. |
| 2026-10-31_1821_b8ac0e3c | CLOSED | Continued by 0052_946c83a1 and open-tasks.md. Main job (final-touch prompt) not started: see open-tasks. |
| 2026-11-01_0052_946c83a1 | CLOSED | Replaced by 0246 note and packet. Cloud move dropped by Max (0f77bdf2 section). |

## Still OPEN
| Note | State | Open items without evidence of finishing | Who |
|---|---|---|---|
| 2026-10-29_2147_f1a8053c | OPEN | Atlas Chrome E2E (battery item 11), needs Chrome | M (a Chrome session) |
| | | Upload excluded ZETA_PRIME_SHADOW_RESULT1 (1) folder | M (classifier blocks) |
| | | Decide Artifact denies; 0219dacf 1652 later denied Artifact | M |
| 2026-10-30_1530_ac5d97f1 | OPEN | Live click of Next/Prev prompt, Skills, Handoff buttons | M |
| | | /effort check (says high?) | M |
| | | shelf.py find "land a change" returns no match, not fixed | C |
| | | 2026-11-15 /usage compare with baseline | C (date) |
| 2026-10-30_1624_1a81a199 | OPEN | Live press of cap button and last-cut pane; restart check | M |
| | | Choose which button ideas to build (1810 built 6 anyway, not pressed) | M |
| | | /effort check | M |
| 2026-10-30_1810_436b9a9d | OPEN | Clipboard-free handoff, new buttons not proven live | M |
| | | tv-guard pre.py uv_spawn failure; 273 PostToolUse hook errors; carta-investors block; 36-40k interactive start vs 18.6k; maestro cost --listing 186k vs 1.4k: all unexplained | C |
| | | Habit savings (/handoff on task switch, trim nudge) | M |
| 2026-10-31_1151_b8d0643a | OPEN | About 11-07 run `tools/limit_fit.py` and add result to usage-atlas note | C (date) |
| | | Decision-flip test (what-forgetting-costs.md) not run | M to approve |
| | | Glob at workspace root times out, unsolved | C |
| 2026-10-31_1652_0219dacf | OPEN | `./check_all.bat` after wording change, 3 h; no check_all log found at root or in git | C when PC quiet |
| | | 2 unexplained token gaps (/context 31.8k vs 40.6k; 227M vs 244M) | C |
| | | usage_meter `--list-price` flag (x0.05 vs x0.1) not added | C |
| | | Transcript archive (~1.1 GB projects, move files older than 14 days) | C when Max says slow |
| | | Close idle sessions | M |
| 2026-11-01_0246_946c83a1 | OPEN | Routing stages: tools/land_fast.py, tools/route_report.py and brain/ideas/2026-11-01_routing-results.md do not exist | C |
| | | Mod duplicate agent.spawn: 0f77bdf2 note says no longer unsafe (111 tests); grep shows registrations only in tests now; not re-run here | C verify |
| | | check_all owed; numbers-auditor not run on numbers given to Max | C |
| 2026-11-01_0256_db02b806 | OPEN | REACTOR_REGISTER exists (97d6264d). Rest: 280 refill drafts unchecked; 10,000-skill plan, no plugin installs, no pilot | C (installs need Max's plain yes) |
| | | Rate kept skills; blind-calibration packet; corpus findings; is empty C:\SLOPtrading wrong; librarian count text | M |
| 2026-11-01_0858_0f77bdf2 | LIVE | Not touched. | - |

## Old items named in open-tasks "Item 40"
| Item | State | Who |
|---|---|---|
| Atlas Chrome E2E | open, no evidence | M |
| ZETA folder | open | M |
| Library harvest passes and commit | committed (5ecfba4e, 80,017 items); fetch_texts text pass optional, `brain/library` still has uncommitted lean-study files | C commit by name |
| /effort check | open | M |
| Live button clicks | open | M |
| 2 unexplained token gaps | open | C |
| usage_meter list price | open | C |
| Transcript archive | open, on demand | C |
| shelf.py find | open, unfixed | C |
| Pulse OPEN count | explained below; code unchanged | C if wanted |
| Sleep REVIEW dead pointers | no evidence of fixing; not checked in detail | C |

## Rechecked by running them, da4dfb85, 11-01: these rows above are finished
- shelf.py find "land a change": returns land-a-change.
- usage_meter `--list-price`: present (tools/usage_meter.py lines 12, 28, 127).
- Mod duplicate agent.spawn: one registration, tools.tsx line 762.
- Routing stages: Finding A dead and agents pinned to Sonnet (model-routing.md, Result). The named files land_fast.py, route_report.py and routing-results.md were never written. Still untested: whether `$.command.run` can change the main model from a hook.

## Why the SessionStart hook said "11 open"
Hook runs `brain/pulse_brief.py`, which uses `brain/pulse.ps1`. That script lists a handoff only if its mtime is within 2 days, its name is NOT in `~/.claude/hooks/state/handoff_watch/resumed.txt`, its line is not `Status: RESUMED|CLOSED`, and its next step is not "None"/"Closed". resumed.txt holds 6 names (a693ecbd, 29d4322f, b8d0643a, 1a81a199, ac5d97f1 1453, b8ac0e3c). 17 minus those 6 = 11. Notes named in a prompt are added to that file, hiding them though still OPEN. After today's 8 closures the pulse should count 6 or fewer.
