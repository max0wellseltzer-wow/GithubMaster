# Wave 6: what crosses from one context to the next

Index and legend: `../19-the-hundred-cards.md`.

### 051 `packet.brief`
- asks: can a handoff be held to 600 tokens by code?
- runs: the state packet takes the handbrief's shape; a checker counts it (card 008) and fails over 600; it uses the keywords Max's test found read right ("closed", "never").
- costs: at most 600 tokens at a resume.
- rests on: language assignment 4 (14 of 14 against 12 of 14, in Max's test).
- floor: session 2 of the resume task is right as often as with `packet.state`.
- dies if: session 2 costs more turns than with `packet.state`.

### 052 `lift.marks`
- asks: how does the reader know how a line is known?
- runs: a card or handoff line carries `saw` or `recall` and a receipt number; a hook refuses a `did` with no receipt.
- costs: a few characters a line; one script run a card.
- rests on: language assignment 5 (BRAID); system 4.
- floor: a true card passes, 10 of 10.
- dies if: the lead acts on a planted false claim as often with the check as without.

### 053 `packet.receipts`
- asks: can the next session trust a handoff line without re-reading?
- runs: each handoff line is tied to a logged command; a script checks them before the next session is shown the handoff.
- costs: one script run at a resume.
- rests on: bred child `receipacket`.
- floor: a line whose command never ran is flagged, 10 of 10.
- dies if: session 2 re-reads the files anyway (its tool calls show it).

### 054 `packet.fix`
- asks: can a resume start from one command and not from a summary?
- runs: the packet holds the last fixed position (a commit, the passing tests), the next three moves, and one command that takes the fix.
- costs: about ten lines at a resume.
- rests on: far parent `reckonit` (left over: no state summary at all).
- floor: session 2 is right on the resume task.
- dies if: session 2 costs more than with a summary.

### 055 `packet.pair`
- asks: where do two independent handoffs disagree?
- runs: one handoff by code, one by a small model; a script lines them up; only the lines that disagree are marked for the next session to check.
- costs: the small model's handoff, printed.
- rests on: far parent `raiff`.
- floor: a planted false line shows up as a disagreement, 8 of 10.
- dies if: the second handoff costs more than the errors it catches save.

### 056 `packet.parity`
- asks: can a reader tell it misread a compressed note?
- runs: a note ends with one line made by code: how many decisions, the sum of its numbers, its negations listed. `parity.py check` recomputes it.
- costs: one line a note.
- rests on: far parent `surity`; Max's write-up (one flipped decision).
- floor: a flipped negation or a changed number is caught, 20 of 20.
- dies if: the line costs more tokens than sutra saved on the note.

### 057 `packet.delta`
- asks: can a handoff be only what changed since the last one?
- runs: handoffs as a chain of deltas, each with its commit range; the reader starts from the tail.
- costs: the last delta at a resume.
- rests on: bred child `datepacket`.
- floor: any fact in the full chain is found from the tail in at most three hops.
- dies if: session 2 has to read the whole chain.

### 058 `lift.cage`
- asks: does the final report claim something the session's log does not show?
- runs: receipt-cage's `cage.py` as a Stop check: a report that fails is sent back.
- costs: one script run at the end. A failing report costs a turn.
- rests on: language assignment 6. Its own record, both sides: 1,436 of 1,650 false claims caught, and 67% of one kind missed.
- floor (on cost, as for every lift piece): at most one extra turn a task in the median.
- dies if: false claims in final reports are no rarer with it, on tasks with planted temptations.

### 059 `budget.stop`
- asks: has this task passed its limit?
- runs: a Stop and PreToolUse hook reads the meter's file; past the limit it tells the session to write its packet and stop.
- costs: one file read a turn.
- rests on: S3.
- floor: it never cuts a task under its limit; it never stops a write half way.
- dies if: sessions answer it with work that costs more (a dearer resume).

### 060 `budget.tide`
- asks: after a long pause, is re-reading the whole context cheaper than a fresh start?
- runs: at the first prompt after the cache's lifetime has passed, it prices both roads and names the cheaper.
- costs: one hook run a prompt.
- rests on: far parent `tiche`; S1 (a 1-hour write is 2 times input).
- floor: it advises, never acts.
- dies if: on a task with a planted 70-minute pause, following it does not lower the billed total.
