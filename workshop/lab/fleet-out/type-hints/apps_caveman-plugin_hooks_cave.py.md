The file already has a return type on every function (cave.py:63, 69, 73, 82, 88, 100, 107, 134, 144, 201). What was missing were the contents of the bare `dict` and `list` annotations, plus two empty-list locals that a type checker cannot infer a type for.

```diff
--- a/apps/caveman-plugin/hooks/cave.py
+++ b/apps/caveman-plugin/hooks/cave.py
@@ -27,6 +27,7 @@
 import sys
 import time
 from pathlib import Path
+from typing import Any
 
 ROOT = Path(__file__).resolve().parent.parent          # the plugin's folder
 RULES = ROOT / "skills" / "caveman" / "SKILL.md"
@@ -70,7 +71,7 @@
     return Path(os.environ.get("CLAUDE_PLUGIN_DATA") or Path.home() / ".claude" / "caveman-ghm") / "state.json"
 
 
-def load() -> dict:
+def load() -> dict[str, dict[str, Any]]:
     try:
         held = json.loads(store().read_text(encoding="utf-8"))
     except (OSError, ValueError):
@@ -104,15 +105,16 @@
             f"caveman status: rules from {RULES} ({RULES.stat().st_size if RULES.is_file() else 0} bytes)"]
 
 
-def answer(event: str, given: dict) -> str:
+def answer(event: str, given: dict[str, Any]) -> str:
     """What one hook event is given, as Claude Code's hook JSON ("" for nothing)."""
     session = str(given.get("session_id") or "")
     if event == "SubagentStart":
         said = SUB
     elif event == "SessionStart":
         said = OFF_START if mode(session) == "off" else RESUMED if given.get("source") == "resume" else rules()
     else:
-        prompt, lines = str(given.get("prompt") or ""), []
+        prompt = str(given.get("prompt") or "")
+        lines: list[str] = []
         if OFF.search(prompt):
             set_mode(session, "off")
             lines.append("caveman now off for this session: write normal, complete sentences.")
@@ -133,15 +135,15 @@
 
 def selftest() -> int:
     import tempfile
-    bad = []
+    bad: list[str] = []
     with tempfile.TemporaryDirectory() as tmp:
         os.environ["CLAUDE_PLUGIN_DATA"] = tmp
         for name in ("GHM_CAVE", "GHM_STEPS"):
             os.environ.pop(name, None)
         text = rules()
         bad += ["the rules lost their frontmatter badly or their 'Who wins' part"] * (text.startswith("---") or "Who wins" not in text)
 
-        def ctx(event: str, given: dict) -> str:
+        def ctx(event: str, given: dict[str, Any]) -> str:
             return (json.loads(answer(event, given) or "{}").get("hookSpecificOutput") or {}).get("additionalContext", "")
 
         bad += ["a start was not given the whole rules"] * (ctx("SessionStart", {"session_id": "a", "source": "startup"}) != text)
@@ -198,7 +200,7 @@
     return 1 if bad else 0
 
 
-def main(argv: list) -> int:
+def main(argv: list[str]) -> int:
     if "--selftest" in argv:
         return selftest()
     event = "SessionStart" if "--start" in argv else "SubagentStart" if "--sub" in argv else "UserPromptSubmit"
```

## Where each type came from
- **`main(argv: list[str])`**: the only call in this file is `main(sys.argv[1:])` (cave.py:220).
- **`answer(..., given: dict[str, Any])`**: `main` passes the parsed stdin JSON, or `{}` if it is not a dict (cave.py:206-210). The selftest passes dicts with string values (cave.py:147 onward). The values come from JSON, so they are `Any`.
- **`load() -> dict[str, dict[str, Any]]`**: `load` only keeps entries whose value is a dict (cave.py:79). `set_mode` stores `{"mode": str, "at": float}` (cave.py:90). The file is read from disk, so the values are typed `Any`.
- **`lines: list[str]`**: only strings are added to it (cave.py:118, 121, 123, 125, 127, 129). I split the tuple assignment into two lines because a variable cannot be annotated inside one. It runs the same way.
- **`bad: list[str]`**: only lists of strings are added to it (cave.py:142 onward).

## Hints I'm unsure of
1. **`from typing import Any`**: this adds one standard-library import, which the file's "standard library only" rule allows (cave.py:1). The hook runs on every prompt (cave.py:5), so it adds a small import cost each time. I did not check whether `typing` is already loaded by `json`, `re` or `pathlib` under `python3 -S -B` (NOT CHECKED). If you don't want the import, use `dict[str, object]` instead. Then `mode()` (cave.py:85) would need a `str(...)` around its return value to pass a type check, and that is a small change to the code, not just a hint.
2. **`Any` vs `object`**: the values of `given` and of the stored state are untrusted JSON. `Any` lets them through without a check. I chose it so no code had to change.
3. **Other callers**: I only read cave.py. I did not check whether anything else imports `answer`, `load` or `main` (NOT CHECKED). The docstring says the plugin folder is copied into Claude Code's cache (cave.py:19), so other callers are unlikely. I did not open hooks.json either (NOT CHECKED). The selftest reads it at cave.py:188, which shows it runs `cave.py` with flags as a command.
4. I left the inferred locals and module constants without annotations (`held`, `said`, `hooks`, `wired`, `manifest`, `ROOT`, the regexes). Their types are clear from the values assigned to them.

I have not run mypy or `--selftest` on the patched file (NOT CHECKED).
