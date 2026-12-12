"""read_human - read a prompt the way a good colleague reads a message, not the way a compiler reads source
(backs the read-as-human skill).

Pulls out what a person means beyond what they typed:
  goals        "I want / I'm trying to / I need / so that / the point is" -> the purpose behind the asks
  emotion      praise (keep doing this), frustration (stop doing that), urgency
  emphasis     CAPS words, !!!, repeated words, "please I beg" -> priority, not literal content
  hyperbole    "literally hundreds", "for the love of god", "500 skills" when used as a vibe -> scale, not a spec
  soft asks    maybe / I wonder / could we / what if -> an invitation, not an order
  questions    real questions vs rhetorical ones ("why would you ever...?" is a complaint)

    from read_human import human_read
    human_read(prompt)   # -> {goals, praise, frustration, urgency, emphasis, hyperbole, soft_asks, rhetorical, mood}
    python read_human.py --selftest
"""
from __future__ import annotations

import re
import sys

_ADV = r"(?:just |really |only |actually |still |also )?"
GOAL = re.compile(rf"\b(i {_ADV}want(?: you)?(?: to)?|i'm {_ADV}trying to|i am {_ADV}trying to|i {_ADV}need(?: you)? to|"
                  rf"i {_ADV}need|so that|the point is|what i(?:'m| am) after is|i would like(?: to)?|"
                  rf"i'd like(?: to)?)\b\s*([^.!?]+)", re.I)
PRAISE = re.compile(r"\b(amazing|brilliant|perfect|excellent|well done|exactly right|great|wonderful|masterful|"
                    r"wow|love (?:it|this)|keep going|so good)\b", re.I)
FRUSTRATION = re.compile(r"\b(wtf|stop|why would you|you keep|not again|dumbass|dude|i beg|for the love of|"
                         r"shudder|sickens|horrib\w*|wasting)\b", re.I)
URGENT = re.compile(r"\b(asap|now|immediately|right away|real quick|urgent|first)\b", re.I)
HYPER = re.compile(r"\b(literally (?:hundreds|thousands|everything|all)|for the love of (?:god|all that is holy)|"
                   r"millions?|countless|endless|infinite|500 \w+|myriads?)\b", re.I)
SOFT = re.compile(r"\b(maybe|i wonder|could we|what if|might|perhaps|i guess|kind of|probably)\b", re.I)
RHETORICAL = re.compile(r"^(why (?:would|do|are) you|how (?:could|can) you|what (?:the|were you)|wtf)", re.I)


def human_read(prompt: str) -> dict:
    if not isinstance(prompt, str) or not prompt.strip():
        raise ValueError("empty prompt")
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", prompt) if s.strip()]
    caps = [w for w in re.findall(r"\b[A-Z]{3,}\b", prompt) if w not in {"API", "CSV", "PDF", "URL", "UTC", "JSON"}]
    reps = sorted({w for w in re.findall(r"\b(\w+)(?:\s+\1\b)+", prompt, re.I)})
    praise, frus = PRAISE.findall(prompt), FRUSTRATION.findall(prompt)
    out = {"goals": [m.group(2).strip() for m in GOAL.finditer(prompt)],
           "praise": praise, "frustration": frus, "urgency": URGENT.findall(prompt),
           "emphasis": {"caps": caps, "exclaims": len(re.findall(r"!{2,}", prompt)), "repeats": reps},
           "hyperbole": HYPER.findall(prompt),
           "soft_asks": [s for s in sents if SOFT.search(s)],
           "rhetorical": [s for s in sents if s.endswith("?") and RHETORICAL.search(s)]}
    out["mood"] = ("frustrated" if len(frus) > len(praise) else "pleased" if praise else "neutral")
    return out


def _selftest() -> bool:
    ok = {}
    r = human_read("wow you are doing so amazing I just need you to be upfront about when you run out of skill ideas")
    ok["praise read as 'keep doing this', the goal extracted"] = (r["mood"] == "pleased" and
                                                                 any("upfront" in g for g in r["goals"]))
    r2 = human_read("wtf would you ever stop the clense? OMG we must have so many prompts you just choose to quit on.")
    ok["a rhetorical 'why would you' is a complaint, not a question to answer"] = (
        r2["rhetorical"] and r2["mood"] == "frustrated")
    ok["CAPS read as emphasis"] = "OMG" in r2["emphasis"]["caps"]
    r3 = human_read("you are giving me literally hundreds more, for the love of god keep going")
    ok["hyperbole read as scale, not a count"] = len(r3["hyperbole"]) == 2
    r4 = human_read("maybe even some inbetweeners")
    ok["'maybe' is an invitation (soft ask), not an order"] = r4["soft_asks"] == ["maybe even some inbetweeners"]
    ok["urgency is noticed"] = "real quick" in [u.lower() for u in human_read("help me real quick")["urgency"]]
    try:
        human_read("")
        ok["planted bad input (empty prompt) is rejected"] = False
    except ValueError:
        ok["planted bad input (empty prompt) is rejected"] = True
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    import json
    print(json.dumps(human_read(" ".join(argv)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
