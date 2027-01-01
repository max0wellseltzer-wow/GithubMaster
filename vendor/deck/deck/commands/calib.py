"""deck calib: characters per token for Deck's estimates, set from logged usage only when it beats / 4 (deck/calib.py).

  deck calib              the ratio in use and where it comes from
  deck calib fit [PATH]... [--days N] [--dry]
        fit on transcripts (default: ~/.claude/projects, last 30 days); written to DECK_HOME/calib.json, in use only
        if it passes bench/calib/PREREG.md's bar. --dry: report, write nothing.
"""
import json

from deck.base import args
from deck import calib

USAGE = "[fit [PATH]... [--days N] [--dry]]"
JOB = "pass"
EXAMPLES = [([], "characters per token")]  # (argv, text the output holds)


def run(a: list, as_json: bool) -> int:
    if a and a[0] == "fit":
        a = a[1:]
        days, dry = float(args.flag(a, "--days", "30")), args.boolean(a, "--dry")
        got = calib.fit(a or None, days, write=not dry)
        print(json.dumps(got, indent=1) if as_json else calib.text(got))
        return 0
    if a:
        print("usage: deck calib " + USAGE)
        return 2
    cpt, src = calib.ratio()
    print(json.dumps({"chars_per_token": cpt, "from": src}) if as_json else f"{cpt:g} characters per token: {src}")
    return 0
