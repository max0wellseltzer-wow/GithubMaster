# workshop/bench: proofs that pieces and stacks work

Programs are named `<thing>GHM.py`. Start with these:
| File | Use |
|---|---|
| `verifyGHM.py` | the three proofs a change must pass (gate, checkup, surface), side by side. Run before finishing: must print `VERIFY OK`. |
| `checkupGHM.py` | the checks on this repo (part of verify). Run before finishing: must print `0 faults`. |
| `surfaceGHM.py` | the cutbox test: each `ghm` command in `surface/cases.txt` must print its saved snapshot. Promises: `../../CONTRACT.md` |
| `benchGHM.py` | proves every pair of pieces and every stack; regenerates `../maps/PIECES.md` and `STACKS.md` |
| `nextGHM.py` | says which bench run to buy next |
| `itemsGHM.py` | which exam questions part good arms from bad (item response theory on the rows): ceiling, floor, blind, sharp; `--arms` ranks arms by Rasch ability |
| `yieldGHM.py` | the multiplier: for a task, which preset on which model gets the most RIGHT answers per dollar, and how many times bare; `pick "<task>"`, `workflows` |
| `trimGHM.py` | trim loop: what a session carries at start |
| `soupGHM.py` | the scoreboard and the soup: 53 numbers (7 quality, 7 token, 39 more; `metrics --save` appends to `soup.txt`), and a breeding contest that prices every gene from usage.txt and breeds stackables; `soup --write` saves the champion to `presets/experiments/soup/` |
| `personaGHM.py` | a character sheet per arm: its means (turns, tools, out, thinking, wall, cost, rereads, denials, helpers, right) and traits against the field (wordy, fast, delegating, cautious...). Reads usage.txt, writes nothing |
| `forecastGHM.py` | forecast market: `bet WHO ARM SHEET P_RIGHT COST` before a run (`forecasts.txt`), `score` after: Brier, cost error, calibration per predictor |
| `variantsGHM.py` | draft preset variants of one preset (verbs placebo, nocebo, dose, order, knockout, anti; `--write` saves to drafts/), `read` (per-arm behaviour deltas vs base: calls, turns, rereads, denials, $ per RIGHT), `price` ($ per RIGHT with vs without each workflow line, from usage.txt) and `plan` (an open tournament file); no paid run |
| `creditGHM.py` | which PIECE inside the presets saves, costs, helps or hurts (splits the bench's preset runs per piece; names the next run that settles a tangle) |
| `working/` | saved definitions of "working" (`<thing>.toml`, locked by `.confirmed.json`) and their receipts; run with the `is-it-working` skill |
Data: `usage.txt`, `exams.txt`, `incidents.txt`, `changes.txt`, `soup.txt`. Readouts: `PROOF.md` (what is tested and what is open: read first), `STACKS.md`, `LIVE.md`, `INCIDENTS.md`, `speed-waves.md`.
Root README, 'The law and the next run' and `../maps/DEEPER.md` say more.
