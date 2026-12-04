type: spec
status: closed 2026-12-04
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

## Resolution

Built, and it holds; the saving the Question asks about is NOT shown. `route.focus` is in
`loadout/kits/find/route/route.focus/` (`route_focus.py`, `install.py`; made by lace-loom run 2, 5 agents, 327,152
tokens; a fresh attacker found nothing blocking).

- First number (replay of the cards it would have shown), 2026-12-04, cloud container, this machine's 109 transcripts,
  learning only from earlier episodes (`workshop/vaults/sources/research/2026-12-04_neural-lace/card_replay.py`): a card
  in 18 of the 80 episodes that touched a file; 9 of those 18 named a file the episode then touched (0.500); and in
  those 9 episodes 0 search calls were made before the named file was touched. So on this data a right card would have
  removed no search at all. Ticket 01's 0.867 was carried by command targets, which a card does not name.
- What that number is NOT: one machine, mostly one long session and its helpers (told which files to open), so the
  episodes are not independent and searching was rare to begin with. Max's PC may differ; the script runs there free.
- Second number (a bench arm with and without the piece, every run RIGHT): not run. It is paid and it is Max's gate.
  With the replay above, the advice is not to pay for it until a replay on real sessions shows searches before hits.
- Differences from the Spec, each from evidence: (1) no card on SubagentStart: the hooks reference lists what that
  event carries (`agent_id`, `agent_type`) and no prompt, so only UserPromptSubmit is wired (a helper's prompt is
  readable in PreToolUse on the Agent tool; that would be another piece). (2) The card names no command: in the first
  end-to-end run both cards carried a habit command (`timeout 590`, `date`). (3) Cards are counted in their own file,
  `lace-cards.jsonl`, not in route.reflex's `lace-ledger.jsonl`: that one is appended without a bound, this one is
  rewritten to its newest 1,000 lines, and each rule would have broken the other's file. (4) The script is
  `route_focus.py` (the name `makeGHM.py piece` gives; no two hook files in the repo share a name).
- Cost: about 100 ms of Python per prompt (0 tokens when silent; a card is at most 600 characters). It is in the
  preset `lace-one` (an experiment, `loadout/presets/experiments/drafts/lace-one.json`) and in no default.
- Planted bugs: 188 of 197 noticed; the 9 left are equivalent (a `False` for a `None` the caller reads the same way,
  and import-order lines with one possible source each, as the file says).
