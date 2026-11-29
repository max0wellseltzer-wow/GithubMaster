---
name: hook-cost-ledger
description: Price every hook in context tokens from the real transcripts - hook_ledger.py reads the hook_success, hook_additional_context, hook_system_message, hook_non_blocking_error and hook_cancelled attachments plus "hook error ... blocked" tool results, groups them by event and the text's first words (WHISPER, COMPACTION WARNING, [INFO] Routing task, TOPIC SWITCH CHECK), and prints fires, tokens, tokens per fire, blocks and errors with a KEEP / TRIM / DROP? verdict. Use this whenever Max asks what the hooks cost, why context fills fast, whether a whisper or routing box is worth it, before adding a new UserPromptSubmit or SessionStart hook, or when a hook shows "non-blocking error" or "cancelled". Reports only; it never edits settings (that is Max's call, then hook-preflight).
---

# hook-cost-ledger

## The problem
Every hook that prints text puts that text into context on every fire. Tonight's measure (2 days of transcripts,
2026-10-27): WHISPER 16,549 tokens over 244 fires, the two SessionStart injectors about 11,000 tokens each over 6
fires, the ruflo "[INFO] Routing task" box 9,421 tokens over 92 fires - the ruflo text is untrusted and never acted
on, so it is pure cost. Nobody had the numbers, so nobody could decide.

## Procedure
1. `python hook_ledger.py --days 7` (add `--project Autotrade` to narrow).
2. Read the verdicts:
   - DROP? - injects text, never blocks, and the text is boilerplate or untrusted (WHISPER, routing boxes, topic
     checks). Ask Max whether it earns its tokens; the `?` is because only he can say.
   - TRIM - over 200 tokens a fire; suggest a shorter output.
   - KEEP - it blocks things (a guard) or is cheap.
3. Any `errors` count above 0: the hook is failing (non-blocking error or cancelled) - report it.
4. Give Max the table and one recommendation per DROP?/TRIM line. Change nothing yourself.

## Usage
```
python hook_ledger.py [--days 7] [--project SUBSTR] [--top 20]
python hook_ledger.py --selftest
```

## Proof
`--selftest` 7/7 PASS on a temp transcript. Live run 2026-10-27 (`--days 2`): 59,344 hook tokens total, the table
above, 20 real blocks from PreToolUse guards (KEEP).

## Limits
Tokens are chars/4. The group label is the first words of the text, so two hooks that start the same are merged.

D202 limits this skill: cut only what a measurement shows changes nothing, and never cut a check to save money. Memory counts as a cost.
