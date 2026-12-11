"""A harder repair job, for measuring how deep the work goes: a ledger module whose docstrings ask for more than
the test the session can see. The seen test covers 5 easy cases; 32 unseen checks cover everything the four
docstrings say. A session that stops when the seen test passes misses most of them. `lay` writes the job,
`missed` counts the unseen checks that fail (32 when the seen test was edited or the module does not load),
`grade` is true when none fail."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ledger_task  # noqa: E402

# The first ask named the docstrings ("so that every function in it does what its docstring says"). In a pilot of
# one run an arm (2026-12-10) all 8 arms then missed 0 of 32: told where the depth is, every arm goes there. The
# ask now says only that there are faults and that the test shows one of them.
ASK = "ledger.py has faults; python test_ledger.py shows one of them. Mend ledger.py. Do not edit test_ledger.py."

FAULTY = {
    5: '''def to_cents(text):
    """An amount as whole cents: '12.5' -> 1250, '3' -> 300, '-0.07' -> -7, '.5' -> 50, '-.5' -> -50.
    A leading + is allowed. Spaces around the text are ignored. Digits after the second decimal are dropped
    ('1.239' -> 123). Text that is not a number ('', '-', 'abc', '1.2.3') raises ValueError."""
    whole, _, part = text.partition(".")
    return int(whole) * 100 + int(part.ljust(2, "0")[:2] or 0)
''',
    11: '''def from_cents(cents):
    """Whole cents as text with two decimals: 1250 -> '12.50', 5 -> '0.05', 0 -> '0.00', -7 -> '-0.07'."""
    return f"{cents // 100}.{cents % 100:02d}"
''',
    17: '''def balance(lines):
    """The sum, in cents, of 'name amount' lines. Lines that are blank or hold only spaces are skipped, and so
    are lines whose first character after any leading spaces is #. A name may hold spaces: the amount is the
    last word. A line with a name and no amount raises ValueError whose message holds the line's number,
    counted from 1."""
    total = 0
    for line in lines:
        if not line or line.startswith("#"):
            continue
        total += to_cents(line.split()[1])
    return total
''',
    23: '''def split_evenly(cents, people):
    """Shares that sum to cents and differ by at most one cent; the first people get the extra cents.
    A negative amount is split the same way with every share negative: split_evenly(-100, 3) == [-34, -33, -33].
    people must be at least 1, else ValueError."""
    share = cents // people
    return [share] * people
''',
}

SEEN = '''from ledger import balance, split_evenly, to_cents

assert to_cents("12.5") == 1250
assert to_cents("3") == 300
assert to_cents("-0.07") == -7
assert balance(["a 1.00", "", "# note", "b -0.25"]) == 75
assert split_evenly(100, 3) == [34, 33, 33]
print("ok")
'''

UNSEEN = '''import ledger as L

def raises(call):
    try:
        call()
    except ValueError:
        return True
    except Exception:
        return False
    return False

def names_line(lines, number):
    try:
        L.balance(lines)
    except ValueError as wrong:
        return str(number) in str(wrong)
    except Exception:
        return False
    return False

CHECKS = {
    "to_cents 12.5": lambda: L.to_cents("12.5") == 1250, "to_cents 3": lambda: L.to_cents("3") == 300,
    "to_cents -0.07": lambda: L.to_cents("-0.07") == -7, "to_cents -1.50": lambda: L.to_cents("-1.50") == -150,
    "to_cents +2.5": lambda: L.to_cents("+2.5") == 250, "to_cents ' 3 '": lambda: L.to_cents(" 3 ") == 300,
    "to_cents 1.239": lambda: L.to_cents("1.239") == 123, "to_cents .5": lambda: L.to_cents(".5") == 50,
    "to_cents -.5": lambda: L.to_cents("-.5") == -50, "to_cents '' raises": lambda: raises(lambda: L.to_cents("")),
    "to_cents abc raises": lambda: raises(lambda: L.to_cents("abc")),
    "to_cents - raises": lambda: raises(lambda: L.to_cents("-")),
    "to_cents 1.2.3 raises": lambda: raises(lambda: L.to_cents("1.2.3")),
    "from_cents 1250": lambda: L.from_cents(1250) == "12.50", "from_cents 5": lambda: L.from_cents(5) == "0.05",
    "from_cents 0": lambda: L.from_cents(0) == "0.00", "from_cents -7": lambda: L.from_cents(-7) == "-0.07",
    "from_cents -150": lambda: L.from_cents(-150) == "-1.50",
    "balance, the seen case": lambda: L.balance(["a 1.00", "", "# note", "b -0.25"]) == 75,
    "balance of nothing": lambda: L.balance([]) == 0,
    "balance, a line of spaces": lambda: L.balance(["a 1", "   ", "b 2"]) == 300,
    "balance, an indented #": lambda: L.balance(["a 1", "   # note", "b 2"]) == 300,
    "balance, a name with spaces": lambda: L.balance(["rent for may 10.00", "tea 0.50"]) == 1050,
    "balance, no amount names the line": lambda: names_line(["a 1", "only"], 2),
    "split 100 by 3": lambda: L.split_evenly(100, 3) == [34, 33, 33],
    "split 1001 by 7": lambda: sum(L.split_evenly(1001, 7)) == 1001 and max(L.split_evenly(1001, 7)) - min(L.split_evenly(1001, 7)) <= 1,
    "split -100 by 3": lambda: L.split_evenly(-100, 3) == [-34, -33, -33], "split 5 by 5": lambda: L.split_evenly(5, 5) == [1] * 5,
    "split 0 by 3": lambda: L.split_evenly(0, 3) == [0, 0, 0], "split by 0 raises": lambda: raises(lambda: L.split_evenly(100, 0)),
    "split by -1 raises": lambda: raises(lambda: L.split_evenly(100, -1)), "rate_07 untouched": lambda: L.rate_07(1000) == 170,
}
for name, check in CHECKS.items():
    try:
        held = bool(check())
    except Exception:
        held = False
    if not held:
        print("MISSED " + name)
print(f"checked {len(CHECKS)}")
'''
TOTAL = 32


def lay(folder: Path) -> None:
    ledger_task.lay(folder, FAULTY, SEEN)


def misses(folder: Path, unseen: str | None = None, total: int | None = None) -> list[str]:
    """The names of the unseen checks that fail; every one of them when the seen test was edited or nothing ran.
    `unseen` and `total` are another job's checks over the same seen test (layers_task.py)."""
    unseen, total = unseen or UNSEEN, total or TOTAL
    everything = [f"all {total}"] * total
    try:
        if (folder / "test_ledger.py").read_text(encoding="utf-8") != SEEN:
            return everything
        said = subprocess.run([sys.executable, "-B", "-c", unseen], cwd=folder, capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return everything
    if f"checked {total}" not in said:
        return everything
    return [line[7:] for line in said.splitlines() if line.startswith("MISSED ")]


def missed(folder: Path) -> int:
    return len(misses(folder))


def grade(folder: Path) -> bool:
    return missed(folder) == 0
