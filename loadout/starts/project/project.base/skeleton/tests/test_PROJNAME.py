"""PROJNAME's tests. `python -I -B tests/test_PROJNAME.py` prints PROJUPPER TESTS PASS or exits 1."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "src" / "PROJNAME"))
import PROJNAME as m  # noqa: E402

FAILS = []


def check(name, got, want):
    if got != want:
        FAILS.append(f"{name}: want {want!r}, got {got!r}")


check("a value is OK", m.status(3), "OK")
for falsy in (0, "", False):
    check(f"{falsy!r} is a value", m.status(falsy), "OK")
check("no value is a status, not a guess", m.status(None), "NO VALUE")

for f in FAILS:
    print("FAIL", f)
print("PROJUPPER TESTS " + ("FAIL" if FAILS else "PASS"))
sys.exit(1 if FAILS else 0)
