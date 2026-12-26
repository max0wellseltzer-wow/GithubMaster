"""museum.py: everything in this folder on one page to play with, from the dream to the sealed bets.

    python -B museum.py OUT.html      write the page (page.html with today's numbers put in); nothing else is written
    python -B museum.py --selftest

The music: one column is one hour of GHM's history, one voice is one part of the repo, a commit is a note and a fix is
the note a half step off. The scars room installs every guard alone in temp folders (about 20 s); the rest reads git only.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import actuary
import ants
import antibodies
import benford
import braid
import confess
import dream
import foxes
import ghosts
import hollows
import oracle
import plague
import planaria
import quakes
import sand
import seasons
import strata
import superstition
import tides
import tree
import unsaid

sys.path.insert(0, str(Path(__file__).parents[1] / "2026-12-26_wave-system"))
import ripples  # noqa: E402

IDEAS = Path(__file__).parents[1] / "2026-12-05_lexicon-ideas" / "README.md"
DONE = {49, 69, 108, 109}       # built since the list was written; 49 in claims.tests, the others in this folder
VOICES = ["loadout", "workshop", "apps", "elsewhere"]


def voice(paths: list[str]) -> int:
    """The part of the repo most of a commit's files are in."""
    tops = Counter(p.split("/")[0] for p in paths)
    top = tops.most_common(1)[0][0] if tops else ""
    return VOICES.index(top) if top in VOICES else 3


def music(log: str) -> dict:
    """{first day, hours, notes: [hour, voice, commits, fixes]} from `git log --format=@%cI|%s --name-only`."""
    seen: dict[tuple[datetime, int], list[int]] = {}
    for block in log.split("@@")[1:]:
        head, *paths = [x for x in block.splitlines() if x]
        when, subject = head.split("|", 1)
        cell = seen.setdefault((datetime.fromisoformat(when).replace(minute=0, second=0, tzinfo=None), voice(paths)), [0, 0])
        cell[0] += 1
        cell[1] += bool(re.match(r"(?i)(fix|revert)\b|.*\bfix(es|ed)?\b", subject))
    start = min(t for t, _ in seen).replace(hour=0)
    notes = [[int((t - start).total_seconds() // 3600), v, *n] for (t, v), n in sorted(seen.items())]
    return {"start": start.date().isoformat(), "hours": (notes[-1][0] // 24 + 1) * 24, "notes": notes}


def tokens(text: str) -> list[list[str]]:
    """The text cut into [piece of text, its stem or ""], so the page censors just as dream.py does."""
    return [[t, next(iter(ghosts.words(t)), "")] for t in re.split(r"([A-Za-z]{3,})", text) if t]


def scars(got: dict) -> list[list]:
    """[the act, where it comes from, the guards that stop it alone], the least guarded first."""
    return sorted(([n, why, got["stops"][n]] for n, why in got["antigens"]), key=lambda r: len(r[2]))


def rooms(alive: dict[str, str]) -> dict:
    """The second wave's rooms: the tree and its twins, the scars, the confessions, the sealed bets."""
    sheet = json.loads((Path(__file__).parent / "bets.json").read_text(encoding="utf-8"))
    codes = tree.code()
    twins = tree.converge(tree.pairs(alive, codes))
    said = confess.confessions()
    return {
        "tree": tree.branches(ghosts.vectors(codes)[0]),
        "twins": [[a, b, round(job, 2), round(how, 2)] for job, how, a, b in twins],
        "says": {n: re.sub(rf"(?i)^(\W*({'|'.join(map(re.escape, [n, *re.split(r'[.+]', n)]))})\b[.:]*)+\s*", "", " ".join(alive[n].split()))[:170] for t in twins for n in t[2:]},
        "scars": scars(antibodies.record()),
        "sins": [[n, deed, where] for n, deed, where, owned in said if not owned],
        "owned": sum(r[3] for r in said),
        "bets": {**{k: sheet[k] for k in ("placed", "due", "seal")},
                 "touched": sorted(sheet["bets"]["touched"].items(), key=lambda b: (-b[1], b[0])),
                 "fixed": sheet["bets"]["fixed"]},
    }


def rain(text: str) -> list[list[str]]:
    """[name, idea] of every numbered idea but those in DONE, the doc numbers cut off."""
    out = []
    for number, name, idea in re.findall(r"(?m)^(\d+)\. ([^:\n]+): (.+)$", text):
        if int(number) not in DONE:
            out.append([name, re.sub(r"\s*\((?:brain|[^()]*\bd\d{3})[^()]*\)\.?$", "", idea).strip()])
    return out


def third() -> dict:
    """The third wave's rooms: the actuary, the rules that forgot, the eras that were not there, the rain."""
    book = actuary.report()
    book["ages"] = {k: [[a, round(actuary.alive_at(c, a), 3)] for a in range(29)] for k, c in book.pop("curves").items()}
    return {"actuary": book, "rules": superstition.rules(), "eras": seasons.exam(seasons.history()),
            "rain": rain(IDEAS.read_text(encoding="utf-8"))}


def fourth() -> dict:
    """The fourth wave's rooms: the words never said, the pieces cut out."""
    said, cut = unsaid.listen(), planaria.summary()
    return {"unsaid": {**said, "swadesh": unsaid.SWADESH, "once": [r[0] for r in said["once"]]}, "worm": cut}


def fifth() -> dict:
    """The fifth wave's rooms: aftershocks, foxes, ants, the plague, the leading digits."""
    return {"quakes": quakes.report(), "foxes": foxes.report(), "ants": ants.report(), "plague": plague.report(),
            "benford": {**benford.report(), "law": benford.LAW}}


def sixth() -> dict:
    """The sixth wave's rooms: the sandpile, the braid, the tides, the oracle's deck."""
    return {"sand": sand.report(), "braid": braid.report(), "tides": tides.report(), "oracle": oracle.deck()}


def seventh() -> dict:
    """The wave system's room (2026-12-26): the pond, where every commit is a drop."""
    return {"pond": ripples.pond(ripples.drops())}


def data() -> dict:
    alive, dead = ghosts.pieces(), ghosts.dead()
    vecs, weight = ghosts.vectors(alive)
    comp = dream.company(vecs)
    swaps = {w: dream.neighbour(w, comp) for g in dead.values() for w in set(ghosts.words(dream.scene(g[2])))}
    core = strata.versions("CLAUDE.md")
    return {
        "today": date.today().isoformat(),
        "voices": VOICES,
        "music": music(ghosts.git("log", "--no-merges", "--format=@@%cI|%s", "--name-only").decode(errors="replace")),
        "dead": [{"n": n, "t": tokens(dream.scene(t)), "w": sorted(set(ghosts.words(t))), "p": p, "c": c[:10]}
                 for n, (p, c, t) in dead.items()],
        "swap": {w: s for w, s in swaps.items() if s},
        "weight": {w: round(weight.get(w, 9), 2) for g in dead.values() for w in ghosts.words(g[2])},
        "curve": dream.curve(),
        "strata": strata.drill(core),
        "life": strata.half_life(core),
        "alive": {n: {w: round(x, 3) for w, x in v.items()} for n, v in vecs.items()},
        "hollows": hollows.hollows(vecs, 12),
        "prophecy": hollows.prophecy(hollows.DAYS),
        **rooms(alive),
        **third(),
        **fourth(),
        **fifth(),
        **sixth(),
        **seventh(),
    }


def selftest() -> int:
    got = music("@@2026-01-02T03:04:05-05:00|fix(x): y\n\nloadout/a\nloadout/b\nworkshop/c\n"
                "@@2026-01-02T03:50:05-05:00|add z\n\nloadout/a\n@@2026-01-03T01:00:00-05:00|docs\n\nREADME.md\n")
    assert got == {"start": "2026-01-02", "hours": 48, "notes": [[3, 0, 2, 1], [25, 3, 1, 0]]}, got
    assert tokens("A red cat.") == [["A ", ""], ["red", "red"], [" ", ""], ["cat", "cat"], [".", ""]]
    assert scars({"antigens": [["a", "x"], ["b", "y"]], "stops": {"a": ["g"], "b": []}}) == [["b", "y", []], ["a", "x", ["g"]]]
    assert rain("1. a gate: does it. (d071 x)\n49. b: built (d014)\n## 2. c: no\n") == [["a gate", "does it."]]
    page = (Path(__file__).parent / "page.html").read_text(encoding="utf-8")
    assert page.count("/*DATA*/null") == 1
    print("MUSEUM OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if len(argv) != 1 or argv[0].startswith("-"):
        print(__doc__)
        return 2
    page = (Path(__file__).parent / "page.html").read_text(encoding="utf-8")
    text = json.dumps(data(), ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    Path(argv[0]).write_text(page.replace("/*DATA*/null", text), encoding="utf-8")
    print(f"wrote {argv[0]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
