"""deck published: every artifact and Claude Doc a session made or changed, with its link, newest first.

Kept by Deck's PostToolUse hook (deck/remember/published.py), where the hooks run: a call to an artifact or docs server's
publishing tool. Look here before making a page: a later session finds the earlier one instead of a second copy.
"""
from deck.base import args
from deck.remember import published

USAGE = "[WORDS] [--json] [--n N]"
JOB = "remember"
EXAMPLES = [([], "published")]


def run(a: list, as_json: bool) -> int:
    n = int(args.flag(a, "--n") or 20)
    words = " ".join(x for x in a if not x.startswith("--"))
    if as_json:
        args.out_json(published.read(words, n))
    else:
        print(published.lines(words, n))
    return 0
