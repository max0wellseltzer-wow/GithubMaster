---
name: cache-cost-advisor-switch
description: Installs a hook making a mid-session model switch ask first, with its dollar cost, when it would empty a warm cache. Use when the owner wants a warning before a switch throws away the cache. Edits the settings file.
---

# Cache cost advisor (switch)

Adds a PreModelSwitch hook. When a switch is tried while the cache is warm and the conversation is large, the hook
asks the owner with the figures: the context size and the dollars the cache rewrite would cost. A cold cache or a
small conversation passes without a question.

## Steps

1. Ask the owner: "Add a model-switch hook to `<repo>/.claude/settings.json`? A switch in a long, warm session will
   ask first, with its cost." Wait for a yes.
2. Install:
   ```bash
   python3 -B {{GHM}}/loadout/kits/limit/cache/cache.keep/install.py <repo>
   ```
3. Run the hook's self test:
   ```bash
   python3 -S -B <repo>/.claude/hooks/cache_keep.py --selftest
   ```
4. Tell the owner: the hook runs only when a switch is tried. It costs nothing at start or per turn.

## Report

```
HOOK:     PreModelSwitch added to <repo>/.claude/settings.json
script:   <repo>/.claude/hooks/cache_keep.py
selftest: ok | <fault>
trigger:  a model switch while the cache is warm and the conversation is large
```

## Rules

- Install only with the owner's yes.
- The hook asks; it does not block the switch. The owner decides.

## When

Install the hook that makes a mid-session model switch ask first, with its cost in dollars, when the switch would empty a warm prompt cache. Use when the owner switches models in long sessions, or wants a warning before a switch throws away the cache. It edits the repo's settings file.
