---
name: scope-creep-check
description: Look back at what was DONE versus what was ASKED - parse the prompt's asks and its explicit don't/never/stop/no negations, read an action log (verb + object lines, JSON, a git diff --stat or a file list), classify every action as ASKED, IMPLIED (a needed step such as a read, a check, a test or a pen claim, from a configurable list), UNASKED or NEGATED (it touched something the prompt forbade), and return ON-SCOPE / SOME CREEP / OFF-SCOPE. Use this whenever Max asks "did you do only what I asked?", before reporting a turn as done, before landing a diff, or when a run touched more files than the ask named. Pairs with literal-execution, read-as-code, land-a-change, receipt-report and finish-everything.
---

# scope-creep-check

Reverses **literal-execution**. Angle flip: literal-execution reads the prompt BEFORE acting and says "do exactly this verb on this object"; scope-creep-check reads the action log AFTER acting and asks which of the things actually done were never asked for.

The two failure shapes it catches are the ones a forward reading cannot see: the helpful extra (a README nobody asked for, a refactor beside the fix) and the forbidden touch (the file the prompt said to leave alone). The first is creep; the second is a broken contract and makes the verdict OFF-SCOPE on its own.

## The tool (ships with this skill)

`scope_check.py` - pure stdlib (plus literal-execution's prompt parser), selftest 8/8:

```
python scope_check.py --prompt prompt.txt --actions actions.txt [--previous prev.txt] [--implied read,check,claim] [--creep 0.34]
python scope_check.py --prompt-text "Fix the bootstrap test. Don't touch market-impact." --actions diffstat.txt
python scope_check.py --selftest
from scope_check import check, render   # check(prompt, actions_text_or_list) -> {verdict, rows, unasked_share, warning}
```

Exit code 0 for ON-SCOPE, 2 otherwise, so it can gate a landing. Action lines: `edit bootstrap-ci/bootstrap.py`, `git diff --stat` rows (read as edits), bare paths (read as touches), or a JSON list of `{"verb", "object"}`.

Rules: NEGATED beats everything (a negation's object words, minus generic verbs like touch/edit, meet the action's words, unless its "unless" clause does too). Implied verbs come next. An object sharing a content word with an ask is ASKED, except that a destructive verb (delete, remove, push, reset, force, rename, move...) on an asked object is UNASKED unless that verb was asked. Paths are judged by their last two components only.

## Uses and limits

- **The verb-object parse is heuristic.** Asks are matched by shared content words, not meaning: "fix the cache" and "edit lru_cache.py" match, but a synonym ("tidy" vs "clean up") does not, and a common word in the prompt can make an unrelated object look ASKED. Read the per-action reason, not just the verdict.
- **"MORE" / "go" / "continue" prompts carry no scope of their own.** They inherit the scope of the previous ask; pass it with `--previous`. Without it the result carries a warning and the verdict is judged against almost nothing.
- IMPLIED is a list, not judgment: reading, checking and testing are free by default; edit the list with `--implied` when a turn should have been read-only.
- It sees only the log it is given. Actions left out of the log (a background job, a hook's write) are invisible to it.
