"""hive: small-model workers ("bees") that read a lot so the session reads a little. Haiku points, code speaks.

    python .claude/hooks/hive.py brief  "<the task>"      one card to start from: files, the lines in the first, functions
                                                          that do it already, notes that bear on it; bots sent together
    python .claude/hooks/hive.py seek   "<what you need, in your own words>"     files, from the whole repo's index
    python .claude/hooks/hive.py twin   "<what the function you are about to write does>"    functions that do it already
    python .claude/hooks/hive.py kin    "<an idea, a problem, a plan>"           saved notes that bear on it
    python .claude/hooks/hive.py sift   "<question>" <file or ->                 the lines of a long text that answer
    python .claude/hooks/hive.py ripple <changed file> ["<what changes>"]        files that probably change with it
    python .claude/hooks/hive.py sort   "<label,label,...>" <file or ->          each line of a list, labelled
    python .claude/hooks/hive.py table  "<column,column,...>" <file or ->        the table hidden in a messy text
    python .claude/hooks/hive.py rot    <file.py> [...]                          docstrings their own code contradicts
    python .claude/hooks/hive.py board                                           each bot, its exam, its licence
    python .claude/hooks/hive.py spent                                           what the bots have cost in this checkout
    python .claude/hooks/hive.py cue                                             what a session is told at start (install.py --cue)
    python hive.py --selftest
    flags: --repo R   --top N   --size S|M|L   --bot NAME   --cost (what it cost, on stderr)   --trial (no licence needed)

Two rules hold every bee:
1. It returns only line numbers or quotes. Code looks each one up and prints the repo's own text; a number out of
   range or a quote that is not there is dropped. A bee can miss or pick badly; it cannot invent a path or a line.
2. It works only on a licence: hive_exam.py asked it questions with known answers, and on the held-out half it beat
   the best method that needs no model. A licence is tied to the bot's prompts and genes (stamp()): change either and
   it is void until the exam is sat again. hive-bots.json holds every bot with its exam, the failures too.

A bot is a preset for the small model and nothing else: a job and its genes (GENES says what each does), bred by
hive_breed.py for the lowest spend a question, a miss priced at what the big model then pays to look for itself. It has
no memory, no project files, no tools and no second turn. Asked for a job, hive picks the licensed bot with the lowest
such spend; --size or --bot picks another. No claude, no network or a failed call: it says so, exit 1.
Costs are counted as if nothing was cached (a first question); one repeated within five minutes costs less.
nearest: fractal.find and fractal.rank (words in common, no model); delta: here the question need share no word with
the answer. Nothing runs by itself: a session or a person calls it.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
import random
import re
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

MODEL = "haiku"
PRICE = {"haiku": (0.10e-6, 0.50e-6), "sonnet": (2e-6, 10e-6)}      # dollars a token read, written (budget.bill's prices.json)
CACHED = 1.25                                                       # a token read and put in the cache
SIFT = 200_000         # characters of one text in one call
GENES = {              # what every bot is made of; a bot file names only what differs
    "expand": 0,       # a first tiny call helps the sieve. 1: it guesses the words the code would use; "doc": it writes the
                       # docstring the answer would have, and the sieve looks for that
    "sieve": 0,        # N: only the N entries BM25 likes best are read at all (free, by code); 0: every entry
    "near": 0,         # 1: ripple only: files that name the changed one, are named by it or changed with it go in first
    "shard": 45_000,   # characters of catalogue one scout reads. At 200,000 seek said "nothing fits" with the answer in
                       # front of it: 15 of 24 dev questions against 19 at 45,000 (2026-12-25)
    "view": "full",    # an entry as the bot sees it: full, short (70 characters of what it is) or name
    "votes": 1,        # N: each scout reads N times, in a new order each time; what more of them name comes first
    "judge": 1,        # 1: one more call orders what the scouts named, or throws it out; 0: the scouts' word is final;
                       # "sonnet": that one call, on a list of a few lines, goes to the bigger model
    "model": "haiku",  # who scouts, sorts, reads
    "voice": "plain",  # how it is spoken to: VOICES
    "effort": "",      # low, medium, high: Claude Code's --effort; "": what the model does by itself
    "order": "repo",   # the catalogue as the repo has it, or best: what the sieve likes first, or last: that at the end
    "pull": 0,         # N: a scout names up to N, not the job's own number
    "free": 0,         # N: the N entries BM25 likes best join the judge's list, whatever the scouts said
    "peek": 0,         # N: the judge also sees the first N characters of each candidate's real text
    "hop": 0,          # 1: up to 6 relatives of the first two picks join, and the judge sits once more
    "ladder": 0,       # 1: when the sieve's few entries give nothing, a second round reads the whole catalogue
}
GATE = threading.BoundedSemaphore(12)      # calls at once from one process: each is a `claude` of about 150 MB
PACK = 20              # items sort is given in one call
BOTS, LEDGER = "hive-bots.json", "hive-spend.jsonl"
SKIP = re.compile(r"(^|/)(archived|node_modules|graphify-out|fixtures|evals|fleet-out|skeleton|scratch)/|^workshop/research/")
CODE = {".py", ".js", ".mjs", ".ts", ".tsx", ".jsx", ".sh", ".go", ".rs", ".java", ".rb", ".c", ".cpp", ".cs"}
NOTES = re.compile(r"(^|/)(memory|handoffs|notes|decisions|docs|perm handoffs)/.*\.md$")

SCOUT = ("You are given one part of a numbered catalogue, one entry per line. {task} Match on meaning, not on shared "
         "words. Go through every entry. Someone else checks your picks, so name each entry that could well be it; a "
         "missed one is lost. Reply with only a JSON list of entry numbers, best first, at most {top}, or [] if this part "
         "holds nothing on the subject.")
VOICES = {
    "plain": "",
    "caveman": " Think few words. No explain. List only.",
    "detective": " First ask yourself what the author would have called this and which odd name it could hide under; names here "
                 "are often metaphors.",
    "scorer": " Give each plausible entry a silent score from 0 to 10 for how well it does the whole job, and rank by it.",
}
IMAGINE = ("The user says what they are after in a code repo. Write the first two sentences of the docstring that the file, "
           'function or note doing this would have, in a programmer\'s own terms. Reply with only a JSON list of one string.')
EXPAND = ("A repo is about to be searched by words. The user says what they are after. Reply with only a JSON list of 25 "
          "single words that the code, file names or notes doing this would most likely contain: technical synonyms, "
          "abbreviations, tool and function-name parts. Not words the user already used.")
POINT = ("You are given a short numbered list of candidates, one per line. {task} Match on meaning, not on shared words. "
         "Reply with only a JSON list of the numbers that fit, best first, at most {top}. Put close ones after the best "
         "one. Reply [] only if every candidate is about another subject.")
BEES = {
    "seek": dict(index="files", top=5, task="The user describes something. Find the files that do or hold it."),
    "twin": dict(index="functions", top=5, task="The user describes a function they are about to write. Find the "
                 "existing functions that already do that job, whatever they are called."),
    "kin": dict(index="notes", top=5, task="Each entry is a saved note. The user gives an idea, problem or plan. Find "
                "the notes they should read first: the same problem met before, a decision that settles it, a "
                "measurement that contradicts it."),
    "ripple": dict(index="files", top=8, task="The user names a file being changed, and how. Find the OTHER files "
                   "that must probably be edited in the same commit: callers, tests, registries, installers, copies."),
    "sift": dict(index="", top=6, system="You are given a question, then a text with numbered lines. Reply with only a "
                 "JSON list of [first, last] line ranges that together answer the question, best first, at most {top} "
                 "ranges, each as short as it can be (under 25 lines). The question is in other words than the text, and the "
                 "answer is often one line of code or one remark: give your best candidates even when unsure. Reply [] only if "
                 "the text is about another subject altogether."),
    "sort": dict(index="", top=0, system="You sort items into labels. The user gives the labels, then numbered items. Judge what "
                 "each item is, not which words it holds. Reply with only a JSON list of [item number, \"label\"] pairs, one for "
                 "every item, each label spelled as given."),
    "table": dict(index="", top=0, system="You pull a table out of messy text. The user gives the column names, then the text. "
                  "Reply with only a JSON list of rows, each a JSON list with one string a column, in the order the text has "
                  "them. Copy each cell from the text character for character; use \"\" where the text has none. When the text "
                  "corrects itself, the correction counts and the withdrawn value does not. Leave out what is no row."),
    "rot": dict(index="", top=10, system="You are given numbered Python functions. Find each whose docstring states "
                "something its own code clearly does not do: a wrong value, condition, order, return or effect. Missing "
                "detail is not a contradiction. Reply with only a JSON list, [] if none, of objects "
                '{{"n": function number, "doc": "exact words copied from the docstring", "code": "exact code copied from '
                'one line that contradicts them"}}, at most {top}.'),
}


HEADS = {"seek": "Files", "twin": "Functions that may do it already", "kin": "Notes to read first"}
USES = {
    "seek": '`hive.py seek "<need>"`: which file does this',
    "twin": '`hive.py twin "<what it does>"`: before writing a function, is there one',
    "kin": '`hive.py kin "<idea>"`: which saved notes bear on it',
    "ripple": '`hive.py ripple <file> "<change>"`: what else must change with it',
    "sift": '`hive.py sift "<question>" <file or ->`: the lines of a long file, log or output that answer; pipe big output in',
    "sort": '`hive.py sort "<labels>" <file or ->`: label each line of a list',
    "table": '`hive.py table "<columns>" <file or ->`: the table in a messy text',
    "rot": '`hive.py rot <file.py>`: docstrings the code contradicts',
}


def system(job: str, top: int = 0, scout: bool = False) -> str:
    """A job's prompt. It never asks for fewer than the job's own number (code cuts the list): told "at most 1", sift
    gave up on 6 of 8 questions that it answered when allowed 6 (2026-12-25)."""
    bee = BEES[job]
    return bee.get("system", SCOUT if scout else POINT).format(task=bee.get("task", ""), top=max(top, bee["top"]))


def stamp(job: str, genes: dict) -> str:
    """What a licence is for: the model, the prompts and the genes. Any change voids the licence."""
    made = [MODEL, SIFT, EXPAND, IMAGINE, VOICES, system(job, 0, True), system(job), BEES[job], {**GENES, **genes}]
    return hashlib.sha256(json.dumps(made, sort_keys=True).encode()).hexdigest()[:12]


def bots() -> dict:
    """{name: {job, size, genes, for, exam}} from the bot file beside this one; {} when there is none."""
    try:
        got = json.loads((HERE / BOTS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in got.items() if isinstance(v, dict) and v.get("job") in BEES} if isinstance(got, dict) else {}


def standing(bot: dict) -> str:
    """LICENSED, FAILED (sat the exam, did not beat the free method), STALE (changed since) or NO EXAM."""
    exam = bot.get("exam")
    if not exam:
        return "NO EXAM"
    if exam.get("stamp") != stamp(bot["job"], bot.get("genes", {})):
        return "STALE"
    return "LICENSED" if exam.get("passed") else "FAILED"


def choose(job: str, size: str = "", name: str = "", trial: bool = False) -> tuple[str, dict]:
    """The bot to send: the one named, else the one with the lowest spend a question among those that may work."""
    able = {k: b for k, b in bots().items() if b["job"] == job and (not size or b.get("size") == size)
            and (not name or k == name) and (trial or standing(b) == "LICENSED")}
    if not able:
        return ("", {"job": job, "genes": {}}) if trial and not name else ("", {})
    best = min(able, key=lambda k: (able[k].get("exam", {}).get("spend", 9), k))
    return best, able[best]


# ---- what a bee reads -------------------------------------------------------------------------------------------

def tracked(repo: Path) -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=repo, capture_output=True, text=True, encoding="utf-8",
                         errors="replace").stdout
    return [f for f in out.split("\0") if f and not SKIP.search(f)]


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def flat(text: str, cap: int) -> str:
    return " ".join(text.split())[:cap]


def about(path: str, text: str) -> str:
    """A file in one line: the start of its docstring, its first comment or its first heading."""
    if path.endswith(".py"):
        try:
            return flat(ast.get_docstring(ast.parse(text)) or "", 170)
        except (SyntaxError, ValueError):
            return ""
    for line in text.splitlines()[:25]:
        said = re.match(r"\s*(?:#(?!!)+|//+|/\*+|\*)\s*(\w.*)", line)
        if said:
            return flat(said[1], 170)
    return ""


def functions_of(path: str, text: str) -> list[tuple]:
    """(name, node) of each function and method in a Python file; [] when it does not parse."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return []
    return [(n.name, n) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]


def catalogue(repo: Path, kind: str) -> list[tuple[str, str]]:
    """[(where, what it is)] for one kind of index: files, functions or notes."""
    rows = []
    for f in tracked(repo):
        ext = Path(f).suffix
        if kind == "notes":
            if NOTES.search(f) and Path(f).name != "README.md":
                body = re.sub(r"\A---\n.*?\n---\n", "", read(repo / f), flags=re.S)
                title, _, rest = body.strip().partition("\n")
                rows.append((f, flat(title.lstrip("# "), 160) + " :: " + flat(rest, 200)))
        elif ext in CODE and kind == "files":
            rows.append((f, about(f, read(repo / f))))
        elif ext == ".py" and kind == "functions" and not Path(f).name.startswith("test_"):
            for name, node in functions_of(f, read(repo / f)):
                said = ast.get_docstring(node)
                if said:
                    rows.append((f"{f}:{node.lineno} {name}({', '.join(a.arg for a in node.args.args)})", flat(said, 140)))
    return rows


def words(text: str) -> list[str]:
    parts = re.findall(r"[A-Za-z][a-z]+|[A-Z]+|\d+", text)
    return [re.sub(r"(ing|ed|es|s)$", "", p.lower()) for p in parts if len(p) > 2]


def bm25(docs: list[str], query: str, top: int, cache: dict = {}) -> list[int]:
    """The places of the `top` documents that share the most telling words with the query. Free: no model."""
    if id(docs) not in cache:
        bags = [Counter(words(d)) for d in docs]
        cache[id(docs)] = docs, bags, Counter(w for b in bags for w in b), sum(sum(b.values()) for b in bags) / max(1, len(bags)) or 1
    _, bags, seen, mean = cache[id(docs)]
    want, score = set(words(query)), []
    for n, bag in enumerate(bags):
        size = sum(bag.values())
        s = sum(math.log(1 + (len(bags) - seen[w] + .5) / (seen[w] + .5)) * bag[w] * 2.2 / (bag[w] + 1.2 * (.25 + .75 * size / mean))
                for w in want if w in bag)
        if s:
            score.append((-s, n))
    return [n for _, n in sorted(score)[:top]]


def row_texts(rows: list, cache: dict = {}) -> list[str]:
    """Each row as one text for bm25, made once for one catalogue."""
    if id(rows) not in cache:
        cache[id(rows)] = rows, [f"{a} {b}" for a, b in rows]
    return cache[id(rows)][1]


def together(repo: Path, path: str, before: str = "HEAD") -> list[str]:
    """The files that changed in the same commits as `path`, up to `before`, most often first."""
    log = subprocess.run(["git", "log", "--no-merges", "-n", "60", "--format=@%h", "--name-only", "--full-diff", before,
                          "--", path], cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    count = Counter()
    for block in re.split(r"^@", log, flags=re.M):
        files = [f for f in block.split("\n")[1:] if f]
        if len(files) <= 30:
            count.update(f for f in files if f != path)
    return [f for f, _ in count.most_common(40)]


def relatives(repo: Path, rows: list, path: str, before: str = "HEAD") -> list[int]:
    """The rows tied to a file by git history, by naming it or by being named in it. Free: no model."""
    place = {where: n for n, (where, _) in enumerate(rows)}
    stem = Path(path).stem
    said = subprocess.run(["git", "grep", "-lFw", "-e", stem], cwd=repo, capture_output=True, text=True, encoding="utf-8",
                          errors="replace").stdout.split("\n") if len(stem) > 3 else []
    mine = set(re.findall(r"[A-Za-z_][\w-]{3,}", read(repo / path)))
    twins = [w for w in place if Path(w).name == Path(path).name and Path(path).name != "install.py"]
    beside = [w for w in place if Path(w).parent == Path(path).parent]
    named = [w for w in place if Path(w).stem in mine and Path(w).stem not in ("install", "__init__")]
    order = twins + together(repo, path, before) + beside + [f for f in said if f] + named
    return [place[f] for f in dict.fromkeys(order) if f in place and f != path]


def shown(n: int, row: tuple, view: str) -> str:
    return f"{n + 1}| {row[0]}" + ("" if view == "name" else f" | {row[1][:70 if view == 'short' else None]}")


def shards(rows: list, ids: list | None = None, size: int = GENES["shard"], view: str = "full") -> list[str]:
    """The numbered catalogue (or only `ids` of it), cut into parts of `size` characters. A row keeps its number."""
    parts, used = [[]], 0
    for n in range(len(rows)) if ids is None else ids:
        line = shown(n, rows[n], view)
        if used + len(line) > size and parts[-1]:
            parts.append([])
            used = 0
        parts[-1].append(line)
        used += len(line) + 1
    return ["\n".join(p) for p in parts if p]


# ---- one call ---------------------------------------------------------------------------------------------------

def call(sys_text: str, text: str, book: str = "", model: str = MODEL, effort: str = "") -> tuple[str | None, float]:
    """(answer, dollars as if nothing was cached) of one tool-less call; `book`, the big stable part, goes in the system prompt to be cached."""
    more = ("--output-format", "json") + (("--effort", effort) if effort else ())
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as box:
        if book:
            shelf = Path(box) / "book.txt"
            shelf.write_text(book, encoding="utf-8")
            more += ("--append-system-prompt-file", str(shelf))
        with GATE:
            out = kit.ask(text, sys_text, model=model, more=more)
    try:
        got = json.loads(out or "")
        use = got.get("usage") or {}
        fresh, kept = use.get("input_tokens", 0), use.get("cache_creation_input_tokens", 0) + use.get("cache_read_input_tokens", 0)
        return (None if got.get("is_error") else str(got["result"])), ((fresh + kept * CACHED) * PRICE[model][0]
                + use.get("output_tokens", 0) * PRICE[model][1])
    except (ValueError, KeyError, TypeError, AttributeError):
        return out, 0.0


def listed(answer: str | None) -> list | None:
    """The last whole JSON list in an answer; None when there is none (a failed call is not an empty finding)."""
    text, at, got = answer or "", 0, None
    while (at := text.find("[", at)) >= 0:
        try:
            value, at = json.JSONDecoder().raw_decode(text, at)
            got = value
        except ValueError:
            at += 1
    return got


def heard(sys_text: str, text: str, book: str = "", model: str = MODEL, effort: str = "") -> tuple[list | None, float]:
    """The list one call answers with, asked a second time when the first gave none."""
    answer, cost = call(sys_text, text, book, model, effort)
    got = listed(answer)
    if got is None and "GHM_ASK_STUB" not in kit.os.environ:
        answer, again = call(sys_text, text, book, model, effort)
        got, cost = listed(answer), cost + again
    return got, cost


def query(text: str, genes: dict) -> tuple[str, float]:
    """The question, with the words the code might use added when the bot expands."""
    if not genes["expand"]:
        return text, 0.0
    got, cost = heard(IMAGINE if genes["expand"] == "doc" else EXPAND, text)
    return text + " " + " ".join(w for w in got or [] if isinstance(w, str)), cost


def peek(repo: Path, where: str, size: int) -> str:
    """The start of a row's real text: the file, or the function from its own line on."""
    path, _, rest = where.partition(":")
    lines = read(repo / path).splitlines()
    at = int(re.match(r"\d*", rest)[0] or 1) - 1
    return "\n".join(lines[at:at + 60])[:size]


def judged(job: str, rows: list, text: str, named: list[int], top: int, g: dict, repo: Path) -> tuple[list[int], float]:
    """What one judge makes of the shortlist; the list as it was when the call fails."""
    seen = [shown(n, rows[n], "full") + ("\n" + peek(repo, rows[n][0], g["peek"]) + "\n" if g["peek"] else "") for n in named]
    got, cost = heard(system(job, top) + VOICES[g["voice"]], text + "\n\nCandidates:\n" + "\n".join(seen),
                      model="sonnet" if g["judge"] == "sonnet" else MODEL, effort=g["effort"])
    if got is None:
        return named, cost
    return [n - 1 for n in dict.fromkeys(x for x in got if type(x) is int) if n - 1 in named], cost


def point(job: str, rows: list, text: str, top: int = 0, genes: dict | None = None, near: list = (),
          repo: Path = Path(".")) -> tuple[list[int] | None, float]:
    """The rows (their places in `rows`) the bee points at, best first. Code sieves, scouts read what is left in parallel
    and name what could fit, one judge sees only what they named. Which of these happen is the bot's genes."""
    g, top = {**GENES, **(genes or {})}, top or BEES[job]["top"]
    ids, asked, spent = list(range(len(rows))), text, 0.0
    if g["sieve"] or g["free"] or g["order"] != "repo":
        asked, spent = query(text, g)
    if g["sieve"]:
        ids = list(dict.fromkeys(list(near if g["near"] else ()) + bm25(row_texts(rows), asked, g["sieve"])))[:g["sieve"]]
    if g["order"] != "repo":
        liked = {n: at for at, n in enumerate(bm25(row_texts(rows), asked, len(rows)))}
        ids.sort(key=lambda n: liked.get(n, len(rows)), reverse=g["order"] == "last")
    parts = shards(rows, ids, g["shard"], g["view"])
    for turn in range(1, g["votes"]):
        again = ids[:]
        random.Random(turn).shuffle(again)
        parts += shards(rows, again, g["shard"], g["view"])
    prompt = system(job, max(top, g["pull"]), bool(g["judge"])) + VOICES[g["voice"]]
    with ThreadPoolExecutor(8) as pool:
        said = list(pool.map(lambda part: heard(prompt, text, part, g["model"], g["effort"]), parts))
    spent += sum(c for _, c in said)
    votes = Counter()
    for got, _ in said:
        for n in dict.fromkeys(x for x in got or [] if type(x) is int and 0 < x <= len(rows)):
            votes[n - 1] += 1
    named = [n for n, _ in votes.most_common()]          # ties stay in the order they were named
    failed = any(got is None for got, _ in said)
    if g["free"]:
        named = list(dict.fromkeys(named + bm25(row_texts(rows), asked, g["free"])))
    if named and g["judge"]:
        named, cost = judged(job, rows, text, named, top, g, repo)
        spent += cost
        if g["hop"] and named:
            kin = [n for first in named[:2] for n in relatives(repo, rows, rows[first][0].partition(":")[0])[:3]]
            named, cost = judged(job, rows, text, list(dict.fromkeys(named + kin)), top, g, repo)
            spent += cost
    if not named and g["ladder"] and g["sieve"]:
        got, cost = point(job, rows, text, top, {**g, "sieve": 0, "ladder": 0}, near, repo)
        return got, spent + cost
    return (None if failed and not named else named[:top]), spent      # a part that failed may have held the answer


def sift(question: str, text: str, top: int = 0, genes: dict | None = None) -> tuple[list[tuple[int, int]] | None, float]:
    """Line ranges (1-based, both ends in) of `text` that answer the question. With a sieve only the N blocks of 20 lines
    that share words with the question are read; the rest of the text costs nothing."""
    g, lines, spent = {**GENES, "shard": SIFT, **(genes or {})}, text.splitlines(), 0.0
    keep = list(range(len(lines)))
    if g["sieve"]:
        asked, spent = query(question, g)
        blocks = ["\n".join(lines[a:a + 20]) for a in range(0, len(lines), 20)]
        keep = [n for b in sorted(bm25(blocks, asked, g["sieve"])) for n in range(b * 20, min(len(lines), b * 20 + 20))]
    prompt = system("sift", top) + VOICES[g["voice"]]
    parts, used = [[]], 0
    for n in keep:
        if used > g["shard"]:
            parts.append([])
            used = 0
        parts[-1].append(n)
        used += len(lines[n]) + 6
    found, whole = [], True
    for part in filter(None, parts):
        got, cost = heard(prompt, f"Question: {question}\n\nText:\n" + "\n".join(f"{n + 1}| {lines[n]}" for n in part),
                          model=g["model"], effort=g["effort"])
        spent, whole, seen = spent + cost, whole and got is not None, set(part)
        for pair in got or []:
            if isinstance(pair, list) and len(pair) == 2 and all(type(x) is int for x in pair) and pair[0] <= pair[1] and {pair[0] - 1, pair[1] - 1} <= seen:
                found.append((pair[0], min(pair[1], pair[0] + 39)))
    return (found[:top or BEES["sift"]["top"]] if whole or found else None), spent


def rot(items: list[tuple[str, str]], genes: dict | None = None) -> tuple[list[dict] | None, float]:
    """items: (where, function source). Each finding's two quotes are really in that function, or it is dropped."""
    text = "\n\n".join(f"### {n}\n{src}" for n, (_, src) in enumerate(items, 1))
    g = {**GENES, **(genes or {})}
    got, cost = heard(system("rot") + VOICES[g["voice"]], text, model=g["model"], effort=g["effort"])
    if got is None:
        return None, cost
    kept = []
    for row in got:
        if not (isinstance(row, dict) and type(row.get("n")) is int and 0 < row["n"] <= len(items)):
            continue
        src = flat(items[row["n"] - 1][1], 10 ** 9)
        doc, code = flat(str(row.get("doc", "")), 400), flat(str(row.get("code", "")), 400)
        if len(doc) > 3 and len(code) > 3 and doc in src and code in src and doc != code:
            kept.append({"n": row["n"], "where": items[row["n"] - 1][0], "doc": doc, "code": code})
    return kept, cost


def sort(labels: list[str], items: list[str], genes: dict | None = None) -> tuple[list[str] | None, float]:
    """One of `labels` for each item, "" where the bot gave none or one that is not on the list."""
    g, spent, out = {**GENES, **(genes or {})}, 0.0, [""] * len(items)
    packs = [range(a, min(len(items), a + PACK)) for a in range(0, len(items), PACK)]

    def ask(pack):
        return heard(system("sort") + VOICES[g["voice"]], "Labels: " + ", ".join(labels) + "\n\n" + "\n".join(f"{n + 1}| {flat(items[n], 600)}" for n in pack),
                     model=g["model"], effort=g["effort"])
    with ThreadPoolExecutor(8) as pool:
        said = list(pool.map(ask, packs))
    for got, cost in said:
        spent += cost
        for pair in got or []:
            if isinstance(pair, list) and len(pair) == 2 and type(pair[0]) is int and 0 < pair[0] <= len(items) and pair[1] in labels:
                out[pair[0] - 1] = pair[1]
    return (None if said and all(got is None for got, _ in said) else out), spent


def table(columns: list[str], text: str, genes: dict | None = None) -> tuple[list[list[str]] | None, float]:
    """The rows of a messy text. A cell that is not in the text word for word comes back as "?"."""
    g = {**GENES, **(genes or {})}
    got, cost = heard(system("table") + VOICES[g["voice"]], "Columns: " + ", ".join(columns) + "\n\nText:\n" + text,
                      model=g["model"], effort=g["effort"])
    if got is None:
        return None, cost
    there = flat(text, 10 ** 9)
    return [[c if flat(c, 10 ** 9) in there else "?" for c in map(str, row)] for row in got
            if isinstance(row, list) and len(row) == len(columns)], cost


def documented(repo: Path, path: str) -> list[tuple[str, str]]:
    text = read(repo / path)
    return [(f"{path}:{node.lineno} {name}", ast.get_source_segment(text, node) or "")
            for name, node in functions_of(path, text) if ast.get_docstring(node)]


# ---- the command line -------------------------------------------------------------------------------------------

def board() -> str:
    out = ["job     size  bot                  standing  held-out  free method     $ a question"]
    for name, bot in sorted(bots().items(), key=lambda kv: (list(BEES).index(kv[1]["job"]), kv[1].get("exam", {}).get("spend", 9))):
        e = bot.get("exam") or {}
        nums = f"{e.get('right')}/{e.get('of')}".ljust(10) + f"{e.get('free_right')}/{e.get('of')} {e.get('free')}".ljust(16) + f"{e.get('cost', 0):.5f}"
        out.append(f"{bot['job']:<7} {bot.get('size', ''):<5} {name:<20} {standing(bot):<9} {nums if e else ''}".rstrip())
    return "\n".join(out)


def book(repo: Path, job: str, name: str, dollars: float) -> None:
    """One line a call in the checkout's git folder, never committed. A ledger that cannot be written stops nothing."""
    try:
        with (kit.home(repo) / LEDGER).open("a", encoding="utf-8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "job": job, "bot": name, "usd": round(dollars, 6)}) + "\n")
    except OSError:
        pass


def spent_here(repo: Path) -> str:
    sums = {}
    for line in read(kit.home(repo) / LEDGER).splitlines():
        try:
            row = json.loads(line)
            n, usd = sums.get(row["job"], (0, 0.0))
            sums[row["job"]] = n + 1, usd + float(row["usd"])
        except (ValueError, KeyError, TypeError):
            continue
    if not sums:
        return "no bot has been sent from this checkout"
    out = [f"{job:<7} {n:>5} calls  ${usd:.4f}" for job, (n, usd) in sorted(sums.items(), key=lambda kv: -kv[1][1])]
    return "\n".join(out + [f"all     {sum(n for n, _ in sums.values()):>5} calls  ${sum(u for _, u in sums.values()):.4f} (priced as if nothing was cached)"])


def cue() -> str:
    """The start text: only bots that hold a licence are named, so a session is never sent to one that failed."""
    able = [job for job in BEES if choose(job)[0]]
    if not able:
        return ""
    lines = ["Haiku bots read for you, for a cent or less a question; they print the repo's own lines and may miss, never invent. "
             "Before you search or open files: `python .claude/hooks/hive.py brief \"<the task>\"`."]
    return "\n".join(lines + [f"  {USES[job]}" for job in able if job in USES])


def locate(job: str, repo: Path, said: list[str], top: int, genes: dict) -> tuple[list[tuple[str, str]] | None, float]:
    """The rows an index bot points at, for the command line's words."""
    rows, text, near = catalogue(repo, BEES[job]["index"]), " ".join(said), []
    if job == "ripple":
        rows = [r for r in rows if r[0] != said[0]]
        near = relatives(repo, rows, said[0])
        text = f"Changed file: {said[0]} ({about(said[0], read(repo / said[0]))})\nThe change: {' '.join(said[1:]) or 'not said'}"
    found, spent = point(job, rows, text, top, genes, near, repo)
    return (None if found is None else [rows[n] for n in found]), spent


def brief(repo: Path, task: str, trial: bool = False) -> tuple[str, float]:
    """The card: each licensed index bot asked together, then sift over the first file for the lines that matter."""
    crew = {job: choose(job, trial=trial) for job in ("seek", "twin", "kin", "sift")}
    asked = [job for job in ("seek", "twin", "kin") if crew[job][1]]
    with ThreadPoolExecutor(3) as pool:
        got = dict(zip(asked, pool.map(lambda job: locate(job, repo, [task], 3, crew[job][1].get("genes", {})), asked)))
    out = []
    for job, (rows, usd) in got.items():
        book(repo, job, crew[job][0], usd)
        out.append(HEADS[job] + (":" if rows else ": the call failed" if rows is None else ": none found"))
        out += [f"  {where}  {flat(what, 110)}" for where, what in rows or []]
    total = sum(usd for _, usd in got.values())
    first = (got.get("seek", ([], 0))[0] or [("", "")])[0][0]
    if first and crew["sift"][1]:
        text = read(repo / first)
        spots, usd = sift(task, text, 3, crew["sift"][1].get("genes", {}))
        book(repo, "sift", crew["sift"][0], usd)
        total += usd
        lines = text.splitlines()
        out += [f"Where in {first}:"] * bool(spots) + [f"  {a}-{b}  {flat(lines[a - 1], 110)}" for a, b in spots or []]
    return "\n".join(out), total


def main(argv: list[str]) -> int:
    opts, said, args = {"repo": ".", "top": "0", "size": "", "bot": ""}, [], list(argv)
    flags = {a for a in args if a in ("--cost", "--trial")}
    args = [a for a in args if a not in flags]
    while args:
        a = args.pop(0)
        if a in ("--repo", "--top", "--size", "--bot") and args:
            opts[a[2:]] = args.pop(0)
        else:
            said.append(a)
    if said[:1] == ["board"]:
        print(board())
        return 0
    if said[:1] == ["spent"]:
        print(spent_here(Path(opts["repo"]).resolve()))
        return 0
    if said[:1] == ["cue"]:
        print(cue(), end="\n" * bool(cue()))
        return 0
    if said[:1] == ["brief"] and len(said) > 1:
        card, usd = brief(Path(opts["repo"]).resolve(), " ".join(said[1:]), "--trial" in flags)
        if "--cost" in flags:
            print(f"[hive brief ${usd:.5f}]", file=sys.stderr)
        print(card or "REFUSED: no bot that a brief needs holds a licence (`hive.py board`)")
        return 0 if card else 1
    if len(said) < 2 or said[0] not in BEES or not opts["top"].isdigit():
        print(__doc__.split("\n\n")[1])
        return 2
    job, repo, top = said[0], Path(opts["repo"]).resolve(), int(opts["top"])
    name, bot = choose(job, opts["size"], opts["bot"], "--trial" in flags)
    if not bot:
        print(f"REFUSED: no {job} bot{' of that size or name' * bool(opts['size'] or opts['bot'])} holds a licence: none has shown it "
              "beats the free method. `hive.py board` lists them; --trial runs one anyway.")
        return 1
    genes = bot.get("genes", {})
    if job == "sift":
        if len(said) < 3:
            print("REFUSED: sift needs a question and a file (or - for stdin)")
            return 2
        text = sys.stdin.read() if said[2] == "-" else read(repo / said[2])
        found, spent = sift(said[1], text, top, genes)
        lines = text.splitlines()
        out = [f"{a}-{b}:\n" + "\n".join(lines[a - 1:b]) for a, b in found or []]
    elif job in ("sort", "table"):
        if len(said) < 3:
            print(f"REFUSED: {job} needs a comma list and a file (or - for stdin)")
            return 2
        text, names = sys.stdin.read() if said[2] == "-" else read(repo / said[2]), [x.strip() for x in said[1].split(",")]
        if job == "sort":
            items = [x for x in text.splitlines() if x.strip()]
            found, spent = sort(names, items, genes)
            out = [f"{label or '?'}\t{item}" for label, item in zip(found or [], items)]
        else:
            found, spent = table(names, text, genes)
            out = ["\t".join(names)] * bool(found) + ["\t".join(row) for row in found or []]
    elif job == "rot":
        items = [item for f in said[1:] for item in documented(repo, f)]
        with ThreadPoolExecutor(8) as pool:
            got = list(pool.map(lambda at: rot(items[at:at + 8], genes), range(0, len(items), 8)))
        spent, lost = sum(usd for _, usd in got), sum(part is None for part, _ in got)
        found = None if got and lost == len(got) else [r for part, _ in got for r in part or []]
        if lost and found is not None:
            print(f"rot: {lost} of {len(got)} calls failed; up to {8 * lost} functions were not read", file=sys.stderr)
        out = [f"{r['where']}\n  says: {r['doc']}\n  does: {r['code']}" for r in found or []]
    else:
        found, spent = locate(job, repo, said[1:], top, genes)
        out = [f"{where}  {what}" for where, what in found or []]
    book(repo, job, name, spent)
    if "--cost" in flags:
        print(f"[hive {job} {name or 'plain'} ${spent:.5f}]", file=sys.stderr)
    if found is None:
        print(f"{job}: no answer (the call failed): not the same as nothing found")
        return 1
    print("\n".join(out) if out else f"{job}: nothing fits")
    return 0


def selftest() -> int:
    import os
    bad, old = [], os.environ.get("GHM_ASK_STUB")
    rows = [("a.py", "adds"), ("b.py", "cuts"), ("c.py", "folds")]

    def stub(value) -> None:
        os.environ["GHM_ASK_STUB"] = value if isinstance(value, str) else json.dumps(value)
    try:
        stub([2, 99, 0, "x", 2, True, 1])
        bad += ["an invented, repeated or non-number row was not dropped"] * (point("seek", rows, "q")[0] != [1, 0])
        bad += ["the sieve let an unread row through"] * (point("seek", rows, "cuts", 0, {"sieve": 1, "judge": 0})[0] != [1, 0])
        bad += ["a sieve that matches nothing still asked"] * (point("seek", rows, "zebra", 0, {"sieve": 1}) != ([], 0.0))
        bad += ["the free picks did not join the list"] * (point("seek", rows, "adds", 0, {"free": 1, "judge": 0})[0] != [1, 0])
        bad += ["the ladder did not read on when the sieve gave nothing"] * (point("seek", rows, "zebra", 0, {"sieve": 1, "ladder": 1})[0] != [1, 0])
        stub("I could not say")
        bad += ["an answer with no list was read as nothing found"] * (point("seek", rows, "q")[0] is not None)
        stub("```json\n[]\n```")
        bad += ["an empty list was not read as nothing found"] * (point("seek", rows, "q")[0] != [])
        stub([[2, 3], [3, 2], [9, 12], [1]])
        bad += ["a range outside the text was kept"] * (sift("q", "a\nb\nc")[0] != [(2, 3)])
        stub([[1, "bug"], [2, "poem"], [9, "bug"], "x"])
        bad += ["an invented label or item was kept"] * (sort(["bug", "wish"], ["a", "b"])[0] != ["bug", ""])
        stub([["Ann", "12"], ["Bob", "99"], ["short"]])
        bad += ["a cell that is not in the text was not marked"] * (table(["who", "n"], "Ann took 12, Bob none")[0] != [["Ann", "12"], ["Bob", "?"]])
        src = 'def f():\n    """Returns 3."""\n    return 4'
        stub([{"n": 1, "doc": "Returns 3.", "code": "return 4"}, {"n": 1, "doc": "Returns 5.", "code": "return 4"}, {"n": 7}])
        bad += ["a finding whose quote is not in the function was kept"] * ([r["doc"] for r in rot([("f", src)])[0]] != ["Returns 3."])
    finally:
        os.environ.pop("GHM_ASK_STUB", None)
        if old is not None:
            os.environ["GHM_ASK_STUB"] = old
    cut = shards([("f", "x" * 22_500)] * 5)
    bad += ["a part is over the size limit, or a row was lost"] * (max(map(len, cut)) > 45_060 or sum(c.count("\n") + 1 for c in cut) != 5)
    bad += ["two bees share a stamp"] * (len({stamp(j, {}) for j in BEES}) != len(BEES))
    bad += ["a changed gene keeps the licence"] * (stamp("seek", {"sieve": 9}) == stamp("seek", {}))
    bad += ["BM25 does not put the matching text first"] * (bm25(["red fox runs", "blue whale swims", "red car"], "a whale", 2) != [1])
    bad += ["a job has no line for the start text"] * (set(USES) != set(BEES))
    exam = {"passed": True, "stamp": stamp("seek", {})}
    bad += ["a licence outlived a change of genes"] * (standing({"job": "seek", "genes": {"votes": 3}, "exam": exam}) != "STALE")
    bad += ["a licence is not read"] * (standing({"job": "seek", "exam": exam}) != "LICENSED")
    bad += ["a file's line is not its docstring"] * (about("a.py", '"""Adds   two."""') != "Adds two.")
    for line in bad:
        print("FAIL", line)
    print("selftest " + ("failed" if bad else "ok"))
    return bool(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
