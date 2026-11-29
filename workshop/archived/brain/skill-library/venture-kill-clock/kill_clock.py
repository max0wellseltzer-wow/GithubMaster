"""kill_clock - which ventures are past their kill date with no verdict? (backs the venture-kill-clock skill).

Reads venture cards READ-ONLY from markdown files in either house format:
  "### V10 Research-hygiene workshops"  ...  "Cheapest test: ..."  "Kill: ..."       (money_ideas deck)
  "- V10 Research-hygiene workshops ... Test: 1 free session. Kill: <5 attendees."   (memory bullet)
For each card id (default prefix V, e.g. V01-V22) it parses the Kill clause into
  window   days the test may run (60d, 30 days, 2 weeks, a month, 90 days ...)          -> None if count-only
  threshold the number that kills it (<5 attendees, after 3 submissions, fewer than 20, below median ...)
and finds a START date ("STARTED (2026-10-07)" / "STARTED 2026-10-07" anywhere in the card or in the extra files)
and a VERDICT (a line naming the id with KILLED / KEPT / PASSED / VERDICT / DROPPED / SHELVED / GRADUATED).
Status per card:
  VERDICT        a verdict is recorded
  OVERDUE        started, window elapsed, no verdict            <- the list Max asked for
  APPROACHING    started, deadline within --soon days (14)
  RUNNING        started, deadline further out
  NOT STARTED    has a timed kill clause but no start date (the clock is not running)
  NO DEADLINE    kill clause has no time window (count-only - it can never be overdue; say so)
  NO KILL        no Kill clause at all

    python kill_clock.py FILE [FILE ...] [--extra FILE ...] [--today 2026-10-16] [--soon 14] [--prefix V] [--json]
    python kill_clock.py --selftest
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):          # survey 2026-10-24: a cp1252 console crashed on an arrow in a card
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "twelve": 12, "twenty": 20, "thirty": 30, "a": 1, "an": 1}
NUM = r"\b(\d+|" + "|".join(WORDS) + r")"
DUR = [(re.compile(r"\b(\d+)\s*(?:d|days?)\b", re.I), 1), (re.compile(NUM + r"\s+days?\b", re.I), 1),
       (re.compile(NUM + r"\s*weeks?\b", re.I), 7), (re.compile(NUM + r"\s*months?\b", re.I), 30)]
# a bare "d" unit only after digits: "and" must not read as "an" + "d" (1 day) - caught on the real V07 card
THRESH = [re.compile(r"<\s*(\d+)\s*([^,;.)/]*)"), re.compile(r"fewer than\s+" + NUM + r"\s*([^,;.)/]*)", re.I),
          re.compile(r"(below\s+[^,;.]*)", re.I), re.compile(r"(bottom half[^,;./]*)", re.I),
          re.compile(r"after\s+" + NUM + r"\s*([^,;.)/]*)", re.I), re.compile(r"(reject[^,;.]*)", re.I),
          re.compile(r"\b(no(?:ne)?(?:\s+[a-z]+)*?)(?=\s+(?:in|after|over|within)\b|[,;.]|$)", re.I)]
START = re.compile(r"STARTED\W{0,3}\(?\s*(\d{4}-\d{2}-\d{2})", re.I)
VERDICT = re.compile(r"\b(KILLED|KEPT|PASSED|VERDICT|DROPPED|SHELVED|GRADUATED)\b")


def _n(s: str) -> int:
    return int(s) if s.isdigit() else WORDS[s.lower()]


def parse_kill(text: str | None) -> dict:
    if not text:
        return {"window_days": None, "threshold": None}
    window = None
    for rx, mult in DUR:
        m = rx.search(text)
        if m:
            window = _n(m.group(1)) * mult
            break
    threshold = None
    for rx in THRESH:
        m = rx.search(text)
        if m:
            threshold = " ".join(g for g in m.groups() if g).strip()
            break
    return {"window_days": window, "threshold": threshold}


def cards_from_text(text: str, prefix: str = "V") -> dict:
    """{id: {"title", "kill", "test", "body"}} from one markdown file (both formats)."""
    head = re.compile(rf"^(?:#+\s*|[-*]\s+|\*\*)?({prefix}\d{{2}})\b[\s=:.-]*(.*)$")
    out, cur = {}, None
    for line in text.splitlines():
        m = head.match(line.strip())
        if m:
            cur = m.group(1)
            c = out.setdefault(cur, {"title": m.group(2).strip(" *-"), "kill": None, "test": None, "body": ""})
            c["body"] += line + "\n"
            for k, rx in (("kill", r"\bKill:\s*(.+?)(?=$)"), ("test", r"\bTest:\s*(.+?)(?=\s*Kill:|$)")):
                mm = re.search(rx, line)
                if mm and not c[k]:
                    c[k] = mm.group(1).strip()
            continue
        if cur is None:
            continue
        if line.startswith("#") or (line.strip().startswith(("- ", "* ")) and re.match(r"[-*]\s+\w\d{2}\b", line.strip())):
            cur = None
            continue
        c = out[cur]
        c["body"] += line + "\n"
        mk = re.match(r"\s*Kill:\s*(.+)", line)
        mt = re.match(r"\s*(?:Cheapest test|Test):\s*(.+)", line)
        if mk and not c["kill"]:
            c["kill"] = mk.group(1).strip()
        if mt and not c["test"]:
            c["test"] = mt.group(1).strip()
    return out


def clock(sources: dict, extra_texts=(), today: date | None = None, soon: int = 14, prefix: str = "V") -> list:
    """sources: {label: markdown text}. Returns one row per card id, merged across sources."""
    today = today or date.today()
    merged = {}
    for label, text in sources.items():
        for cid, c in cards_from_text(text, prefix).items():
            title = re.sub(r"^=?\s*STARTED\W*\(?[\d-]*\)?\W*", "", c["title"]).strip(" *.")
            m = merged.setdefault(cid, {"id": cid, "title": title, "kill": None, "test": None, "bodies": [],
                                        "sources": [], "kills": []})
            m["sources"].append(label)
            m["bodies"].append(c["body"])
            if c["kill"]:
                m["kills"].append(c["kill"])
            for k in ("kill", "test"):
                if c[k] and (not m[k] or len(c[k]) > len(m[k])):
                    m[k] = c[k]
    if not merged:
        raise ValueError(f"no {prefix}nn cards found in {list(sources)}")
    rows = []
    for cid in sorted(merged):
        m = merged[cid]
        idrx = re.compile(rf"\b{cid}\b")
        lines = [ln for b in m["bodies"] for ln in b.splitlines()] + [
            ln for t in extra_texts for ln in t.splitlines() if idrx.search(ln)]
        started = next((s.group(1) for ln in lines for s in [START.search(ln)] if s), None)
        verdict = next((ln.strip()[:120] for ln in lines if VERDICT.search(ln) and idrx.search(ln)
                        and not re.search(r"\bKill:", ln)), None)
        parsed = [parse_kill(x) for x in m["kills"]] or [parse_kill(None)]
        ths = [p["threshold"] for p in parsed if p["threshold"]]
        k = {"window_days": next((p["window_days"] for p in parsed if p["window_days"]), None),
             "threshold": next((t for t in ths if re.search(r"\d", t)), ths[0] if ths else None)}
        deadline = (date.fromisoformat(started) + timedelta(days=k["window_days"])
                    if started and k["window_days"] else None)
        if verdict:
            status = "VERDICT"
        elif not m["kill"]:
            status = "NO KILL"
        elif k["window_days"] is None:
            status = "NO DEADLINE"
        elif not started:
            status = "NOT STARTED"
        elif deadline < today:
            status = "OVERDUE"
        elif (deadline - today).days <= soon:
            status = "APPROACHING"
        else:
            status = "RUNNING"
        rows.append({"id": cid, "title": m["title"][:60], "status": status, "started": started,
                     "window_days": k["window_days"], "deadline": deadline.isoformat() if deadline else None,
                     "days_left": (deadline - today).days if deadline else None, "threshold": k["threshold"],
                     "kill": m["kill"], "verdict": verdict, "sources": m["sources"]})
    return rows


ORDER = ["OVERDUE", "APPROACHING", "RUNNING", "NOT STARTED", "NO DEADLINE", "NO KILL", "VERDICT"]


def render(rows: list, today: date) -> str:
    out = [f"venture kill clock as of {today} ({len(rows)} cards)"]
    for st in ORDER:
        grp = [r for r in rows if r["status"] == st]
        if not grp:
            continue
        out.append(f"{st} ({len(grp)})")
        for r in grp:
            when = (f"started {r['started']}, {r['window_days']}d -> {r['deadline']} ({r['days_left']:+d}d)"
                    if r["deadline"] else f"window {r['window_days']}d" if r["window_days"] else "no window")
            out.append(f"  {r['id']} {r['title'][:40]:<40} {when}; kills at: {r['threshold'] or '?'}")
    return "\n".join(out)


def _selftest() -> bool:
    import shutil
    import tempfile
    ok = {}
    deck = ("### V01 Paid expert work\nCheapest test: Apply to three listings.\n"
            "Kill: No acceptance after five applications over 30 days.\n\n"
            "### V10 Workshops\nCheapest test: 1 free session.\nKill: Fewer than 5 attendees.\n\n"
            "### V11 Port indicators\nKill: no paid request in 60d.\n\n### V12 Kaggle\nCheapest test: one comp.\n")
    mem = ("**V01 = STARTED (2026-10-07).** Paid expert work. Test: apply. Kill: no acceptance after 5 apps / 30 days.\n"
           "- V11 Port + verify TradingView indicators. Test: 2 ports. Kill: <1 in 60d.\n"
           "- V03 Fox audits. Test: 3 audits. Kill: no paid req in 60d.\n")
    extra = "2026-08-01 V03 STARTED 2026-08-01 (free audits posted)\n2026-09-01 V11 started 2026-09-20\n"
    rows = {r["id"]: r for r in clock({"deck": deck, "mem": mem}, [extra], today=date(2026, 10, 16))}
    ok["planted V01: started 10-07 + 30 days -> deadline 2026-11-06, RUNNING (21 days left)"] = (
        rows["V01"]["deadline"] == "2026-11-06" and rows["V01"]["status"] == "RUNNING")
    ok["planted V03: started 08-01 + 60d -> 2026-09-30, OVERDUE with no verdict"] = (
        rows["V03"]["status"] == "OVERDUE" and rows["V03"]["deadline"] == "2026-09-30")
    ok["V11 started 09-20 + 60d -> 11-19 RUNNING; '<1 in 60d' threshold parsed as '1 in 60d'"] = (
        rows["V11"]["deadline"] == "2026-11-19" and rows["V11"]["threshold"].startswith("1"))
    ok["V10 'Fewer than 5 attendees' -> NO DEADLINE (count-only), threshold '5 attendees'"] = (
        rows["V10"]["status"] == "NO DEADLINE" and rows["V10"]["threshold"] == "5 attendees")
    ok["V12 with no Kill line -> NO KILL"] = rows["V12"]["status"] == "NO KILL"
    near = {r["id"]: r for r in clock({"mem": mem}, [], today=date(2026, 11, 1))}
    ok["five days before V01's deadline it is APPROACHING"] = near["V01"]["status"] == "APPROACHING"
    done = {r["id"]: r for r in clock({"mem": mem}, [extra + "V03 KILLED 2026-10-01 - no paid request\n"],
                                      today=date(2026, 10, 16))}
    ok["a recorded 'V03 KILLED' line turns OVERDUE into VERDICT"] = done["V03"]["status"] == "VERDICT"
    ok["durations - 2 weeks = 14, a month = 30, 90 days = 90"] = (
        parse_kill("none in 2 weeks")["window_days"] == 14 and parse_kill("bottom half after a month")["window_days"]
        == 30 and parse_kill("<200 views in 90 days")["window_days"] == 90
        and parse_kill("Rejection; reuse once and stop")["window_days"] is None)
    tmp = Path(tempfile.mkdtemp(prefix="kc_"))
    try:
        (tmp / "empty.md").write_text("# nothing here\n", encoding="utf-8")
        try:
            clock({"empty": (tmp / "empty.md").read_text(encoding="utf-8")})
            ok["planted bad input (a file with no venture cards) refused"] = False
        except ValueError:
            ok["planted bad input (a file with no venture cards) refused"] = True
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    files, extra, opts, mode = [], [], {}, "files"
    it = iter(argv)
    for a in it:
        if a in ("--today", "--soon", "--prefix"):
            opts[a] = next(it)
        elif a == "--extra":
            mode = "extra"
        elif a == "--json":
            opts[a] = True
        else:
            (extra if mode == "extra" else files).append(a)
    try:
        today = date.fromisoformat(opts["--today"]) if "--today" in opts else date.today()
        srcs = {Path(f).name: Path(f).read_text(encoding="utf-8", errors="replace") for f in files}
        ext = [Path(f).read_text(encoding="utf-8", errors="replace") for f in extra]
        rows = clock(srcs, ext, today, int(opts.get("--soon", 14)), opts.get("--prefix", "V"))
    except (ValueError, OSError) as e:
        print(f"refused: {e}")
        return 2
    print(json.dumps(rows, indent=1) if opts.get("--json") else render(rows, today))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
