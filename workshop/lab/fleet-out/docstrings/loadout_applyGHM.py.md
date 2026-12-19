# Docstring audit: `loadout/applyGHM.py`

The file has 16 functions and no classes or methods (`loadout/applyGHM.py:67-365`). Eight need a docstring: two have none, and six have one that is wrong or leaves things out. I did not run anything, so every finding comes from reading the code.

## Missing docstrings

| Function | Line | What the code does |
|---|---|---|
| `stacks_here` | `loadout/applyGHM.py:67-68` | Returns the sorted stem of every `stacks/*.txt` file. |
| `how_many` | `loadout/applyGHM.py:71-72` | Returns `"<n> piece"` or `"<n> pieces"`. |

## Docstrings that no longer match the code

| Function | Docstring | What the code does |
|---|---|---|
| `read_stack` | `:76` says "An included stack's pieces come first" | An included stack's pieces go where its `stack` line is (`:81-83`), so they come first only if that line is at the top. A stack that includes itself gets the same "there is no stack named" refusal as a missing file (`:78-79`). |
| `piece_named` | `:130` says "its path, or its last part" | Only the last part of what was typed is compared (`:132`), so any folder prefix is ignored. Backslashes are turned into `/`. It refuses on zero matches or several, and suggests close names (`:133-136`). |
| `guide` | `:197-198` says "Every start and every stack ... then what to type" | The output starts with the owner's name and how to set or change it (`:201-203`). |
| `main` | `:237` only describes `ask`, and says `ask` is `input` "at a terminal" | It never says what `main` does or returns. `input` is used only when `ask is None` and stdin is a terminal (`:263`). Without a terminal, `None` also means nobody can answer. |
| `selftest` | `:300-302` | It also checks things the docstring leaves out: `--owner` and the guide (`:313-315`), `GHM_OWNER` in the workspace settings (`:332-333`), re-asking a misspelt stack (`:325`), keeping arguments when a piece is brought back (`:340-343`), and refusing an unreadable record line by its number (`:349-355`). It prints `APPLY OK` or `APPLY FAILED` and returns 0 or 1 (`:364-365`). |

## Docstrings that match the code

`meant_for`, `says`, `needed`, `installable`, `where`, `chosen`, `remember`, `lineup`, `plan` and `choose`.

Two side notes:
- **`chosen` edge case:** a record line that is just `with` is added as a stack named `"with"` (`:148-153`).
- **Module docstring:** line 11 makes the same "pieces first" claim as `read_stack`, and the usage block does not list `--selftest` (`:370`). You asked about functions, so the diff below leaves the module docstring alone.

## Diff

```diff
--- a/loadout/applyGHM.py
+++ b/loadout/applyGHM.py
@@ -67,6 +67,8 @@
 def stacks_here() -> list[str]:
+    """The names of the stacks there are: every stacks/<name>.txt, sorted."""
     return sorted(path.stem for path in STACKS.glob("*.txt"))
 
 
 def how_many(count: int) -> str:
+    """`count` as words: "1 piece", "3 pieces"."""
     return f"{count} piece{'' if count == 1 else 's'}"
@@ -75,3 +77,5 @@
 def read_stack(name: str, inside: tuple = ()) -> list[tuple[str, list]]:
-    """The pieces of a stack in order, each with its arguments. An included stack's pieces come first."""
+    """The pieces of a stack in file order, each (its path as it is now, its arguments). A `stack <other>` line
+    puts that stack's pieces where the line stands, so they come first only when it is at the top. Refuses a
+    stack with no file, and one that includes itself, which is reported as a stack that does not exist."""
     path = STACKS / (name + ".txt")
@@ -129,3 +133,4 @@
 def piece_named(word: str) -> str:
-    """The piece someone typed: its path, or its last part when only one piece ends in it."""
+    """The piece someone typed, as its path under loadout/. Only the last part of what was typed is compared, so
+    a path with backslashes or an old folder still works; exactly one piece must end in it, or it refuses with close names."""
     have = installable()
@@ -196,4 +201,4 @@
 def guide() -> list[str]:
-    """Every start and every stack with what each says it is for, then what to type: enough to choose one
-    without opening a file."""
+    """What this PC's owner is called and how to change it, every start and every stack with what each says it
+    is for, then what to type: enough to choose one without opening a file."""
     wrap = lambda text: textwrap.fill(text, 116, initial_indent=" " * 6, subsequent_indent=" " * 6)   # noqa: E731
@@ -236,3 +241,5 @@
 def main(argv: list | None = None, ask=None) -> int:
-    """`ask` is how a person is asked (input, at a terminal). False: nobody is there to answer."""
+    """Run the command line in the module docstring: the guide, --owner, a plan, or applying stacks. Returns 0;
+    a refusal or a failed piece raises SystemExit. `ask` is how a person is asked for a stack when none is named or
+    recorded: None means input() when stdin is a terminal and nobody otherwise; False means nobody is there to answer."""
     ap = argparse.ArgumentParser(description="Apply a stack to a workspace. With no folder: the guide.")
@@ -299,5 +306,8 @@
 def selftest() -> int:
-    """A plan writes nothing. A person's answers install what they chose and no more. The choices are recorded
-    and the update repeats them. A later --with brings back a piece left out. A misspelt piece is refused
-    with the name it is near. With nobody to answer and no stack named, nothing is applied."""
+    """Applies stacks to a throwaway workspace; prints APPLY OK or APPLY FAILED and returns 0 or 1. --owner sets the
+    name the guide shows and the workspace's settings carry. A plan writes nothing. A person's answers install what
+    they chose and no more, and a misspelt stack is asked again. The choices are recorded and the update repeats them.
+    A later --with brings back a piece left out, with its arguments. A record line that cannot be read is refused by
+    its number. A misspelt piece is refused with the name it is near. With nobody to answer and no stack named, nothing is applied."""
     import contextlib
```
