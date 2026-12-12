# What a big card hunt taught about tokens (session 1dc5b89b, 2026-10-31)

A lesson, not a rule (D197). Numbers are the harness's per-agent token counts for this job.

- **Sort first with a reader that can't search.** A `lean-reader` turned about 300 KB of asks into a table for about 220k tokens with 3-5 tool calls. An agent reading and checking the same amount as it went used 135-194k for less, and 330-370k when it ran many one-by-one checks.
- **Tell agents to group checks into one script per topic.** It cut tool calls from 136 to about 60-90 for similar rows.
- **Yield falls fast.** One session's own transcript gave a card per 19k tokens. Mining every older plan gave one per 130k, though it also gave a verdict on everything.
- **"DONE" is the verdict to distrust.** In a blind audit 6 of 54 sampled were wrong against 2 of 136 for REJECTED; re-reading 249 of them found 78 wrong or partial. A file with a matching name isn't evidence. Spend the re-check there, not across the board.
- **Scripts over reading in the main session.** Agents returned short reports and wrote their findings to files, which kept each main-session turn cheap.
- **A tv-tests `check.bat` costs 49 minutes on this PC under load.** Run it once per batch of cards, not once per idea.
