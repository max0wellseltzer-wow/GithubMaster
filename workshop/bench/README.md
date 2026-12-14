# workshop/bench: proofs that pieces and stacks work

Programs are named `<thing>GHM.py`. Start with these:
| File | Use |
|---|---|
| `verifyGHM.py` | the three proofs a change must pass (gate, checkup, surface), side by side. Run before finishing: must print `VERIFY OK`. |
| `checkupGHM.py` | the checks on this repo (part of verify). Run before finishing: must print `0 faults`. |
| `surfaceGHM.py` | the cutbox test: each `ghm` command in `surface/cases.txt` must print its saved snapshot. Promises: `../../CONTRACT.md` |
| `benchGHM.py` | proves every pair of pieces and every stack; regenerates `../maps/PIECES.md` and `STACKS.md` |
| `nextGHM.py` | says which bench run to buy next |
| `yieldGHM.py` | the multiplier: for a task, which preset on which model gets the most RIGHT answers per dollar, and how many times bare; `pick "<task>"`, `workflows` |
| `trimGHM.py` | trim loop: what a session carries at start |
| `soupGHM.py` | the scoreboard and the soup: 53 numbers (7 quality, 7 token, 39 more; `metrics --save` appends to `soup.txt`), and a breeding contest that prices every gene from usage.txt and breeds stackables; `soup --write` saves the champion to `presets/experiments/soup/` |
| `creditGHM.py` | which PIECE inside the presets saves, costs, helps or hurts (splits the bench's preset runs per piece; `--pairs` fusion candidates, `--parasites`; names the next run that settles a tangle) |
| `lineageGHM.py` | family tree of pieces from git (born, moved, retired, extinct worth re-testing on the newest model); `stale`: pieces and notes with no proof in N days |
| `modelsGHM.py` | pieces against models: `map` (piece x model, per-model piece list), `watch` (what a newer model made pointless; `--log`), `canary` and `bisect` (write an open tournament plan, never run it) |
| `working/` | saved definitions of "working" (`<thing>.toml`, locked by `.confirmed.json`) and their receipts; run with the `is-it-working` skill |
Data: `usage.txt`, `exams.txt`, `incidents.txt`, `changes.txt`, `soup.txt`. Readouts: `PROOF.md` (what is tested and what is open: read first), `STACKS.md`, `LIVE.md`, `INCIDENTS.md`, `speed-waves.md`.
Root README, 'The law and the next run' and `../maps/DEEPER.md` say more.
