---
name: deny-list-advisor
description: Find the junk folders (.venv, venv, node_modules, __pycache__, site-packages, dist, build, cache, .git/objects) that Read, Grep and Glob calls keep reaching in the real transcripts, price them in tokens from the size of each result, mark each DENIED or OPEN against the deny lists in every settings file, and print the deny line to add plus the settings-probe check that proves it. Use this whenever Max asks why a session read a virtualenv or node_modules, how to stop wasted reads, before adding a permissions.deny line, or when a Grep came back full of site-packages hits. Reports only; adding a deny line is Max's call.
---

# deny-list-advisor

## The problem
2026-10-26: a session read files inside `C:\Autotrade\quality-kit\.venv`. Max had a deny added for it
(`Read(//c/Autotrade/quality-kit/.venv/**)`), proven with settings-probe. Nobody knew which other junk folders were
being read, or what they cost.

## Procedure
1. `python deny_advisor.py --days 14` (default settings: global settings.json/.local.json and C:\Autotrade\.claude).
2. For each OPEN line, ask: was the read deliberate? Reading a plugin's cached SKILL.md (`plugins/cache`) to run
   that plugin is real work - no deny. A `__pycache__` or `site-packages` read almost never is.
3. Suggest to Max the deny lines worth adding, with tokens saved. After he says yes, add it (update-config) and run
   the settings-probe command to prove BLOCKED.

## Usage
```
python deny_advisor.py [--days 14] [--project SUBSTR] [--settings FILE ...]
python deny_advisor.py --selftest
```

## Proof
`--selftest` 8/8 PASS. Live run 2026-10-27 (134 transcripts, 14 days): quality-kit/.venv DENIED (3 earlier calls);
plugins/cache OPEN, 6 calls, ~5,600 tokens (deliberate plugin reads); two `__pycache__` folders OPEN, tiny.

## Limits
Bash `cat`/`grep` reads are not counted (only the Read/Grep/Glob tools). Tokens are result chars/4.
