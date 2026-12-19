The file has two checks, at `tests/test_PROJNAME.py:16` and `:17`. Both can fail, and neither uses a mock or copies the code it tests. The weak point is coverage: a common mistake in `status` would still pass both checks, and `main` has no test at all.

**How the harness works.** `check` adds an entry to `FAILS` whenever `got != want` (`test_PROJNAME.py:11-13`). The script then exits 1 if `FAILS` has anything in it (`:22`). An exception raised inside `status` would also stop the script before it reaches the PASS line. So a failing check does make the run fail.

**Code under test.** `status` returns `"NO VALUE"` only when `value is None`, and `"OK"` otherwise (`src/PROJNAME/PROJNAME.py:16-18`).

| Test | Can it fail? | Flag |
|---|---|---|
| `"a value is OK"`: `status(3) == "OK"` (`:16`) | Yes. It fails if `status` returns anything other than `"OK"` for a value that isn't `None`. | Passes when the behaviour breaks (see below) |
| `"no value is a status, not a guess"`: `status(None) == "NO VALUE"` (`:17`) | Yes. It fails if the `None` branch at `PROJNAME.py:16-17` is removed or changed. | Not flagged |

### Flagged: `"a value is OK"` passes when the behaviour breaks

The input `3` is truthy. If someone changes `if value is None:` to `if not value:` at `PROJNAME.py:16`, both checks still pass. But `status(0)` and `status("")` would then return `"NO VALUE"`. That goes against the docstring's rule that a value is `"OK"` (`PROJNAME.py:15`), and against the module's stated habit of never mixing up "no value" with a real value (`PROJNAME.py:5-6`).

**Change that would make it real:** add checks for falsy values, which are real values:

```python
check("zero is a value", m.status(0), "OK")
check("empty string is a value", m.status(""), "OK")
check("False is a value", m.status(False), "OK")
```

### Not covered: `main`

No test calls `main` (`PROJNAME.py:21-23`). Its argument handling, `argv[0] if argv else None`, could break without any test noticing. For example, it might always pass `argv`, or index the list without the empty check, which would raise `IndexError` on `[]`. The fix is to capture stdout and check both paths:

```python
import io, contextlib
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = m.main([])
check("main with no args reports NO VALUE", (rc, buf.getvalue()), (0, "NO VALUE\n"))
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = m.main(["x"])
check("main with an arg reports OK", (rc, buf.getvalue()), (0, "OK\n"))
```

**NOT CHECKED:** whether anything other than `python -I -B tests/test_PROJNAME.py` runs this file, such as pytest collection. Under pytest, the `sys.exit` at module level (`:22`) would fire at import time.
