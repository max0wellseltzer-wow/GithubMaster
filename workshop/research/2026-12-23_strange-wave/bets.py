"""bets.py: GHM bets on its own next seven days, seals the bets, and is scored when they fall due.

The brain made one sealed prophecy by hand (2026-11-05) and it knew itself better than a coin. This one is made by
arithmetic: for every family of pieces (guards/secrets, kits/find/index ...) and every workshop folder, the odds that
someone touches it, and the odds that someone has to fix it, in the seven days after a moment.

    python -B bets.py backtest            the same bettor sent back to past days, against two that know less
    python -B bets.py place [FILE]        place today's bets, sealed (default bets.json; never over an old one)
    python -B bets.py settle [FILE]       on or after the due day: the score, and the bets it lost worst
    python -B bets.py --selftest

How it bets: a family is known by two things, how many days since it was last touched and on how many of the last seven
days it was. Its odds are how often past families in the same state were touched, or fixed, in the seven days that
followed. The seal is a hash of the bets, so a bet cannot be improved after the fact. Reads git only.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

from ghosts import git

HERE, SPAN = Path(__file__).resolve().parent, 7
WEEK = timedelta(days=SPAN)


def family(path: str) -> str:
    """loadout/kits/find/index/index.hash/x.py -> kits/find/index; workshop/bench/a.py -> workshop/bench; else ''."""
    bits = path.split("/")
    if bits[0] == "loadout" and len(bits) > 3:
        return "/".join(bits[1:4] if bits[1] == "kits" and len(bits) > 4 else bits[1:3])
    return "/".join(bits[:2]) if bits[0] in ("workshop", "apps") and len(bits) > 2 else ""


def diary(log: str) -> dict[str, dict[str, set[date]]]:
    """{"touched" | "fixed": {family: the days it was}} from `git log --format=@@%as|%s --name-only`."""
    out: dict[str, dict[str, set[date]]] = {"touched": defaultdict(set), "fixed": defaultdict(set)}
    for block in log.split("@@")[1:]:
        head, *paths = [x for x in block.splitlines() if x]
        day, subject = head.split("|", 1)
        for name in {family(p) for p in paths} - {""}:
            out["touched"][name].add(date.fromisoformat(day))
            if re.search(r"(?i)\b(fix(es|ed)?|revert)\b", subject):
                out["fixed"][name].add(date.fromisoformat(day))
    return out


def state(days: set[date], now: date) -> tuple[int, int] | None:
    """(how long ago, how busy) in coarse steps, from the days up to and with `now`; None for a family not yet born."""
    past = [d for d in days if d <= now]
    if not past:
        return None
    quiet, busy = (now - max(past)).days, len({d for d in past if d > now - WEEK})
    return (0 if quiet < 2 else 1 if quiet < 5 else 2 if quiet < 10 else 3, min(busy, 4))


def odds(book: dict, kind: str, now: date, first: date) -> dict[str, float]:
    """Each living family's odds for the week after `now`, learnt only from weeks that had ended by `now`."""
    hits, seen, every = defaultdict(int), defaultdict(int), [0, 0]
    day = first + timedelta(days=3)
    while day + WEEK <= now:
        for name, days in book["touched"].items():
            at = state(days, day)
            if at is not None:
                hit = any(day < d <= day + WEEK for d in book[kind][name])
                hits[at] += hit
                seen[at] += 1
                every[0] += hit
                every[1] += 1
        day += timedelta(days=1)
    base = (every[0] + 1) / (every[1] + 2)
    out = {}
    for name, days in sorted(book["touched"].items()):
        at = state(days, now)
        if at is not None:      # a state seldom seen leans on the base rate, as if seen ten times at it
            out[name] = round((hits[at] + 10 * base) / (seen[at] + 10), 3)
    return out


def score(bets: list[tuple[float, bool]]) -> float:
    return sum((p - came) ** 2 for p, came in bets) / len(bets)


def backtest(book: dict, days: list[date], first: date) -> list[dict]:
    rows = []
    for kind in ("touched", "fixed"):
        for now in days:
            mine = [(p, any(now < d <= now + WEEK for d in book[kind][n])) for n, p in odds(book, kind, now, first).items()]
            rate = sum(p for p, _ in mine) / len(mine)
            same = [(1.0 if any(now - WEEK < d <= now for d in book[kind][n]) else 0.0,
                     any(now < d <= now + WEEK for d in book[kind][n])) for n in odds(book, kind, now, first)]
            rows.append({"kind": kind, "day": now.isoformat(), "bets": len(mine), "came": sum(c for _, c in mine) / len(mine),
                         "score": score(mine), "flat": score([(rate, c) for _, c in mine]), "again": score(same)})
    return rows


def seal(sheet: dict) -> str:
    return hashlib.sha256(json.dumps({k: sheet[k] for k in ("placed", "due", "bets")}, sort_keys=True).encode()).hexdigest()


def settle(sheet: dict, book: dict) -> tuple[float, float, list[tuple[float, float, str, str, bool]]]:
    """(the score, a flat bettor's score, (loss, odds, kind, family, came) worst first)."""
    now, due = date.fromisoformat(sheet["placed"]), date.fromisoformat(sheet["due"])
    rows = []
    for kind, bets in sheet["bets"].items():
        for name, p in bets.items():
            came = any(now < d <= due for d in book[kind].get(name, ()))
            rows.append(((p - came) ** 2, p, kind, name, came))
    flat = {k: sum(b.values()) / len(b) for k, b in sheet["bets"].items()}
    return (sum(r[0] for r in rows) / len(rows), sum((flat[r[2]] - r[4]) ** 2 for r in rows) / len(rows),
            sorted(rows, key=lambda r: (-r[0], r[3])))


def selftest() -> int:
    assert family("loadout/kits/find/index/index.hash/x.py") == "kits/find/index"
    assert family("loadout/guards/secrets/secrets.write/x.py") == "guards/secrets" and family("README.md") == ""
    first, log = date(2026, 1, 1), ""
    for n in range(40):         # busy is touched every day, asleep once at the start
        log += f"@@{first + timedelta(days=n)}|{'fix: it' if n % 2 else 'add'}\nworkshop/busy/a.py\n"
    book = diary(log + "@@2026-01-01|add\nworkshop/asleep/a.py\n")
    now = date(2026, 1, 25)
    got = odds(book, "touched", now, first)
    assert got["workshop/busy"] > 0.75 and got["workshop/asleep"] < 0.3, got
    late = diary(log.replace("busy", "asleep") + log)       # what comes after `now` must not reach the odds
    cut = {k: {n: {d for d in ds if d <= now} for n, ds in fs.items()} for k, fs in late.items()}
    assert odds(late, "fixed", now, first) == odds(cut, "fixed", now, first), "the bettor saw the future"
    sheet = {"placed": "2026-01-25", "due": "2026-02-01", "bets": {"touched": got}}
    mine, flat, rows = settle(sheet, book)
    assert mine < 0.1 < flat and len(rows) == 2, (mine, flat)
    before = seal(sheet)
    sheet["bets"]["touched"]["workshop/asleep"] = 0.0
    assert seal(sheet) != before
    print("BETS OK")
    return 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    if argv[:1] not in (["backtest"], ["place"], ["settle"]):
        print(__doc__)
        return 2
    book = diary(git("log", "--no-merges", "--no-renames", "--format=@@%as|%s", "--name-only").decode(errors="replace"))
    first = min(d for days in book["touched"].values() for d in days)
    where = Path(argv[1]) if len(argv) > 1 else HERE / "bets.json"
    if argv[0] == "backtest":
        print("kind     seen from   bets  came true   its score  flat odds  same as last week   (lower is better)")
        for r in backtest(book, [date(2026, 12, d) for d in (2, 5, 8, 11, 14, 16)], first):
            print(f"{r['kind']:8} {r['day']}  {r['bets']:4}  {r['came']:9.0%}   {r['score']:9.3f}  {r['flat']:9.3f}  {r['again']:17.3f}")
        return 0
    if argv[0] == "place":
        if where.exists():
            print(f"REFUSED: {where} holds sealed bets. Settle them, or name another file.")
            return 1
        now = max(d for days in book["touched"].values() for d in days)
        sheet = {"placed": now.isoformat(), "due": (now + WEEK).isoformat(),
                 "bets": {k: odds(book, k, now, first) for k in ("touched", "fixed")}}
        where.write_text(json.dumps({**sheet, "seal": seal(sheet)}, indent=1) + "\n", encoding="utf-8")
        print(f"{sum(map(len, sheet['bets'].values()))} bets placed on {sheet['placed']}, due {sheet['due']}")
        return 0
    sheet = json.loads(where.read_text(encoding="utf-8"))
    if seal(sheet) != sheet["seal"]:
        print("BROKEN SEAL: these are not the bets that were placed")
        return 1
    if date.today() <= date.fromisoformat(sheet["due"]):
        print(f"the seal holds; not due until the day after {sheet['due']}")
        return 0
    mine, flat, rows = settle(sheet, book)
    print(f"score {mine:.3f}, flat odds {flat:.3f} (lower is better), {len(rows)} bets")
    for loss, p, kind, name, came in rows[:8]:
        print(f"  {name} {kind}: gave it {p:.0%}, it {'came' if came else 'did not come'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
