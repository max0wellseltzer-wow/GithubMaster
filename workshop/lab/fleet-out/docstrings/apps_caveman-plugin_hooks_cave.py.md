Checked every function in `apps/caveman-plugin/hooks/cave.py`. There are **no classes**. Of the 10 functions, 2 already have accurate docstrings, and 8 have none (7 top-level, plus `ctx` inside `selftest`). None have a docstring that is out of date.

## Already accurate (no change)

| Function | Docstring | Why it is still accurate |
|---|---|---|
| `rules()` | cave.py:64 | Line 66 removes the leading `---…---` block, then trims the whitespace around the text. |
| `answer()` | cave.py:108 | It returns hook JSON, or `""` when there is nothing to say (cave.py:131). |

## No docstring

| Function | Line |
|---|---|
| `store()` | cave.py:69 |
| `load()` | cave.py:73 |
| `mode()` | cave.py:82 |
| `set_mode()` | cave.py:88 |
| `status()` | cave.py:100 |
| `selftest()` | cave.py:134 |
| `ctx()` (inside `selftest`) | cave.py:144 |
| `main()` | cave.py:201 |

Some facts in the new docstrings come straight from the code:
- **`load`:** `float(v.get("at", 0))` at cave.py:79 is not inside the `try` block (cave.py:74-77). A non-numeric `"at"` raises an error there.
- **`set_mode`:** it rewrites the file from `load()` (cave.py:89), so it also drops expired sessions.
- **`status`:** the hooks line is fixed text (cave.py:103), not read from `hooks.json`.
- **`selftest`:** it sets `CLAUDE_PLUGIN_DATA` to a temporary folder (cave.py:138) and never sets it back. That folder is deleted when the `with` block ends (cave.py:137).
- **`main`:** it returns 0 on every hook path (cave.py:216). `--selftest` returns `selftest()`'s code instead (cave.py:203).

```diff
--- a/apps/caveman-plugin/hooks/cave.py
+++ b/apps/caveman-plugin/hooks/cave.py
@@ -69,2 +69,3 @@
 def store() -> Path:
+    """The file holding each session's on/off: state.json in CLAUDE_PLUGIN_DATA, else in ~/.claude/caveman-ghm."""
     return Path(os.environ.get("CLAUDE_PLUGIN_DATA") or Path.home() / ".claude" / "caveman-ghm") / "state.json"
@@ -73,2 +74,7 @@
 def load() -> dict:
+    """Every session's remembered on/off, as {session_id: {"mode": "on"|"off", "at": epoch seconds}}.
+
+    Entries older than KEEP (30 days) or that are not dicts are dropped; a missing, unreadable, invalid or
+    non-object file gives {}. A non-numeric "at" is not caught here: float() raises.
+    """
     try:
@@ -82,2 +88,3 @@
 def mode(session: str) -> str:
+    """"on" or "off" for this session: GHM_CAVE=off forces "off" everywhere; else the stored mode, default "on"."""
     if (os.environ.get("GHM_CAVE") or "").strip().lower() == "off":
@@ -88,2 +95,6 @@
 def set_mode(session: str, to: str) -> None:
+    """Remember `to` for this session, stamped now; written to state.tmp, then os.replace'd over state.json.
+
+    The file is rewritten from load(), so expired sessions are pruned too. An OSError is swallowed: never stops a prompt.
+    """
     held = load()
@@ -100,2 +111,6 @@
 def status(session: str) -> list[str]:
+    """The three lines /caveman:status adds: this session's mode (noting GHM_CAVE=off), the hooks, the rules file.
+
+    The hooks line is fixed text, not read from hooks.json; the rules size is 0 bytes when SKILL.md is missing.
+    """
     forced = (os.environ.get("GHM_CAVE") or "").strip().lower() == "off"
@@ -134,2 +149,7 @@
 def selftest() -> int:
+    """Check every hook line against the rules, plus the skills, hooks.json and plugin.json; 0 if all pass, else 1.
+
+    Prints each failure, then CAVE PLUGIN OK or CAVE PLUGIN FAILED. Runs in a temporary data folder and leaves
+    CLAUDE_PLUGIN_DATA pointing at it (deleted afterwards), with GHM_CAVE and GHM_STEPS unset.
+    """
     import tempfile
@@ -144,2 +164,3 @@
         def ctx(event: str, given: dict) -> str:
+            """The additionalContext answer() gives for this event and input ("" when it gives nothing)."""
             return (json.loads(answer(event, given) or "{}").get("hookSpecificOutput") or {}).get("additionalContext", "")
@@ -201,2 +222,7 @@
 def main(argv: list) -> int:
+    """Run the hook named in argv (--start, --sub, else --prompt) on the JSON on stdin and print its reply.
+
+    --selftest runs selftest() and returns its code. Bad or non-object stdin counts as {}. Any error in answer()
+    is printed as a systemMessage instead of failing, so every hook run returns 0.
+    """
     if "--selftest" in argv:
```

NOT CHECKED: whether the diff applies cleanly with `patch`. I worked out the hunk line numbers by hand from the file and did not run anything.
