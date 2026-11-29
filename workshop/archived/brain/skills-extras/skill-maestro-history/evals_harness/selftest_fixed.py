"""Run the selftest of every skill fixed on 2026-10-24 and keep the summary line as evidence for a tested.jsonl retest."""
import json, subprocess, sys, time
from pathlib import Path
SKILLS = Path.home() / ".claude" / "skills"
FIXED = ["blind-men-elephant", "cartogram", "crowd-view", "fisheye", "outside-view", "nightly-catchup-eta", "triangle-taste",
         "db-replication-ledger", "freeze-frame", "golden-rule", "beginner-steps", "autotrade-start", "tree-status",
         "survivorship-view", "finish-everything", "memory-prune", "plan-closure", "logistic-growth", "paper-only", "rashomon",
         "lace-cycle", "redaction", "venture-kill-clock", "attention-residue", "staged-secret-scan"]
out = {}
for name in FIXED:
    folder = SKILLS / name
    cands = [p for p in sorted(folder.rglob("*.py")) if "__pycache__" not in p.parts and p.name != "ratify.py"]
    hit = None
    for p in cands:
        try:
            src = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if "--selftest" in src:
            hit = p; break
    if not hit:
        out[name] = {"script": None, "status": "NO_SELFTEST"}; print(f"{name:<24} NO_SELFTEST"); continue
    t0 = time.time()
    try:
        r = subprocess.run([sys.executable, "-X", "utf8", str(hit), "--selftest"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=240, cwd=str(folder))
        txt = (r.stdout + r.stderr).strip().splitlines()
        last = [l for l in txt if l.strip()][-1][:160] if txt else ""
        status = "PASS" if r.returncode == 0 else f"EXIT{r.returncode}"
    except subprocess.TimeoutExpired:
        last, status = "", "TIMEOUT"
    out[name] = {"script": str(hit.relative_to(SKILLS)), "status": status, "last": last, "secs": round(time.time() - t0, 1)}
    print(f"{name:<24} {status:<8} {out[name]['secs']:>6}s  {last}")
Path(sys.argv[1]).write_text(json.dumps(out, indent=1), encoding="utf-8")
