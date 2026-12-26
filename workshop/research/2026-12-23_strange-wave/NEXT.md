# Undone ideas for the next wave, and how a wave is run

Checked 2026-12-25 by running or searching, not copied from a list. Doing one? Delete its line in the same commit.

## Mistakes no piece notices (`crime.py --unseen` acts them out again)
- a write over a link instead of a file; a write outside the project; a whole file rewritten for one digit
- noticed only where Deck is there (`budget.deck`): line numbers from a Read pasted into a file, a file cut off mid-line, a
  session that edits its own permissions

## Left by the wave system (`../2026-12-26_wave-system/README.md`)
- 68 of 312 planted faults still pass a guard's own selftest: `forged.py --show guard.running`, then `guard.worktree`, `cut.ask`, `herdr.verbs`
- six pieces say "not measured yet": `vows.py`

## Paid for, never read
- `workshop/lab/fleet-out`: 903 answers from the 2026-12-04 fleet
- 54 open bets on which preset wins; 12 tournaments still say "verdict: none yet" (`blind-twins` only needs its verdict)
- `bets.json` here: `python -B bets.py settle` from 2027-01-01

## Kinds of wave not run yet
- Look-alikes: play real transcripts past the guards and count how often each speaks out of turn (needs a PC with sessions;
  `../2026-12-26_wave-system/innocents.py` does it with past commits)
- Duel: two ideas for one job, the measure sealed first, the loser deleted
- Auction: tools bid proven value for the few words a session reads at start

## Procedure
1. Pick the kind of wave, then three to five ideas; prove each undone by searching the code.
2. Before building, write what would count as failure and what luck would score.
3. One small file each, with a `--selftest`. Run it on the real thing, against luck or on days it has not seen.
4. Doubt a good result: look for the dull explanation first. Write failures down beside the wins.
5. A real bug outranks the experiment that found it: fix it.
6. Two waves of one kind that change nothing: stop that kind.
