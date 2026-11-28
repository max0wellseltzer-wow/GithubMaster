"""funnel - count where a candidate generator's candidates die, stage by stage.

When a generator ("make rule candidates, filter, score, gate") returns nothing or too little, the usual move is a
throwaway diag.py that prints counts after each filter (2026-10-12/13: six of them, diag.py .. diag5.py). This does it
once: register each stage as a predicate, push candidates through in order, and every candidate is recorded with the
FIRST stage that rejected it (or that raised). The table shows per stage: entered, killed, passed, kill %, and the
cumulative survival. Flags:
  WALL   - the stage killed every candidate that reached it (a broken check, or a wrong unit/threshold)
  DEAD   - the stage killed nothing (redundant, or never exercised by this input)
  ERRORS - the stage raised on some candidates (counted as deaths, reported apart, never silently swallowed)
  BOTTLENECK - the stage with the most kills

    from funnel import Funnel
    f = Funnel()
    @f.stage("finite")
    def finite(c): return c.score == c.score
    survivors = f.run(candidates, key=lambda c: c.name)
    print(f.table())
    f.to_jsonl("funnel.jsonl")                      # one line per candidate: {"id", "died_at"}
    python funnel.py funnel.jsonl [--stages a,b,c]   # table from a saved log (any generator that logs died_at)
    python funnel.py --selftest
Exit (CLI): 0 table printed with no WALL, 1 a WALL stage, 2 bad input.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

PASSED = None


class Funnel:
    def __init__(self, stages=None):
        self.stages = []          # (name, fn)
        self.order = list(stages or [])
        self.log = []             # (id, died_at or None, error text or None)
        self.examples = {}

    def stage(self, name):
        def deco(fn):
            self.stages.append((name, fn))
            if name not in self.order:
                self.order.append(name)
            return fn
        return deco

    def run(self, candidates, key=repr, examples: int = 3):
        out = []
        for c in candidates:
            died, err = PASSED, None
            for name, fn in self.stages:
                try:
                    ok = fn(c)
                except Exception as e:  # noqa: BLE001 - a raising stage is a death we must count, not hide
                    died, err = name, f"{type(e).__name__}: {e}"
                    break
                if not ok:
                    died = name
                    break
            self.record(key(c), died, err, examples)
            if died is PASSED:
                out.append(c)
        return out

    def record(self, cid, died_at, error=None, examples: int = 3):
        self.log.append((cid, died_at, error))
        if died_at is not PASSED:
            ex = self.examples.setdefault(died_at, [])
            if len(ex) < examples:
                ex.append(cid if error is None else f"{cid} ({error})")

    def counts(self) -> list:
        return summarize(self.log, self.order)

    def table(self) -> str:
        return format_table(self.counts(), len(self.log), self.examples)

    def to_jsonl(self, path):
        with Path(path).open("w", encoding="utf-8", newline="\n") as f:
            for cid, d, e in self.log:
                f.write(json.dumps({"id": str(cid), "died_at": d, "error": e}, ensure_ascii=False) + "\n")


def summarize(log, order) -> list:
    known = set(order)
    unknown = sorted({d for _, d, _ in log if d is not PASSED and d not in known})
    if unknown:
        raise ValueError(f"log names stages not in the order: {unknown}")
    entered = len(log)
    rows = []
    for name in order:
        killed = sum(1 for _, d, _ in log if d == name)
        errors = sum(1 for _, d, e in log if d == name and e)
        rows.append({"stage": name, "entered": entered, "killed": killed, "passed": entered - killed,
                     "errors": errors})
        entered -= killed
    best = max(rows, key=lambda r: r["killed"], default=None)
    for r in rows:
        flags = []
        if r["entered"] and r["killed"] == r["entered"]:
            flags.append("WALL")
        if r["entered"] and r["killed"] == 0:
            flags.append("DEAD")
        if r["errors"]:
            flags.append(f"ERRORS {r['errors']}")
        if best is not None and r is best and r["killed"]:
            flags.append("BOTTLENECK")
        r["flags"] = flags
    return rows


def format_table(rows, total, examples=None) -> str:
    out = [f"{'stage':<24}{'entered':>9}{'killed':>8}{'passed':>8}{'kill%':>8}{'alive%':>8}  flags"]
    for r in rows:
        kp = 100.0 * r["killed"] / r["entered"] if r["entered"] else 0.0
        ap = 100.0 * r["passed"] / total if total else 0.0
        out.append(f"{r['stage']:<24}{r['entered']:>9}{r['killed']:>8}{r['passed']:>8}{kp:>7.1f}%{ap:>7.1f}%  "
                   + " ".join(r["flags"]))
        if examples and examples.get(r["stage"]):
            out.append(f"{'':<24}  e.g. {', '.join(map(str, examples[r['stage']]))}")
    final = rows[-1]["passed"] if rows else total
    out.append(f"{total} candidates in, {final} out")
    return "\n".join(out)


def load_jsonl(path):
    log, seen_order = [], []
    for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        if "died_at" not in r:
            raise ValueError(f"line {i}: no died_at")
        d = r["died_at"]
        log.append((r.get("id", i), d, r.get("error")))
        if d is not None and d not in seen_order:
            seen_order.append(d)
    return log, seen_order


# ---------------------------------------------------------------- selftest
def _selftest() -> int:
    import tempfile
    fails = 0

    def check(name, cond):
        nonlocal fails
        print(("PASS " if cond else "FAIL ") + name)
        fails += 0 if cond else 1

    f = Funnel()

    @f.stage("even")
    def _even(x):
        return x % 2 == 0

    @f.stage("big")
    def _big(x):
        return x >= 50

    @f.stage("not_div7")
    def _nd7(x):
        return 10 // (x % 7) >= 0          # raises on multiples of 7

    @f.stage("positive")
    def _pos(x):
        return x >= 0

    out = f.run(range(100))
    rows = {r["stage"]: r for r in f.counts()}
    check("first stage kills the 50 odds", rows["even"]["killed"] == 50 and rows["even"]["entered"] == 100)
    check("second stage sees only survivors (50) and kills 25", rows["big"]["entered"] == 50
          and rows["big"]["killed"] == 25)
    # evens 50..98 = 25; multiples of 7 among them: 56, 70, 84, 98 -> 4
    check("a raising stage counts its errors as deaths", rows["not_div7"]["killed"] == 4
          and rows["not_div7"]["errors"] == 4 and "ERRORS 4" in rows["not_div7"]["flags"])
    check("a stage that kills nothing is DEAD", "DEAD" in rows["positive"]["flags"])
    check("biggest killer is the BOTTLENECK", "BOTTLENECK" in rows["even"]["flags"])
    check("survivors returned == last stage passed", len(out) == 21 == rows["positive"]["passed"])
    g = Funnel()
    g.stage("all")(lambda x: True)
    g.stage("none")(lambda x: False)
    g.run(range(5))
    check("a stage that kills everything is a WALL", "WALL" in g.counts()[1]["flags"])
    tmp = Path(tempfile.mkdtemp(prefix="funnel_st_"))
    try:
        p = tmp / "f.jsonl"
        f.to_jsonl(p)
        log, order = load_jsonl(p)
        rows2 = summarize(log, ["even", "big", "not_div7", "positive"])
        check("jsonl round trip gives the same table", [r["killed"] for r in rows2] == [50, 25, 4, 0])
        try:
            summarize(log, ["even", "big"])
            check("a log naming an unknown stage is refused", False)
        except ValueError:
            check("a log naming an unknown stage is refused", True)
        check("table text carries examples and totals", "100 candidates in, 21 out" in f.table()
              and "e.g." in f.table())
    finally:
        for q in tmp.glob("*"):
            q.unlink()
        tmp.rmdir()
    print("selftest:", "ALL PASS" if not fails else f"{fails} FAILED")
    return 0 if not fails else 1


def main(argv) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    if argv[0] == "--selftest":
        return _selftest()
    try:
        log, order = load_jsonl(argv[0])
        if "--stages" in argv:
            order = argv[argv.index("--stages") + 1].split(",")
        rows = summarize(log, order)
    except (ValueError, OSError, IndexError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(format_table(rows, len(log)))
    return 1 if any("WALL" in r["flags"] for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
