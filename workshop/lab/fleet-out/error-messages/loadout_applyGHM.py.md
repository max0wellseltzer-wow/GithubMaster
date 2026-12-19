I found five messages that report a failure, plus the selftest's lines. Two of them don't do the job: line 79 gives the wrong reason in one of its two cases, and line 147 says what's wrong but not what to do. Line 269 is fine but could give the exact command. The rest are clear.

## Verdict per message

| Where | Message | What went wrong? | What to do next? | Verdict |
|---|---|---|---|---|
| loadout/applyGHM.py:79 | `REFUSED: there is no stack named {name!r} in {STACKS}. The stacks: ...` | Only partly. The same `if` also fires when a stack includes itself (`name in inside`, :78). In that case "there is no stack named X" is wrong: the file exists. | It lists the stacks but never says "use one of these", or where a bad name came from. A name in a workspace's config/stack.txt reaches here through `remember` (:162) and `lineup` (:174). | **Rewrite** |
| loadout/applyGHM.py:135 | `REFUSED: {word!r} is not a piece. Did you mean ...? Every piece is listed in ...PIECES.md.` | Yes | Yes: a likely name, and where the full list is | OK |
| loadout/applyGHM.py:147 | `REFUSED: {record} line {at} cannot be read ({error}): {line}` | Yes: file, line, and the shlex error | No. It doesn't say to fix the quote or delete the line by hand, or that nothing was installed. `chosen` runs at :255, before any install. | **Rewrite** |
| loadout/applyGHM.py:222 | `{name!r} is not one of them. Which stack? ...` (prompt) | Yes | Yes: it asks again, and the guide with every stack was printed just before (:262) | OK |
| loadout/applyGHM.py:269 | `REFUSED: {repo} has no stack in config/stack.txt, so name one of the stacks above. Nothing was installed.` | Yes | Mostly. It says "name one", but a script or session gets no command form | Small rewrite (gives the exact command) |
| loadout/applyGHM.py:291 | `STOPPED at {piece}: {at} of N installed. Fix what it says and run this again; nothing is installed twice.` | Yes. "what it says" means the installer's own output just above it | Yes | OK |
| loadout/applyGHM.py:191 | `NEEDS {need} first, and nothing above installs it: it must already be in {where}` | Yes | It implies "install it first", though it doesn't mention `--with {need}`. A warning line, not a failure | OK |
| loadout/applyGHM.py:315–361 (printed at :363) | selftest problem lines | Yes, each names the failed check | These are test output, and the reader is a developer | OK |

**NOT CHECKED:** messages from `readyGHM` (`ready.shout`, `ready.install`, :279–281) and from `settings_merge` (`name_owner`, `start_hook`, `find_piece`). They live in other files.

## Crashes with no message at all
These aren't explicit `raise` or `sys.exit` calls, but they would show a Python traceback instead of a message:
- A stack file line that is just `stack` with no name hits `words[1]` at :83 and raises an IndexError.
- A piece that no longer exists is "kept as written" (:125). It then reaches `says(G / piece / "install.py")` at :190, and `read_text` at :99 raises a FileNotFoundError.

I haven't included fixes for these in the diff.

## Diff

```diff
--- a/loadout/applyGHM.py
+++ b/loadout/applyGHM.py
@@ -75,8 +75,13 @@
 def read_stack(name: str, inside: tuple = ()) -> list[tuple[str, list]]:
     """The pieces of a stack in order, each with its arguments. An included stack's pieces come first."""
     path = STACKS / (name + ".txt")
-    if not path.is_file() or name in inside:
-        raise SystemExit(f"REFUSED: there is no stack named {name!r} in {STACKS}. The stacks: {', '.join(stacks_here())}.")
+    if name in inside:
+        raise SystemExit(f"REFUSED: stack {name!r} includes itself ({' -> '.join(inside + (name,))}). "
+                         f"Remove the line `stack {name}` from {STACKS / (inside[-1] + '.txt')}, then run this again.")
+    if not path.is_file():
+        raise SystemExit(f"REFUSED: there is no stack named {name!r} in {STACKS}. The stacks: {', '.join(stacks_here())}. "
+                         "Name one of those instead. If a workspace's config/stack.txt names it, change that line "
+                         "to one of those, then run this again.")
     out = []
     for words in (shlex.split(line, comments=True) for line in path.read_text(encoding="utf-8").splitlines()):
         if words:
@@ -144,7 +149,9 @@
         try:
             words = shlex.split(line, comments=True)
         except ValueError as error:           # a quote opened and never closed, in a record edited by hand
-            raise SystemExit(f"REFUSED: {record} line {at} cannot be read ({error}): {line.strip()[:80]}")
+            raise SystemExit(f"REFUSED: {record} line {at} cannot be read ({error}): {line.strip()[:80]}\n"
+                             "Close the quote on that line or delete the line (the file may be edited by hand), "
+                             "then run this again. Nothing was installed.")
         if words[:1] == ["with"] and words[1:]:
             extra[where(words[1])] = words[2:]
         elif words[:1] == ["without"]:
@@ -266,7 +273,8 @@
         except EOFError:               # input is closed: Windows calls NUL a terminal, and nobody is at it
             picked = None
         if not picked:
-            raise SystemExit(f"REFUSED: {repo} has no stack in {RECORD}, so name one of the stacks above. Nothing was installed.")
+            raise SystemExit(f"REFUSED: {repo} has no stack in {RECORD}, so name one of the stacks above: "
+                             f'{ME} "{repo.as_posix()}" <stack>   (add --plan to see it first). Nothing was installed.')
         stacks, without, shown = [picked[0]], picked[1], True
     rows = lineup(stacks, extra, without)
     if not shown:
```

**Why the :79 rewrite doesn't say "Nothing was installed":** that refusal can come too late for it to be true. `remember(repo, recorded, ...)` at :287 runs `read_stack` on the recorded stacks (:162). That happens after `settings_merge.start_hook` has already written to the workspace at :285. So if a recorded stack has been removed and a different stack is named, the refusal fires after that write.

The :147 message can say it: `chosen` is only called at :255, before anything is written.
