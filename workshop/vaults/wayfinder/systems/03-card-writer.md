type: prototype
status: closed 2026-12-14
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

## Resolution

Built `card.py` in loadout/kits/limit/cache/cache.handoff/ (installed beside idle_handoff.py; copy in .claude/hooks/):
`python -B .claude/hooks/card.py <transcript.jsonl> [repo]` prints a card in the cards/ format;
`--three <transcript>` prints the handoff's `Done: / Left: / Watch:` lines. By code: id (cse_ -> session_), dates,
kind, repo, branch, PRs a command printed, every typed prompt (## Asked), commits since start (added to ## Done).
One hookkit.ask call (haiku) writes title, status, Done, Left undone ([max]/[claude]), Ideas, Lessons from the
prompts and final replies only, capped at 24,000 characters (GHM_CARD_CAP). No model: facts kept, judged sections
say "none seen (no model)". Reuses idle_handoff's rows/session_facts/repo_facts (nothing copied). SWEEP.md step 4
now starts a card with it where the transcript exists.
Proof: `python -B loadout/kits/limit/cache/cache.handoff/card.py --selftest` -> CARD OK; `install.py --selftest` ->
selftest ok; live on this session's own transcript (2026-12-14): a card in 4.6 s and the three lines in 5.0 s, real
haiku call, facts right after two fixes (a PR number read from a file the session wrote; branch taken from the main
checkout, not the worktree).
Not run: the ticket's check (re-card 10 carded sessions, diff against their hand cards). No carded session's
transcript is in a cloud container (only the running one); it needs Max's PC (`~/.claude/projects`) or the bench
row of wave 5 (ticket 02). Until then no field-error count exists.
