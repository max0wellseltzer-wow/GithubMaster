"""deck effects: what Deck added to or cut from a session's context, counted where Deck does it (deck/effects.py).

  deck effects [TRANSCRIPT_OR_STREAM] [--sid S] [--home DIR] [--cpt N]
        the ledger's totals; with a transcript (or claude -p stream-json log), each change times the turns that
        re-read it, in tokens (characters per token fitted on the session's own logged usage unless --cpt is given)
"""
import json

from deck.base import args
from deck import carried, effects

USAGE = "[TRANSCRIPT_OR_STREAM] [--sid S] [--home DIR] [--cpt N]"
JOB = "pass"
EXAMPLES = [(["--home", "/nonexistent-deck-home"], "no changes")]  # (argv, text the output holds)


def run(a: list, as_json: bool) -> int:
    sid, home = args.flag(a, "--sid", ""), args.flag(a, "--home", "")
    cpt = float(args.flag(a, "--cpt", "0") or 0)
    rows = effects.rows(home, sid)
    if a:
        d = carried.direct_file(rows, a[0], cpt)
        print(json.dumps(d, indent=1) if as_json else carried.text(d))
        return 0
    tot = {"changes": len(rows), "chars_added": sum(int(r.get("add") or 0) for r in rows),
           "chars_cut": sum(int(r.get("cut") or 0) for r in rows), "sessions": len({r.get("sid") for r in rows})}
    if as_json:
        print(json.dumps(tot, indent=1))
    elif not rows:
        print(f"no changes recorded in {home or effects.home()}/effects.jsonl")
    else:
        print(f"{tot['changes']} changes in {tot['sessions']} sessions: {tot['chars_added']:,} characters added, "
              f"{tot['chars_cut']:,} cut. Give a transcript to price them in tokens re-read.")
    return 0
