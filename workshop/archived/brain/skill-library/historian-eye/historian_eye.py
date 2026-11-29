"""historian-eye - date every claim in a text and flag undated or stale claims (backs the historian-eye skill).

Each sentence is a claim. The lens finds its date anchors - ISO dates (2026-10-09), years (2019), month-day
(Oct 9, 10-09 read in the reference year), relative dates (yesterday, last week, 3 days ago, next month) - and
ages the claim against `today` (default: the real date). Claims older than `horizon` days are STALE; claims with
no anchor are UNDATED (they read as timeless but are not). Regex-heuristic dating.

    python historian_eye.py MEMORY.md --opt today=2026-10-16 --opt horizon=30
    python historian_eye.py --selftest
"""
from __future__ import annotations

import datetime as dt
import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences  # noqa: E402

KINDS = {"text", "plan"}
MONTHS = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
ISO = re.compile(r"\b(19\d\d|20\d\d)-(\d\d)-(\d\d)\b")
MD = re.compile(r"(?<![\d-])(\d{1,2})-(\d{1,2})(?![\d-])")
MON = re.compile(r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
                 r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b\.?\s+(\d{1,2}\b)?(?:,?\s*(19\d\d|20\d\d))?", re.I)
YEAR = re.compile(r"(?<![\d-])(19[5-9]\d|20[0-4]\d)(?![\d-])")
REL = [(re.compile(r"\btoday|\bnow\b|\bcurrently\b", re.I), 0), (re.compile(r"\byesterday\b", re.I), 1),
       (re.compile(r"\blast week\b", re.I), 7), (re.compile(r"\blast month\b", re.I), 30),
       (re.compile(r"\blast year\b", re.I), 365), (re.compile(r"\bnext week\b", re.I), -7),
       (re.compile(r"\bnext month\b", re.I), -30), (re.compile(r"\btomorrow\b", re.I), -1)]
AGO = re.compile(r"\b(\d+)\s+(day|week|month|year)s?\s+ago\b", re.I)
SPAN = {"day": 1, "week": 7, "month": 30, "year": 365}


def _date_of(s, today):
    """(date, how) for the most specific anchor in sentence s, or (None, None)."""
    for m in ISO.finditer(s):
        try:
            return dt.date(int(m[1]), int(m[2]), int(m[3])), m[0]
        except ValueError:
            pass
    m = MON.search(s)
    if m and (m[2] or m[3]):
        y = int(m[3]) if m[3] else today.year
        try:
            return dt.date(y, MONTHS[m[1][:3].lower()], int(m[2] or 1)), m[0].strip()
        except ValueError:
            pass
    for m in MD.finditer(s):
        mo, d = int(m[1]), int(m[2])
        if 1 <= mo <= 12 and 1 <= d <= 31:
            try:
                return dt.date(today.year, mo, d), m[0] + " (year assumed)"
            except ValueError:
                pass
    m = AGO.search(s)
    if m:
        return today - dt.timedelta(days=int(m[1]) * SPAN[m[2].lower()]), m[0]
    for rx, days in REL:
        r = rx.search(s)
        if r:
            return today - dt.timedelta(days=days), r[0]
    m = YEAR.search(s)
    if m:
        return dt.date(int(m[1]), 7, 1), m[0] + " (mid-year)"
    return None, None


def apply(subject, kind=None, today=None, horizon=90, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"historian-eye reads {sorted(KINDS)}, not {kind}")
    today = dt.date.fromisoformat(str(today)) if today else dt.date.today()
    claims = list(value) if kind == "plan" else sentences(value)
    claims = [c for c in claims if re.search(r"[A-Za-z]{3}", c)]
    if not claims:
        raise ValueError("no claims to date")
    findings, ages = [], []
    for i, c in enumerate(claims, 1):
        d, how = _date_of(c, today)
        if d is None:
            findings.append({"what": f"UNDATED  #{i} {c[:110]}", "claim": i, "status": "undated"})
            continue
        age = (today - d).days
        ages.append(age)
        st = "future" if age < 0 else "stale" if age > horizon else "current"
        findings.append({"what": f"{st.upper():8s} #{i} [{d} via '{how}', age {age} d] {c[:90]}", "claim": i,
                         "status": st, "date": str(d), "age_days": age})
    n = {s: sum(f["status"] == s for f in findings) for s in ("undated", "stale", "current", "future")}
    order = {"stale": 0, "undated": 1, "future": 2, "current": 3}
    findings.sort(key=lambda f: (order[f["status"]], -f.get("age_days", 0)))
    summary = (f"{len(claims)} claims: {n['undated']} undated, {n['stale']} stale (> {horizon} d), "
               f"{n['current']} current, {n['future']} forward-dated; oldest past anchor {max((a for a in ages if a >= 0), default='-')} d old")
    return view("historian-eye", kind, findings, summary, dated_share=round(1 - n["undated"] / len(claims), 3),
                today=str(today), horizon=horizon, **n)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"], today="2026-10-16")
    ok["probe text: 'next week' is the one forward-dated claim"] = v["stats"]["future"] == 1
    ok["probe text: most claims undated"] = v["stats"]["undated"] >= 5
    t = "In 2019 the fund returned 12%. On 2026-10-10 the job ran. The cache is fresh. 3 weeks ago we merged."
    p = apply(t, today="2026-10-16", horizon=14)
    st = {f["claim"]: f["status"] for f in p["findings"]}
    ok["planted: 2019 claim stale, 10-10 current, timeless claim undated"] = (st[1] == "stale" and st[2] == "current"
                                                                             and st[3] == "undated")
    ok["planted: '3 weeks ago' is 21 days and stale at horizon 14"] = any(
        f.get("age_days") == 21 and f["status"] == "stale" for f in p["findings"])
    q = apply("Nightly run fixed 10-09. Picks frozen since Oct 11.", today="2026-10-16")
    ok["month-day forms 10-09 and Oct 11 read in the reference year"] = sorted(
        f["age_days"] for f in q["findings"]) == [5, 7]
    ok["stale claims sort first"] = p["findings"][0]["status"] == "stale"
    ok["'maybe 5 bps' is not read as May 5"] = apply("Costs are maybe 5 bps. Fine.", today="2026-10-16")["stats"]["undated"] == 2
    try:
        apply([1.0, 2.0, 3.0])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("historian-eye", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
