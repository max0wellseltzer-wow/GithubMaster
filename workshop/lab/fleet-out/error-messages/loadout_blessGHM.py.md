**No line in `loadout/blessGHM.py` uses `raise`.** It calls `sys.exit` twice (lines 172 and 181) and prints error text in two places: `selftest()` at lines 153–165, and the report at 175–180.

## Verdict per message

| Where | Message | Says what went wrong? | Says what to do? |
|---|---|---|---|
| loadout/blessGHM.py:153–154 | `"{n} held before apply"` | Barely. It doesn't say that this means the held check is broken. | No |
| loadout/blessGHM.py:157–158 | `"{n} not held after apply"` | Barely. It doesn't say that the apply step and the held check disagree. | No |
| loadout/blessGHM.py:160 | `"a deny rule already there was lost"` | Partly. It doesn't name the rule (`Artifact`). | No |
| loadout/blessGHM.py:161 | `"an env value the repo owns was lost"` | Partly. It doesn't name the key (`GHM_OWNER`). | No |
| loadout/blessGHM.py:162 | `"a second apply changed something"` | No. "Something" is never named, and the result of `apply(r)` is thrown away. | No |
| loadout/blessGHM.py:165 | `"BLESS FAILED"` | No | No |
| loadout/blessGHM.py:172 | `sys.exit(selftest())` | Exit code only. The text comes from the lines above. | Same as above |
| loadout/blessGHM.py:175 | `"applied: nothing was missing"` | **Can be wrong.** `apply` skips blessings with no apply step (`if not held and act`, line 134). So `caps.kept`, `gate.envsafe` and `meter.right` can be MISSING while this line says nothing was missing. | — |
| loadout/blessGHM.py:178 | `MISSING … {what}` row | Yes (`what` plus the receipt) | No. It doesn't say whether `--apply` fixes it or it needs a manual fix. |
| loadout/blessGHM.py:180–181 | `"N of M blessings held"` then exit 1 | Only a count | No. It doesn't point to `--apply`, or to the blessings that `--apply` can't fix. |

## Rewrite

```diff
--- a/loadout/blessGHM.py
+++ b/loadout/blessGHM.py
@@ -150,20 +150,27 @@
         (r / "loadout/kits/x/h.py").write_text("new\n")
         (r / ".claude/hooks/h.py").write_text("old\n")
         before = {n: h for n, k, h, *_ in report(r)}
-        bad += [f"{n} held before apply" for n in
+        bad += [f"{n}: reads HELD on a scratch repo that lacks it; its held check in BLESSINGS is wrong" for n in
                 ("deny.unused", "deny.skill", "effort.low", "rule.lean", "thinking.kept", "ctx.off", "hooks.copies") if before[n]]
         apply(r)
         after = {n: h for n, k, h, *_ in report(r)}
-        bad += [f"{n} not held after apply" for n in
+        bad += [f"{n}: still MISSING after apply; its apply step does not produce what its held check tests" for n in
                 ("deny.unused", "deny.skill", "effort.low", "rule.lean", "thinking.kept", "ctx.off", "hooks.copies") if not after[n]]
         s = shared(r)
-        bad += ["a deny rule already there was lost"] * ("Artifact" not in s["permissions"]["deny"])
-        bad += ["an env value the repo owns was lost"] * (s["env"].get("GHM_OWNER") != "Max")
-        bad += ["a second apply changed something"] * (apply(r) != [])
+        bad += ["apply removed the repo's own deny rule 'Artifact'; settings_merge.merge must keep existing deny entries"] * (
+            "Artifact" not in s["permissions"]["deny"])
+        bad += ["apply removed the repo's own env GHM_OWNER=Max; settings_merge.env and drop_env must leave other keys alone"] * (
+            s["env"].get("GHM_OWNER") != "Max")
+        again = apply(r)
+        bad += [f"a second apply changed {', '.join(again)}; those apply steps must do nothing once held"] * (again != [])
     for b in bad:
         print("  " + b)
-    print("BLESS FAILED" if bad else f"BLESS OK ({len(BLESSINGS)} blessings; apply holds them, keeps the repo's own, idempotent)")
+    print(f"BLESS FAILED ({len(bad)} problem(s) above, found on a scratch repo); fix them in loadout/blessGHM.py "
+          "before running --apply on a real repo" if bad else
+          f"BLESS OK ({len(BLESSINGS)} blessings; apply holds them, keeps the repo's own, idempotent)")
     return 1 if bad else 0
 
 
@@ -172,10 +179,20 @@
         sys.exit(selftest())
     repo = Path(next((x for x in a if not x.startswith("--")), G.parent)).resolve()
     if "--apply" in a:
-        print("applied: " + (", ".join(apply(repo)) or "nothing was missing"))
+        print("applied: " + (", ".join(apply(repo)) or "nothing (no MISSING blessing has an apply step)"))
     rows = report(repo)
     for name, kind, held, what, receipt, act in rows:
         print(f"{'HELD   ' if held else 'MISSING'} {kind:8} {name:14} {what}\n{'':25}receipt: {receipt}")
     missing = [r for r in rows if not r[2]]
     print(f"{len(rows) - len(missing)} of {len(rows)} blessings held")
+    auto = [r[0] for r in missing if r[5]]
+    hand = [r[0] for r in missing if not r[5]]
+    if auto and "--apply" in a:
+        print(f"still MISSING after --apply: {', '.join(auto)}; their apply step did not take. "
+              f"Check that {repo / '.claude'} is writable and that its settings.json is valid JSON")
+    elif auto:
+        print(f"to fix {', '.join(auto)}: python loadout/blessGHM.py {repo} --apply")
+    if hand:
+        print(f"--apply cannot fix {', '.join(hand)}; fix each by hand, using its row and receipt above")
     sys.exit(1 if missing else 0)
```

## Failures with no message at all

The question was only about explicit messages, but I found three ways the script can fail or go wrong without saying anything useful. I haven't changed them in the diff.

- **A non-number cap value crashes the script.** If `BASH_MAX_OUTPUT_LENGTH` or `CLAUDE_CODE_FILE_READ_MAX_OUTPUT_TOKENS` holds something that isn't a number, `int(...)` raises a bare `ValueError` traceback (loadout/blessGHM.py:111). Nothing names the setting.
- **Broken settings JSON is hidden.** `shared()` turns a broken `.claude/settings.json` into `{}` without saying so (loadout/blessGHM.py:38–41). Every blessing then reads MISSING, and the user isn't told the file failed to parse. I haven't checked what `settings_merge.merge`, `settings_merge.env` or `settings_merge.save` then write over that file. If they rebuild it from `{}`, the user's existing settings could be lost.
- **A wrong repo path is never caught.** A mistyped `[repo]` argument is never checked to exist (loadout/blessGHM.py:173). All blessings show MISSING with no "no such directory". I haven't checked what `--apply` does with that path.

The "check that it is writable / valid JSON" hint in my rewrite is a guess at the likely causes. I don't know that those are the only reasons an apply step can fail to take.
