"""date-duration-claims: check calendar arithmetic in a draft before it goes out.

    python date_claims.py DRAFT.md [--today 2026-10-19] [--json]
    python date_claims.py --transcript SESSION.jsonl [--line N | --from-line A --to-line B]   # assistant messages
    python date_claims.py weekday 2026-10-21                     # Wednesday
    python date_claims.py --selftest

Findings:
  WEEKDAY_MISMATCH        a weekday written next to a date that falls on another day ("Thursday, October 21" in 2026)
  WEEKDAY_VS_NEARBY_DATE  a bare weekday ("until Thursday") when the text's own date for the event in the next 7 days
                          is another weekday, or "today + N hours/days" lands on another weekday
  DURATION_MISMATCH       "about N months" next to a count and a rate whose quotient says otherwise
  DURATION_UNCITED        a wait ("comes in about 7 months", "is X away") with no rate next to it
  OK lines for every pair that checks out. Exit 1 on any MISMATCH. Pure stdlib, read-only.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
ABBR = {"Mon": 0, "Tue": 1, "Tues": 1, "Wed": 2, "Thu": 3, "Thur": 3, "Thurs": 3, "Fri": 4, "Sat": 5, "Sun": 6}
MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july", "august",
                                          "september", "october", "november", "december"])}
MON_RE = r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|" \
         r"Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\.?"
WD_RE = re.compile(r"\b(" + "|".join(DAYS) + r"|" + "|".join(sorted(ABBR, key=len, reverse=True)) + r")\b")
DATE_RES = [
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), "iso"),
    (re.compile(r"\b(" + MON_RE + r")\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(\d{4}))?\b"), "md"),
    (re.compile(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+(" + MON_RE + r")(?:,?\s+(\d{4}))?\b"), "dm"),
]
REL_RE = re.compile(r"\b(?:in\s+)?(\d+)[\s-]*(hour|day)s?\b", re.I)
UNIT_YEARS = {"day": 1 / 365.25, "week": 7 / 365.25, "month": 1 / 12, "year": 1.0}
RATE_RE = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s+(?:times|firings|fires|entries|trades|signals|events|bars)\s+"
                     r"(?:a|per|each)\s+(day|week|month|year)", re.I)
COUNT_RE = re.compile(r"(\d[\d,]*)\s+(?:distinct\s+)?(?:signal\s+)?(firings|times|trades|entries|events|"
                      r"observations|signals)\b(?!\s+(?:a|per|each)\s+(?:day|week|month|year))|"
                      r"\b(?:min_trades|required_times|need_times|need_trades|min trades|required times)`?\s*(?:of|=|:|is)?"
                      r"\s*(\d[\d,]*)", re.I)
CLAIM_RE = re.compile(r"(?:about|around|roughly|~|in)\s+(\d+(?:\.\d+)?)(?:\s*(?:to|-|–)\s*(\d+(?:\.\d+)?))?\s*"
                      r"(day|week|month|year)s?\b", re.I)
WAIT_WORDS = re.compile(r"\b(wait|away|comes? in|expected|until|takes?|verdict|look)\b", re.I)


def mon(s: str) -> int:
    s = s.lower().rstrip(".")
    return next(v for k, v in MONTHS.items() if k.startswith(s[:3]))


def dates_in(text: str, year: int) -> list[tuple[int, int, date, str]]:
    out = []
    for rx, kind in DATE_RES:
        for m in rx.finditer(text):
            try:
                if kind == "iso":
                    d = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
                elif kind == "md":
                    d = date(int(m.group(3) or year), mon(m.group(1)), int(m.group(2)))
                else:
                    d = date(int(m.group(3) or year), mon(m.group(2)), int(m.group(1)))
            except (ValueError, StopIteration):
                continue
            out.append((m.start(), m.end(), d, m.group(0)))
    out.sort()
    keep = []
    for x in out:                                   # drop a date inside another (Oct 21 inside October 21, 2026)
        if not any(y is not x and y[0] <= x[0] and x[1] <= y[1] and (y[1] - y[0]) > (x[1] - x[0]) for y in out):
            keep.append(x)
    return keep


def wd_index(s: str) -> int:
    return DAYS.index(s) if s in DAYS else ABBR[s]


def check_text(text: str, today: date | None = None) -> list[dict]:
    today = today or date.today()
    out = []
    ds = dates_in(text, today.year)
    used_wd = set()
    for m in WD_RE.finditer(text):
        w = wd_index(m.group(1))
        near = [d for d in ds if (0 <= d[0] - m.end() <= 25 or 0 <= m.start() - d[1] <= 25)
                and "\n" not in text[min(d[1], m.end()):max(d[0], m.start())]]
        if not near:
            continue
        d = min(near, key=lambda d: min(abs(d[0] - m.end()), abs(m.start() - d[1])))
        used_wd.add(m.start())
        ctx = text[max(0, min(m.start(), d[0]) - 20):max(m.end(), d[1]) + 20].replace("\n", " ")
        if d[2].weekday() == w:
            out.append({"kind": "OK_WEEKDAY", "level": "OK", "why": f"{d[3]} is a {DAYS[w]}", "ctx": ctx})
        elif re.search(r"\bnot\s+(?:a\s+)?$", text[max(0, m.start() - 8):m.start()]):
            out.append({"kind": "OK_WEEKDAY", "level": "OK", "why": f"'not {m.group(1)}' (a correction)", "ctx": ctx})
        else:
            out.append({"kind": "WEEKDAY_MISMATCH", "level": "FAIL",
                        "why": f"{d[3]} is a {DAYS[d[2].weekday()]}, not {DAYS[w]}", "ctx": ctx})
    # bare weekdays (full names only) against the text's own near-future dates and relative offsets
    window = [d for d in ds if 0 <= (d[2] - today).days <= 7]
    rel = []
    for m in REL_RE.finditer(text):
        n, unit = int(m.group(1)), m.group(2).lower()
        delta = timedelta(hours=n) if unit == "hour" else timedelta(days=n)
        if timedelta(hours=12) <= delta <= timedelta(days=7):
            rel.append((m.group(0), today + delta, text.count("\n", 0, m.start())))
    for m in WD_RE.finditer(text):
        if m.start() in used_wd or m.group(1) not in DAYS:
            continue
        w = DAYS.index(m.group(1))
        if re.search(r"\b(?:every|each|on)\s+$|s\b", text[max(0, m.start() - 7):m.start()]) and \
                re.search(r"\bevery|\beach", text[max(0, m.start() - 7):m.start()]):
            continue
        ctx = text[max(0, m.start() - 60):m.end() + 40].replace("\n", " ")
        line_no = text.count("\n", 0, m.start())
        targets = [(d[3], d[2]) for d in window] + [(f"today + {r}", t) for r, t, ln in rel if ln == line_no]
        if targets and all(t.weekday() != w for _, t in targets):
            lab, t = targets[0]
            out.append({"kind": "WEEKDAY_VS_NEARBY_DATE", "level": "FAIL",
                        "why": f"'{m.group(1)}' but the text's own date {lab} ({t.isoformat()}) is a "
                               f"{DAYS[t.weekday()]}; the next {m.group(1)} after {today.isoformat()} is "
                               f"{(today + timedelta(days=(w - today.weekday()) % 7 or 7)).isoformat()}",
                        "ctx": ctx})
    out += duration_checks(text)
    return out


def blocks(text: str) -> list[str]:
    """Paragraph-ish windows: each line with the two lines before and after it."""
    lines = text.splitlines()
    return [(i, " ".join(lines[max(0, i - 2):i + 3])) for i in range(len(lines))]


def duration_checks(text: str) -> list[dict]:
    out, seen = [], set()
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        for m in CLAIM_RE.finditer(ln):
            if re.match(r"\s*-?(?:bar|hour)", ln[m.end():m.end() + 6]):
                continue
            if re.search(r"\bnot\s*$", ln[max(0, m.start() - 6):m.start()]):
                continue
            win = " ".join(lines[max(0, i - 2):i + 3])
            lo, hi = float(m.group(1)), float(m.group(2) or m.group(1))
            u = UNIT_YEARS[m.group(3).lower()]
            key = (m.group(0), win)
            if key in seen:
                continue
            seen.add(key)
            rates = [float(r.group(1).replace(",", "")) / UNIT_YEARS[r.group(2).lower()] for r in RATE_RE.finditer(win)]
            counts = []
            for c in COUNT_RE.finditer(win):
                v = c.group(1) or c.group(3)
                if v:
                    counts.append(int(v.replace(",", "")))
            rate_vals = set(float(r.group(1).replace(",", "")) for r in RATE_RE.finditer(win))
            counts = [c for c in counts if float(c) not in rate_vals]
            claim = f"'{m.group(0).strip()}'"
            if rates and counts:
                fits = [(c, r, c / r) for c in counts for r in rates if lo * u / 1.25 <= c / r <= hi * u * 1.25]
                if fits:
                    c, r, y = fits[0]
                    out.append({"kind": "OK_DURATION", "level": "OK", "ctx": ln.strip()[:160],
                                "why": f"{claim} = {c} / {r:g} per year = {y * 12:.1f} months"})
                else:
                    alts = ", ".join(f"{c}/{r:g} = {c / r * 12:.1f} months" for c in counts for r in rates)
                    out.append({"kind": "DURATION_MISMATCH", "level": "FAIL", "ctx": ln.strip()[:160],
                                "why": f"{claim} but the count and rate beside it give {alts}"})
            elif WAIT_WORDS.search(ln) and not rates:
                out.append({"kind": "DURATION_UNCITED", "level": "WARN", "ctx": ln.strip()[:160],
                            "why": f"{claim} is a wait with no rate beside it: cite count and rate"})
            elif WAIT_WORDS.search(ln) and rates and not counts:
                out.append({"kind": "DURATION_UNCITED", "level": "WARN", "ctx": ln.strip()[:160],
                            "why": f"{claim} cites a rate but no count of what is needed"})
    return out


def assistant_messages(path: Path, lo: int = 1, hi: int | None = None):
    with path.open(encoding="utf-8", errors="replace") as f:
        for i, ln in enumerate(f, 1):
            if i < lo:
                continue
            if hi and i > hi:
                break
            if '"assistant"' not in ln[:400] and '"type":"assistant"' not in ln:
                continue
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get("type") != "assistant" or r.get("isSidechain"):
                continue
            c = (r.get("message") or {}).get("content")
            if isinstance(c, list):
                c = "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
            if c:
                ts = r.get("timestamp", "")[:10]
                yield i, (date.fromisoformat(ts) if ts else None), c


def _selftest() -> int:
    ok = {}
    t = date(2026, 10, 19)
    ok["weekday: 2026-10-19 is a Monday and 2026-10-21 a Wednesday"] = (
        DAYS[t.weekday()] == "Monday" and DAYS[date(2026, 10, 21).weekday()] == "Wednesday")
    f = check_text("We look again on Thursday, October 21.", t)
    ok["'Thursday, October 21' (2026) is WEEKDAY_MISMATCH"] = [x["kind"] for x in f] == ["WEEKDAY_MISMATCH"]
    f = check_text("We look again on Wednesday 2026-10-21.", t)
    ok["'Wednesday 2026-10-21' is OK_WEEKDAY"] = [x["kind"] for x in f] == ["OK_WEEKDAY"]
    f = check_text("October 21 is a Wednesday, not Thursday; my mistake.", t)
    ok["a correction 'is a Wednesday, not Thursday' raises nothing"] = not [x for x in f if x["level"] == "FAIL"]
    msg = ("Only the 48-hour recorder run is left; it clears around October 21, ~15:30 UTC.\n"
           "- Keeping the PC awake until Thursday afternoon.")
    f = check_text(msg, t)
    ok["the real 10-19 message: bare 'Thursday' vs its own October 21 (Wed) is WEEKDAY_VS_NEARBY_DATE"] = any(
        x["kind"] == "WEEKDAY_VS_NEARBY_DATE" and "Wednesday" in x["why"] for x in f)
    f = check_text("The run clears in 48 hours, on Wednesday.", t)
    ok["'in 48 hours, on Wednesday' from a Monday is fine"] = not [x for x in f if x["level"] == "FAIL"]
    f = check_text("The run clears in 72 hours, on Wednesday.", t)
    ok["'in 72 hours, on Wednesday' from a Monday is WEEKDAY_VS_NEARBY_DATE (it is Thursday)"] = any(
        x["kind"] == "WEEKDAY_VS_NEARBY_DATE" for x in f)
    f = check_text("It needs 171 firings, so your look comes in about 7 months at about 296 firings a year.", t)
    ok["171 firings / 296 a year vs 'about 7 months' is OK_DURATION"] = [x["kind"] for x in f] == ["OK_DURATION"]
    f = check_text("It needs 1901 firings, so the look comes in about 4 to 8 months at 296 firings a year.", t)
    ok["1901 / 296 a year vs 'about 4 to 8 months' is DURATION_MISMATCH (6.4 years)"] = [
        x["kind"] for x in f] == ["DURATION_MISMATCH"]
    f = check_text("So your one look comes in about 7 months.", t)
    ok["a wait with no rate is DURATION_UNCITED (warn, not fail)"] = [x["kind"] for x in f] == ["DURATION_UNCITED"]
    f = check_text("The 16 hours was a one-time cost.\nThe normal schedule resumes Wednesday.", t)
    ok["an unrelated 'N hours' on another line does not anchor a bare weekday (10-20 false alarm)"] = not f
    f = check_text("Took 3 days. Every Thursday the job runs. Released on 12 March 2025.", t)
    ok["text with no checkable claim raises no FAIL"] = not [x for x in f if x["level"] == "FAIL"]
    n = sum(ok.values())
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print(f"SELFTEST {n}/{len(ok)} PASS")
    return 0 if n == len(ok) else 1


def render(rows: list[dict], head: str = "") -> list[str]:
    return [f"{head}{r['level']:4} {r['kind']}: {r['why']}  [{r['ctx'][:110]}]" for r in rows]


def main(argv: list[str]) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[0] == "--selftest":
        return _selftest()
    if argv[0] == "weekday":
        d = date.fromisoformat(argv[1])
        print(f"{d.isoformat()} is a {DAYS[d.weekday()]}")
        return 0

    def opt(name):
        return argv[argv.index(name) + 1] if name in argv else None
    today = date.fromisoformat(opt("--today")) if opt("--today") else None
    fails = 0
    allrows = []
    if argv[0] == "--transcript":
        lo = int(opt("--line") or opt("--from-line") or 1)
        hi = int(opt("--line") or opt("--to-line") or 0) or None
        n = 0
        for i, d, text in assistant_messages(Path(argv[1]), lo, hi):
            n += 1
            rows = [r for r in check_text(text, today or d) if "--all" in argv or r["level"] != "OK"]
            for line in render(rows, f"L{i} "):
                print(line)
            fails += sum(r["level"] == "FAIL" for r in rows)
            allrows += rows
        print(f"[date-duration-claims] {n} assistant messages; {fails} FAIL, "
              f"{sum(r['level'] == 'WARN' for r in allrows)} WARN")
    else:
        rows = check_text(Path(argv[0]).read_text(encoding="utf-8"), today)
        if "--json" in argv:
            print(json.dumps(rows, indent=1))
        else:
            for line in render(rows):
                print(line)
        fails = sum(r["level"] == "FAIL" for r in rows)
        print(f"[date-duration-claims] {len(rows)} claims; {fails} FAIL, {sum(r['level'] == 'WARN' for r in rows)} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
