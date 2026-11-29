"""Which of Maestro's task readings earns its place? pool@40 and @3 (of the fused ranking) for each subset of
readings, on both probe sets. Run from a neutral directory; reads maestro.py by path."""
import importlib.util
import itertools
import sys
from pathlib import Path

lib_root = Path.home() / ".claude" / "skills"
spec = importlib.util.spec_from_file_location("maestro", lib_root / "skill-maestro" / "maestro.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
L = m.Library(lib_root)
orig = L.variants


def run(keep, probes):
    L.variants = lambda task: {k: v for k, v in orig(task).items() if k in keep} or {"raw": task}
    rows = [ln.split("\t") for ln in probes.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#") and "\t" in ln]
    pool = top3 = 0
    for prompt, ok in rows:
        good = {x.strip() for x in ok.split(",")}
        r = [x["name"] for x in L.fused(prompt)[:40]]
        pool += bool(good & set(r))
        top3 += bool(good & set(r[:3]))
    return f"pool {pool}/{len(rows)} top3 {top3}/{len(rows)}"


names = ["raw", "plain", "lexicon", "feedback"]
for k in range(1, 5):
    for keep in itertools.combinations(names, k):
        if "raw" not in keep and "plain" not in keep:
            continue
        print(f"{'+'.join(keep):<30}", "real", run(set(keep), lib_root / "skill-finder" / "probes_real.tsv"),
              "| heldout", run(set(keep), lib_root / "skill-finder" / "probes_heldout.tsv"))
        sys.stdout.flush()
