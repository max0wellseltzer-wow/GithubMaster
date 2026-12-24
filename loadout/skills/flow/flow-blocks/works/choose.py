"""choose: which flow a person's plain words are asking for, or none. No model, no other module: a hook reads it on every
prompt (loadout/kits/guide/flow/flow.works), so it has to be quick and to stay silent when it does not know.

    python choose.py --selftest          (its exam is in shared.py: works/pick-cases.tsv, works/pick-exam.tsv)

A flow is found by its header: `when:` (what a person would say) and its name count three times, `goal:` and `why:` once.
A word that few flows hold counts more. pick() ranks them; sure() is the one flow to start, or "" to ask.
"""

from __future__ import annotations

import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DULL = set("a an and are as at be but by can do does for from get has have how i if in is it its just like make me my need of on or our please so that the "
           "them then there these they thing this to up us want was we what when where which who why will with would you your some any all more "
           "very really got already here should could about into out not no new one use".split())
ASK = 2.0                        # under this a flow is not even asked about
FLOOR, LEAD = 3.2, 1.25          # a pick is sure above FLOOR and LEAD times the next one; set on the cases in works/pick-cases.tsv


def stems(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower().replace("'", "")):
        if w in DULL or len(w) < 2:
            continue
        for end in ("ization", "ations", "ation", "ingly", "ments", "ment", "ings", "ing", "ies", "edly", "ed", "es", "er", "ly", "s", "e"):
            if w.endswith(end) and len(w) - len(end) >= 3:
                w = w[:-len(end)]
                break
        out.append(w[:-1] if len(w) > 3 and w[-1] == w[-2] else w)
    return out


def heads(repo: Path) -> dict:
    """{flow: header} of every flow that says when it is wanted (`when:`), the owner's own included (same name wins)."""
    got = {}
    for folder in (HERE.parent / "flows", Path(repo) / ".claude" / "flow" / "flows"):
        for path in sorted(folder.glob("*.flow")):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            got[path.stem] = dict(re.findall(r"^(goal|set|why|when|leaves|skills|needs|vars): *(.*?)\r?$", text, re.M))
    return {name: head for name, head in got.items() if head.get("when")}


def bag_of(name: str, head: dict) -> dict:
    """{word: weight} a flow is found by."""
    bag = {}
    for text, weight in ((head["when"], 3), (name.replace("-", " "), 3), (head.get("goal", ""), 1), (head.get("why", ""), 1)):
        for w in set(stems(text)):
            bag[w] = bag.get(w, 0) + weight
    return bag


def named(cards: dict, words: str) -> str:
    """The flow whose name was said, or "". One that works ON a flow (`needs: flow ...`) and is told apart by its first word
    ("export red-lock to fab0") is the one meant; the other name is what it is given."""
    said = [n for n in cards if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", words.lower())]
    over = [n for n, head in cards.items() if re.match(r"flow\b", head.get("needs", "")) and re.search(rf"\b{re.escape(n.split('-')[0])}\b", words.lower())]
    return next(iter((over or said) if said else []), "")


def pick(repo: Path, words: str) -> list[tuple[float, str]]:
    all_heads = heads(repo)
    cards = {name: bag_of(name, head) for name, head in all_heads.items()}
    asked = set(stems(words))
    rare = {w: math.log(1 + len(cards) / (0.5 + sum(w in bag for bag in cards.values()))) for w in asked}
    ranked = sorted(((round(sum(rare[w] * bag[w] / (bag[w] + 1.5) for w in asked & bag.keys()), 2), name) for name, bag in cards.items()), reverse=True)
    exact = named(all_heads, words)
    return sorted(ranked, key=lambda r: (r[1] != exact, -r[0], r[1]))


def sure(ranked: list, words: str = "") -> str:
    if not ranked:
        return ""
    (best, name), rest = ranked[0], [s for s, _ in ranked[1:2]]
    if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", words.lower()):
        return name
    return name if best >= FLOOR and best >= LEAD * (rest or [0])[0] else ""


def offer(repo: Path, words: str) -> str:
    """The flow to name unasked, or "". Far stricter than sure(): the person did not ask for one, so most of what they
    said has to be about it. Set on 245 real prompts of the owner's: sure() alone would have spoken on 28 of them, mostly
    beside the point; this speaks on 6, and each of the 6 was about the flow it named."""
    asked = set(stems(words))
    ranked = pick(repo, words) if len(asked) >= 2 else []
    if not ranked or re.match(r"(?i)\W*what(?:'s| is| are| does| do)\b", words):     # asked what a thing is: an answer, not a workflow
        return ""
    (best, name), after = ranked[0], ranked[1][0] if len(ranked) > 1 else 0
    head = heads(repo)[name]
    hit = asked & set(stems(f"{head['when']} {name.replace('-', ' ')}"))
    return name if best >= 3.4 and best >= 1.4 * after and len(hit) >= 2 and len(hit) >= 0.4 * len(asked) else ""


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory(prefix="choose ") as folder:
        own = Path(folder) / ".claude" / "flow" / "flows"
        own.mkdir(parents=True)
        (own / "wash.flow").write_bytes(b"goal: clean dishes\r\nwhen: dishes are dirty, wash the plates\r\nwork\r\n")
        (own / "bad.flow").write_bytes(b"when: \xff\xfe plates\n")
        (own / "red-lock.flow").write_text("goal: mine\nwhen: a padlock\n", encoding="utf-8")
        got = heads(Path(folder))
        bad = ["a flow with Windows line ends is not read"] * (got.get("wash", {}).get("goal") != "clean dishes")
        bad += ["the owner's flow of the same name does not win"] * (got["red-lock"]["goal"] != "mine")
        bad += ["a file that is not text stops the chooser or is offered"] * ("bad" in got)
        bad += ["plain words do not find the flow"] * (sure(pick(Path(folder), "the plates are dirty again")) != "wash")
        bad += ["small talk finds one"] * bool(sure(pick(Path(folder), "thanks, that is all for now")))
        bad += ["a prompt about the plates is not offered the flow"] * (offer(Path(folder), "wash the dirty plates please") != "wash")
        bad += ["one word in a long prompt about something else gets an offer"] * bool(offer(Path(folder), "write the quarterly report on dirty energy and plates of tectonic crust for investors"))
        bad += ["an empty prompt finds one"] * bool(sure(pick(Path(folder), "")))
    print("\n".join("  " + b for b in bad) + "\n" * bool(bad) + ("CHOOSE FAILED" if bad else "CHOOSE OK (8 cases)"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest())
