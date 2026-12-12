"""E35 (pre-registered in STUDY_codetypes_miss_2026-10-19.md): score the 3 task texts and 2 controls with the blind
concepts in E35_concepts.tsv, on a COPY of the Maestro state, and report P1-P4 against the target set S."""
import json
import shutil
import sys
import tempfile
from pathlib import Path

W = Path(__file__).parent
SK = W.parent / "skill-maestro"
sys.path.insert(0, str(SK))
import maestro as M  # noqa: E402

S = {"epigenetic-switch", "reproductive-strategy", "kingdom-sweep", "word-sex", "cross-breed", "chimera"}
tasks = dict(ln.split("\t", 1) for ln in (W / "E35_tasks.txt").read_text(encoding="utf-8").splitlines() if "\t" in ln)
concepts = dict(ln.split("\t", 1) for ln in (W / "E35_concepts.tsv").read_text(encoding="utf-8").splitlines() if "\t" in ln)
dials, M.DIAL_SHA = M.load_dials()
M.apply_dials(dials)
out = {}
with tempfile.TemporaryDirectory() as td:
    shutil.copytree(M.STATE, Path(td) / "state")
    st = M.State(Path(td) / "state")
    lib = M.Library(M.ROOT)
    lib.cache_dir = st.d
    lib.duets = M.learned_duets(st.rows())
    for tid, task in tasks.items():
        sh = M.score(lib, st, task.strip(), 6, False, (), concepts.get(tid, "").strip())
        pool = [ln.split(" ")[0] for ln in sh["pool_lines"]]
        chosen = [c["name"] for c in sh["chosen"]]
        wonder = [w["name"] for w in sh["wonder"]] + [n for x in sh.get("spark", []) for n in x["members"]]   # v10b: SPARK panel counts with WONDER in P3
        out[tid] = {"chosen": chosen, "wonder": wonder, "needed": [x["concept"] for x in sh["needed"]],
                    "S_top6": sorted(S & set(chosen)), "S_wonder": sorted(S & set(wonder)), "S_pool": sorted(S & set(pool)),
                    "pool_size": len(pool)}
T = ("T1", "T2", "T3")
p1 = max(len(out[t]["S_top6"]) for t in T)
p2 = sorted(set().union(*(out[t]["S_pool"] for t in T)))
p3 = sum(len(set(out[t]["S_top6"]) | set(out[t]["S_wonder"])) for t in T)
p4 = sum(len(out[c]["S_top6"]) for c in ("C1", "C2"))
res = {"runs": out, "P1_max_S_in_top6": p1, "P1": "PASS" if p1 >= 3 else "FAIL",
       "P2_S_in_pool_union": p2, "P2": "PASS" if len(p2) == 6 else "FAIL",
       "P3_S_in_top6_or_wonder_summed": p3, "P4_S_in_control_top6": p4, "P4": "PASS" if p4 <= 1 else "FAIL",
       "code": M.hashlib.sha256((SK / "maestro.py").read_bytes()).hexdigest()[:12]}
res["label"] = sys.argv[1] if len(sys.argv) > 1 else "PREREGISTERED"
(W / f"E35_results{'_' + sys.argv[1] if len(sys.argv) > 1 else ''}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps(res, indent=1))
