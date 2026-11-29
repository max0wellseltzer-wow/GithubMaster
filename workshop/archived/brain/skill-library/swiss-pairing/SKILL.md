---
name: swiss-pairing
description: Run a chess-style Swiss tournament over many candidates (strategy variants, prompts, models) when a full round robin of head-to-head comparisons is too expensive - pair equal or nearest scores each round with no rematch (backtracking), one bye per odd round, score games from a per-round metric file with draws within eps, keep standings with Buchholz tie-breaks, and simulate beforehand how well R rounds recover a known strength order against random pairings and a full round robin. Use this whenever Max wants to rank many variants on a comparison budget, asks how many head-to-head rounds are enough, or wants head-to-head evaluations scheduled without repeats.
---
# swiss-pairing

## The problem
[IMAGINED] Chess Swiss tournaments rank hundreds of players in about log2(n) rounds by pairing equal scores and never
repeating a pairing. [REAL] This workspace compares many variants (finders-discipline: report the selection cost)
and chess-ladder fits ratings from games already played, but nothing decides WHICH comparisons to run next under a
budget. The simulator gave an honest and sobering answer on 2026-10-16 (logistic strengths, 200 and 60 trials):
32 players, 5 rounds = 80 games: Spearman 0.677 vs 0.664 for random pairings with the same games and 0.911 for the
496-game round robin; true best in the top 3: 58% vs 50%. With 64 players and 6 rounds the Swiss edge over random
pairings vanished (best in top 3: 42% vs 47%). So: Swiss bookkeeping is cheap and repeat-free, but at these sizes it
does not buy much ranking accuracy - simulate your own n and rounds before relying on it.

## Procedure
1. List the candidates (one per line). `simulate --n N --rounds R` first; if Swiss does not beat random pairings by
   enough, spend the budget on a round robin of a pre-filtered short list instead.
2. Each round: `pair` -> run each pairing's comparison on one fresh period -> write `player,value` -> `play`.
3. `standings` after the last round; report the games used and the simulated accuracy beside the winner.
4. NO LEGAL PAIRING means the field is exhausted: every remaining pair has met.

## Tool
```
python swiss_pairing.py simulate --n 32 --rounds 5 --trials 200
  n=32 rounds=5: Swiss 80 games, Spearman 0.677 (random pairings, same games: 0.664); round robin 496 games, Spearman 0.911 (200 trials); true best in top 3: Swiss 58%, random pairings 50%
python swiss_pairing.py pair players.txt --games games.jsonl > round3.txt
python swiss_pairing.py play round3.txt metrics_round3.csv --games games.jsonl --round 3 --eps 0.0001
python swiss_pairing.py standings players.txt --games games.jsonl
python swiss_pairing.py --selftest      # 14 PASS lines
```
Exit 0 ok, 1 no legal pairing, 2 bad arguments.

## Proof
Selftest 14/14. Planted 6, caught 6 (`_work/p_swiss.json`: rematches, backtracking, repeated bye, draw tolerance,
score-ordered pairing, Spearman sign).

## Provenance
skill-foundry dry run 2026-10-16: `swiss-pairing: PASSES ALL GATES (dry run - nothing created)` (top finder hit
chess-ladder norm 0.17). metaphor-to-algorithm: `BUILD (no skill covers >= 50% of the algorithm query)`; closest
dark-frame / caricature (coverage 0.19) - unrelated; chess-ladder rates results after the fact, this schedules which
comparisons to run. OUT THERE extra: pitch [IMAGINED], mechanism and simulation numbers [REAL].

Pairs with chess-ladder (ratings from the games), model-confidence-set, winners-curse and deflated-sharpe.
