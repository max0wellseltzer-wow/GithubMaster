"""cage-match's engine: the three obvious answers are written down, then made illegal; what gets out must still be true.

    burn     gate: RIVER.json {"question", "defaults": [three real answers], "anchor": command that says an answer holds,
             "locks": [at most two restrictions]}; the anchor must fail on an empty answer, or it checks nothing
    holds    gate: ANSWER.md passes the anchor and is far from the burned three in words; then EYE.md is dealt: the three ideas in
             a shuffled order, the answer and a paraphrase of one default ("echo", written at the burning), unmarked
    eye      gate: EYE.json, from a reader who saw only EYE.md: which idea each text is, or 0. One who misses the paraphrase is
             not listened to
    judge    `severe` (the anchor holds, and that reader knows the answer for none of the three) or `practice` (it is one of
             them in new clothes)

Distance is one minus the largest cosine between a default's words and the answer's (whole, or any stretch as long as the default),
the question's own words left out. It counts words, not ideas: a default retold in synonyms is far by this measure, which is why a reader is asked.
The anchor command reads the answer's path from {answer}. From Max's CAGEWRIGHT: KILL, LOCK, ANCHOR, never more than three.
"""

from __future__ import annotations

import json
import random
import re
from collections import Counter
from math import sqrt

from workkit import Bench, Job, done, flow, main, tail, word_list

DULL = set("the and for with that this from into your you are not but its has have will can one all any each use uses used than then "
           "when what which who how why because would could should there their they more most only also".split())


def bag(text: str, without: set) -> Counter:
    return Counter(re.sub(r"(ing|ed|es|s)$", "", w) for w in word_list(text) if w not in DULL and w not in without)


def near(a: Counter, b: Counter) -> float:
    dot = sum(a[w] * b[w] for w in a.keys() & b.keys())
    return dot / (sqrt(sum(v * v for v in a.values())) * sqrt(sum(v * v for v in b.values())) or 1)


def nearest(answer: str, default: str, without: set) -> float:
    """How near the answer comes to a default anywhere: whole, and in any stretch as long as the default, so padding buys no distance."""
    words, size, theirs = answer.split(), len(default.split()), bag(default, without)
    spans = [answer, *(" ".join(words[i:i + size]) for i in range(0, max(1, len(words) - size + 1), 5))]
    return max(near(bag(span, without), theirs) for span in spans)


def burn(job: Job) -> None:
    river = job.load("RIVER.json")
    defaults, locks, anchor, asked = river.get("defaults") or [], river.get("locks") or [], river.get("anchor", ""), set(word_list(river.get("question", "")))
    bad = ["it needs the question"] * (len(asked) < 3) + [f"{len(defaults)} defaults: three, each a real answer you would give"] * (len(defaults) != 3)
    bad += [f"a default of {len(d.split())} words is a label, not an answer (25 at least)" for d in defaults if len(d.split()) < 25]
    bags = [bag(d, asked) for d in defaults]
    bad += [f"defaults {i + 1} and {j + 1} are one answer said twice" for i in range(len(bags)) for j in range(i) if near(bags[i], bags[j]) > 0.8]
    bad += [f"{len(locks) + 1} restrictions with the kill: past three it is ritual"] * (len(locks) > 2)
    echo = river.get("echo") or {}
    if echo.get("of") not in (1, 2, 3) or len(str(echo.get("text", "")).split()) < 25:
        bad.append('it needs "echo": {"of": 1, 2 or 3, "text": that default said again in quite other words, 25 or more}')
    elif len(defaults) == 3 and 1 - near(bag(echo["text"], asked), bag(defaults[echo["of"] - 1], asked)) < 0.4:
        bad.append("the echo repeats the default's own words: say the same idea so that only its meaning gives it away")
    if "{answer}" not in anchor:
        bad.append("the anchor must read {answer}, the path of the answer")
    elif not bad:
        empty = job.save("sealed/empty.md", "\n")
        code, said, _ = job.sh(anchor.replace("{answer}", f'"{empty.as_posix()}"'))
        job.save("sealed/empty.txt", said)
        if code == 0:
            bad.append("the anchor passes an empty answer, so it holds nothing")
        junk = job.save("sealed/junk.md", "banana kumquat sofa pelican tractor " * 12 + "\n")
        if code and job.sh(anchor.replace("{answer}", f'"{junk.as_posix()}"'))[0] == 0:
            bad.append("the anchor passes `banana kumquat sofa ...`, so it holds nothing: let it look for what the question demands")
    if not bad:
        job.hold("RIVER.json")
    done("refused" if bad else "done", *bad, f"{len(defaults)} answers burned, {len(locks)} locks" if not bad else "no cage yet")


def holds(job: Job) -> None:
    river, answer = job.load("RIVER.json"), job.text("ANSWER.md")
    asked = set(word_list(river["question"]))
    close = [nearest(answer, d, asked) for d in river["defaults"]]
    far, which = 1 - max(close), close.index(max(close)) + 1
    code, said, _ = job.sh(river["anchor"].replace("{answer}", f'"{(job.dir / "ANSWER.md").as_posix()}"'))
    card = f"word distance {far:.2f} (nearest: default {which}), anchor {'holds' if code == 0 else 'does not hold'}"
    job.save("CARD.json", {"distance": round(far, 3), "nearest": which, "holds": code == 0, "round": job.vars.get("round")})
    if code:
        same = said == job.text("sealed/empty.txt")
        done("refused", tail(said), *["the anchor said the very same of an empty file: can it pass at all? Run it by hand on an answer that should"] * same, card)
    if len(answer.split()) < 25:
        done("refused", f"{len(answer.split())} words: not yet an answer", card)
    if far < job.var("distance", 0.65):
        done("refused", f"it is default {which} in other words", card)
    # far in words is not far in ideas: a reader who saw none of this says whether it is one of the three, and is tested on the way
    deal = random.Random(flow.sha(answer))
    order, flip = deal.sample(range(3), 3), deal.random() < 0.5
    two = [answer, river["echo"]["text"]]
    job.save("sealed/eye.json", {"order": order, "answer": "Q" if flip else "P", "echo_of": order.index(int(river["echo"]["of"]) - 1) + 1})
    p, q = two[::-1] if flip else two
    job.save("EYE.md", f"# {river['question']}\n\nThree ideas:\n\n" + "".join(f"## {n}\n\n{river['defaults'][at]}\n\n" for n, at in enumerate(order, 1))
             + f"Two texts:\n\n## P\n\n{p.strip()}\n\n## Q\n\n{q.strip()}\n")
    done("done", card)


def eye(job: Job) -> None:
    seen, key = job.load("EYE.json"), json.loads(job.text("sealed/eye.json"))
    said = {k: seen.get(k) if isinstance(seen, dict) else None for k in ("P", "Q")}
    if any(v not in (0, 1, 2, 3) for v in said.values()):
        done("refused", 'EYE.json is {"P": n, "Q": n, "why": "..."}: the number of the idea a text is, in whatever words, or 0 when it is none of the three')
    echo = "P" if key["answer"] == "Q" else "Q"
    if said[echo] != key["echo_of"]:
        (job.dir / "EYE.json").unlink()
        done("refused", "one of the two texts was a known idea in new words, and this reader did not see it: ask another reader, and do not tell them why")
    done("done", "the reader knew the planted one")


def judge(job: Job) -> None:
    card, key, seen = job.load("CARD.json"), json.loads(job.text("sealed/eye.json")), job.load("EYE.json")
    is_ = seen[key["answer"]]
    who = "a reader who knew nothing of this " if seen.get("by") == "helper" else "its own writer, no stranger, "
    line = f"word distance {card['distance']:.2f}, the anchor holds, and {who}" + (
        "says it is none of the three" if not is_ else f"says it is default {key['order'][is_ - 1] + 1} in other words")
    job.save("CARD.json", {**card, "reader": "none of the three" if not is_ else f"default {key['order'][is_ - 1] + 1}"})
    done("practice" if is_ else "severe", line)


def selftest() -> int:
    one = "Cache results in memory with an expiry timer so repeated lookups skip the database entirely and only stale entries cause another slow query to run again later"
    two = "Add a composite index on the customer and date columns so the planner stops scanning every row and reads just the few pages that hold matching orders"
    three = "Buy bigger hardware, meaning faster disks plus extra processors, since throwing money at machines beats paying engineers for weeks of careful tuning work on software"
    b = Bench("cage_match", {"a.txt": "x\n"})
    echo = {"of": 1, "text": "Remember what the last visitor was shown and hand it straight to whoever comes next, going back to storage merely once that copy has grown too old to be trusted"}
    river = {"echo": echo, "question": "How do we make the report page load quickly?", "defaults": [one, two, three], "locks": ["no server"],
             "anchor": "python -c \"import sys; t=open(sys.argv[1]).read(); assert 'report' in t; print('on topic')\" {answer}"}
    b.job.save("RIVER.json", {**river, "defaults": [one, one + " maybe", "Index it"]})
    said = b.expect("a lazy river", burn, "refused", "said twice")
    b.check("a two-word default passed as an answer", "a label, not an answer" in said)
    b.job.save("RIVER.json", {**river, "anchor": "echo {answer}"})
    b.expect("an anchor that passes nothing at all", burn, "refused", "empty answer")
    b.job.save("RIVER.json", {**river, "locks": ["a", "b", "c"]})
    b.expect("four restrictions", burn, "refused", "ritual")
    b.job.save("RIVER.json", river)
    b.expect("a real cage", burn, "done", "3 answers burned")
    b.job.save("RIVER.json", {**river, "echo": {"of": 1, "text": one + " again"}})
    b.expect("an echo that repeats the words", burn, "refused", "own words")
    b.job.save("RIVER.json", river)
    b.expect("a real cage again", burn, "done")
    b.job.save("ANSWER.md", "For the report: " + one.replace("Cache", "Caching").replace("lookups", "lookup"))
    b.expect("a default in new clothes", holds, "refused", "default 1")
    b.job.save("ANSWER.md", "For the report: " + one + " marmalade walrus trombone" * 12)
    b.expect("a default hidden in padding", holds, "refused", "default 1")
    fresh = "Mail everybody last night's numbers printed as one picture before breakfast; nobody opens the report anymore, and whoever wants detail replies asking a human question instead of refreshing"
    b.job.save("ANSWER.md", fresh.replace("report", "thing"))
    b.expect("far and false", holds, "refused", "does not hold")
    b.job.save("ANSWER.md", fresh)
    b.expect("far and true", holds, "done", "holds")
    key = json.loads(b.job.text("sealed/eye.json"))
    other = "P" if key["answer"] == "Q" else "Q"
    b.check("the page for the reader gives the answer away", "ANSWER" not in b.job.text("EYE.md") and "echo" not in b.job.text("EYE.md"))
    b.job.save("EYE.json", {"P": 0, "Q": 0})
    b.expect("a reader who misses the paraphrase", eye, "refused", "ask another reader")
    b.job.save("EYE.json", {other: key["echo_of"], key["answer"]: 0})
    b.expect("a reader who sees it", eye, "done")
    b.expect("none of the three", judge, "severe", "none of the three")
    b.job.save("EYE.json", {other: key["echo_of"], key["answer"]: key["order"].index(1) + 1})
    b.expect("the reader knows it as a default", judge, "practice", "default 2 in other words")
    b.job.save("RIVER.json", {**river, "anchor": "python no-such-file.py {answer}"})
    b.expect("an anchor that can never pass is burned", burn, "done")
    b.expect("and is named at the gate", holds, "refused", "the very same of an empty file")
    return b.end()


if __name__ == "__main__":
    main({"burn": burn, "holds": holds, "eye": eye, "judge": judge}, selftest)
