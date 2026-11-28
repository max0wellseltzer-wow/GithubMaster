---
name: legacy-view
description: Lists what a text or module leaves behind after its author leaves, as artifacts written, docs kept and debts left (TODO, hard-coded paths, magic numbers, temporary hacks). Use this whenever Max wraps up a session or retires a module and wants the inheritance list. Pairs with handoff-pack, vestigial, archive-without-bloat and pov-core.
---

# legacy-view

A TIME lens of the point-of-view family (engine: pov-core). It stands at the moment after the author has gone and lists the inheritance. In code (ast), artifacts are files the module writes, docs are module and function docstrings, and debts are TODO/FIXME comments, hard-coded paths, magic numbers, bare excepts, open() outside a with block and functions with no docstring. In text, it finds named files and things created, mentions of notes, docs and ledgers, and debt words (workaround, later, temporary, known issue, fails again).

## The tool (ships with this skill)

```
python legacy_view.py --selftest
python legacy_view.py <file.py|file.md|text> [--json]
```
```python
from legacy_view import apply
[f["what"] for f in apply("tool.py")["findings"] if f["part"] == "debts"]
```
Example: `[legacy-view] (code) leaves 0 artifacts, 0 docs, 7 debts (debt per doc 7.0)`

## Uses and limits

- The magic-number rule is blunt. Every literal other than 0, 1, -1, 2, 10 and 100 counts, including well-named constants, so read the list rather than the count.
- Text mode is word matching. "Later" in "two days later" is counted as a debt.
- It lists what stays behind and does not check that the docs are accurate (see map-vs-territory).
