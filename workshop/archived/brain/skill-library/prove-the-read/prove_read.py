"""prove_read - plan and check a "read in full and sha-logged" proof, in the format of plans/required_context_check.py.

A log row is `lines a-b | <first 12 hex of sha256 of those lines> | <gist, at least three words>`. The sha is taken
over the lines as Python reads them in text mode (universal newlines, so CRLF and LF files give the same sha) - the
same formula as the in-repo checker, so a log made with this tool passes `required_context_check.py set <session>`.

    python prove_read.py plan  <file> [--max-bytes 48000]   # every chunk's `lines a-b | sha12 | ` prefix, whole file,
                                                            # each chunk <= max bytes; read each span, then add a gist
    python prove_read.py check <file> <log>                 # REQUIRED_CONTEXT_COMPLETE, or GAP / SHA_MISMATCH /
                                                            # GIST_MISSING lines (exit 1)
    python prove_read.py logname <session> <file> [--dir plans]
                                                            # where the log goes: <dir>/REQUIRED_CONTEXT_READ_<session>_<stem>.md
    python prove_read.py --selftest

This tool never writes the log: the gist must come from actually reading the span, and the log is written with the
editor's Write tool (a printf/echo redirect of many rows trips the auto-mode classifier - 2026-10-15). Stdlib only.
"""
from __future__ import annotations

import hashlib
import re
import shutil
import sys
import tempfile
from pathlib import Path

_ROW = re.compile(r"^lines (\d+)-(\d+) \| ([0-9a-f]{12}) \|(.*)$")


def _lines(path: Path) -> list:
    return Path(path).read_text(encoding="utf-8").splitlines(keepends=True)


def sha12(lines: list) -> str:
    return hashlib.sha256("".join(lines).encode("utf-8")).hexdigest()[:12]


def plan(path: Path, max_bytes: int = 48_000) -> list:
    """[(a, b, sha12)] covering every line; a single line longer than max_bytes is its own chunk."""
    lines, out, a, size = _lines(path), [], 1, 0
    for i, line in enumerate(lines, 1):
        n = len(line.encode("utf-8"))
        if size and size + n > max_bytes:
            out.append((a, i - 1, sha12(lines[a - 1:i - 1])))
            a, size = i, 0
        size += n
    if a <= len(lines):
        out.append((a, len(lines), sha12(lines[a - 1:])))
    return out


def check(path: Path, log: Path) -> list:
    """Problem lines ([] = complete)."""
    if not Path(log).is_file():
        return [f"LOG_MISSING {Path(log).as_posix()}"]
    lines, seen, bad = _lines(path), [], []
    for row in Path(log).read_text(encoding="utf-8").splitlines():
        m = _ROW.match(row)
        if not m:
            continue
        a, b, sha, gist = int(m[1]), int(m[2]), m[3], m[4].strip()
        if sha12(lines[a - 1:b]) != sha:
            bad.append(f"SHA_MISMATCH {Path(path).name} {a}-{b} log={sha} file={sha12(lines[a - 1:b])}")
        if len(gist.split()) < 3:
            bad.append(f"GIST_MISSING {Path(path).name} {a}-{b}: say in at least three words what the chunk holds")
        seen.append((a, b))
    nxt = 1
    for a, b in sorted(seen):
        if a > nxt:
            bad.append(f"REQUIRED_CONTEXT_GAP {Path(path).name} {nxt}-{a - 1}")
        nxt = max(nxt, b + 1)
    if nxt <= len(lines):
        bad.append(f"REQUIRED_CONTEXT_GAP {Path(path).name} {nxt}-{len(lines)}")
    return bad


def main(argv: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    opts = {argv[i]: argv[i + 1] for i in range(len(argv) - 1) if argv[i].startswith("--")}
    if len(argv) >= 2 and argv[0] == "plan":
        rows = plan(Path(argv[1]), int(opts.get("--max-bytes", 48_000)))
        for a, b, s in rows:
            print(f"lines {a}-{b} | {s} | ")
        print(f"# {len(rows)} chunk(s): Read each span (offset=a, limit=b-a+1), then finish its row with a gist")
        return 0
    if len(argv) >= 3 and argv[0] == "check":
        bad = check(Path(argv[1]), Path(argv[2]))
        for b in bad:
            print(b)
        print("REQUIRED_CONTEXT_COMPLETE" if not bad else f"problems={len(bad)}")
        return 1 if bad else 0
    if len(argv) >= 3 and argv[0] == "logname":
        print((Path(opts.get("--dir", "plans")) / f"REQUIRED_CONTEXT_READ_{argv[1]}_{Path(argv[2]).stem}.md").as_posix())
        return 0
    print(__doc__)
    return 2


def _selftest() -> bool:
    ok = {}
    t = Path(tempfile.mkdtemp(prefix="proveread_"))
    f = t / "RULES_CARD.md"
    f.write_bytes(("".join(f"rule line {i} about the pen and the plan\r\n" for i in range(1, 201))).encode("utf-8"))
    rows = plan(f, 2000)
    ok["plan covers every line with no gap or overlap"] = (
        rows[0][0] == 1 and rows[-1][1] == 200 and all(rows[i][1] + 1 == rows[i + 1][0] for i in range(len(rows) - 1)))
    lines = _lines(f)
    ok["every planned chunk is within max bytes"] = all(
        len("".join(lines[a - 1:b]).encode("utf-8")) <= 2000 for a, b, _ in rows)
    lf = t / "lf.md"
    lf.write_text("".join(lines), encoding="utf-8", newline="\n")
    ok["CRLF and LF copies give the same sha (text-mode, like the in-repo checker)"] = plan(lf, 2000) == rows
    log = t / "REQUIRED_CONTEXT_READ_s1_RULES_CARD.md"
    good = "\n".join(f"lines {a}-{b} | {s} | rules about the pen and plan" for a, b, s in rows) + "\n"
    log.write_text("re-read notes are ignored\n" + good, encoding="utf-8")
    ok["a complete log with gists is COMPLETE"] = check(f, log) == []
    log.write_text("\n".join(good.splitlines()[1:]) + "\n", encoding="utf-8")
    ok["a skipped first chunk is a GAP"] = any(b.startswith("REQUIRED_CONTEXT_GAP RULES_CARD.md 1-") for b in check(f, log))
    a, b, s = rows[0]
    log.write_text(good.replace(f"lines {a}-{b} | {s} | rules about the pen and plan",
                                f"lines {a}-{b} | {'0' * 12} | ok"), encoding="utf-8")
    probs = check(f, log)
    ok["a wrong sha and a one-word gist are both caught"] = (
        any(p.startswith("SHA_MISMATCH") for p in probs) and any(p.startswith("GIST_MISSING") for p in probs))
    ok["a missing log is LOG_MISSING"] = check(f, t / "nope.md")[0].startswith("LOG_MISSING")
    shutil.rmtree(t, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
