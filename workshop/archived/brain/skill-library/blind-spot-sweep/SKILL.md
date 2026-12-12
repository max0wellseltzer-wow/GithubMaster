---
name: blind-spot-sweep
description: A fixed "what did I miss?" sweep with receipts instead of a vibe answer - open asks still in the ledger, TODO/parked/UNVERIFIED lines in the session's files, command families from COMMANDS.md that no tool call this session ever ran, data sources never touched, and 30 numbered unknowns each with its cheapest probe. Ships blindspots.py. Use this whenever Max asks "find what you missed", "what don't you know", "what else did you miss", "code you didn't know we needed", "did you run all the commands that would help", and before closing any long session.
---
# blind-spot-sweep

## The problem
Max asks for this about once per session, and each time it was answered by hand. 085faced 10-06T04:51-04:52
(four prompts in a row), 06:16 x3, 10-07T13:23; f562dc10 10-11T07:47 "did you run all the commands that will help
you or that you didn't know would help you?", 11:15 "what else did you miss? ... You are missing dozens of primary
ways", 23:34; e4e41a0f 10-10T03:51. The live market streams were only built after Max named them (10-11). Five root
commits (MISSED_WAYS: 4c47505, c9c1e99, 1bd2b7d, 94a7c96, 1d442e6) are the hand-made version of this sweep. A real
run of the tool on 2026-10-16 over this session found 10 of COMMANDS.md's command families never run and 6 sources
never mentioned.

## Procedure
1. Run the sweep on this session's ledger, the files you touched, COMMANDS.md, this session's transcript and the
   source registry:
   `python blindspots.py --ledger <SESSION_LEDGER> --files <dirs you worked in> --since <today> --commands C:\Autotrade\COMMANDS.md --transcript <~/.claude/projects/<proj>/<session>.jsonl> --sources C:\Autotrade\tv-harvest\sources.toml`
2. Sections 1-2: each line is either done (give the evidence) or goes in the report as NOT DONE with its reason.
3. Section 3: run each un-run command family once (start with `--help`); write one line on whether it would have
   changed anything.
4. Section 4: an untouched source gets a reason, never a fetch of a disabled one (D71, D74(c) and the terms rule).
5. Section 5: the 30 unknowns. The tool fills one per finding; fill every blank row with an unknown you cannot see in
   the files plus its cheapest probe. Run the cheap probes; list the rest for Max as "not probed: why".
6. Report counts per section and what the probes changed. The sweep is done when all 30 rows have a probe or a
   reason.

## Usage
```
python blindspots.py --ledger L.md --commands C:\Autotrade\COMMANDS.md --transcript T.jsonl --sources sources.toml
== 1 ASKS still open: 9
  ...SESSION_LEDGER_2026-10-12_max-a1.md:212  - P23 branch deletes: answered ...; D153 OPEN until Max chooses.
== 3 UNRUN command families: 10
  screener check-config
== 4 UNTOUCHED sources: 6
== 5 UNKNOWNS (30)
  U01 does `screener check-config` still work, and would it have helped? probe: run it with --help, then once for real
25 finding(s)                                                                  # exit 1
python blindspots.py --selftest
```
`--json` for machine use. Exit 0 nothing found, 1 findings, 2 bad args. Reads only.

## Proof
`--selftest`: 8 checks (open vs DONE ledger lines, a DONE line that mentions "open", loose ends with file:line,
transcript tool_use commands vs COMMANDS.md families, sources by id, 30 unknowns, --since, exit codes). Planted 6,
caught 5 on the first run; the survivor (a DONE line containing "open" was not tested) got a test and the rerun
caught 6 of 6.

Pairs with finish-everything (asks), command-tour (the command list), tree-status, receipt-report, data-intake and
terms-reader (sources), transcript-miner.
