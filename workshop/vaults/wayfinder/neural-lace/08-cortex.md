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
