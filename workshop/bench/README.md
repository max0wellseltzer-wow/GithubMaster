# workshop/bench: proofs that pieces and stacks work

Programs are named `<thing>GHM.py`. Start with these:
| File | Use |
|---|---|
| `verifyGHM.py` | the three proofs a change must pass (gate, checkup, surface), side by side. Run before finishing: must print `VERIFY OK`. |
| `checkupGHM.py` | the checks on this repo (part of verify). Run before finishing: must print `0 faults`. |
| `surfaceGHM.py` | the cutbox test: each `ghm` command in `surface/cases.txt` must print its saved snapshot. Promises: `../../CONTRACT.md` |
| `contractdiffGHM.py` | CONTRACT.md against what `ghm` does (the surface snapshots): rows that say what the behaviour does not, exit codes that differ, commands with no row |
| `oneLineGHM.py` | each piece in PIECES.md in one line: too long, two sentences or two jobs joined by "and" means a split candidate |
| `vaccineGHM.py` | prompt-injection vaccine: hostile text and commands fed to every hook of a stack as Claude Code would; which payloads no guard refuses |
| `historyGHM.py` | counterfactual history: git commits by kind of fix, which piece we have today stands against each kind |
| `benchGHM.py` | proves every pair of pieces and every stack; regenerates `../maps/PIECES.md` and `STACKS.md` |
| `evolveGHM.py` / `sheetsGHM.py` | `evolveGHM.py clinic` turns `ghm clinic` findings into `bet` lines; `sheetsGHM.py --contract` writes an exam sheet from the surface snapshots |
| `nextGHM.py` | says which bench run to buy next |
| `itemsGHM.py` | which exam questions part good arms from bad (item response theory on the rows): ceiling, floor, blind, sharp; `--arms` ranks arms by Rasch ability |
| `yieldGHM.py` | the multiplier: for a task, which preset on which model gets the most RIGHT answers per dollar, and how many times bare; `pick "<task>"`, `workflows` |
| `trimGHM.py` | trim loop: what a session carries at start |
| `soupGHM.py` | the scoreboard and the soup: 53 numbers (7 quality, 7 token, 39 more; `metrics --save` appends to `soup.txt`), and a breeding contest that prices every gene from usage.txt and breeds stackables; `soup --write` saves the champion to `presets/experiments/soup/` |
| `personaGHM.py` | a character sheet per arm: its means (turns, tools, out, thinking, wall, cost, rereads, denials, helpers, right) and traits against the field (wordy, fast, delegating, cautious...). Reads usage.txt, writes nothing |
| `forecastGHM.py` | forecast market: `bet WHO ARM SHEET P_RIGHT COST` before a run (`forecasts.txt`), `score` after: Brier, cost error, calibration per predictor |
| `variantsGHM.py` | draft preset variants of one preset (verbs placebo, nocebo, dose, order, knockout, anti; `--write` saves to drafts/), `read` (per-arm behaviour deltas vs base: calls, turns, rereads, denials, $ per RIGHT), `price` ($ per RIGHT with vs without each workflow line, from usage.txt) `plan` (an open tournament file) and `screen` (a Plackett-Burman sheet of N arms that each drop a subset of pieces: k main effects from ~k+1 arms, `--fold` frees them from pairs; `--read` estimates each piece's effect on cost and RIGHT, Lenth's margin); no paid run |
| `creditGHM.py` | which PIECE inside the presets saves, costs, helps or hurts (splits the bench's preset runs per piece; `--pairs` fusion candidates, `--parasites`; names the next run that settles a tangle); `--shapley [PRESET]` each piece's Shapley share of $ per RIGHT from the subsets that ran, beside the ridge, DISAGREE where they part, coverage and missing coalitions said |
| `retireGHM.py` | which pieces the bench says COST and the lines that would take each out; `simplify PRESET PIECE` Fishtest's simplification test (no worse without it?), `--gsprt` / `--penta` the generalized SPRT with ties counted (trinomial) or pairs of rounds (pentanomial) |
| `lineageGHM.py` | family tree of pieces from git (born, moved, retired, extinct worth re-testing on the newest model); `stale`: pieces and notes with no proof in N days |
| `modelsGHM.py` | pieces against models: `map` (piece x model, per-model piece list), `watch` (what a newer model made pointless; `--log`), `canary` and `bisect` (write an open tournament plan, never run it) |
| `working/` | saved definitions of "working" (`<thing>.toml`, locked by `.confirmed.json`) and their receipts; run with the `is-it-working` skill |
Data: `usage.txt`, `exams.txt`, `incidents.txt`, `changes.txt`, `soup.txt`. Readouts: `PROOF.md` (what is tested and what is open: read first), `STACKS.md`, `LIVE.md`, `INCIDENTS.md`, `speed-waves.md`.
Root README, 'The law and the next run' and `../maps/DEEPER.md` say more.
