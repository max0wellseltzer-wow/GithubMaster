"""unsaid.py: the plain human words GHM never says (NEGATIVE_SPACE.md, 2026-10-13: a plan of 202,241 words that never once
said joy, boring, tired, sleep, friend, love or wonder).

Which words to listen for is not chosen here: it is Morris Swadesh's list of 207 meanings that nearly every human language
has a word for (sun, bone, sleep, laugh), and beside it the seven the first plan never said. A word counts as said when it,
or a plain form of it, stands in GHM's own prose: its Markdown, and the docstrings of its scripts.

    python -B unsaid.py               the words never said, the words said once and where, and the most said
    python -B unsaid.py say WORD      every line that says it
    python -B unsaid.py --selftest

`wash` and `cut` may mean the shell's; the script hears words, not senses. Files only sessions wrote about sessions (memory,
handoffs, vaults, benches of other people's skills) are left out. Reads files only.
"""
from __future__ import annotations

import ast
import re
import sys
import warnings
from collections import defaultdict

from ghosts import ROOT, git

SWADESH = """i you he we they this that here there who what where when how not all many some few other one two three four five big long
wide thick heavy small short narrow thin woman man human child wife husband mother father animal fish bird dog louse snake worm tree
forest stick fruit seed leaf root bark flower grass rope skin meat blood bone fat egg horn tail feather hair head ear eye nose mouth
tooth tongue fingernail foot leg knee hand wing belly guts neck back breast heart liver drink eat bite suck spit vomit blow breathe
laugh see hear know think smell fear sleep live die kill fight hunt hit cut split stab scratch dig swim fly walk come lie sit stand
turn fall give hold squeeze rub wash wipe pull push throw tie sew count say sing play float flow freeze swell sun moon star water
rain river lake sea salt stone sand dust earth cloud fog sky wind snow ice smoke fire ash burn road mountain red green yellow white
black night day year warm cold full new old good bad rotten dirty straight round sharp dull smooth wet dry correct near far right
left at in with and if because name""".split()
SEVEN = "joy boring tired sleep friend love wonder".split()
ODD = {"woman": "women", "man": "men", "child": "children", "wife": "wives", "leaf": "leaves", "foot": "feet", "tooth": "teeth",
       "louse": "lice", "eat": "ate eaten", "drink": "drank drunk", "bite": "bit bitten", "see": "saw seen", "hear": "heard",
       "know": "knew known", "think": "thought", "sleep": "slept", "lie": "lay lying", "die": "dying", "fight": "fought", "dig": "dug digging",
       "swim": "swam swum swimming", "fly": "flew flown flies", "come": "came", "sit": "sat sitting", "stand": "stood", "fall": "fell fallen",
       "give": "gave given", "hold": "held", "throw": "threw thrown", "tie": "tying", "say": "said", "sing": "sang sung",
       "freeze": "froze frozen", "swell": "swollen", "blow": "blew blown", "cut": "cutting", "hit": "hitting", "split": "splitting"}
SKIP = re.compile(r"^(memory|handoffs|graphify-out|workshop/lab|workshop/(vaults|bench/(soup|tournaments))|workshop/research/2026-12-23_strange-wave|"
                  r".*(archive|/evals/|/shelf/|skills/|/corpus/|nursery))")


def wordforms(word: str) -> set[str]:
    stem = word[:-1] if word.endswith("e") else word
    y = {word[:-1] + "ies", word[:-1] + "ied"} if word.endswith("y") and len(word) > 3 else set()
    return {word, word + "s", word + "es", word + "ed", stem + "ed", word + "ing", stem + "ing", *y, *ODD.get(word, "").split()} if len(word) > 2 else {word}


def prose() -> dict[str, list[tuple[int, str]]]:
    """{path: [(line, text)]} of GHM's own prose; code spans and code blocks are not prose."""
    out: dict[str, list[tuple[int, str]]] = {}
    for path in git("ls-files", "*.md", "*.py").decode().splitlines():
        if SKIP.search(path) or not (ROOT / path).is_file():
            continue
        text = (ROOT / path).read_text(encoding="utf-8", errors="replace")
        if path.endswith(".md"):
            text = re.sub(r"(?ms)^\s*```.*?^\s*```", lambda m: "\n" * m.group(0).count("\n"), text)
            out[path] = [(n, re.sub(r"`[^`]*`", " ", x)) for n, x in enumerate(text.splitlines(), 1) if x.strip()]
            continue
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                nodes = [n for n in ast.walk(ast.parse(text)) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef))]
        except SyntaxError:
            continue
        out[path] = [(n.body[0].lineno + i, re.sub(r"`[^`]*`", " ", x)) for n in nodes if (doc := ast.get_docstring(n, clean=False))
                     for i, x in enumerate(doc.splitlines()) if x.strip()]
    return out


def heard(book: dict[str, list[tuple[int, str]]], words: list[str]) -> tuple[dict[str, list[tuple[str, int, str]]], int]:
    """({word: [(path, line, text)]}, how many words the prose has)."""
    whose = defaultdict(set)
    for w in words:
        for f in wordforms(w):
            whose[f].add(w)
    said: dict[str, list[tuple[str, int, str]]] = {w: [] for w in words}
    total = 0
    for path, lines in book.items():
        for n, text in lines:
            spoken = re.findall(r"(?<![\w./-])[a-z]+(?![\w/]|[.-]\w)", text.lower())
            total += len(spoken)
            for w in {x for s in spoken for x in whose.get(s, ())}:
                said[w].append((path, n, " ".join(text.split())))
    return said, total


def listen() -> dict:
    said, total = heard(prose(), list(dict.fromkeys(SWADESH + SEVEN)))
    return {"words": total, "never": [w for w in SWADESH if not said[w]], "asked": len(SWADESH), "seven": {w: len(said[w]) for w in SEVEN},
            "once": [[w, *said[w][0]] for w in SWADESH if len(said[w]) == 1], "most": sorted(((len(v), w) for w, v in said.items() if len(w) > 3), reverse=True)[:12]}


def selftest() -> int:
    assert len(SWADESH) == len(set(SWADESH)) and {"dug", "digs", "dig"} <= wordforms("dig") and "ing" not in wordforms("i")
    said, total = heard({"a.md": [(3, "The sun slept near sleep.py and moon/x.")]}, ["sun", "sleep", "moon", "near"])
    assert [len(said[w]) for w in ("sun", "sleep", "moon", "near")] == [1, 1, 0, 1] and total == 5, (said, total)
    print("UNSAID OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if len(argv) == 2 and argv[0] == "say":
        for path, n, text in heard(prose(), [argv[1].lower()])[0][argv[1].lower()]:
            print(f"{path}:{n}  {text[:160]}")
        return 0
    if argv:
        print(__doc__)
        return 2
    got = listen()
    print(f"{got['words']:,} words of GHM's own prose, asked for {got['asked']} plain human ones")
    print(f"never said ({len(got['never'])}): {' '.join(got['never'])}")
    print("the seven: " + ", ".join(f"{w} {n}" for w, n in got["seven"].items()))
    for w, path, n, text in got["once"]:
        print(f"once  {w:10} {path}:{n}  {text[:110]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
