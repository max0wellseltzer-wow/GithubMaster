"""spells: Max's word-math, kept in a spell book (a markdown table, default <folder>/.claude/skills/word-math/dictionary.md).

`a-b-c` multiplies words left to right into one new meaning. The marks: = name it, > breed (a brief for a new piece),
~ shrink (a word for a long prompt), !law (the strength a word is held at), ^ family, % drift, ? find.
Only a saving expression (=, ~), prove and % write the book; every line outside its table is kept.
"""

from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

from engine import place

_book = place.sdk("spellGHM")   # the spell book itself lives once, in loadout/spellGHM.py; ghm2 adds its verb and its buttons

BOOK, COLUMNS, ACTS, BLIND_MATCH = _book.BOOK, _book.COLUMNS, _book.ACTS, _book.BLIND_MATCH
read, write, find, parse, solve, expand, family = _book.read, _book.write, _book.find, _book.parse, _book.solve, _book.expand, _book.family
content, drift, pieces, breed, echo, prove, tokens = (_book.content, _book.drift, _book.pieces, _book.breed, _book.echo,
                                                      _book.prove, _book.tokens)
blind, propose, line = _book.blind, _book.propose, _book.line
pedigree = _book.chain_text

DESCRIPTION = ("Word-math: `a-b-c` multiplies words, left to right, into one new meaning: (a-b) first, then that times c. "
               "Order matters.\nSix symbols do the rest; each is typed the same in chat and here, in single quotes "
               "(`ghm spell '<expression>'`): a\nshell turns an unquoted ~ into the home folder and ? into file names, "
               "and bash reads ! inside double quotes.")


def _buttons():
    """ghm2's buttons (engine.buttons: every(data), compiled(sentence), save(data, name, label, steps))."""
    from engine import buttons
    return buttons


def add(book: Path, text: str, meaning: str = "", button: str = "", holder: str = "") -> dict:
    spell = parse(text)
    if spell["what"] not in ("name", "shrink") and not (spell["what"] == "breed" and spell["word"]):
        raise SystemExit('REFUSED: to save, name it:  "river-clock = flowtime"  or  "deepcheck ~ <long prompt>"')
    meaning = meaning.strip() or spell["stands"]
    if not meaning:
        raise SystemExit("REFUSED: a spell needs its meaning, one line (--meaning)")
    if holder and not Path(holder).exists():
        raise SystemExit(f"REFUSED: the holder {holder!r} is not a file here; a law is held by something that exists")
    word, rows = spell["word"], read(book)
    if any(row["word"] == word for row in rows):
        raise SystemExit(f"REFUSED: {word!r} is in the book already; `ghm spell show {word}`")
    known, todo, reached = {row["word"]: row["chain"] for row in rows}, list(spell["chain"]), set()
    while todo:
        part = todo.pop()
        if part not in reached:
            reached.add(part)
            todo += known[part].split(" > ")[0].split("-") if known.get(part) else []
    if word in reached:
        raise SystemExit(f"REFUSED: {word!r} would be made of itself (its chain leads back to it); a word needs other words")
    if button:
        kit = _buttons()
        if word in kit.every(place.data()):
            raise SystemExit(f"REFUSED: a button named {word!r} exists already; `ghm chain list` shows it")
        _, label, steps = kit.compiled(button)
        kit.save(place.data(), word, label, steps)
    row = {"date": datetime.date.today().isoformat(), "chain": pedigree(spell), "word": word, "meaning": meaning,
           "button": word if button else "", "proof": "told", "law": spell["law"], "holder": holder,
           "stands": spell["stands"], "drift": ""}
    write(book, rows + [row])
    return row


# ------------------------------------------------------------------ the command

def main(argv: list) -> int:
    if argv[:1] == ["spell"]:
        argv = argv[1:]
    if argv and argv[0] in ("add", "solve", "expand"):
        argv = argv[1:]
    parser = argparse.ArgumentParser(prog="ghm spell", description=DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("words", nargs="*")
    for flag in ("--meaning", "--button", "--holder", "--verdict", "--reading", "--book"):
        parser.add_argument(flag, default="")
    parser.add_argument("--folder", default=".")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--max", type=int, default=5)
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args(argv)
    what, word, where = (args.words + ["", "", ""])[:3] if args.words else ("list", "", "")
    book = Path(args.book) if args.book else Path(args.folder) / BOOK
    rows = read(book)
    act = what if what in ACTS else "say"
    if (act in ("show", "echo", "run", "prove") or (act == "blind" and not args.all)) and not word:
        raise SystemExit(f"REFUSED: ghm spell {act} <word>")
    if act == "blind":
        if args.all:
            todo = [r["word"] for r in rows if r["proof"] == "told" and r["chain"]][:max(0, args.max)]
            said = []
            for each in todo:
                got = blind(book, each)
                said.append(f"  {each}: NO ANSWER, unchanged" if got is None else
                            f"  {each}: {got[2]['proof'].split(':')[0]} (overlap {got[1]}; guess: {got[0]})")
            print("\n".join(said or ["  nothing at proof told"]))
            return 0
        got = blind(book, word)
        if got is None:
            print(f"NO ANSWER from the model: {word} unchanged")
            return 1
        print(f"BLIND {word}: {got[2]['proof'].split(':')[0]} (overlap {got[1]}, match at {BLIND_MATCH}); guess: {got[0]}")
    elif act == "propose":
        found = propose(Path(args.folder), args.top, book)
        print("".join(f"  {r['count']:>4}x  ~{r['saved']} tokens a use  {r['phrase']}\n      {r['cmd']}\n" for r in found)
              or "NO RECURRING PHRASES\n", end="")
        print("Nothing written: the book says ask Max before adding.")
    elif act == "list":
        print("".join(line(row) + "\n" for row in rows) or f"NO SPELLS YET in {book.as_posix()}\n", end="")
    elif act == "laws":
        laws = sorted((r for r in rows if r["law"]), key=lambda r: LAWS.index(r["law"]) if r["law"] in LAWS else len(LAWS))
        print("".join(f"  {r['word']:<16}!{r['law']:<9}{r['holder'] or ('NEEDS HOLDER' if r['law'] != 'told' else 'told: Claude follows it')}"
                      f"\n      {r['meaning']}\n" for r in laws) or "NO LAWS YET\n", end="")
        return 1 if any(r["law"] != "told" and not r["holder"] for r in laws) else 0
    elif act == "shrink":
        small = [r for r in rows if r["stands"]]
        print("".join(f"  {r['word']:<16}~{tokens(r['stands']) - tokens(r['word']):>5} tokens saved a use (estimate)\n"
                      for r in sorted(small, key=lambda r: -len(r["stands"]))) or "NO ~ WORDS YET\n", end="")
    elif act == "show":
        row = find(rows, word)
        print("\n".join(f"{c:<8}{row[c]}" for c in COLUMNS if row[c]))
    elif act == "echo":
        print(echo(find(rows, word)))
    elif act == "prove":
        row = prove(book, word, args.verdict, args.reading)
        print(f"PROOF {row['word']}: {row['proof']}")
    elif act == "run":
        row = find(rows, word)
        if not row["button"]:
            raise SystemExit(f"REFUSED: {row['word']!r} has no button")
        if row["button"] != row["word"]:
            raise SystemExit(f"REFUSED: {row['word']!r} names the button {row['button']!r}; a spell runs only the button saved under its word")
        from engine.registry import VERBS
        return VERBS["chain"](["run", row["button"], where or "."])
    else:
        text = " ".join(args.words)
        spell = parse(text)
        if spell["what"] in ("name", "shrink") or (spell["what"] == "breed" and spell["word"]):
            row = add(book, text, args.meaning, args.button, args.holder)
            print(f"SAVED {row['word']} = {row['chain'] or '~'}: {row['meaning']}"
                  + "".join(f" ({x})" for x in (f"button {row['button']}" if row["button"] else "",
                                                f"!{row['law']}" if row["law"] else "") if x))
        elif spell["what"] == "breed":
            print(breed(text))
        elif spell["what"] == "family":
            print("\n".join(family(rows, spell["word"])))
        elif spell["what"] == "drift":
            score, row = drift(book, spell["word"], args.reading)
            print(f"DRIFT {row['word']}: {score} (0 = same words as its meaning, 1 = none shared; rough)")
        else:
            hits = solve(rows, text)
            if spell["what"] == "read":
                print(f"READ {expand(rows, '-'.join(spell['chain']))}")
            print("".join(line(row) + f"\n      {row['meaning']}\n" for row in hits)
                  or "NOT IN THE BOOK: multiply it in the session; save it with = if Max says yes\n", end="")
            return 0 if hits or spell["what"] == "read" else 1
    return 0
