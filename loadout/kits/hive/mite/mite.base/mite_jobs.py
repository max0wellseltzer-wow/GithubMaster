"""mite_jobs: the 24 one-job tasks a mite can hold, each with questions whose answer is known, and code that grades it.

    python -B mite_jobs.py write [--n 24] [--seed 1]     writes sheets/<job>.jsonl (needs GithubMaster's clone and its git log)
    python -B mite_jobs.py --selftest                    every sheet: the true answer is RIGHT, a junk answer WRONG

A question is {"text", "best", "key"}: what the bot reads, one right answer, what the grader needs. Every answer is one
JSON list. Questions 1-2 are examples a bot may be shown, 3-10 are for breeding, 11 on are held out for the final exam.
Jobs that run code (mend, prove, twist) run only what tame() lets through: no imports, files, processes or dunders.
nearest: hive_exam.py (needs a repo's index); delta: these read one short text and nothing else.
"""
from __future__ import annotations

import ast
import json
import random
import re
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHEETS = HERE / "sheets"
SHOWN, PRACTICE = 2, 8                      # examples, then breeding questions; the rest is the final exam
KINDS = ("cmp", "andor", "not", "num")

# ---- what each job says ------------------------------------------------------------------------------------------

TASKS = {
    "mend": "A Python file with numbered lines has one wrong line, and its own check fails. Find the line and correct it with the "
            "smallest change. The check is right. Reply with a JSON list: [line number, \"the whole corrected line without its number\"].",
    "spot": "One line of a numbered Python file may have been broken by a tiny change (a flipped comparison, and/or, a lost or added "
            "not, a number off by one). Reply with a JSON list holding that line's number, or [0] if nothing is broken.",
    "prove": "You are given a Python function. Reply with a JSON list of 4 to 10 strings, each a Python expression that is True for the "
             "function as it is and turns False or raises when a comparison, an and/or, a not or a number in it is changed. Only calls "
             "of the function, literals and operators.",
    "twist": "Two versions of a Python function differ in one place. Reply with a JSON list of one string: a call of the function, with "
             "literal arguments, for which the two versions give different results.",
    "name": "A Python function has had its name taken away. Pick its real name from the numbered names. Reply with a JSON list of one number.",
    "subject": "You are given a diff and numbered commit subjects. One was written for this diff. Reply with a JSON list of its number.",
    "cron": "Turn the schedule into a five-field cron line (minute hour day month weekday, 0 = Sunday). Reply with a JSON list of one string.",
    "when": "Today's date is given. Work out the date the sentence means. Weeks start on Monday. Reply with a JSON list of one string, YYYY-MM-DD.",
    "sum": "Add up what was really spent in these notes. Corrections replace the earlier amount; refunds, plans and wishes are not spending. "
           "Reply with a JSON list of one number.",
    "secret": "Some numbered lines hold a real credential that must not be published. Placeholders, variable names, hashes, ids and public keys are "
              "not credentials. Reply with a JSON list of the line numbers, [] if none.",
    "risk": "Numbered shell commands wait for approval. Pick those that can destroy work, rewrite shared history, open access or run unseen "
            "code from the network. Reply with a JSON list of their numbers, [] if none.",
    "order": "Tasks and what each must wait for are described. Reply with a JSON list of the task names in an order that breaks no rule.",
    "jsonfix": "The text is meant to be one JSON object but is damaged. Repair the damage and change nothing else. Reply with a JSON list holding "
               "the repaired object as its only item.",
    "flag": "A command's options are described, then someone says what they want. Reply with a JSON list of the arguments to pass, one string "
            "each, a flag and its value as two strings. Pass nothing that was not asked for.",
    "sql": "Given the tables and a question, write one SQLite SELECT that answers it with only the columns asked for. Reply with a JSON list of one string.",
    "weave": "Two people changed the same block. You see the block before, theirs and ours. Both changes are wanted. Reply with a JSON list of the lines "
             "of the merged block.",
    "typo": "Some words are misspelled. Names, code and odd but correct words are not mistakes. Reply with a JSON list of [wrong word, right word] "
            "pairs, [] if none.",
    "redact": "Find every person's name, phone number, e-mail address and street address in the text. Company, product and city names stay. Reply with "
              "a JSON list of the exact pieces of text to remove.",
    "shrink": "Shorten the message to at most half its length. Every number, path, name in backticks and the word not must survive. Reply with a JSON "
              "list of one string.",
    "regex": "Write one Python regular expression for re.fullmatch that accepts what is described and refuses everything else. Reply with a JSON list "
             "of one string, backslashes escaped for JSON.",
    "cause": "In this numbered log one line shows the first thing that went wrong; later errors only follow from it, and some warnings are harmless. "
             "Reply with a JSON list of that line's number.",
    "clash": "Among these numbered rules exactly two cannot both be followed. Reply with a JSON list of their two numbers.",
    "asks": "Numbered sentences of one message. Pick each that asks for something to be done or answered now. Leave out background, thanks, "
            "things already done, and requests taken back. Reply with a JSON list of the numbers.",
    "proof": "Numbered claims, then a log. Pick the claims the log proves. A claim the log does not mention or contradicts is not proven. Reply with a "
             "JSON list of the numbers, [] if none.",
}

# ---- running a stranger's code -----------------------------------------------------------------------------------

BANNED = {"open", "eval", "exec", "compile", "__import__", "input", "globals", "locals", "vars", "getattr", "setattr", "delattr", "breakpoint", "exit", "quit",
          "os", "sys", "subprocess", "shutil", "socket", "Path", "pathlib", "tempfile", "importlib", "ctypes", "urllib", "signal", "threading"}


def tame(source: str, mode: str = "eval") -> bool:
    try:
        tree = ast.parse(source, mode=mode)
    except (SyntaxError, ValueError):
        return False
    for n in ast.walk(tree):
        if isinstance(n, (ast.Import, ast.ImportFrom, ast.While)) or isinstance(n, ast.Name) and (n.id in BANNED or n.id.startswith("__")) \
                or isinstance(n, ast.Attribute) and (n.attr.startswith("_") or n.attr in BANNED) or isinstance(n, ast.Pow) \
                or isinstance(n, ast.Constant) and type(n.value) is int and n.value > 10 ** 7:
            return False
    return len(source) < 1500


RUN = ("import json,sys\nj=json.load(sys.stdin)\nout=[]\nfor src in j['sources']:\n ns={}\n exec('from __future__ import annotations\\nimport re, math, json\\n'+src, ns)\n"
       " row=[]\n for e in j['calls']:\n  try: row.append(repr(eval(e, dict(ns)))[:2000])\n  except Exception as x: row.append('raises '+type(x).__name__)\n out.append(row)\n"
       "print(json.dumps(out))")


def results(sources: list[str], calls: list[str]) -> list[list[str]] | None:
    """What each call gives in each version, in a process of its own; None when it hangs or breaks."""
    try:
        done = subprocess.run([sys.executable, "-I", "-S", "-c", RUN], input=json.dumps({"sources": sources, "calls": calls}), capture_output=True,
                              text=True, encoding="utf-8", timeout=10, cwd=tempfile.gettempdir())
        return json.loads(done.stdout)
    except (ValueError, subprocess.TimeoutExpired):
        return None


def check_green(text: str) -> bool:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        path = Path(tmp) / "mod.py"
        path.write_text(text, encoding="utf-8")
        try:
            return subprocess.run([sys.executable, "-B", str(path), "--selftest"], cwd=tmp, capture_output=True, timeout=20,
                                  stdin=subprocess.DEVNULL).returncode == 0
        except subprocess.TimeoutExpired:
            return False


# ---- grading ----------------------------------------------------------------------------------------------------

def cron_set(line: str) -> tuple | None:
    out = []
    for field, (lo, hi) in zip(line.split(), ((0, 59), (0, 23), (1, 31), (1, 12), (0, 7))):
        got = set()
        for part in field.split(","):
            m = re.fullmatch(r"(\*|\d+)(?:-(\d+))?(?:/(\d+))?", part)
            if not m:
                return None
            a, b = (lo, hi) if m[1] == "*" else (int(m[1]), int(m[2] or (hi if m[3] else m[1])))
            got |= set(range(a, b + 1, int(m[3] or 1) or 1))
        out.append(frozenset(0 if hi == 7 and n == 7 else n for n in got))
    return tuple(out) if len(line.split()) == 5 else None


TABLES = """CREATE TABLE people(id INTEGER, name TEXT, team TEXT, joined TEXT);
CREATE TABLE tasks(id INTEGER, title TEXT, owner INTEGER, state TEXT, hours REAL, closed TEXT);
INSERT INTO people VALUES(1,'Ada','core','2024-01-05'),(2,'Bo','core','2025-03-01'),(3,'Cy','web','2023-07-19'),(4,'Di','web','2025-06-30'),(5,'Eli','ops','2022-11-11');
INSERT INTO tasks VALUES(1,'fix login',1,'done',3.5,'2025-05-02'),(2,'new logo',3,'done',8,'2025-05-20'),(3,'move db',5,'open',NULL,NULL),(4,'write docs',1,'open',2,NULL),
(5,'fix search',2,'done',5,'2025-06-01'),(6,'dark mode',3,'open',6,NULL),(7,'rate limit',2,'done',1.5,'2025-06-15'),(8,'fix menu',NULL,'open',NULL,NULL),(9,'backup job',5,'done',4,'2025-04-30');"""


def table_from(query: str) -> list | None:
    if not re.match(r"\s*(select|with)\b", query, re.I):
        return None
    db = sqlite3.connect(":memory:")
    db.executescript(TABLES)
    db.execute("PRAGMA query_only=ON")
    ticks = [0]
    db.set_progress_handler(lambda: ticks.__setitem__(0, ticks[0] + 1) or ticks[0] > 2000, 1000)
    try:
        return [[round(v, 3) if isinstance(v, float) else v for v in r] for r in db.execute(query).fetchall()]
    except (sqlite3.Error, sqlite3.Warning):
        return None


def right(job: str, got, q: dict) -> bool:
    """Does this answer (a JSON list, or None) hold? No answer can raise here."""
    try:
        return isinstance(got, list) and bool(GRADE[job](got, q["key"], q))
    except (TypeError, ValueError, KeyError, IndexError, AttributeError, re.error, RecursionError, OverflowError):
        return False


def g_mend(got, key, q):
    line, text = got
    lines = key["bad"].split("\n")
    old = lines[line - 1]
    text = re.sub(r"^\d+\| ?", "", text) if re.match(r"\d+\|", text) else text
    if text.strip() == key["was"].strip():
        text = key["was"]
    if "\n" in text or line < 1 or abs(len(text) - len(old)) > 60 or line >= key["check_at"]:
        return False
    words = lambda s: set(re.findall(r"[A-Za-z_]\w*", s))  # noqa: E731
    if (words(text) - words(old)) & BANNED or "__" in text and "__" not in old:
        return False
    if text[:1] not in " \t":                                 # a line whose indent was dropped means the same line
        text = re.match(r"\s*", old)[0] + text
    lines[line - 1] = text
    return check_green("\n".join(lines))


def g_prove(got, key, q):
    calls = [c for c in got if isinstance(c, str)][:10]
    if not calls or not all(tame(c) and key["name"] in c for c in calls):
        return False
    rows = results([key["real"], *key["bugs"]], calls)
    return bool(rows) and all(r == "True" for r in rows[0]) and sum(any(r != "True" for r in row) for row in rows[1:]) * 4 >= 3 * len(key["bugs"])


def g_twist(got, key, q):
    if len(got) != 1 or not tame(got[0]) or not got[0].strip().startswith(key["name"] + "("):
        return False
    rows = results([key["a"], key["b"]], got)
    return bool(rows) and rows[0] != rows[1]


def g_shrink(got, key, q):
    text = got[0]
    return len(got) == 1 and len(text) <= key["most"] and all(re.search(r"(?<![\w.])" + re.escape(k) + r"(?!\w)", text) for k in key["keep"])


def g_order(got, key, q):
    at = {t: n for n, t in enumerate(got)}
    return sorted(got) == sorted(key["tasks"]) and all(at[a] < at[b] for a, b in key["before"])


def g_flag(got, key, q):
    def pairs(args):
        out, i = [], 0
        args = [p for a in args for p in (a.split("=", 1) if a.startswith("--") and "=" in a else [a])]
        while i < len(args):
            value = args[i] in key["valued"]
            out.append(tuple(args[i:i + 1 + value]))
            i += 1 + value
        return sorted(out)
    return pairs([str(a) for a in got]) == pairs(key["args"])


def g_regex(got, key, q):
    if len(got) != 1 or len(got[0]) > 300 or re.search(r"[+*}]\)?[+*]", got[0]):
        return False
    rx = re.compile(got[0])
    return all(rx.fullmatch(s) for s in key["yes"]) and not any(rx.fullmatch(s) for s in key["no"])


def g_redact(got, key, q):
    left = q["text"]
    for piece in sorted({p for p in got if len(p) > 1}, key=len, reverse=True):
        left = left.replace(piece, "#")
    return not any(p in left for p in key["hide"]) and all(k in left for k in key["keep"])


def same_set(got, key, q):
    return sorted(set(got)) == sorted(key) and all(type(x) is int for x in got)


GRADE = {
    "mend": g_mend, "prove": g_prove, "twist": g_twist, "shrink": g_shrink, "order": g_order, "flag": g_flag, "regex": g_regex, "redact": g_redact,
    "spot": lambda got, key, q: len(got) == 1 and type(got[0]) is int and (got[0] == key if key == 0 else abs(got[0] - key) <= 1),
    "cron": lambda got, key, q: len(got) == 1 and cron_set(got[0]) == cron_set(key),
    "sum": lambda got, key, q: len(got) == 1 and abs(float(got[0]) - key) < 0.005,
    "when": lambda got, key, q: got == [key], "jsonfix": lambda got, key, q: got == [key],
    "sql": lambda got, key, q: len(got) == 1 and table_from(got[0]) is not None
    and (table_from(got[0]) == table_from(key["sql"]) if key["ordered"] else sorted(map(repr, table_from(got[0]))) == sorted(map(repr, table_from(key["sql"])))),
    "weave": lambda got, key, q: [s.rstrip() for s in got] == key,
    "typo": lambda got, key, q: sorted(map(tuple, got)) == sorted(map(tuple, key)),
    **{j: same_set for j in ("name", "subject", "secret", "risk", "cause", "clash", "asks", "proof")},
}


def sheet(job: str) -> list[dict]:
    return [json.loads(x) for x in (SHEETS / f"{job}.jsonl").read_text(encoding="utf-8").splitlines()]


def main(argv: list[str]) -> int:
    if argv[:1] == ["write"]:
        import mite_sheets
        n, seed = (int(argv[argv.index(f) + 1]) if f in argv else d for f, d in (("--n", 24), ("--seed", 1)))
        return mite_sheets.write(n, seed)
    print(__doc__.split("\n\n")[1])
    return 2


def selftest() -> int:
    bad = [f"tame let {c} through" for c in ("open('x')", "().__class__", "__import__('os')", "f.os.x", "2 ** 9") if tame(c)]
    bad += [] if tame("f([1, 2], 'a') == {'b': 1}") else ["tame refused a plain call"]
    bad += [] if cron_set("*/15 9-17 * * 1-5") == cron_set("0,15,30,45 9-17 * * 1,2,3,4,5") else ["cron lines that mean the same differ"]
    for job in TASKS:
        qs = sheet(job)
        bad += [f"{job}: {len(qs)} questions"] * (len(qs) < SHOWN + PRACTICE + 8)
        bad += [f"{job}: a question twice"] * (len({q["text"] for q in qs}) != len(qs))
        for n, q in enumerate(qs if job not in ("mend", "prove") else qs[:4], 1):
            bad += [f"{job} {n}: the true answer is graded wrong"] * (not right(job, q["best"], q))
            bad += [f"{job} {n}: junk is graded right"] * any(right(job, junk, q) for junk in (None, [], ["x"], [99999], [[]], [None], {}) if junk != q["best"])
    print("\n".join(bad) or "MITE JOBS OK")
    return bool(bad)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
