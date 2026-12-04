type: experiment
status: open
blocked-by: 1

## Question

Does a trained scorer beat the counting table of ticket 01 on replay, on episodes it never saw?

Answered by one command with no model call: `synapse.py replay` against the same episodes scored by the trained
scorer, both predicting each episode only from earlier ones. The bar is the table's hit@3 without the targets most
episodes touch (0.417 on this container's 36 scored episodes, 2026-12-04; Max's PC has 1,680 transcripts and is
where the number that matters will come from). If the scorer does not beat the table by more than the spread
between three shuffled orders, it is not built: a counting table that is as good is cheaper to trust.
What it would be: weights learned from Max's own transcripts (prompt words to files and commands), trained and
run in native code on the machine's own processor (this container's has AVX-512), no model call, no network.
This is the "neural network" part of Max's ask in the literal sense, and it must earn its place by a number.
Made 2026-12-04 by makeGHM.py.

## Result so far (2026-12-04, cloud container; the ticket stays open for the PC's corpus)

Run: `python -I -B workshop/vaults/sources/research/2026-12-04_neural-lace/cortex_trial.py <repo>` (free, no model
call, about 2 minutes). 92 episodes with a prompt, 57 scored. Share of episodes where one of the top 3 was really
touched, not counting targets most earlier episodes touched; time order, then three shuffled orders:

| scorer | time order | shuffled 11 | shuffled 22 | shuffled 33 |
|---|---|---|---|---|
| counting table (ticket 01) | 0.439 | 0.404 | 0.439 | 0.351 |
| trained, step 0.3 | 0.351 | 0.404 | 0.439 | 0.386 |
| trained, step 0.1, two passes | 0.368 | 0.351 | 0.386 | 0.281 |
| trained, step 1.0 | 0.456 | 0.474 | 0.526 | 0.439 |

Not beaten. The table's own spread across the shuffled orders is 0.088. Two of three settings lose to the table.
The best one gains 0.017 in time order (26 against 25 of 57 episodes), far inside that spread, and it was picked
after looking, which the bar forbids. It also offers nothing more often (7 to 11 episodes against 4 to 6). So
on this corpus the trained scorer is NOT built, by this ticket's own rule. What stays unknown: the same run on the
PC's 1,680 transcripts, with the setting fixed beforehand (take step 1.0, since this run suggests it and that
corpus has not been looked at). Until that run, the table is the lace's only learner.
