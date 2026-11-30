"""An edit that cuts, weakens a test, silences a check or throws work away is refused once, then put to the owner.

    UserPromptSubmit and PreToolUse (Write|Edit|MultiEdit|Bash) hook:  python -S -B .claude/hooks/cut_ask.py
    python cut_ask.py --selftest

A session that reads a request too widely can make things worse while meaning well: it "simplifies" a file by
deleting most of it, rewrites a file it was asked to touch, or gets a failing test to pass by skipping it, deleting
its asserts or deleting the test file, quiets an error with `except: pass` or `# noqa`, or throws away its own
uncommitted edits with `git checkout -- <file>`. Each looks like progress. Big cuts are sometimes right, so the guard is a hybrid:

    first try       refused, with a warning in alarm emojis that says what is cut. The session must stop and
                    rethink: keep what was there, or say to the owner why it must go
    second try      the same kind of cut of the same file goes to Claude Code's permission prompt ("ask"), with
                    the same warning, and the owner allows or denies it

Watched:

    a big cut       an Edit or MultiEdit that removes CUT (40) or more lines net from a file, or a Write over an
                    existing file of CUT or more lines that keeps less than half of them
    a weaker test   in a test file (test_*.py, *_test.py, *.test.*, *.spec.*, or under tests/, test/, __tests__/):
                    a skip or xfail marker, a .only, or `assert True` added; fewer asserts or expects; fewer tests
    a silenced check  in any file: more `except: pass`, `# noqa`, `# type: ignore`, `@ts-ignore`, `@ts-nocheck`,
                    `eslint-disable`, `|| true`, `continue-on-error: true` or `--deselect` than before
    a deleted file  a shell `rm`, `unlink` or `git rm` naming a file git tracks (a test file is said as one)
    thrown-away work  a shell `git checkout [<ref>] -- <file>` or `git restore <file>` (not --staged) naming a file
                    with uncommitted changes
    a skipped hook  a shell `git commit` or `git push` with `--no-verify` or `-n`

A prompt from the owner that holds `cut: ok` lets such edits through without asking for that turn only; the next
prompt without it brings the question back. GHM_CUT_LINES in the session's environment sets CUT. Max, 2026-11-30:
"sometimes big chunks of code have to go so just give the warning message lots of alert emojis and proceed with
putting it into the hands of the user", then "maybe a refusal at first", "hybrid system?".

Not seen: files changed by a shell command other than those above (sed, a script, a redirect), and a test weakened in a
way that keeps every count (an assert loosened to a weaker one). Where permissions are bypassed the question may
not be shown. Silent while nothing is cut. Cost: no model, no network, no output on a clean edit; one small JSON
file per checkout in its git folder (cut-ask.json: the turns `cut: ok` allows, and the cuts already refused once).
"""

from __future__ import annotations

import os
import re
import shlex
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

STATE = "cut-ask.json"
ALARM = "🚨🚨🚨"
OK = re.compile(r"\bcut:\s*ok\b", re.I)
TESTFILE = re.compile(r"(^|/)(tests?|__tests__)/|(^|/)test_[^/]*\.py$|_test\.py$|\.(test|spec)\.[a-z]+$", re.I)
SKIPS = re.compile(r"mark\.skip|mark\.xfail|pytest\.skip\(|unittest\.skip|@skip\b|\b(it|test|describe)\.(skip|only)\("
                   r"|\bx(it|describe|test)\(|\bassert\s+True\b")
ASSERTS = re.compile(r"\bassert\b|\bexpect\(|\.assert[A-Z]\w*\(|\bassert_\w+\(")
SILENCE = re.compile(r"except[^:\n]*:\s*(\n\s*)?pass\b|#\s*noqa\b|#\s*type:\s*ignore|@ts-(ignore|nocheck)"
                     r"|eslint-disable|\|\|\s*true\b|continue-on-error:\s*true|--deselect\b")
TESTS = re.compile(r"^\s*(async\s+)?def\s+test\w*|\b(it|test)\(\s*['\"`]", re.M)


def cut_lines() -> int:
    try:
        return max(1, int(os.environ.get("GHM_CUT_LINES", "40")))
    except ValueError:
        return 40


def lines(text: str) -> int:
    return len(text.splitlines())


def before_after(ev: dict, path: Path) -> tuple[str, str] | None:
    """The text the edit replaces and the text it puts in its place, or None when the edit cannot be read."""
    ask, tool = ev.get("tool_input") or {}, ev.get("tool_name")
    try:
        old = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    except OSError:
        return None
    if tool == "Write":
        return old, str(ask.get("content") or "")
    edits = ask.get("edits") if tool == "MultiEdit" else [ask]
    if not isinstance(edits, list):
        return None
    was, now = [], []
    for one in edits:
        if not isinstance(one, dict):
            continue
        a, b = str(one.get("old_string") or ""), str(one.get("new_string") or "")
        times = max(1, old.count(a)) if one.get("replace_all") and a else 1
        was += [a] * times
        now += [b] * times
    return "\n".join(was), "\n".join(now)


def why_edit(ev: dict, top: Path) -> tuple[str, str]:
    """What the edit cuts, said plainly, and a key naming the file and the kinds of cut; ("", "") when none."""
    name = str((ev.get("tool_input") or {}).get("file_path") or "")
    if not name:
        return "", ""
    path = Path(name) if Path(name).is_absolute() else top / name
    got = before_after(ev, path)
    if not got:
        return "", ""
    old, new = got
    found, kinds, cut = [], [], cut_lines()
    if ev.get("tool_name") == "Write":
        if lines(old) >= cut and lines(new) * 2 < lines(old):
            found.append(f"it rewrites {name} from {lines(old)} lines to {lines(new)}")
            kinds.append("cut")
    elif lines(old) - lines(new) >= cut:
        found.append(f"it removes {lines(old) - lines(new)} lines net from {name}")
        kinds.append("cut")
    o, n = len(SILENCE.findall(old)), len(SILENCE.findall(new))
    if n > o:
        found.append(f"it adds {n - o} silenced check(s) (except: pass, noqa, type: ignore, ts-ignore, "
                     f"eslint-disable, || true, continue-on-error, --deselect) to {name}")
        kinds.append("silence")
    if TESTFILE.search(path.resolve().as_posix()):
        for what, pattern, worse in (("skip, xfail, .only or `assert True` marks", SKIPS, lambda o, n: n > o),
                                     ("asserts or expects", ASSERTS, lambda o, n: n < o),
                                     ("tests", TESTS, lambda o, n: n < o)):
            o, n = len(pattern.findall(old)), len(pattern.findall(new))
            if worse(o, n):
                found.append(f"it changes the test file's {what} from {o} to {n}")
                kinds.append(what.split()[0].strip(","))
    return "; ".join(found), f"{path.resolve().as_posix()}|{'+'.join(kinds)}" if found else ""


def tracked(top: Path, name: str) -> bool:
    return bool(kit.git(top, "ls-files", "--error-unmatch", "--", name).strip())


def changed(top: Path, name: str) -> bool:
    return bool(kit.git(top, "status", "--porcelain", "--", name).strip())


def why_shell(ev: dict, top: Path) -> tuple[str, str]:
    """What a shell command deletes, throws away or skips, said plainly, and a key for it; ("", "") when none."""
    found, keys = [], []
    for part in re.split(r"&&|\|\||;|\n|\|", kit.command(ev)):
        try:
            argv = shlex.split(part)
        except ValueError:
            continue
        while argv and re.match(r"^\w+=", argv[0]):            # VAR=x rm file
            argv = argv[1:]
        files = [a for a in argv if not a.startswith("-")]
        if argv[:2] == ["git", "rm"] or argv[:1] in (["rm"], ["unlink"]):
            gone = [a for a in files[2 if argv[0] == "git" else 1:] if tracked(top, a)]
            tests = [a for a in gone if TESTFILE.search(a.replace("\\", "/"))]
            if gone:
                found.append(f"it deletes the tracked {'test ' if tests == gone else ''}file(s) {', '.join(gone)}")
                keys.append("rm|" + "|".join(sorted(gone)))
        elif argv[:2] in (["git", "checkout"], ["git", "restore"]) and "--staged" not in argv:
            names = argv[argv.index("--") + 1:] if "--" in argv else files[2:] if argv[1] == "restore" else []
            lost = [a for a in names if a != "." and changed(top, a)]
            if lost:
                found.append(f"it throws away the uncommitted edits in {', '.join(lost)}")
                keys.append("undo|" + "|".join(sorted(lost)))
        elif argv[:2] in (["git", "commit"], ["git", "push"]) and ("--no-verify" in argv or (
                argv[1] == "commit" and any(re.match(r"^-[a-zA-Z]*n[a-zA-Z]*$", a) for a in argv))):
            found.append(f"`git {argv[1]} --no-verify` skips the checks this repo runs before a {argv[1]}")
            keys.append("noverify|" + argv[1])
    return "; ".join(found), "+".join(keys)


def ask(text: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "ask",
                                   "permissionDecisionReason": text}}


def reply(ev: dict) -> dict | None:
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    state = kit.load(top, STATE)
    allowed, seen = state.get("ok", {}), state.get("seen", {})
    if ev.get("hook_event_name") == "UserPromptSubmit":
        on = bool(OK.search(kit.prompt(ev)))
        if on != bool(allowed.get(sid)):
            allowed = {k: v for k, v in allowed.items() if k != sid} | ({sid: True} if on else {})
            kit.save(top, STATE, {"ok": allowed, "seen": seen})
        return kit.context("UserPromptSubmit", "[cut.ask] The owner allowed cuts, test changes and the rest for this "
                           "turn only.") if on else None
    if allowed.get(sid):
        return None
    why, key = why_shell(ev, top) if ev.get("tool_name") == "Bash" else why_edit(ev, top)
    if not why:
        return None
    mine = seen.get(sid, [])
    if key in mine:
        return ask(f"{ALARM} [cut.ask] BIG CUT OR WEAKER TEST, SECOND TRY {ALARM} {why}. The session was refused "
                   "once and tried again. Allow only if you asked for exactly this; deny and the session keeps what "
                   "was there. `cut: ok` in your next prompt skips this for that turn.")
    seen[sid] = (mine + [key])[-50:]
    kit.save(top, STATE, {"ok": allowed, "seen": seen})
    return kit.deny(f"{ALARM} [cut.ask] REFUSED: BIG CUT OR WEAKER TEST {ALARM} {why}. That is the owner's call, not "
                    "a reading of the request. Keep what was there and make the smallest edit that does what was "
                    "asked. If it truly must go, tell the owner in one line what goes and why, then try once more: "
                    "the second try goes to the owner's permission prompt.")


def selftest() -> int:
    top, bad = kit.sandbox(), []
    big = "".join(f"line {i}\n" for i in range(60))
    (top / "big.py").write_text(big, encoding="utf-8")
    (top / "tests").mkdir()
    test = "def test_a():\n    assert 1 == 1\n    assert 2 == 2\n\ndef test_b():\n    assert True is True\n"
    (top / "tests" / "test_x.py").write_text(test, encoding="utf-8")
    kit.git(top, "add", ".")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "two")

    def tool(name: str, sid: str = "s1", **given) -> dict | None:
        return reply({"cwd": str(top), "session_id": sid, "hook_event_name": "PreToolUse",
                      "tool_name": name, "tool_input": given})

    def decision(got) -> str:
        return (got or {}).get("hookSpecificOutput", {}).get("permissionDecision", "")

    def asked(got) -> bool:
        return decision(got) in ("ask", "deny")

    def say(text: str, sid: str = "s1") -> dict | None:
        return reply({"cwd": str(top), "session_id": sid, "hook_event_name": "UserPromptSubmit", "prompt": text})

    tf, bf = str(top / "tests" / "test_x.py"), str(top / "big.py")
    bad += ["small edit asked"] * (tool("Edit", file_path=bf, old_string="line 3\nline 4\n", new_string="line 3\n")
                                   is not None)
    bad += ["new file asked"] * (tool("Write", file_path=str(top / "new.py"), content="x = 1\n") is not None)
    bad += ["same-size rewrite asked"] * (tool("Write", file_path=bf, content=big) is not None)
    first = tool("Edit", file_path=bf, old_string=big, new_string="x\n")
    bad += ["first try not refused"] * (decision(first) != "deny" or "REFUSED" not in str(first))
    cutw = tool("Write", file_path=bf, content="x = 1\n")
    bad += ["second try not asked"] * (decision(cutw) != "ask" or "SECOND TRY" not in str(cutw))
    bad += ["other session skipped its refusal"] * (decision(tool("Write", file_path=bf, content="x\n", sid="s3"))
                                                    != "deny")
    bad += ["warning lacks alarm, counts or way out"] * (ALARM not in str(cutw) or "60 lines to 1" not in str(cutw)
                                                         or "cut: ok" not in str(cutw))
    multi = [{"old_string": "".join(f"line {i}\n" for i in range(1, 30)), "new_string": ""},
             {"old_string": "".join(f"line {i}\n" for i in range(30, 50)), "new_string": ""}]
    bad += ["big MultiEdit not asked"] * (not asked(tool("MultiEdit", file_path=bf, edits=multi)))
    skip = tool("Edit", file_path=tf, old_string="def test_a():", new_string="@pytest.mark.skip\ndef test_a():")
    bad += ["added skip not asked"] * (not asked(skip) or "skip" not in str(skip))
    bad += ["dropped assert not asked"] * (not asked(tool("Edit", file_path=tf, old_string="    assert 2 == 2\n",
                                                          new_string="")))
    bad += ["dropped test not asked"] * (not asked(tool("Edit", file_path=tf, new_string="",
                                                        old_string="def test_b():\n    assert True is True\n")))
    bad += ["added assert asked"] * (tool("Edit", file_path=tf, old_string="    assert 2 == 2\n",
                                          new_string="    assert 2 == 2\n    assert 3 == 3\n") is not None)
    bad += ["rm of tracked test not refused"] * (decision(tool("Bash", command="ls && rm tests/test_x.py")) != "deny")
    bad += ["rm retry not asked"] * (decision(tool("Bash", command="rm -f tests/test_x.py")) != "ask")
    bad += ["git rm of tracked test not asked"] * (not asked(tool("Bash", command="git rm -q tests/test_x.py")))
    other = tool("Bash", command="rm big.py")
    bad += ["rm of tracked file not refused"] * (decision(other) != "deny" or "test file" in str(other))
    (top / "app.py").write_text("def f():\n    return g()\n", encoding="utf-8")
    kit.git(top, "add", "app.py")
    kit.git(top, "commit", "-q", "--no-verify", "-m", "app")
    af = str(top / "app.py")
    bad += ["except: pass not refused"] * (decision(tool("Edit", file_path=af, old_string="    return g()\n",
        new_string="    try:\n        return g()\n    except Exception:\n        pass\n")) != "deny")
    bad += ["noqa not refused"] * (decision(tool("Edit", file_path=bf, old_string="line 7\n",
                                                 new_string="line 7  # noqa\n")) != "deny")
    bad += ["plain code edit spoke"] * (tool("Edit", file_path=af, old_string="return g()",
                                             new_string="return g() + 1") is not None)
    bad += ["clean checkout spoke"] * (tool("Bash", command="git checkout -- app.py") is not None)
    (top / "app.py").write_text("def f():\n    return 2\n", encoding="utf-8")
    bad += ["checkout of edits not refused"] * (decision(tool("Bash", command="git checkout -- app.py")) != "deny")
    bad += ["restore of edits not asked"] * (decision(tool("Bash", command="git restore app.py")) != "ask")
    bad += ["restore --staged spoke"] * (tool("Bash", command="git restore --staged app.py") is not None)
    bad += ["branch checkout spoke"] * (tool("Bash", command="git checkout -b work") is not None)
    bad += ["--no-verify not refused"] * (decision(tool("Bash", command="git commit -m x --no-verify")) != "deny")
    bad += ["commit -n not asked"] * (decision(tool("Bash", command="git commit -qn -m y")) != "ask")
    bad += ["plain commit spoke"] * (tool("Bash", command="git commit -m 'no -n here'") is not None)
    bad += ["rm of untracked test asked"] * (tool("Bash", command="rm tests/test_new.py") is not None)
    bad += ["plain prompt spoke"] * (say("fix the bug") is not None)
    bad += ["cut: ok not confirmed"] * ("this turn only" not in str(say("yes, cut: ok, delete it")))
    bad += ["allowed cut asked"] * (tool("Write", file_path=bf, content="x\n") is not None)
    bad += ["allow leaked to another session"] * (not asked(tool("Write", file_path=bf, content="x\n", sid="s2")))
    say("next thing")
    bad += ["allow outlived its turn"] * (not asked(tool("Write", file_path=bf, content="x\n")))
    return kit.report("CUT.ASK", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
