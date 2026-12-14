"""sleep.handoff: select a handoff's form (section order and length) on held-out questions; no model is called here.

    python sleep_handoff.py facts.json questions.json [--seed N] [--rounds N]
    python sleep_handoff.py --selftest

facts.json = {"section": ["line", ...]}; questions.json = [{"q": "...", "a": "text the right line holds"}].
A form = the sections in an order, each with a line cap; render() makes the handoff. A reader answers a question from a
handoff: here a plain one (the line sharing most words with the question), so the harness is free and repeatable.
The questions are split by a hash of their text: the even half is the writer's (selection sees only it), the odd half
is held out and used once, at the end, to compare the winner with the starting form (every section, no cap).
Selection: a population of forms, scored by right answers on the writer's half, then fewer tokens (bytes / 2.45); the worse half dies, the rest
breed (sections from one parent's order, caps from the other's) and mutate (a cap, a drop, a swap). The winner is
reported "better" only if, on the held-out half, it is not less right and costs fewer tokens than the start.
Builds the core only: the harness and the plain reader. The model reader (a cheap fresh model answering) is the lab's and
spends tokens; it plugs in as `reader(text, question) -> line`, and nothing here calls one. Installed, it is not
wired to the night runner.
"""

from __future__ import annotations

import hashlib
import json
import random
import re
import sys

WORD = re.compile(r"[a-z0-9]{3,}")


def render(facts: dict, form: list) -> str:
    return "\n".join(f"## {name}\n" + "\n".join(facts[name][:cap]) for name, cap in form)


def plain_reader(text: str, question: str) -> str:
    want = set(WORD.findall(question.lower()))
    best = max(text.splitlines() or [""], key=lambda line: len(want & set(WORD.findall(line.lower()))))
    return best if want & set(WORD.findall(best.lower())) else ""


def score(facts: dict, form: list, qs: list, reader=plain_reader) -> float:
    text = render(facts, form)
    return sum(q["a"].lower() in reader(text, q["q"]).lower() for q in qs) / max(1, len(qs))


def tokens(facts: dict, form: list) -> float:
    return max(1.0, len(render(facts, form).encode()) / 2.45)


def split(qs: list) -> tuple:
    held = lambda q: int(hashlib.sha1(q["q"].encode()).hexdigest(), 16) % 2   # noqa: E731
    return [q for q in qs if not held(q)], [q for q in qs if held(q)]


def mutate(form: list, rng: random.Random) -> list:
    form, how = list(form), rng.choice("cds")
    i = rng.randrange(len(form))
    if how == "c":
        form[i] = (form[i][0], max(1, form[i][1] + rng.choice([-3, -1, 1, 3])))
    elif how == "d" and len(form) > 1:
        del form[i]
    else:
        j = rng.randrange(len(form))
        form[i], form[j] = form[j], form[i]
    return form


def breed(a: list, b: list, rng: random.Random) -> list:
    caps = dict(b)
    return [(name, caps.get(name, cap)) for name, cap in a if rng.random() < 0.9] or list(a)


def evolve(facts: dict, train: list, rounds: int = 30, size: int = 12, seed: int = 0) -> list:
    rng = random.Random(seed)
    start = [(name, 99) for name in facts]
    fit = lambda f: (score(facts, f, train), -tokens(facts, f))   # noqa: E731
    pop = [start] + [mutate(start, rng) for _ in range(size - 1)]
    for _ in range(rounds):
        pop = sorted(pop, key=lambda f: (fit(f)[0], fit(f)[1], render(facts, f)), reverse=True)[:size // 2]       # the worse half dies
        pop += [mutate(breed(rng.choice(pop), rng.choice(pop), rng), rng) for _ in range(size - len(pop))]
    return max(pop, key=fit)


def run(facts: dict, qs: list, seed: int = 0, rounds: int = 30) -> dict | None:
    train, held = split(qs)
    if not facts or not train or not held:
        return None
    start, win = [(name, 99) for name in facts], evolve(facts, train, rounds, seed=seed)
    got = {"start": (score(facts, start, held), tokens(facts, start)), "winner": (score(facts, win, held), tokens(facts, win))}
    got["better"] = got["winner"][0] >= got["start"][0] and got["winner"][1] < got["start"][1]
    got["form"] = win
    return got


def selftest() -> int:
    import hookkit as kit
    facts = {"Now": ["goal: ship the parser", "branch: feature-x"], "Noise": [f"filler line number {n} about nothing" for n in range(40)],
             "Done": ["closed: fixed the lexer", "closed: wrote the docs", "never redo the lexer"]}
    qs = [{"q": q, "a": a} for q, a in [("what is the goal", "ship the parser"), ("which branch", "feature-x"), ("what was fixed", "the lexer"),
                                       ("what was written", "the docs"), ("what must never be redone", "the lexer"), ("what is the goal now", "ship the parser"),
                                       ("which branch is it", "feature-x"), ("was the lexer fixed", "fixed the lexer")]]
    train, held = split(qs)
    bad = ["split is not a partition"] * (sorted(q["q"] for q in train + held) != sorted(q["q"] for q in qs) or not train or not held)
    got = run(facts, qs, seed=1)
    bad += ["no result"] * (got is None)
    if got:
        bad += [f"winner not better on held-out: {got}"] * (not got["better"])
        bad += ["not repeatable"] * (run(facts, qs, seed=1) != got)
    bad += ["spoke with no questions"] * (run(facts, []) is not None)
    bad += ["reader answers from nothing"] * (plain_reader("a b c", "zzz qqq") != "")
    return kit.report("sleep.handoff", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        from pathlib import Path
        sys.path[:0] = [str(Path(__file__).resolve().parent)] + [str(p) for p in Path(__file__).resolve().parents if p.name == "kits"][:1]
        sys.exit(selftest())
    args = sys.argv[1:]
    seed = int(args[args.index("--seed") + 1]) if "--seed" in args else 0
    rounds = int(args[args.index("--rounds") + 1]) if "--rounds" in args else 30
    result = run(json.load(open(args[0], encoding="utf-8")), json.load(open(args[1], encoding="utf-8")), seed, rounds) if len(args) >= 2 else None
    print(json.dumps(result) if result else "sleep.handoff: need facts and questions, some of each half")
