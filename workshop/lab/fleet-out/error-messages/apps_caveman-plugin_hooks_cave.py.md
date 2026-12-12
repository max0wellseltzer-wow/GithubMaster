**Short answer:** There is no `raise` in the file, and the one `sys.exit` only passes on a return code. Of the messages that get printed, two fail your test: the line printed when the hook crashes (`cave.py:212`) and the selftest's final verdict (`cave.py:197`). Neither tells the reader what to do next. Most per-check selftest messages say clearly what broke. Three are vague or don't name the broken thing (`cave.py:142`, `:155`, `:178`).

## What's in the file

| Site | Kind | What went wrong? | What to do next? | Verdict |
|---|---|---|---|---|
| — | `raise` | None in the file | — | — |
| `cave.py:220` `sys.exit(main(...))` | exit | No message. It only passes on `main`'s return code | — | n/a |
| `cave.py:211-212` systemMessage `"caveman plugin hook failed: {Type}: {error}"` | error printed to the user | Partly: it gives the Python error but not which hook (start / prompt / helper) failed | No. It doesn't say the prompt carried on without the rules, or how to find the cause | **Rewrite** |
| `cave.py:197` `"CAVE PLUGIN FAILED"` | selftest verdict | Only "failed" | No. It doesn't say where to fix things or how to check again | **Rewrite** |
| `cave.py:142` `"the rules lost their frontmatter badly or their 'Who wins' part"` | selftest check | Unclear: two different checks merged into one awkward sentence, and no file named | No | **Rewrite** (split it into two) |
| `cave.py:155` `"off still reminds"` | selftest check | Too short to understand without reading the code | No | **Rewrite** |
| `cave.py:178` `"a prompt line is over 60 words"` | selftest check | Doesn't say which line is too long | No | **Rewrite** |
| `cave.py:147-150, 154, 156-158, 161-162, 164, 166-167, 169, 172, 174, 177, 182-183, 186-187, 190-192, 194` | selftest checks | Yes. Each says plainly what was expected and didn't happen (for example `"hooks.json does not run cave.py --start on SessionStart"`, `"plugin.json is not named caveman, so its skills are not /caveman:<name>"`) | Usually implied. The new verdict line (below) covers it | OK |

## Errors that print nothing at all (not changed in the diff)
- `cave.py:207-208`: if the hook is sent bad JSON, it treats the input as `{}` and says nothing.
- `cave.py:96-97`: if the on/off setting can't be saved, nothing is printed. The comment says this is on purpose ("never stops a prompt").
- `cave.py:104`: if SKILL.md is missing, `status` reports "0 bytes" and gives no warning.
- Inside `selftest`, a missing `skills/caveman/SKILL.md` (`cave.py:65`), `hooks/hooks.json` (`cave.py:188`) or `.claude-plugin/plugin.json` (`cave.py:193`) would stop the selftest with a raw Python error dump, not a readable message. That's my reading of the code; I did not run it. NOT CHECKED. The diff doesn't change these.

## Diff

```diff
--- a/apps/caveman-plugin/hooks/cave.py
+++ b/apps/caveman-plugin/hooks/cave.py
@@ -139,7 +139,10 @@ def selftest() -> int:
         for name in ("GHM_CAVE", "GHM_STEPS"):
             os.environ.pop(name, None)
         text = rules()
-        bad += ["the rules lost their frontmatter badly or their 'Who wins' part"] * (text.startswith("---") or "Who wins" not in text)
+        bad += ["skills/caveman/SKILL.md: the header block between the two '---' lines was not stripped; "
+                "make line 1 exactly '---' and close the block with another '---' line"] * text.startswith("---")
+        bad += ["skills/caveman/SKILL.md has no 'Who wins' section; put back the part that says which rule wins"] * (
+            "Who wins" not in text)
 
         def ctx(event: str, given: dict) -> str:
             return (json.loads(answer(event, given) or "{}").get("hookSpecificOutput") or {}).get("additionalContext", "")
@@ -152,7 +155,8 @@ def selftest() -> int:
             ctx("UserPromptSubmit", {"session_id": "b", "prompt": "/caveman:caveman"})
             said = ctx("UserPromptSubmit", {"session_id": "b", "prompt": off})
             bad += [f"{off!r} did not turn it off"] * ("now off" not in said or mode("b") != "off")
-        bad += ["off still reminds"] * (REMIND in ctx("UserPromptSubmit", {"session_id": "b", "prompt": "fix the test"}))
+        bad += ["with caveman turned off, an ordinary prompt still got the caveman reminder; "
+                "check the mode(session) == \"on\" test in answer()"] * (REMIND in ctx("UserPromptSubmit", {"session_id": "b", "prompt": "fix the test"}))
         bad += ["off is not told at a start"] * (ctx("SessionStart", {"session_id": "b", "source": "startup"}) != OFF_START)
         bad += ["off in one session turned another off"] * (mode("a") != "on")
         bad += ["/caveman:caveman did not turn it on"] * ("now on" not in ctx("UserPromptSubmit", {"session_id": "b", "prompt": "/caveman:caveman"}) or mode("b") != "on")
@@ -175,7 +179,9 @@ def selftest() -> int:
         for line_name, line in (("REMIND", REMIND), ("STEPS", STEPS), ("EXPLAIN_LINE", EXPLAIN_LINE), ("SUB", SUB),
                                 ("OFF_START", OFF_START), ("RESUMED", RESUMED), ("the rules", text)):
             bad += [f"{line_name} says {word!r}, which Max's rules forbid" for word in BANNED if word in line.lower()]
-        bad += ["a prompt line is over 60 words"] * any(len(line.split()) > 60 for line in (REMIND, STEPS, EXPLAIN_LINE, SUB))
+        bad += [f"{line_name} is {len(line.split())} words, over the 60-word limit; shorten it at the top of cave.py"
+                for line_name, line in (("REMIND", REMIND), ("STEPS", STEPS), ("EXPLAIN_LINE", EXPLAIN_LINE), ("SUB", SUB))
+                if len(line.split()) > 60]
         # every switch the rules name is a skill this plugin has, and every skill is named by the rules
         named = set(re.findall(r"/caveman:(\w+)", text))
         have = {p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md")}
@@ -194,7 +200,9 @@ def selftest() -> int:
         bad += ["plugin.json is not named caveman, so its skills are not /caveman:<name>"] * (manifest.get("name") != "caveman")
     for item in bad:
         print("  " + item)
-    print("CAVE PLUGIN FAILED" if bad else "CAVE PLUGIN OK")
+    print(f"CAVE PLUGIN FAILED: {len(bad)} problem(s) listed above. Fix them in apps/caveman-plugin "
+          f"(hooks/cave.py, hooks/hooks.json, skills/), then run again: python3 -S -B {Path(__file__).resolve()} --selftest"
+          if bad else "CAVE PLUGIN OK")
     return 1 if bad else 0
 
 
@@ -209,7 +217,10 @@ def main(argv: list) -> int:
     try:
         said = answer(event, given if isinstance(given, dict) else {})
     except Exception as error:   # a broken hook must never stop a prompt or a start: say it, give nothing else
-        said = json.dumps({"systemMessage": f"caveman plugin hook failed: {type(error).__name__}: {error}"})
+        said = json.dumps({"systemMessage":
+            f"caveman plugin: the {event} hook failed ({type(error).__name__}: {error}). "
+            f"This turn went on without caveman's rules. To find the cause, run: "
+            f"python3 -S -B {Path(__file__).resolve()} --selftest"})
     if said:
         sys.stdout.reconfigure(encoding="utf-8")
         print(said)
```

Two notes on the diff:
- **Line numbers:** the `@@` line numbers in the later hunks are my estimates after the earlier insertions. I haven't checked that the patch applies cleanly. NOT CHECKED.
- **Path in messages:** I wrote the command as `{Path(__file__).resolve()}` because Claude Code copies the plugin into its own cache (`cave.py:19`). That makes the path in the message the copy that actually ran, not the source folder.
