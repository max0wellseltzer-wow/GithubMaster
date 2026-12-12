"""pressure-marker - find urgency markers and where time pressure drives decisions (backs the pressure-marker skill).

Each sentence gets a PRESSURE score: +1 per urgency word (asap, urgent, now, immediately, right away, quickly, hurry,
deadline, tonight, no time, can't wait, critical, emergency ...), +1 per '!' (a run counts up to 3), +0.5 per
SHOUTED word (3+ capital letters, not an acronym the text uses 3+ times like BTC). A sentence that also carries a
DECISION verb (decide, launch, ship, merge, delete, stop, choose, buy, sell, deploy, push, land, approve, kill,
switch ...) is a PRESSURED DECISION. The pressure TREND is the least-squares slope over sentence order and the
first-half vs second-half mean: does the text heat up toward its decisions? Heuristic word lists.

    python pressure_marker.py prompt.md
    python pressure_marker.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, slope, mean  # noqa: E402

KINDS = {"text", "plan"}
URGENT = re.compile(r"\b(?:asap|urgent(?:ly)?|now|immediately|right away|quick(?:ly)?|fast|hurry|rush|deadline|tonight|"
                    r"today|no time|can't wait|cannot wait|critical|emergency|at once|before it's too late|time is running out)\b", re.I)
DECIDE = re.compile(r"\b(?:decide[ds]?|launch(?:es|ed)?|ship(?:s|ped)?|merge[ds]?|delete[ds]?|stop(?:s|ped)?|choose|chose|pick|"
                    r"buy|sell|deploy(?:s|ed)?|push(?:es|ed)?|land(?:s|ed)?|approve[ds]?|kill(?:s|ed)?|switch(?:es|ed)?|"
                    r"go with|commit(?:s|ted)?|cancel(?:s|led)?|drop(?:s|ped)?)\b", re.I)


def pressure(s, acronyms=frozenset()):
    urg = [m.group(0).lower() for m in URGENT.finditer(s)]
    bangs = sum(min(3, len(r)) for r in re.findall(r"!+", s))
    shout = [w for w in re.findall(r"\b[A-Z]{3,}\b", s) if w not in acronyms]
    return len(urg) + bangs + 0.5 * len(shout), urg, bangs, shout


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"pressure-marker reads {sorted(KINDS)}, not {kind}")
    sents = [s for s in (value if kind == "plan" else sentences(value)) if re.search(r"[A-Za-z]{2}", s)]
    if not sents:
        raise ValueError("no sentences to read")
    caps = {}
    for w in re.findall(r"\b[A-Z]{3,}\b", " ".join(sents)):
        caps[w] = caps.get(w, 0) + 1
    acr = frozenset(w for w, c in caps.items() if c >= 3)
    P, f = [], []
    for i, s in enumerate(sents, 1):
        p, urg, bangs, shout = pressure(s, acr)
        P.append(p)
        dec = DECIDE.search(s)
        if p > 0:
            tag = "PRESSURED DECISION" if dec else "pressure"
            f.append({"what": f"{tag:18s} #{i} p={p:g} " + ", ".join(
                filter(None, [f"urgent: {'/'.join(urg)}" if urg else "", f"{bangs}x !" if bangs else "",
                              f"shouted: {' '.join(shout[:3])}" if shout else ""]))
                      + (f" | decision '{dec.group(0)}'" if dec else "") + f" | {s.strip()[:70]}",
                      "sentence": i, "pressure": p, "decision": bool(dec)})
    f.sort(key=lambda r: (-r["decision"], -r["pressure"], r["sentence"]))
    tr = slope(P) if len(P) >= 2 else 0.0
    h = len(P) // 2
    first, second = (mean(P[:h]) if h else 0.0), mean(P[h:])
    trend = "RISING" if tr > 0.05 and second > first else "FALLING" if tr < -0.05 and second < first else "FLAT"
    pd = sum(r["decision"] for r in f)
    peak = max(range(len(P)), key=lambda i: P[i]) + 1
    summary = (f"{len(f)}/{len(sents)} sentences under pressure, {pd} pressured decision(s); trend {trend} "
               f"(slope {tr:+.2f}/sentence, halves {first:.2f} -> {second:.2f}); peak #{peak} (p={P[peak - 1]:g})")
    return view("pressure-marker", kind, f, summary, pressured=len(f), pressured_decisions=pd, trend=trend,
                slope=round(tr, 3), peak=peak)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: 'Max wants it fast.' carries pressure"] = any(r["sentence"] == 2 for r in v["findings"])
    ok["probe: 'we stop' is a decision but carries no pressure, so it is not flagged"] = (
        bool(DECIDE.search("If the nightly job fails again, we stop.")) and not any(r["sentence"] == 5 for r in v["findings"]))
    p = apply("The cache is fine. Logs look normal. We should check the feed. Need this ASAP!! Merge it NOW and ship tonight!!!")
    ok["planted: the last sentence is the top PRESSURED DECISION"] = p["findings"][0]["sentence"] == 5 and p["findings"][0]["decision"]
    ok["planted: pressure RISES toward the end"] = p["stats"]["trend"] == "RISING"
    ok["acronyms used 3+ times are not shouting"] = pressure("BTC fell", frozenset({"BTC"}))[3] == [] and pressure("STOP this")[3] == ["STOP"]
    ok["calm text has no pressure"] = apply("We measured it. The result was stored. It looks fine.")["stats"]["pressured"] == 0
    try:
        apply(PROBES["items"])
        ok["planted bad input (items) refused"] = False
    except ValueError:
        ok["planted bad input (items) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("pressure-marker", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
