The note doesn't name any sources, so I had nothing to fetch. Both of its claims are NOT CHECKED. The whole file is two lines:

```
1	# inv
2	Inventory ledger. Tests: `python -m pytest -q`.
```

## Claims

| # | Claim | Source named | Verdict |
|---|---|---|---|
| 1 | The project ("inv") is an inventory ledger (README.md:1–2) | None | NOT CHECKED (no source named). Checking it would mean reading the code in that folder, and I couldn't list the folder (see below). |
| 2 | You run the tests with `python -m pytest -q` (README.md:2) | None | NOT CHECKED (no source named). I didn't find any test files or pytest settings to confirm that pytest is the test runner or that tests exist. |

## Limits
- With no sources named, nothing could be marked SUPPORTED or NOT SUPPORTED, and there are no source sentences to quote.
- I couldn't list the contents of `fixtures/task2-inventory/` because trying to read the folder returned `EISDIR`. So I don't know which other files are there (for example a `tests/` folder, `conftest.py`, `pyproject.toml` or the ledger code). To check both claims against the code, read those files by their exact paths.
