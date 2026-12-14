type: task
status: closed 2026-12-13
blocked-by: none

## Question

Build the start-size meter (code only): every session's start tokens logged from its transcript to one ledger, by repo and stack

Evidence: 12 cards measured start size by hand (61.3k GithubMaster, 54.5k brain, 49.8k none; an 84,476 vs 64,191
gap never explained). Build on loadout/kits/limit/cache/cache.probe/cache_probe.py. Answer: a SessionStart/Stop
piece or a bench command that reads each transcript's first usage row and appends repo, stack, tokens to one ledger
(one file per row, so it never conflicts); a report groups it.

## Resolution

Not a new piece: `--by-folder` added to the tool that already reads request 1 of every transcript,
loadout/kits/limit/cache/cache.probe/cache_probe.py (Max 2026-12-13: "Need a tool? Update the one we have").
`python .claude/hooks/cache_probe.py --by-folder ~/.claude/projects` prints per project: sessions, median / min / max
start tokens (request 1 as sent: read + written + fresh), share read from cache; helpers (subagents/) left out.
The transcripts are the ledger, so nothing new is written and nothing can conflict.
Proof: `python -B loadout/kits/limit/cache/cache.probe/install.py --selftest` -> CACHE PROBE OK (a by-folder case
added); live in session 47f50522: "-home-user: 1 sessions, start median 58,739 tokens ... 71.2% read from cache".
On Max's PC, run it on C:/Users/<him>/.claude/projects for every repo at once.
