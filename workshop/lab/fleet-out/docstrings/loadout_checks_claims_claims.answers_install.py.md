The file has one function (`install`), no classes and no methods. The module docstring matches the code as far as I checked it. **`install` is the only item that needs a docstring.**

### Findings

| Item | Line | Status |
|---|---|---|
| module docstring | install.py:1-8 | Present. The install steps it describes match the code (details below). |
| `install(repo)` | install.py:18-19 | **No docstring** |
| classes / methods | — | None in the file |

**What I checked in the module docstring:**
- "Copies claims_answers.py and kits/hookkit.py to .claude/hooks/": `install` calls `settings_merge.kit(HERE, repo, "claims_answers.py", {"Stop": ""})` (install.py:19). `kit` copies the script and then `hookkit.py` from `LOADOUT / "kits"` into `.claude/hooks/` (settings_merge.py:247-248, settings_merge.py:237-240).
- "adds it as a Stop hook": `kit` wires each event, and an empty matcher is left out (settings_merge.py:250-252).
- "Safe to run again": `merge` replaces a group that runs the same script instead of adding a second one (settings_merge.py:148-155). `place` overwrites copies that are already there (settings_merge.py:232).
- The claims about how `claims_answers.py` behaves at runtime ("Questions sent while the session worked count too", "One process per stop; no tokens unless it blocks, and then once", "Stacks on anything") are **NOT CHECKED**. I did not read `claims_answers.py`.

**What the new `install` docstring is based on:**
- The command it writes is `python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/claims_answers.py"` (settings_merge.py:249).
- It refuses to run, before writing anything, if `repo` is not a folder or the piece is missing a file (settings_merge.py:233-236).
- A Stop hook it writes is given a timeout of `LIMIT` = 1800 s unless one is already set (settings_merge.py:56, 146-147, 152-154).
- The return value of `kit` is ignored, so `install` returns `None` (install.py:19).

### Diff

```diff
--- a/loadout/checks/claims/claims.answers/install.py
+++ b/loadout/checks/claims/claims.answers/install.py
@@ -16,6 +16,12 @@
 
 
 def install(repo: Path) -> None:
+    """Copy claims_answers.py and kits/hookkit.py to <repo>/.claude/hooks/ and add a Stop hook (no matcher)
+    running `python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/claims_answers.py"`, through settings_merge.kit.
+    Refused before anything is written if `repo` is not a folder. A second run replaces the copies and the
+    hook where they stand, so nothing is doubled. The hook gets settings_merge's time limit unless it already
+    has one.
+    """
     settings_merge.kit(HERE, repo, "claims_answers.py", {"Stop": ""})
 
 
```
