I added hints to every bare `list`, `dict` and `tuple`, to the two `ask` parameters that had none, and to the empty lists that start out with nothing in them. Only annotations and two imports change, and the imports are needed to make sense of the new hints. Since the file has `from __future__ import annotations` (`loadout/applyGHM.py:41`), Python never evaluates the annotations when it runs, so behaviour stays the same. I have not run mypy or the selftest.

```diff
--- a/loadout/applyGHM.py
+++ b/loadout/applyGHM.py
@@ -49,6 +49,8 @@
 import subprocess
 import sys
 import textwrap
+from collections.abc import Callable
 from pathlib import Path
+from typing import Literal
 
 G = Path(__file__).resolve().parent        # loadout/
@@ -75,6 +77,6 @@
-def read_stack(name: str, inside: tuple = ()) -> list[tuple[str, list]]:
+def read_stack(name: str, inside: tuple[str, ...] = ()) -> list[tuple[str, list[str]]]:
     """The pieces of a stack in order, each with its arguments. An included stack's pieces come first."""
     path = STACKS / (name + ".txt")
     if not path.is_file() or name in inside:
         raise SystemExit(f"REFUSED: there is no stack named {name!r} in {STACKS}. The stacks: {', '.join(stacks_here())}.")
-    out = []
+    out: list[tuple[str, list[str]]] = []
@@ -87,5 +89,5 @@
 def meant_for(name: str) -> str:
     """What a stack is for: the comment at the top of its file."""
-    top = []
+    top: list[str] = []
     for line in (STACKS / (name + ".txt")).read_text(encoding="utf-8").splitlines():
         if not line.startswith("#"):
@@ -140,3 +142,3 @@
-def chosen(repo: Path) -> tuple[list, dict, list]:
+def chosen(repo: Path) -> tuple[list[str], dict[str, list[str]], list[str]]:
     """What a workspace recorded: its stacks, the pieces given arguments or added, the pieces left out."""
     record, stacks, extra, without = Path(repo) / RECORD, [], {}, []
@@ -157,3 +159,3 @@
-def remember(repo: Path, stacks: list, extra: dict, without: list) -> None:
+def remember(repo: Path, stacks: list[str], extra: dict[str, list[str]], without: list[str]) -> None:
     """Write the record: the note, the stacks, then the workspace's own choices. A comment written in it stays."""
     record = Path(repo) / RECORD
@@ -171,6 +173,6 @@
-def lineup(stacks: list, extra: dict, without: list) -> list[tuple[str, list, str]]:
+def lineup(stacks: list[str], extra: dict[str, list[str]], without: list[str]) -> list[tuple[str, list[str], str]]:
     """The pieces to install, in order: (piece, its arguments, where it comes from). A piece left out is
     skipped, `with` arguments follow the stack's own, and a piece only `with` names comes last."""
     rows = [(piece, arguments + extra.get(piece, []), "stack " + name) for name in stacks for piece, arguments in read_stack(name)]
     rows += [(piece, arguments, "added by --with") for piece, arguments in extra.items() if piece not in {row[0] for row in rows}]
-    out = []
+    out: list[tuple[str, list[str], str]] = []
@@ -183,4 +185,4 @@
-def plan(rows: list, where: str) -> list[str]:
+def plan(rows: list[tuple[str, list[str], str]], where: str) -> list[str]:
     """What would be installed, as lines: each piece in order with its arguments, what its own docstring says
     it is, and the piece it refuses to go without when nothing above it installs that."""
-    out = []
+    out: list[str] = []
@@ -217,3 +219,3 @@
-def choose(repo: Path, extra: dict, without: list, ask) -> tuple[str, list] | None:
+def choose(repo: Path, extra: dict[str, list[str]], without: list[str], ask: Callable[[str], str]) -> tuple[str, list[str]] | None:
     """The questions for a person at a terminal: which stack, which of its pieces to leave out, and a yes
     before anything is installed. Returns the stack and everything left out, or None when they stop."""
@@ -236,3 +238,3 @@
-def main(argv: list | None = None, ask=None) -> int:
+def main(argv: list[str] | None = None, ask: Callable[[str], str] | Literal[False] | None = None) -> int:
     """`ask` is how a person is asked (input, at a terminal). False: nobody is there to answer."""
     ap = argparse.ArgumentParser(description="Apply a stack to a workspace. With no folder: the guide.")
```

## Where the types come from
- **Piece arguments are `list[str]`:** they come from `shlex.split` (`loadout/applyGHM.py:81-83`, `:145-149`, `:256`).
- **Stacks and left-out pieces are `list[str]`:** they are stack names and piece paths (`:153`, `:151`, `:259`).
- **`lineup` rows are `(str, list[str], str)`:** the third field is a string like `"stack " + name` or `"added by --with"` (`:174-175`).
- **`chosen` and `lineup` called from `readyGHM.py`:** it calls `apply.lineup(*apply.chosen(repo))` with `repo: Path` (`loadout/readyGHM.py:118`) and `apply.lineup([stack], {}, list(left))` (`loadout/readyGHM.py:246`). Both fit the new hints.
- **What `main` is called with:** `argv` gets lists of strings (`loadout/applyGHM.py:313`, `:317`). `ask` gets `False` (`:321`), a lambda that returns strings from a list (`:325-326`), or nothing.

## Hints I was unsure of
- **`ask` in `main`, typed `Callable[[str], str] | Literal[False] | None`:** the docstring says `False` means nobody is there to answer (`:237`). In practice any falsy value is treated the same way (`:263`, `:265`), so a looser type like `Callable[[str], str] | bool | None` could be argued for. I typed what the docstring and the test use. Assigning `input` (`:263`) should fit, because `input`'s parameter type is wider than `str`.
- **`ask` in `choose`, typed `Callable[[str], str]`:** `main` only calls `choose` when `ask` is truthy (`:265`), so a type checker should rule out `False` and `None` there. I'm inferring that; I didn't run a checker.
- **`inside`, typed `tuple[str, ...]`:** it only ever grows by `(name,)` (`:83`).
- **`extra`, typed `dict[str, list[str]]`:** the keys come from `where()` / `piece_named()`, which are hinted `-> str` (`:120`, `:129`). I did not check what `settings_merge.find_piece` actually returns (it is used at `:124`). NOT CHECKED.

## Left without hints on purpose
- **`chosen`'s locals (`:142`):** `stacks, extra, without` are set in one tuple assignment, which can't carry hints without splitting the line. A strict checker may ask for them.
- **`selftest`'s `problems` (`:307`):** same situation.
- **The `wrap` lambda (`:199`):** a lambda can't take hints. It would have to become a `def`, which changes the code beyond adding hints.
