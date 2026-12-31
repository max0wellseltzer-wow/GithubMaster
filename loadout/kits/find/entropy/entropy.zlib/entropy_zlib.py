"""Ranks tracked text files by zlib compression ratio and line length, flagging blobs a session should not read whole.

    python -S -B .claude/hooks/entropy_zlib.py [repo]
    python -S -B .claude/hooks/entropy_zlib.py [repo] --file graphify-out/graph.json   one file, tracked or not
    python entropy_zlib.py --selftest

A file is flagged when its compressed size is under 15% of its size (generated, repetitive data), its average line
is over 300 characters, or one line is over 5000 (minified code, embedded data). Prints the SHOWN largest flagged
files and how the rule is written that keeps a session from reading one: "Read(./<file>)" under "permissions" / "deny"
in .claude/settings.json. Claude Code then refuses a Read of it, and cat, head and grep of it too (seen 2026-12-24), so
it is for a file nobody needs a slice of. It only prints: the settings are the owner's to change.
"""

from __future__ import annotations

import argparse
import sys
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CODE = (".py", ".js", ".ts", ".jsx", ".tsx", ".mjs", ".cjs", ".go", ".rs", ".java", ".rb", ".c", ".cpp", ".h", ".cs", ".sh", ".php")
MIN = 2000                  # bytes: smaller files cost little however they compress
SHOWN = 20                  # the largest flagged files are printed, the rest counted


def flagged(top: Path, files: list | None = None) -> list:
    """Tracked files, or only the files named (tracked or not: graphify-out/graph.json is git-ignored)."""
    rows = []
    for f in files if files is not None else kit.git(top, "ls-files").splitlines():
        if files is None and f.startswith(".claude/moments/"):         # GithubMaster's own, no part of the project
            continue
        try:
            raw = (top / f).read_bytes()
        except OSError:
            continue
        if len(raw) < MIN or b"\0" in raw[:4096]:
            continue
        lines = raw.decode("utf-8", errors="replace").splitlines() or [""]
        ratio = len(zlib.compress(raw)) / len(raw)
        mean, longest = len(raw) / len(lines), max(map(len, lines))
        why = [w for w, hit in (("ratio %.2f" % ratio, ratio < 0.15 and not f.endswith(CODE)), ("avg line %d" % mean, mean > 300),
                                ("longest line %d" % longest, longest > 5000)) if hit]
        if why:
            rows.append((ratio, f, len(raw), ", ".join(why)))
    return sorted(rows)


def advice(rows: list) -> str:
    """What is printed: the largest flagged files, how many smaller ones there are, and the deny rule, written for the largest."""
    big = sorted(rows, key=lambda row: -row[2])
    out = [f"[entropy] {len(rows)} file(s) likely generated, minified or data; do not read whole:"]
    out += [f"  {f}  {size // 1024} KB  ({why})" for _, f, size, why in big[:SHOWN]]
    out += [f"  and {len(big) - SHOWN} smaller"] * (len(big) > SHOWN)
    if big:
        out += ["Read a slice (offset, limit) or grep. To shut one off for every session (Read, cat, head and grep), its line in "
                f'.claude/settings.json: "permissions": {{"deny": ["Read(./{big[0][1]})"]}}']
    return "\n".join(out)


def selftest() -> int:
    top = kit.sandbox()
    (top / "data.json").write_text('{"a": 1, "b": 2}, ' * 3000, encoding="utf-8")
    (top / "min.js").write_text("var a=" + ",".join(str(i * 7919 % 1013) for i in range(3000)) + ";", encoding="utf-8")
    (top / "code.py").write_text("".join(f"def f{i}(x):\n    return x * {i * 31 % 17} + {i}\n\n" for i in range(80)),
                                 encoding="utf-8")
    (top / "test_much.py").write_text("".join(f"def test_{i}():\n    assert run({{'user': 'a', 'repo': 'b', 'number': {i}}}) == expected\n\n" for i in range(200)), encoding="utf-8")
    kit.git(top, "add", ".")
    got = {f: why for _, f, _, why in flagged(top)}
    bad = ["repetitive data not flagged"] * ("data.json" not in got)
    bad += ["minified line not flagged"] * ("min.js" not in got)
    bad += ["a long test written by hand was called generated"] * ("test_much.py" in got)
    bad += ["normal code flagged"] * ("code.py" in got)
    # the limits, on text that does not compress (hex of a hash): lines of 300 characters pass, 301 do not (with the newline,
    # an average over 300); a longest line of 5000 passes among short ones, 5001 does not; under 2000 bytes or with a NUL, never
    import hashlib
    noise = lambda n, k=0: "".join(hashlib.sha256(f"{k}-{i}".encode()).hexdigest() for i in range(n // 64 + 1))[:n]  # noqa: E731
    (top / "avg300.txt").write_text("".join("x" + noise(298, k) + "\n" for k in range(20)), encoding="utf-8", newline="\n")
    (top / "avg301.txt").write_text("".join("x" + noise(299, k) + "\n" for k in range(20)), encoding="utf-8", newline="\n")
    for n in (5000, 5001):
        (top / f"long{n}.txt").write_text(noise(n) + "\n" + "".join(noise(100, k) + "\n" for k in range(60)), encoding="utf-8", newline="\n")
    (top / "rep2000.txt").write_text("a" * 1999 + "\n", encoding="utf-8", newline="\n")
    (top / "rep1999.txt").write_text("a" * 1998 + "\n", encoding="utf-8", newline="\n")
    (top / "bin.dat").write_bytes(b"\0" + b"a" * 6000)
    kit.git(top, "add", ".")
    got = {f: why for _, f, _, why in flagged(top)}
    bad += ["an average line of 300 was flagged"] * ("avg300.txt" in got)
    bad += ["an average line of 301 was not flagged"] * ("avg301.txt" not in got)
    bad += ["a longest line of 5000 was flagged"] * ("long5000.txt" in got)
    bad += ["a longest line of 5001 was not flagged"] * ("long5001.txt" not in got)
    bad += ["a file of 1999 bytes was looked at"] * ("rep1999.txt" in got)
    bad += ["a file of 2000 bytes was not looked at"] * ("rep2000.txt" not in got)
    bad += ["a file with a NUL byte was flagged"] * ("bin.dat" in got)
    (top / ".gitignore").write_text("out/\n", encoding="utf-8")
    (top / "out").mkdir()
    (top / "out" / "graph.json").write_text('{"id": "n", "kind": "def"}, ' * 4000, encoding="utf-8")
    bad += ["an ignored file was looked at without --file"] * ("out/graph.json" in {f for _, f, _, _ in flagged(top)})
    bad += ["an ignored file named by --file was not flagged"] * (
        "out/graph.json" not in {f for _, f, _, _ in flagged(top, ["out/graph.json"])})
    said = advice(flagged(top))
    bad += ["the advice is no Read deny rule for the largest file"] * ('"deny": ["Read(./data.json)"]' not in said or "claudeignore" in said)
    many = [(0.1, f"gen/f{k}.json", 5000 + k, "ratio 0.10") for k in range(50)]
    said = advice(many)
    bad += ["the largest files were not the ones shown"] * ("gen/f49.json" not in said or "gen/f30.json" not in said or "gen/f29.json" in said)
    bad += ["the files left out were not counted"] * ("50 file(s)" not in said or "30 smaller" not in said)
    bad += ["advice with nothing flagged"] * ("Read(" in advice([]))
    return kit.report("ENTROPY ZLIB", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    ask = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ask.add_argument("repo", nargs="?", default=".")
    ask.add_argument("--file", action="append", help="measure this file (relative to repo), tracked or not; repeatable")
    got = ask.parse_args()
    print(advice(flagged(Path(got.repo).resolve(), got.file)))
