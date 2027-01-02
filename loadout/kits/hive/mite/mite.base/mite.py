"""mite: Haiku bots with one job each, a character, no tools and no memory. One small call, one JSON list back.

    python .claude/hooks/mite.py <job> [<file or ->]      the best bot of that job reads the text (stdin by default)
    python .claude/hooks/mite.py jobs                     the jobs, what each reads, and which bot does it
    python .claude/hooks/mite.py board [<job>]            every bot with its score, the failures too
    python mite.py --selftest
    flags: --bot NAME   --cost (dollars, on stderr)   --trial (a bot that has not passed its exam may answer)

A bot is a job, a character (`say`) and genes, in mites.json. mite_breed.py makes them (half designed by hand in founders.txt,
half bred from those) and examines them; a bot works only when it passed: PASSED is tied to its prompt (stamp()), so a
changed prompt is STALE. What the numbers mean is in the README beside this kit. Exit 1: no bot, no `claude` or no list in the
answer. An answer is a suggestion: `mend` prints a line, it writes no file.
nearest: hive.py, whose bots read a repo's index or a long text; delta: these get one short text and a character.
"""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "bee" / "bee.base") for p in HERE.parents if p.name == "hive"][:1]
import hive  # noqa: E402
import mite_jobs as jobs  # noqa: E402

GENES = {"effort": "", "think": "", "shots": 0, "votes": 1}      # low, medium, high; note, check; examples shown; calls that vote
THINK = {"": " Reply with the list and nothing else.", "note": " First write at most six short notes, then the list on the last line.",
         "check": " Decide, test your answer once against the text, then reply with the list on the last line."}
READS = {"mend": "a numbered file that holds its own check", "spot": "a numbered file", "prove": "one function", "twist": "Version A: and Version B: of a function", "name": "a function without its name, then Names: numbered",
         "subject": "a diff, then Subjects: numbered", "cron": "a schedule in words", "when": "Today is <weekday> <date>. / When: <words>", "sum": "spending notes", "secret": "numbered lines", "risk": "numbered shell commands",
         "order": "Tasks: a, b / one rule a line", "jsonfix": "damaged JSON", "flag": "an option list, then Wanted: <words>", "sql": "CREATE TABLE lines, then Question:", "weave": "Before:, Theirs:, Ours:", "typo": "prose", "redact": "text about people",
         "shrink": "a long message", "regex": "Accept: <words>", "cause": "a numbered log", "clash": "numbered rules", "asks": "a message, one numbered sentence a line", "proof": "Claims: numbered, then Log:"}


def prompt(bot: dict) -> str:
    g, job = {**GENES, **bot.get("genes", {})}, bot["job"]
    text = (bot["say"] + " " if bot.get("say") else "") + jobs.TASKS[job] + THINK[g["think"]]
    for q in (bot.get("shown") or jobs.sheet(job))[:g["shots"]] if g["shots"] else ():
        text += f"\n\nExample. Text:\n{q['text']}\nReply: {json.dumps(q['best'], ensure_ascii=False)}"
    return text


def stamp(bot: dict) -> str:
    return hashlib.sha256((prompt(bot) + json.dumps({**GENES, **bot.get("genes", {})}, sort_keys=True)).encode()).hexdigest()[:12]


def answer(bot: dict, text: str) -> tuple[list | None, float]:
    """(the list, dollars). With votes, the answer most calls gave, the first of equals."""
    g, said, spent = {**GENES, **bot.get("genes", {})}, [], 0.0
    for _ in range(g["votes"]):
        got, cost = hive.heard(prompt(bot), text, effort=g["effort"])
        said, spent = said + [got], spent + cost
    count = Counter(json.dumps(x, sort_keys=True) for x in said if x is not None)
    return (json.loads(count.most_common(1)[0][0]) if count else None), spent


def bots() -> dict:
    try:
        got = json.loads((HERE / "mites.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {k: v for k, v in got.items() if v.get("job") in jobs.TASKS}


def standing(bot: dict) -> str:
    exam = bot.get("exam") or {}
    if "final" not in exam:
        return "OUT" if exam else "NO EXAM"
    return "STALE" if exam.get("stamp") != stamp(bot) else "PASSED" if exam.get("passed") else "FAILED"


def choose(job: str, name: str = "", trial: bool = False) -> tuple[str, dict]:
    able = {k: b for k, b in bots().items() if b["job"] == job and (not name or name in (k, k.partition("-")[2])) and (trial or standing(b) == "PASSED")}
    if not able:
        return "", {}
    best = min(able, key=lambda k: (-able[k].get("exam", {}).get("final", [0])[0], able[k].get("exam", {}).get("cost", 9), k))
    return best, able[best]


def board(only: str = "") -> str:
    rows = []
    for k, b in sorted(bots().items(), key=lambda kv: (kv[1]["job"], -kv[1].get("exam", {}).get("final", [-1])[0], kv[1].get("exam", {}).get("cost", 9))):
        e = b.get("exam", {})
        if not only or b["job"] == only:
            rows.append(f"{standing(b):<8} {k:<24} {b.get('born', ''):<9} practice {'/'.join(map(str, e.get('practice', ['-']))):<5} final {'/'.join(map(str, e.get('final', ['-']))):<6} "
                        + (f"${e['cost']:.5f} a question" if "cost" in e else ""))
    return "\n".join(rows) or "no bots"


def main(argv: list[str]) -> int:
    name = argv[argv.index("--bot") + 1] if "--bot" in argv[:-1] else ""
    words = [a for a in argv if a not in ("--cost", "--trial", "--bot", name)]
    if words[:1] == ["board"]:
        print(board(*words[1:2]))
    elif words[:1] == ["jobs"]:
        for job in jobs.TASKS:
            print(f"{job:<8} {choose(job)[0] or '(no bot passed)':<22} reads {READS[job]}")
    elif words and words[0] in jobs.TASKS:
        who, bot = choose(words[0], name, "--trial" in argv)
        if not bot:
            print(f"mite: no bot has passed for {words[0]}; --trial sends one anyway", file=sys.stderr)
            return 1
        text = sys.stdin.read() if words[1:2] in ([], ["-"]) else Path(words[1]).read_text(encoding="utf-8")
        got, cost = answer(bot, text)
        if "--cost" in argv:
            print(f"{who} ${cost:.5f}", file=sys.stderr)
        if got is None:
            print(f"mite: {who} gave no list (is `claude` here and signed in?)", file=sys.stderr)
            return 1
        print(json.dumps(got, ensure_ascii=False))
    else:
        print(__doc__.split("\n\n")[1])
        return 0 if not words else 2
    return 0


def selftest() -> int:
    bad, all_ = [], bots()
    bad += [f"{j}: jobs does not say what it reads" for j in jobs.TASKS if j not in READS]
    bot = {"job": "sum", "say": "You are X.", "genes": {"shots": 2}, "shown": [{"text": "a", "best": [1]}] * 2}
    bad += ["the character, the task or the examples are missing"] * (not (prompt(bot).startswith("You are X. Add up") and prompt(bot).count("Example.") == 2))
    bad += ["a changed character keeps its stamp"] * (stamp(bot) == stamp({**bot, "say": "You are Y."}))
    bot["exam"] = {"stamp": stamp(bot), "passed": True, "final": [9, 9]}
    bad += ["a pass was not read"] * (standing(bot) != "PASSED") + ["a changed prompt still passes"] * (standing({**bot, "say": ""}) != "STALE")
    bad += [f"{k}: unknown gene" for k, b in all_.items() if set(b.get("genes", {})) - set(GENES)]
    hive.kit.os.environ["GHM_ASK_STUB"] = "notes [1]\n[2, 3]"
    bad += ["the last list was not taken"] * (answer({**bot, "genes": {"votes": 3}}, "x")[0] != [2, 3])
    print("\n".join(bad) or "MITE OK")
    return bool(bad)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr, sys.stdin):
        stream.reconfigure(encoding="utf-8")
    sys.exit(selftest() if sys.argv[1:] == ["--selftest"] else main(sys.argv[1:]))
