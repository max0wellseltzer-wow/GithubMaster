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

BOOK = Path(".claude") / "skills" / "word-math" / "dictionary.md"
WORD = re.compile(r"[a-z][a-z0-9]{0,39}")
PART = re.compile(r"[a-z][a-z0-9']{0,39}|\?")
LAWS = ("refused", "built", "checked", "told")
KINDS = {"guard": "guards", "check": "checks", "kit": "kits"}
COLUMNS = ("date", "chain", "word", "meaning", "button", "proof", "law", "holder", "stands", "drift")
ACTS = ("list", "laws", "shrink", "show", "echo", "run", "prove", "blind", "propose")
SMALL = set("a an the and or of to in on at for with by is it its be as that this from then than but not no".split())
STOP = SMALL | set("i you we they he she was were are am been has have had do does did will would can could should may "
                   "might must so if when which who what there here also just only very more most into over out up "
                   "down about after before all any each our your their his her my me us them these those".split())
HEAD = ("# word-math spell book (Max's coined words)\n\n"
        "One row a spell. Written by `ghm spell` (GithubMaster loadout/spellGHM.py); ask Max before adding.\n"
        "proof: told = saved, unproven; checked = a blind reader got it from the chain alone; missed = it did not.\n"
        "law: the strength the word is held at (refused, built, checked, told); holder: what holds it.\n\n")
BLIND_MATCH = 0.2
BLIND_SYSTEM = ("You are shown a coined word-math chain: words joined by -, multiplied left to right into one new meaning "
                "(order matters). Answer with ONE line: what the chain means. No preamble.")
DESCRIPTION = ("Word-math: `a-b-c` multiplies words, left to right, into one new meaning: (a-b) first, then that times c. "
               "Order matters.\nSix symbols do the rest; each is typed the same in chat and here, in single quotes "
               "(`ghm spell '<expression>'`): a\nshell turns an unquoted ~ into the home folder and ? into file names, "
               "and bash reads ! inside double quotes.")


# ------------------------------------------------------------------ the book as a table

def _one_line(text: str) -> str:
    return " ".join(str(text).split())


def _cell(text: str) -> str:
    return _one_line(text).replace("\\", "\\\\").replace("|", "\\|")


def _cells(line: str) -> list[str]:
    cells, cur, i, closed, text = [], [], 0, False, line.strip()
    while i < len(text):
        ch, closed = text[i], False
        if ch == "\\" and text[i + 1:i + 2] in ("\\", "|"):
            cur.append(text[i + 1])
            i += 1
        elif ch == "|":
            cells.append("".join(cur).strip())
            cur, closed = [], True
        else:
            cur.append(ch)
        i += 1
    if not closed:
        cells.append("".join(cur).strip())
    return cells[1:]


def read(book: Path) -> list[dict]:
    """The dictionary's rows, each a dict of COLUMNS; header and rule lines skipped."""
    text = book.read_text(encoding="utf-8") if book.is_file() else ""
    table = [_cells(line) for line in text.splitlines() if line.lstrip().startswith("|")]
    out = []
    for cells in table:
        if len(cells) >= 4 and cells[0] not in ("date", "") and not set(cells[0]) <= set("-: "):
            row = {col: (cells[i] if i < len(cells) else "") for i, col in enumerate(COLUMNS)}
            row.update(word=row["word"].lstrip("= ").strip(), proof=row["proof"] or "told")
            out.append(row)
    return out


def write(book: Path, rows: list[dict]) -> None:
    """The table rewritten in place; the prose before and after it kept."""
    book.parent.mkdir(parents=True, exist_ok=True)
    old = book.read_text(encoding="utf-8").splitlines(keepends=True) if book.is_file() else []
    marks = [n for n, text in enumerate(old) if text.lstrip().startswith("|")]
    if marks:
        before, after = old[:marks[0]], old[marks[-1] + 1:]
    else:
        before, after = old, []
    before = before if "".join(before).strip() else [HEAD]
    before[-1] = before[-1] if before[-1].endswith("\n") else before[-1] + "\n"
    table = ["| " + " | ".join(COLUMNS) + " |\n", "|" + "---|" * len(COLUMNS) + "\n"]
    table += ["| " + " | ".join(_cell(row.get(col, "")) for col in COLUMNS) + " |\n" for row in rows]
    book.write_text("".join([*before, *table, *after]), encoding="utf-8")


def find(rows: list[dict], word: str) -> dict:
    hit = next((row for row in rows if row["word"] == word), None)
    if hit is None:
        raise SystemExit(f"NOT IN THE BOOK: {word!r}. `ghm spell list` shows every spell.")
    return hit


# ------------------------------------------------------------------ expressions

def lineage(text: str) -> list:
    parts = text.lower().split("-")
    parts = [part.strip() for part in parts]
    bad = [part for part in parts if not PART.fullmatch(part)]
    if bad:
        raise SystemExit(f"REFUSED: a chain is words joined by -, like river-clock-hunger; not {text.strip()!r}")
    return parts


def parse(text: str) -> dict:
    text = " ".join(text.split())
    held = re.search(r"\s*!(\w+)\s*$", text)
    law = held.group(1).lower() if held else ""
    if held:
        text = text[:held.start()].strip()
        if law not in LAWS:
            raise SystemExit(f"REFUSED: a law is held at one of {', '.join('!' + l for l in LAWS)}; not !{law}")
    if "~" in text:
        word, _, stands = (s.strip() for s in text.partition("~"))
        if not WORD.fullmatch(word.lower()) or not stands:
            raise SystemExit("REFUSED: a shrink is  <word> ~ <the long prompt it stands for>")
        return {"what": "shrink", "chain": [], "target": "", "word": word.lower(), "law": law, "stands": stands}
    for mark, what in (("^", "family"), ("%", "drift")):
        if text.endswith(mark):
            word = text[:-1].strip().lower()
            if not WORD.fullmatch(word):
                raise SystemExit(f"REFUSED: {mark} goes after one saved word, like flowtime{mark}")
            if law:
                raise SystemExit(f"REFUSED: a law goes on a saved spell, not on {mark}")
            return {"what": what, "chain": [], "target": "", "word": word, "law": "", "stands": ""}
    left, eq, word = (s.strip() for s in text.partition("="))
    left, gt, target = (s.strip() for s in left.partition(">"))
    chain, word = lineage(left), word.lower()
    if word and word != "?" and not WORD.fullmatch(word):
        raise SystemExit(f"REFUSED: a spell's word is a-z and 0-9, no hyphen (a hyphen is word-math); not {word!r}")
    if eq and not word:
        raise SystemExit("REFUSED: = needs a word after it (or ? to find one)")
    if gt and not WORD.fullmatch(target.lower()):
        raise SystemExit("REFUSED: > is followed by what to breed, like  > piece")
    if len(chain) < 2 and not gt:
        raise SystemExit(f"REFUSED: a chain is 2 or more words joined by -, like river-clock; not {left!r}")
    unknowns = chain.count("?") + (word == "?")
    if unknowns > 1:
        raise SystemExit("REFUSED: one ? at a time")
    if law and (unknowns or not word):
        raise SystemExit("REFUSED: a law needs a named spell:  a-b-c = word !checked")
    what = "find" if unknowns else "breed" if gt else "name" if word else "read"
    return {"what": what, "chain": chain, "target": target.lower(), "word": word, "law": law, "stands": ""}


def pedigree(spell: dict) -> str:
    return "-".join(spell["chain"]) + (f" > {spell['target']}" if spell["target"] else "")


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


def solve(rows: list[dict], text: str) -> list[dict]:
    spell = parse(text)
    want, word = spell["chain"], spell["word"]
    found = []
    for row in rows:
        have = row["chain"].split(" > ")[0].split("-")
        if len(have) != len(want) or any(w not in ("?", h) for w, h in zip(want, have)):
            continue
        if word in ("", "?") or row["word"] == word:
            found.append(row)
    return found


def expand(rows: list[dict], text: str) -> str:
    meaning = {}
    for row in rows:
        meaning[row["word"]] = row["meaning"]
    shown = [part + (f" ({meaning[part]})" if part in meaning else "") for part in lineage(text)]
    return " - ".join(shown)


def family(rows: list[dict], word: str, depth: int = 0, seen: tuple = ()) -> list[str]:
    """A word and, indented under it, every word of its chain that is itself in the dictionary."""
    row = find(rows, word)
    out = ["    " * depth + f"{word} = {row['chain'] or '~'}: {row['meaning']}"]
    if not row["chain"]:
        return out
    words = {other["word"] for other in rows}
    path = (*seen, word)
    for part in row["chain"].split(" > ")[0].split("-"):
        if part in words and part not in path:
            out.extend(family(rows, part, depth + 1, path))
    return out


def content(text: str) -> set:
    return {w for w in re.findall(r"[a-z][a-z']+", text.lower()) if w not in SMALL}


def drift(book: Path, word: str, reading: str) -> tuple[float, dict]:
    said = content(reading)
    if not said:
        raise SystemExit(f"REFUSED: say how {word} was just used:  ghm spell '{word}%' --reading \"<the sentence>\"")
    rows = read(book)
    row = find(rows, word)
    saved = content(row["meaning"])
    shared, either = said & saved, said | saved
    score = round((len(either) - len(shared)) / len(either), 2)
    row["drift"] = f"{score} {datetime.date.today().isoformat()}"
    write(book, rows)
    return score, row


def pieces(word: str) -> list[tuple[str, str]]:
    root, found = place.loadout(), []
    for install in sorted(p for kind in KINDS.values() for p in (root / kind).rglob("install.py")):
        path = install.parent.relative_to(root).as_posix()
        names = re.split(r"[./_-]", path.split("/", 1)[1])
        if KINDS.get(word.rstrip("s")) == path.split("/")[0] or word in names or (len(word) >= 4 and any(n.startswith(word) for n in names)):
            doc = install.read_text(encoding="utf-8", errors="replace").split('"""')
            first = doc[1].strip().splitlines()[0] if len(doc) > 1 and doc[1].strip() else ""
            found.append((path, first.split(":", 1)[-1].strip()[:110]))
    return found


def breed(text: str, most: int = 4) -> str:
    spell = parse(text)
    if spell["what"] != "breed":
        raise SystemExit("REFUSED: breed is  a-b-c > piece")
    named = pedigree(spell)
    lines = [f"BREED {named}  (order matters: each word bends the one before it)"]
    for part in spell["chain"]:
        found = pieces(part)
        count = len(found)
        tail = " (an idea, not a piece)" if not count else ""
        lines.append(f"  {part}: {count} piece{'' if count == 1 else 's'}{tail}")
        lines.extend(f"      {path}: {what}" for path, what in found[:most])
    lines.append(f"Next: multiply the chain in the session into one {spell['target']}: what it does, its hook or check, what it"
                 f" costs a session. Then save it:  ghm spell '{named} = <word>' --meaning \"<one line>\"")
    return "\n".join(lines)


def echo(row: dict) -> str:
    return ("Word-math: a-b-c multiplies words left to right into one NEW meaning, made from what the words share and "
            "what lies between them: (a-b) first, then that times c. Order matters.\n"
            f"Multiply this chain. Show each step in one line, then the meaning in one line:\n  {row['chain']}")


def prove(book: Path, word: str, verdict: str, reading: str = "") -> dict:
    marks = {"match": "checked", "miss": "missed" + (f": {reading}" if reading else "")}
    if verdict not in marks:
        raise SystemExit("REFUSED: --verdict match or miss")
    rows = read(book)
    row = find(rows, word)
    row["proof"] = marks[verdict]
    write(book, rows)
    return row


def tokens(text: str) -> int:
    return max(1, round(len(text) / 4))


def blind(book: Path, word: str):
    row = find(read(book), word)
    if not row["chain"]:
        raise SystemExit(f"REFUSED: {word!r} has no chain to prove blind (a ~ word stands for a prompt)")
    guess = " ".join((place.sdk("hookkit").ask(row["chain"].split(" > ")[0], system=BLIND_SYSTEM) or "").split()[:60])
    if not content(guess):
        return None
    score, _ = drift(book, word, guess)
    overlap = round(1 - score, 2)
    return guess, overlap, prove(book, word, "match" if overlap >= BLIND_MATCH else "miss", guess)


BOILER_FILES, BOILER_TIMES = 3, 5     # a clause in this many files, this many times over, is a template line


def propose(root: Path, top: int = 10, book: Path | None = None) -> list[dict]:
    """Paths, URLs, handles, words with digits and template lines (the same clause in many files) are left out."""
    clauses = []
    for sub in ("handoffs", "memory", "workshop/vaults/sessions"):
        for path in sorted((root / sub).rglob("*")) if (root / sub).is_dir() else []:
            if not path.is_file() or "archived" in path.parts or path.suffix not in (".md", ".txt", ".tsv") \
                    or path.stat().st_size > 2_000_000:
                continue
            text = re.sub(r"\S*[/@\\]\S*", " ", path.read_text(encoding="utf-8", errors="replace").lower())
            clauses += [(path, c.strip()) for c in re.split(r"[.!?;:,()\[\]{}|\"\n\t`*#>]+", text) if c.strip()]
    files: dict = {}
    for path, c in clauses:
        files.setdefault(c, []).append(path)
    seen: dict = {}
    for _, sentence in clauses:
        if len(set(files[sentence])) >= BOILER_FILES and len(files[sentence]) >= BOILER_TIMES:
            continue
        words = re.findall(r"[a-z][a-z0-9']*", sentence)
        for n in (2, 3, 4):
            for i in range(len(words) - n + 1):
                gram = words[i:i + n]
                if gram[0] in STOP or gram[-1] in STOP or sum(w not in STOP for w in gram) < 2 \
                        or any(ch.isdigit() for w in gram for ch in w):
                    continue
                seen[" ".join(gram)] = seen.get(" ".join(gram), 0) + 1
    rows = read(book) if book else []
    have, stands = {r["word"] for r in rows}, {r["stands"].lower() for r in rows}
    kept = {p: c for p, c in seen.items() if c >= 3 and p not in stands}
    for p in sorted(kept, key=len):
        if any(p != q and p in q and kept[q] * 5 >= kept[p] * 4 for q in kept):
            del kept[p]
    out = []
    for phrase, count in kept.items():
        word = "".join(w[:4] for w in phrase.split() if w not in STOP)[:12].replace("'", "")[:12]
        while word in have and len(word) < 20:
            word += "x"
        saved = tokens(phrase) - tokens(word)
        if saved >= 3 and WORD.fullmatch(word):
            out.append({"phrase": phrase, "count": count, "saved": saved, "word": word, "total": count * saved,
                        "cmd": "ghm spell '" + f"{word} ~ {phrase}".replace("'", "'\\''") + "'"})
    return sorted(out, key=lambda r: (-r["total"], r["phrase"]))[:max(0, top)]


def line(row: dict) -> str:
    marks = [row["proof"].split(":")[0]]
    if row["law"]:
        marks.append(f"!{row['law']}")
    if row["button"]:
        marks.append(f"button {row['button']}")
    if row["drift"]:
        marks.append(f"drift {row['drift'].split()[0]}")
    shown = (row["chain"] or "~ " + row["stands"])[:40]
    return f"  {row['word']:<16}{shown:<42}" + " ".join(filter(None, marks))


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
