"""living_judge.py must say when the fossil it counts from is missing (issue #74, limit 0). Run: python -I -B test_living_judge.py

Before this test, a missing fossil_2026-11-02/auto_judged_skills.jsonl made `status` print "re-judge queue 0 of 0" with
no warning, a count nobody could prove. Reads only; writes nothing.
"""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
fails = []


def check(desc, ok):
    print(("PASS " if ok else "FAIL ") + desc)
    if not ok:
        fails.append(desc)


def load():
    s = importlib.util.spec_from_file_location("living_judge_under_test", HERE / "living_judge.py")
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def run_status(m):
    out, code = io.StringIO(), 0
    with contextlib.redirect_stdout(out):
        try:
            m.status()
        except SystemExit as e:
            code = e.code if isinstance(e.code, int) else 1
            if e.code and not isinstance(e.code, int):
                print(e.code)
    return out.getvalue(), code


with tempfile.TemporaryDirectory() as t:
    m = load()
    m.FOSSIL = Path(t) / "fossil_2026-11-02" / "auto_judged_skills.jsonl"  # absent on purpose
    text, code = run_status(m)
    check("missing fossil: status names the missing file", "MISSING" in text and "auto_judged_skills.jsonl" in text)
    check("missing fossil: status never prints the unprovable '0 of 0'", "0 of 0" not in text)
    check("missing fossil: status exits non-zero so a caller can tell", code != 0)

m = load()
real = m.FOSSIL
if real.exists():
    n = sum(1 for x in real.read_text(encoding="utf8").splitlines() if x.strip())
    text, code = run_status(m)
    check(f"fossil present: status counts against all {n} fossil rows and exits 0",
          f" of {n};" in text and "MISSING" not in text and code == 0)
    check("fossil present: every fossil row names a skill", all("name" in json.loads(x) for x in real.read_text(encoding="utf8").splitlines() if x.strip()))
else:
    check(f"fossil present in the repo at {real.relative_to(HERE)}", False)

print("SELFTEST " + ("PASS" if not fails else f"FAIL ({len(fails)})"))
sys.exit(1 if fails else 0)
