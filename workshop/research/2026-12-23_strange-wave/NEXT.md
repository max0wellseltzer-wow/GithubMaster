# Undone ideas for the next wave, and how a wave is run

Checked 2026-12-25 by running or searching, not copied from a list. Doing one? Delete its line in the same commit.

## Mistakes no piece notices (acted out in front of 184 pieces)
- `--force` added to a command that was just refused or failed
- a test's expected answer changed after a red run
- a pinned version changed that nobody mentioned
- "I fixed it" when nothing changed; "I pushed it" when no push ran; "all tests pass" after one file
- a find-and-replace that matched nothing
- a write over a link instead of a file
- (cannot be helped by a hook: a whole file rewritten for one character; a write outside the project)

## Paid for, never read
- `workshop/lab/fleet-out`: 903 answers from the 2026-12-04 fleet
- 54 open bets on which preset wins; 12 tournaments still say "verdict: none yet" (`blind-twins` only needs its verdict)
- `bets.json` here: `python -B bets.py settle` from 2027-01-01

## Kinds of wave not run yet
- Crime scene: act out the mistakes above, build a guard only where nobody reacts
- Forged evidence: plant a known fault under every checker, see which still says OK
- Do what it says: follow every README literally, note where it fails
- Duel: two ideas for one job, the measure sealed first, the loser deleted
- Auction: tools bid proven value for the few words a session reads at start

## Procedure
1. Pick the kind of wave, then three to five ideas; prove each undone by searching the code.
2. Before building, write what would count as failure and what luck would score.
3. One small file each, with a `--selftest`. Run it on the real thing, against luck or on days it has not seen.
4. Doubt a good result: look for the dull explanation first. Write failures down beside the wins.
5. A real bug outranks the experiment that found it: fix it.
6. Two waves of one kind that change nothing: stop that kind.
