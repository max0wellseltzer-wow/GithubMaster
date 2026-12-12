---
name: extractor-coverage
description: Find the lines a regex or line-pattern extractor silently skipped in a human document - every line containing the trigger words (depends, lands after, amends, requires, red test, a D-row or erratum form) that NO match of the extractor covered, printed as UNCAPTURED with its line number, plus a coverage percentage and an exit code. Works on the real parser (FILE.py:FUNC - it records every match the function makes through Python's re module, compiled patterns included, without editing or caching the parser) or on bare --pattern regexes. Use this whenever a script derives counts, waves, phases, dependencies or ids from plan cards, DECISIONS, errata or ledgers by regex; after adding a new form to such a document; when a derived order or count looks wrong (cards in the wrong wave, a duplicate, a missing card); and before trusting any parser over prose written by several sessions. Companion to declared-count (which can only check forms someone declared).
---

# extractor-coverage

From the 2026-10-19 plan session (skill-mine report, candidate #10). plans/card_audit.py's wave tool "didn't read the
`depends:` form, which put the four impostor-lab cards too early. Two cards that belong to phase 8 sat in phase 6,
five combined cards were missing, and two duplicate cards were counted twice" (transcript L28615). The fixes were a
wider regex `depends(?: on)?:? ...`, aliases ("the full card of GTxx") and hybrids ("lands after", "amends:"). Each
miss was silent: a parser that does not match a line produces no error, only a wrong result downstream. This tool
makes the misses loud by listing every line that looks like it should have been read and was not.

## Procedure

1. Pick trigger words that mark the lines the extractor is meant to read - generously, including forms you suspect
   exist (`\bdepends\b|lands after|amends:|\bafter GT[0-9]+|\brequires GT[0-9]+`).
2. Run it on the real parser and the real document, scoped to where the forms live:
   `python coverage.py --doc C:/Autotrade/plans/PLAN.md --trigger "..." --extractor "C:/Autotrade/plans/card_audit.py:depends" --scope-heading "^### (GT[0-9]+|H-[A-Z]):"`
3. Read every UNCAPTURED line. Each is one of: a form the parser must learn (fix the parser, rerun until it is
   captured), prose that only mentions the word (fine; `--ignore` it or raise `--allow`), or a line in the wrong
   form (fix the document).
4. Keep the command next to the parser (its docstring or test) so the next new form is caught the day it appears.

## The tool

```
python coverage.py --doc PLAN.md --trigger "depends|lands after|amends" --extractor "FILE.py:FUNC"
python coverage.py --doc PLAN.md --trigger "depends" --pattern "depends on ([^\n]+)" [--pattern ...]
       [--scope-heading REGEX] [--ignore REGEX] [--max-lines 3] [--allow N] [--show 40] [--json]
python coverage.py --selftest                       # 8 checks
```

Pure stdlib. The extractor's file is loaded with bytecode writing off and `re` is restored afterwards, even if the
extractor raises. Pass Windows paths (`C:/...`) to `--extractor`: Git Bash rewrites `/c/...:func`. A match spanning
`--max-lines` lines or more counts as a container (a regex that cuts out a whole card), not a reader.

## Receipt (real run, 2026-10-19, read-only on plans/PLAN.md and plans/card_audit.py)

```
--extractor card_audit.py:depends, trigger "\bdepends\b|lands after|amends:", scope cards:
UNCAPTURED PLAN.md:4028: - not in phase 3: a second `panel.run` at 2x; it is needed only when control depends on cost ...
UNCAPTURED PLAN.md:4525: ... so a tied winner no longer depends on the order t...
COVERAGE 107/109 trigger lines captured (98.2%), uncaptured 2; 480 matches recorded; extractor returned 181 items

the pre-fix parser (--pattern "depends on ([^\n]+)"), same document and scope:
UNCAPTURED PLAN.md:113: - repo: tv-screener · class CONTRACT · cost M · depends GT177 · phase 6.
COVERAGE 17/109 trigger lines captured (15.6%), uncaptured 92

--extractor card_audit.py:audit, trigger red-test lines: COVERAGE 169/189 (89.4%), uncaptured 20
```

Reading: today's `depends` parser reads every dependency declaration; the 2 uncaptured lines are prose ("depends on
cost"), not misses. The narrow pre-fix regex would have missed 92 of 109 lines, which is the kind of gap that put
cards in the wrong wave. The `audit` run's 20 are `done when: red tests fail ...` and plant lines: audit needs only
one red-test line per card, so these are expected, which shows the tool lists candidates to judge, not verdicts.

## Uses and limits

- Coverage is per line, not per occurrence: a line with two forms, one read, counts as captured.
- A trigger that is too wide floods the output with prose; too narrow, and it hides exactly the undeclared forms the
  tool exists for. Start wide, then `--ignore` the prose patterns you have checked.
- Only matches made through Python's `re` module are seen (not `str.split`, `startswith`, a third-party regex
  library or a hand-written tokenizer); such an extractor shows 0 matches recorded, which is itself the warning.
- Running `--extractor` executes the parser's module code; point it only at your own parsers.
