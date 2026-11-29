"""commons_grazing - who overgrazes a shared memory pasture: blame each RAM crunch on the owners above a fair share.

The pasture is the RAM the tracked owners can share: C = free + sum(owner MB). With n active owners and a free
floor F, each owner's fair share is f = (C - F) / n. A snapshot is a CRUNCH when free < F; its deficit F - free is
split among the owners in proportion to their EXCESS over f (an owner inside its share is blamed nothing; in a
crunch the excesses add up exactly to the deficit). When EVERY active owner is above its share the crunch is
OVERSUBSCRIBED - no single culprit, there are simply too many grazers for the pasture. Summed over crunches: blame MB per owner, crunches led, and a verdict:
GRAZER (leads most crunches or holds >= half the blame), CO-GRAZER (some blame), or FAIR.

    python commons_grazing.py SNAPSHOTS... --floor 500 [--json]
    python commons_grazing.py --selftest

SNAPSHOTS: JSONL files with one {"t": ISO, "free_mb": x, "owners": {"name": mb, ...}} per line, and/or JSON files
written by `owner_map.py --json` (process-owner-map; "per_owner" + "free_kb", time = the file's mtime).
Exit 0 no crunch, 1 at least one crunch, 2 bad args.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def load(paths: list) -> list:
    snaps = []
    for p in map(Path, paths):
        text = p.read_text(encoding="utf-8")
        try:
            d = json.loads(text)
        except json.JSONDecodeError:
            d = None
        if isinstance(d, dict) and "per_owner" in d:
            t = datetime.fromtimestamp(p.stat().st_mtime, timezone.utc).isoformat()
            snaps.append({"t": t, "free_mb": d["free_kb"] / 1024,
                          "owners": {k: v[1] / 1024 for k, v in d["per_owner"].items()}})
            continue
        for ln in text.splitlines():
            if ln.strip():
                s = json.loads(ln)
                snaps.append({"t": s["t"], "free_mb": float(s["free_mb"]),
                              "owners": {k: float(v) for k, v in s["owners"].items()}})
    return sorted(snaps, key=lambda s: s["t"])


def split(snap: dict, floor: float) -> dict:
    """-> {"crunch": bool, "deficit", "fair", "blame": {owner: MB}, "oversubscribed": bool}"""
    own = {k: v for k, v in snap["owners"].items() if v > 0}
    free = snap["free_mb"]
    out = {"t": snap["t"], "crunch": free < floor, "deficit": max(0.0, floor - free), "blame": {},
           "oversubscribed": False, "fair": 0.0}
    if not own:
        return out
    fair = (free + sum(own.values()) - floor) / len(own)
    out["fair"] = fair
    if not out["crunch"]:
        return out
    # in a crunch the excesses always sum to the deficit: sum(v - fair) = used - (free + used - floor) = floor - free
    excess = {k: max(0.0, v - fair) for k, v in own.items()}
    tot = sum(excess.values())
    out["oversubscribed"] = len(own) > 1 and all(e > 0 for e in excess.values())
    out["blame"] = {k: out["deficit"] * e / tot for k, e in excess.items() if e > 0}
    return out


def verdicts(snaps: list, floor: float) -> dict:
    per = [split(s, floor) for s in snaps]
    crunches = [x for x in per if x["crunch"]]
    blame: dict = {}
    led: dict = {}
    for x in crunches:
        for k, v in x["blame"].items():
            blame[k] = blame.get(k, 0.0) + v
        if x["blame"] and not x["oversubscribed"]:
            top = max(x["blame"], key=x["blame"].get)
            led[top] = led.get(top, 0) + 1
    total = sum(blame.values())
    owners = sorted({k for s in snaps for k in s["owners"]})
    rows = []
    for k in owners:
        share = blame.get(k, 0.0) / total if total else 0.0
        n_led = led.get(k, 0)
        v = "GRAZER" if (share >= 0.5 or (crunches and n_led > len(crunches) / 2)) else (
            "CO-GRAZER" if blame.get(k, 0) > 0 else "FAIR")
        rows.append({"owner": k, "blame_mb": blame.get(k, 0.0), "share": share, "led": n_led, "verdict": v})
    rows.sort(key=lambda r: -r["blame_mb"])
    return {"snapshots": len(snaps), "crunches": len(crunches),
            "oversubscribed": sum(x["oversubscribed"] for x in crunches), "rows": rows, "per": per}


def main(argv: list) -> int:
    ap = argparse.ArgumentParser(description="blame RAM crunches on owners above their fair share")
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--floor", type=float, default=500.0)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)
    if a.selftest:
        return _selftest()
    try:
        snaps = load(a.paths)
    except (OSError, ValueError, KeyError) as ex:
        print(f"bad input: {ex}", file=sys.stderr)
        return 2
    if not snaps:
        print("bad args: no snapshots", file=sys.stderr)
        return 2
    r = verdicts(snaps, a.floor)
    if a.json:
        print(json.dumps({k: v for k, v in r.items() if k != "per"}))
        return 1 if r["crunches"] else 0
    print(f"commons-grazing: {r['snapshots']} snapshots, floor {a.floor:g} MB free, {r['crunches']} crunches "
          f"({r['oversubscribed']} oversubscribed - every owner above its fair share)")
    for x in r["per"]:
        if x["crunch"]:
            lead = ", ".join(f"{k} {v:.0f}" for k, v in sorted(x["blame"].items(), key=lambda kv: -kv[1])[:3])
            print(f"  crunch {x['t'][:19]}  deficit {x['deficit']:.0f} MB  fair share {x['fair']:.0f} MB  "
                  f"{'OVERSUBSCRIBED ' if x['oversubscribed'] else ''}blame: {lead}")
    for row in r["rows"]:
        print(f"  {row['verdict']:9s} {row['owner']:24s} blame {row['blame_mb']:7.0f} MB  share {row['share']:.0%}"
              f"  led {row['led']}")
    return 1 if r["crunches"] else 0


def _selftest() -> int:
    ok = {}
    s1 = {"t": "2026-10-16T01:00:00", "free_mb": 200, "owners": {"nightly": 1800, "a": 300, "b": 300}}
    x = split(s1, 500)
    ok["fair share is (free + used - floor) / n"] = abs(x["fair"] - (200 + 2400 - 500) / 3) < 1e-9
    ok["the whole deficit goes to the one owner above fair share"] = set(x["blame"]) == {"nightly"} and \
        abs(x["blame"]["nightly"] - 300) < 1e-9
    s2 = {"t": "2026-10-16T02:00:00", "free_mb": 400, "owners": {"a": 700, "b": 700, "c": 700}}
    y = split(s2, 500)
    ok["equal owners in a crunch are OVERSUBSCRIBED, blame split by usage"] = y["oversubscribed"] and \
        all(abs(v - 100 / 3) < 1e-9 for v in y["blame"].values())
    ok["no crunch above the floor"] = not split({"t": "2026-10-16T03:00:00", "free_mb": 900, "owners": {"a": 3000}}, 500)["crunch"]
    s3 = {"t": "2026-10-16T03:30:00", "free_mb": 100, "owners": {"nightly": 1500, "a": 900, "b": 100}}
    z = split(s3, 500)
    ok["blame is proportional to excess, not usage"] = abs(sum(z["blame"].values()) - 400) < 1e-9 and \
        "b" not in z["blame"] and z["blame"]["nightly"] > z["blame"]["a"]
    r = verdicts([s1, s2, s3, {"t": "2026-10-16T05:00:00", "free_mb": 900, "owners": {"a": 100}}], 500)
    vd = {row["owner"]: row["verdict"] for row in r["rows"]}
    ok["the repeat lead grazer is GRAZER"] = vd["nightly"] == "GRAZER"
    ok["an owner blamed once is CO-GRAZER, an owner never above share in a real crunch is not GRAZER"] = \
        vd["a"] == "CO-GRAZER" and vd["b"] != "GRAZER"
    ok["crunch and oversubscribed counts"] = r["crunches"] == 3 and r["oversubscribed"] == 1
    with tempfile.TemporaryDirectory() as td:
        f = Path(td) / "s.jsonl"
        f.write_text("\n".join(json.dumps(s) for s in [s3, s1]) + "\n", encoding="utf-8")
        g = Path(td) / "om.json"
        g.write_text(json.dumps({"rows": [], "per_owner": {"SESSION:1": [3, 512000]}, "free_kb": 300 * 1024,
                                 "total_kb": 4000 * 1024}), encoding="utf-8")
        snaps = load([str(f), str(g)])
        ok["loads JSONL and owner_map --json snapshots, sorted by time"] = len(snaps) == 3 and \
            snaps[0]["t"] == s1["t"] and abs(snaps[-1]["owners"]["SESSION:1"] - 500) < 1e-9
        ok["exit 1 when a crunch exists"] = main([str(f), "--floor", "500", "--json"]) == 1
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    print("SELFTEST " + ("OK" if all(ok.values()) else "FAILED"))
    return 0 if all(ok.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
