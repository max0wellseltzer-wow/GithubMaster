"""Regenerate every structure in order. Read-only on everything outside brain/structures/. Standard library only.
  python -I brain/structures/make_all.py           all of them (runs.py last; it executes read-only commands, about 10 minutes)
  python -I brain/structures/make_all.py --quick   everything except runs.py
Prints one PULSE line at the end: the structures' vital signs in one look.
"""
import json, pathlib, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
ORDER = ["organs", "species", "families", "errata_atlas", "cards_router", "links", "constitution", "dormant", "keystones", "decisions_map", "handoff_open", "tests_map"] + ([] if "--quick" in sys.argv else ["runs"]) + ["repairs", "findings", "for_autotrade"]
t0 = time.time()
for name in ORDER:
    r = subprocess.run([sys.executable, "-I", str(HERE / f"{name}.py")], capture_output=True, text=True, encoding="utf8", errors="replace")
    print(f"{name:14s} {'ok' if r.returncode == 0 else 'FAILED'}  {r.stdout.strip().splitlines()[-1][:110] if r.stdout.strip() else r.stderr.strip()[-200:]}")
runs = list({(r["skill"], r["cmd"]): r for r in map(json.loads, (HERE / "runs.jsonl").open(encoding="utf8"))}.values()) if (HERE / "runs.jsonl").exists() else []  # latest verdict per command
found = {r["skill"] for r in runs if r["verdict"] == "FOUND"}
errs = {r["skill"] for r in runs if r["verdict"] == "ERROR"}
fam = sum(1 for l in (HERE / "families.tsv").open(encoding="utf8")) - 1
line = f"STRUCTURES {len(found)} skills fired, {len(errs)} with broken commands, {fam} duplicate families, regenerated in {time.time() - t0:.0f} s"
with (HERE / "history.tsv").open("a", encoding="utf8", newline="\n") as f:
    f.write(time.strftime("%Y-%m-%d %H:%M") + "\t" + line + "\n")  # one line per regeneration, so trends show
print(f"STRUCTURES {len(found)} skills fired, {len(errs)} with broken commands, {fam} duplicate families, regenerated in {time.time() - t0:.0f} s")
