---
name: fresh-or-continue-check
description: Says from one transcript whether a fresh session with a handoff now costs less than going on. Use when a long session got dear or slow, before a big task, or asked 'should I start a new chat'. Reads only.
---

# Fresh or continue (check)

Every turn of a session re-reads its whole context, which is the rent. A fresh session costs one cache write of
its start, which is the buy. Going on is cheaper until the extra rent paid since the start reaches the price of one
fresh start. The rule is the one `fresh_start.py` uses; this skill runs its check once, by hand, and changes nothing.

## Steps

1. Pick the session's transcript (the newest of the repo, or the one the owner names). The folder rule is the one
   in `session-bill-last`.
2. Run the verdict from the budget tool's own functions. Defaults: a handoff of 3000 tokens, and 15000 tokens to
   get going again:
   ```bash
   python3 -S -B -c "
   import sys
   from pathlib import Path
   sys.path.insert(0, '{{GHM}}/loadout/kits/limit/budget/budget.fresh')
   import fresh_start as f
   ctx = f.contexts(Path(sys.argv[1]))
   speak, line = f.verdict(ctx, 3000, 15000)
   print('requests:', len(ctx), '| last context:', ctx[-1] if ctx else 0)
   print(line if speak else 'continue: the rent has not yet reached the price of a fresh start')
   " "<transcript>"
   ```
3. If the verdict says the fresh start may pay, write the handoff the verdict names, then start a new session with
   it. Writing a handoff is a file change: ask first.
4. If the verdict says continue, say how far the rent is from the price. Do not change anything.

## Report

```
VERDICT:  fresh start pays now | continue
context:  <last context tokens> over <requests> requests
fresh:    a fresh start would begin near <tokens> (handoff 3000, re-read 15000)
note:     <what the owner should do next>
```

## Rules

- The rule compares costs; it does not say the session's work is done. Say so when the work is not finished.
- Numbers are from the transcript and the defaults. If the owner changed the defaults, use theirs.

## When

Decide, from one session's own transcript, whether a fresh session with a handoff now costs less than going on in this one, by the ski-rental rule. Use when a long session has got dear or slow, before a big new task, or when asked whether to start a new chat. Reads only.
