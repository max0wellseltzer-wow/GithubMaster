"""projection-check - find claims about other people's wants or beliefs stated without evidence (backs projection-check).

A claim about another mind is an AGENT (Max, he, she, they, people, users, the team, everyone, investors, traders,
the market, the crowd, the other session, a capitalised name ...) followed within two words by a MENTAL verb (wants,
thinks, believes, needs, likes, hates, expects, prefers, feels, knows, hopes, fears, would want, will love, cares
about ...). It is EVIDENCED when the same or the next sentence carries a quote, a reporting verb (said, asked, told,
wrote, posted, confirmed, requested), a source (per, according to, [REAL ...], P12, #41) or a measurement (survey,
poll, data, measured); otherwise it is PROJECTED. First-person wants ("I want") are not projections. A market or
crowd "wanting" something is flagged as ANTHROPOMORPHIC. Heuristic patterns.

    python projection_check.py handoff.md
    python projection_check.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import load_subject, view, run_cli, report, PROBES, sentences, STOP  # noqa: E402

KINDS = {"text", "plan"}
AGENT = (r"(?P<agent>\b(?:Max|he|she|they|people|users?|the user|the team|everyone|everybody|nobody|investors|traders|"
         r"the market|markets|the crowd|customers|readers?|the other sessions?|other sessions?|the cloud session|"
         r"the reviewer|Claude)\b|\b(?-i:[A-Z][a-z]{2,})(?= (?:\w+ )?(?:wants?|thinks?|believes?|needs?|likes?|expects?|prefers?)\b))")
MIND = (r"(?P<verb>wants?|wanted|thinks?|thought|believes?|believed|needs?|likes?|liked|hates?|expects?|prefers?|"
        r"feels?|knows?|hopes?|fears?|intends?|cares? about|would (?:want|like|prefer|love|hate)|will (?:want|love|hate|like)|"
        r"is (?:happy|angry|annoyed|worried|tired|excited) (?:with|about|by)|is going to want)\b")
CLAIM = re.compile(AGENT + r"\s+(?:\w+\s+){0,2}?" + MIND, re.I)
EVID = re.compile(r"[\"“][^\"”]{3,}[\"”]|\b(?:said|says|asked|told|wrote|writes|replied|posted|stated|"
                  r"requested|confirmed|per|according to|survey\w*|poll\w*|data shows|measured|interview\w*)\b|"
                  r"\[REAL[^\]]*\]|\bP\d+\b|#\d+", re.I)
MARKETISH = re.compile(r"market|crowd", re.I)
NOT_AGENT = {"The", "This", "That", "These", "Those", "It", "If", "We", "I", "Our"}
NOT_NAME = {"you", "actually", "please", "maybe", "still", "now", "really", "yes", "okay", "ok", "everything", "something"}


def apply(subject, kind=None, **opts) -> dict:
    kind, value = load_subject(subject, kind)
    if kind not in KINDS:
        raise ValueError(f"projection-check reads {sorted(KINDS)}, not {kind}")
    sents = list(value) if kind == "plan" else sentences(value)
    if not any(re.search(r"[A-Za-z]{3}", s) for s in sents):
        raise ValueError("no sentences to read")
    f, agents, proj = [], {}, 0
    for i, s in enumerate(sents):
        nxt = sents[i + 1] if i + 1 < len(sents) else ""
        for m in CLAIM.finditer(s):
            ag = m.group("agent")
            a = ag.lower()                                  # skip sentence-start words and "you", keep he/she/they
            if ag in NOT_AGENT or a in NOT_NAME or (a in STOP and a not in ("he", "she", "they")):
                continue
            ev = EVID.search(s) or EVID.search(nxt)
            tag = "EVIDENCED" if ev else "PROJECTED"
            if MARKETISH.search(ag):
                tag = "ANTHROPOMORPHIC" if not ev else tag
            proj += tag != "EVIDENCED"
            agents[ag.lower()] = agents.get(ag.lower(), 0) + (tag != "EVIDENCED")
            f.append({"what": f"{tag:15s} #{i + 1} {ag} {m.group('verb')}: {s.strip()[:90]}"
                              + (f"  (evidence: '{ev.group(0)[:30]}')" if ev else ""),
                      "tag": tag, "agent": ag, "verb": m.group("verb").lower(), "sentence": i + 1})
    f.sort(key=lambda r: (r["tag"] == "EVIDENCED", r["sentence"]))
    top = max(agents, key=agents.get) if agents and max(agents.values()) else None
    summary = (f"{len(f)} claim(s) about other minds: {proj} without evidence, {len(f) - proj} evidenced"
               + (f"; most projected-on: {top} ({agents[top]})" if top else ""))
    return view("projection-check", kind, f, summary, claims=len(f), projected=proj, top_agent=top)


def _selftest() -> bool:
    ok = {}
    v = apply(PROBES["text"])
    ok["probe: 'Max wants it fast.' is PROJECTED (no quote or source)"] = any(
        r["agent"] == "Max" and r["tag"] == "PROJECTED" for r in v["findings"])
    e = apply('Max asked for a family of lenses. He wants them real, "no more junk skills" he wrote.')
    ok["planted: a want with a quote and 'wrote' is EVIDENCED"] = e["findings"][0]["tag"] == "EVIDENCED"
    m = apply("The market wants a rate cut. Traders believe the dip is over.")
    ok["planted: the market 'wanting' is ANTHROPOMORPHIC; traders believing is PROJECTED"] = (
        [r["tag"] for r in m["findings"]] == ["ANTHROPOMORPHIC", "PROJECTED"])
    ok["first person is not a projection"] = apply("I want the cache rebuilt. We need it by noon.")["stats"]["claims"] == 0
    nx = apply("Users prefer the dark theme. The 2026 survey of 400 users showed it.")
    ok["evidence in the next sentence counts"] = nx["findings"][0]["tag"] == "EVIDENCED"
    ok["capitalised names are agents; a lower-case thing needing something is not"] = (
        apply("Alice thinks the edge is real.")["findings"][0]["agent"] == "Alice"
        and apply("the cache needs a rebuild.")["stats"]["claims"] == 0)
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) refused"] = False
    except ValueError:
        ok["planted bad input (series) refused"] = True
    return report(ok)


def main(argv):
    return run_cli("projection-check", apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
