"""A made-up table with planted answers, to certify lab.py: tokens per byte, the cost ledger, cache misses."""
import json
import pickle
import random
import subprocess
import sys
from pathlib import Path

here = Path(__file__).parent
random.seed(7)
reqs, items, size, t = [], [], 50000, 1_000_000.0
for i in range(3000):
    out, think = random.randint(50, 900), random.randint(0, 400)
    reqs.append({"mid": f"m{i}", "fresh": True, "model": "claude-opus-5-5", "effort": "high", "ts": t, "out": out, "think": think,
                 "inp": 2, "cr": size - 2, "cw": 0, "cw1h": 0, "version": "2.1.300"})
    tool, user = random.choice([0, 0, 800, 4000, 20000]), random.choice([0, 0, 0, 300])
    items.append((i + 1, "tool", "Bash", tool, True, None))
    items.append((i + 1, "user", "text", user, True, None))
    size += (out - think) + think + round(0.30 * tool) + round(0.25 * user) + 37 + random.randint(-3, 3)
    t += 20
# planted: request 1500 arrives 2 hours later and finds no cache; request 2000 changes model
reqs[1500]["ts"] = reqs[1499]["ts"] + 7200
for r in reqs[1500:]:
    r["ts"] += 7200
reqs[1500].update(cr=0, cw=reqs[1500]["cr"], cw1h=reqs[1500]["cr"])
for r in reqs[2000:]:
    r["model"] = "claude-sonnet-5-5"
reqs[2000].update(cr=0, cw=reqs[2000]["cr"], cw1h=reqs[2000]["cr"])
table = [{"file": "f", "where": "main", "project": "p", "agent": None, "requests": reqs, "items": items, "boundaries": []}]
(here / "fake.pkl").write_bytes(pickle.dumps(table))
done = subprocess.run([sys.executable, "-B", str(here / "lab.py"), str(here / "fake.pkl"), str(here / "fake.json")], capture_output=True, text=True, encoding="utf-8")
print(done.stderr[-1200:])
got = json.loads((here / "fake.json").read_text(encoding="utf-8"))
fit = got["E4 fit, all models"]["tokens per unit"]
want_units = sum(r["inp"] + 0.05 * r["cr"] + 2.0 * r["cw1h"] + 5.0 * r["out"] for r in reqs)
miss = got["E2 cache misses (n, tokens re-sent, units lost, % of all units)"]
p1500 = reqs[1499]["inp"] + reqs[1499]["cr"] + reqs[1499]["cw"]
p2000 = reqs[1999]["inp"] + reqs[1999]["cr"] + reqs[1999]["cw"]
checks = {
    "visible output coefficient 1.00": abs(fit["visible output tokens"] - 1) < 0.02,
    "thinking coefficient 1.00": abs(fit["thinking tokens"] - 1) < 0.02,
    "tool bytes coefficient 0.30": abs(fit["tool result bytes"] - 0.30) < 0.005,
    "user bytes coefficient 0.25": abs(fit["user text bytes"] - 0.25) < 0.01,
    "constant 37": abs(fit["per request (constant)"] - 37) < 2,
    "units total": got["E1 units total"] == round(want_units),
    "idle miss found, right size": miss.get("main | idle past the cache lifetime", [0, 0])[:2] == [1, p1500],
    "idle miss units": miss.get("main | idle past the cache lifetime", [0, 0, 0])[2] == round(p1500 * (2.0 - 0.05)),
    "model change found, right size": miss.get("main | model changed", [0, 0])[:2] == [1, p2000],
    "no other miss": len(miss) == 2,
    "idle return bucket": list(got["E3 idle returns, main sessions, by prompt size"]) == ["200k and over" if reqs[1500]["cw"] >= 200000 else "100k to 200k" if reqs[1500]["cw"] >= 100000 else "under 100k"],
}
for name, ok in checks.items():
    print("ok  " if ok else "BAD ", name)
print("fit:", {k: v for k, v in fit.items() if v}, "r2", got["E4 fit, all models"]["r2"])
print("CERTIFIED" if all(checks.values()) else "WRONG")
