---
name: goalpost-lock
description: Keep every number that decides a verdict (alpha, thresholds, null counts, power targets, min_* floors, *_reps, cost multipliers) in one table whose version is the hash of its values - `survey` finds where such numbers live today by AST (comparisons, policy-named defaults, keyword arguments and assignments, `2 * cost`, `x - cost` forms) and flags the same name with conflicting values or copied across files; `version` prints gates/<sha12> of a TABLE.py or .json; `check` fails on an inline policy literal not in the table, with an allowlist that needs a reason per line. Use this whenever a gate, verdict, pass mark or CONFIRM rule is written or changed, a number like 0.05 or 1000 is typed into a comparison, someone asks "which alpha judged this?" or "did the goalposts move?", and before a result is cited against a pre-registered bar. Pairs with gate-registry, declared-count and proposed-numbers.
---

# goalpost-lock

From session max-24 (2026-10-21, transcript L5092, L5238, L5340, GT199). The numbers that decide a CONFIRM verdict
lived in several files: gates.ALPHA, a hand copy in power.py, an inline `2 * cost`, an inline `exp > 0`, and the
impostor court's own 0.10. Nothing recorded which numbers judged a result. The fix in tv-tests was
harness/gates_table.py (one table, VERSION = hash of the values, a chain of versions, refuse to judge a card
locked before the table moved) and an AST test that fails on an inline literal in gates.py. This skill is the
part that works on any code: find the numbers, hash the table, fail on a new inline one.

## The tool

`goalposts.py`, pure stdlib, AST only (never imports the code it reads), `--selftest` 12/12.

```
python goalposts.py survey C:/Autotrade/tv-tests/harness [--top 15] [--json]
python goalposts.py version harness/gates_table.py           # gates/424115b42dbe (7 entries)
python goalposts.py check harness/gates.py harness/power.py --table harness/gates_table.py [--allow ALLOW.txt] [--strict]
python goalposts.py --selftest
```

- TABLE: a .py with a literal `TABLE = {...}` or `ENTRIES = {key: (value, meaning)}`, or a .json dict. The version
  formula is the one gates_table.py uses (`json.dumps(values, sort_keys=True)`, sha256, first 12 hex), so the two
  agree.
- check output per literal: `INLINE` (value not in the table - fails), `COPY` (equals a table value; read it from
  the table instead - fails only with `--strict`), `ALLOWED` (allowlisted, reason printed).
- ALLOW.txt lines: `GLOB VALUE REASON...`, for example
  `mcs.py 0.10 Hansen-Lunde-Nason MCS convention, deliberately not the CONFIRM alpha`. A line with no reason is
  REFUSED (exit 2).
- Ints 0, 1, -1 in comparisons are counting, not policy, and are skipped. A float in any comparison counts.

## Real run (2026-10-24, read-only on C:\Autotrade\tv-tests\harness)

```
SURVEY 241 policy-shaped literal(s) in 30 file(s); 6 name conflict(s), 2 duplicated name(s)
CONFLICT alpha: 0.05 x37 (autopsy.py:61 ...) | 0.1 x1 (mcs.py:20)
CONFLICT nulls: 999 x10 (panel.py:336 ...) | 9 x5 (finder_fox.py:246 ...) | 1000 x4 (evaluate.py:23 ...) | 0 x2 (evolve.py:300 ...) | 200 x1 (finder_fox.py:385) | 500 x1 (finder_fox.py:410)
DUPLICATE power=0.8 in 6 files: odds.py:553, odds.py:581, panel.py:464, panel.py:591, power.py:29, power_at_look.py:52
```
`check gates.py power.py --table gates_table.py` failed on 3: the 1e-12 float tolerance twice (the prototype test
exempts it by hand; here it belongs in ALLOW.txt with its reason) and `MAX_TIMES 10000000` in power.py.
A conflict is not automatically a bug (a finder's 9 nulls is a speed pass, not a CONFIRM); it is a number someone
should decide is policy (table) or not (allowlist with a reason).

## Uses and limits
- Shape-based: a policy number passed positionally (`f(x, 0.05)`) or named something ordinary is missed; add the
  name pattern or read the survey's VALUE lines.
- The tool does not keep the version chain or refuse to judge locked cards; that lives in the project
  (gates_table.moved_since). This tool gives the version string to stamp on a verdict.
- Read-only; it never edits code. Moving a number into the table is a normal code change with tests.
- Not for proving a gate can fail (gate-registry), record counts (declared-count), or numbers Claude invented in
  prose (proposed-numbers).

## Scars
- 2026-10-21 (L5092, L5238, L5340): the CONFIRM numbers in four files; power.py's hand copy of alpha could drift
  from gates.ALPHA silently. GT199 built the table and a gates.py-only AST test; other files stayed unchecked.
- 2026-10-21: the impostor court's MCS alpha 0.10 is deliberately not the CONFIRM alpha; a blanket "no inline
  alpha" rule would have flagged it as a bug. Hence the allowlist with a required reason.
- 2026-10-24: first survey printed six copies of 0.05 under CONFLICT alpha and hid the one 0.1; conflict lines now
  group by value.
- 2026-10-24: foundry dry run passed yaml-safe, metaphor, finder (top hit rule-text-locator 0.19 vs 0.6),
  collision; stopped only at source-labels (no claim lines in a pitch).
