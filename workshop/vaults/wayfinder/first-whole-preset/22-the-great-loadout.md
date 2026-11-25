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

## Wave 2 (2026-11-25): every skill read for its mechanism. CUT as a verdict tool
`brain/skills-extras/found/mechanism.py` -> `reverse-log.tsv`: 10,970 rows (ours 2,552 + found 8,418; 3,435 found are
catalogue-only, "unread"). Scored by a separate session, blind, on 40 random skills: 9/40 agree (chance is 8/40);
17/40 after tuning on those same 40 (optimistic). The scorer itself called 10/40 hard. Kept only to pick candidates.

## Wave 3 (2026-11-25): the lamp race, 5 v 5 (E0's rule), haiku, task t3 (count merge callers; truth 43)
| Arm | Right | Median list $ | Mean list $ | Turns |
|---|---|---|---|---|
| none | 5/5 | 0.0057 | 0.0071 | 7 5 5 4 7 |
| lamp: one CLAUDE.md line, find.py over ours + found (11k) | 4/5 (one said 46) | 0.0039 (-32%) | 0.0042 (-41%) | 4 3 4 4 3 |
| 60 installed | 5/5 | 0.0069 (+21%) | 0.0066 | 7 6 4 3 6 |
Reading: the lamp still saves with 8,400 found skills behind it (fewer turns); per RIGHT answer -26% by mean.
Installing 60 still costs. Limits: one short task that needs no skill; one model; the lamp's wrong answer is a
miscount, not a lamp fault, until shown otherwise. Next: a task only a found skill solves, sonnet, a long session.

## Connectors (2026-11-25): 135 read; 3 sure uses, 4 to test
Read: the account's 7 + ~128 from 16 directory searches (description + tools). Sure: GitHub (live), graphify
(below), claude-code-remote (parallel bench sessions). To test: Parallel Search, Exa, Lacuna Research / alphaXiv,
Notion or Drive only if Max's notes live there. Context7 already COSTS (ticket 17). The rest: no task here.

graphify in the cloud, fixed (piece `loadout/kits/graphify/graphify.cloud`): two causes, `.mcp.json` names
Max's Windows python and the cloud graphify had no `mcp` extra. The piece registers one server per repo in local
scope (~/.claude.json: no approval prompt; project `.mcp.json` servers stayed "pending approval" even when
`enabledMcpjsonServers` named them). `claude mcp list`: graphify-githubmaster and graphify-brain Connected; a live
`get_node holds_repos` answered in-session. Setup script updated (installs `graphifyy[mcp]`, runs the piece with
`--build`): unproven until a fresh container starts, and the piece reaches master only when PR 18 merges.
Stray: `/home/user/.mcp.json` from the first try (untracked; deleting it is deny-ruled; harmless).

Connector test plan (once Max connects them): the same 10 real lookups each way, chars returned and turns, as
the graph table above. Parallel `web_fetch` vs the web-fetch helper on 10 URLs from the allowed hosts;
Exa `get_code_context` vs a docs fetch on 10 library questions; Lacuna/alphaXiv vs fetching the arXiv PDF on
10 paper questions from the wayfinder tickets. A winner then gets a 5 v 5 bench row.

## Open, next waves
- w2 reverse-engineer: classify every catalogued skill's mechanism by reading (rule / check / format / script /
  workflow), bench one representative per class 5 v 5, log `reverse-log.tsv` (skill, mechanism, row, verdict,
  removed). 888 skills x 10 runs is ~9,000 sessions: classes are benched, not every skill.
- w4 levers: bench the untested levers most likely to move cost first (compaction, thinking/effort, cache TTL).
- Max's 4,000+ library on his PC is not pushed: 2,552 here.
