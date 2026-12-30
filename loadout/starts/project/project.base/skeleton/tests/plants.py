"""Plant one bug at a time in a copy of PROJNAME and require the tests to go red for each.

A test that stays green over a planted bug tests nothing. Prints caught or MISSED per plant; exits 1 if any was
missed or could not be planted, or if the tests are red with nothing planted. The copies live in a temp folder; no file here is ever changed.
Run: python -I -B tests/plants.py
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
CODE = "src/PROJNAME/PROJNAME.py"
TEST = "tests/test_PROJNAME.py"
# (name, text in the code, what replaces it). Add one for every bug the tests are meant to catch.
PLANTS = [
    ("no value reported as OK", 'return "NO VALUE"', 'return "OK"'),
]

if subprocess.run([sys.executable, "-I", "-B", str(ROOT / TEST)], capture_output=True).returncode:
    print(f"PLANTS FAIL (nothing planted yet, and {TEST} is already red: mend that first)")
    sys.exit(1)
bad = 0
for name, old, new in PLANTS:
    with tempfile.TemporaryDirectory() as tmp:
        tmp = pathlib.Path(tmp)
        shutil.copytree(ROOT / "src", tmp / "src")
        shutil.copytree(ROOT / "tests", tmp / "tests")
        code = tmp / CODE
        text = code.read_text(encoding="utf-8")
        if old not in text:
            print("NOT PLANTED", name)
            bad += 1
            continue
        code.write_text(text.replace(old, new, 1), encoding="utf-8")
        res = subprocess.run([sys.executable, "-I", "-B", str(tmp / TEST)], capture_output=True, text=True)
        caught = res.returncode != 0
        print("caught" if caught else "MISSED", name)
        bad += not caught
print("PLANTS " + ("FAIL" if bad else "PASS") + f" ({len(PLANTS) - bad} of {len(PLANTS)} caught)")
sys.exit(1 if bad else 0)
