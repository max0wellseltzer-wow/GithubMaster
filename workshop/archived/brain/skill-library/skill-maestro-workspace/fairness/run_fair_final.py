# Round 2: B at gentler strengths, alone and with A and C (the two kept switches). Same measures as round 1.
import json, sys, time
from pathlib import Path

SK = Path.home() / ".claude" / "skills"
sys.path.insert(0, str(SK / "skill-maestro"))
sys.path.insert(0, str(Path(__file__).parent))
import maestro as M  # noqa: E402
import fairness as F  # noqa: E402

M.apply_dials(M.load_dials()[0])
PROBES = {"heldout": SK / "skill-finder" / "probes_heldout.tsv", "dev": SK / "skill-finder" / "probes_real.tsv",
          "creative": SK / "skill-maestro" / "probes_creative.tsv"}
THIN = {"simplify": "clean up and simplify the code I just changed", "code-review": "review this pull request for bugs before I merge",
        "dataviz": "make a chart of monthly returns", "security-review": "check the pending changes for security problems",
        "init": "write a CLAUDE.md for this new project", "loop": "run this check every five minutes until it passes",
        "keybindings-help": "rebind ctrl+s to submit", "update-config": "allow npm commands without asking me"}
CONFIGS = {"final": ({"FAIR_ASKWORDS": True, "FAIR_CONTEXT": True}, 1.0)}
OLD = {"AC": ({"FAIR_ASKWORDS": True, "FAIR_CONTEXT": True}, 1.0),
           "B.5": ({"FAIR_ELIGIBLE": True}, 0.5), "B.3": ({"FAIR_ELIGIBLE": True}, 0.3),
           "AC+B.5": ({"FAIR_ASKWORDS": True, "FAIR_CONTEXT": True, "FAIR_ELIGIBLE": True}, 0.5),
           "AC+B.3": ({"FAIR_ASKWORDS": True, "FAIR_CONTEXT": True, "FAIR_ELIGIBLE": True}, 0.3)}
FLAGS = ("FAIR_ASKWORDS", "FAIR_ELIGIBLE", "FAIR_CONTEXT", "FAIR_NO_TOOL")
st = M.State(Path(M.STATE))
libs = {"every": F.library(True), "custom": F.library(False)}
for lib in libs.values():
    lib.duets = M.learned_duets(st.rows())
odd, probe_tasks = F.tasks_from(F.ODD), F.tasks_from(F.PROBES)
out = {"t": int(time.time()), "configs": {}}
for name, (cfg, power) in CONFIGS.items():
    for f in FLAGS:
        setattr(M, f, cfg.get(f, False))
    M.ELIGIBLE_POWER = power
    res = {}
    for ln, lib in libs.items():
        for pn, pf in PROBES.items():
            if ln == "custom" and pn != "heldout":
                continue
            h = M.evaluate(lib, st, pf)
            res[f"{ln}/{pn}"] = " ".join(h[k].split("/")[0] for k in ("maestro@1", "maestro@3", "pool@40"))
    lib = libs["every"]
    thin = {w: ([x["name"] for x in lib.fused(t)].index(w) + 1 if w in [x["name"] for x in lib.fused(t)] else None)
            for w, t in THIN.items()}
    res["thin_top6"] = sum(1 for v in thin.values() if v and v <= 6)
    res["thin_ranks"] = thin
    res["F4_with_word"] = list(F.wording(lib, probe_tasks + odd).values())[1][0]
    lib.duets = M.learned_duets(st.rows())
    out["configs"][name] = res
    print(name, json.dumps({k: v for k, v in res.items() if k != "thin_ranks"}), flush=True)
dest = Path(__file__).with_name("fair_final_2026-10-21.json")
dest.write_text(json.dumps(out, indent=1), encoding="utf-8")
print("saved", dest)
