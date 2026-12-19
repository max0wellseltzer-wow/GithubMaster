Every function in `loadout/blessGHM.py` already had parameter and return hints. What was missing: bare `dict`/`list` with no element types, the two module constants, and the empty-list locals that a checker can't infer. This diff fills those in and nothing else.

```diff
--- a/loadout/blessGHM.py
+++ b/loadout/blessGHM.py
@@ -20,30 +20,38 @@
 import shutil
 import subprocess
 import sys
 from pathlib import Path
+from typing import TYPE_CHECKING
 
 G = Path(__file__).resolve().parent
 sys.path.insert(0, str(G))
 import settings_merge  # noqa: E402
 
 sys.path.insert(0, str(G / "kits/limit/budget/budget.lean"))
 sys.path.insert(0, str(G / "checks/dupes/dupes.hooks"))
 from lean_p import LEAN  # noqa: E402
 import dupes_hooks  # noqa: E402
 
-UNUSED = ["Workflow", "ListAgents", "ReadNotifications", "ShowOnboardingRolePicker"]
+if TYPE_CHECKING:
+    from typing import Any, Callable
+    Held = Callable[[Path], bool]
+    Act = Callable[[Path], object]
+    Blessing = tuple[str, str, str, str, Held, Act | None]   # name, kind, what, receipt, held, act
+    Row = tuple[str, str, bool, str, str, Act | None]        # name, kind, held, what, receipt, act
+
+UNUSED: list[str] = ["Workflow", "ListAgents", "ReadNotifications", "ShowOnboardingRolePicker"]
 
 
-def shared(repo: Path) -> dict:
+def shared(repo: Path) -> dict[str, Any]:
     try:
         return json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8-sig"))
     except (OSError, ValueError):
         return {}
 
 
-def denied(repo: Path) -> list:
+def denied(repo: Path) -> list[str]:
     return shared(repo).get("permissions", {}).get("deny", [])
 
 
-def envs(repo: Path) -> dict:
+def envs(repo: Path) -> dict[str, str]:
     return shared(repo).get("env", {})
@@ -56,9 +64,9 @@
         settings_merge.save(repo / ".claude/settings.json", s)
 
 
-def stale_copies(repo: Path) -> list:
+def stale_copies(repo: Path) -> list[tuple[Path, Path]]:
     """(copy, source) for each .claude/hooks file that differs from the one piece file of its name in loadout/."""
-    out = []
+    out: list[tuple[Path, Path]] = []
     for copy in sorted((repo / ".claude/hooks").glob("*.py")):
         src = [p for p in (repo / "loadout").rglob(copy.name) if "__pycache__" not in p.parts]
         if len(src) == 1 and not filecmp.cmp(copy, src[0], shallow=False):
@@ -82,7 +90,7 @@
 
 
 R22, R23 = "22-cards.md", "23-hard.md"
-BLESSINGS = [
+BLESSINGS: list[Blessing] = [
     ("deny.unused", "ON", "tools no session here calls are denied, so their schemas leave every request: " + ", ".join(UNUSED),
      f"{R22}: deny Artifact -10% median 5 v 5; the screen's deny lever -7%",
      lambda r: all(t in denied(r) for t in UNUSED), lambda r: settings_merge.merge(r, deny=UNUSED)),
@@ -124,22 +132,22 @@
 ]
 
 
-def report(repo: Path) -> list:
+def report(repo: Path) -> list[Row]:
     return [(name, kind, held(repo), what, receipt, act) for name, kind, what, receipt, held, act in BLESSINGS]
 
 
-def apply(repo: Path) -> list:
-    done = []
+def apply(repo: Path) -> list[str]:
+    done: list[str] = []
     for name, kind, held, what, receipt, act in report(repo):
         if not held and act:
             act(repo)
             done.append(name)
     return done
 
 
 def selftest() -> int:
     import tempfile
-    bad = []
+    bad: list[str] = []
     with tempfile.TemporaryDirectory() as t:
         r = Path(t)
         (r / ".claude/hooks").mkdir(parents=True)
```

## Why behaviour stays the same
- The file has `from __future__ import annotations` (loadout/blessGHM.py:16), so every annotation, module-level ones included, is stored as a string and never run.
- That's why `Any`, `Callable` and the aliases can sit under `if TYPE_CHECKING:`. At runtime the only new code is `from typing import TYPE_CHECKING`.
- Defining the aliases at runtime would need Python 3.10+ for `X | None`. Keeping them under `TYPE_CHECKING` avoids that requirement.

## Where the types come from
- **Blessing tuples**: unpacked as `name, kind, what, receipt, held, act` at loadout/blessGHM.py:128. The first four are string literals (:86–123). `held` is a lambda returning a bool or `bench_envsafe`/`bill_right` (`-> bool`, :74, :79). `act` is either `None` (:112, :121, :123) or a one-argument callable.
- **What `act` returns**: it varies.
  - `settings_merge.merge` returns `dict` (loadout/settings_merge.py:133).
  - `settings_merge.env` returns `dict` (loadout/settings_merge.py:348).
  - `drop_env` and `fresh_copies` return `None` (:52, :69).
  - `dupes_hooks.fix` returns an int count (loadout/checks/dupes/dupes.hooks/dupes_hooks.py:71–89).
  - The `rule.lean` lambda returns a tuple (:99).
  - So I used `Callable[[Path], object]`. `apply` ignores the result (:135).
- **`held` in `Row`**: for `hooks.twins`, `not dupes_hooks.twins(r)` is a bool because `twins` returns a list (dupes_hooks.py:49–59).
- **`stale_copies`**: appends `(copy, src[0])`, both `Path` (:65).
- **`apply`**: appends `name`, which is a `str`. `selftest` only adds f-strings to `bad` (:153–162).

## Hints I was unsure of
1. **`shared -> dict[str, Any]`**: `json.loads` can return a non-dict if the file holds a JSON list. The code calls `.get` on the result anyway (:45, :49), so it already assumes a dict. The hint states that assumption; it doesn't guarantee it.
2. **`envs -> dict[str, str]`**: settings JSON might hold a non-string value. `int(envs(r).get(..., "12000"))` (:111) works either way. Use `dict[str, Any]` if you'd rather not claim strings.
3. **`denied -> list[str]`**: assumes every deny rule is a string, as `settings_merge.forms` produces (settings_merge.py:122–130). Not enforced when the file is read.
4. **`Act = Callable[[Path], object]`**: it's loose on purpose, because the return types differ (above). `Callable[[Path], Any]` would work just as well.
5. **`LEAN`**: it's used as `LEAN + "\n"` passed to `write_text` (:99), so it's presumably a `str`. I didn't open `lean_p.py`, so this is NOT CHECKED. No hint depends on it.
6. **Other modules importing `report`/`apply`/`BLESSINGS` from blessGHM**: NOT CHECKED, because I had no way to search the repo. Narrowing `list` to `list[Row]` and `list[str]` could surface new type-checker warnings there, but won't change runtime behaviour.
7. **Lambdas inside `BLESSINGS`**: they can't carry inline annotations, so they're typed only through `list[Blessing]`. The variables in the `__main__` block (`a`, `repo`, `rows`, `missing`) and `before`/`after` in `selftest` can be inferred, so I left them alone.
