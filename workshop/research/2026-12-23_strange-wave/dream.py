"""dream.py: which deleted piece is worth bringing back? The dead dream at the living, through a censor.

From Max's notes, "a partitioned subconscious": what the AI knows and does not know about itself, passing censored,
dreamlike messages. Here the split is real. Waking GHM is what HEAD holds; the sleeper is every piece git still
remembers and HEAD does not. The sleeper may only speak in dreams, made the way Freud said dreams are made:

  residue        the dream starts from the day: the words you give it, or the last commits' messages
  condensation   two dead pieces that answer the day are fused into one scene
  displacement   a telling word is swapped for its neighbour, the living word that keeps the same company
  censorship     what is still too telling is blacked out

    python -B dream.py [WORDS...] [--censor 0.6]   tonight's dream
    python -B dream.py wake [WORDS...]             who was speaking, and the git command that brings each one back
    python -B dream.py curve                       how much can be censored before the message is lost
    python -B dream.py --selftest

The curve: every dead piece's text is censored at each strength, then a reader who knows all the dead guesses who spoke.
Reads git only; writes nothing.
"""
from __future__ import annotations

import random
import re
import sys

from ghosts import cos, dead, git, pieces, unit, vectors, words

BLACK = "\u2588\u2588\u2588"
STEPS = [0.0, 0.2, 0.4, 0.6, 0.8, 0.9, 1.0]


def company(vecs: dict[str, dict[str, float]]) -> dict[str, dict[str, float]]:
    """Each word of the living as the pieces it appears in: words in the same pieces keep the same company."""
    out: dict[str, dict[str, float]] = {}
    for name, vec in vecs.items():
        for w, v in vec.items():
            out.setdefault(w, {})[name] = v
    return {w: unit(v) for w, v in out.items()}


def neighbour(word: str, comp: dict[str, dict[str, float]]) -> str | None:
    if word not in comp:
        return None
    best, who = max(((cos(comp[word], c), w) for w, c in comp.items() if w != word and len(c) > 1), default=(0, ""))
    return who if best > 0.2 else None


def censored(text: str, share: float, weight: dict[str, float], swap=None, rng: random.Random | None = None) -> str:
    """The text with a share of its distinct words blacked out, the most telling first (or at random, given an rng).

    With `swap` (a word -> word or None function) a telling word becomes its neighbour where it has one."""
    known = sorted(set(words(text)), key=lambda w: (-weight.get(w, 99), w))
    if rng:
        rng.shuffle(known)
    hide = set(known[:round(share * len(known))])

    def cover(m: re.Match) -> str:
        stem = words(m.group())
        if not stem or stem[0] not in hide:
            return m.group()
        return (swap(stem[0]) if swap else None) or BLACK
    return re.sub(r"[A-Za-z]{3,}", cover, text)


def scene(text: str) -> str:
    """A dead piece's text without its name, cut to the clause that says what it did."""
    body = re.sub(r"\.py\b", "", text.split(". ", 1)[1])
    body = re.sub(r"^[\w.+-]+(:| -) ", "", body)
    return re.split(r"[;.](?:\s|$)", body)[0].strip().rstrip(".")[:180]


def residue(argv: list[str]) -> str:
    return " ".join(argv) or git("log", "-12", "--no-merges", "--format=%s").decode()


def speakers(day: str, ghosts: dict[str, tuple[str, str, str]]) -> list[str]:
    """The two dead pieces that answer the day best, from different families if there are any."""
    vecs, weight = vectors({n: g[2] for n, g in ghosts.items()})
    today = unit({w: weight[w] for w in set(words(day)) if w in weight})
    ranked = sorted(vecs, key=lambda n: (-cos(today, vecs[n]), n))
    other = [n for n in ranked[1:] if n.split(".")[0] != ranked[0].split(".")[0]]
    return [ranked[0], (other or ranked[1:])[0]]


def dream(day: str, share: float) -> tuple[str, list[str]]:
    ghosts = dead()
    pair = speakers(day, ghosts)
    alive, weight = vectors(pieces())
    comp = company(alive)
    one, two = (censored(scene(ghosts[n][2]), share, weight, lambda w: neighbour(w, comp)) for n in pair)
    return (f"I am in a house I used to live in. Someone is there, and what they do is this: {one[:1].lower() + one[1:]}.\n"
            f"Then it is not them any more, it is something that was always saying: {two[:1].lower() + two[1:]}.\n"
            "Nobody in the house remembers either of them, but the lights are on."), pair


def curve() -> list[dict]:
    """Per censor strength: how often the reader names the right dead piece, for four kinds of censor."""
    ghosts = {n: g[2].split(". ", 1)[1] for n, g in dead().items()}
    vecs, weight = vectors(ghosts)
    alive, _ = vectors(pieces())
    comp, memo, rng, rows = company(alive), {}, random.Random(23), []

    def swap(w: str) -> str | None:
        if w not in memo:
            memo[w] = neighbour(w, comp)
        return memo[w]

    def named(text: str, name: str) -> bool:
        heard = unit({w: weight[w] for w in set(words(text)) if w in weight})
        score = {n: cos(heard, v) for n, v in vecs.items()}
        return score[name] > 0 and score[name] >= max(score.values())
    for share in STEPS:
        row = {"censored": share, "chance": 1 / len(ghosts)}
        for kind, args in (("telling", {}), ("random", {"rng": rng}), ("displaced", {"swap": swap})):
            row[kind] = sum(named(censored(t, share, weight, **args), n) for n, t in ghosts.items()) / len(ghosts)
        rows.append(row)
    return rows


def selftest() -> int:
    text = "bench. It weighs apples nightly"
    weight = {"weigh": 1.0, "appl": 3.0, "nightly": 2.0}
    assert censored("weighs apples nightly", 0.34, weight) == f"weighs {BLACK} nightly"
    assert censored("weighs apples nightly", 1, weight) == f"{BLACK} {BLACK} {BLACK}"
    assert censored("weighs apples nightly", 0.34, weight, lambda w: "pears") == "weighs pears nightly"
    assert scene(text) == "It weighs apples nightly"
    assert neighbour("x", {"x": {"p": 1.0}, "y": {"p": 0.8, "q": 0.6}}) == "y"
    print("DREAM OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv[:1] in (["-h"], ["--help"]):
        print(__doc__)
        return 0
    if git("rev-parse", "--is-shallow-repository").strip() == b"true":
        print("this clone remembers nothing it lost: git fetch --unshallow origin")
        return 2
    if argv[:1] == ["curve"]:
        print("censored  telling words first  random words  displaced  (chance)")
        for r in curve():
            print(f"{r['censored']:7.0%}  {r['telling']:19.0%}  {r['random']:12.0%}  {r['displaced']:9.0%}  {r['chance']:7.1%}")
        return 0
    share = 0.6
    if "--censor" in argv:
        at = argv.index("--censor")
        share = float(argv[at + 1])
        del argv[at:at + 2]
    waking = argv[:1] == ["wake"]
    told, pair = dream(residue(argv[1:] if waking else argv), share)
    if not waking:
        print(told)
        return 0
    ghosts = dead()
    for name in pair:
        path, commit, text = ghosts[name]
        print(f"{name}: {scene(text)}\n  git show {commit[:10]}^:{path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
