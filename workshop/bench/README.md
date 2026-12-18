# workshop/bench: proofs that pieces and stacks work

Programs are named `<thing>GHM.py`. Start with these:
| File | Use |
|---|---|
| `verifyGHM.py` | the five proofs a change must pass (gate, checkup, surface, start budgets, speed), side by side. Run before finishing: must print `VERIFY OK`. |
| `checkupGHM.py` | the checks on this repo (part of verify). Run before finishing: must print `0 faults`. |
| `surfaceGHM.py` | the cutbox test: each `ghm` command in `surface/cases.txt` must print its saved snapshot. Promises: `../../CONTRACT.md` |
| `contractdiffGHM.py` | CONTRACT.md against what `ghm` does (the surface snapshots): rows that say what the behaviour does not, exit codes that differ, commands with no row |
| `oneLineGHM.py` | each piece in PIECES.md in one line: too long, two sentences or two jobs joined by "and" means a split candidate |
| `historyGHM.py` | counterfactual history: git commits by kind of fix, which piece we have today stands against each kind; `--learning`: a power-law learning curve per kind (b = 1 - alpha > 0: that fix gets rarer as the repo ages) |
| `vaccineGHM.py` | prompt-injection vaccine: hostile text and commands fed to every hook of a stack as Claude Code would; which payloads no guard refuses; hostile and clean tool results to post hooks (flags, false alarms); `--with`/`--without` a piece; `--immune`: a mutation score per guard that held (its regex and refusal mutants: does a payload turn to GAP); `--novel [--log]`: secret formats no guard file names, first-exposure catch rate (novel.jsonl); `--replay TRANSCRIPT`: a real session's calls fed to the stack offline, bytes saved and added |
| `speedGHM.py` | the speed proof: each selftest and hook against its seconds budget in `speed/budget.json`, normalized by a calibration loop; fails only far past budget (over 2x and over 2 s) and names the offender. `update` rewrites the budget |
| `benchGHM.py` | proves every pair of pieces and every stack; regenerates `../maps/PIECES.md` and `STACKS.md` |
| `evolveGHM.py` / `sheetsGHM.py` | `evolveGHM.py clinic` turns `ghm clinic` findings into `bet` lines; `sheetsGHM.py --contract` writes an exam sheet from the surface snapshots; `sheetsGHM.py . --twins --out <sheet>` writes hard twins of recall-exam's ceiling questions (`recall-exam-hard.toml`), answers computed two ways |
| `nextGHM.py` | says which bench run to buy next; under each pick, the question itemsGHM's adaptive test would ask that arm |
| `itemsGHM.py` | which exam questions part good arms from bad (item response theory on the rows): ceiling, floor, blind, sharp; `--arms` ranks arms by Rasch ability; `--next MODEL/ARM [EXAM] [--theta X]` names the question to ask that arm next (adaptive testing: most Fisher information per dollar) |
| `arenaGHM.py` | arena leaderboard: arms rated Bradley-Terry from head-to-head battles (same question and model, one RIGHT one WRONG; `--cost`: of two RIGHT the cheaper wins), 95% intervals, rank; `--vs-items` sets its top 5 beside Rasch's |
| `yieldGHM.py` | the multiplier: for a task, which preset on which model gets the most RIGHT answers per dollar, and how many times bare; `pick "<task>"`, `workflows` |
| `trimGHM.py` | trim loop: what a session carries at start |
| `soupGHM.py` | the scoreboard and the soup: 53 numbers (7 quality, 7 token, 39 more; `metrics --save` appends to `soup.txt`), and a breeding contest that prices every gene from usage.txt and breeds stackables; `soup --write` saves the champion to `presets/experiments/soup/` |
| `personaGHM.py` | a character sheet per arm: its means (turns, tools, out, thinking, wall, cost, rereads, denials, helpers, right) and traits against the field (wordy, fast, delegating, cautious...); `party N --for bug-swarm|preset-parliament`: N arms whose traits complement, and why. Reads usage.txt, writes nothing |
| `variantsGHM.py` | draft preset variants of one preset (verbs placebo, nocebo, dose, order, knockout, anti; `--write` saves to drafts/), `read` (per-arm behaviour deltas vs base: calls, turns, rereads, denials, $ per RIGHT), `price` ($ per RIGHT with vs without each workflow line, from usage.txt) `plan` (an open tournament file) and `screen` (a Plackett-Burman sheet of N arms that each drop a subset of pieces: k main effects from ~k+1 arms, `--fold` frees them from pairs; `--read` estimates each piece's effect on cost and RIGHT, Lenth's margin); no paid run |
| `creditGHM.py` | which PIECE inside the presets saves, costs, helps or hurts (splits the bench's preset runs per piece; `--pairs` fusion candidates, `--parasites`; names the next run that settles a tangle); `--shapley [PRESET]` each piece's Shapley share of $ per RIGHT from the subsets that ran, beside the ridge, DISAGREE where they part, coverage and missing coalitions said |
| `retireGHM.py` | which pieces the bench says COST and the lines that would take each out; `unheard [--days 30]` pieces a tracked workspace installs that no transcript of N days names (a proposal); `simplify PRESET PIECE` Fishtest's simplification test (no worse without it?), `--gsprt` / `--penta` the generalized SPRT with ties counted (trinomial) or pairs of rounds (pentanomial) |
| `fitGHM.py` | `fitGHM.py <repo>`: reads a repo (languages, size, tests, CI, commits) and names the stacks that fit it, a reason and the measured start bytes a line, then the `ghm apply` line |
| `minerGHM.py` | the incident miner: corrections, admissions, undos and reruns in real transcripts as candidate `incidents.txt` rows (`--write` appends) |
| `touchGHM.py` | `touchGHM.py <file or function>`: which pieces touch it, by graphify's graph.json (`graphify affected`, `--depth`), and the stacks that hold them |
| `ladderGHM.py` | every piece on a proof ladder from files on disk (P0 selftest, P1 pinned, P2 stacked, P3 rowed, P4 benched, P5 receipt) and the not-benched pieces ranked into a to-do |
| `armsGHM.py` | bench arms ranked by cost; `live [<repo>]` real sessions' $ per accepted change (a commit still on HEAD, not reverted); `ab next A B [<repo>] [--write]` / `ab read` a real-session A/B alternating stacks (ab.txt) |
| `atlasGHM.py` | `workshop/maps/ATLAS.html`: pieces by group coloured by bench standing, presets, results, and the stacks-together ring; `--snapshot OUT` `ghm api status` and the receipt share as one static page |
| `lineageGHM.py` | family tree of pieces from git (born, moved, retired, extinct worth re-testing on the newest model); `stale`: pieces and notes with no proof in N days; `svg`: the tree of life as growth rings (workshop/maps/pictures/tree-of-life.svg) |
| `forecastGHM.py` | forecast market: `bet WHO ARM SHEET P_RIGHT COST` before a run (`forecasts.txt`), `score` after: Brier, log score, cost error, calibration per predictor; `score --curve`: Brier first half vs later half against a no-change predictor (LEARNING, NOT YET, NO BETTER); `bots`: nextGHM, soupGHM and itemsGHM bet on every open tournament plan, so `score` grades the bench's own tools |
| `heardGHM.py` | did Max's corrections reach code (`loadout/practices/holders.txt`); `articles`: which CONSTITUTION.md articles live code holds, which only a check run by hand or only words |
| `modelsGHM.py` | pieces against models: `map` (piece x model, per-model piece list), `watch` (what a newer model made pointless; `--log`), `canary` and `bisect` (write an open tournament plan, never run it) |
| `working/` | saved definitions of "working" (`<thing>.toml`, locked by `.confirmed.json`) and their receipts; run with the `is-it-working` skill |
Data: `usage.txt`, `exams.txt`, `incidents.txt`, `changes.txt`, `soup.txt`. Readouts: `PROOF.md` (what is tested and what is open: read first), `STACKS.md`, `LIVE.md`, `INCIDENTS.md`, `speed-waves.md`.
Root README, 'The law and the next run' and `../maps/DEEPER.md` say more.

- `sessions.csv`: one row per real session (cost, peak context, cache breaks, preset), written at Stop by budget.bill's `bill.py --receipt`; kept in git so cloud sessions' rows survive.
