"""trap - plant trap rows in a COPY of a CSV dataset and later prove whether an output was derived from that copy
(backs the trap-street skill).

Mapmakers draw a fake "trap street" so a copied map gives itself away. Here: `plant` copies a CSV and inserts k trap
rows - each cloned from a real row (seeded), its key column replaced by a fake pronounceable name that does not occur
in the data, its numeric columns nudged to values that occur nowhere else - and writes a sealed traps.json (trap
keys, values, positions, per-column trap sums, sha256 of both files). Hand the trapped copy to the subagent, job or
peer. `detect` then reads any output:
  row-level   which trap keys / trap values appear in the output -> DERIVED (it used the trapped copy) or NOT-FOUND
  aggregate   --reported col=value with --original data.csv: INCLUDES-TRAPS (reported = original total + trap sum),
              EXCLUDES-TRAPS (reported = original total: computed from other data, or a cached answer), NEITHER
The original file is never modified.

    python trap.py plant --in prices.csv --out prices_for_agent.csv --traps traps.json --key symbol --k 3 --seed 7
    python trap.py detect --traps traps.json agent_report.md
    python trap.py detect --traps traps.json --original prices.csv --reported volume=1234567
    python trap.py --selftest
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import random
import re
import sys
import tempfile
from pathlib import Path

SYL_C, SYL_V = "bdfgklmnprstvz", "aeiou"


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _num(s: str) -> float | None:
    try:
        return float(s)
    except (TypeError, ValueError):
        return None


def _fake(rng: random.Random, like: str, taken: set[str]) -> str:
    while True:
        w = "".join(rng.choice(SYL_C) + rng.choice(SYL_V) for _ in range(max(2, (len(like) + 1) // 2)))
        w = w[:max(4, len(like) + 1)]
        w = w.upper() if like.isupper() else (w.capitalize() if like[:1].isupper() else w)
        if w.lower() not in taken:
            return w


def _nudge(rng: random.Random, s: str, seen: set[str]) -> str:
    """A value 0.3-3% away from s, same decimals, never one already in the column."""
    dec = len(s.split(".")[1]) if "." in s else 0
    v = _num(s)
    while True:
        nv = v * (1 + rng.uniform(0.003, 0.03)) + (10 ** -dec) * rng.randint(1, 9)
        ns = f"{nv:.{dec}f}"
        if ns not in seen:
            return ns


def plant(src: Path, out: Path, traps: Path, key: str, k: int = 3, seed: int = 0) -> dict:
    text = src.read_text(encoding="utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows or key not in rows[0]:
        raise ValueError(f"key column {key!r} not found")
    cols = list(rows[0].keys())
    numeric = [c for c in cols if c != key and all(_num(r[c]) is not None for r in rows)]
    rng = random.Random(seed)
    taken = {r[key].lower() for r in rows}
    seen_vals = {c: {r[c] for r in rows} for c in numeric}
    made, sums = [], {c: 0.0 for c in numeric}
    for _ in range(k):
        tpl = dict(rng.choice(rows))
        tpl[key] = _fake(rng, tpl[key], taken)
        taken.add(tpl[key].lower())
        for c in numeric:
            ns = _nudge(rng, tpl[c], seen_vals[c])
            seen_vals[c].add(ns)
            tpl[c] = ns
            sums[c] += float(ns)
        made.append(tpl)
    allrows = list(rows)
    positions = []
    for t in made:
        pos = rng.randint(1, len(allrows))
        allrows.insert(pos, t)
    positions = [allrows.index(t) for t in made]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
    w.writeheader()
    w.writerows(allrows)
    out.write_text(buf.getvalue(), encoding="utf-8", newline="\n")
    seal = {"source": src.name, "source_sha256": _sha(src), "trapped_sha256": _sha(out), "key": key,
            "traps": [{"row": p, "key": t[key], "values": {c: t[c] for c in numeric}} for p, t in zip(positions, made)],
            "trap_sums": {c: round(v, 12) for c, v in sums.items()}}
    traps.write_text(json.dumps(seal, indent=2) + "\n", encoding="utf-8", newline="\n")
    return seal


def detect_rows(seal: dict, text: str) -> list[tuple[str, str]]:
    hits = []
    for t in seal["traps"]:
        if re.search(rf"(?<![\w]){re.escape(t['key'])}(?![\w])", text, re.I):
            hits.append(("key", t["key"]))
        for c, v in t["values"].items():
            if re.search(rf"(?<![\d.]){re.escape(v)}(?![\d])", text):
                hits.append((c, v))
    return hits


def detect_total(seal: dict, original: Path, col: str, reported: float, tol: float = 1e-6) -> str:
    rows = list(csv.DictReader(io.StringIO(original.read_text(encoding="utf-8-sig"))))
    base = sum(float(r[col]) for r in rows)
    trap = seal["trap_sums"][col]
    scale = max(1.0, abs(base))
    if abs(reported - (base + trap)) <= tol * scale:
        return "INCLUDES-TRAPS"
    if abs(reported - base) <= tol * scale:
        return "EXCLUDES-TRAPS"
    return "NEITHER"


def _selftest() -> bool:
    ok = True

    def t(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        src = d / "px.csv"
        src.write_text("symbol,close,volume\nAAPL,182.31,1000\nMSFT,410.05,2000\nNVDA,121.77,3000\n"
                       "AMZN,186.40,1500\nTSLA,251.12,2500\n", encoding="utf-8")
        before = _sha(src)
        out, tr = d / "trapped.csv", d / "traps.json"
        seal = plant(src, out, tr, "symbol", k=3, seed=7)
        rows = list(csv.DictReader(io.StringIO(out.read_text(encoding="utf-8"))))
        keys = [x["key"] for x in seal["traps"]]
        t("original untouched", _sha(src) == before)
        t("3 trap rows added", len(rows) == 8)
        t("trap keys are new, upper-case like the data, at the sealed rows",
          all(k.isupper() and k not in ("AAPL", "MSFT", "NVDA", "AMZN", "TSLA") for k in keys)
          and [rows[x["row"]]["symbol"] for x in seal["traps"]] == keys)
        vals = [x["values"]["close"] for x in seal["traps"]]
        t("trap values occur nowhere in the original", not any(v in src.read_text() for v in vals))
        t("same seed -> same traps", plant(src, d / "o2.csv", d / "t2.json", "symbol", 3, 7)["traps"] == seal["traps"])
        report = f"Top movers: {keys[1]} +4.1%, NVDA +2%.\n"
        t("report naming a trap key -> DERIVED", detect_rows(seal, report) == [("key", keys[1])])
        t("report from other data -> NOT-FOUND", detect_rows(seal, "Top movers: NVDA +2%, AAPL -1%.\n") == [])
        t("trap value found even without the key", ("close", vals[0]) in detect_rows(seal, f"high was {vals[0]}\n"))
        t("a longer number containing the value is not a hit", detect_rows(seal, f"id 9{vals[0]}9\n") == [])
        full = sum(float(r["volume"]) for r in rows)
        t("total from the trapped copy -> INCLUDES-TRAPS", detect_total(seal, src, "volume", full) == "INCLUDES-TRAPS")
        t("total from the clean original -> EXCLUDES-TRAPS", detect_total(seal, src, "volume", 10000.0) ==
          "EXCLUDES-TRAPS")
        t("anything else -> NEITHER", detect_total(seal, src, "volume", 12345.0) == "NEITHER")
        first = _fake(random.Random(3), "ABCD", set())
        t("fake name skips a name already in the data", _fake(random.Random(3), "ABCD", {first.lower()}) != first)
        firstv = _nudge(random.Random(3), "100.00", set())
        t("trap value skips a value already in the column", _nudge(random.Random(3), "100.00", {firstv}) != firstv)
        try:
            plant(src, d / "x.csv", d / "x.json", "ticker")
            t("unknown key column refused", False)
        except ValueError:
            t("unknown key column refused", True)
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    opt = lambda k, d=None: argv[argv.index(k) + 1] if k in argv else d  # noqa: E731
    if argv[0] == "plant":
        s = plant(Path(opt("--in")), Path(opt("--out")), Path(opt("--traps")), opt("--key"), int(opt("--k", 3)),
                  int(opt("--seed", 0)))
        print(f"planted {len(s['traps'])} trap rows into {opt('--out')}; seal in {opt('--traps')} (keep it private)")
        return 0
    if argv[0] == "detect":
        seal = json.loads(Path(opt("--traps")).read_text(encoding="utf-8"))
        rc = 0
        if "--reported" in argv:
            col, val = opt("--reported").split("=", 1)
            v = detect_total(seal, Path(opt("--original")), col, float(val), float(opt("--tol", 1e-6)))
            print(f"aggregate {col}: {v}")
            rc = 0 if v == "INCLUDES-TRAPS" else 1
        files = [a for i, a in enumerate(argv[1:], 1) if not a.startswith("--") and not argv[i - 1].startswith("--")]
        for f in files:
            hits = detect_rows(seal, Path(f).read_text(encoding="utf-8", errors="replace"))
            print(f"{f}: {'DERIVED' if hits else 'NOT-FOUND'} {hits}")
            rc |= 0 if hits else 1
        return rc
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")
    sys.exit(main(sys.argv[1:]))
