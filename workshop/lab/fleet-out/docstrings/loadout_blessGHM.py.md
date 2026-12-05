## Missing or outdated docstrings in `loadout/blessGHM.py`

The file has no classes. It has 11 module-level functions. 10 of them have no docstring. One has a docstring that leaves things out.

| Function | Line | Problem |
|---|---|---|
| `shared` | loadout/blessGHM.py:37 | none |
| `denied` | loadout/blessGHM.py:44 | none |
| `envs` | loadout/blessGHM.py:48 | none |
| `drop_env` | loadout/blessGHM.py:52 | none |
| `stale_copies` | loadout/blessGHM.py:59–60 | **incomplete**: it says "each .claude/hooks file", but the code only looks at `*.py` (:62). It also skips `__pycache__` (:63) and only compares when exactly one source file matches (:64). |
| `fresh_copies` | loadout/blessGHM.py:69 | none |
| `bench_envsafe` | loadout/blessGHM.py:74 | none |
| `bill_right` | loadout/blessGHM.py:79 | none |
| `report` | loadout/blessGHM.py:127 | none |
| `apply` | loadout/blessGHM.py:131 | none |
| `selftest` | loadout/blessGHM.py:140 | none |

The lambdas inside `BLESSINGS` (:86–123) are left out because they can't hold docstrings.

```diff
--- a/loadout/blessGHM.py
+++ b/loadout/blessGHM.py
@@ -37,1 +37,2 @@
 def shared(repo: Path) -> dict:
+    """The repo's .claude/settings.json as a dict (a UTF-8 BOM is tolerated); {} if it is unreadable or not valid JSON."""
@@ -44,1 +45,2 @@
 def denied(repo: Path) -> list:
+    """The permissions.deny list of the repo's shared settings; [] if absent."""
@@ -48,1 +50,2 @@
 def envs(repo: Path) -> dict:
+    """The env block of the repo's shared settings; {} if absent."""
@@ -52,1 +55,2 @@
 def drop_env(repo: Path, name: str) -> None:
+    """Remove env var `name` from the repo's shared settings and save them; writes nothing if it is not set."""
@@ -59,2 +63,2 @@
 def stale_copies(repo: Path) -> list:
-    """(copy, source) for each .claude/hooks file that differs from the one piece file of its name in loadout/."""
+    """(copy, source) for each .claude/hooks/*.py whose name matches exactly one file under loadout/ (outside __pycache__) and whose bytes differ from it."""
@@ -69,1 +73,2 @@
 def fresh_copies(repo: Path) -> None:
+    """Overwrite each stale .claude/hooks copy with its loadout/ source, as found by stale_copies."""
@@ -74,1 +79,2 @@
 def bench_envsafe(repo: Path) -> bool:
+    """True if workshop/bench/benchGHM.py exists and contains the hook_env line that builds on os.environ with CLAUDE_PROJECT_DIR (a text check)."""
@@ -79,1 +85,2 @@
 def bill_right(repo: Path) -> bool:
+    """True if loadout/kits/limit/budget/budget.bill/install.py exists and its --selftest exits 0."""
@@ -127,1 +134,2 @@
 def report(repo: Path) -> list:
+    """One (name, kind, held, what, receipt, act) row per blessing in BLESSINGS order, with held evaluated against repo."""
@@ -131,1 +139,2 @@
 def apply(repo: Path) -> list:
+    """Run the apply step of every blessing that is not held and has one; return their names in order (does not re-check afterwards)."""
@@ -140,1 +149,5 @@
 def selftest() -> int:
+    """Build a temp repo: thinking-off and context-management env set, deny [Artifact], an owned GHM_OWNER env, a stale hook copy.
+
+    Checks that seven blessings are missing before apply and held after it, that the existing deny and env value survive,
+    and that a second apply changes nothing. Prints the findings; returns 0 if clean, 1 otherwise."""
```

## Two things to check by hand

- **Module docstring (out of scope, flagged only):** line 10 says `--apply` removes every KEPT-OFF lever. But `caps.kept` is KEPT-OFF and has no apply step (`None` at loadout/blessGHM.py:112), so `--apply` leaves it alone.
- **NOT CHECKED:** I didn't read `settings_merge.save/merge/env` or `dupes_hooks.twins/fix`. Two claims depend on them: the module docstring's line 14 ("Only settings.local.json… only by the twins repair"), and my wording that `drop_env` "saves" the settings.
