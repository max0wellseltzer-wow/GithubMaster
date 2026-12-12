"""Unblind and score the pilot as pre-registered. Prints totals; writes pilot/RESULT.md."""
import collections as C, json, math, pathlib

HERE = pathlib.Path(__file__).resolve().parent
P = HERE / "pilot"
items = json.loads((P / "key_hidden.json").read_text(encoding="utf8"))


def load(pre):
    V = {}
    for f in P.glob(f"{pre}_*.jsonl"):
        for l in f.read_text(encoding="utf8").splitlines():
            if l.strip():
                d = json.loads(l)
                V[d["id"]] = d
    return V


J1, J2 = load("v1"), load("v2")
print("verdicts", len(J1), len(J2))


def passes(i):
    a, b = J1.get(i), J2.get(i)
    if not a or not b or a["verdict"] != "KEEP" or b["verdict"] != "KEEP" or a.get("generic") or b.get("generic"):
        return False
    return (a.get("useful", 0) >= 2 and b.get("useful", 0) >= 2) or a.get("fascinating", 0) >= 3 or b.get("fascinating", 0) >= 3


def fisher(a, b, c, d):
    def p(x):
        return math.comb(a + b, x) * math.comb(c + d, a + c - x) / math.comb(a + b + c + d, a + c)
    obs = p(a)
    return sum(p(x) for x in range(max(0, a + c - c - d), min(a + b, a + c) + 1) if p(x) <= obs + 1e-12)


out = []
rows = {}
for arm in "AB":
    g = [x for x in items if x["arm"] == arm]
    ids = [x["bid"] for x in g]
    n, k = len(g), sum(passes(i) for i in ids)
    rows[arm] = (k, n - k)
    mean = lambda J, f: round(sum(J[i].get(f, 0) for i in ids if i in J) / max(1, len(ids)), 2)
    dup = sum(J1.get(i, {}).get("verdict") == "DUPLICATE" or J2.get(i, {}).get("verdict") == "DUPLICATE" for i in ids)
    gen = sum(bool(J1.get(i, {}).get("generic") or J2.get(i, {}).get("generic")) for i in ids)
    fas = C.Counter(max(J1.get(i, {}).get("fascinating", 0), J2.get(i, {}).get("fascinating", 0)) for i in ids)
    out.append(f"arm {arm}: n {n} pass {k} ({k / n:.0%}) | dup by either {dup} | generic by either {gen} | useful J1 {mean(J1, 'useful')} J2 {mean(J2, 'useful')} | fascinating J1 {mean(J1, 'fascinating')} J2 {mean(J2, 'fascinating')} | best fascinating {sorted(fas.items())}")
out.append(f"Fisher two-sided p = {fisher(rows['B'][0], rows['B'][1], rows['A'][0], rows['A'][1]):.5f}")
agree = sum(J1[i]["verdict"] == J2[i]["verdict"] for i in J1 if i in J2)
ua = [(J1[i].get("useful", 0) >= 2) == (J2[i].get("useful", 0) >= 2) for i in J1 if i in J2]
out.append(f"judge agreement: verdict {agree}/{len(J1)}, useful>=2 {sum(ua)}/{len(ua)}")
out.append("per reactor (description only):")
by = C.defaultdict(list)
for x in items:
    by[x["reactor"]].append(passes(x["bid"]))
for r, v in sorted(by.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
    out.append(f"  {r}: {sum(v)}/{len(v)}")
top = sorted(items, key=lambda x: -(J1.get(x["bid"], {}).get("fascinating", 0) + J2.get(x["bid"], {}).get("fascinating", 0)))[:12]
out.append("most fascinating: " + ", ".join(f"{x['name']}[{x['arm']}]" for x in top))
out.append("sample B passes: " + ", ".join(x["name"] for x in items if x["arm"] == "B" and passes(x["bid"]))[:600])
(P / "RESULT.md").write_text("# Pilot result\n\n" + "\n".join(out) + "\n", encoding="utf8", newline="\n")
print("\n".join(out))
