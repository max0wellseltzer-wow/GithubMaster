---
name: guard-hole-hunt
description: Hardens a command guard with must-refuse and must-pass tables of real commands, failing row first. Use when hardening a write guard, closing a reported guard hole, or a guard refuses ordinary work.
---

# Guard hole hunt: two tables

A guard is wrong two ways: a hole (a write it lets through) and a false refusal (ordinary work it blocks). Hunt
both, always with real command strings.

## The tables (in the guard's selftest)

```
MORE_REFUSED = (("name", "the command"), ...)    # guard_bash must refuse each
MORE_FREE    = (("name", "the command"), ...)    # guard_bash must pass each
```

## Holes found and closed on 2026-12-15 (look for these first)

| Hole | Example |
|---|---|
| imports by string | `python -c "__import__('os').system(...)"`, `importlib.import_module('os')` |
| other interpreters | `perl -e 'open(F,">x")'`, `node -e "require('fs').writeFileSync(...)"`, `ruby -e`, `php -r` |
| write, then run | `printf ... > a.sh && bash a.sh` (what the script does is text the guard never reads) |
| commands behind commands | `... | xargs touch`, `find . -exec touch {} \;`, `rsync src dst` |
| moving main through an API | `gh api -X PATCH repos/o/r/git/refs/heads/main` (a reviewed PR merge, `pulls/N/merge`, may pass: the owner's call) |

False refusals worth a free row: `$(pwd)/x`, `$(mktemp -d)`, `${VAR:-default}`, `$(git rev-parse --show-toplevel)`,
`grep -l x *.md | xargs wc -l`, `find -exec grep`.

## Method

1. Add the row first and run the selftest: a hole row must FAIL (prove the hole), a free row must FAIL if it is a
   real false refusal.
2. Make the smallest change in the guard; the same selftest passes.
3. A hole you cannot close without state across calls (a variable set in an earlier call): keep it as an expected
   failure row, so closing it later is noticed.
4. Run the repo's full check: a guard change can refuse the repo's own scripts.

Interpreters reading code by meaning should refuse only code with write or exec words; prints and reads pass.

## When

Harden a command guard (a PreToolUse hook that refuses Bash writes it cannot read) with two tables of real commands, one that must be refused and one that must pass, adding each hole as a refused row that fails first and each false refusal as a free row, so neither side regresses. Use when hardening a write guard, closing a reported guard hole, or when a guard refuses ordinary work.
