"""inverse.py TESTFILE: does the test fail when its claim is false? Flips one `==` to `!=` per run, in a temp copy.

Up to 5 assert lines holding `==`; each run flips the first `==` of one line, runs the copy with this python (30 s cap),
and counts a flip the test notices (exit code changed from the unflipped run). A flip nobody notices is a weak assert.
Files with `def test_` and no __main__ get a footer that calls every test_ function. The real file is never written.
Builds the core only: scripts and plain-assert tests, not pytest fixtures. python inverse.py --selftest
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ASSERT = re.compile(r"^\s*assert\b.*==")


def passes(text: str, name: str, home: Path) -> bool:
    if "__main__" not in text and "def test_" in text:
        text += "\n\nfor _n, _f in list(globals().items()):\n    if _n.startswith('test_') and callable(_f):\n        _f()\n"
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp) / name
        copy.write_text(text, encoding="utf-8")
        env = {**os.environ, "PYTHONPATH": os.pathsep.join([str(home), os.environ.get("PYTHONPATH", "")])}
        try:
            return subprocess.run([sys.executable, "-B", str(copy)], cwd=str(home), env=env, capture_output=True,
                                  timeout=30).returncode == 0
        except subprocess.SubprocessError:
            return False


def inverse(path: Path) -> tuple[int, int, list[int]] | None:
    """(asserts flipped, flips noticed, line numbers not noticed), or None when the unflipped file does not pass."""
    text = path.read_text(encoding="utf-8")
    home = path.resolve().parent
    if not passes(text, path.name, home):
        return None
    lines = text.splitlines(keepends=True)
    hits = [i for i, line in enumerate(lines) if ASSERT.match(line)][:5]
    weak = []
    for i in hits:
        flipped = lines[:i] + [lines[i].replace("==", "!=", 1)] + lines[i + 1:]
        if passes("".join(flipped), path.name, home):
            weak.append(i + 1)
    return len(hits), len(hits) - len(weak), weak


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    try:
        got = inverse(Path(argv[0]))
    except OSError as err:
        print(f"cannot read: {err}")
        return 2
    if got is None:
        print("the test does not pass unflipped; nothing to judge")
        return 2
    total, noticed, weak = got
    print(f"{noticed} of {total} flipped asserts changed the result" + (f"; weak at line {', '.join(map(str, weak))}" if weak else ""))
    return 1 if weak else 0


def selftest() -> int:
    body = "x = 2\nassert x == 2\nassert 1 + 1 == 2 or True\nprint('ran')\nassert x == 2, 'm'\n"
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp, "t.py")
        f.write_text(body)
        before = f.read_bytes()
        got = inverse(f)
        bad += [f"result {got}"] * (got != (3, 2, [3]))
        bad += ["real file changed"] * (f.read_bytes() != before)
        g = Path(tmp, "u.py")
        g.write_text("def test_a():\n    assert 1 == 1\n")
        bad += [f"test_ footer {inverse(g)}"] * (inverse(g) != (1, 1, []))
        g.write_text("assert 1 == 2\n")
        bad += ["failing test judged"] * (inverse(g) is not None)
        bad += ["exit"] * (main([str(f)]) != 1)
    for item in bad:
        print("  " + item)
    print("PROOF INVERSE FAILED" if bad else "PROOF INVERSE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main(sys.argv[1:]))
