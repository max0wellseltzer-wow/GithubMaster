"""tacit-knowledge - actions a log repeats that no written rule mentions (backs tacit-knowledge).

    python tacit_knowledge.py --selftest
    python tacit_knowledge.py <log file|text> [--opt rules=<rules file>] [--json]
Each log line/sentence is reduced to an action key 'verb object' (crude lemmas). Keys done at least min_count times
are checked against the rules text: a key whose verb and object never share a rule sentence is TACIT - a habit the
workers have that nobody wrote down. Without rules every repeated action is reported as unwritten.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, STOP, load_subject, report, run_cli, sentences, view, words  # noqa: E402

NAME = "tacit-knowledge"
IRREG = {"ran": "run", "reran": "rerun", "wrote": "write", "made": "make", "took": "take", "got": "get", "did": "do",
         "built": "build", "rebuilt": "rebuild", "sent": "send", "left": "leave", "kept": "keep", "found": "find",
         "read": "read", "set": "set", "put": "put", "cut": "cut", "began": "begin", "went": "go", "saw": "see"}
VERBS = set("""run rerun write make take get do build rebuild send keep find read set put cut begin go see check clear
delete restart reset kill pull push merge commit land test fix copy move rename archive tag claim release download
upload fetch refresh rebase stash revert backup back close open start stop wait sleep retry skip load save drop add
remove update install launch clean verify grep scan post reply ask""".split())
NOUNISH_DROP = STOP | {"again", "first", "then", "now", "manually", "quickly", "also"}


def lemma(w: str) -> str:
    w = w.lower()
    if w in IRREG:
        return IRREG[w]
    for suf, rep in (("ied", "y"), ("ies", "y"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            base = w[: -len(suf)] + rep
            for cand in (base, base + "e", base[:-1] if len(base) > 3 and base[-1] == base[-2] else base):
                if cand in VERBS:
                    return cand
            return base if suf in ("s", "es") else w
    return w


def actions(line: str) -> list:
    ws = words(line)
    out = []
    for i, w in enumerate(ws):
        v = lemma(w)
        if v in VERBS:
            obj = next((lemma(x) for x in ws[i + 1:i + 5] if x not in NOUNISH_DROP and len(x) > 2), None)
            if obj:
                out.append(f"{v} {obj}")
    return out


def apply(subject, kind=None, rules: str = "", min_count: float = 2, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        lines = val
    elif k == "text":
        lines = [ln for ln in val.splitlines() if ln.strip()]
        lines = [s for ln in lines for s in sentences(ln)]
    else:
        raise ValueError(f"{NAME} reads a log (text or lines), not {k}")
    if not lines:
        raise ValueError(f"{NAME} needs a non-empty log")
    rules_text = load_subject(rules, "text")[1] if rules else ""
    rule_sents = [{lemma(w) for w in words(s)} | set(words(s)) for s in sentences(rules_text)] if rules_text else []
    counts, where = {}, {}
    for i, ln in enumerate(lines):
        for a in set(actions(ln)):
            counts[a] = counts.get(a, 0) + 1
            where.setdefault(a, []).append(i)
    f, tacit, written = [], 0, 0
    for a, n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0])):
        if n < min_count:
            continue
        v, o = a.split(" ", 1)
        covered = any(v in rs and (o in rs or o + "s" in rs) for rs in rule_sents)
        tacit += not covered
        written += covered
        f.append({"what": f"{'TACIT' if not covered else 'written'}: '{a}' done {n}x (lines {where[a][:6]})"
                          + ("" if covered else " - no rule mentions it"), "action": a, "count": n, "tacit": not covered})
    f.sort(key=lambda d: (not d["tacit"], -d["count"]))
    note = "" if rules_text else " (no rules supplied - every repeat counts as unwritten)"
    return view(NAME, "text", f, f"{tacit} tacit habits and {written} written ones among {len(counts)} distinct actions "
                f"in {len(lines)} log lines{note}", tacit=tacit, written=written, distinct_actions=len(counts))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["text"], kind="text")
    ok["probe: runs and finds no repeated action in a 7-sentence note"] = p["stats"]["tacit"] == 0 and p["stats"]["distinct_actions"] >= 1
    log = ("restarted the VPN before the nightly run\ncleared the cache folder\nrestart vpn again\n"
           "ran the screener\nrestarting the VPN fixed it\nran the screener\ncleared cache\n")
    rules = "Run the screener after the cache is rebuilt. Never push without checks."
    q = apply(log, rules=rules)
    tac = {d["action"]: d for d in q["findings"] if d["tacit"]}
    ok["planted habit 'restart vpn' (3x, no rule) is TACIT and ranked first"] = (
        q["findings"][0]["action"] == "restart vpn" and q["findings"][0]["count"] == 3)
    ok["'clear cache' is tacit: the rule names the cache but never clearing it"] = "clear cache" in tac
    ok["'run screener' is covered by the written rule"] = any(d["action"] == "run screener" and not d["tacit"] for d in q["findings"])
    ok["lemmas fold restarted/restarting/restart and ran/run"] = lemma("restarted") == lemma("restarting") == "restart" and lemma("ran") == "run"
    ok["min_count filters one-off actions"] = apply("pushed the branch\nmerged main", min_count=2)["findings"] == []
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
