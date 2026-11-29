---
name: chess-ladder
description: Put many strategies, models, signals or skills on ONE rating scale from head-to-head results - each period every pair plays a game (higher return or lower loss wins, ties draw), or feed a winner/loser games file - with a Bradley-Terry maximum-likelihood fit in Elo units, win probabilities against the leader, a virtual-draw prior so an unbeaten player stays finite, and period-block bootstrap 90% intervals that say which players are not separated from the leader. Use this whenever Max compares more than two variants and asks "rank these", "who beats whom?", "how much better is A than C?", "put them all on one scale", when pairwise comparisons pile up in separate files, or when a league table of strategies or prompts is wanted. Paper-only research. Pairs with model-confidence-set, sharpe-diff, rank-stats and noise-pick-force.
---
# chess-ladder

## The pitch [IMAGINED]
Chess federations rate players who never met, through chains of games: if A usually beats B and B usually beats
C, the ladder places A above C by a computable margin. Strategies "play" each other every period; the ladder
turns a pile of pairwise comparisons into one scale with error bars.

## The mechanism [REAL]
Bradley-Terry (1952): P(i beats j) = s_i/(s_i+s_j), maximum likelihood by Hunter's (2004) MM update
s_i <- W_i / sum_j n_ij/(s_i+s_j), normalised to geometric mean 1; ratings 400*log10(s) (Elo scale: +200 wins
76%). Selftest: A winning 3 of 4 gives a strength ratio of exactly 3; planted Elo gaps 100/100/200 recovered to
within 35 points (off by -10, +22, -3); with a shared market factor, the weak strategy's interval sits below two
equal strong ones whose intervals overlap. An unbeaten player has no MLE: refused with prior 0, finite with the
default 0.5 virtual draws per pair.
Closest live skills: sharpe-diff (tests TWO strategies' Sharpe difference) and rank-stats (rank correlations and
rank tests); model-confidence-set returns the SET of best models by average loss. The ladder rates every player on
win frequency (robust to one huge period) and gives pairwise win probabilities none of those produce.

## Procedure
1. Wide CSV: rows = periods, one column per player (returns: higher better; losses: --lower-better). Or games
   CSV with winner,loser[,draw].
2. Run; read the ratings with intervals and the "not separated from #1" line.
3. Win frequency ignores margins: a player that wins small and loses big can top the ladder while losing money -
   always read it beside model-confidence-set or mean returns.

## The tool
```
python ladder.py returns.csv --drop-cols date --boot 200 --block 5
player               rating         90% interval  P(beats #1)
strong                +...           [..., ...]         0.500
twin                  +...           [..., ...]         0.4..
weak                  -...           [..., ...]         0.3..
not separated from #1 (strong): twin
python ladder.py games.csv --games
python ladder.py --selftest
```
(shape of the selftest's returns-table case).

## Proof (selftest 8/8)
Exact two-player MLE; Elo win formula; no-prior unbeaten refused; prior makes it finite; planted gaps recovered;
weak below strong with separated intervals; equal players overlap; --lower-better symmetric.
Planted 5, caught 5 (MM update with square-root denominator, Elo scale 200, lower-better ignored, a win counted
as half, bootstrap blocks of one repeated period).

## Provenance
- skill-foundry dry run 2026-10-16: `chess-ladder: PASSES ALL GATES` (metaphor BUILD; finder top hit isotonic-calibration norm 0.18 vs 0.6; no collision; source-labels 1 REAL 2 IMAGINED).
- OUT THERE extra (chess / sports rating), K_evidence_stats, 2026-10-16.
