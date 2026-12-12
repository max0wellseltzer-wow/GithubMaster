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
Blocks are applied in order, each to the text as the blocks before it left it, and a block's text must be found
exactly once there (places that overlap are counted apart). Nothing is written unless every block fits and every
file can be written: a refusal exits 3 and says which block and why, and so does input with no block in it. A
file keeps the line endings it had. A file named two ways (a.txt, ./a.txt) is one file.
Then the command runs in this folder and its last 60 lines are printed; the exit code is the command's (124 when
it ran over 300 s and was stopped). Only the first argument is the command.
Made for the live model `breath` (its `burst tool` arms); wired to nothing else.

Until 2026-12-11 (found by a skeptic, each case reproduced): a file named two ways lost the first edit and
reported success; a write that failed part way left the earlier files changed; overlapping places counted as
one; an indented ======= inside the text was taken as the separator; input with no block ran the command; CRLF
files came back LF; and a refusal exited 2, which a command can also do. The `burst tool` readings in
readings.json were made with that earlier tool; none of its sessions met one of these cases."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

OPEN, MIDDLE, CLOSE = "<<<<<<< SEARCH", "=======", ">>>>>>> REPLACE"


REFUSED = 3


def parse(text: str) -> list[tuple]:
    """[(path, old, new)] from the blocks in `text`; ValueError when a block is not whole or there is none.
    The separator and the closing mark count only at the indent the block's opening mark had."""
    edits, path, part, old, new, before, indent = [], None, None, [], [], "", ""
    for number, line in enumerate(text.split("\n"), 1):
        line = line.rstrip("\r")
        if part is None:
            if line.strip() == OPEN:
                path, indent = before or path, line[:len(line) - len(line.lstrip())]
                if not path:
                    raise ValueError(f"line {number}: a block with no file named before it")
                part, old, new, before = "old", [], [], ""
            elif line.strip():
                before = line.strip()
        elif part == "old" and line.rstrip() == indent + MIDDLE:
            part = "new"
        elif part == "new" and line.rstrip() == indent + CLOSE:
            edits.append((path, "\n".join(old), "\n".join(new)))
            part = None
        else:
            (old if part == "old" else new).append(line)
    if part is not None:
        raise ValueError(f"the last block is not closed with {CLOSE}")
    if not edits:
        raise ValueError(f"no block found: a block opens with a line that is {OPEN}")
    return edits


def places(text: str, part: str) -> int:
    """How many places `part` starts at in `text`, overlapping ones counted apart."""
    return sum(text.startswith(part, at) for at in range(len(text) - len(part) + 1)) if part else 0


def main(argv: list[str]) -> int:
    texts, endings, was, written = {}, {}, {}, []
    try:
        edits = parse(sys.stdin.read())
        for number, (name, old, new) in enumerate(edits, 1):
            path = Path(name).resolve()
            if path not in texts:
                with path.open(encoding="utf-8", newline="") as file:
                    was[path] = file.read()
                endings[path] = "\r\n" if "\r\n" in was[path] else "\n"
                texts[path] = was[path].replace("\r\n", "\n")
            found = places(texts[path], old)
            if found != 1:
                raise ValueError(f"block {number} ({name}): its text is there {found} times, not once")
            texts[path] = texts[path].replace(old, new)
        for path, text in texts.items():
            written.append(path)
            with path.open("w", encoding="utf-8", newline="") as file:
                file.write(text.replace("\n", endings[path]))
    except (ValueError, OSError) as wrong:
        for path in written:            # a write failed part way: put back what was there
            try:
                with path.open("w", encoding="utf-8", newline="") as file:
                    file.write(was[path])
            except OSError:
                pass
        print(f"burst: nothing written. {wrong}")
        return REFUSED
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
