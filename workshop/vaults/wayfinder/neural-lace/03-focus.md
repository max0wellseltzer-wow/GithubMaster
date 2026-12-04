type: spec
status: open
blocked-by: 1

## Question

Does a focus card at prompt time, built from the synapse table, cut search turns without ever costing a RIGHT answer?

Answered by two numbers: the replay hit rate of the cards it would have shown (from ticket 01's `replay`), and a
bench arm with and without the piece, every run RIGHT. Made 2026-12-04 by makeGHM.py.

## Spec (the piece to build: `route.focus`, in the folder `loadout/kits/find/route/`, script `focus.py`, a hook on hookkit)

Make it with `python -B workshop/build/makeGHM.py piece kits/find/route/<the piece name> "<one sentence>" --hook UserPromptSubmit`.
It needs `index.synapse` (its installer copies `synapse.py` beside it, the way `index.sessions` reaches `index.trigram`).

What it is: attention. At prompt time the table from ticket 01 names where sessions like this one went, so the model
starts there and does not search. No code runs at prompt time today (grounding note hooks-plumbing, gap G2).

- On UserPromptSubmit: `ask` the synapse table with the prompt. If nothing clears the floor: print NOTHING. Past
  cards that always spoke lost on the bench (forced rule cards +11% to +15%, a graph map at start +67%:
  first-whole-preset tickets 23 and 25), so silence is the default and a card must earn its bytes.
- The card, as `additionalContext`, at most 600 characters, written as facts, not orders (the hooks reference warns
  that imperative injected text can read as injection):
  `[lace] Sessions here that began like this prompt used: <file> (edited N of M times), <file>, <file>. Usual
  command: <head>. Learned from M past episodes; it is a pointer, not a rule.`
- Subagents: on SubagentStart the same card is built from the subagent's prompt when the event carries one.
- Every card appends one JSON line to `lace-ledger.jsonl` in the git folder: time, session id, the files named,
  bytes. `synapse.py learn` reads that ledger: a named file the session then touched is a hit; a card with no hit
  in its episode counts against those term-target links (weight minus 1, never below 0). So a card that keeps
  missing goes silent by itself.
- Selftest (must be able to FAIL): with a learned made-up table, a matching prompt yields a card naming the right
  file and under 600 characters; an unrelated prompt yields no output at all; a missing or broken table yields no
  output and no error; the ledger line is written.
