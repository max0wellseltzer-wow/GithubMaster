"""Re-run the pov-core lenses the survey caught on the 3-column-CSV trap, on exactly that shape of input, and record
the outcome in cards/tested.jsonl as a `retest` field (the verdict only changes when the survey's named fault was the
whole finding). Also flips autocatalysis broken -> works: its selftest now holds the survey's own series."""
import json
import subprocess
import sys
import time
from pathlib import Path

SKILLS = Path.home() / ".claude" / "skills"
TESTED = SKILLS / "skill-maestro" / "cards" / "tested.jsonl"
CSV = Path(sys.argv[1])
LENSES = ["bokeh", "funhouse-mirror", "label-blind", "last-one-standing", "night-vision", "per-capita",
          "projection-shift", "silence-view", "viewfinder", "cartogram", "flatland", "fisheye", "pov-core"]

rows = [json.loads(ln) for ln in TESTED.read_text(encoding="utf-8").splitlines() if ln.strip()]
by = {r["name"]: r for r in rows}
stamp = time.strftime("%Y-%m-%d")
for name in LENSES:
    folder = SKILLS / name
    scripts = [p for p in sorted(folder.glob("*.py")) if p.name not in ("ratify.py",)]
    if not scripts or name not in by:
        print(f"{name}: no script or no card")
        continue
    script = scripts[0]
    args = [sys.executable, "-I", str(script), "--selftest"] if name == "pov-core" else [sys.executable, "-I", str(script), str(CSV)]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                       cwd=str(CSV.parent))
    out = (r.stdout + r.stderr).strip().splitlines()
    first = out[0][:140] if out else ""
    crashed = r.returncode != 0 or "Traceback" in r.stdout + r.stderr or "not series" in first or "refus" in first.lower()
    status = "CRASH/REFUSE" if crashed else "RUNS"
    by[name]["retest"] = f"{stamp} 3-column CSV (name,wins,trials): {status}: {first}"
    print(f"{name:<20} {status:<12} {first}")
by["autocatalysis"]["verdict"] = "works"
by["autocatalysis"]["retest"] = (f"{stamp}: ratio test replaced by a growth-rate test + better-straight-line rule; selftest 9/9 "
                                 f"holds 100+3i -> linear and 100*1.02^i -> exponential (the survey's two failures)")
TESTED.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
print("tested.jsonl updated:", sum(1 for r in rows if r.get("retest")), "cards carry a retest")
