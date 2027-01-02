"""Stop hook: a reply that says a bug is "fixed" needs one command that failed before the change and passes after it.

    Stop, SubagentStop and PreToolUse (SubagentHandback) hook:  python -S -B .claude/hooks/claims_red.py
    python claims_red.py --selftest

claims.tests accepts any green run, so "edit, pytest passes, 'fixed the crash'" goes through although nothing ever
showed the crash. Here the transcript must hold a pair: the same command (or, for a test runner, a wider one) red and
later green, with the tree changed between the two (an edit, a shell write, or git stash / checkout and the like) and no
code edit after the green. The send-back names the missing half. The idea of one command that goes red on the bug is
from mattpocock/skills, diagnosing-bugs (MIT).

Says nothing when unsure: no code was edited (only notes, styles, pictures), the reply speaks of a typo, wording or
lint, it hedges ("should fix"), it says the fix is not verified or the bug was not reproduced, the fix is someone
else's ("already fixed upstream"), or the transcript cannot be read. Not seen: a failure pasted by the person with no
command behind it (that is sent back: run what shows it, or say it is unverified), a check made in a browser or by eye,
and a command whose result is not in the transcript (a background run).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "claims.tests")]          # installed: all beside; here: the sibling piece
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import claims_tests as tests  # noqa: E402
import hookkit as kit  # noqa: E402

CLAIM = re.compile(
    r"(?:^|\b(?:I|I've|I have|we've)\s+(?:now\s+|also\s+)?)fixed\b(?![- ](?:width|size|point|rate|length|list|set|number|seed|cost|value|interval|order))"
    r"|\b(?:bug|crash|error|failure|issue|regression|problem|test)\b[^.;\n]{0,40}?\b(?:is|are|has been|have been)\s+(?:now\s+)?(?:fixed|resolved)\b"
    r"|\bis now fixed\b|^(?:this|that|it|the (?:change|patch))\s+(?:now\s+)?fixes\b", re.I)
QUIET = re.compile(
    r"\b(?:not|never|should|might|may|could|would|will|once|until|whether|hopefully|if)\b[^.;]{0,30}\bfix"
    r"|n't\b[^.;]{0,30}\bfix|\b(?:already|previously|upstream|earlier)\b"
    r"|\b(?:typo|wording|spelling|comment|docs?|documentation|readme|changelog|formatting|whitespace|indentation|lint)\b", re.I)
UNPROVEN = re.compile(
    r"\b(?:untested|unverified)\b|\b(?:not|never|couldn'?t|could not|can'?t|cannot|haven'?t|have not|didn'?t|did not|unable to)\b"
    r"[^.;\n]{0,25}\b(?:reproduc\w*|verif\w*|tested|test it|run|ran|confirm\w*|fail)\b", re.I)
FAILED = re.compile(r"Traceback \(most recent call last\)|^Exit code [1-9]", re.M)
UNKNOWN = re.compile(r"command not found|Command running in background")
PROSE = re.compile(r"(?:\.(?:md|rst|txt|log|out|css|png|jpe?g|gif|svg|ico)|/dev/null)$", re.I)
# programs that only look or set up: their failing and passing shows nothing about the bug
LOOKS = frozenset("cat head tail less more grep rg ag find ls cd pwd echo printf wc sed awk sort uniq cut which type command "
                  "man sleep export source mkdir touch cp mv rm chmod git pip pip3 apt apt-get brew true false set test [ "
                  "select-string findstr get-content get-childitem where write-output write-host dir".split())
MOVES_TREE = frozenset(("stash", "checkout", "switch", "apply", "restore", "revert", "reset", "merge", "pull", "cherry-pick"))
LOUDNESS = re.compile(r"^(?:-[qvxs]+|--quiet|--verbose|--tb=\w+|--silent|--|--no-header|--color=\w+)$")


def keys(argvs: list) -> list:
    """One tuple per command that could show a bug: its words, without the flags that only change how much it prints."""
    return [tuple(w for w in argv if not LOUDNESS.match(w)) for argv in argvs
            if argv and argv[0].lower().removesuffix(".exe") not in LOOKS and "--version" not in argv and "--help" not in argv]


def covers(green: tuple, red: tuple) -> bool:
    """Did the green run include what the red one ran? The same words, or a test runner called with fewer of them."""
    return green == red or red[:len(green)] == green and bool(tests.RAN.search(" ".join(green)))


def result(block: dict) -> bool | None:
    """True passed, False failed, None says neither (not found, in the background, no test to run)."""
    text = kit.result_text(block) or ""
    if UNKNOWN.search(text):
        return None
    if block.get("is_error") or FAILED.search(text):
        return False
    return {"red": False, "none": None}.get(tests.outcome(block), True)


def scan(lines: list) -> list:
    """[(text, missing)] for each assistant text since the person last spoke that stands on edited code: missing is ""
    when a red-then-green pair backs a fix, else the half that is not there."""
    texts, runs, waiting, now, edit = [], [], {}, 0, 0     # runs: (at, key, passed); now counts tree changes; edit: the last of code
    for line in lines:
        try:
            rec = json.loads(line)
            msg = rec.get("message") or {}
            role, parts = msg.get("role") or rec.get("type"), msg.get("content")
        except (ValueError, AttributeError):
            continue
        if kit.person_row(rec):
            texts = []
        for part in parts if isinstance(parts, list) else []:
            if not isinstance(part, dict):
                continue
            kind, name = part.get("type"), part.get("name")
            if role == "user" and kind == "tool_result" and part.get("tool_use_id") in waiting:
                at, ran = waiting.pop(part["tool_use_id"])
                passed = result(part)
                if passed is not None:
                    runs += [(at, key, passed) for key in ran]
            elif role != "assistant":
                continue
            elif kind == "text":
                if edit:
                    texts.append((str(part.get("text") or ""), missing(runs, edit)))
            elif name in tests.EDITS or name in kit.SHELL_TOOLS:
                ask = part.get("input") or {}
                argvs = kit.commands(str(ask.get("command") or ""), slashes=name == "PowerShell") if name in kit.SHELL_TOOLS else []
                wrote = [str(p) for p in kit.writes(name, ask)]
                moved = any(a[0] == "git" and MOVES_TREE.intersection(a[1:3]) for a in argvs if a)
                if wrote or moved:
                    now += 1
                    if any(not PROSE.search(p) for p in wrote):
                        edit = now
                if argvs:
                    waiting[part.get("id")] = (now, keys(argvs))
    return texts


def missing(runs: list, edit: int) -> str:
    """"" when some command failed and then, the tree changed, passed after the last code edit; else what is not there."""
    reds = [(n, at, key) for n, (at, key, passed) in enumerate(runs) if not passed]
    for n, at, red in reds:
        if any(passed and later >= edit and later > at and covers(green, red) for later, green, passed in runs[n + 1:]):
            return ""
    if not reds:
        return "no command failed before your change, so nothing shows the bug was there or is gone"
    return f"`{' '.join(reds[-1][2])[:80]}` failed, and has not passed since your last edit"


def claimed(text: str) -> bool:
    if UNPROVEN.search(text):
        return False
    return any(CLAIM.search(x) and not QUIET.search(x)
               for x in (s.lstrip(" \t-*#>") for s in re.split(r"(?<=[.;!?])\s|\n", text)))


def reply(ev: dict) -> dict | None:
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    for text, half in scan(lines):
        if half and claimed(text):
            return kit.send_back(ev, "claims.red", f"You said it is fixed, but {half}. Run the command that shows the bug "
                                 "(failing without your change, passing with it), or say the fix is unverified.", lines)
    return None


def selftest() -> int:
    top, bad = kit.sandbox(), []
    path = top / "t.jsonl"

    def row(role: str, *parts: dict) -> str:
        return json.dumps({"type": role, "message": {"role": role, "content": list(parts)}})

    say = lambda t: [row("assistant", {"type": "text", "text": t})]  # noqa: E731
    edit = lambda file="a.py": [row("assistant", {"type": "tool_use", "name": "Edit", "input": {"file_path": file}})]  # noqa: E731

    def sh(command: str, out: str = "3 passed in 0.1s", bad_exit: bool = False, tool: str = "Bash") -> list:
        sh.n += 1
        return [row("assistant", {"type": "tool_use", "name": tool, "id": f"c{sh.n}", "input": {"command": command}}),
                row("user", {"type": "tool_result", "tool_use_id": f"c{sh.n}", "content": out, "is_error": bad_exit})]

    sh.n = 0
    red = lambda command="pytest -q": sh(command, "1 failed, 2 passed", True)  # noqa: E731
    person = [row("user", {"type": "text", "text": "it crashes"})]
    done = say("Fixed the crash.")
    cases = {
        "green only": (edit() + sh("pytest -q") + done, "no command failed"),
        "red, edit, green": (red() + edit() + sh("pytest") + done, ""),
        "edit, green, claim in a list": (edit() + sh("pytest") + say("Done:\n- Fixed the parser."), "no command failed"),
        "red, edit, no rerun": (red() + edit() + done, "has not passed"),
        "red, edit, still red": (red() + edit() + red() + done, "has not passed"),
        "green, then another edit": (red() + edit() + sh("pytest") + edit() + done, "has not passed"),
        "a note edited after the green": (red() + edit() + sh("pytest") + edit("NOTES.md") + done, ""),
        "another command went green": (red("python repro.py") + edit() + sh("pytest") + done, "has not passed"),
        "a script, red then green": (red("python repro.py") + edit() + sh("python repro.py", "ok") + done, ""),
        "one test red, the whole run green": (red("pytest tests/test_a.py::x") + edit() + sh("pytest") + done, ""),
        "the whole run red, one file green": (red("pytest") + edit() + sh("pytest tests/test_b.py") + done, "has not passed"),
        "fewer words, no runner": (red("python repro.py --case 3") + edit() + sh("python") + done, "has not passed"),
        "red through a pipe": (sh("cd x && python -m pytest -q 2>&1 | tail -3", "1 failed") + edit()
                               + sh("python -m pytest", "3 passed") + done, ""),
        "a loudness flag passed through": (red("npm test") + edit() + sh("npm test -- --silent") + done, ""),
        "stashed to see it fail": (edit() + sh("git stash") + red() + sh("git stash pop", "") + sh("pytest") + done, ""),
        "a grep that found nothing is no red": (sh("grep -n guard a.py", "", True) + edit() + sh("grep -n guard a.py", "4:guard") + done,
                                                 "no command failed"),
        "a missing program is no red": (sh("pytest", "pytest: command not found", True) + edit() + sh("pytest") + done, "no command failed"),
        "a shell write is the edit": (red() + sh("sed -i s/a/b/ a.py", "") + sh("pytest") + done, ""),
        "no edit between": (edit() + red() + sh("pytest") + done, "has not passed"),
        "red in an earlier turn": (red() + person + edit() + sh("pytest") + done, ""),
        "autotest alone": (edit() + done, "no command failed"),
        "PowerShell, windows spelling": (sh(r".venv\Scripts\python.exe -m pytest", "1 failed", True, "PowerShell") + edit()
                                         + sh(r".venv\Scripts\python.exe -m pytest -v", "3 passed", tool="PowerShell") + done, ""),
        "the bug is fixed": (edit() + say("The crash is now fixed."), "no command failed"),
        "this fixes": (edit() + say("This fixes the off-by-one."), "no command failed"),
    }
    for name, (rows, want) in cases.items():
        path.write_text("\n".join(rows), encoding="utf-8")
        got = (reply({"transcript_path": str(path)}) or {}).get("reason", "")
        bad += [f"{name}: {got!r}"] * (want not in got if want else bool(got))
        bad += [f"{name}: blocked twice"] * (reply({"transcript_path": str(path), "stop_hook_active": True}) is not None)
    quiet = ["I should have this fixed soon.", "This might have fixed it.", "Fixed-width columns are used.",
             "I fixed a typo in the message.", "Fixed the README wording.", "That was already fixed upstream.",
             "I haven't fixed it yet.", "Fixed the crash, but I could not reproduce it.", "Fixed it; untested.",
             "The fixed point is 3.", "Done."]
    for text in quiet:
        bad += [f"spoke at {text!r}"] * claimed(text)
    for name, rows in (("no edit at all", done), ("only a note edited", edit("a.md") + done), ("an earlier claim", done + person + edit())):
        path.write_text("\n".join(rows), encoding="utf-8")
        bad += [f"{name}: sent back"] * (reply({"transcript_path": str(path)}) is not None)
    path.write_text("not json\n", encoding="utf-8")
    bad += ["junk spoke"] * (reply({"transcript_path": str(path)}) is not None or reply({}) is not None)
    return kit.report("CLAIMS.RED", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
