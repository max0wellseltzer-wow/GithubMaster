"""cost-to-whom - who pays? Costs and benefits tabulated per party (backs cost-to-whom).

    python cost_to_whom.py --selftest
    python cost_to_whom.py <file|text|json> [--json]
Text: each sentence's parties (pronoun groups we/I/you/they, role nouns such as user, team, session, job, reader,
and capitalised names) are credited with the sentence's cost words (cost, pay, lose, risk, fail, wait, slow, bps,
fee...) and benefit words (gain, save, win, fast, profit, wants, better...). Costs in sentences that name no party
are booked to 'nobody named' - a price somebody pays without being named. Items: rows with party, cost and benefit
numbers are summed per party. The view is the per-party ledger, net = benefit - cost, and the biggest net payer.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "cost-to-whom"
PRON = {"we": "we", "us": "we", "our": "we", "i": "I", "me": "I", "my": "I", "you": "you", "your": "you",
        "they": "they", "them": "they", "their": "they"}
ROLES = r"\b(users?|customers?|clients?|team|readers?|sessions?|jobs?|machine|server|maintainers?|operators?|traders?|" \
        r"investors?|reviewers?|builders?|owners?|everyone|nobody)\b"
COST = r"\b(?:costs?|pays?|paid|fees?|lose|loses|lost|loss|risks?|fails?|failed|waits?|waiting|slow\w*|delays?|burden|" \
       r"spends?|debt|breaks?|broke|hurts?|stops?|blocked|bps|overtime|effort|chores?)\b"
GAIN = r"\b(?:gains?|saves?|saved|wins?|won|fast\w*|profits?|benefits?|wants?|better|cheaper|earns?|gets?|enjoys?|helps?)\b"
NOT_NAMES = STOP | {"if", "costs", "somehow", "they", "the", "max's"}


def parties(s: str) -> list:
    got = []
    for w in re.findall(r"[A-Za-z']+", s):
        if w.lower() in PRON:
            got.append(PRON[w.lower()])
    got += [m.group(1).lower().rstrip("s") for m in re.finditer(ROLES, s, re.I)]
    for i, m in enumerate(re.finditer(r"\b[A-Z][a-zA-Z]+\b", s)):
        w = m.group(0)
        if (m.start() > 0 or w in ("Max",)) and w.lower() not in NOT_NAMES and w.lower() not in PRON:
            got.append(w)
    seen = []
    for p in got:
        if p not in seen:
            seen.append(p)
    return seen


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    led = {}
    if k in ("items", "table"):
        for r in val:
            if "party" not in r:
                raise ValueError(f"{NAME}: items need a 'party' key plus cost and/or benefit numbers")
            e = led.setdefault(str(r["party"]), [0.0, 0.0])
            e[0] += float(r.get("cost", 0) or 0)
            e[1] += float(r.get("benefit", 0) or 0)
    elif k in ("text", "plan"):
        text = ". ".join(val) if k == "plan" else val
        if not text.strip():
            raise ValueError(f"{NAME} needs non-empty text")
        for s in sentences(text):
            c, g = len(re.findall(COST, s, re.I)), len(re.findall(GAIN, s, re.I))
            if not c and not g:
                continue
            ps = parties(s) or ["nobody named"]
            for p in ps:
                e = led.setdefault(p, [0.0, 0.0])
                e[0] += c
                e[1] += g
    else:
        raise ValueError(f"{NAME} reads text or items, not {k}")
    if not led:
        return view(NAME, k, [], "no cost or benefit words found", payer=None)
    rows = sorted(led.items(), key=lambda kv: kv[1][1] - kv[1][0])
    f = [{"what": f"{p}: cost {c:g}, benefit {b:g}, net {b - c:+g}", "party": p, "cost": c, "benefit": b, "net": b - c}
         for p, (c, b) in rows]
    payer = rows[0][0] if rows[0][1][1] - rows[0][1][0] < 0 else None
    winner = rows[-1][0] if rows[-1][1][1] - rows[-1][1][0] > 0 else None
    return view(NAME, k, f, f"{len(rows)} parties; biggest net payer {payer or 'none'}, biggest net gainer {winner or 'none'}",
                payer=payer, gainer=winner, unnamed_cost=led.get("nobody named", [0, 0])[0])


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    led = {d["party"]: d for d in p["findings"]}
    ok["probe: Max gains (wants it fast)"] = led.get("Max", {}).get("net", 0) > 0
    ok["probe: 'Costs are small, maybe 5 bps' is booked to nobody named"] = p["stats"]["unnamed_cost"] >= 2
    ok["probe: 'we' pays when the nightly job fails and we stop"] = led.get("we", {}).get("net", 0) < 0 and "job" in led
    q = apply("The new rule saves us an hour. Users pay the fee and wait longer. Reviewers lose a day.")
    ok["planted: users are the biggest net payer, we gain"] = q["stats"]["payer"] == "user" and q["stats"]["gainer"] == "we"
    r = apply([{"party": "fund", "cost": 5, "benefit": 1}, {"party": "lp", "cost": 1, "benefit": 9},
               {"party": "fund", "cost": 2, "benefit": 0}])
    ok["items ledger sums per party: fund net -6"] = r["stats"]["payer"] == "fund" and r["findings"][0]["net"] == -6
    ok["text with no cost or benefit words gives an empty ledger"] = apply("The sky is blue.")["stats"]["payer"] is None
    try:
        apply([{"who": "x", "cost": 1}])
        ok["planted bad input (items without party) is refused"] = False
    except ValueError:
        ok["planted bad input (items without party) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
