type: experiment
status: open
blocked-by: none

## Question

Which tools and calls do the bench's permission denials hit, and does any repeat? (record them in the usage row first)

The bench row (`workshop/bench/benchGHM.py`, the usage row writer) records the denied tool name and whether the
same call repeated; then count. Round 2 killed a denial gate (NO_STRAND): the rows hold counts, not causes, and a
refusal already stops the call.
