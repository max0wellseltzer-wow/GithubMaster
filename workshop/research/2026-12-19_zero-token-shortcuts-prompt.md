# Prompt: build zero-token shortcuts (copy everything below the line)

---

Goal: make the agent spend fewer of ITS OWN tokens. Build code that does a job the model would otherwise do by
thinking or by several tool calls: a shortcut it takes for almost zero model tokens. Running the code costs CPU;
that is fine. Model tokens are what we save.

Work in this order. Do every step; skip none.

1. Find before you build. Search the repo for pieces that already answer prompts or tool calls by code (hooks on
   UserPromptSubmit / PreToolUse / PostToolUse, CLIs, caches, indexes, "reflex", "route", "shortcut", "cache",
   "precompute"). If one exists, EXTEND IT IN PLACE. A second copy of a working piece is a defect, not a feature.
2. Pick shortcuts by measured cost, not by taste. For each candidate say: what the model does today (turns, tool
   calls, tokens if a transcript shows them), and what the code would do instead. Rank by tokens saved times how
   often it happens. The best shortcuts fire often and replace a whole model turn.
3. The strongest shortcut kinds, best first:
   a. A prompt answered by code with no model request at all (e.g. a UserPromptSubmit hook that blocks the prompt
      and shows a command's output: "status", "staged", "unpushed"). Zero model tokens.
   b. A tool call answered or shrunk before it reaches the context (cached reads, trimmed output, one command that
      replaces five lookups). Fewer tokens per turn.
   c. A precomputed map the model reads once instead of exploring (a code graph, an index, a one-line answer file).
   d. A check that runs as code at the end instead of the model re-reading its own work.
4. Safety is part of the shortcut. Anything that runs on a prompt runs without a human looking: read-only
   commands only, an allowlist of command SHAPES (not a blocklist), no shell, a timeout, bounded output, an escape
   hatch that always sends the prompt to the model (e.g. a "claude:" prefix). Exact-phrase match only; never fuzzy,
   so a real request is never swallowed.
5. Keep every layer in step. If a faster native layer, a mirror, a doc or a test copies the list you changed,
   change it too, and run ITS test. A shortcut that silently breaks a neighbour costs more than it saves.
6. Prove it. Add a selftest that checks each new shortcut is allowed, unique and fires. Run the piece's own test, then
   the repo's whole check. Fire each shortcut live once and show the output. State numbers only from output you saw.
7. Ship it. Commit only the files you changed, push, open a draft PR, and report in a few lines: what was added,
   what was dropped and why, what is still failing and whether it was there before you.

Spirit: every time the model would think, ask "could code have known this already?" When yes, write the code once
and let every later session skip the thinking. Be ambitious in what you look for and strict in what you ship.
