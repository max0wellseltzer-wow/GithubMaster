"""rent - every check pays rent in catches (backs the module-rent skill).

Reads run receipts (JSONL, one row per check use): {"check": name, "ts": "...", "outcome": "caught"|"clean"|"error",
"seconds": optional cost}. ("caught": true/false is accepted instead of outcome.) A rent period is P consecutive
uses (default 20). Per check:
  PAYING     at least one catch in the latest period
  EXPIRING   the latest full period had no catch
  EVICT      the latest TWO full periods had no catch -> retire candidate (never deleted by this tool)
  NEW        fewer than P uses so far
  UNPROVEN   --proven given and the check has no ARMED proof there (it may be unable to go red at all)
Cost: total seconds and seconds per catch, so an expensive check that never catches stands out.

    python rent.py receipts.jsonl                     # table + verdicts, exit 1 if any EVICT or UNPROVEN
    python rent.py receipts.jsonl --period 10 --proven gates.json
    python rent.py --selftest

--proven accepts a gate-registry gates.json (a proof with verdict ARMED counts) or a text file of proven names.
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path


def load(path: Path) -> list[dict]:
    rows = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            r = json.loads(ln)
            if "outcome" not in r:
                r["outcome"] = "caught" if r.get("caught") else "clean"
            rows.append(r)
    return rows


def proven_names(path: Path) -> set[str]:
    text = path.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith("#")}
    gates = data.get("gates", data)
    return {n for n, g in gates.items() if (g.get("proof") or {}).get("verdict") == "ARMED"}


def assess(rows: list[dict], period: int = 20, proven: set[str] | None = None) -> list[dict]:
    by: dict[str, list[dict]] = {}
    for r in sorted(rows, key=lambda r: str(r.get("ts", ""))):
        by.setdefault(r["check"], []).append(r)
    out = []
    for name, uses in sorted(by.items()):
        caught = [u for u in uses if u["outcome"] == "caught"]
        secs = sum(float(u.get("seconds") or 0) for u in uses)
        n = len(uses)
        full = n // period
        last = uses[full * period - period: full * period] if full >= 1 else []
        prev = uses[full * period - 2 * period: full * period - period] if full >= 2 else []
        tail = uses[full * period:]
        hit = lambda seg: any(u["outcome"] == "caught" for u in seg)  # noqa: E731
        if proven is not None and name not in proven:
            status = "UNPROVEN"
        elif full == 0:
            status = "NEW"
        elif hit(last) or hit(tail):
            status = "PAYING"
        elif full >= 2 and not hit(prev):
            status = "EVICT"
        else:
            status = "EXPIRING"
        out.append({"check": name, "uses": n, "catches": len(caught),
                    "last_catch": caught[-1].get("ts", "?") if caught else "-",
                    "errors": sum(u["outcome"] == "error" for u in uses), "seconds": round(secs, 1),
                    "sec_per_catch": round(secs / len(caught), 1) if caught else None, "status": status})
    return out


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    rows = []

    def add(check, outcomes, sec=1.0):
        for i, o in enumerate(outcomes):
            rows.append({"check": check, "ts": f"2026-10-{1 + i // 24:02d}T{i % 24:02d}:00", "outcome": o,
                         "seconds": sec})

    P = 5
    add("payer", ["clean"] * 9 + ["caught"])                       # catch in latest full period
    add("fading", ["caught"] + ["clean"] * 9)                      # caught in period 1, empty period 2
    add("dead", ["clean"] * 10, sec=30.0)                          # two empty periods
    add("young", ["clean"] * 3)                                    # fewer than P
    add("late", ["clean"] * 10 + ["caught"])                       # empty, empty, then a catch in the tail
    add("dead3", ["caught"] + ["clean"] * 14)                      # caught long ago, two empty periods since
    res = {r["check"]: r for r in assess(rows, P)}
    t("catch in latest period -> PAYING", res["payer"]["status"] == "PAYING")
    t("one empty period -> EXPIRING", res["fading"]["status"] == "EXPIRING")
    t("two empty periods -> EVICT", res["dead"]["status"] == "EVICT")
    t("under one period -> NEW", res["young"]["status"] == "NEW")
    t("a catch in the unfinished tail keeps it PAYING", res["late"]["status"] == "PAYING")
    t("an old catch does not pay today's rent -> EVICT", res["dead3"]["status"] == "EVICT")
    t("cost totals and per-catch cost", res["dead"]["seconds"] == 300.0 and res["dead"]["sec_per_catch"] is None
      and res["payer"]["sec_per_catch"] == 10.0)
    shuffled = list(reversed(rows))
    t("order of receipt rows does not matter", [r["status"] for r in assess(shuffled, P)] ==
      [r["status"] for r in assess(rows, P)])
    with tempfile.TemporaryDirectory() as td:
        g = Path(td) / "gates.json"
        g.write_text(json.dumps({"gates": {"payer": {"proof": {"verdict": "ARMED"}},
                                           "dead": {"proof": {"verdict": "DUD"}}}}), encoding="utf-8")
        pr = proven_names(g)
        res2 = {r["check"]: r["status"] for r in assess(rows, P, pr)}
        t("gate-registry proof read: DUD and absent -> UNPROVEN, ARMED kept",
          res2["payer"] == "PAYING" and res2["dead"] == "UNPROVEN" and res2["young"] == "UNPROVEN")
        rp = Path(td) / "r.jsonl"
        rp.write_text('{"check": "x", "ts": "1", "caught": true}\n{"check": "x", "ts": "2", "caught": false}\n',
                      encoding="utf-8")
        t("caught boolean accepted", assess(load(rp), 1)[0]["catches"] == 1)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    period = int(argv[argv.index("--period") + 1]) if "--period" in argv else 20
    proven = proven_names(Path(argv[argv.index("--proven") + 1])) if "--proven" in argv else None
    res = assess(load(Path(argv[0])), period, proven)
    print(f"{'check':<28}{'uses':>6}{'catch':>7}{'err':>5}{'sec':>9}{'s/catch':>9}  {'last catch':<18} status")
    for r in res:
        spc = "-" if r["sec_per_catch"] is None else r["sec_per_catch"]
        print(f"{r['check']:<28}{r['uses']:>6}{r['catches']:>7}{r['errors']:>5}{r['seconds']:>9}{spc:>9}  "
              f"{r['last_catch']:<18} {r['status']}")
    bad = [r for r in res if r["status"] in ("EVICT", "UNPROVEN")]
    print(f"period {period} uses; {len(bad)} check(s) EVICT or UNPROVEN")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
