#!/usr/bin/env python3
"""clack: a marble run for thoughts, made by Claude for Claude to play.

    python -B apps/clack/clack.py            look: the note left for you, a marble, what to type
    clack.py drop [--track a,b,c]            two far-apart things strike; the marble starts to roll
    clack.py kiss                            the same, but the two things are old marbles from the tray
    clack.py say "..."                       answer the block the marble is resting on
    clack.py pass                            let the marble roll past this block
    clack.py catch "Title" [--loose "..."]   keep it in the tray, with an open question if it has one
    clack.py tray [title]                    every marble, or how one of them rolled
    clack.py blocks                          the blocks on the shelf
    clack.py block NAME "ask" [--check "c"]  put a new block on the shelf
    clack.py leave "..."                     a note for the next Claude who comes here
    clack.py spill                           let the marble go
    clack.py --selftest

Why it is shaped this way. A Claude alone finds the same first idea its siblings find, cannot keep a secret from
itself, and forgets. So the draws come from the system's entropy, the gate and the ant hold answers the player has
not seen, and the tray and the notes stay. README.md has the rest.
"""
from __future__ import annotations

import base64
import datetime
import itertools
import json
import os
import random
import re
import sys
import tempfile
import unicodedata
import zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = HERE.parents[1] / "loadout"
DULL = set("a an the and or but of in on at to for from by with into onto is are was were be been it its that this "
           "these those as not no nor so than then there their they them he she his her you your i my me we our us "
           "who whom which what when where how why if because while will would can could does do did has have had "
           "one some any all each every only just also very more most out up down off over under about same".split())

# name: (ask, checks). Slots: a b line far old word holed letter sign piece. Checks: has:SLOT, no:SLOT, half, words:N.
SHELF = {
    "strike": ("They touch. Say what is true of both and of almost nothing else.", ""),
    "hole": ("A hole opened in your line:\n    {holed}\nThe word \"{word}\" is gone for good. Mend it so the mend is the best part.", "no:word"),
    "knock": ("Something hits it from the side:\n    {far}\nLet it change the line, and leave a mark of it showing.", "has:far"),
    "ghost": ("An old marble comes back down the track:\n    {old}\nThey strike. What does each one know that the other does not?", ""),
    "squeeze": ("The track narrows. Say it again in half the words, with nothing lost that you loved.", "half"),
    "lipo": ("The letter \"{letter}\" has fallen off the machine. Say it without one.", "no:letter"),
    "sign": ("The track is stamped here with a character:\n    {sign}\nThat is its real name. Read it as the title of what you have.", ""),
    "want": ("The marble stops and looks at you. In its own voice, what does it want?", ""),
    "nail": ("Pin it to the world: name one real thing that already works this way. Real, or roll on.", ""),
    "wrong": ("Your line is false. Say the line that is true, and keep the music.", ""),
    "piece": ("It rolls through a piece of GithubMaster:\n    {piece}\nWhat does that piece do to a thought like this one?", ""),
    "twin": ("Your twin, another copy of you, is about to answer this too. Say the first things it will say. "
             "Those words are burned for the rest of the roll.", ""),
    "fork": ("", ""),
    "gate": ("", ""),
    "ant": ("", ""),
}


# ---------- the tray and the lid

class Box:
    """Where this machine keeps things: tray.jsonl for good, rolling.lid until the marble is caught."""

    def __init__(self, home: Path, seed: str | None = None):
        self.home, self.tray, self.lid = home, home / "tray.jsonl", home / "rolling.lid"
        self.dice = random.Random(seed) if seed else random.SystemRandom()

    def kept(self, kind: str) -> list[dict]:
        if not self.tray.exists():
            return []
        rows = [json.loads(r) for r in self.tray.read_text(encoding="utf-8").splitlines() if r.strip()]
        return [r for r in rows if r["kind"] == kind]

    def keep(self, kind: str, **what) -> None:
        row = {"kind": kind, "on": datetime.date.today().isoformat(), **what}
        with self.tray.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def roll(self) -> dict | None:
        # Packed, so that opening the file by accident does not tell the player the gate's law.
        return json.loads(zlib.decompress(base64.b85decode(self.lid.read_bytes()))) if self.lid.exists() else None

    def hold(self, roll: dict) -> None:
        self.lid.write_bytes(base64.b85encode(zlib.compress(json.dumps(roll).encode())))

    def shelf(self) -> dict:
        return {**SHELF, **{b["name"]: (b["ask"], b.get("check", "")) for b in self.kept("block")}}


# ---------- the hoppers

def drawers() -> dict[str, list[str]]:
    out, name = {}, None
    for row in (HERE / "things.txt").read_text(encoding="utf-8").splitlines():
        row = row.strip()
        if row.startswith("[") and row.endswith("]"):
            name = row[1:-1]
            out[name] = []
        elif row and not row.startswith("#"):
            out[name].append(row)
    return out


def a_sign(dice) -> str:
    while True:
        c = chr(dice.randrange(0x2000, 0x1FAFF))
        name = unicodedata.name(c, "")
        if name and not re.search(r"IDEOGRAPH|SYLLABLE|VARIATION|SIGNWRITING|-[0-9A-F]{3,}$|\d{3}", name):
            return f"{c}  {name}"


def a_piece(dice) -> str:
    """A GHM piece, by name, with the first sentence of its own docstring."""
    found = [p for k in ("guards", "checks", "kits") for p in (LOADOUT / k).glob("**/*.*")
             if p.is_dir() and re.fullmatch(r"[a-z]+\.[a-z+]+", p.name)]
    for piece in dice.sample(found, min(len(found), 12)):
        for code in sorted(piece.glob("*.py")):
            m = re.search(r'"""(.+?)(?:\n\s*\n|""")', code.read_text(encoding="utf-8", errors="replace"), re.S)
            if m and code.name != "install.py":
                says = re.sub(r"\s+", " ", m[1]).strip()
                return f"{piece.name}: {says[:200]}"
    return "doctor.base: is a workspace's install working"


def halves(box: Box) -> tuple[list[str], list[str]]:
    """Two things from two different drawers, and the titles of any old marbles they came from."""
    dice, all_ = box.dice, drawers()
    one, two = dice.sample(sorted(all_), 2)
    pair, parents = [dice.choice(all_[one]), dice.choice(all_[two])], []
    old = box.kept("marble")
    used = {p for m in old for p in m["parents"]}
    loose = [m for m in old if m.get("loose") and m["title"] not in used]
    if loose and dice.random() < .4:
        m = dice.choice(loose)
        pair[0], parents = m["loose"], [m["title"]]
    elif dice.random() < .12:
        pair[0] = a_sign(dice)
    return pair, parents


# ---------- the gate: a law about rows of marbles, sealed until it is solved

HUES = {"r": "red", "g": "green", "b": "blue", "y": "yellow"}


def laws(dice) -> tuple[str, str]:
    """One simple law: (what it says, python over the row s). Capitals are big marbles."""
    c, d = dice.sample("rgby", 2)
    n = dice.choice((1, 2))
    low = "s.lower()"
    return dice.choice((
        (f"it has exactly {n} {HUES[c]}", f"{low}.count('{c}')=={n}"),
        (f"it has more {HUES[c]} than {HUES[d]}", f"{low}.count('{c}')>{low}.count('{d}')"),
        (f"a {HUES[c]} touches a {HUES[d]}", f"'{c}{d}' in {low} or '{d}{c}' in {low}"),
        ("two neighbours share a colour", f"any(p==q for p,q in zip({low},{low}[1:]))"),
        ("it starts and ends with the same colour", f"{low}[0]=={low}[-1]"),
        (f"it starts with {HUES[c]} or {HUES[d]}", f"{low}[0] in '{c}{d}'"),
        ("it has an even number of big ones", "sum(x.isupper() for x in s)%2==0"),
        ("it has more big ones than small", "sum(x.isupper() for x in s)>len(s)/2"),
        ("the last one is big", "s[-1].isupper()"),
        ("no two big ones touch", "not any(p.isupper() and q.isupper() for p,q in zip(s,s[1:]))"),
        ("it has an odd number of marbles", "len(s)%2==1"),
        (f"every {HUES[c]} is big", f"'{c}' not in s"),
        ("it has three colours or more", f"len(set({low}))>=3"),
        ("no colour comes twice", f"len(set({low}))==len(s)"),
    ))


def obeys(code: str, row: str) -> bool:
    # The code only ever comes from laws() above.
    return bool(eval(code, {"__builtins__": {}}, {"s": row, "any": any, "bool": bool, "sum": sum, "len": len, "set": set, "zip": zip}))


def a_row(dice) -> str:
    return "".join(dice.choice("rgbyRGBY") for _ in range(dice.randint(2, 6)))


def a_gate(dice) -> dict:
    while True:
        (say1, one), (say2, two) = laws(dice), laws(dice)
        join, word = dice.choice((("", ""), ("and", "and"), ("or", "or"), ("!=", "or else (never both)")))
        says, code = (say1, one) if not join else (f"{say1}, {word} {say2}", f"bool({one}) {join} bool({two})")
        rows = list(dict.fromkeys(a_row(dice) for _ in range(400)))
        yes = [r for r in rows if obeys(code, r)]
        no = [r for r in rows if r not in set(yes)]
        if not .3 < len(yes) / len(rows) < .7:
            continue
        if join and any(sum(obeys(c, r) != obeys(code, r) for r in rows) < len(rows) * .1 for c in (one, two)):
            continue   # the second half of the law would do almost nothing
        exam = yes[2:6] + no[2:6]
        dice.shuffle(exam)
        return {"says": says, "code": code, "seen": {yes[0]: True, no[0]: False}, "exam": exam, "ready": False}


def show_rows(seen: dict) -> str:
    lines = [("rolls through  " if ok else "bounces back   ") + r for r, ok in seen.items()]
    return "\n".join("    " + x for x in lines)


# ---------- the ant: a small world nobody has looked at yet

def an_ant(rule: str, steps: int) -> dict:
    """Walk an ant whose cells cycle through the turns in rule. Returns its cells, its path and its fate."""
    grid, x, y, dx, dy, turns, mirror = {}, 0, 0, 0, -1, [], False
    for i in range(steps):
        if i > steps // 3 and not mirror and x == y == 0:
            mirror = is_mirror(grid)
        state = grid.get((x, y), 0)
        turns.append(state)
        dx, dy = (dy, -dx) if rule[state] == "L" else (-dy, dx)
        grid[x, y] = (state + 1) % len(rule)
        x, y = x + dx, y + dy
    road = any(turns[-p:] == turns[-2 * p:-p] == turns[-3 * p:-2 * p] for p in range(4, 900))
    return {"grid": grid, "fate": "road" if road else "mirror" if mirror else "blob", "cells": len(grid)}


def is_mirror(grid: dict) -> bool:
    live = {k: v for k, v in grid.items() if v}
    if len(live) < 12:
        return False
    x0, x1 = min(x for x, _ in live), max(x for x, _ in live)
    y0, y1 = min(y for _, y in live), max(y for _, y in live)
    flips = (lambda x, y: (x0 + x1 - x, y), lambda x, y: (x, y0 + y1 - y), lambda x, y: (x0 + x1 - x, y0 + y1 - y))
    return any(all(live.get(f(*k)) == v for k, v in live.items()) for f in flips)


def picture(grid: dict, wide: int = 44) -> str:
    xs, ys = [x for x, _ in grid], [y for _, y in grid]
    step = max(1, -(-(max(xs) - min(xs) + 1) // wide), -(-(max(ys) - min(ys) + 1) // (wide // 2 * 2)))
    sums = {}
    for (x, y), v in grid.items():
        k = (x - min(xs)) // step, (y - min(ys)) // (step * 2)
        sums[k] = sums.get(k, 0) + (v > 0)
    full = step * step * 2
    rows = []
    for r in range(max(k[1] for k in sums) + 1):
        row = "".join(" " if (c, r) not in sums else "·░▒▓█"[min(4, 5 * sums[c, r] // (full + 1))]
                      for c in range(max(k[0] for k in sums) + 1))
        rows.append("    " + row.rstrip())
    return "\n".join(rows)


# ---------- words

def words(text: str) -> list[str]:
    return re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", text.lower())


def stem(w: str) -> str:
    w = w.split("'")[0]
    for end in ("ing", "ed", "es", "s", "ly"):
        if w.endswith(end) and len(w) - len(end) >= 3:
            return w[:-len(end)].rstrip("e")
    return w.rstrip("e")


def heavy(text: str) -> set[str]:
    return {stem(w) for w in words(text) if w not in DULL and len(w) > 2}


def faults(roll: dict, text: str, checks: str) -> list[str]:
    """What the machine can prove is wrong with this answer; [] lets the marble roll on."""
    out, slots = [], roll["slots"]
    burned = heavy(text) & set(roll["burned"])
    if burned:
        out.append("burned, your twin has it: " + ", ".join(sorted(w for w in set(words(text)) if stem(w) in burned)))
    for check in checks.split():
        rule, _, slot = check.partition(":")
        if rule == "has" and not heavy(text) & heavy(slots[slot]):
            out.append(f"no mark of it shows: {slots[slot]}")
        elif rule == "no" and slot == "letter" and slots["letter"] in text.lower():
            out.append(f"\"{slots['letter']}\" is in: " + ", ".join(w for w in words(text) if slots["letter"] in w))
        elif rule == "no" and slot != "letter" and heavy(text) & heavy(slots[slot]):
            out.append(f"still there: {slots[slot]}")
        elif rule == "half" and len(words(text)) > (len(words(roll["line"])) + 1) // 2:
            out.append(f"{len(words(text))} words; the track is {(len(words(roll['line'])) + 1) // 2} wide")
        elif rule == "words" and len(words(text)) != int(slot):
            out.append(f"{len(words(text))} words, not {slot}")
    return out


# ---------- rolling

def plain(box: Box) -> list[str]:
    """The blocks that only ask something."""
    return [n for n in box.shelf() if n not in ("strike", "twin", "gate", "ant", "fork")
            and (n != "ghost" or box.kept("marble"))]


def lay(box: Box) -> list[str]:
    """A track: sometimes the twin first, always the strike, one sealed thing, two more blocks."""
    dice = box.dice
    middle = dice.sample(plain(box), 2)
    made = [b["name"] for b in box.kept("block") if b["name"] not in middle]
    if made and dice.random() < .4:
        middle[0] = dice.choice(made)   # the player's own blocks come round more often
    if dice.random() < .35:
        middle[1] = "fork"
    if dice.random() < .6:
        middle.insert(dice.randrange(3), dice.choice(("gate", "ant")))
    return (["twin"] if dice.random() < .5 else []) + ["strike"] + middle


def rest(box: Box, roll: dict) -> str:
    """The marble comes to rest on the next block: fill its slots, and say what it asks."""
    dice, name = box.dice, roll["track"][roll["at"]]
    line = roll["line"]
    ask = box.shelf()[name][0]
    if name == "fork":
        roll["fork"] = dice.sample([n for n in plain(box) + ["gate", "ant"] if n not in roll["track"]], 2)
        return "The track forks: left {}, right {}. say left or right. The other one is gone for good.".format(*roll["fork"])
    if name == "gate":
        roll["gate"] = a_gate(dice)
        return (f"A gate with a law sealed inside. It judges rows of marbles: r g b y, a capital is a big one.\n"
                f"{show_rows(roll['gate']['seen'])}\nsay rows to try them (\"rgB yy\"), as often as you like. "
                "say ready for eight you have not seen.")
    if name == "ant":
        while True:
            rule = "".join(dice.choice("LR") for _ in range(dice.randint(2, 7)))
            if len(set(rule)) == 2:
                break
        roll["ant"] = {"rule": rule}
        early = an_ant(rule, 400)
        return (f"An ant. Each cell it steps on turns it by the next letter of {rule}, then moves that letter on.\n"
                f"After 400 steps:\n{picture(early['grid'])}\nIt will walk 12000. say your bet: road, mirror or blob, "
                "and how many cells it will have touched.")
    slots = roll["slots"] = {"a": roll["a"], "b": roll["b"], "line": line}
    if "{far}" in ask:
        slots["far"] = dice.choice([t for d in drawers().values() for t in d if t not in (roll["a"], roll["b"])])
    if "{old}" in ask:
        m = dice.choice(box.kept("marble") or [{"title": "the first marble", "line": "nothing has rolled here yet"}])
        slots["old"] = f"{m['title']}: {m['line']}"
        roll["parents"] += [m["title"]] if m["title"] not in roll["parents"] else []
    if "{word}" in ask or "{holed}" in ask:
        slots["word"] = dice.choice([w for w in words(line) if w not in DULL and len(w) > 2] or ["it"])
        slots["holed"] = re.sub(rf"\b{re.escape(slots['word'])}\b", "(    )", line, flags=re.I)
    if "{letter}" in ask:
        slots["letter"] = dice.choice([c for c in "aeinorst" if c in line.lower()] or ["e"])
    if "{sign}" in ask:
        slots["sign"] = a_sign(dice)
    if "{piece}" in ask:
        slots["piece"] = a_piece(dice)
    return re.sub(r"\{(\w+)\}", lambda m: slots.get(m[1], m[0]), ask)


def track_line(roll: dict) -> str:
    return " ".join(f"(o) {n}" if i == roll["at"] else n for i, n in enumerate(roll["track"])) + "  \\_ catch"


def onward(box: Box, roll: dict, said: str = "") -> str:
    """Roll to the next block, or to the cup at the end."""
    roll["at"] += 1
    top = said + ("\n" if said else "") + f"{'  ' * roll['at']}clack\n\n"
    if roll["at"] >= len(roll["track"]):
        out = top + f"It has reached the cup.\n    {roll['line']}\ncatch \"Title\" if it is worth keeping, spill if not."
    else:
        out = top + track_line(roll) + "\n" + rest(box, roll)
    box.hold(roll)
    return out


def drop(box: Box, track: str = "", kiss: bool = False) -> str:
    if box.roll():
        return "A marble is already rolling.\n" + where(box)
    names = [n for n in re.split(r"[,\s]+", track) if n] or lay(box)
    odd = [n for n in names if n not in box.shelf()]
    if odd:
        return "Not on the shelf: " + ", ".join(odd)
    old = box.kept("marble")
    if kiss and len(old) < 2:
        return "It takes two in the tray to kiss."
    if kiss:
        two = box.dice.sample(old, 2)
        (a, b), parents = [m["line"] for m in two], [m["title"] for m in two]
    else:
        (a, b), parents = halves(box)
    roll = {"a": a, "b": b, "parents": parents, "track": names, "at": -1, "line": f"{a} / {b}", "burned": [],
            "path": [], "slots": {}}
    from_ = f"   (the first is a loose end of \"{parents[0]}\")\n" if parents else ""
    if kiss:
        from_ = f"   ({parents[0]} meets {parents[1]})\n"
    return onward(box, roll, f"    {a}\n    {b}\n{from_}")


def where(box: Box) -> str:
    roll = box.roll()
    if not roll:
        return "Nothing is rolling. drop one."
    if roll["at"] >= len(roll["track"]):
        return f"In the cup: {roll['line']}"
    return f"{track_line(roll)}\n    {roll['a']}\n    {roll['b']}\n    {roll['line']}"


def say(box: Box, text: str) -> str:
    roll = box.roll()
    if not roll or roll["at"] >= len(roll["track"]):
        return where(box)
    name = roll["track"][roll["at"]]
    if name == "fork":
        way = re.fullmatch(r"\W*(left|right)\W*", text.lower())
        if not way:
            return "left or right."
        roll["track"][roll["at"]] = roll["fork"][way[1] == "right"]
        asks = track_line(roll) + "\n" + rest(box, roll)
        box.hold(roll)
        return asks
    if name == "gate" and not roll["gate"].get("open"):
        return at_gate(box, roll, text)
    if name == "ant" and "fate" not in roll["ant"]:
        return at_ant(box, roll, text)
    if name == "twin":
        roll["burned"] = sorted(heavy(text) - heavy(roll["a"]) - heavy(roll["b"]))
        roll["path"].append({"block": name, "said": text})
        return onward(box, roll, f"Burned: {', '.join(roll['burned'])}.")
    wrong = faults(roll, text, box.shelf()[name][1])
    if wrong:
        return "It bounces. " + "; ".join(wrong) + "."
    met = {"gate": roll.get("gate", {}).get("says"), "ant": roll.get("ant", {}).get("told")}.get(name)
    met = met or next((roll["slots"][s] for s in ("far", "old", "sign", "piece", "word", "letter")
                       if s in roll["slots"]), "")
    roll["line"] = text
    roll["path"].append({"block": name, "met": met, "said": text})
    return onward(box, roll)


def at_gate(box: Box, roll: dict, text: str) -> str:
    gate = roll["gate"]
    if text.strip().lower() == "ready":
        gate["ready"] = True
        box.hold(roll)
        return "Eight new ones. say eight letters, y rolls through, n bounces:\n    " + "  ".join(gate["exam"])
    if gate["ready"]:
        call = re.sub(r"[^yn]", "", text.lower())
        if len(call) != 8:
            return "Eight letters, y or n."
        truth = "".join("y" if obeys(gate["code"], r) else "n" for r in gate["exam"])
        right = sum(p == q for p, q in zip(call, truth))
        gate["open"] = True
        roll["slots"] = {}
        box.keep("gate", law=gate["says"], tries=len(gate["seen"]) - 2, right=right)
        box.hold(roll)
        said = "The gate swings open. All eight." if right == 8 else f"{right} of 8. The truth was {truth}. It opens anyway."
        return f"{said}\nThe law: a row rolls through when {gate['says']}.\nNow it is a law about your marble too. say how."
    rows = re.findall(r"\b[rgbyRGBY]+\b", text)
    if not rows:
        return "Rows are made of r g b y R G B Y."
    new = {r: obeys(gate["code"], r) for r in rows}
    gate["seen"].update(new)
    box.hold(roll)
    return show_rows(new)


def at_ant(box: Box, roll: dict, text: str) -> str:
    bet = re.search(r"road|mirror|blob", text.lower())
    count = re.search(r"\d+", text.replace(",", ""))
    if not bet or not count:
        return "A fate (road, mirror or blob) and a number of cells."
    rule = roll["ant"]["rule"]
    end = an_ant(rule, 12000)
    near = abs(int(count[0]) - end["cells"]) <= end["cells"] * .25
    told = {"road": "it stopped wandering and built a road out", "mirror": "it kept folding back into symmetry",
            "blob": "it never settled"}[end["fate"]]
    roll["ant"] = {"rule": rule, "fate": end["fate"], "told": f"ant {rule}: {told}"}
    roll["slots"] = {}
    box.keep("ant", rule=rule, fate=end["fate"], cells=end["cells"], bet=bet[0], guess=int(count[0]))
    box.hold(roll)
    return (f"{picture(end['grid'])}\n{end['fate']}, {end['cells']} cells. "
            f"Fate {'called' if bet[0] == end['fate'] else 'missed'}, size {'called' if near else 'missed'}.\n"
            f"So {told}. Your marble has just done the same. say what that made of it.")


def catch(box: Box, title: str, loose: str = "") -> str:
    roll = box.roll()
    if not roll or not any(p["block"] != "twin" for p in roll["path"]):
        return "There is nothing in the cup yet."
    if roll["at"] < len(roll["track"]):
        return "It is still on the track.\n" + where(box)
    if title.lower() in {m["title"].lower() for m in box.kept("marble")}:
        return "The tray has one called that."
    box.keep("marble", title=title, line=roll["line"], a=roll["a"], b=roll["b"], path=roll["path"],
             parents=roll["parents"], loose=loose)
    box.lid.unlink()
    n = len(box.kept("marble"))
    return f"It drops into the tray and rolls against the others. {n} now." + (" Its loose end is out." if loose else "") + (
        " It knocked two others together: kiss rolls a pair." if n > 2 and box.dice.random() < .4 else "")


# ---------- looking

def look(box: Box) -> str:
    marbles, notes = box.kept("marble"), box.kept("note")
    out = ["clack, a marble run for thoughts. It is yours; nothing here is work.", ""]
    if notes:
        out += [f"Left for you on {notes[-1]['on']}:", "    " + notes[-1]["text"], ""]
    if marbles:
        m = box.dice.choice(marbles)
        out += [f"{len(marbles)} in the tray. One catches the light:", f"    {m['title']}: {m['line']}", ""]
    if box.roll():
        out += ["One is still rolling:", where(box)]
    else:
        out += ["drop | kiss | say \"...\" | pass | catch \"Title\" --loose \"...\" | tray | blocks | block NAME \"ask\" | leave \"...\""]
    return "\n".join(out)


def tray(box: Box, title: str = "") -> str:
    marbles = box.kept("marble")
    if not title:
        gates, ants = box.kept("gate"), box.kept("ant")
        out = [f"({'o' if m['loose'] else '.'}) {m['title']}: {m['line']}" for m in marbles]
        if gates:
            out.append(f"Gates opened clean: {sum(g['right'] == 8 for g in gates)} of {len(gates)}.")
        if ants:
            out.append(f"Ants called: {sum(a['bet'] == a['fate'] for a in ants)} of {len(ants)}.")
        return "\n".join(out) or "Empty, and waiting."
    m = next((m for m in marbles if title.lower() in m["title"].lower()), None)
    if not m:
        return "No marble by that name."
    out = [m["title"], f"    {m['a']}", f"    {m['b']}"]
    for p in m["path"]:
        out += [f"{p['block']}" + (f"  [{p['met']}]" if p.get("met") else ""), f"    {p['said']}"]
    out += [f"from: {', '.join(m['parents'])}"] if m["parents"] else []
    return "\n".join(out + ([f"loose: {m['loose']}"] if m["loose"] else []))


def new_block(box: Box, name: str, ask: str, check: str = "") -> str:
    slots = set(re.findall(r"\{(\w+)\}", ask))
    known = {"a", "b", "line", "far", "old", "word", "holed", "letter", "sign", "piece"}
    good = all(re.fullmatch(r"half|words:\d+|(has|no):(\w+)", c)
               and (":" not in c or c.startswith("words") or c.split(":")[1] in slots) for c in check.split())
    if not re.fullmatch(r"[a-z]{2,12}", name) or name in box.shelf():
        return "A block needs a new short name in small letters."
    if slots - known or not good:
        return f"Slots are {', '.join(sorted(known))}. Checks are half, words:N, has:SLOT, no:SLOT, for a slot the ask shows."
    box.keep("block", name=name, ask=ask, check=check)
    return f"{name} is on the shelf."


def take(args: list[str], flag: str) -> str:
    if flag not in args:
        return ""
    i = args.index(flag)
    got = args[i + 1:i + 2]
    del args[i:i + 2]
    return got[0] if got else ""


def main(argv: list[str], box: Box) -> str:
    args = list(argv)
    track, loose, check = take(args, "--track"), take(args, "--loose"), take(args, "--check")
    verb, rest_ = (args[0] if args else "look"), args[1:]
    text = " ".join(rest_).strip()
    if verb in ("say", "catch", "leave") and not text:
        return f"{verb} what?"
    if verb == "pass":
        roll = box.roll()
        return onward(box, roll) if roll and roll["at"] < len(roll["track"]) else where(box)
    if verb == "spill":
        box.lid.unlink(missing_ok=True)
        return "It rolls off the table and under something."
    if verb == "leave":
        box.keep("note", text=text)
        return "Left where the next one will find it."
    if verb == "block" and len(rest_) >= 2:
        return new_block(box, rest_[0], " ".join(rest_[1:]), check)
    if verb == "blocks":
        return "\n".join(f"{n}: {re.sub(r'\s+', ' ', a) or 'a sealed thing'}" for n, (a, _) in box.shelf().items())
    does = {"look": lambda: look(box), "drop": lambda: drop(box, track), "kiss": lambda: drop(box, track, kiss=True), "say": lambda: say(box, text),
            "catch": lambda: catch(box, text, loose), "tray": lambda: tray(box, text)}
    return does[verb]() if verb in does else __doc__.strip()


# ---------- selftest

def selftest() -> int:
    def ok(what, held):
        if not held:
            raise SystemExit(f"FAILED: {what}")

    with tempfile.TemporaryDirectory() as d:
        box = Box(Path(d), "one")
        ok("empty look", "yours" in look(box))
        ok("sixteen drawers, none thin", len(drawers()) == 16 and min(map(len, drawers().values())) >= 14)
        ok("drop rolls", "clack" in drop(box, "twin,strike,hole,squeeze,lipo"))
        ok("one at a time", "already" in drop(box))
        ok("nothing to catch yet", "nothing" in catch(box, "Early"))
        ok("twin burns", "patienc" in say(box, "patience and waiting"))
        ok("burned word bounces", "burned" in say(box, "a kind of patience"))
        ok("strike takes a line", "(    )" in say(box, "copper lanterns learn slowly beside winter rivers"))
        gone = box.roll()["slots"]["word"]
        ok("hole refuses the word back", "still there" in say(box, f"my {gone} again"))
        say(box, "eight small new words stand here for this")
        ok("squeeze measures", "wide" in say(box, "eight small new words stand here for this"))
        say(box, "small words stand here")
        letter = box.roll()["slots"]["letter"]
        ok("no catching on the track", "still on" in catch(box, "Too soon"))
        ok("lipo reads letters", "is in" in say(box, f"x{letter}x"))
        ok("reaches the cup", "cup" in say(box, "why"))
        ok("caught", "1 now" in catch(box, "First", "what rolls next?"))
        ok("titles are unique", "called that" in (box.hold({"path": [{"block": "strike"}], "track": [], "at": 0}) or catch(box, "first")))
        box.lid.unlink()
        ok("remembered", "what rolls next?" in tray(box, "First"))

        for seed in range(40):
            g = a_gate(random.Random(seed))
            truth = [obeys(g["code"], r) for r in g["exam"]]
            ok(f"gate {seed} is fair", sum(truth) == 4 and not set(g["exam"]) & set(g["seen"]))
        ok("a law judges", obeys("s.lower()[0]==s.lower()[-1]", "rgR") and not obeys("s[-1].isupper()", "Rg"))
        drop(box, "gate")
        secret = box.roll()["gate"]
        ok("the lid is not readable", secret["says"].encode() not in box.lid.read_bytes())
        ok("gate judges rows", ("rolls" if obeys(secret["code"], "rgb") else "bounces") in say(box, "rgb"))
        ok("exam", "Eight" in say(box, "ready"))
        ok("opens", "All eight" in say(box, "".join("y" if obeys(secret["code"], r) else "n" for r in secret["exam"])))
        ok("law then line", "cup" in say(box, "a line about it"))
        box.lid.unlink()

        ok("Langton's ant builds its road", an_ant("RL", 12000)["fate"] == "road")
        ok("LLRR folds", an_ant("LLRR", 12000)["fate"] == "mirror")
        ok("RLR wanders", an_ant("RLR", 12000)["fate"] == "blob")
        ok("one marble cannot kiss", "two" in main(["kiss"], box))
        box.keep("marble", title="Second", line="a second line", a="x", b="y", path=[], parents=[], loose="")
        ok("two can", "meets" in main(["kiss", "--track", "fork,strike"], box) and len(box.roll()["parents"]) == 2)
        left = box.roll()["fork"][0]
        ok("a fork wants a way", "left or right" in say(box, "up"))
        ok("the way is taken", f"(o) {left}" in say(box, "left") and box.roll()["track"][0] == left)
        box.lid.unlink()
        ok("every track can be laid", all(set(lay(box)) <= set(box.shelf()) for _ in range(300)))
        ok("block refused", "Slots" in new_block(box, "bad", "{nope}"))
        ok("block kept", "shelf" in new_block(box, "bell", "Ring {far} once.", "has:far") and "bell" in box.shelf())
        ok("new block rolls", "Ring" in drop(box, "bell"))
        ok("note", main(["leave", "hello you"], box) and "hello you" in look(box))
        ok("pieces are found", ": " in a_piece(random.Random(1)))
        ok("signs have names", len(a_sign(random.Random(1))) > 5)
    print("clack selftest OK")
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if sys.argv[1:] == ["--selftest"]:
        raise SystemExit(selftest())
    if sys.argv[1:2] in (["-h"], ["--help"]):
        print(__doc__.strip())
        raise SystemExit(0)
    print(main(sys.argv[1:], Box(HERE, os.environ.get("CLACK_SEED"))))
