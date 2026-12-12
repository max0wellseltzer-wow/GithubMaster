---
name: blend-compose
description: Lint a typed-knob TOML - a .blend.toml or any config table such as alerts.toml [defaults] - against a schema of knob types (int, float, bool, enum, position, list[str]) with ranges and required flags - refuse unknown or misspelt knobs with a did-you-mean, ambiguous values (a bool for a number, a numeric string, 20.5 for an int), bad enum values, out-of-range values, positions off the 1/1000 grid and a missing or unknown question line, while naming every lattice coercion it allows (int to float, integral float to int); --emit prints the normalised table. Use this whenever a blend, screen or rule config is written or edited by hand, before a config reaches code that would coerce it silently, and when a knob typo might be silently ignored.
---
# blend-compose

## The problem
Plan §E.4 / §E.6 (eager-cray, 2026-10-13) asked that a blend file declare its question (timing or premium), use typed
knobs where misspellings are refused, name every coercion through the type lattice and quantise positions to 1/1000
before the door; the red line was "lint passes a blend with an unknown knob or an ambiguous coercion". tv-blend never
landed, but the same failure exists in every hand-written TOML: TOML happily parses `threshold = true` or
`lookbak = 20`, and Python then treats True as 1 or never reads the misspelt key.

## Procedure
1. Write a schema once per file kind (`[knobs.NAME] type min max required values`, optional `[question] allowed`).
2. Lint the file; fix every error row. COERCION rows are allowed but named, so the reader sees `900 -> 900.0`.
3. `--emit` to see exactly what the code will receive.

## Tool
```
python blend_compose.py C:\Autotrade\tv-screener\screener\intraday\alerts.example.toml --schema _work\alerts_schema.toml --table defaults --emit
  COERCION      cooldown_s       int 900 -> float
  [defaults]
  cooldown_s = 900.0 ...
  CLEAN
python blend_compose.py my.blend.toml --schema blend_schema.toml
  UNKNOWN_KNOB  lookbak   not in the schema (did you mean 'lookback'?)
python blend_compose.py --selftest      # 13 PASS lines
```
Real run 2026-10-16: the alerts example [defaults] table against a schema written from `alerts.py`'s Rule fields -
CLEAN with one named coercion. Exit 0 clean, 1 errors, 2 bad arguments.

## Proof
Selftest 13/13. Planted 7, caught 7 (`_work/p_compose_blend.json`: bool as number, quantisation, non-integral int,
unknown knobs, required knobs, coercion vs error, list elements).

## Provenance
skill-foundry dry run 2026-10-16: `blend-compose: PASSES ALL GATES (dry run - nothing created)` (top finder hit
cron-parse norm 0.14). Source [REAL: C:\Autotrade\plans\tv_blend_v3_raw\skills\blend-compose\SKILL.md; plan §E.4, §E.6].

Pairs with schema-contract (row data), alert-forge (alert rule sets), data-hygiene and safe-bulk-edit.
