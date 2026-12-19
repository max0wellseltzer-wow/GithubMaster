## What the file has

- **`raise`**: there are none in the file.
- **`sys.exit`**: one, at `claims_answers.py:121`. It passes on the exit code from `selftest()` and has no message of its own. The words come from `kit.report`, which prints each problem indented and then `CLAIMS.ANSWERS OK` or `CLAIMS.ANSWERS FAILED` (`loadout/kits/hookkit.py:303-307`). Nothing to fix here.
- **Printed messages**: the file never calls `print` itself. Its messages go out in two ways:
  1. The Stop-hook block reason at `claims_answers.py:87-88`, which `kit.run` prints as JSON (`hookkit.py:54-56`).
  2. The selftest failure strings at `claims_answers.py:112,113,115,116`, which `kit.report` prints (`hookkit.py:304-305`).
- **Silent paths, with no message by design**:
  - If the transcript can't be read, the hook returns `None` (`claims_answers.py:83-84`, stated in the docstring at line 12).
  - Any exception is caught by `kit.run` and written to `hookkit-errors.jsonl` in the git folder (`hookkit.py:57-58,75-77`). The session sees nothing.

## Verdicts

| Where | Message | Says what went wrong? | Says what to do? | Verdict |
|---|---|---|---|---|
| `:87-88` | `[claims.answers] The owner asked, and no reply this turn answered: "…" . Answer each, plainly, before you stop.` | Yes. It quotes the questions. | Yes | **Mostly fine.** One gap: it shows only `left[:4]` and cuts each question at 120 characters, without saying anything was left out. With 5 or more missed questions, the session is told to "answer each" but can't see them all. Small fix below. |
| `:112` | `answered: blocked=True` | Half. It shows what happened, not what should have happened. | No | Rewrite |
| `:113` | `answered: blocked twice` | Unclear. The real meaning is "blocked even though `stop_hook_active` was set". | No | Rewrite |
| `:115` | `question not quoted` | Vague: which question, quoted where? | No | Rewrite |
| `:116` | `no transcript spoke` | Hard to read. It means the hook replied when the event had no `transcript_path`. | No | Rewrite |
| `:121` | (exit code only) | n/a | n/a | Fine |

## Diff

```diff
--- a/loadout/checks/claims/claims.answers/claims_answers.py
+++ b/loadout/checks/claims/claims.answers/claims_answers.py
@@ -85,7 +85,9 @@ def reply(ev: dict) -> dict | None:
     left = unanswered(*turn(lines))
     if left:
         return kit.block("[claims.answers] The owner asked, and no reply this turn answered: "
-                         + " | ".join(f'"{q[:120]}"' for q in left[:4]) + ". Answer each, plainly, before you stop.")
+                         + " | ".join(f'"{q[:120]}"' for q in left[:4])
+                         + (f" (and {len(left) - 4} more question(s) from this turn)" if len(left) > 4 else "")
+                         + ". Answer each, plainly, before you stop.")
     return None
 
 
@@ -109,11 +111,18 @@ def selftest() -> int:
         path = top / "t.jsonl"
         path.write_text("\n".join(lines), encoding="utf-8")
         got = reply({"transcript_path": str(path)})
-        bad += [f"{name}: blocked={got is not None}"] * ((got is not None) != blocked)
-        bad += [f"{name}: blocked twice"] * (reply({"transcript_path": str(path), "stop_hook_active": True}) is not None)
+        bad += [f"{name}: the hook {'sent the session back' if got is not None else 'let it stop'}, but it should "
+                f"have {'sent it back' if blocked else 'let it stop'}. Check turn() and unanswered()"
+                ] * ((got is not None) != blocked)
+        bad += [f"{name}: the hook sent the session back even though stop_hook_active was set, so it would block "
+                f"twice in a row. reply() must return None when stop_hook_active is set"
+                ] * (reply({"transcript_path": str(path), "stop_hook_active": True}) is not None)
     path.write_text("\n".join([user("go"), queued("do I merge PR 87?"), says("Built.")]), encoding="utf-8")
-    bad += ["question not quoted"] * ("merge PR 87" not in str(reply({"transcript_path": str(path)})))
-    bad += ["no transcript spoke"] * (reply({}) is not None)
+    bad += ['the block message does not quote the missed question "do I merge PR 87?". reply() must put each '
+            "missed question in its reason"] * ("merge PR 87" not in str(reply({"transcript_path": str(path)})))
+    bad += ["the hook replied to an event with no transcript_path. reply() must stay silent (return None) when "
+            "it cannot read the transcript"] * (reply({}) is not None)
     return kit.report("CLAIMS.ANSWERS", bad)
```

## Notes

- The diff only changes message text, plus one extra line in the block reason when more than 4 questions are missed. The conditions that decide pass or fail are the same. I haven't run `--selftest` after the change (I can't run commands here), so that is NOT CHECKED.
- The `q[:120]` cut still adds no "…" to show a question was shortened. I left it alone as a small point.
- When the transcript can't be read, the hook stays silent with no message (`:83-84`). That is the documented behaviour, so I didn't add one.
