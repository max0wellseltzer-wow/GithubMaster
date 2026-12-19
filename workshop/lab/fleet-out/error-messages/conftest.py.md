## Every error path in conftest.py

conftest.py has no `sys.exit` calls and no `print` calls. It has two `raise` statements. Both go through `repr_failure`, which adds a prefix (conftest.py:85, conftest.py:98).

| Where | Message the user sees | Says what went wrong? | Says what to do next? |
|---|---|---|---|
| conftest.py:69 | `<file or check>: timed out after 600s` followed by the last 4000 characters of stdout | Partly. It doesn't say the process was stopped, or that the output is cut short. | **No.** It doesn't mention `GHM_SCRIPT_TEST_TIMEOUT` (defined at conftest.py:21) or how to run the item alone. |
| conftest.py:72 | `<file or check>: exit 1` followed by the last 4000 characters of stdout and of stderr | Barely. "exit 1" is jargon, and the output is cut short without saying so. | **No.** It doesn't give the command to rerun and see the full output. For scripts that command is `python -I -B <path>` from the repository root (conftest.py:94), which the user can't easily guess. |

Two problems I found but left out of the diff, because they are not `raise` statements:
- conftest.py:21: if `GHM_SCRIPT_TEST_TIMEOUT` is not a whole number, `int()` raises `invalid literal for int() with base 10: '...'`. That message doesn't name the variable.
- conftest.py:68: when a run times out, only stdout is kept and `e.stderr` is thrown away. A hang that wrote its error to stderr shows nothing.

## Rewrite

The prefixes added at conftest.py:85 and :98 stay the same. A failure would now read like this: ``config/checks.txt `ruff check .`: failed with exit code 1. To see the full output, run it from the repository root: ruff check .``

```diff
--- a/conftest.py
+++ b/conftest.py
@@ -13,6 +13,7 @@
 import os
 import re
+import shlex
 import subprocess
 import sys
 
 import pytest
@@ -60,13 +61,24 @@
 def _run(args, shell=False):
+    shown = args if shell else shlex.join(args)  # the exact command, so the user can rerun it by hand
     env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
     try:
         done = subprocess.run(
             args, shell=shell, cwd=ROOT, env=env, capture_output=True, text=True,
             encoding="utf-8", errors="replace", timeout=_TIMEOUT,
         )
     except subprocess.TimeoutExpired as e:
         out = e.stdout.decode("utf-8", "replace") if isinstance(e.stdout, bytes) else (e.stdout or "")
-        raise ScriptFailed(f"timed out after {_TIMEOUT}s\n{out[-4000:]}") from None
+        raise ScriptFailed(
+            f"did not finish within {_TIMEOUT} seconds, so it was stopped.\n"
+            f"If it is only slow, allow more time: GHM_SCRIPT_TEST_TIMEOUT=<seconds> pytest -q\n"
+            f"If it hangs, run it alone from the repository root to see where: {shown}\n"
+            f"Output before it was stopped (last 4000 characters of stdout):\n{out[-4000:]}"
+        ) from None
     if done.returncode != 0:
         tail = (done.stdout[-4000:] + "\n" + done.stderr[-4000:]).strip()
-        raise ScriptFailed(f"exit {done.returncode}\n{tail}")
+        raise ScriptFailed(
+            f"failed with exit code {done.returncode}.\n"
+            f"To see the full output, run it from the repository root: {shown}\n"
+            f"Last 4000 characters of stdout, then of stderr:\n{tail}"
+        )
```

Notes:
- `shlex.join` puts quotes around `sys.executable` if its path has spaces. For checks, `args` is already the shell line from config/checks.txt (conftest.py:81), so it is shown as written.
- I have not run pytest with this change.
