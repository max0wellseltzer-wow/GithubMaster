"""supernova-seed-priors: killed edges become priors for the next candidates.

outcomes.jsonl : {"id": "...", "tags": {"family": "reversion", "horizon": "1d"} or ["reversion", "1d"],
                  "outcome": "KILLED" | "SURVIVED", "cause": "costs"}
candidates.jsonl: {"id": "...", "tags": {...}}

Each tag value gets Beta(1 + survived, 1 + killed). A candidate's prior log-odds = base log-odds plus,
for each of its tags with history, (tag log-odds - base log-odds). Tags never seen add nothing.

python seed_priors.py outcomes.jsonl candidates.jsonl [--json]
python seed_priors.py --selftest
"""
import argparse, json, math, sys, tempfile
from pathlib import Path


def tagset(t):
    if isinstance(t, dict):
        return sorted(f"{k}={v}" for k, v in t.items())
    return sorted(str(x) for x in (t or []))


def read_jsonl(p):
    out = []
    for line in Path(p).read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def logit(p):
    return math.log(p / (1 - p))


def build(outcomes, a0=1.0, b0=1.0):
    stats, causes, deaths = {}, {}, []
    S = K = 0
    for o in outcomes:
        dead = str(o.get("outcome", "")).upper() == "KILLED"
        S += not dead
        K += dead
        ts = tagset(o.get("tags"))
        if dead:
            deaths.append((o.get("id"), set(ts)))
        for t in ts:
            s, k = stats.get(t, (0, 0))
            stats[t] = (s + (not dead), k + dead)
            if dead and o.get("cause"):
                causes.setdefault(t, {}).setdefault(o["cause"], 0)
                causes[t][o["cause"]] += 1
    base = (a0 + S) / (a0 + b0 + S + K)
    return {"stats": stats, "causes": causes, "deaths": deaths, "base": base, "a0": a0, "b0": b0}


def score(model, cand):
    base = model["base"]
    lo = logit(base)
    contrib = []
    ts = tagset(cand.get("tags"))
    for t in ts:
        if t in model["stats"]:
            s, k = model["stats"][t]
            p = (model["a0"] + s) / (model["a0"] + model["b0"] + s + k)
            c = logit(p) - logit(base)
            lo += c
            contrib.append((t, round(c, 3), s, k, model["causes"].get(t, {})))
    retread = [d for d, tags in model["deaths"] if tags == set(ts)]
    p = 1 / (1 + math.exp(-lo))
    contrib.sort(key=lambda x: x[1])
    return {"id": cand.get("id"), "prior_survival": round(p, 4), "contrib": contrib,
            "label": "RE-TREAD" if retread else ("HEAVY-ASH" if p < base / 2 else "SEEDED" if contrib else "VIRGIN"),
            "retread_of": retread}


def rank(outcomes, cands):
    m = build(outcomes)
    rs = sorted((score(m, c) for c in cands), key=lambda r: -r["prior_survival"])
    return m, rs


def render(m, rs):
    out = [f"base survival rate {m['base']:.3f} from {len(m['deaths'])} deaths"]
    for r in rs:
        worst = "; ".join(f"{t} {c:+.2f} ({s}s/{k}k{(' ' + str(cs)) if cs else ''})" for t, c, s, k, cs in r["contrib"][:3])
        out.append(f"{r['prior_survival']:.3f} {r['label']:<9} {r['id']}" + (f"  <- {worst}" if worst else "")
                   + (f"  same tags as killed {r['retread_of']}" if r["retread_of"] else ""))
    return "\n".join(out)


def _selftest():
    ok = True

    def check(name, cond):
        nonlocal ok
        ok &= bool(cond)
        print(("PASS " if cond else "FAIL ") + name)

    outs = [{"id": f"k{i}", "tags": {"family": "reversion", "universe": "smallcap"}, "outcome": "KILLED", "cause": "costs"} for i in range(5)]
    outs += [{"id": "s1", "tags": {"family": "trend", "universe": "crypto"}, "outcome": "SURVIVED"},
             {"id": "s2", "tags": {"family": "trend", "universe": "largecap"}, "outcome": "SURVIVED"},
             {"id": "k9", "tags": {"family": "trend", "universe": "smallcap"}, "outcome": "KILLED", "cause": "costs"}]
    cands = [{"id": "c_rev_small", "tags": {"family": "reversion", "universe": "smallcap"}},
             {"id": "c_trend_crypto", "tags": {"family": "trend", "universe": "crypto"}},
             {"id": "c_new", "tags": {"family": "carry", "universe": "fx"}}]
    m, rs = rank(outs, cands)
    by = {r["id"]: r for r in rs}
    check("candidate sharing killed tags ranks last", rs[-1]["id"] == "c_rev_small")
    check("exact tag set of a kill is RE-TREAD", by["c_rev_small"]["label"] == "RE-TREAD")
    check("trend/crypto beats base rate", by["c_trend_crypto"]["prior_survival"] > m["base"])
    check("unseen tags give the base rate (VIRGIN)", abs(by["c_new"]["prior_survival"] - m["base"]) < 1e-9 and by["c_new"]["label"] == "VIRGIN")
    check("probabilities inside (0,1)", all(0 < r["prior_survival"] < 1 for r in rs))
    check("cause carried into contributions", any(cs.get("costs") for _, _, _, _, cs in by["c_rev_small"]["contrib"]))
    check("list tags equal dict-free tags", tagset(["b", "a"]) == ["a", "b"])
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "o.jsonl"
        p.write_text("\n".join(json.dumps(o) for o in outs) + "\n", encoding="utf-8")
        check("jsonl read", len(read_jsonl(p)) == len(outs))
    return ok


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("outcomes", nargs="?")
    ap.add_argument("candidates", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if _selftest() else 1
    if not (a.outcomes and a.candidates):
        ap.error("outcomes and candidates are required")
    m, rs = rank(read_jsonl(a.outcomes), read_jsonl(a.candidates))
    print(json.dumps(rs, indent=1) if a.json else render(m, rs))
    return 0


if __name__ == "__main__":
    sys.exit(main())
