"""burst: several exact edits and then one command, in a single call. One turn does what took one turn an edit.

    python burst.py "<command to run after>" <<'END'
    path/to/file
    <<<<<<< SEARCH
    text that is there now, exactly
    =======
    text to put in its place
    >>>>>>> REPLACE
    END

The block repeats for each edit; a block with no path line before it edits the same file as the one before.
Nothing is written unless every block's text is found exactly once (exit 2, and it says which block and why).
Then the command runs in this folder and its last 60 lines are printed; the exit code is the command's.
Made for the live model `breath` (its `burst tool` arms); wired to nothing else."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

OPEN, MIDDLE, CLOSE = "<<<<<<< SEARCH", "=======", ">>>>>>> REPLACE"


def parse(text: str) -> list[tuple]:
    """[(path, old, new)] from the blocks in `text`; ValueError when a block is not whole."""
    edits, path, part, old, new, before = [], None, None, [], [], ""
    for number, line in enumerate(text.splitlines(), 1):
        mark = line.strip()
        if part is None:
            if mark == OPEN:
                path = before or path
                if not path:
                    raise ValueError(f"line {number}: a block with no file named before it")
                part, old, new, before = "old", [], [], ""
            elif mark:
                before = mark
        elif part == "old" and mark == MIDDLE:
            part = "new"
        elif part == "new" and mark == CLOSE:
            edits.append((path, "\n".join(old), "\n".join(new)))
            part = None
        else:
            (old if part == "old" else new).append(line)
    if part is not None:
        raise ValueError(f"the last block is not closed with {CLOSE}")
    return edits


def main(argv: list[str]) -> int:
    try:
        edits = parse(sys.stdin.read())
        texts = {}
        for number, (path, old, new) in enumerate(edits, 1):
            if path not in texts:
                texts[path] = Path(path).read_text(encoding="utf-8")
            found = texts[path].count(old) if old else 0
            if found != 1:
                raise ValueError(f"block {number} ({path}): its text is there {found} times, not once")
            texts[path] = texts[path].replace(old, new)
    except (ValueError, OSError) as wrong:
        print(f"burst: nothing written. {wrong}")
        return 2
    for path, text in texts.items():
        Path(path).write_text(text, encoding="utf-8")
    print(f"burst: {len(edits)} edits written to {len(texts)} files")
    if not argv:
        return 0
    try:
        done = subprocess.run(argv[0], shell=True, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    except subprocess.TimeoutExpired:
        print(f"$ {argv[0]}\nburst: the command ran over 300 s and was stopped")
        return 124
    print("\n".join([f"$ {argv[0]}"] + (done.stdout + done.stderr).splitlines()[-60:] + [f"exit {done.returncode}"]))
    return done.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
