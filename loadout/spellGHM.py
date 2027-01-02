"""spellGHM, Max's word-math made into spells (GHM marks a tool that lives in GithubMaster).

Word-math: `a-b-c` multiplies words, left to right, into one new meaning: (a-b) first, then that times c. Order matters.
Six symbols do the rest; each is typed the same in chat and here, in single quotes (`ghm spell '<expression>'`): a
shell turns an unquoted ~ into the home folder and ? into file names, and bash reads ! inside double quotes.

    =   name it       river-clock = flowtime              save the chain's meaning under a word (a spell)
    >   breed         guard-memory-sleep > piece          a brief for a new GithubMaster piece: the pieces each word
                                                          names, in order; `= nightguard` after it saves the result
    ~   shrink        deepcheck ~ review, test, falsify   a word that stands in for a long prompt; tokens saved per use
    !   law           fast-honest-cheap = trustline !checked   the word is a rule held at a strength: refused, built,
                                                          checked, told (the constitution's); above told it needs a
                                                          holder (--holder <file>) or it is listed as NEEDS HOLDER
    ^   family        wavewant^                           the tree of saved words it was built from, all the way down
    %   drift         flowtime% --reading "<how it was just used>"   word overlap of that use with the saved meaning
    ?   find          ?-clock = flowtime, river-clock = ?   one unknown, anywhere: spells in the book that fit
                      ? streak                            words after ? : spells that hold them all, in any part

A spell's parts: meaning (one line; Claude works it out in the session, Max confirms it), button (optional: a ghm button
the word runs, made through chainGHM, same fence), proof (told = saved; checked = a blind reader got the meaning from
the chain alone; missed = it did not), law, holder, stands (the long prompt of a ~ word), drift (the last % score).

    ghm spell '<expression>' [--meaning "<one line>"] [--button "<label>: <step>, then <step>"] [--holder <file>]
    ghm spell list | laws | shrink           every spell; the laws and their holders; the ~ words and their savings
    ghm spell show <word> | echo <word> | run <word> [<folder>]
    ghm spell prove <word> --verdict match|miss [--reading "<what the blind reader said>"]
    ghm spell blind <word> | --all [--max 5]  a small model sees ONLY the chain and guesses; scored against the meaning
                                              (overlap >= 0.2 = match) and recorded by prove; one model call a spell
    ghm spell propose [--top 10]              recurring phrases in handoffs/, memory/, workshop/vaults/sessions/ that
                                              would make good ~ words, with the line to save each; writes nothing
    python <GithubMaster>/loadout/spellGHM.py --fuzz [N]    random books and expressions against the invariants
    python <GithubMaster>/loadout/spellGHM.py --selftest

A chain with no symbol is read: saved words in it are swapped for their meanings, and spells it matches are listed.
The book is a markdown table, one row a spell: `--book <file>`; default <folder>/.claude/skills/word-math/dictionary.md
(--folder, default here). Only a saving expression (=, ~), prove and % write it; every line outside the table is kept.
A spell's word is a-z and 0-9, no hyphen (a hyphen is word-math); a chain's words may also hold ' (don't). A chain is
2 or more words, except before > (one word may breed). A law is the last thing typed: ` !checked` at the very end.
"""

from __future__ import annotations

import argparse
import datetime
import re
import sys
import tempfile
from pathlib import Path

LOADOUT = Path(__file__).resolve().parent
BOOK = Path(".claude") / "skills" / "word-math" / "dictionary.md"
WORD = re.compile(r"[a-z][a-z0-9]{0,39}")
PART = re.compile(r"[a-z][a-z0-9']{0,39}|\?")
LAWS = ("refused", "built", "checked", "told")          # strongest first, as CONSTITUTION.md holds its articles
KINDS = {"guard": "guards", "check": "checks", "kit": "kits"}
COLUMNS = ("date", "chain", "word", "meaning", "button", "proof", "law", "holder", "stands", "drift")
ACTS = ("list", "laws", "shrink", "show", "echo", "run", "prove", "blind", "propose")
SMALL = set("a an the and or of to in on at for with by is it its be as that this from then than but not no".split())
HEAD = ("# word-math spell book (Max's coined words)\n\n"
        "One row a spell. Written by `ghm spell` (GithubMaster loadout/spellGHM.py); ask Max before adding.\n"
        "proof: told = saved, unproven; checked = a blind reader got it from the chain alone; missed = it did not.\n"
        "law: the strength the word is held at (refused, built, checked, told); holder: what holds it.\n\n")


# ---------------------------------------------------------------- the book

def norm(text: str) -> str:
    return " ".join(str(text).split())              # one line, single spaces: what a cell holds


def cell(text: str) -> str:
    """A table cell: one line; `\\` and `|` escaped (`\\\\`, `\\|`) so a meaning with a pipe survives write/read."""
    return norm(text).replace("\\", "\\\\").replace("|", "\\|")


def unescape_row(line: str) -> list[str]:
    """The cells of one table line, honouring the escapes cell() writes."""
    cells, cur, i, closed = [], [], 0, False
    text = line.strip()
    while i < len(text):
        ch = text[i]
        closed = False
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
    return cells[1:]                                # the text before the leading |


def read(book: Path) -> list[dict]:
    """Rows of the book's table. Rows with fewer columns (the 4-column first book) are read too."""
    if not book.is_file():
        return []
    rows = []
    for line in book.read_text(encoding="utf-8").splitlines():
        cells = unescape_row(line) if line.lstrip().startswith("|") else []
        if len(cells) < 4 or cells[0] in ("date", "") or set(cells[0]) <= set("-: "):
            continue
        row = dict(zip(COLUMNS, cells + [""] * (len(COLUMNS) - len(cells))))
        row["word"] = row["word"].lstrip("= ").strip()
        row["proof"] = row["proof"] or "told"
        rows.append(row)
    return rows


def write(book: Path, rows: list[dict]) -> None:
    """The table rewritten; every line before it and after it kept as it was (a new book gets HEAD)."""
    book.parent.mkdir(parents=True, exist_ok=True)
    lines = book.read_text(encoding="utf-8").splitlines(keepends=True) if book.is_file() else []
    table = [i for i, text in enumerate(lines) if text.lstrip().startswith("|")]
    before, after = (lines[:table[0]], lines[table[-1] + 1:]) if table else (lines, [])
    if not "".join(before).strip():
        before = [HEAD]
    if not before[-1].endswith("\n"):
        before[-1] += "\n"
    head = "| " + " | ".join(COLUMNS) + " |\n|" + "---|" * len(COLUMNS) + "\n"
    body = "".join("| " + " | ".join(cell(row.get(c, "")) for c in COLUMNS) + " |\n" for row in rows)
    book.write_text("".join(before) + head + body + "".join(after), encoding="utf-8")


def find(rows: list[dict], word: str) -> dict:
    for row in rows:
        if row["word"] == word:
            return row
    raise SystemExit(f"NOT IN THE BOOK: {word!r}. `ghm spell list` shows every spell.")


# ---------------------------------------------------------------- the words

def chain_of(text: str) -> list:
    parts = [p.strip().lower() for p in text.split("-")]
    if not all(PART.fullmatch(p) for p in parts):
        raise SystemExit(f"REFUSED: a chain is words joined by -, like river-clock-hunger; not {text.strip()!r}")
    return parts


def parse(text: str) -> dict:
    """One expression as its parts: what (name, breed, shrink, family, drift, read), chain, target, word, law, stands."""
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
            raise SystemExit('REFUSED: a shrink is  <word> ~ <the long prompt it stands for>')
        return {"what": "shrink", "chain": [], "target": "", "word": word.lower(), "law": law, "stands": stands}
    for mark, what in (("^", "family"), ("%", "drift")):
        if text.endswith(mark):
            word = text[:-1].strip().lower()
            if not WORD.fullmatch(word):
                raise SystemExit(f"REFUSED: {mark} goes after one saved word, like flowtime{mark}")
            if law:
                raise SystemExit(f"REFUSED: a law goes on a saved spell, not on {mark}")
            return {"what": what, "chain": [], "target": "", "word": word, "law": "", "stands": ""}
    if re.fullmatch(r"\?\s+[^=>?]+", text) and not law:
        return {"what": "search", "chain": [], "target": "", "word": text[1:].strip().lower(), "law": "", "stands": ""}
    left, eq, word = (s.strip() for s in text.partition("="))
    left, gt, target = (s.strip() for s in left.partition(">"))
    chain = chain_of(left)
    word = word.lower()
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


def chain_text(spell: dict) -> str:
    return "-".join(spell["chain"]) + (f" > {spell['target']}" if spell["target"] else "")


def add(book: Path, text: str, meaning: str = "", button: str = "", holder: str = "",
        data: Path | None = None, today: str = "") -> dict:
    """Save a spell: `a-b-c = word [!law]`, `a-b-c > piece = word [!law]`, or `word ~ long prompt`."""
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
    parts, known = list(spell["chain"]), {row["word"]: row["chain"] for row in rows}
    reached = set()
    while parts:                                       # every word the chain is built from, all the way down
        part = parts.pop()
        if part not in reached:
            reached.add(part)
            parts += known.get(part, "").split(" > ")[0].split("-") if known.get(part) else []
    if word in reached:
        raise SystemExit(f"REFUSED: {word!r} would be made of itself (its chain leads back to it); a word needs other words")
    if button:
        chain = chains()
        if word in chain.every(data or ghm_data()):
            raise SystemExit(f"REFUSED: a button named {word!r} exists already; `ghm chain list` shows it")
        _, label, steps = chain.compiled(button)
        chain.save(data or ghm_data(), word, label, steps)         # the fence holds every step, or nothing is written
    row = {"date": today or datetime.date.today().isoformat(), "chain": chain_text(spell), "word": word,
           "meaning": meaning, "button": word if button else "", "proof": "told", "law": spell["law"],
           "holder": holder, "stands": spell["stands"], "drift": ""}
    write(book, rows + [row])
    return row


def solve(rows: list[dict], text: str) -> list[dict]:
    """Spells that fit a pattern: one ? in the chain (any one word) or as the word; no ? lists the exact chain."""
    spell = parse(text)
    parts, word = spell["chain"], spell["word"]
    if spell["what"] == "search":
        return [row for row in rows if all(w in f"{row['word']} {row['chain']} {row['meaning']} {row['stands']}".lower() for w in word.split())]
    def fits(row):
        have = row["chain"].split(" > ")[0].split("-")
        return (len(have) == len(parts) and all(p in ("?", h) for p, h in zip(parts, have))
                and (word in ("", "?") or word == row["word"]))
    return [row for row in rows if fits(row)]


def expand(rows: list[dict], text: str) -> str:
    known = {row["word"]: row["meaning"] for row in rows}
    return " - ".join(f"{p} ({known[p]})" if p in known else p for p in chain_of(text))


def family(rows: list[dict], word: str, depth: int = 0, seen: tuple = ()) -> list[str]:
    """The tree of saved words a spell was built from: each part of its chain that is itself a spell, all the way down."""
    row = find(rows, word)
    lines = [f"{'    ' * depth}{word} = {row['chain'] or '~'}: {row['meaning']}"]
    known = {r["word"] for r in rows}
    for part in row["chain"].split(" > ")[0].split("-") if row["chain"] else []:
        if part in known and part not in seen + (word,):
            lines += family(rows, part, depth + 1, seen + (word,))
    return lines


def content(text: str) -> set:
    return {w for w in re.findall(r"[a-z][a-z']+", text.lower()) if w not in SMALL}


def drift(book: Path, word: str, reading: str) -> tuple[float, dict]:
    """How far one use of a word sits from its saved meaning: 1 - word overlap (Jaccard) of their content words.
    Rough on purpose: 0 = the same words, 1 = none shared. Kept in the book's drift column as the last score."""
    rows = read(book)
    row = find(rows, word)
    said, saved = content(reading), content(row["meaning"])
    if not said:
        raise SystemExit(f"REFUSED: say how {word} was just used:  ghm spell '{word}%' --reading \"<the sentence>\"")
    score = round(1 - len(said & saved) / len(said | saved), 2)
    row["drift"] = f"{score} {datetime.date.today().isoformat()}"
    write(book, rows)
    return score, row


def pieces(word: str) -> list[tuple[str, str]]:
    """GithubMaster pieces a word names: a kind (guard, check, kit) or any piece whose path holds the word."""
    found = []
    for install in sorted(p for kind in KINDS.values() for p in (LOADOUT / kind).rglob("install.py")):
        path = install.parent.relative_to(LOADOUT).as_posix()
        kind_hit = KINDS.get(word.rstrip("s")) == path.split("/")[0]
        names = re.split(r"[./_-]", path.split("/", 1)[1])
        if kind_hit or word in names or (len(word) >= 4 and any(name.startswith(word) for name in names)):
            doc = install.read_text(encoding="utf-8", errors="replace").split('"""')
            first = doc[1].strip().splitlines()[0] if len(doc) > 1 and doc[1].strip() else ""
            found.append((not kind_hit, path, first.split(":", 1)[-1].strip()[:110]))
    return [(path, what) for _, path, what in sorted(found)]         # a kind's own pieces before others that hold the word


def breed(text: str, most: int = 4) -> str:
    """The brief for a new piece: the chain in order, and for each word the pieces it names (at most `most` shown)."""
    spell = parse(text)
    if spell["what"] != "breed":
        raise SystemExit("REFUSED: breed is  a-b-c > piece")
    out = [f"BREED {chain_text(spell)}  (order matters: each word bends the one before it)"]
    for part in spell["chain"]:
        found = pieces(part)
        out.append(f"  {part}: {len(found)} piece{'s' * (len(found) != 1)}" + ("" if found else " (an idea, not a piece)"))
        out += [f"      {path}: {what}" for path, what in found[:most]]
    out.append(f"Next: multiply the chain in the session into one {spell['target']}: what it does, its hook or check, what it"
               f" costs a session. Then save it:  ghm spell '{chain_text(spell)} = <word>' --meaning \"<one line>\"")
    return "\n".join(out)


def echo(row: dict) -> str:
    return ("Word-math: a-b-c multiplies words left to right into one NEW meaning, made from what the words share and "
            "what lies between them: (a-b) first, then that times c. Order matters.\n"
            f"Multiply this chain. Show each step in one line, then the meaning in one line:\n  {row['chain']}")


def prove(book: Path, word: str, verdict: str, reading: str = "") -> dict:
    if verdict not in ("match", "miss"):
        raise SystemExit("REFUSED: --verdict match or miss")
    rows = read(book)
    row = find(rows, word)
    row["proof"] = "checked" if verdict == "match" else "missed" + (f": {reading}" if reading else "")
    write(book, rows)
    return row


def tokens(text: str) -> int:
    return max(1, round(len(text) / 4))          # about 4 characters a token: an estimate, said as one


BLIND_MATCH = 0.2        # a blind guess matches when its content words overlap the saved meaning by at least this (Jaccard)
BLIND_SYSTEM = ("You are shown a coined word-math chain: words joined by -, multiplied left to right into one new meaning "
                "(order matters). Answer with ONE line: what the chain means. No preamble.")


def blind(book: Path, word: str) -> tuple[str, float, dict] | None:
    """Blind proof: a small model sees ONLY the chain, guesses a one-line meaning; the guess is scored against the saved
    meaning with drift() and recorded with prove(): match if overlap >= BLIND_MATCH, else miss (the guess is the reading).
    None, and the book untouched, if the model gave nothing."""
    row = find(read(book), word)
    if not row["chain"]:
        raise SystemExit(f"REFUSED: {word!r} has no chain to prove blind (a ~ word stands for a prompt)")
    sys.path.insert(0, str(LOADOUT / "kits"))
    import hookkit
    guess = " ".join((hookkit.ask(row["chain"].split(" > ")[0], system=BLIND_SYSTEM) or "").split()[:60])
    if not content(guess):
        return None
    score, _ = drift(book, word, guess)
    overlap = round(1 - score, 2)
    return guess, overlap, prove(book, word, "match" if overlap >= BLIND_MATCH else "miss", guess)


def blind_all(book: Path, most: int = 5) -> list[str]:
    """Blind-prove spells still at proof `told`, at most `most` (each is a model call). One report line each."""
    todo = [r["word"] for r in read(book) if r["proof"] == "told" and r["chain"]][:max(0, most)]
    out = []
    for word in todo:
        got = blind(book, word)
        out.append(f"  {word}: NO ANSWER, unchanged" if got is None else
                   f"  {word}: {got[2]['proof'].split(':')[0]} (overlap {got[1]}; guess: {got[0]})")
    return out or ["  nothing at proof told"]


STOP = SMALL | set("i you we they he she was were are am been has have had do does did will would can could should may "
                   "might must so if when which who what there here also just only very more most into over out up "
                   "down about after before all any each our your their his her my me us them these those".split())


BOILER_FILES, BOILER_TIMES = 3, 5     # a clause in this many files, this many times over, is a template line


def propose(root: Path, top: int = 10, book: Path | None = None) -> list[dict]:
    """Recurring 2-4 word phrases in the repo's own prose (handoffs/, memory/, workshop/vaults/sessions/; never
    archived/) that would make good ~ shorthands. Writes nothing. Each: phrase, count, saved (tokens a use), word, cmd.
    Left out: paths, URLs and handles (owner/repo, a@b), words with digits (ids), and template lines: a clause written
    word for word into BOILER_FILES files and BOILER_TIMES times is a generator's, not prose anyone types."""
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
    have = {r["word"] for r in read(book)} if book else set()
    stands = {r["stands"].lower() for r in read(book)} if book else set()
    kept = {p: c for p, c in seen.items() if c >= 3 and p not in stands}
    for p in sorted(kept, key=len):                   # a phrase inside a longer one that is nearly as common adds nothing
        if any(p != q and p in q and kept[q] * 5 >= kept[p] * 4 for q in kept):
            del kept[p]
    out = []
    for phrase, count in kept.items():
        short = "".join(w[:4] for w in phrase.split() if w not in STOP)[:12]  # content words only
        short = short.replace("'", "")[:12]
        while short in have and len(short) < 20:
            short += "x"
        saved = tokens(phrase) - tokens(short)
        if saved >= 3 and WORD.fullmatch(short):          # under 3 tokens a use is not worth a word to learn
            out.append({"phrase": phrase, "count": count, "saved": saved, "word": short, "total": count * saved,
                        "cmd": "ghm spell '" + f"{short} ~ {phrase}".replace("'", "'\\''") + "'"})
    return sorted(out, key=lambda r: (-r["total"], r["phrase"]))[:max(0, top)]


# ---------------------------------------------------------------- the rest of ghm

def chains():
    sys.path.insert(0, str(LOADOUT))
    import chainGHM
    return chainGHM


def ghm_data() -> Path:
    sys.path.insert(0, str(LOADOUT))
    import ghmGHM
    return ghmGHM.DATA


def line(row: dict) -> str:
    marks = " ".join(x for x in (row["proof"].split(":")[0], f"!{row['law']}" if row["law"] else "",
                                 f"button {row['button']}" if row["button"] else "",
                                 f"drift {row['drift'].split()[0]}" if row["drift"] else "") if x)
    return f"  {row['word']:<16}{(row['chain'] or '~ ' + row['stands'])[:40]:<42}{marks}"


def main(argv: list | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--selftest"]:
        return selftest()
    if argv[:1] == ["--fuzz"]:
        bad = fuzz(int(argv[1]) if argv[1:2] else 300)
        print("\n".join(bad) or "spellGHM fuzz OK")
        return 1 if bad else 0
    if argv[:1] == ["spell"]:
        argv = argv[1:]
    if argv and argv[0] in ("add", "solve", "expand"):          # the first words; the expression says it all now
        argv = argv[1:]
    parser = argparse.ArgumentParser(prog="ghm spell", description=__doc__.split("\n\n")[1],
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("words", nargs="*")
    for flag in ("--meaning", "--button", "--holder", "--verdict", "--reading", "--book"):
        parser.add_argument(flag, default="")
    parser.add_argument("--folder", default=".")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--max", type=int, default=5)
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args(argv)
    args.what, args.word, args.where = (args.words + ["", "", ""])[:3] if args.words else ("list", "", "")
    book = Path(args.book) if args.book else Path(args.folder) / BOOK
    rows = read(book)
    act = args.what if args.what in ACTS else "say"
    if act in ("show", "echo", "run", "prove") or (act == "blind" and not args.all):
        if not args.word:
            raise SystemExit(f"REFUSED: ghm spell {act} <word>")
    if act == "blind":
        if args.all:
            print("\n".join(blind_all(book, args.max)))
            return 0
        got = blind(book, args.word)
        if got is None:
            print(f"NO ANSWER from the model: {args.word} unchanged")
            return 1
        print(f"BLIND {args.word}: {got[2]['proof'].split(':')[0]} (overlap {got[1]}, match at {BLIND_MATCH}); guess: {got[0]}")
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
        row = find(rows, args.word)
        print("\n".join(f"{c:<8}{row[c]}" for c in COLUMNS if row[c]))
    elif act == "echo":
        print(echo(find(rows, args.word)))
    elif act == "prove":
        row = prove(book, args.word, args.verdict, args.reading)
        print(f"PROOF {row['word']}: {row['proof']}")
    elif act == "run":
        row = find(rows, args.word)
        if not row["button"]:
            raise SystemExit(f"REFUSED: {row['word']!r} has no button")
        if row["button"] != row["word"]:      # add() names a spell's button by the spell; a hand-edited book may not name another
            raise SystemExit(f"REFUSED: {row['word']!r} names the button {row['button']!r}; a spell runs only the button saved under its word")
        return chains().main(["chain", "run", row["button"], args.where or "."], ghm_data())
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


# ---------------------------------------------------------------- fuzz

def fuzz(n: int = 300, seed: int = 7) -> list[str]:
    """Random books and expressions against the invariants: write/read round-trips every cell (whitespace folded),
    every refusal is a SystemExit starting with REFUSED, family() ends, nothing else is ever raised. Fixed seed."""
    import random
    rng, bad = random.Random(seed), []
    atoms = ["river", "clock", "a", "b", "x1", "don't", "é", "ünï", "it's", "q'", "'", "-", "", " ", "?", "A", "9", "~", "!", "^", "%",
             ">", "=", "wave|want", "k\\", "ping", "pong", "ab", "cd", "ef"]
    meanings = ["time that flows", "a | b", "line one\nline two", "   ", "", "|", "||", "x\\", "\\|", "\\\\|", "ünï côde", "it's it's",
                "a |b| c", "---", ":--", "tab\there", "= word", "`code`", "end |"]
    def word():
        return rng.choice(["river", "clock", "ping", "pong", "ab", "cd", "ef", "x9", "é", "a-b", "", "?", "Q", "it's"] + [
            "".join(rng.choice("abcdef") for _ in range(rng.randint(1, 3)))])
    def expr():
        chain = "-".join(rng.choice(atoms) for _ in range(rng.randint(1, 4)))
        tail = rng.choice(["", " = " + word(), " = " + word(), " > " + word() + " = " + word(), " ~ " + rng.choice(meanings),
                           "^", "%", " !checked", " = " + word() + " !" + rng.choice(["told", "built", "bogus"])])
        return chain + tail if rng.random() < .85 else rng.choice(atoms) + rng.choice(atoms) + " " + rng.choice(atoms)
    def calm(name, call):
        try:
            return call()
        except SystemExit as stop:
            msg = str(stop.code)
            if not (msg.startswith("REFUSED") or msg.startswith("NOT IN THE BOOK")):
                bad.append(f"{name}: SystemExit not starting REFUSED: {msg[:80]!r}")
        except Exception as err:                       # noqa: BLE001  an uncaught exception is the bug
            bad.append(f"{name}: uncaught {type(err).__name__}: {err}")
    with tempfile.TemporaryDirectory() as tmp:
        for rnd in range(max(1, n // 20)):
            book = Path(tmp) / f"b{rnd}.md"
            for _ in range(20):
                text = expr()
                calm(f"parse {text!r}", lambda: parse(text))
                calm(f"add {text!r}", lambda: add(book, text, rng.choice(meanings), today="2026-12-04"))
                calm(f"expand {text!r}", lambda: expand(read(book), text))
                calm(f"solve {text!r}", lambda: solve(read(book), text))
                rows = read(book)
                if rows:
                    pick = rng.choice(rows)["word"]
                    calm(f"family {pick}", lambda: family(rows, pick))
                    calm(f"drift {pick}", lambda: drift(book, pick, rng.choice(meanings)))
                    calm(f"prove {pick}", lambda: prove(book, pick, rng.choice(["match", "miss", "?"]), rng.choice(meanings)))
            rows = read(book)
            raw = [dict(r, meaning=rng.choice(meanings), proof=rng.choice(["told", "missed: a | b"])) for r in rows]
            write(book, raw)
            want = [{c: norm(r.get(c, "")) for c in COLUMNS} for r in raw]
            got = [{c: r[c] for c in COLUMNS} for r in read(book)]
            if got != want:
                bad.append(f"round trip changed the rows: {[(g, w) for g, w in zip(got, want) if g != w][:1]}")
            for r in rows:
                calm(f"family {r['word']}", lambda: family(rows, r["word"]))
    return bad


# ---------------------------------------------------------------- selftest

def selftest() -> int:
    import contextlib, io
    fails = []
    def expect(name, got, want):
        if got != want:
            fails.append(f"{name}: got {got!r}, want {want!r}")
    def refused(name, call):
        try:
            call()
            fails.append(f"{name}: not refused")
        except SystemExit:
            pass
    with tempfile.TemporaryDirectory() as tmp:
        book, data = Path(tmp) / "book.md", Path(tmp) / "data"
        book.write_text("# my book\nA note Max wrote.\n\n| date | chain | = word | meaning |\n|---|---|---|---|\n"
                        "| 2026-12-04 | river-clock | = flowtime | time that moves on its own |\n", encoding="utf-8")
        expect("old 4-column row read", [(r["word"], r["proof"]) for r in read(book)], [("flowtime", "told")])
        # = name it
        add(book, "hunger-river-clock = wavewant", "want that comes in timed waves", today="2026-12-04")
        expect("add keeps the old row", [r["word"] for r in read(book)], ["flowtime", "wavewant"])
        refused("same word twice", lambda: add(book, "a-b = flowtime", "x"))
        refused("hyphen in the word", lambda: add(book, "a-b = flow-time", "x"))
        refused("one word is no chain", lambda: add(book, "river = x", "x"))
        refused("no meaning", lambda: add(book, "a-b = c", " "))
        refused("? in add", lambda: add(book, "?-b = c", "x"))
        refused("= with nothing after", lambda: parse("a-b ="))
        # ? find
        refused("two ?", lambda: solve(read(book), "?-? = flowtime"))
        rows = read(book)
        expect("find the first word", [r["word"] for r in solve(rows, "?-clock = flowtime")], ["flowtime"])
        expect("find the word", [r["word"] for r in solve(rows, "river-clock = ?")], ["flowtime"])
        expect("find a middle word", [r["word"] for r in solve(rows, "hunger-?-clock")], ["wavewant"])
        expect("order matters", solve(rows, "clock-river = ?"), [])
        expect("read swaps saved words", expand(rows, "flowtime-hunger"), "flowtime (time that moves on its own) - hunger")
        # ^ family
        add(book, "flowtime-wavewant = tidehunger", "time that keeps bringing the want back", today="2026-12-04")
        tree = family(read(book), "tidehunger")
        expect("family goes down both parents", [t.split(" =")[0] for t in tree], ["tidehunger", "    flowtime", "    wavewant"])
        expect("^ parses", parse("tidehunger^")["what"], "family")
        refused("a word made of itself", lambda: add(book, "selfie-selfie = selfie", "x"))
        add(book, "ping-north = pong", "ping pointed north", today="2026-12-04")
        refused("a word made of its own child", lambda: add(book, "pong-south = ping", "x"))
        expect("refused cycle wrote no row", "ping" in [r["word"] for r in read(book)], False)
        # ! law
        add(book, "fast-honest-cheap = trustline !checked", "say what is true, quickly, for little", today="2026-12-04")
        expect("law kept", find(read(book), "trustline")["law"], "checked")
        refused("unknown law", lambda: parse("a-b = c !maybe"))
        refused("law without a word", lambda: parse("a-b !checked"))
        with contextlib.redirect_stdout(io.StringIO()):
            expect("laws exit 1 while a law needs a holder", main(["laws", "--book", str(book)]), 1)
        # ~ shrink
        add(book, "deepcheck ~ review the diff, run the tests, name a falsifier, then say what broke", today="2026-12-04")
        row = find(read(book), "deepcheck")
        expect("shrink keeps the long prompt", (row["chain"], row["stands"][:10], row["meaning"][:10]), ("", "review the", "review the"))
        with contextlib.redirect_stdout(io.StringIO()):
            expect("shrink lists", main(["shrink", "--book", str(book)]), 0)
        add(book, "loud ~ say it twice! then stop !told", today="2026-12-04")
        expect("! inside a prompt stays, the last one is the law", (find(read(book), "loud")["stands"], find(read(book), "loud")["law"]),
               ("say it twice! then stop", "told"))
        refused("holder that is not there", lambda: add(book, "q-r = held !built", "x", holder=str(Path(tmp) / "nope")))
        refused("shrink needs a prompt", lambda: parse("deepcheck ~ "))
        # % drift
        score, _ = drift(book, "flowtime", "time that moves on its own")
        expect("same words drift 0", score, 0.0)
        score, _ = drift(book, "flowtime", "a cheap lunch")
        expect("other words drift 1", score, 1.0)
        expect("drift kept on disk", find(read(book), "flowtime")["drift"].split()[0], "1.0")
        # > breed
        brief = breed("guard-memory-sleep > piece")
        expect("breed names guard pieces", "\n      guards/" in brief, True)
        expect("breed keeps the order", brief.splitlines()[0].startswith("BREED guard-memory-sleep > piece"), True)
        add(book, "guard-memory-sleep > piece = nightguard !checked", "a guard that replays what it blocked overnight",
            holder=str(book), today="2026-12-04")
        expect("bred spell saved with its target", find(read(book), "nightguard")["chain"], "guard-memory-sleep > piece")
        expect("one letter names no piece", "a: 0 pieces" in breed("a-b > piece"), True)
        refused("> needs what to breed", lambda: parse("a-b >"))
        # the book and proof
        hidden = echo(find(read(book), "wavewant"))
        expect("echo hides word and meaning", ("wavewant" in hidden, "waves" in hidden, "hunger-river-clock" in hidden),
               (False, False, True))
        expect("prove match", prove(book, "flowtime", "match")["proof"], "checked")
        expect("prove miss", prove(book, "wavewant", "miss", "a flood")["proof"], "missed: a flood")
        refused("bad verdict", lambda: prove(book, "flowtime", "maybe"))
        expect("prose kept", book.read_text(encoding="utf-8").startswith("# my book\nA note Max wrote.\n\n| date"), True)
        # buttons
        add(book, "health-spend = weekcheck", "health then cost", button="Week check: doctor {ws}, then usage {ws}", data=data)
        expect("button saved under the word", "[weekcheck]" in (data / "chains.txt").read_text(encoding="utf-8"), True)
        chains().save(data, "taken", "Mine", [["doctor", "{ws}"]])
        refused("button name taken", lambda: add(book, "c-d = taken", "x", button="X: doctor {ws}", data=data))
        refused("button outside the fence", lambda: add(book, "a-b = evil", "x", button="Evil: rm -rf /", data=data))
        expect("refused button wrote no row", "evil" in [r["word"] for r in read(book)], False)
        write(book, [*read(book), {"date": "2026-01-01", "chain": "a-b", "word": "planted", "meaning": "m", "button": "taken", "proof": "told"}])
        refused("a hand-edited book naming another button", lambda: main(["run", "planted", "--book", str(book)]))
        # a pipe and a newline in a meaning survive the table
        add(book, "pipe-line = pipeline", "a | b\nc \\| d \\", today="2026-12-04")
        expect("pipe, newline, backslash round-trip", find(read(book), "pipeline")["meaning"], "a | b c \\| d \\")
        expect("a pipe row keeps its columns", find(read(book), "pipeline")["proof"], "told")
        # blind proof (GHM_ASK_STUB stands in for the model: no call, no cost)
        import os
        os.environ["GHM_ASK_STUB"] = "time that moves on its own"
        expect("blind match", blind(book, "flowtime")[2]["proof"], "checked")
        os.environ["GHM_ASK_STUB"] = "a cheap lunch"
        got = blind(book, "flowtime")
        expect("blind miss keeps the guess", (got[2]["proof"], got[0]), ("missed: a cheap lunch", "a cheap lunch"))
        os.environ["GHM_ASK_STUB"] = ""
        expect("blind with no answer changes nothing", (blind(book, "flowtime"), find(read(book), "flowtime")["proof"]),
               (None, "missed: a cheap lunch"))
        refused("blind a ~ word", lambda: blind(book, "deepcheck"))
        refused("blind an unknown word", lambda: blind(book, "nope"))
        os.environ["GHM_ASK_STUB"] = "time that moves on its own"
        with contextlib.redirect_stdout(io.StringIO()):
            expect("cli blind --all caps at --max", len(blind_all(book, 1)), 1)
            expect("cli blind word", main(["blind", "flowtime", "--book", str(book)]), 0)
        expect("blind --all only takes told", all(r["proof"] != "told" for r in read(book) if r["word"] == "flowtime"), True)
        del os.environ["GHM_ASK_STUB"]
        # propose: recurring phrases, writes nothing
        prose = Path(tmp) / "repo"
        for sub, name in (("handoffs", "h.md"), ("memory/facts", "m.md"), ("archived", "z.md"), ("workshop/archived", "z.md")):
            (prose / sub).mkdir(parents=True, exist_ok=True)
            (prose / sub / name).write_text("Run the verify gate before you commit. " * (9 if "archived" in sub else 4)
                                            + "The pre-commit gate is slow.\n", encoding="utf-8")
        for name in ("b1.md", "b2.md", "b3.md"):     # a generator's line in three files, and a handle
            (prose / "memory/facts" / name).write_text("Transcript truncated: older asks may be missing\n" * 2
                                                       + "see max0wellseltzer-wow/githubmaster and session abc123def now\n",
                                                       encoding="utf-8")
        before = sorted(p.name for p in prose.rglob("*"))
        found = propose(prose, 5, book)
        expect("propose skips template lines, handles and ids",
               [r["phrase"] for r in found if re.search(r"asks|truncated|wow|githubmaster|\d", r["phrase"])], [])
        expect("propose finds the phrase", found[0]["phrase"] == "gate before you commit", True)
        expect("propose counts only live prose", {r["count"] for r in found}, {8})
        expect("propose gives the save line", found[0]["cmd"].startswith("ghm spell '") and " ~ " in found[0]["cmd"], True)
        expect("propose skips stopword-only phrases", any(r["phrase"] in ("the pre", "before you") for r in found), False)
        expect("propose writes nothing", sorted(p.name for p in prose.rglob("*")), before)
        with contextlib.redirect_stdout(io.StringIO()):
            expect("cli propose", main(["propose", "--folder", str(prose), "--book", str(book)]), 0)
        expect("fuzz holds its invariants", fuzz(60), [])
        expect("? word searches every part", [r["word"] for r in solve(read(book), "? TIMED waves")], ["wavewant"])
        expect("? word with no match", solve(read(book), "? zebra"), [])
        # the command line, quietly
        with contextlib.redirect_stdout(io.StringIO()) as said:
            expect("cli list", main(["list", "--book", str(book)]), 0)
            expect("cli find", main(["?-clock = flowtime", "--book", str(book)]), 0)
            expect("cli read", main(["flowtime-hunger", "--book", str(book)]), 0)
            expect("cli family", main(["tidehunger^", "--book", str(book)]), 0)
            expect("cli unquoted words join", main(["river-clock", "=", "?", "--book", str(book)]), 0)
            expect("cli old words still work", main(["solve", "river-clock = ?", "--book", str(book)]), 0)
        expect("cli family prints the tree", "    wavewant" in said.getvalue(), True)
    print("\n".join(fails) or "spellGHM selftest OK")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
