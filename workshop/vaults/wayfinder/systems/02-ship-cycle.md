type: experiment
status: open
blocked-by: none

## Question

Does breath.ship (one command: gate, save, sync, push, draft PR, one CI look) do the ship routine with fewer model tokens than a session doing it by hand, and as right?

Answer: a bench row. Arms: (a) a session told "commit these files, push, open a draft PR, tell me when CI is green"
by hand, (b) the same session told to run `python .claude/bin/ship.py all -m MSG FILES`. Same repo copy, same
change, sonnet, 5 runs an arm, as workshop/bench/PROOF.md says. Measure model tokens, $ and right/wrong (PR open,
right files, nothing else committed). Keep breath.ship in `systems` only if (b) is cheaper and as right.
Built in wave 1: loadout/kits/limit/breath/breath.ship/ (ship.py selftest: save, push with a moved remote,
generated-file conflict regenerated, real conflict stopped, draft PR, CI look: green, waiting, flake re-run once,
second failure and REAL stop). GithubMaster's own settings: .claude/ship.json (gate verifyGHM, regen PIECES.md).
