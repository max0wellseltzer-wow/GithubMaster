## conftest.py: docstring audit

**Existing docstrings checked against the code. All three still match:**
- Module docstring (conftest.py:1-12): it says scripts run under `python -I -B` from the repository root (conftest.py:94, conftest.py:64), checks.txt is collected one item per line (conftest.py:50-53), and the timeout comes from `GHM_SCRIPT_TEST_TIMEOUT` with a default of 600 (conftest.py:21). The claim about `pyproject.toml` exclusions is **NOT CHECKED**.
- `pytest_collect_file` (conftest.py:26) matches conftest.py:27-29.
- `pytest_pycollect_makemodule` (conftest.py:33) matches conftest.py:34-40. One gap: it does not say that an unreadable file returns `None` and goes to pytest's own Module (conftest.py:36-37). Nothing in it is wrong, so I left it alone.

**No docstring (14):**
- `ScriptFile` and `ScriptFile.collect` (conftest.py:43-44)
- `ChecksFile` and `ChecksFile.collect` (conftest.py:48-49)
- `ScriptFailed` (conftest.py:56)
- `_run` (conftest.py:60)
- `CheckItem`, `__init__`, `runtest`, `repr_failure`, `reportinfo` (conftest.py:75-88)
- `ScriptItem`, `runtest`, `repr_failure`, `reportinfo` (conftest.py:92-101)

Two details the new docstrings record:
- **Timeout output:** on a timeout, `_run` reports only the end of stdout (conftest.py:68-69). On a non-zero exit it reports the end of both stdout and stderr (conftest.py:71).
- **`-I` and the environment:** `ScriptItem` runs the script with `-I` (conftest.py:94). The environment variables that `_run` sets (conftest.py:61) are therefore probably ignored by the script. I took this from CPython's documented `-I`/`-E` behaviour, not from anything in this repo, so it is **NOT CHECKED** here.

```diff
--- a/conftest.py
+++ b/conftest.py
@@ -43,15 +43,24 @@
 class ScriptFile(pytest.File):
+    """A script-style test file (no `def test_`, no `class Test`), collected without being imported."""
+
     def collect(self):
+        """Yield the file's single item, named "script", which runs the whole file."""
         yield ScriptItem.from_parent(self, name="script")
 
 
 class ChecksFile(pytest.File):
+    """config/checks.txt: the gate commands a commit and CI must pass."""
+
     def collect(self):
+        """Yield one CheckItem per line that is not blank or a `#` comment, named `line<N>: <command>`.
+
+        N counts from 1 over every line, skipped ones included, so it is the line number in the file.
+        """
         for n, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
             cmd = line.strip()
             if cmd and not cmd.startswith("#"):
                 yield CheckItem.from_parent(self, name=f"line{n}: {cmd}", cmd=cmd)
 
 
 class ScriptFailed(Exception):
-    pass
+    """A script or check exited non-zero or timed out; the message gives the reason and the output tail."""
@@ -60,3 +69,9 @@
 def _run(args, shell=False):
+    """Run `args` from the repository root; raise ScriptFailed unless it exits 0 within _TIMEOUT seconds.
+
+    `args` is an argv list, or a command string when `shell` is True. The environment is os.environ plus
+    PYTHONIOENCODING=utf-8 and PYTHONDONTWRITEBYTECODE=1. On a non-zero exit the message is `exit <code>` and the
+    last 4000 characters of stdout and of stderr; on a timeout it is the last 4000 characters of stdout only.
+    """
     env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
     try:
@@ -75,15 +90,21 @@
 class CheckItem(pytest.Item):
+    """One command line from config/checks.txt, run through the shell; passes on exit 0."""
+
     def __init__(self, *, cmd, **kw):
+        """Store `cmd`, the stripped command line; other keywords go to pytest.Item."""
         super().__init__(**kw)
         self.cmd = cmd
 
     def runtest(self):
+        """Run the command with shell=True from the repository root; ScriptFailed on non-zero exit or timeout."""
         _run(self.cmd, shell=True)
 
     def repr_failure(self, excinfo):
+        """For ScriptFailed, report "config/checks.txt `<cmd>`: <reason>"; otherwise use pytest's default."""
         if isinstance(excinfo.value, ScriptFailed):
             return f"config/checks.txt `{self.cmd}`: {excinfo.value}"
         return super().repr_failure(excinfo)
 
     def reportinfo(self):
+        """Locate the item at config/checks.txt with no line number and label it "check <cmd>"."""
         return self.path, None, f"check {self.cmd}"
@@ -92,11 +113,19 @@
 class ScriptItem(pytest.Item):
+    """The single item of a script-style test file; passes when the script exits 0."""
+
     def runtest(self):
+        """Run this file as `<sys.executable> -I -B <path>` from the repository root.
+
+        Raises ScriptFailed on a non-zero exit or timeout. Under -I, PYTHON* variables set by _run are ignored.
+        """
         _run([sys.executable, "-I", "-B", str(self.path)])
 
     def repr_failure(self, excinfo):
+        """For ScriptFailed, report "<path relative to the repo root>: <reason>"; otherwise pytest's default."""
         if isinstance(excinfo.value, ScriptFailed):
             return f"{os.path.relpath(self.path, ROOT)}: {excinfo.value}"
         return super().repr_failure(excinfo)
 
     def reportinfo(self):
+        """Locate the item at its file with no line number and label it "script <filename>"."""
         return self.path, None, f"script {self.path.name}"
```
