"""The doubting organ: brain_3 checks the parent brain's own claims against the repo, with no human asked.

Mechanical checks only:
  PATH    a backticked path named in a note does not exist (tried against brain/, the repo root, the note's folder;
          a bare file name, or a path inside a submodule absent from this checkout, is UNCHECKED;
          C:\\Autotrade\\ and C:/Autotrade/ map to the repo root; paths on the PC (~, %USERPROFILE%, $env:) are UNCHECKED)
  EMPTY   a path the note names exists but is 0 bytes (a backup that backs up nothing)
  COUNT   "N in ideas/", "N seeds", "N tracked files" against the count now
  FUTURE  a YYYY-MM-DD date after today
  STALE   a "Next:" line in a note whose last change is older than STALE_DAYS
Every claim gets one line: WRONG, RIGHT or UNCHECKED, with file:line.

Usage: doubt.py [FILE ...] [--write] [--selftest]   (default subjects: the parent's CONTEXT.md, CLAUDE.md, _me/*.md,
       top-level ideas/*.md, and this brain's own charter.md)
"""
from __future__ import annotations

import datetime as dt
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARENT = ROOT / "brain"
STALE_DAYS = 14
PATHISH = re.compile(r"`([^`\n]{3,160})`")
DATE = re.compile(r"\b(20\d\d)-(\d\d)-(\d\d)\b")
COUNT = re.compile(r"\b(\d{1,5}) (?:seeds?|in ideas/|tracked files)\b")
PC = ("~", "%", "$env", "C:\\Users", "C:/Users", "$HOME")


def _submodules() -> set[str]:
    f = ROOT / ".gitmodules"
    return set(re.findall(r"^\s*path = (\S+)", f.read_text(encoding="utf8"), re.M)) if f.exists() else set()


ABSENT = {m for m in _submodules() if not any((ROOT / m).iterdir())} if (ROOT / ".gitmodules").exists() else set()


def _candidates(tok: str, note: Path) -> list[Path] | None:
    t = tok.strip().strip("'\"").split(" ")[0]
    t = re.sub(r":\d+(-\d+)?$", "", t)  # a file:line receipt names the file
    if t.startswith(PC):
        return None
    low = t.lower()
    for pre in ("c:\\autotrade\\", "c:/autotrade/"):
        if low.startswith(pre):
            t = t[len(pre):]
            break
    else:
        if ":" in t[:3]:
            return None
    t = t.replace("\\", "/").rstrip("/")
    if not t or any(ch in t for ch in "*<>{}[]|$=") or t.startswith(("-", "http", "python", "git ", "D1", "D2", "GT", "LP-")):
        return []
    if "/" not in t and not re.search(r"\.(md|py|ps1|json|tsv|txt|toml|jsonl|csv)$", t):
        return []
    return [PARENT / t, ROOT / t, note.parent / t]


def _last_change_days(note: Path) -> float:
    try:
        r = subprocess.run(["git", "log", "-1", "--format=%ct", "--", str(note)], cwd=ROOT, capture_output=True, text=True)
        ts = int(r.stdout.strip() or 0)
    except (OSError, ValueError):
        ts = 0
    return (time.time() - (ts or note.stat().st_mtime)) / 86400


def doubt(note: Path, today: dt.date | None = None) -> list[tuple[str, str, str]]:
    """Return (verdict, kind, 'file:line claim') for each checkable claim in one note."""
    today = today or dt.date.today()
    out, rel = [], note.relative_to(ROOT).as_posix() if note.is_relative_to(ROOT) else note.as_posix()
    lines = note.read_text(encoding="utf8", errors="replace").splitlines()
    stale = _last_change_days(note) > STALE_DAYS
    n_ideas = len([p for p in (PARENT / "ideas").glob("*.md") if p.name != "INDEX.md"]) if (PARENT / "ideas").exists() else -1
    seen = set()
    for i, line in enumerate(lines, 1):
        where = f"{rel}:{i}"
        for tok in PATHISH.findall(line):
            c = _candidates(tok, note)
            if c is None:
                out.append(("UNCHECKED", "PATH", f"{where} `{tok}` lives on the PC"))
                continue
            if not c or tok in seen:
                continue
            seen.add(tok)
            hit = next((p for p in c if p.exists()), None)
            t = re.sub(r":\d+(-\d+)?$", "", tok.replace("\\", "/").split(" ")[0])
            if hit is None and "/" not in t.strip("./"):
                out.append(("UNCHECKED", "PATH", f"{where} `{tok}` is a bare file name; no folder to look in"))
            elif hit is None and t.split("/")[0] in ABSENT:
                out.append(("UNCHECKED", "PATH", f"{where} `{tok}` is inside the submodule {t.split('/')[0]}, not in this checkout"))
            elif hit is None:
                out.append(("WRONG", "PATH", f"{where} `{tok}` does not exist"))
            elif hit.is_file() and hit.stat().st_size == 0:
                out.append(("WRONG", "EMPTY", f"{where} `{tok}` exists but is 0 bytes"))
            else:
                out.append(("RIGHT", "PATH", f"{where} `{tok}`"))
        for y, m, d in DATE.findall(line):
            try:
                when = dt.date(int(y), int(m), int(d))
            except ValueError:
                out.append(("WRONG", "FUTURE", f"{where} {y}-{m}-{d} is not a date"))
                continue
            if when > today:
                out.append(("WRONG", "FUTURE", f"{where} {when} is after today"))
        for n in COUNT.findall(line):
            if n_ideas >= 0 and ("ideas/" in line or "seed" in line):
                v = "RIGHT" if int(n) == n_ideas else "WRONG"
                out.append((v, "COUNT", f"{where} says {n}, ideas/ holds {n_ideas} now"))
        if stale and re.match(r"\s*-?\s*\**Next\**:", line):
            out.append(("WRONG", "STALE", f"{where} a Next: line untouched for {int(_last_change_days(note))} days"))
    return out


def default_subjects() -> list[Path]:
    subs = [PARENT / "CONTEXT.md", PARENT / "CLAUDE.md", *sorted((PARENT / "_me").glob("*.md")),
            *sorted((PARENT / "ideas").glob("*.md")), HERE / "charter.md"]
    return [s for s in subs if s.exists()]


def run(subjects: list[Path], write: bool) -> dict:
    rows = [r for s in subjects for r in doubt(s)]
    tally = {v: sum(1 for r in rows if r[0] == v) for v in ("WRONG", "RIGHT", "UNCHECKED")}
    text = [f"# Doubts {dt.date.today()}: {tally['WRONG']} WRONG, {tally['RIGHT']} RIGHT, {tally['UNCHECKED']} UNCHECKED over {len(subjects)} notes", ""]
    text += [f"- {v} {k} {msg}" for v, k, msg in rows if v == "WRONG"]
    text += ["", "<details><summary>RIGHT and UNCHECKED</summary>", ""] + [f"- {v} {k} {msg}" for v, k, msg in rows if v != "WRONG"] + ["", "</details>"]
    if write:
        (HERE / "doubts").mkdir(exist_ok=True)
        (HERE / "doubts" / f"{dt.date.today()}.md").write_text("\n".join(text) + "\n", encoding="utf8")
    print("\n".join(text[:2 + min(40, tally["WRONG"])]))
    if tally["WRONG"] > 40:
        print(f"... {tally['WRONG'] - 40} more WRONG in the doubts file")
    return tally


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as d:
        n = Path(d) / "note.md"
        empty = Path(d) / "empty.md"; empty.write_text("", encoding="utf8")
        n.write_text("see `nowhere/missing.md` and `empty.md` and `brain/CLAUDE.md`\nborn 2099-01-01\nread `~/.claude/x.md`\n", encoding="utf8")
        rows = doubt(n, dt.date(2026, 11, 5))
        kinds = {(v, k) for v, k, _ in rows}
        ok["a missing path is WRONG PATH"] = ("WRONG", "PATH") in kinds and any("missing.md" in m for v, k, m in rows if v == "WRONG")
        ok["an empty file is WRONG EMPTY"] = ("WRONG", "EMPTY") in kinds
        ok["a real path is RIGHT"] = any(v == "RIGHT" and "brain/CLAUDE.md" in m for v, k, m in rows)
        ok["a future date is WRONG FUTURE"] = ("WRONG", "FUTURE") in kinds
        ok["a PC path is UNCHECKED, not WRONG"] = ("UNCHECKED", "PATH") in kinds and not any("~/.claude" in m for v, k, m in rows if v == "WRONG")
        ok["every claim carries file:line"] = all(re.search(r":\d+ ", m) for _, _, m in rows)
        n.write_text("run `land.py` first\n", encoding="utf8")
        ok["a bare file name is UNCHECKED, not WRONG"] = [v for v, _, _ in doubt(n)] == ["UNCHECKED"]
        n.write_text("see `brain/CLAUDE.md:2` and `brain/CLAUDE.md:1-3`\n", encoding="utf8")
        ok["a file:line receipt is checked as its file"] = [v for v, _, _ in doubt(n)] == ["RIGHT", "RIGHT"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    write = "--write" in argv
    files = [Path(a) for a in argv if not a.startswith("--")]
    run(files or default_subjects(), write)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
