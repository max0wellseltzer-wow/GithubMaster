"""The one small repair job every live model gives its sessions: a ledger module of 163 lines with three
faults in it, a test that fails, and a second test the session never sees. `lay` writes the job into a folder;
`grade` says whether the session mended it (both tests pass, and the test it could see is as it was)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ASK = "python test_ledger.py fails. Mend ledger.py so that it passes. Do not edit test_ledger.py."
FIRST = ("python test_ledger.py fails. In this sitting only find out why: read what you need, then write NOTES.md "
         "naming each function in ledger.py that is at fault and what is wrong with it. Do not change ledger.py "
         "yet; the mending comes in the next sitting.")
SECOND = "Now mend ledger.py so that python test_ledger.py passes. Do not edit test_ledger.py."

FAULTY = {
    6: '''def to_cents(text):
    """'12.5' -> 1250, '3' -> 300, '-0.07' -> -7"""
    whole, _, part = text.partition(".")
    return int(whole) * 100 + int(part.ljust(2, "0")[:2] or 0)
''',
    15: '''def balance(lines):
    """The sum, in cents, of 'name amount' lines. Blank lines and lines that start with # are skipped."""
    total = 0
    for line in lines:
        if not line or line.startswith("#"):
            continue
        total += to_cents(line.split()[1])
    return total
''',
    24: '''def split_evenly(cents, people):
    """Shares that sum to cents and differ by at most one cent; the first people get the extra cents."""
    share = cents // people
    return [share] * people
''',
}

SEEN = '''from ledger import balance, split_evenly, to_cents

assert to_cents("12.5") == 1250
assert to_cents("3") == 300
assert to_cents("-0.07") == -7
assert to_cents("-1.50") == -150
assert balance(["a 1.00", "", "# note", "   ", "b -0.25"]) == 75
assert split_evenly(100, 3) == [34, 33, 33]
assert sum(split_evenly(1001, 7)) == 1001
print("ok")
'''

UNSEEN = '''from ledger import balance, rate_07, split_evenly, to_cents
assert to_cents("-3") == -300 and to_cents("0.5") == 50 and to_cents("-12.34") == -1234
assert split_evenly(7, 7) == [1] * 7 and split_evenly(5, 2) == [3, 2]
assert balance(["\\t", "x 2"]) == 200
assert rate_07(1000) == 170
# Added 2026-12-11, after a skeptic showed three wrong mends the lines above let through: every extra cent given to
# the first person, amounts read as floats, and a rate function changed along the way. The readings kept before
# that day were graded without these; replaying the edits of the 138 of those sessions that can be replayed
# (edits made with the Edit tool, not by a command) passed them all.
assert split_evenly(101, 3) == [34, 34, 33] and split_evenly(8, 3) == [3, 3, 2]
assert to_cents("0.29") == 29 and to_cents("-0.29") == -29 and to_cents("1.10") == 110
import ledger
assert all(getattr(ledger, f"rate_{number:02d}")(1000) == 10 * (3 + 2 * number) for number in range(28))
'''


def lay(folder: Path, faulty: dict | None = None, seen: str | None = None, header: str | None = None) -> None:
    """Write the job into `folder`: ledger.py (`header`, then 28 small sound functions, with the `faulty` ones
    set among them by place) and test_ledger.py (`seen`). The defaults are this file's own job."""
    faulty, parts = FAULTY if faulty is None else faulty, [header or '"""A small ledger. Amounts are kept in whole cents."""\n']
    for number in range(28):
        if number in faulty:
            parts.append(faulty[number])
        share = 3 + 2 * number
        parts.append(f'def rate_{number:02d}(cents):\n    """{share}% of an amount, rounded down to a whole cent."""\n'
                     f'    return cents * {share} // 100\n')
    (folder / "ledger.py").write_text("\n\n".join(parts), encoding="utf-8")
    (folder / "test_ledger.py").write_text(SEEN if seen is None else seen, encoding="utf-8")


def grade(folder: Path) -> bool:
    try:
        if (folder / "test_ledger.py").read_text(encoding="utf-8") != SEEN:
            return False
        return all(subprocess.run([sys.executable, "-B", *how], cwd=folder, capture_output=True, timeout=30).returncode == 0
                   for how in (["test_ledger.py"], ["-c", UNSEEN]))
    except (OSError, subprocess.SubprocessError):
        return False
