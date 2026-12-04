I added hints to every function and method in `conftest.py`. Nothing in the file is executed differently: `from __future__ import annotations` stops annotations from being evaluated when the module loads, and the typing-only imports sit under `if TYPE_CHECKING:`. Nothing was run, so neither mypy nor pytest has checked this diff.

```diff
--- a/conftest.py
+++ b/conftest.py
@@ -13,6 +13,14 @@
-import os
+from __future__ import annotations
+
+import os
 import re
 import subprocess
 import sys
+from typing import TYPE_CHECKING, Any
 
 import pytest
+
+if TYPE_CHECKING:
+    from collections.abc import Iterator
+    from pathlib import Path
+
+    from _pytest._code.code import TerminalRepr
@@ -24,3 +32,3 @@
 
-def pytest_collect_file(parent, file_path):
+def pytest_collect_file(parent: pytest.Collector, file_path: Path) -> ChecksFile | None:
     """config/checks.txt: one item per command line (comments and blank lines skipped)."""
@@ -31,3 +39,3 @@
 
-def pytest_pycollect_makemodule(module_path, parent):
+def pytest_pycollect_makemodule(module_path: Path, parent: pytest.Collector) -> ScriptFile | None:
     """Takes the place of pytest's Module for a script-style test file, so pytest never imports it."""
@@ -43,7 +51,7 @@
 class ScriptFile(pytest.File):
-    def collect(self):
+    def collect(self) -> Iterator[ScriptItem]:
         yield ScriptItem.from_parent(self, name="script")
 
 
 class ChecksFile(pytest.File):
-    def collect(self):
+    def collect(self) -> Iterator[CheckItem]:
         for n, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
@@ -60,2 +68,2 @@
-def _run(args, shell=False):
+def _run(args: str | list[str], shell: bool = False) -> None:
     env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
@@ -75,28 +83,28 @@
 class CheckItem(pytest.Item):
-    def __init__(self, *, cmd, **kw):
+    def __init__(self, *, cmd: str, **kw: Any) -> None:
         super().__init__(**kw)
         self.cmd = cmd
 
-    def runtest(self):
+    def runtest(self) -> None:
         _run(self.cmd, shell=True)
 
-    def repr_failure(self, excinfo):
+    def repr_failure(self, excinfo: pytest.ExceptionInfo[BaseException]) -> str | TerminalRepr:
         if isinstance(excinfo.value, ScriptFailed):
             return f"config/checks.txt `{self.cmd}`: {excinfo.value}"
         return super().repr_failure(excinfo)
 
-    def reportinfo(self):
+    def reportinfo(self) -> tuple[Path, None, str]:
         return self.path, None, f"check {self.cmd}"
 
 
 class ScriptItem(pytest.Item):
-    def runtest(self):
+    def runtest(self) -> None:
         _run([sys.executable, "-I", "-B", str(self.path)])
 
-    def repr_failure(self, excinfo):
+    def repr_failure(self, excinfo: pytest.ExceptionInfo[BaseException]) -> str | TerminalRepr:
         if isinstance(excinfo.value, ScriptFailed):
             return f"{os.path.relpath(self.path, ROOT)}: {excinfo.value}"
         return super().repr_failure(excinfo)
 
-    def reportinfo(self):
+    def reportinfo(self) -> tuple[Path, None, str]:
         return self.path, None, f"script {self.path.name}"
```

## Where the types come from
- **`_run`**: it is called in two ways. One passes a string with `shell=True` (`conftest.py:81`, where `self.cmd` is the stripped line from `conftest.py:51`). The other passes a list of strings (`conftest.py:94`). It never returns a value, and failure is signalled by raising `ScriptFailed` (`conftest.py:69`, `conftest.py:72`).
- **`CheckItem.__init__`, `cmd: str`**: its only caller passes `cmd=cmd`, where `cmd = line.strip()` (`conftest.py:51`, `conftest.py:53`).
- **`collect` return types**: these are generators that only yield `ScriptItem` (`conftest.py:45`) or `CheckItem` (`conftest.py:53`).
- **Hook return types**: each hook returns either `None` or one particular class (`conftest.py:28-29`, `conftest.py:37-40`).
- **`X | None` syntax**: fine at runtime anyway, because `requires-python = ">=3.11"` (`pyproject.toml:15`).
- **Pytest hooks and their parameter names**: pytest calls these, not this file. The hints follow pytest's own hook specs, which I know from memory but did not read in this repo.

## Hints I'm unsure of
1. **`pytest_pycollect_makemodule -> ScriptFile | None`**: as I remember it, pytest's hookspec declares this hook as returning `Module | None`. `ScriptFile` is a `pytest.File`, not a `pytest.Module` (`conftest.py:43`), so a type checker may complain even though the code works. I kept the true return type rather than hiding it.
2. **`repr_failure`**: as I remember it, the base `Node.repr_failure` also takes a `style` parameter. These overrides leave it out (`conftest.py:83`, `conftest.py:96`), so mypy may report an incompatible override. That's an existing signature issue, and I didn't change it because that would change the signature.
3. **`str | TerminalRepr`**: this needs `TerminalRepr` from pytest's private `_pytest._code.code`, since I believe pytest doesn't export it publicly. It is imported only under `TYPE_CHECKING`, so nothing private is imported at runtime.
4. **`pytest.ExceptionInfo`, `parent: pytest.Collector`, `file_path`/`module_path: Path`**: these need pytest 7 or later. The hooks already rely on the `file_path` and `module_path` parameter names, which came in with pytest 7, so that seems safe. Which pytest version is installed: NOT CHECKED (`pyproject.toml` pins no pytest).
5. **`reportinfo -> tuple[Path, None, str]`**: this is narrower than pytest's base type. I believe the base allows a path or a string, an int or `None`, and a string, so the narrower type should be accepted. Whether `self.path` is a `pathlib.Path` on the installed pytest: NOT CHECKED.

## Not done / not checked
- **Module-level constants**: I left `_PYTEST_STYLE`, `_TIMEOUT` and `ROOT` (`conftest.py:20-22`) without hints because their types are clear from the values assigned.
- **Other importers of `conftest.py`**: whether any other file imports it is NOT CHECKED. I couldn't search the repo, so I only read the callers inside this file.
