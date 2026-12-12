"""fork_audit - after the run, compare what was PRE-REGISTERED with what was actually EXECUTED (backs fork-audit).

pre-register fixes the plan before the data. This reads the frozen plan and the record of what ran, and lists every
fork in the garden of forking paths: a changed data window, an added or dropped filter, extra variants, a different
metric or hypothesis, a loosened alpha, a changed stopping rule, interim looks (peeking) before a fixed-n stop,
fields the run never reported, and fields the plan never registered. Each deviation carries a direction and whether
the run disclosed it. Verdict: CLEAN / DISCLOSED DEVIATIONS / UNDISCLOSED FORKS.

Inputs are JSON (flat, or with a nested "config"/"params"/"plan" dict) or markdown/receipt text with `key: value`
lines (bullets and **bold** allowed) or `## Key` headings followed by a value line. Disclosure: the executed record's
`disclosed` / `deviations` field naming the fields it admits changing (list, or comma-separated text).
Pure stdlib.

    python fork_audit.py PREREG.md run_receipt.json
    python fork_audit.py --selftest
"""
from __future__ import annotations

import json
import random
import re
import sys
from pathlib import Path

ALIASES = {"window": "data_window", "sample": "data_window", "period": "data_window", "date_range": "data_window",
           "data": "data_window", "stop": "stopping_rule", "stopping": "stopping_rule", "stop_rule": "stopping_rule",
           "significance": "alpha", "significance_level": "alpha", "filter": "filters", "variant": "variants",
           "configs": "variants", "h1": "hypothesis", "primary_metric": "metric", "statistic": "metric",
           "peeks": "interim_looks", "looks": "interim_looks", "interim_analyses": "interim_looks",
           "deviation": "deviations", "disclosures": "disclosed", "assets": "universe"}
LIST_FIELDS = {"filters", "variants", "universe"}
META = {"disclosed", "deviations", "interim_looks", "notes", "run_status", "result", "results", "sha256", "date"}
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _key(k: str) -> str:
    k = re.sub(r"[^a-z0-9]+", "_", k.strip().lower()).strip("_")
    return ALIASES.get(k, k)


def parse_spec(text_or_obj) -> dict:
    """JSON text/dict or markdown/receipt text -> {canonical_field: value}."""
    obj = text_or_obj
    if isinstance(obj, str):
        s = obj.strip()
        if s.startswith("{"):
            obj = json.loads(s)
        else:
            out, pending = {}, None
            for line in s.splitlines():
                ln = line.strip()
                if not ln:
                    continue
                h = re.match(r"#{1,6}\s+(.+)$", ln)
                if h:
                    pending = _key(h.group(1))
                    continue
                m = re.match(r"^(?:[-*+]\s+)?(?:\*\*)?([A-Za-z][\w /-]{0,40}?)(?:\*\*)?\s*:\s*(?:\*\*)?\s*(.+)$", ln)
                if m:
                    out[_key(m.group(1))] = m.group(2).strip().strip("*").strip()
                    pending = None
                elif pending:
                    out[pending] = ln.lstrip("-*+ ").strip()
                    pending = None
            obj = out
    if not isinstance(obj, dict):
        raise ValueError("a spec must be a JSON object or key: value text")
    flat = {}
    for k, v in obj.items():
        if isinstance(v, dict) and _key(k) in ("config", "params", "plan", "analysis", "spec"):
            flat.update({_key(a): b for a, b in v.items()})
        else:
            flat[_key(k)] = v
    return flat


def _as_list(v) -> list:
    if v is None:
        return []
    if isinstance(v, (list, tuple, set)):
        items = v
    else:
        s = str(v).strip()
        if s.lower() in ("", "none", "no", "n/a", "-", "[]"):
            return []
        items = re.split(r"[;,]|\band\b", s)
    return sorted({" ".join(str(x).lower().split()) for x in items if str(x).strip()})


def _num(v):
    try:
        return float(str(v).strip().rstrip("%")) / (100 if str(v).strip().endswith("%") else 1)
    except ValueError:
        return None


def _window_dir(a, b) -> str:
    da, db = DATE.findall(str(a)), DATE.findall(str(b))
    if len(da) != 2 or len(db) != 2:
        return f"changed: {a!r} -> {b!r}"
    parts = []
    if db[0] > da[0]:
        parts.append(f"start moved later {da[0]} -> {db[0]}")
    elif db[0] < da[0]:
        parts.append(f"start moved earlier {da[0]} -> {db[0]}")
    if db[1] < da[1]:
        parts.append(f"end moved earlier {da[1]} -> {db[1]}")
    elif db[1] > da[1]:
        parts.append(f"end moved later {da[1]} -> {db[1]}")
    shrink = db[0] >= da[0] and db[1] <= da[1]
    grow = db[0] <= da[0] and db[1] >= da[1]
    return ("shortened: " if shrink else "extended: " if grow else "shifted: ") + "; ".join(parts)


def _no_interim(stop: str) -> bool:
    s = str(stop).lower()
    return not re.search(r"interim|sequential|sprt|look|peek|early stop|group sequential", s)


def audit(prereg, executed) -> dict:
    pre, ex = parse_spec(prereg), parse_spec(executed)
    plan = {k: v for k, v in pre.items() if k not in META}
    if not plan:
        raise ValueError("the pre-registration has no fields")
    disclosed = set(_key(x) for x in _as_list(ex.get("disclosed")) + _as_list(ex.get("deviations")))
    devs = []

    def add(field, kind, direction):
        devs.append({"field": field, "kind": kind, "direction": direction, "disclosed": field in disclosed})
    for f in sorted(set(plan) | {k for k in ex if k not in META}):
        a, b = plan.get(f), ex.get(f)
        if f not in ex:
            add(f, "not reported", f"registered {a!r}; the run does not say what it used")
        elif f not in plan:
            add(f, "unregistered", f"run used {b!r}; the plan never fixed it")
        elif f in LIST_FIELDS:
            la, lb = _as_list(a), _as_list(b)
            added, dropped = [x for x in lb if x not in la], [x for x in la if x not in lb]
            if added or dropped:
                d = "; ".join(x for x in (f"added {added}" if added else "", f"dropped {dropped}" if dropped else "") if x)
                if f == "variants" and len(lb) > len(la):
                    d += f" (more variants {len(la)} -> {len(lb)}: multiplicity rises)"
                add(f, "changed", d)
        elif f == "alpha" and _num(a) is not None and _num(b) is not None:
            if _num(b) != _num(a):
                add(f, "changed", ("loosened " if _num(b) > _num(a) else "tightened ") + f"{a} -> {b}")
        elif f == "data_window":
            if " ".join(str(a).split()).lower() != " ".join(str(b).split()).lower():
                add(f, "changed", _window_dir(a, b))
        elif " ".join(str(a).split()).lower() != " ".join(str(b).split()).lower():
            add(f, "changed", f"{a!r} -> {b!r}")
    looks = _num(ex.get("interim_looks", 0)) or 0
    planned_looks = _num(pre.get("interim_looks", 0)) or 0
    if looks > planned_looks and _no_interim(pre.get("stopping_rule", "")):
        devs.append({"field": "stopping_rule", "kind": "peeked",
                     "direction": f"{int(looks)} interim look(s) before a stop that allowed {int(planned_looks)}",
                     "disclosed": "stopping_rule" in disclosed or "interim_looks" in disclosed})
    verdict = ("CLEAN" if not devs else "DISCLOSED DEVIATIONS" if all(d["disclosed"] for d in devs)
               else "UNDISCLOSED FORKS")
    return {"verdict": verdict, "deviations": devs, "undisclosed": [d for d in devs if not d["disclosed"]]}


def render(res: dict) -> str:
    out = [f"fork-audit: {res['verdict']} ({len(res['deviations'])} deviation(s), {len(res['undisclosed'])} undisclosed)"]
    for d in res["deviations"]:
        out.append(f"  [{'disclosed' if d['disclosed'] else 'UNDISCLOSED'}] {d['field']}: {d['kind']} - {d['direction']}")
    return "\n".join(out)


def _selftest() -> bool:
    rng = random.Random("fork-audit/selftest")
    ok = {}
    plan = {"hypothesis": "trend filter lowers max drawdown vs buy-and-hold", "metric": "max drawdown",
            "data_window": "2018-01-01..2024-12-31", "universe": "BTC, ETH, SOL", "filters": "volume > 1M",
            "variants": "sma50, sma100, sma200", "stopping_rule": "fixed n: score once at 2024-12-31", "alpha": 0.05}
    try:
        ok["the plan run exactly as registered is CLEAN"] = audit(plan, dict(plan))["verdict"] == "CLEAN"
        forked = dict(plan, data_window="2020-01-01..2024-12-31", filters="volume > 1M, price > 5",
                      variants="sma20, sma50, sma100, sma150, sma200, ema50, ema100", metric="Sharpe ratio",
                      alpha="0.10", interim_looks=4)
        r = audit(plan, forked)
        by = {(d["field"], d["kind"]): d for d in r["deviations"]}
        ok["planted forks are all found with their direction (window shortened, filter added, 3->7 variants, "
           "metric changed, alpha loosened, peeked)"] = (
            by[("data_window", "changed")]["direction"].startswith("shortened: start moved later 2018-01-01")
            and "added ['price > 5']" in by[("filters", "changed")]["direction"]
            and "more variants 3 -> 7" in by[("variants", "changed")]["direction"]
            and ("metric", "changed") in by and by[("alpha", "changed")]["direction"].startswith("loosened")
            and by[("stopping_rule", "peeked")]["direction"].startswith("4 interim")
            and r["verdict"] == "UNDISCLOSED FORKS" and len(r["deviations"]) == 6)
        part = audit(plan, dict(forked, disclosed="data_window, filters"))
        full = audit(plan, dict(forked, disclosed=["data_window", "filters", "variants", "metric", "alpha",
                                                   "interim_looks"]))
        ok["disclosure: a partial disclosure stays UNDISCLOSED FORKS (4 left); full disclosure -> DISCLOSED DEVIATIONS"] = (
            part["verdict"] == "UNDISCLOSED FORKS" and len(part["undisclosed"]) == 4
            and full["verdict"] == "DISCLOSED DEVIATIONS")
        seq = audit(dict(plan, stopping_rule="SPRT sequential test, up to 5 interim looks", interim_looks=5),
                    dict(plan, stopping_rule="SPRT sequential test, up to 5 interim looks", interim_looks=3))
        ok["interim looks the plan allowed are not peeking"] = seq["verdict"] == "CLEAN"
        md = ("# Pre-registration\n- **Hypothesis**: trend filter lowers max drawdown vs buy-and-hold\n"
              "- **Metric**: max drawdown\n- Window: 2018-01-01..2024-12-31\n## Universe\nBTC, ETH, SOL\n"
              "Filters: volume > 1M\nVariants: sma50, sma100, sma200\n"
              "Stopping rule: fixed n: score once at 2024-12-31\nSignificance: 0.05\n")
        ok["markdown pre-reg parses to the same plan as JSON (aliases, bold, bullets, headings)"] = (
            audit(md, plan)["verdict"] == "CLEAN" and audit(md, forked)["deviations"] == r["deviations"])
        rec = dict(forked, extra_cost_model="10bp")
        del rec["universe"]
        items = list(rec.items())
        rng.shuffle(items)
        r2 = audit(plan, dict(items))
        k2 = {(d["field"], d["kind"]) for d in r2["deviations"]}
        ok["fields the run never reported / never registered are forks too; key order is irrelevant"] = (
            ("universe", "not reported") in k2 and ("extra_cost_model", "unregistered") in k2
            and audit(plan, dict(items)) == r2)
        bad = 0
        for p, e in (({}, plan), ("just prose with no fields at all", plan), ([1, 2], plan)):
            try:
                audit(p, e)
            except ValueError:
                bad += 1
        weird = audit(plan, dict(plan, data_window="since the 2020 halving"))
        ok["planted bad input: empty / fieldless / non-object plans are rejected; an unparseable window is still "
           "reported as a change"] = (bad == 3 and weird["deviations"][0]["direction"].startswith("changed:"))
    except Exception as e:
        ok[f"selftest crashed: {type(e).__name__}: {e}"] = False
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if len(argv) < 2:
        print(__doc__)
        return 2
    res = audit(Path(argv[0]).read_text(encoding="utf-8"), Path(argv[1]).read_text(encoding="utf-8"))
    print(json.dumps(res, indent=1) if "--json" in argv else render(res))
    return 0 if res["verdict"] != "UNDISCLOSED FORKS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
