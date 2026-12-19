# Receipt template

One block per fix. Keep each part short and factual. Someone who does not trust you should be able to rerun the
Before command and see the bug, then rerun the After command and see it gone.

```
## <file>:<line> — <one-line title>
Before: <the repro command> -> <what it printed or did wrong>
Change: <what changed, 1-2 lines>
After: <the same command> -> <the new result>; selftest: PASS (<which selftests ran>)
```

## Example (real, GithubMaster 2026-11-28)

```
## loadout/kits/find/index/index.cold/cold_files.py:128 — --days/--min with no value crashed with a traceback
Before: python -B cold_files.py . --days -> IndexError: list index out of range (rest[rest.index("--days") + 1])
Change: new number(rest, flag, default) helper; a missing or non-integer value stops with a message. Selftest adds missing, non-numeric and valid cases.
After: python -B cold_files.py . --days -> "--days needs a whole number, e.g. --days 365. Nothing was written." exit 1; selftest: PASS (INDEX COLD OK, benchGHM --selftests)
```

A dropped idea gets one line too: `DROPPED <file>:<line> — <why it was not a bug>`.
