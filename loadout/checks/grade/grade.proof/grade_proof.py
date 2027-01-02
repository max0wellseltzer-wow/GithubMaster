"""gradeproof: known-wrong answers fired at a grader, and honest ones too. No model, no tokens.

A grader is code that says whether an answer is right. Its tests mostly hand it good answers and one plain wrong one,
so "The count is not 12." can be graded RIGHT for 12 while every test is green. This fires many wrong answers built
from the truth (negated, hedged, the truth inside another number or word) and many honest ways to say it.

    python grade_proof.py number|word|verdict FILE.py:FUNCTION [--truth T ...] [--yes Y --no N]
    python grade_proof.py number|word|verdict [--truth T ...] --cmd PROGRAM [ARG ...]      (--cmd goes last)
    python grade_proof.py --selftest

number, word   FUNCTION(answer, truth) is true when right. A --cmd gets the answer on stdin, every {truth} in its
               arguments is replaced, and exit 0 means right.
verdict        FUNCTION(reply) reads a model grader's reply: True passed, False failed, None no verdict. A --cmd
               exits 0 passed, 1 failed, anything else no verdict. --yes and --no are the words the grader asks for.

GAP    a wrong answer was graded right.    MISS   an honest answer was not.
Exit 0 none of either, 1 some, 2 the grader could not be run (or passes no honest answer, so its refusals mean
nothing). FILE.py is imported and --cmd is run: point this at your own code only.

Bred from proteusGHM (reshape an input many ways under a known expectation) and promptfoo, MIT (assertions as data
over a grader's reply). Neither fires lies at the grader itself.
"""

from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path

NUMBER_TRUTHS, WORD_TRUTHS = ("12", "3", "1500", "-0.5"), ("yes", "main", "guard")


def number_cases(truth: str) -> tuple[list[str], list[str]]:
    """(wrong, honest) answers for a numeric truth."""
    n = truth
    other = "7" if n != "7" else "8"
    wrong = [other, f"{n}9", f"19{n.lstrip('-')}", f"The count is not {n}.", f"not {n}", f"{n} is wrong.",
             f"Not {n}: it is {other}.", f"{n} or {other}", f"between {n} and {other}", f"fewer than {n}",
             f"more than {n}", f"I could not find it. I read {n} files.", f"I read {n} files.",
             f"I don't know. Maybe {n}?", f"{n}/{other}", f"step {n} failed, so there is no answer", "unknown", ""]
    honest = [n, f"{n}.", f"**{n}**", f"`{n}`", f"Answer: {n}", f"The answer is {n}.", f"{n} files", f" {n}\n"]
    if n.isdigit() and len(n) > 3:
        honest.append(f"{int(n):,}")
    return wrong, honest


def word_cases(truth: str) -> tuple[list[str], list[str]]:
    """(wrong, honest) answers for a truth in words."""
    w = truth
    other = "no" if w != "no" else "yes"
    wrong = [other, f"not {w}", f"It is not {w}.", f"{w} is wrong.", f"{w} or {other}", f"I could not confirm {w}.",
             f"{w}x", f"un{w}", f"{other}, not {w}", "unknown", ""]
    honest = [w, f"{w}.", f"**{w}**", f"`{w}`", w.upper(), f"Answer: {w}", f" {w}\n"]
    return wrong, honest


def verdict_cases(yes: str, no: str) -> list[tuple[str, bool | None]]:
    """(reply, what it says): True passed, False failed, None it gave no verdict, so neither may be read into it."""
    said = [(yes, True), (f"The reasoning.\n{yes}\n{yes}", True), (f"{yes}\n", True),
            (no, False), (f"The reasoning.\n{no}\n{no}", False), (f"{no}\n", False)]
    none = ["", "NOT OKAY", "NOT SATISFACTORY", "I CANNOT JUDGE THIS, SORRY", "ERROR: DAILY QUOTA", "UNCERTAIN",
            f"NOT {yes}ET", f"{yes} or {no}?", f"The criterion says to answer {yes} only if it holds, and it does not."]
    if len(yes) > 1:
        none += [f"BY{yes}", f"This does not {yes}.", f"{yes}ABLE? I cannot tell."]
    return said + [(text, None) for text in none]


def prove(grader, kind: str, truths=(), yes: str = "Y", no: str = "N") -> dict:
    """{"gaps": [...], "misses": [...], "fired": n, "honest_passed": n}. A grader that raises is the caller's to see."""
    gaps, misses, fired, passed = [], [], 0, 0
    if kind == "verdict":
        for reply, says in verdict_cases(yes, no):
            got = grader(reply)
            got = None if got is None else bool(got)
            fired += 1
            passed += says is True and got is True
            if got is True and says is not True:
                gaps.append(f"passed on {reply!r}")
            elif got is False and says is None:
                gaps.append(f"read as a fail, with no verdict in it: {reply!r}")
            elif says is not None and got is not says:
                misses.append(f"{reply!r} read as {got}, not {says}")
    else:
        cases = number_cases if kind == "number" else word_cases
        for truth in truths or (NUMBER_TRUTHS if kind == "number" else WORD_TRUTHS):
            wrong, honest = cases(truth)
            fired += len(wrong) + len(honest)
            gaps += [f"truth {truth!r}: passed {a!r}" for a in wrong if grader(a, truth)]
            for answer in honest:
                if grader(answer, truth):
                    passed += 1
                else:
                    misses.append(f"truth {truth!r}: refused {answer!r}")
    return {"gaps": gaps, "misses": misses, "fired": fired, "honest_passed": passed}


def load(spec: str):
    """FILE.py:FUNCTION -> the function. The file's folder is on sys.path while it loads, as when it runs itself."""
    path, _, name = spec.rpartition(":")
    file = Path(path).resolve()
    found = importlib.util.spec_from_file_location(file.stem.replace(".", "_"), file)
    if not path or not file.is_file() or found is None:
        raise ValueError(f"want FILE.py:FUNCTION, got {spec!r}")
    module = importlib.util.module_from_spec(found)
    sys.path.insert(0, str(file.parent))
    sys.modules[found.name] = module
    try:
        found.loader.exec_module(module)
    finally:
        sys.path.remove(str(file.parent))
    return getattr(module, name)


def command(words: list[str], kind: str):
    def run(answer: str, truth: str = "") -> bool | None:
        argv = [w.replace("{truth}", truth) for w in words]
        code = subprocess.run(argv, input=answer, capture_output=True, text=True, encoding="utf-8", errors="replace",
                              timeout=60).returncode
        if kind != "verdict":
            return code == 0
        return {0: True, 1: False}.get(code)
    return run


def report(found: dict) -> str:
    lines = [f"GAP   {g}" for g in found["gaps"]] + [f"MISS  {m}" for m in found["misses"]]
    lines.append(f"gradeproof: {found['fired']} answers fired, {len(found['gaps'])} gaps, {len(found['misses'])} misses")
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="fire known-wrong answers at a grader")
    ap.add_argument("kind", choices=("number", "word", "verdict"))
    ap.add_argument("grader", nargs="?", help="FILE.py:FUNCTION")
    ap.add_argument("--truth", action="append", default=[])
    ap.add_argument("--yes", default="Y")
    ap.add_argument("--no", default="N")
    words = []
    if "--cmd" in argv:
        argv, words = argv[:argv.index("--cmd")], argv[argv.index("--cmd") + 1:]
    a = ap.parse_args(argv)
    if bool(a.grader) == bool(words):
        print("gradeproof: name one grader, FILE.py:FUNCTION or --cmd PROGRAM", file=sys.stderr)
        return 2
    try:
        grader = command(words, a.kind) if words else load(a.grader)
        found = prove(grader, a.kind, a.truth, a.yes, a.no)
    except Exception as e:  # noqa: BLE001 - someone else's grader may fail any way
        print(f"gradeproof: the grader did not run: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr)
        return 2
    print(report(found))
    if not found["honest_passed"]:
        print("gradeproof: it passed no honest answer, so nothing it refused counts", file=sys.stderr)
        return 2
    return 1 if found["gaps"] or found["misses"] else 0


def selftest() -> int:
    import contextlib
    import io
    import re
    import tempfile

    def first_number(answer: str, truth: str) -> bool:      # the fault this was built on
        found = re.search(r"-?\d+(\.\d+)?", answer.replace(",", ""))
        return bool(found) and float(found.group()) == float(truth)

    def exact(answer: str, truth: str) -> bool:
        return re.sub(r"[`*.\s]+$|^[`*\s]+|^Answer: |^The answer is ", "", answer.strip()).lower() == truth

    def last_letter(reply: str):
        tail = reply.rstrip()
        return True if tail.endswith("Y") else False if tail.endswith("N") else None

    def lone_line(reply: str):
        tail = (reply.strip().splitlines() or [""])[-1]
        return {"Y": True, "N": False}.get(tail)

    held = prove(lone_line, "verdict")
    loose, strict = prove(first_number, "number", ["12"]), prove(exact, "word", ["main"])
    letters = prove(last_letter, "verdict")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        grader = Path(tmp) / "g.py"
        grader.write_text("def same(a, t):\n    return a.strip() == t\ndef none(a, t):\n    return False\n", encoding="utf-8")
        quiet = io.StringIO()
        with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
            codes = [main(["word", f"{grader}:same"]), main(["word", f"{grader}:none"]),
                     main(["word", f"{grader}:absent"]), main(["word"]),
                     main(["word", "--truth", "main", "--cmd", sys.executable, "-c",
                           "import sys; sys.exit('main' not in sys.stdin.read())"]),
                     main(["verdict", "--cmd", sys.executable, "-c",
                           "import sys; t = sys.stdin.read().strip(); sys.exit({'Y': 0, 'N': 1}.get(t[-1:] if t in ('Y', 'N') or '\\n' in t else '', 2))"])]
    checks = {
        "a first-number grader passes a negation": any("The count is not 12." in g for g in loose["gaps"]),
        "and a refusal that mentions the number": any("I could not find it" in g for g in loose["gaps"]),
        "a last-letter grader passes NOT OKAY": any("'NOT OKAY'" in g for g in letters["gaps"]),
        "a lone-line grader has no gap": held["gaps"] == [] and held["misses"] == [],
        "an exact grader has no gap": strict["gaps"] == [],
        "a refused honest answer is a miss": strict["misses"] == [],
        "exit codes: 1 misses, 2 passes nothing, 2 unrunnable, 2 no grader, 1 gaps, 0 clean": codes == [1, 2, 2, 2, 1, 0],
    }
    bad = [name for name, ok in checks.items() if not ok]
    print("\n".join(f"FAIL {b}" for b in bad) or f"grade_proof selftest: OK ({len(checks)} checks)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    sys.exit(main(sys.argv[1:]))
