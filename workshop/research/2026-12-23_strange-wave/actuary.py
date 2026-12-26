"""actuary.py: life insurance for GHM's pieces (Deck idea 44, priced from the dead).

A piece is born when its install.py is added, keeps its life through a rename, and dies when it is deleted and its name
does not come back. From those lives:

    python -B actuary.py table        how many pieces of each kind still live at each age, and the days most died
    python -B actuary.py cause        on the eve of a great dying, what told the doomed from the spared
    python -B actuary.py quote [N]    the N living pieces dearest to insure now (default 15), and why
    python -B actuary.py test         the next great dying, priced on its eve by the one before it: did the odds know?
    python -B actuary.py --selftest

The table is Kaplan-Meier's: a living piece counts for the days it has been watched and no longer. A quote is how often
pieces in the same state died in the last great dying; the next one may choose otherwise. Reads git only.
"""
from __future__ import annotations

import re
import sys
from collections import Counter, defaultdict
from datetime import date, timedelta

from ghosts import git

Life = dict     # {"born": date, "died": date | None, "path": folder, "touched": [date], "names": [every name it had]}


def lives(log: str) -> list[Life]:
    """Every life in `git log --reverse -M --name-status --format=@%as -- loadout`."""
    by: dict[str, Life] = {}
    done: list[Life] = []
    for block in re.split(r"^@", log, flags=re.M)[1:]:
        day_text, *rows = [x for x in block.splitlines() if x]
        day, rows = date.fromisoformat(day_text), [r.split("\t") for r in rows]
        homes = {p.rsplit("/", 1)[0] for r in rows for p in r[1:]}
        for kind, *paths in (r for r in rows if r[-1].endswith("/install.py") and "archived" not in r[-1] and "/evals/" not in r[-1]):
            old, new = (p.split("/")[-2] for p in (paths[0], paths[-1]))
            if kind[0] == "R" and old in by:
                life = by.pop(old)
                life["names"].append(new)
                life["path"], by[new] = paths[-1].rsplit("/", 1)[0], life
            elif kind[0] in "AR" and new not in by:
                back = next((x for x in done if x["names"][-1] == new), None)
                if back:
                    done.remove(back)
                    back["died"] = None
                by[new] = back or {"born": day, "died": None, "path": "", "touched": [], "names": [new]}
                by[new]["path"] = paths[-1].rsplit("/", 1)[0]
            elif kind[0] == "D" and by.get(old, {}).get("path") == paths[0].rsplit("/", 1)[0]:
                life = by.pop(old)
                life["died"] = day
                done.append(life)
        for life in by.values():
            if life["path"] in homes:
                life["touched"].append(day)
    return done + list(by.values())


def survival(spans: list[tuple[int, bool]]) -> list[tuple[int, float]]:
    """[(age, share still alive after it)] from (days watched, died) pairs."""
    share, out = 1.0, []
    for age in sorted({d for d, died in spans if died}):
        share *= 1 - sum(1 for d, died in spans if died and d == age) / sum(1 for d, _ in spans if d >= age)
        out.append((age, share))
    return out


def alive_at(curve: list[tuple[int, float]], age: int) -> float:
    return next((s for a, s in reversed(curve) if a <= age), 1.0)


def kind(life: Life) -> str:
    return life["path"].split("/")[1]


def stacked(commit: str) -> str:
    return git("grep", "-hE", r"^[a-z]+/", commit, "--", "loadout/stacks").decode(errors="replace")


def signs(life: Life, eve: date, stacks: str) -> dict[str, bool]:
    """What could be seen of a piece on the evening before."""
    return {"in a named stack": re.search(rf"(^|/){re.escape(life['path'].split('/')[-1])}(\s|$)", stacks, re.M) is not None,
            "worked on again after its first day": any(life["born"] < d <= eve for d in life["touched"]),
            "older than a week": (eve - life["born"]).days > 7,
            "a guard or a check": kind(life) in ("guards", "checks")}


def cause(all_: list[Life], day: date, stacks: str) -> list[tuple[str, int, int, int, int]]:
    """[(sign, died with it, had it, died without it, lacked it)] for a dying on `day`."""
    eve = day - timedelta(days=1)
    there = [x for x in all_ if x["born"] <= eve and (x["died"] is None or x["died"] >= day)]
    out = []
    for sign in signs(there[0], eve, stacks) if there else ():
        have = [x for x in there if signs(x, eve, stacks)[sign]]
        lack = [x for x in there if x not in have]
        out.append((sign, sum(x["died"] == day for x in have), len(have), sum(x["died"] == day for x in lack), len(lack)))
    return out


def quote(all_: list[Life], day: date, then: str, now: date, stacks: str,
          who: list[Life] | None = None) -> list[tuple[float, str, list[str]]]:
    """[(odds of going in a dying like that one, piece, the good signs it lacks)] of every living piece (or `who`), dearest first."""
    eve = day - timedelta(days=1)
    there = [x for x in all_ if x["born"] <= eve and (x["died"] is None or x["died"] >= day)]
    base = sum(x["died"] == day for x in there) / max(1, len(there))
    seen: dict[tuple, list[int]] = defaultdict(lambda: [0, 0])
    for x in there:
        cell = seen[tuple(signs(x, eve, then).values())]
        cell[0] += x["died"] == day
        cell[1] += 1
    out = []
    for x in who if who is not None else [x for x in all_ if x["died"] is None]:
        mine = signs(x, now, stacks)
        died, had = seen[tuple(mine.values())]
        out.append(((died + 5 * base) / (had + 5), x["names"][-1], [s for s, on in list(mine.items())[:2] if not on]))
    return sorted(out, key=lambda r: (-r[0], r[1]))


def book() -> tuple[list[Life], date]:
    log = git("log", "--reverse", "-M", "--name-status", "--format=@%as", "--", "loadout").decode(errors="replace")
    return lives(log), date.fromisoformat(git("log", "-1", "--format=%as").decode().strip())


def great(all_: list[Life]) -> list[tuple[date, int]]:
    return Counter(x["died"] for x in all_ if x["died"]).most_common()


def before(day: date) -> str:
    return git("rev-list", "-1", f"--before={day - timedelta(days=1)}T23:59:59", "HEAD").decode().strip()


def exam(all_: list[Life], first: date, then: str, second: date, stacks: str) -> dict:
    """The pieces alive on the eve of `second`, priced by `first`: how often a piece that died was priced above one that lived
    (luck is 0.5, ties count half), and [odds, died, all] for each price asked."""
    eve = second - timedelta(days=1)
    who = [x for x in all_ if x["born"] <= eve and (x["died"] is None or x["died"] >= second)]
    fell = {x["names"][-1] for x in who if x["died"] == second}
    odds = [(round(o, 3), n in fell) for o, n, _ in quote(all_, first, then, eve, stacks, who)]
    died, lived = [o for o, gone in odds if gone], [o for o, gone in odds if not gone]
    wins = sum((a > b) + (a == b) / 2 for a in died for b in lived)
    return {"day": second.isoformat(), "knew": wins / max(1, len(died) * len(lived)), "died": len(died), "all": len(odds),
            "prices": [[p, sum(g for o, g in odds if o == p), sum(o == p for o, _ in odds)] for p in sorted({o for o, _ in odds}, reverse=True)]}


def report() -> dict:
    """Everything the page shows."""
    all_, now = book()
    spans = [((x["died"] or now) - x["born"], x) for x in all_]
    groups = {"all": spans, **{k: [s for s in spans if kind(s[1]) == k] for k in ("guards", "checks", "kits", "skills")}}
    day, _ = great(all_)[0]
    then = stacked(before(day))
    later = [d for d, n in great(all_) if d > day and n >= 20]
    return {"exam": exam(all_, day, then, later[0], stacked(before(later[0]))) if later else None, "born": len(all_), "dead": sum(x["died"] is not None for x in all_), "days": [[d.isoformat(), n] for d, n in great(all_)[:5]],
            "curves": {k: survival([(d.days, x["died"] is not None) for d, x in g]) for k, g in groups.items() if len(g) >= 20},
            "sizes": {k: len(g) for k, g in groups.items()}, "cause": cause(all_, day, then), "day": day.isoformat(),
            "quotes": quote(all_, day, then, now, stacked("HEAD"))}


def selftest() -> int:
    log = ("@2026-01-01\nA\tloadout/kits/x/x.a/install.py\nA\tloadout/kits/x/x.b/install.py\n@2026-01-03\nM\tloadout/kits/x/x.b/tool.py\n"
           "R090\tloadout/kits/x/x.a/install.py\tloadout/kits/x/x.c/install.py\n@2026-01-05\nD\tloadout/kits/x/x.c/install.py\n")
    got = {x["names"][-1]: (x["born"].day, x["died"] and x["died"].day, x["names"], len(x["touched"])) for x in lives(log)}
    assert got == {"x.c": (1, 5, ["x.a", "x.c"], 2), "x.b": (1, None, ["x.b"], 2)}, got
    back = lives(log + "@2026-01-09\nA\tloadout/kits/x/x.c/install.py\n")
    assert all(x["died"] is None for x in back) and len(back) == 2
    assert survival([(1, True), (2, False), (3, True), (3, False)]) == [(1, 0.75), (3, 0.375)]
    assert alive_at([(1, 0.75), (3, 0.375)], 2) == 0.75 and alive_at([(1, 0.75)], 0) == 1.0
    rows = {s: r for s, *r in cause(lives(log), date(2026, 1, 5), "kits/x/x.b\n")}
    assert rows["in a named stack"] == [0, 1, 1, 1], rows
    odds = quote(lives(log), date(2026, 1, 5), "kits/x/x.b\n", date(2026, 1, 6), "")
    assert [(q[1], q[2]) for q in odds] == [("x.b", ["in a named stack"])] and odds[0][0] > 0.5, odds
    three = [{"born": date(2026, 1, 1), "died": d, "path": f"loadout/kits/x/{n}", "touched": [], "names": [n]}
             for n, d in (("a", date(2026, 1, 3)), ("b", None), ("c", date(2026, 1, 9)))]
    assert exam(three, date(2026, 1, 3), "x/b\n", date(2026, 1, 9), "x/b\n")["knew"] == 1.0
    print("ACTUARY OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv[:1] not in (["table"], ["cause"], ["quote"], ["test"]):
        print(__doc__)
        return 2
    got = report()
    if argv[0] == "table":
        print(f"{got['born']} born, {got['dead']} dead; worst days: {', '.join(f'{d} ({n})' for d, n in got['days'])}")
        print("still alive after " + "".join(f"{a:>5}d" for a in (1, 3, 7, 14, 21, 28)))
        for name, curve in got["curves"].items():
            print(f"{name:8} n={got['sizes'][name]:<8}" + "".join(f"{alive_at(curve, a):>6.0%}" for a in (1, 3, 7, 14, 21, 28)))
    elif argv[0] == "test":
        if not (seen := got["exam"]):
            print("no great dying since the one that set the prices")
            return 0
        print(f"{seen['day']}: {seen['died']} of {seen['all']} died; a piece that died was priced above one that lived {seen['knew']:.0%} of the time (luck 50%)")
        for price, a, b in seen["prices"]:
            print(f"  priced {price:4.0%}   died {a}/{b} = {a / b:.0%}")
    elif argv[0] == "cause":
        print(f"the dying of {got['day']}")
        for sign, a, b, c, d in got["cause"]:
            print(f"{sign:38} died {a}/{b} = {a / max(b, 1):.0%}   without it {c}/{d} = {c / max(d, 1):.0%}")
    else:
        for odds, name, lacks in got["quotes"][:int(argv[1]) if len(argv) > 1 else 15]:
            print(f"{odds:4.0%}  {name:26} not {'; not '.join(lacks) if lacks else 'missing anything'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
