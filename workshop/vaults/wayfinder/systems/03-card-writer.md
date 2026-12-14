type: prototype
status: claimed by fa0985e4
blocked-by: none

## Question

Build the handoff and card writer: code fills ids, SHAs, files, PRs from git and the transcript; hookkit.ask writes only Done / Left / Watch. The weekly sweep cards sessions with it

Evidence: writing the handoff came up in 49 of 192 cards; the weekly sweep (workshop/vaults/sessions/SWEEP.md) cards
every session with a large model. Build on, do not redo: loadout/kits/limit/cache/cache.handoff/idle_handoff.py
(`start <transcript> [repo]` already writes the by-code block of the standard handoff), shutdown.stub
(shutdown_stub.py: goal, commits, uncommitted, last words), workshop/vaults/sessions/collect.py (card format).
Answer: one command `card <transcript.jsonl>` that prints a card in the cards/ format with every fact field from
code and only Done / Left undone / Lessons from hookkit.ask on the person's prompts + final replies (capped). Check:
re-card 10 carded sessions whose transcripts exist and diff against their hand-made cards; count fields wrong.
