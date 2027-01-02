"""selfcheck: at session start, say in plain words what changed around Deck and what is skipped because of it.
What it removes: sessions finding out the hard way (a brace error per event, a dead hook, a sibling repo that is too
old) and spending turns on it. It re-checks only when Python, the OS, Deck's code, brain or Claude's settings changed
(deck/fix/selfcheck.py fingerprint), files only. Max gets one line while a problem lasts; the model hears it once.
Source: deck/fix/selfcheck.py; full list: deck doctor.
"""
NAME = "selfcheck"
ABOUT = "at session start: what changed around Deck (old brain, hidden modules, dead hooks, benched braces), in one line"


def session_start(ev):
    from deck.fix import selfcheck
    return selfcheck.at_start() or None


def cli(args: list) -> int:
    from deck.fix import doctor, selfcheck
    print(doctor.text(selfcheck.quick()))
    return 0
