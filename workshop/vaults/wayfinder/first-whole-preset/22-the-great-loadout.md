# 22 The great loadout: 888+ skills used without paying for 888, in waves

Mission from handoff `perm handoffs/2026-11-24_2230_012R3Cnd_...great-loadout.md`. Max's ruling: skills are not
installed; each is reverse engineered (throwaway install, real task, bench, write the one mechanism, remove).
Files for this ticket: `22-loadout/`.

## Wave 1 (2026-11-25): foundations. Each item has a receipt
| Part | Result | Receipt |
|---|---|---|
| lean-long at start | setup script failed at build (clone was pre-PR-15 master, no `--local`); applied by hand; 2 hook false alarms in multi-repo folders fixed (PR 18) | resume hooks: `RTK is on`, graph silent |
| catalogue, ours | 2,552 skills in `brain/skill-library` (~510 imported MIT/K-Dense, ~2,040 ours) | `ls brain/skill-library/*/SKILL.md` |
| catalogue, found | 15 repos -> 8,418 unique skills; 4,983 copyable; 23 held for secret-like strings, 1 for network at load | `brain/skills-extras/found/catalogue.tsv`, `harvest.py --selftest` |
| the lamp | `librarian/find.py` ranks ours + found in ~1 s; no dilution: ours top-8 64/80 with and without found | brain PR 7 |
| connectors | 7 on the account; only Gmail connected (not loaded in this chat); GitHub, Claude Docs, remote-session MCPs live | ListConnectors |
| graphify MCP | `.mcp.json` points at `C:/Users/Max/...python.exe`: it can never start on Linux/cloud | `.mcp.json` |
| ask the graph vs grep | 10 real lookups: right on 9/9 that exist; 11.2k chars vs 31.6k (-65%); grep smaller only for rare names (3/10) | table below |
| every variable | 483 levers read from the binary itself (311 env by keyword + lean-long's + 14 settings); lean-long sets 20; 8 have verdicts; 475 untested | `22-loadout/levers.py`, `levers.tsv` |

### Ask the graph vs grep (chars of output an answer costs; `graphify explain X` vs `grep -rnw X --include=*.py`)
| Symbol | Graph | Grep | Grep hits / files |
|---|---|---|---|
| holds_repos | 683 | 248 | 2 / 1 |
| stale | 738 | 3,988 | 28 / 12 |
| alive | 742 | 680 | 6 / 3 |
| merge | 3,112 | 11,319 | 86 / 56 |
| load_index | 36 (none) | 0 (none) | right: it lives in brain |
| rebuild | 764 | 10,298 | 69 / 23 |
| aim | 570 | 639 | 5 / 3 |
| apply_local | 766 | 574 | 6 / 1 |
| check_gate | 1,563 | 413 | 4 / 2 |
| dupes_guard | 2,223 | 3,490 | 29 / 14 |
Rule found: ask the graph when a name is common (>10 grep hits); grep when it is rare. Not yet a bench row
(chars, not billed tokens; one session).

## Open, next waves
- w2 reverse-engineer: classify every catalogued skill's mechanism by reading (rule / check / format / script /
  workflow), bench one representative per class 5 v 5, log `reverse-log.tsv` (skill, mechanism, row, verdict,
  removed). 888 skills x 10 runs is ~9,000 sessions: classes are benched, not every skill.
- w3 the lamp race: `skills.finder` (one CLAUDE.md line) vs `skills.base` vs top-20 installed, long task, 5 v 5.
- w4 levers: bench the untested levers most likely to move cost first (compaction, thinking/effort, cache TTL).
- Fix `.mcp.json` for cloud (it is edit-denied: Max decides; a `--local` copy per OS is one way).
- Max's 4,000+ library on his PC is not pushed: 2,552 here.
