# v14 fairness experiments: each switch alone, then together; accuracy (eval) and the fairness checks it targets.
# Read-only on the Maestro's ledger. Usage: python run_fair_exp.py [OUT.json]
import json, sys, time
from pathlib import Path

SK = Path.home() / ".claude" / "skills"
sys.path.insert(0, str(SK / "skill-maestro"))
import maestro as M  # noqa: E402
import fairness as F  # noqa: E402

M.apply_dials(M.load_dials()[0])
PROBES = {"heldout": SK / "skill-finder" / "probes_heldout.tsv", "dev": SK / "skill-finder" / "probes_real.tsv",
          "creative": SK / "skill-maestro" / "probes_creative.tsv"}
THIN = {"simplify": "clean up and simplify the code I just changed", "code-review": "review this pull request for bugs before I merge",
        "dataviz": "make a chart of monthly returns", "security-review": "check the pending changes for security problems",
        "init": "write a CLAUDE.md for this new project", "loop": "run this check every five minutes until it passes",
        "keybindings-help": "rebind ctrl+s to submit", "update-config": "allow npm commands without asking me"}
CONFIGS = {"base": {}, "A": {"FAIR_ASKWORDS": True}, "B": {"FAIR_ELIGIBLE": True}, "C": {"FAIR_CONTEXT": True},
           "D": {"FAIR_NO_TOOL": True},
           "ABCD": {"FAIR_ASKWORDS": True, "FAIR_ELIGIBLE": True, "FAIR_CONTEXT": True, "FAIR_NO_TOOL": True}}
FLAGS = ("FAIR_ASKWORDS", "FAIR_ELIGIBLE", "FAIR_CONTEXT", "FAIR_NO_TOOL")
st = M.State(Path(M.STATE))
libs = {"every": F.library(True), "custom": F.library(False)}
for lib in libs.values():
    lib.duets = M.learned_duets(st.rows())
odd = F.tasks_from(F.ODD)
probe_tasks = F.tasks_from(F.PROBES)
out = {"t": int(time.time()), "configs": {}}
for name, cfg in CONFIGS.items():
    for f in FLAGS:
        setattr(M, f, cfg.get(f, False))
    t0 = time.time()
    res = {}
    for ln, lib in libs.items():
        for pn, pf in PROBES.items():
            h = M.evaluate(lib, st, pf)
            res[f"{ln}/{pn}"] = {k: h[k] for k in ("maestro@1", "maestro@3", "pool@40") if k in h}
    lib = libs["every"]
    thin = {}
    for want, task in THIN.items():
        r = [x["name"] for x in lib.fused(task)]
        thin[want] = r.index(want) + 1 if want in r else None
    res["thin_ranks"] = thin
    res["thin_in_top6"] = sum(1 for v in thin.values() if v and v <= 6)
    res["F4"] = F.wording(lib, probe_tasks + odd)
    lib.duets = M.learned_duets(st.rows())
    res["F3_odd"] = F.sources(lib, odd, "odd")["share [library, pool@40, top6]"]
    res["seconds"] = round(time.time() - t0, 1)
    out["configs"][name] = res
    print(name, json.dumps({k: v for k, v in res.items() if k.startswith(("every/", "custom/", "thin_in"))}), flush=True)
dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("fair_exp_2026-10-21.json")
dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
print("saved", dest)
