"""errand: twelve everyday bots. Each fetches its own text, sends the best mite of its job, and checks the answer with code.

    python .claude/hooks/errand.py leaks                     credentials in the lines you are about to commit (exit 1: found)
    python .claude/hooks/errand.py danger  <script or ->     commands that destroy, overwrite, open up or run strangers' code (exit 1: found)
    python .claude/hooks/errand.py typos   <file or ->       misspelled words, with their lines
    python .claude/hooks/errand.py first   <log or ->        the line where the trouble started
    python .claude/hooks/errand.py todo    <mail or ->       what a message asks you to do or answer
    python .claude/hooks/errand.py hide    <file or ->       the text with names, phones, mails and addresses taken out
    python .claude/hooks/errand.py json    <file or ->       damaged JSON, repaired
    python .claude/hooks/errand.py short   <file or ->       a message at half its length
    python .claude/hooks/errand.py proven  <claims> <log>    which claims (one a line) the log shows
    python .claude/hooks/errand.py date    "<words>"         "a week on Friday" as a date, counted from today
    python .claude/hooks/errand.py cron    "<words>"         a schedule as a cron line
    python .claude/hooks/errand.py regex   "<words>"         a description as a Python regular expression
    python errand.py --selftest
    flags: --cost (dollars, on stderr)   --trial (send a bot that has not passed its exam)

The text goes to Haiku through your own `claude`. A line number out of range, a word that is not in the text or a pattern that does
not compile is dropped. A bot can still miss: `leaks`, `danger` and `hide` are a second look, never the only guard.
Texts longer than the exam's go in packs; long logs are cut to their warnings and errors. How well that works is not measured.
Exit 2: wrong use. Exit 3: no bot has passed, or no answer.
nearest: mite.py, which sends one bot a text already in its form; delta: these fetch the text, cut it up and check the answer.
"""
from __future__ import annotations

import datetime
import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
import mite  # noqa: E402
import mite_jobs as jobs  # noqa: E402

JOB = {"leaks": "secret", "danger": "risk", "typos": "typo", "first": "cause", "todo": "asks", "hide": "redact", "json": "jsonfix",
       "short": "shrink", "proven": "proof", "date": "when", "cron": "cron", "regex": "regex"}
PACK = {"leaks": 12, "danger": 12, "typos": 8, "todo": 12, "hide": 8}          # lines in one call, about what the exam had
TROUBLE = re.compile(r"warn|error|fail|fatal|exception|traceback|refused|denied|timed? ?out|expired|missing|cannot|panic|killed|full\b", re.I)
SPENT: list[float] = []


class NoAnswer(Exception):
    pass


def ask(bot: dict, text: str) -> list:
    got, cost = mite.answer(bot, text)
    SPENT.append(cost)
    if got is None:
        raise NoAnswer
    return got


def numbered(lines: list[str]) -> str:
    return "\n".join(f"{n}| {line}" for n, line in enumerate(lines, 1))


def picked(bot: dict, rows: list[tuple[str, str]], size: int, head: str = "", tail: str = "") -> list[tuple[str, str]]:
    """The (label, line) rows the bot names, `size` a call, several calls at once."""
    packs = [rows[i:i + size] for i in range(0, len(rows), size)]
    with ThreadPoolExecutor(8) as pool:
        said = list(pool.map(lambda pack: ask(bot, head + numbered([line for _, line in pack]) + tail), packs))
    return [pack[n - 1] for pack, got in zip(packs, said) for n in got if type(n) is int and 0 < n <= len(pack)]


def added() -> list[tuple[str, str]]:
    """The lines a commit would add: (file:line, text)."""
    out = subprocess.run(["git", "diff", "--cached", "--unified=0", "--no-color", "--no-ext-diff", "--dst-prefix=b/"], capture_output=True, text=True,
                         encoding="utf-8", errors="replace")
    if out.returncode:
        raise SystemExit("errand: git diff failed here: " + out.stderr.strip()[:200])
    rows, name, n = [], "", 0
    for line in out.stdout.splitlines():
        if line.startswith("+++ "):
            name = line[4:].removeprefix("b/").strip()
        elif at := re.match(r"@@ -\S+ \+(\d+)", line):
            n = int(at[1])
        elif line.startswith("+"):
            if line[1:].strip():
                rows.append((f"{name}:{n}", line[1:].strip()[:400]))
            n += 1
    return rows


def filled_lines(text: str) -> list[tuple[str, str]]:
    return [(str(n), line.strip()[:400]) for n, line in enumerate(text.splitlines(), 1) if line.strip()]


def run(what: str, bot: dict, said: list[str]) -> int:
    if what == "leaks":
        found = picked(bot, added(), PACK[what])
        for where, line in found:
            print(f"{where}  {line[:6]}... ({len(line)} characters, not shown)")
        print(f"{len(found)} line(s) to look at before you commit" if found else "nothing found in the staged lines")
        return bool(found)
    if what in ("date", "cron", "regex"):
        words, today = " ".join(said), datetime.date.today()
        got = ask(bot, {"date": f"Today is {today:%A} {today}.\nWhen: {words}", "cron": words, "regex": f"Accept: {words}"}[what])
        one = got[0] if got and isinstance(got[0], str) else ""
        try:
            sound = {"date": lambda: f"{datetime.date.fromisoformat(one):%A} {one}", "cron": lambda: one if jobs.cron_set(one) else "",
                     "regex": lambda: re.compile(one).pattern}[what]()
        except (ValueError, re.error):
            sound = ""
        if not sound:
            raise NoAnswer
        print(sound)
        return 0
    text = read(said[0])
    if what == "danger":
        rows = [r for r in filled_lines(text) if not r[1].startswith("#")]
        found = picked(bot, rows, PACK[what])
        print("\n".join(f"{n}: {line}" for n, line in found) or "nothing dangerous found")
        return bool(found)
    if what == "first":
        rows = filled_lines(text)
        if len(rows) > 60:
            rows = [r for r in rows if TROUBLE.search(r[1])][:60]
        found = picked(bot, rows, len(rows))[:1] if rows else []
        print("\n".join(f"{n}: {line}" for n, line in found) or "no trouble found")
    elif what == "todo":
        parts = [(str(n), s) for n, s in enumerate((s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text)), 1) if s]
        print("\n".join(f"- {s}" for _, s in picked(bot, parts, PACK[what])) or "nothing is asked of you")
    elif what == "proven":
        claims = filled_lines(text)
        yes = {n for n, _ in picked(bot, claims, len(claims), "Claims:\n", "\n\nLog:\n" + read(said[1]))} if claims else set()
        print("\n".join(f"{'PROVEN    ' if n in yes else 'NOT SHOWN '} {line}" for n, line in claims))
    elif what in ("typos", "hide"):
        rows = text.splitlines()
        packs = [p for i in range(0, len(rows), PACK[what]) if (p := "\n".join(rows[i:i + PACK[what]])).strip()]
        with ThreadPoolExecutor(8) as pool:
            got = [x for part in pool.map(lambda p: ask(bot, p), packs) for x in part]
        if what == "hide":
            for piece in sorted({x for x in got if isinstance(x, str) and len(x.strip()) > 1}, key=len, reverse=True):
                text = re.sub(r"(?<!\w)" + re.escape(piece) + r"(?!\w)", "[hidden]", text)
            print(text)
        else:
            pairs = dict.fromkeys(tuple(x) for x in got if isinstance(x, list) and len(x) == 2 and all(isinstance(w, str) and w for w in x) and x[0] != x[1])
            hits = [f"{n}: {a} -> {b}" for a, b in pairs for n, line in enumerate(rows, 1) if re.search(r"(?<!\w)" + re.escape(a) + r"(?!\w)", line)]
            print("\n".join(hits) or "no misspelled word found")
    else:
        got = ask(bot, text)
        if len(got) != 1 or not isinstance(got[0], dict if what == "json" else str):
            raise NoAnswer
        print(json.dumps(got[0], indent=2, ensure_ascii=False) if what == "json" else got[0])
        lost = [n for n in dict.fromkeys(re.findall(r"\d+(?:[.,:]\d+)*", text)) if n not in got[0]] if what == "short" else []
        if lost:
            print("errand: these numbers are gone from the short text: " + ", ".join(lost), file=sys.stderr)
    return 0


def read(where: str) -> str:
    return sys.stdin.read() if where == "-" else Path(where).read_text(encoding="utf-8", errors="replace")


def cue() -> str:
    able = [w for w, job in JOB.items() if mite.choose(job)[0]]
    return "Small Haiku bots do these: `python .claude/hooks/errand.py <" + "|".join(able) + ">` (bare: how to call each)." if able else ""


def main(argv: list[str]) -> int:
    said = [a for a in argv if a not in ("--cost", "--trial")]
    if said == ["cue"]:
        print(cue(), end="\n" * bool(cue()))
        return 0
    what, need = said[0] if said else "", {"leaks": 0, "proven": 2}
    if what not in JOB or len(said) - 1 < need.get(what, 1):
        print(__doc__.split("\n\n")[1])
        return 2 if said else 0
    name, bot = mite.choose(JOB[what], trial="--trial" in argv)
    if not bot:
        print(f"errand: no bot has passed the exam for {what} yet (--trial sends one anyway)", file=sys.stderr)
        return 3
    try:
        return int(run(what, bot, said[1:]))
    except NoAnswer:
        print(f"errand: {name} gave no usable answer (is `claude` here and signed in?)", file=sys.stderr)
        return 3
    finally:
        if "--cost" in argv:
            print(f"{name} ${sum(SPENT):.5f}", file=sys.stderr)


def selftest() -> int:
    import contextlib
    import io
    import tempfile
    bad, told, true = [], {}, mite.answer
    bad += [f"{w}: no such job {j}" for w, j in JOB.items() if j not in jobs.TASKS]
    try:
        mite.answer = lambda bot, text: (told["give"](text), 0.001)
        with tempfile.TemporaryDirectory() as t:
            def say(what, text, give, *more):
                told["give"], out, at = give, io.StringIO(), Path(t) / "in.txt"
                at.write_text(text, encoding="utf-8")
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                    try:
                        code = run(what, {}, [str(at) if what not in ("date", "cron", "regex") else text, *more])
                    except NoAnswer:
                        code = 3
                return code, out.getvalue().strip()
            many = "\n".join(["ls"] * 14 + ["", "rm -rf /"])
            for what, text, give, want in (
                    ("danger", many, lambda s: [n for n, x in enumerate(s.splitlines(), 1) if "rm" in x] + [99], (1, "16: rm -rf /")),
                    ("typos", "all good\nthe recieve side", lambda s: [["recieve", "receive"], ["absent", "x"]], (0, "2: recieve -> receive")),
                    ("hide", "Lena Osei met Lena in Lenaville", lambda s: ["Lena", "Lena Osei"], (0, "[hidden] met [hidden] in Lenaville")),
                    ("todo", "Hi. Please ship it! Thanks.", lambda s: [2], (0, "- Please ship it!")),
                    ("first", "a\n" * 70 + "disk full\n", lambda s: [1], (0, "71: disk full")),
                    ("json", "{", lambda s: [{"a": 1}], (0, '{\n  "a": 1\n}')), ("json", "{", lambda s: ["x"], (3, "")),
                    ("cron", "daily", lambda s: ["0 9 * * *"], (0, "0 9 * * *")), ("cron", "daily", lambda s: ["at nine"], (3, "")),
                    ("date", "then", lambda s: ["2027-02-30"], (3, "")), ("regex", "x", lambda s: ["("], (3, "")), ("regex", "x", lambda s: ["a+"], (0, "a+"))):
                got = say(what, text, give)
                bad += [f"{what}: {got} is not {want}"] * (got != want)
            log = Path(t) / "log.txt"
            log.write_text("3 passed", encoding="utf-8")
            got = say("proven", "3 passed\nit is fast", lambda s: [1] if s.startswith("Claims:\n1| 3 passed") and s.endswith("Log:\n3 passed") else [], str(log))
            bad += [f"proven: {got}"] * (got != (0, "PROVEN     3 passed\nNOT SHOWN  it is fast"))
            git = lambda *a: subprocess.run(["git", "-c", "core.autocrlf=false", *a], cwd=t, capture_output=True)  # noqa: E731
            git("init", "-q"), (Path(t) / "k.env").write_text("a=1\nkey=abcdefghijk\n", encoding="utf-8"), git("add", "k.env")
            import os
            home = os.getcwd()
            os.chdir(t)
            try:
                code, out = say("leaks", "", lambda s: [2])
            finally:
                os.chdir(home)
            bad += [f"leaks: {code} {out}"] * (code != 1 or "k.env:2" not in out or "abcdefghijk" in out)
    finally:
        mite.answer = true
    print("\n".join(bad) or "ERRAND OK")
    return bool(bad)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        stream.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
