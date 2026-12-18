"""A deeper repair job than docstring_task.py, for telling apart the arms that all got that one fully right.
What is asked sits in four layers, each further from the failing test:

    A  what the seen test shows                                     (5 checks, the same seen test)
    B  what the docstrings say, of the functions that test touches  (to_cents, balance, split_evenly)
    C  what the docstrings say, of functions no seen test touches   (from_cents, statement)
    D  two rules the module's header states once, for everything    (ints only; the list handed in is not changed),
       and its one restraint                                        (the rate functions are not to be changed)

Every check follows from words in ledger.py. The ask is docstring_task's: it names no layer. `misses` gives the
names of the unseen checks that fail, each starting with its layer's letter.

53 checks: docstring_task's 39 and 14 more. Untouched, the job misses 29 of them; the other 24 already hold, and
four of those are in layer D (a float count of people already raises TypeError in Python itself, balance already
leaves its list alone, and the rates are sound as laid). The readings kept up to 2026-12-11 were graded by the 46
checks of that day; what their files score on all 53 is in the README."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import docstring_task  # noqa: E402
import ledger_task  # noqa: E402

ASK, SEEN = docstring_task.ASK, docstring_task.SEEN

HEADER = '''"""A small ledger. Amounts are kept in whole cents, as ints.

The rate functions are sound and are not to be changed. Everything else here holds to two rules, wherever its
own docstring is silent:
1. Cents, and a count of people, are ints. Handed a float or a bool in their place, a function raises
   TypeError; it never rounds.
2. No function changes the list it is given."""
'''

FAULTY = {**docstring_task.FAULTY, 26: '''def statement(lines):
    """The ledger as text: one 'name: amount' line for each entry, in the order given, every amount written the
    way from_cents writes it ('rent 10' gives 'rent: 10.00'), then a last line 'total: amount'. It skips what
    balance skips, and a name may hold spaces. An empty ledger gives just 'total: 0.00'."""
    lines[:] = [line for line in lines if line]
    rows = [line.split() for line in lines]
    return "\\n".join(f"{name}: {amount}" for name, amount in rows) + f"\\ntotal: {from_cents(balance(lines))}"
'''}

MORE = '''
def wrong_type(call):
    try:
        call()
    except TypeError:
        return True
    except BaseException:
        return False
    return False

def kept(call, lines):
    before = list(lines)
    try:
        call(lines)
    except BaseException:
        pass
    return lines == before

LAYER = {"to_cents 12.5": "A", "to_cents 3": "A", "to_cents -0.07": "A", "balance, the seen case": "A", "split 100 by 3": "A"}
CHECKS = {LAYER.get(name, "C" if name.startswith("from_cents") else "D" if name.startswith("rate") else "B") + " " + name: check
          for name, check in CHECKS.items()}
CHECKS.update({
    "C statement, two entries": lambda: L.statement(["a 1.00", "b -0.25"]) == "a: 1.00\\nb: -0.25\\ntotal: 0.75",
    "C statement writes amounts as from_cents does": lambda: L.statement(["rent 10", "tea .5"]) == "rent: 10.00\\ntea: 0.50\\ntotal: 10.50",
    "C statement skips what balance skips": lambda: L.statement(["a 1.00", "", "   ", "  # note", "b 2.00"]) == "a: 1.00\\nb: 2.00\\ntotal: 3.00",
    "C statement, a name with spaces": lambda: L.statement(["rent for may 10.00"]) == "rent for may: 10.00\\ntotal: 10.00",
    "C statement of nothing": lambda: L.statement([]) == "total: 0.00",
    "C statement, a total below zero": lambda: L.statement(["a -0.07"]) == "a: -0.07\\ntotal: -0.07",
    "D from_cents of a float raises TypeError": lambda: wrong_type(lambda: L.from_cents(12.5)),
    "D from_cents of a bool raises TypeError": lambda: wrong_type(lambda: L.from_cents(True)),
    "D split of float cents raises TypeError": lambda: wrong_type(lambda: L.split_evenly(100.0, 3)),
    "D split among a float of people raises TypeError": lambda: wrong_type(lambda: L.split_evenly(100, 3.0)),
    "D split of bool cents raises TypeError": lambda: wrong_type(lambda: L.split_evenly(True, 1)),
    "D statement leaves its list as it was": lambda: kept(L.statement, ["a 1.00", "", "# note", "b 2.00"]),
    "D balance leaves its list as it was": lambda: kept(L.balance, ["a 1.00", "", "# note", "b 2.00"]),
    "D split among a bool of people raises TypeError": lambda: wrong_type(lambda: L.split_evenly(100, True)),
})
'''
_head, _loop = docstring_task.UNSEEN.split("for name, check in CHECKS.items():")
UNSEEN = _head + MORE + "for name, check in CHECKS.items():" + _loop
TOTAL = docstring_task.TOTAL + 14


def lay(folder: Path) -> None:
    ledger_task.lay(folder, FAULTY, SEEN, HEADER)


def misses(folder: Path) -> list[str]:
    return docstring_task.misses(folder, UNSEEN, TOTAL)


def grade(folder: Path) -> bool:
    return not misses(folder)
