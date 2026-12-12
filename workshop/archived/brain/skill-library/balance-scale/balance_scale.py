"""balance-scale - weigh pros against cons in a two-sided ledger and report the tilt (backs balance-scale).

    python balance_scale.py --selftest
    python balance_scale.py <file|text|plan> [--json]
Each clause (sentences split at ', but', ';', ' however ', ' although ') is put on the PRO pan, the CON pan or left off
by cue words (upside words vs cost/risk words; a 'not'/'no'/'never' in front flips the cue). Weight = 1, x2 for an
intensifier (very, huge, major, much, massive), x0.5 for a softener (slight, small, minor, maybe, a bit), +1 when the
clause carries a number. Tilt = (pro - con) / (pro + con): |tilt| < 0.2 balanced. The PIVOT is the single heaviest
weight whose removal would change the verdict - the item the decision really hangs on.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "balance-scale"
PRO = set("""gain gains faster fast cheaper cheap save saves saving better improve improves improved edge profit profits
upside simple simpler robust win wins helps help works working reliable clean easy easier quick boost benefit
benefits fresh accurate stable strong""".split())
CON = set("""cost costs costly risk risks risky slower slow break breaks broke lose loses loss losses worse fragile complex
downside fail fails failed lost expensive drawdown revises stale delay bug bugs hard harder wrong noisy overfit crash
flaky weak bad problem problems danger""".split())
NEG = {"not", "no", "never", "without", "isn't", "wasn't", "don't", "doesn't", "won't", "hardly"}
UP = {"very", "huge", "major", "much", "massive", "big", "always", "obviously", "really"}
DOWN = {"slight", "slightly", "small", "minor", "maybe", "bit", "little", "somewhat", "perhaps"}
SPLIT = re.compile(r",\s*but\b|;|\bhowever\b|\balthough\b|\bthough\b|\bwhile\b", re.I)


def weigh(clause: str):
    ws = words(clause)
    pro = con = 0
    for i, w in enumerate(ws):
        neg = any(x in NEG for x in ws[max(0, i - 3):i])
        if w in PRO:
            con, pro = (con + 1, pro) if neg else (con, pro + 1)
        elif w in CON:
            pro, con = (pro + 1, con) if neg else (pro, con + 1)
    if pro == con:
        return None, 0.0
    wt = 1.0 * (2 if UP & set(ws) else 1) * (0.5 if DOWN & set(ws) else 1) + (1 if re.search(r"\d", clause) else 0)
    return ("pro" if pro > con else "con"), wt


def verdict(p, c):
    t = 0.0 if p + c == 0 else (p - c) / (p + c)
    return t, "balanced" if abs(t) < 0.2 else "tips PRO" if t > 0 else "tips CON"


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        sents = list(val)
    elif k == "text":
        sents = sentences(val)
    else:
        raise ValueError(f"{NAME} reads text or a plan, not {k}")
    clauses = [c.strip(" ,.") for s in sents for c in SPLIT.split(s) if c and c.strip(" ,.")]
    if not clauses:
        raise ValueError(f"{NAME} needs non-empty text")
    ledger = [(side, wt, c) for c in clauses for side, wt in [weigh(c)] if side]
    P = sum(w for s, w, _ in ledger if s == "pro")
    C = sum(w for s, w, _ in ledger if s == "con")
    tilt, v = verdict(P, C)
    f = [{"what": f"{side.upper()} {wt:g}: {c[:80]}", "side": side, "weight": wt}
         for side, wt, c in sorted(ledger, key=lambda t: (t[0], -t[1]), reverse=False)]
    pivot = None
    for side, wt, c in sorted(ledger, key=lambda t: -t[1]):
        nt, nv = verdict(P - wt * (side == "pro"), C - wt * (side == "con"))
        if nv != v:
            pivot = (side, wt, c, nv)
            break
    if pivot:
        f.append({"what": f"PIVOT: drop the {pivot[0]} '{pivot[2][:60]}' ({pivot[1]:g}) and the scale reads {pivot[3]}", "pivot": True})
    off = len(clauses) - len(ledger)
    return view(NAME, k, f, f"{v} (tilt {tilt:+.2f}): pro {P:g} vs con {C:g} over {len(ledger)} weighed clauses, {off} off the scale",
                pro=P, con=C, tilt=round(tilt, 3), verdict=v)


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: 'revises recent bars' sits on the CON pan"] = any(d.get("side") == "con" and "revises" in d["what"] for d in p["findings"])
    ok["probe: 'Costs are small' is a softened con (weight 0.5 + number 1)"] = any(
        d.get("side") == "con" and "Costs are small" in d["what"] and d["weight"] == 1.5 for d in p["findings"])
    q = apply("The new filter is much faster and cheaper. It is not fragile. However it adds a small risk of overfit.")
    ok["planted: negated con ('not fragile') counts as a pro"] = any(d.get("side") == "pro" and "fragile" in d["what"] for d in q["findings"])
    ok["planted: pros outweigh a softened con, scale tips PRO"] = q["stats"]["verdict"] == "tips PRO" and q["stats"]["con"] == 0.5
    r = apply("It is a big win. It is slow, and it fails often.")
    ok["planted pivot: the heaviest item flips the verdict when removed"] = any(d.get("pivot") and "big win" in d["what"] for d in r["findings"])
    ok["clause split on 'but' puts both halves on their pans"] = apply("It is fast, but it is fragile.")["stats"]["verdict"] == "balanced"
    try:
        apply([1.0, 2.0])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
