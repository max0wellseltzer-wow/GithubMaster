"""The bookmaker's organ: extract dated promises from the parent's notes and settle them by the calendar.

A bet is a sentence holding (a) a future-pointing phrase ("about", "by", "around", "once", "needs", "about a month",
"in N days") and (b) a date YYYY-MM-DD, or a horizon in days or a month counted from the note's own date (the first
date in the file name or the file). Status: PENDING (date ahead), DUE (date passed). A DUE bet whose sentence names a
backticked path is settled: WON if the path exists in the repo, LOST if not. Otherwise UNSETTLED, said plainly.

Usage: bet.py extract [FILES ...] [--write] [--today YYYY-MM-DD] [--selftest]
       default FILES: brain/CONTEXT.md and brain/ideas/*.md
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PARENT = ROOT / "brain"
DATE = re.compile(r"(?<!\d)(20\d\d)-(\d\d)-(\d\d)(?!\d)")
FUTURE = re.compile(r"\b(about|by|around|once|needs?|should|will|in \d+ days?|about a month|within)\b", re.I)
HORIZON = re.compile(r"\b(?:in |about |within )?(\d{1,3}) (?:trading )?days?\b|\babout a month\b", re.I)
PATHS = re.compile(r"`([\w./\\-]+\.(?:md|py|ps1|json|tsv|txt|jsonl|csv))`")


def _note_date(p: Path, text: str) -> dt.date | None:
    m = DATE.search(p.name) or DATE.search(text)
    try:
        return dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3))) if m else None
    except ValueError:
        return None


def extract(files: list[Path], today: dt.date | None = None, root: Path = ROOT) -> list[dict]:
    today = today or dt.date.today()
    bets = []
    for p in files:
        text = p.read_text(encoding="utf8", errors="replace")
        born = _note_date(p, text)
        rel = p.relative_to(root).as_posix() if p.is_relative_to(root) else p.as_posix()
        for i, line in enumerate(text.splitlines(), 1):
            if not FUTURE.search(line):
                continue
            due = None
            dates = [d for d in DATE.findall(line)]
            cands = []
            for y, m, d in dates:
                try:
                    cands.append(dt.date(int(y), int(m), int(d)))
                except ValueError:
                    pass
            ahead = [c for c in cands if born and c > born]
            if ahead:
                due = min(ahead)
            elif born:
                h = HORIZON.search(line)
                if h:
                    due = born + dt.timedelta(days=int(h.group(1)) if h.group(1) else 30)
            if due is None:
                continue
            status = "PENDING" if due > today else "DUE"
            evidence = ""
            if status == "DUE":
                paths = [x for x in PATHS.findall(line) if "nowhere" not in x]
                for x in paths:
                    cand = x.replace("\\", "/")
                    hit = (root / cand).exists() or (PARENT / cand).exists() or (p.parent / cand).exists()
                    status, evidence = ("WON" if hit else "LOST"), cand
                    break
                else:
                    status = "UNSETTLED"
            bets.append({"where": f"{rel}:{i}", "due": due.isoformat(), "status": status, "evidence": evidence,
                         "claim": line.strip()[:160]})
    return bets


def tally(bets: list[dict]) -> dict:
    return {s: sum(1 for b in bets if b["status"] == s) for s in ("PENDING", "DUE", "WON", "LOST", "UNSETTLED")}


def _selftest() -> bool:
    ok = {}
    with tempfile.TemporaryDirectory() as d:
        r = Path(d); (r / "brain").mkdir(); (r / "brain" / "there.md").write_text("x", encoding="utf8")
        n = r / "brain" / "2026-10-01_note.md"
        n.write_text("# note\n- the score comes about 2026-10-20 in `brain/there.md`\n- the verdict needs 20 seals, about a month\n"
                     "- by 2026-12-31 `brain/gone.md` will exist\n- nothing dated here\n- fixed on 2026-09-30, done\n", encoding="utf8")
        b = extract([n], dt.date(2026, 11, 5), r)
        st = {x["where"].split(":")[1]: x["status"] for x in b}
        ok["a past date with an existing path is WON"] = st.get("2") == "WON"
        ok["a horizon counted from the note date is DUE and UNSETTLED"] = st.get("3") == "UNSETTLED"
        ok["a future date is PENDING"] = st.get("4") == "PENDING"
        ok["a sentence with no future phrase is not a bet"] = "5" not in st
        ok["a date before the note's own date is not a bet"] = "6" not in st
        ok["every bet has file:line and a due date"] = all(re.search(r":\d+$", x["where"]) and x["due"] for x in b)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"{sum(ok.values())}/{len(ok)}")
    return all(ok.values())


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return 0 if _selftest() else 1
    today = dt.date.fromisoformat(argv[argv.index("--today") + 1]) if "--today" in argv else dt.date.today()
    files = [Path(a) for a in argv[1:] if not a.startswith("--") and Path(a).is_file()] if argv[:1] == ["extract"] else []
    files = files or [PARENT / "CONTEXT.md", *sorted((PARENT / "ideas").glob("*.md"))]
    bets = extract(files, today)
    t = tally(bets)
    rows = ["where\tdue\tstatus\tevidence\tclaim"] + [f"{b['where']}\t{b['due']}\t{b['status']}\t{b['evidence']}\t{b['claim']}" for b in bets]
    if "--write" in argv:
        (HERE / "bets").mkdir(exist_ok=True)
        (HERE / "bets" / f"{today}.tsv").write_text("\n".join(rows) + "\n", encoding="utf8")
    for b in bets:
        if b["status"] != "PENDING":
            print(f"{b['status']:9} due {b['due']}  {b['where']}  {b['claim'][:90]}" + (f"  [{b['evidence']}]" if b["evidence"] else ""))
    print(f"bets {len(bets)}: " + ", ".join(f"{k.lower()} {v}" for k, v in t.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
