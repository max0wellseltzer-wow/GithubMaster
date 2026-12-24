"""The repo's coined terms as one short file shown once at session start, under a byte budget.

    SessionStart hook (startup|clear):  python -S -B .claude/hooks/codebook.py --hook   shows .claude/codebook.md, silent if none
    python codebook.py build [<repo>] [--budget N]   gathers `term: x = y` lines from README.md and docs/*.md, writes the file
    python codebook.py check <packet file> [--codebook F]   exit 1 and the coined terms the codebook lacks, 2 on a bad file
    python codebook.py --selftest

File form: one `term = meaning` line each. Cut at a whole line when the budget (default 1500 bytes) is reached.
Builds the core only: the glossary and its byte cost. The kill test (real tokens under plain sutra once this
file is added) needs card 008's counter and is not run here.
Carries the packet check (refuse a coined term the codebook lacks) from lab.deltacheck (folded 2026-12-18).
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

BUDGET = 1500
FILE = Path(".claude") / "codebook.md"
SRC = re.compile(r"^\W*term:\s*(.{1,40}?)\s*=\s*(.{3,160}?)\W*$")
TERM = re.compile(r"`([A-Za-z][\w-]{1,39})`|\b([a-z]+(?:_[A-Za-z0-9]+)+|[A-Za-z]+[a-z][A-Z]\w*|[A-Z]{3,})\b")
LINE = re.compile(r"^\s*`?([^=`\s][^=`]{0,39}?)`?\s*=\s*(.{3,})$")


def read(path: Path) -> dict:
    """{term: meaning} from a codebook file; {} when it is missing."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return {}
    return {m[1].lower(): m[2].strip() for m in map(LINE.match, lines) if m}


def missing(text: str, terms: dict) -> list:
    """Coined terms in a packet (fenced code skipped) that `terms` lacks."""
    text = re.sub(r"```.*?```", " ", text, flags=re.S)
    return sorted({t for t in (m[1] or m[2] for m in TERM.finditer(text)) if t.lower() not in terms})


def build(top: Path, budget: int = BUDGET) -> str:
    found: dict = {}
    for src in [top / "README.md", *sorted((top / "docs").glob("*.md"))]:
        try:
            for line in src.read_text(encoding="utf-8").splitlines():
                if m := SRC.match(line):
                    found.setdefault(m[1].strip("`*").lower(), m[2])
        except OSError:
            pass
    out, used = [], 0
    for term, meaning in found.items():
        row = f"{term} = {meaning}\n"
        if used + len(row.encode()) > budget:
            break
        out.append(row)
        used += len(row.encode())
    return "".join(out)


def reply(ev: dict) -> dict | None:
    try:
        text = (kit.root(ev) / FILE).read_text(encoding="utf-8")
    except OSError:
        return None
    return kit.context("SessionStart", "[codebook] coined terms:\n" + text[:BUDGET * 2]) if text.strip() else None


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    bad = ["spoke with no file"] * (reply(ev) is not None)
    (top / "docs").mkdir()
    (top / "docs" / "a.md").write_text("term: deadclaim = a claim held by a gone session\nplain line\n"
                                       "term: lane = one track of work, kept apart\n", encoding="utf-8")
    text = build(top)
    bad += ["build missed a term"] * (len(terms_in(text)) != 2)
    bad += ["budget not held"] * (len(build(top, 50).encode()) > 50 or "lane" in build(top, 50))
    (top / FILE).parent.mkdir(exist_ok=True)
    (top / FILE).write_text(text, encoding="utf-8")
    bad += ["read wrong"] * (read(top / FILE).get("deadclaim") != "a claim held by a gone session")
    said = reply(ev)
    bad += ["hook did not show the file"] * (not said or "deadclaim" not in said["hookSpecificOutput"]["additionalContext"])
    (top / "p.txt").write_text("uses `ghostlane` and `deadclaim`, plain words, `a/b.py`\n```\nsome_var = 1\n```\n", encoding="utf-8")
    bad += ["check missed the unknown term"] * (missing((top / "p.txt").read_text(encoding="utf-8"), read(top / FILE)) != ["ghostlane"])
    import subprocess
    run = subprocess.run([sys.executable, "-S", "-B", __file__, "check", str(top / "p.txt"), "--codebook", str(top / FILE)],
                         capture_output=True, text=True)
    bad += [f"check exit/out wrong: {run.returncode} {run.stdout!r}"] * (run.returncode != 1 or "ghostlane" not in run.stdout)
    return kit.report("LAB CODEBOOK", bad)


def terms_in(text: str) -> list:
    return [m for m in map(LINE.match, text.splitlines()) if m]


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["--selftest"]:
        sys.exit(selftest())
    if a[:1] == ["check"]:
        cb = Path(a[a.index("--codebook") + 1]) if "--codebook" in a else FILE
        try:
            gone = missing(Path(a[1]).read_text(encoding="utf-8"), read(cb))
        except (OSError, IndexError):
            print("REFUSED: give a readable packet file")
            sys.exit(2)
        print("\n".join(f"not in codebook: {t}" for t in gone) or "codebook check: clean")
        sys.exit(1 if gone else 0)
    if a[:1] == ["build"]:
        top = Path(next((x for x in a[1:] if not x.startswith("-") and not x.isdigit()), ".")).resolve()
        cap = int(a[a.index("--budget") + 1]) if "--budget" in a else BUDGET
        (top / FILE).parent.mkdir(exist_ok=True)
        (top / FILE).write_text(body := build(top, cap), encoding="utf-8")
        print(f"codebook: {len(terms_in(body))} terms, {len(body.encode())} of {cap} bytes -> {FILE}")
    else:
        kit.run(reply)
