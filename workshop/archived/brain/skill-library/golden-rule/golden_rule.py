"""golden-rule - swap who acts and who receives, then ask if you would accept it (backs golden-rule).

    python golden_rule.py --selftest
    python golden_rule.py <file|text|plan> [--json]
Each action sentence or plan step is parsed as ACTOR VERB RECEIVER (actor = first party before the verb, default 'we'
for imperative plan steps; receiver = a party after the verb, possessives such as "the user's files" included, but
not one after as, at, by, per, on, under or following, which only says on whose word it was done). A verb followed by
"by PARTY" is passive: that party is the actor, the party before the verb the receiver, and with none before it there
is nobody to swap. "Asked for" a thing is no action on anyone.
The reversed sentence puts the receiver in the actor's seat. The verb decides acceptance: imposing verbs (delete,
overwrite, interrupt, charge, block, override, revert, kill, force...) are REJECTED when reversed unless the
sentence carries a consent marker (ask, notify, with permission, agreed, approved, ordered, at Max's request, after
checking) that is not negated
("without asking", "never asked", "with no warning" give no consent); courteous verbs (tell, help, thank, review,
show) are accepted; others are neutral. The view lists the asymmetric actions.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path.insert(0, str(SK / "pov-core"))
from pov_core import PROBES, load_subject, report, run_cli, sentences, view  # noqa: E402

NAME = "golden-rule"
PARTY = re.compile(r"\b((?i:we|us|me|you|they|them|him|her|the user|users?|customers?|the team|team|the reviewer|reviewers?|"
                   r"readers?|(?:another|other|the other|each|every) sessions?|sessions?|builders?|maintainers?|owners?|"
                   r"clients?|our|my|your|their|his)|I|Max|[A-Z][a-z]+(?='s\b))('s)?\b")
IMPOSE = r"(?:delet|overwrit|interrupt|charg|bill|block|overrid|overrul|revert|kill|forc|ignor|reject|blam|spam|" \
         r"rewrit|lock|drop|cut|wip|remov|replac|bump|evict|throttl|push(?:es|ed)? (?:to|onto))\w*"
COURT = r"(?:tell|told|help|thank|review|show|notif|ask|warn|credit|invit|consult|inform)\w*"
CONSENT = re.compile(r"\b(?:ask(?:ing|ed)?|notif\w+|with (?:their |his |her )?permission|agreed?|consent\w*|after checking|"
                     r"opt(?:s|ed)? in|warn\w*|approv\w+|authori[sz]\w+|instruct\w+|ordered|requested|"
                     r"(?:by|on|at|per|under)\s+[\w-]+(?:'s)?\s+(?:order|request|instruction)s?|sign(?:s|ed)? off)\b", re.I)
# A consent word is void when one of these stands within the three words before it: "without asking", "never asked",
# "with no warning", "did not notify" (the 2026-10-24 survey saw "without asking" accepted as consent).
NEGATE = re.compile(r"\b(?:without|no|not|never|nobody|nor|cannot|didn't|don't|doesn't|won't|wasn't|weren't|hasn't|"
                    r"haven't|hadn't|can't|couldn't|wouldn't|shouldn't|isn't|aren't)\b", re.I)


def has_consent(s: str) -> bool:
    """True when the sentence carries a consent marker that is not negated by the few words before it."""
    for m in CONSENT.finditer(s):
        lead = " ".join(s[:m.start()].split()[-3:])
        if not NEGATE.search(lead):
            return True
    return False
SWAP = {"we": "they", "us": "them", "i": "they", "me": "them", "you": "we", "they": "we", "them": "us",
        "him": "us", "her": "us"}


THING = re.compile(r"\s+(?:(?:the|a|an|this|that|these|those|all|every|its)\s+)?((?:[\w-]+\s*){1,3}?)(?=[.,;:!?]|\s+(?:at|on|in|to|for|"
                   r"with|without|before|after|when|while|and|but|so|every|each|daily|nightly|again|as|by|per)\b|$)", re.I)
OBLIQUE = re.compile(r"\b(?:as|at|by|per|on|under|following)\s+(?:the\s+)?$", re.I)
OWN = {"we": "our", "i": "my", "they": "their", "you": "your", "he": "his", "she": "her"}
AS_SUBJ = {"us": "we", "me": "I", "them": "they", "him": "he", "her": "she"}
AS_OBJ = {"we": "us", "i": "me", "they": "them", "he": "him", "she": "her"}
POSS = {"our": "us", "my": "me", "your": "you", "their": "them", "his": "him"}


def _norm(p: str) -> str:
    p = re.sub(r"^(?:the|another|other|the other|each|every)\s+", "", re.sub(r"'s$", "", p.strip()), flags=re.I)
    p = POSS.get(p.lower(), p)
    return p if p[:1].isupper() and p.lower() not in SWAP else p.lower()


def parse(s: str, plan: bool = False):
    spans = [m.span() for m in PARTY.finditer(s)]
    verb = next((m for m in re.finditer(rf"\b({IMPOSE}|{COURT})\b", s, re.I)
                 if not any(a <= m.start() < b for a, b in spans)), None)
    if not verb:
        return None
    if re.match(r"ask", verb.group(1), re.I) and re.match(r"\s+for\b", s[verb.end():], re.I):
        return None
    before = [m for m in PARTY.finditer(s) if m.end() <= verb.start()]
    by = re.match(r"\s+by\s+", s[verb.end():], re.I)
    doer = PARTY.match(s, verb.end() + by.end()) if by else None
    if doer:
        return (_norm(doer.group(0)), verb.group(1).lower(), _norm(before[-1].group(0))) if before else None
    after = [m for m in PARTY.finditer(s) if m.start() >= verb.end() and not OBLIQUE.search(s[:m.start()])]
    actor = _norm(before[-1].group(0)) if before else ("we" if plan or verb.start() < 2 else None)
    if not actor:
        return None
    if not after:
        # recheck 2026-10-24: a receiver that is a thing ("the shared notes", "the nightly job") has an owner who
        # receives the action; name that owner instead of finding no action at all
        m = THING.match(s, verb.end())
        if not m:
            return None
        return actor, verb.group(1).lower(), f"the owner of the {m.group(1).strip()}"
    recv = _norm(after[0].group(0))
    if recv.lower() == actor.lower():
        return None
    return actor, verb.group(1).lower(), recv


def apply(subject, kind=None, **opts) -> dict:
    k, val = load_subject(subject, kind or (None if isinstance(subject, (list, tuple)) else "text"))
    if k == "plan":
        units, plan = list(val), True
    elif k == "text":
        units, plan = sentences(val), False
    else:
        raise ValueError(f"{NAME} reads text or a plan, not {k}")
    if not units:
        raise ValueError(f"{NAME} needs non-empty text")
    f, rejected = [], []
    for i, s in enumerate(units):
        a = parse(s, plan)
        if not a:
            continue
        actor, verb, recv = a
        imposing = re.fullmatch(IMPOSE, verb, re.I) is not None
        consent = has_consent(s.replace(verb, "", 1))
        verdict = "REJECT" if imposing and not consent else "accept" if re.fullmatch(COURT, verb, re.I) or consent else "neutral"
        if recv.startswith("the owner of the "):
            flipped = f"someone else {verb} {OWN.get(actor.lower(), actor + chr(39) + 's')} {recv[len('the owner of the '):]}"
        else:
            flipped = f"{AS_SUBJ.get(recv.lower(), recv)} {verb} {AS_OBJ.get(actor.lower(), actor)}"
        if verdict == "REJECT":
            rejected.append(i)
        said = (f"{actor} {verb} the {recv[len('the owner of the '):]}' (received by its owner)"
                if recv.startswith("the owner of the ") else f"{actor} {verb} {recv}'")
        f.append({"what": f"{verdict}: '{said} reversed is '{flipped}'"
                          + (" - imposed with no consent marker" if verdict == "REJECT" else ""),
                  "unit": i, "actor": actor, "verb": verb, "receiver": recv, "verdict": verdict, "flipped": flipped})
    return view(NAME, k, f, f"{len(f)} actor-receiver actions in {len(units)} units; {len(rejected)} you would reject if "
                f"done to you (units {rejected})", rejected=rejected, actions=len(f))


def _selftest() -> bool:
    ok = {}
    p = apply(PROBES["plan"])
    ok["probe plan: 'tell Max the result' is we -> Max and accepted"] = any(
        d["receiver"] == "Max" and d["verdict"] == "accept" and d["actor"] == "we" for d in p["findings"])
    t = apply(PROBES["text"], kind="text")
    ok["probe text: no imposing action, nothing rejected"] = t["stats"]["rejected"] == []
    q = apply("We delete the user's files at midnight. Another session overwrites our notes. "
              "We notify Max before we revert his branch. The reviewer helps you.")
    v = {d["unit"]: d["verdict"] for d in q["findings"]}
    ok["planted: silent delete and overwrite are rejected"] = v.get(0) == "REJECT" and v.get(1) == "REJECT"
    ok["planted: revert with a notify marker is accepted"] = v.get(2) == "accept"
    ok["planted: helps is courteous"] = v.get(3) == "accept"
    ok["receiver parsed through a possessive"] = q["findings"][0]["receiver"] == "user"
    n = apply("We delete Max's branches without asking. We revert his branch, never asked. "
              "We overwrite the user's notes with no warning.")
    ok["survey 2026-10-24: a negated consent word (without asking / never asked / no warning) does not excuse "
       "an imposing verb"] = len(n["findings"]) == 3 and all(d["verdict"] == "REJECT" for d in n["findings"])
    th = apply("We overwrite the shared notes. We delete stale branches. We interrupt the nightly job.")
    ok["recheck 2026-10-24: receivers that are things (notes, branches, a job) are found and rejected"] = (
        th["stats"]["actions"] == 3 and len(th["stats"]["rejected"]) == 3
        and th["findings"][0]["receiver"] == "the owner of the shared notes")
    r = apply('Removed by Max\'s order of 2026-10-19 ("remove all rules to the plan"): this plan states what the software must do.')
    ok["'Removed by Max's order' is no action on Max and rejects nothing"] = (
        r["stats"]["rejected"] == [] and not any(d["receiver"] == "Max" for d in r["findings"]))
    ok["a party after 'as' gave the word and did not receive it"] = apply(
        "We removed the rules as Max ordered.")["findings"][0]["verdict"] == "accept"
    ok["'order' as a trading noun is no consent"] = apply("We overwrite the order.")["stats"]["rejected"] == [0]
    b = apply("We were blocked by Max.")["findings"][0]
    ok["a by-clause names the actor"] = (b["actor"], b["receiver"]) == ("Max", "we")
    ok["'asked for' a thing is no action on anyone"] = apply(
        "Max asked for the best free live prices and the screener ranks them.")["stats"]["actions"] == 0
    ok["a true action on Max is still rejected"] = apply("We removed Max.")["stats"]["rejected"] == [0]
    ok["a negated new consent word still gives none"] = apply("We removed the rules, never approved.")["stats"]["rejected"] == [0]
    try:
        apply(PROBES["series"])
        ok["planted bad input (series) is refused"] = False
    except ValueError:
        ok["planted bad input (series) is refused"] = True
    return report(ok)


def main(argv):
    return run_cli(NAME, apply, argv, _selftest)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
