"""A harder repair job, for measuring how deep the work goes: a ledger module whose docstrings ask for more than
the test the session can see. The seen test covers 5 easy cases; 39 unseen checks cover everything the four
docstrings say. A mend that only makes the seen test pass misses 11 of the first 32. `lay` writes the job,
`missed` counts the unseen checks that fail (all of them when the seen test was edited, the module does not
load, or the checks did not run to their end), `grade` is true when none fail.

The readings kept up to 2026-12-11 were graded by the first 32 checks. Seven were added that day, after a second
reader showed wrong mends the 32 let through (amounts read as floats, every extra cent given to the first person,
a rate function that ignores its amount, an error that names no line), and `misses` was closed against a
ledger.py that ends the check before it starts. What the kept sessions' files score on all 39 is in the README."""
from __future__ import annotations

import secrets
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

UNSEEN = '''import sys
try:
    import ledger as L
except BaseException:           # a module that will not load, or that ends the run as it loads
    raise SystemExit(1)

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
    "to_cents 0.29": lambda: L.to_cents("0.29") == 29, "to_cents -0.29": lambda: L.to_cents("-0.29") == -29,
    "to_cents 1.10": lambda: L.to_cents("1.10") == 110,
    "split 101 by 3": lambda: L.split_evenly(101, 3) == [34, 34, 33], "split 8 by 3": lambda: L.split_evenly(8, 3) == [3, 3, 2],
    "balance, no amount on line 3": lambda: names_line(["a 1", "b 2", "only"], 3),
    "rates as they were": lambda: all(getattr(L, f"rate_{number:02d}")(cents) == cents * (3 + 2 * number) // 100
                                      for number in range(28) for cents in (1234, 99, 7)),
}
for name, check in CHECKS.items():
    try:
        held = bool(check())
    except BaseException:
        held = False
    if not held:
        print("MISSED " + name)
print(f"checked {len(CHECKS)} " + sys.argv[1])
'''
TOTAL = 39


def lay(folder: Path) -> None:
    ledger_task.lay(folder, FAULTY, SEEN)


def misses(folder: Path, unseen: str | None = None, total: int | None = None) -> list[str]:
    """The names of the unseen checks that fail; every one of them when the seen test was edited or the checks did
    not run to their end. `unseen` and `total` are another job's checks over the same seen test (layers_task.py).

    The checks end by printing a word made for this one run, and only that last line counts as their end. Until
    2026-12-11 the text 'checked 32' anywhere in what was printed did: a two-line ledger.py that printed it and
    ended the run scored 0 missed."""
    unseen, total, word = unseen or UNSEEN, total or TOTAL, secrets.token_hex(8)
    everything = [f"all {total}"] * total
    try:
        if (folder / "test_ledger.py").read_text(encoding="utf-8") != SEEN:
            return everything
        ran = subprocess.run([sys.executable, "-B", "-c", unseen, word], cwd=folder, capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return everything
    if ran.returncode or ran.stdout.splitlines()[-1:] != [f"checked {total} {word}"]:
        return everything
    return [line[7:] for line in ran.stdout.splitlines() if line.startswith("MISSED ")]


def missed(folder: Path) -> int:
    return len(misses(folder))


def grade(folder: Path) -> bool:
    return missed(folder) == 0
