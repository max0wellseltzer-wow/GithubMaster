"""Ticket 22-lean-max: one line per whole run of a sheet (all its phases summed), scored two ways.

    python score_runs.py [SHEET_WORD] [--since 2026-11-25]

billed $ = the CLI's own total_cost_usd (real cache tier, model price). raw = every token alike:
in (input + cache read + cache write) and out (output, thinking inside it). A run is the rows that share
sheet, arm, model and start time `t`. RIGHT only when every phase row is RIGHT.
"""
import collections
import json
import statistics as st
import sys
from pathlib import Path

USAGE = Path(__file__).resolve().parents[4] / "bench" / "usage.txt"


def _sec(t):
    from datetime import datetime
    return datetime.fromisoformat(t).timestamp()


def runs(word="long-cloud", since=""):
    by = collections.defaultdict(list)
    for line in USAGE.read_text(encoding="utf-8").splitlines():
        r = json.loads(line) if line.strip() else {}
        if word in str(r.get("sheet", "")) and str(r.get("t", "")) >= since and r.get("cost_list_usd") is not None:
            by[(r["arm"], r["model"], r["t"])].append(r)
    merged = {}                       # a run's rows can carry two start times a second apart: one run
    for key in sorted(by):
        prev = next((k for k in merged if k[:2] == key[:2] and abs(_sec(k[2]) - _sec(key[2])) <= 2), None)
        merged.setdefault(prev or key, []).extend(by[key])
    out = []
    for (arm, model, t), rs in merged.items():
        tin = sum(int(r.get(k) or 0) for r in rs for k in ("in", "cache_read", "cache_write"))
        tout = sum(int(r.get("out") or 0) for r in rs)
        out.append(dict(arm=arm, model=model, t=t, phases=len(rs), right=all(r["verdict"] == "RIGHT" for r in rs),
                        usd=sum(r["cost_list_usd"] for r in rs), tin=tin, tout=tout, raw=tin + tout,
                        compactions=sum(int(r.get("compactions") or 0) for r in rs),
                        broken=any(r.get("stop") == "api_error" for r in rs)))
    return sorted(out, key=lambda x: (x["arm"], x["model"], x["t"]))


def main(argv):
    word = next((a for a in argv if not a.startswith("--") and (argv.index(a) == 0 or argv[argv.index(a) - 1] != "--since")), "long-cloud")
    since = argv[argv.index("--since") + 1] if "--since" in argv else ""
    every = runs(word, since)
    rs = [r for r in every if not r["broken"]]      # an api_error (plan limit, outage) is no measurement
    if len(rs) < len(every):
        print(f"(left out {len(every) - len(rs)} runs with an api_error phase)")
    print("arm\tmodel\tt\tphases\tright\t$\traw_in\traw_out\traw\tcompactions")
    for r in rs:
        print(r["arm"], r["model"], r["t"], r["phases"], r["right"], f"{r['usd']:.3f}", r["tin"], r["tout"], r["raw"],
              r["compactions"], sep="\t")
    groups = collections.defaultdict(list)
    for r in rs:
        groups[(r["arm"], r["model"])].append(r)
    print("\narm\tmodel\truns\tall right\tmedian $\tmedian raw\tmedian out")
    for (arm, model), g in sorted(groups.items()):
        print(arm, model, len(g), sum(x["right"] for x in g), f"{st.median(x['usd'] for x in g):.3f}",
              int(st.median(x["raw"] for x in g)), int(st.median(x["tout"] for x in g)), sep="\t")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
