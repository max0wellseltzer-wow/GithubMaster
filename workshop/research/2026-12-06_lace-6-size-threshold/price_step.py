"""price_step - one "Reply OK" call carrying a whole fixture, to read how the CLI prices a big prompt. Run from lace-3.

    cd ../2026-12-04_lace-3-code-drives && python -I -B ../2026-12-06_lace-6-size-threshold/price_step.py fx-deep-pad-120k fx-deep-pad-240k
"""
import json, subprocess, sys
sys.path.insert(0, ".")
import drive
from pathlib import Path
fx = Path("../2026-12-06_lace-6-size-threshold/fixtures")
for name in sys.argv[1:]:
    src = drive.whole_sources(fx / name, 10_000_000)
    prompt = "Reply with the single word OK. Ignore the files below.\n\n" + "".join(f"=== FILE {k} ===\n{v}\n" for k, v in src.items())
    r = subprocess.run(["claude", "-p", "--output-format", "json", "--model", "haiku", *drive.BARE], input=prompt, capture_output=True, text=True, timeout=600)
    res = json.loads(r.stdout.strip().splitlines()[-1])
    u = res.get("usage") or {}
    print(name, res.get("total_cost_usd"), {k: u.get(k) for k in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")}, json.dumps(res.get("modelUsage"))[:400])
