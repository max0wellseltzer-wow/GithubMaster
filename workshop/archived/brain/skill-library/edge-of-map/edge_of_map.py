"""edge_of_map - read only the edges of the map: the extreme deciles of a series' steps (or of each numeric field of an
item set), tell the story the edges tell (net move, share of all movement, clustering in time, which items own the
edges) and compare it with the story of the central 80 percent (backs the edge-of-map skill).

    python edge_of_map.py <series|items.json|table.csv> [--opt q=0.1] [--json]
    python edge_of_map.py --selftest
"""
from __future__ import annotations

import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]; sys.dont_write_bytecode = True; sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, diff, load_subject, mean, report, run_cli, sd, view  # noqa: E402

KINDS = {"series", "items", "table"}


def split(vals: list, q: float):
    """Index sets (low edge, centre, high edge); each edge holds at least one point."""
    k = max(1, int(round(len(vals) * q)))
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    return set(order[:k]), set(order[k:-k]), set(order[-k:])


def series_view(x: list, q: float):
    st = diff(x)
    if len(st) < 5:
        raise ValueError("edge-of-map needs at least 6 points to have edges and a centre")
    lo, mid, hi = split(st, q)
    edge = sorted(lo | hi)
    net_all, net_edge, net_mid = sum(st), sum(st[i] for i in edge), sum(st[i] for i in mid)
    abs_share = sum(abs(st[i]) for i in edge) / max(1e-12, sum(abs(v) for v in st))
    gaps = [b - a for a, b in zip(edge, edge[1:])]
    expected = len(st) / max(1, len(edge))
    clustered = bool(gaps) and mean(gaps) < 0.5 * expected
    sign = lambda v: "up" if v > 0 else "down" if v < 0 else "flat"
    disagree = sign(net_edge) != sign(net_mid) and sign(net_edge) != "flat"
    f = [{"what": f"low edge {len(lo)} step(s): " + ", ".join(f"t{i + 1} {st[i]:+.3g}" for i in sorted(lo)), "edge": "low"},
         {"what": f"high edge {len(hi)} step(s): " + ", ".join(f"t{i + 1} {st[i]:+.3g}" for i in sorted(hi)), "edge": "high"},
         {"what": f"edges: {len(edge)}/{len(st)} steps carry {abs_share:.0%} of all movement, net {net_edge:+.3g} ({sign(net_edge)})"},
         {"what": f"centre: {len(mid)} steps net {net_mid:+.3g} ({sign(net_mid)}), mean step {mean([st[i] for i in mid]):+.3g}"
          if mid else "centre: empty"},
         {"what": f"edge timing: mean gap {mean(gaps) if gaps else 0:.1f} vs {expected:.1f} if spread evenly -> "
                  + ("CLUSTERED" if clustered else "spread out")}]
    summary = (f"the edges say {sign(net_edge)} ({net_edge:+.3g}), the centre says {sign(net_mid)} ({net_mid:+.3g}); "
               + ("the stories DISAGREE" if disagree else "same story") + f"; net total {net_all:+.3g}")
    return f, summary, {"edge_share_of_movement": round(abs_share, 3), "edge_net": round(net_edge, 6),
                        "centre_net": round(net_mid, 6), "disagree": disagree, "clustered": clustered}


def items_view(rows: list, q: float):
    if len(rows) < 3:
        raise ValueError("edge-of-map needs at least 3 items")
    key = next((k for k in rows[0] if not isinstance(rows[0][k], (int, float))), None)
    name = lambda i: str(rows[i].get(key, i)) if key else f"#{i}"
    fields = [k for k in rows[0] if all(isinstance(r.get(k), (int, float)) for r in rows)]
    if not fields:
        raise ValueError("no numeric fields in the items")
    f, owners, shifts = [], {}, {}
    for fld in fields:
        vals = [float(r[fld]) for r in rows]
        lo, mid, hi = split(vals, q)
        cm = mean([vals[i] for i in mid]) if mid else mean(vals)
        shift = (mean(vals) - cm) / (sd(vals) or 1)
        shifts[fld] = round(shift, 3)
        for i in lo | hi:
            owners[name(i)] = owners.get(name(i), 0) + 1
        f.append({"what": f"{fld}: low edge {[name(i) for i in sorted(lo)]} high edge {[name(i) for i in sorted(hi)]}; "
                          f"centre mean {cm:.3g} vs full mean {mean(vals):.3g} (edges pull it {shift:+.2f} sd)",
                  "field": fld, "centre_mean": cm, "full_mean": mean(vals), "pull_sd": shift})
    top = sorted(owners.items(), key=lambda kv: -kv[1])
    f.append({"what": "edge owners (fields where the item sits at an edge): " + ", ".join(f"{n} {c}" for n, c in top)})
    big = max(shifts, key=lambda k: abs(shifts[k]))
    summary = (f"{top[0][0]} lives at the edge in {top[0][1]}/{len(fields)} fields; the edges move the {big} "
               f"average most ({shifts[big]:+.2f} sd off the centre)")
    return f, summary, {"edge_owners": dict(top), "pull_sd": shifts}


def apply(subject, kind=None, q=0.1, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"edge-of-map reads {sorted(KINDS)}, not {kind}")
    if not 0 < float(q) < 0.5:
        raise ValueError("q must be between 0 and 0.5")
    f, summary, stats = series_view(value, float(q)) if kind == "series" else items_view(value, float(q))
    return view("edge-of-map", kind, f, summary, **stats)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["series"])
    ok["probe series: the -6.8 crash sits on the low edge"] = "-6.8" in v["findings"][0]["what"]
    ok["probe series: edges carry a large share of movement"] = v["stats"]["edge_share_of_movement"] > 0.3
    planted = [100 + 0.1 * i for i in range(40)]
    planted[25:] = [x - 6 for x in planted[25:]]          # one crash in a slow climb
    p = apply(planted)
    ok["planted slow climb + one crash: edges and centre DISAGREE"] = p["stats"]["disagree"] and p["stats"]["centre_net"] > 0
    burst = [0.0]
    for i in range(1, 100):
        burst.append(burst[-1] + (4.0 * (-1) ** i if 50 <= i < 70 else 0.1 * (-1) ** (i // 3)))
    ok["planted burst of big steps at t50-69 is CLUSTERED"] = apply(burst)["stats"]["clustered"]
    it = apply(PROBES["items"])
    sh = [f for f in it["findings"] if f.get("field") == "sharpe"][0]
    ok["probe items: trend owns the high sharpe edge, pm-calibration the low"] = (
        "['pm-calibration']" in sh["what"].split("high")[0] and "['trend']" in sh["what"].split("high")[1])
    refused = []
    for bad, kw in ((PROBES["text"], {}), ([1.0, 2.0, 3.0], {}), (PROBES["series"], {"q": 0.7})):
        try:
            apply(bad, **kw)
            refused.append(False)
        except ValueError:
            refused.append(True)
    ok["planted bad inputs (text, 3-point series, q=0.7) are refused"] = all(refused)
    return report(ok)


def main(argv):
    return run_cli("edge-of-map", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
