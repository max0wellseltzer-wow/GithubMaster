"""personaGHM.py: a character sheet for each bench arm, as traits against the field. Reads only. No session, no tokens.

    python -B workshop/bench/personaGHM.py                       sheets of the arms with 10+ sessions, all models
    python -B workshop/bench/personaGHM.py bare frugal           only these arms
    python -B workshop/bench/personaGHM.py --model haiku --min 5 --sheet recall    narrow the rows; fewer runs allowed
    python -B workshop/bench/personaGHM.py --usage FILE          read another usage file (the selftest does)
    python -B workshop/bench/personaGHM.py --selftest

Reads: workshop/bench/usage.txt through armsGHM.load and armsGHM.whole_sessions (a session is one draw, cost = lead
plus helpers). Writes: nothing.
Per arm, the mean per session of: turns, tool_calls, out (output tokens), thinking, wall_s, cost, rereads, denials,
subagents, plus the share of RIGHT among rows with a verdict and the share of Read/Grep/Glob calls among the tools.
A trait is a place in the field: the arm's percentile among the arms that pass --min. At or above 80 the high word is
said, at or below 20 the low word; between, nothing (an arm is not described by its middle).
  tool_calls busy/sparing   wall_s slow/fast   out wordy/terse   thinking brooding/blunt   cost pricey/thrifty
  subagents delegating/solo   rereads rereader/trusting   denials scolded/clean   look-share reader/doer
  right accurate/unreliable   turns long-winded/brisk
"Cautious" is not a field: it is said when an arm is both rereader and accurate (it checks and it is right), and
"reckless" when it is trusting and unreliable. Traits describe the sessions run, on the exams and models run, not the
preset in the abstract; with few arms in the field a percentile is coarse. It says what the arm did, never why.
"""
import argparse
import statistics
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import armsGHM

FIELDS = ("turns", "tool_calls", "out", "thinking", "wall_s", "cost", "rereads", "denials", "subagents")
WORDS = {"tool_calls": ("busy", "sparing"), "wall_s": ("slow", "fast"), "out": ("wordy", "terse"),
         "thinking": ("brooding", "blunt"), "cost": ("pricey", "thrifty"), "subagents": ("delegating", "solo"),
         "rereads": ("rereader", "trusting"), "denials": ("scolded", "clean"), "looks": ("reader", "doer"),
         "right": ("accurate", "unreliable"), "turns": ("long-winded", "brisk")}
LOOKS = ("Read", "Grep", "Glob")


def persona_num(row: dict, field: str) -> float:
    """One row's value for a field; a missing or odd one counts 0 (as armsGHM does for rereads)."""
    if field == "cost":
        return armsGHM.cost(row)
    v = row.get(field)
    return float(v) if isinstance(v, (int, float)) else 0.0


def persona_means(rows: list[dict]) -> dict:
    """Per-arm means over whole sessions, keyed (arm, model)."""
    groups = defaultdict(list)
    for r in armsGHM.whole_sessions(rows):
        groups[(r["arm"], r.get("model", "?"))].append(r)
    out = {}
    for key, rs in groups.items():
        m = {f: statistics.fmean(persona_num(r, f) for r in rs) for f in FIELDS}
        graded = [r for r in rs if r.get("verdict")]
        m["right"] = sum(r["verdict"] == "RIGHT" for r in graded) / len(graded) if graded else None
        calls = sum(sum((r.get("tools") or {}).values()) for r in rs)
        looks = sum(sum(n for t, n in (r.get("tools") or {}).items() if t in LOOKS) for r in rs)
        m["looks"] = looks / calls if calls else None
        m["n"] = len(rs)
        out[key] = m
    return out


def persona_rank(values: list, mine: float) -> float:
    """Percentile of mine among values: share strictly below plus half the ties, 0-100."""
    below = sum(v < mine for v in values) + 0.5 * (sum(v == mine for v in values) - 1)
    return 100.0 * below / max(1, len(values) - 1)


def persona_sheets(rows: list[dict], model: str = "", sheet: str = "", minn: int = 10, only: list | None = None) -> list[dict]:
    """The field and each arm's sheet: {arm, model, n, means, pct, traits}. The field is every (arm, model) with minn+ sessions."""
    rows = [r for r in rows if (not model or r.get("model") == model) and sheet in str(r.get("sheet"))]
    means = {k: m for k, m in persona_means(rows).items() if m["n"] >= minn}
    out = []
    for (arm, mod), m in sorted(means.items()):
        if only and arm not in only:
            continue
        pct, traits = {}, []
        for f in WORDS:
            vals = [x[f] for x in means.values() if x[f] is not None]
            if m[f] is None or len(vals) < 3:
                continue
            pct[f] = persona_rank(vals, m[f])
            if pct[f] >= 80:
                traits.append(WORDS[f][0])
            elif pct[f] <= 20:
                traits.append(WORDS[f][1])
        if "rereader" in traits and "accurate" in traits:
            traits.append("cautious")
        if "trusting" in traits and "unreliable" in traits:
            traits.append("reckless")
        out.append({"arm": arm, "model": mod, "n": m["n"], "means": m, "pct": pct, "traits": traits, "field": len(means)})
    return out


def persona_lines(sheets: list[dict]) -> list[str]:
    lines = []
    for s in sheets:
        m = s["means"]
        right = "-" if m["right"] is None else f"{m['right']:.0%}"
        lines.append(f"{s['arm']} ({s['model']}, {s['n']} sessions, field of {s['field']}): "
                     + (", ".join(s["traits"]) or "unremarkable"))
        lines.append(f"  turns {m['turns']:.1f}  tools {m['tool_calls']:.1f}  out {m['out']:.0f}  think {m['thinking']:.0f}  "
                     f"wall {m['wall_s']:.0f}s  cost ${m['cost']:.3f}  rereads {m['rereads']:.2f}  denials {m['denials']:.2f}  "
                     f"helpers {m['subagents']:.2f}  right {right}")
    return lines


def selftest() -> int:
    def row(arm, i, **kw):
        base = {"arm": arm, "model": "m", "sheet": "x.toml 1", "q": f"q{i}", "verdict": "RIGHT", "turns": 3,
                "tool_calls": 3, "tools": {"Bash": 3}, "out": 100, "thinking": 10, "wall_s": 20, "rereads": 1,
                "denials": 0, "subagents": 0, "cost_list_usd": 0.1, "t": f"2026-01-01T00:{i:02d}:00"}
        return {**base, **kw}
    rows = []
    for i in range(4):   # five arms so a percentile means something; each has one extreme trait
        rows.append(row("calm", i))
        rows.append(row("talker", i, out=900))
        rows.append(row("sprinter", i, wall_s=2))
        rows.append(row("boss", i, subagents=3, cost_list_usd=0.9))
        rows.append(row("checker", i, rereads=6, tools={"Read": 3}))
    rows.append(row("tiny", 0))   # under --min: not in the field
    sheets = {s["arm"]: s for s in persona_sheets(rows, minn=4)}
    ok = [("tiny left out", "tiny" not in sheets and len(sheets) == 5),
          ("wordy", "wordy" in sheets["talker"]["traits"]),
          ("fast", "fast" in sheets["sprinter"]["traits"]),
          ("delegating+pricey", {"delegating", "pricey"} <= set(sheets["boss"]["traits"])),
          ("rereader+reader", {"rereader", "reader"} <= set(sheets["checker"]["traits"])),
          ("middle says little", "wordy" not in sheets["calm"]["traits"]),
          ("cautious from rereader and accurate", "cautious" in sheets["checker"]["traits"] or "accurate" not in sheets["checker"]["traits"]),
          ("only filter", [s["arm"] for s in persona_sheets(rows, minn=4, only=["boss"])] == ["boss"]),
          ("line carries the numbers", "out 900" in persona_lines([sheets["talker"]])[1])]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "u.txt"
        import json
        p.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
        ok.append(("reads a usage file", len(persona_sheets(armsGHM.load(p), minn=4)) == 5))
    for name, good in ok:
        print(("ok   " if good else "FAIL ") + name)
    return 0 if all(g for _, g in ok) else 1


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="character sheets of bench arms")
    ap.add_argument("arms", nargs="*")
    ap.add_argument("--model", default="")
    ap.add_argument("--sheet", default="")
    ap.add_argument("--min", type=int, default=10)
    ap.add_argument("--usage", default=str(armsGHM.USAGE))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    print("\n".join(persona_lines(persona_sheets(armsGHM.load(a.usage), a.model, a.sheet, a.min, a.arms))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
