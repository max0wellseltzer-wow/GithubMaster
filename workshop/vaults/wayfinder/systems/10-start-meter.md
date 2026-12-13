type: task
status: open
blocked-by: none

## Question

Build the start-size meter (code only): every session's start tokens logged from its transcript to one ledger, by repo and stack

Evidence: 12 cards measured start size by hand (61.3k GithubMaster, 54.5k brain, 49.8k none; an 84,476 vs 64,191
gap never explained). Build on loadout/kits/limit/cache/cache.probe/cache_probe.py. Answer: a SessionStart/Stop
piece or a bench command that reads each transcript's first usage row and appends repo, stack, tokens to one ledger
(one file per row, so it never conflicts); a report groups it.
