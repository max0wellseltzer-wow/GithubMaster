"""guard.frozen: while a workflow is running, nobody edits the check it is judged by, its log, or looks at its sealed key.

    PreToolUse hook:  python -S -B .claude/hooks/guard_frozen.py --hook
    python guard_frozen.py --selftest

The runner (loadout/skills/flow/flow-blocks/flow.py) already refuses to pass a run whose frozen file changed; that costs a round.
This says no before the edit is made. While .flow/current names a run that is going it refuses:
  a write to a file the run froze (.flow/<run>/frozen.json: a bug's check, a forecast, a page under test)
  a write to the run's own record: state.json, log.jsonl, frozen.json, out/ and sealed/, and any .json a check wrote
                 (the runner's list of them is in state.json); the files a step asks for are free
                 and .flow/current, whose loss would put this guard to sleep
  a shell command that removes, moves, truncates, patches or restores one of those, or a folder holding one
  a read of sealed/ (the planted bugs' key, the hidden future), by Read, by Grep of the run's folder, or by a shell
                 command that names it, also through a wildcard
Silent on everything else and when no run is going. Not caught: a script that opens the file itself (the runner's hashes
do), `git reset`, `git stash`, and a search of the whole repo that walks into sealed/.
"""

from __future__ import annotations

import fnmatch
import glob
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

RECORD = re.compile(r"\.flow/[^/\s'\"]+/(?:state\.json|log\.jsonl|frozen\.json|out/|sealed(?:/|\b))")
SEALED = re.compile(r"\.flow/[^/\s'\"]+/sealed\b")
NEAR = re.compile(r"(?:^|[\s'\"/])sealed/")
WILD = re.compile(r"[*?\[]")
REMOVES = ("rm", "rmdir", "unlink", "shred", "truncate", "patch")


def running(top: Path) -> tuple[str, dict]:
    """(the run that is going, {frozen file: hash}); ("", {}) when none is."""
    try:
        name = (top / ".flow" / "current").read_text(encoding="utf-8").strip()
        folder = top / ".flow" / name
        state = json.loads((folder / "state.json").read_text(encoding="utf-8"))
        if state.get("status") != "running":
            return "", {}
    except (OSError, ValueError, AttributeError):
        return "", {}
    try:
        held = json.loads((folder / "frozen.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        held = {}
    held = held if isinstance(held, dict) else {}
    return name, {**held, **{f".flow/{name}/{n}": "" for n in state.get("seals") or {}}}      # what a check wrote is the runner's too


def inside(top: Path, cwd: str, path: str) -> str:
    """The path as the repo knows it, with /, or as written when it is outside."""
    path = path.replace("\\", "/")
    try:
        full = (Path(cwd or top) / path).resolve()
        return full.relative_to(top.resolve()).as_posix()
    except (ValueError, OSError):
        return path


def removed(argv: list) -> tuple[str, list]:
    """(the verb, the paths this one command removes, empties or rewrites in place); ("", []) for any other."""
    name, rest = argv[0], argv[1:]
    if name == "git":
        while rest and rest[0].startswith("-"):
            rest = rest[2 if rest[0] in ("-C", "-c") else 1:]
        name, rest = (f"git {rest[0]}", rest[1:]) if rest else ("git", [])
    plain = [word for word in rest if not word.startswith("-")]
    if name in REMOVES or name in ("git rm", "git mv", "git checkout", "git restore"):
        return name, plain
    if name == "mv":
        return name, plain[:-1]                     # the last is where they go; kit.shell_writes reads that one
    if name == "dd":
        return name, [word[3:] for word in rest if word.startswith("of=")]
    return "", []


def lost(top: Path, cwd: str, line: str, slashes: bool, held: dict) -> str:
    """The first held file a command of the line would remove or rewrite, "" when none."""
    base = cwd or str(top)
    for argv in kit.commands(line, slashes):
        if argv[:1] == ["cd"] and len(argv) > 1:
            base = os.path.join(base, argv[-1])
            continue
        verb, paths = removed(argv) if argv else ("", [])
        for path in paths:
            rel = os.path.normcase(inside(top, base, path)).replace("\\", "/")
            for name in held:
                mine = os.path.normcase(name).replace("\\", "/")
                if mine == rel or (WILD.search(rel) and fnmatch.fnmatch(mine, rel)):
                    return name
                # a folder; checking it out again changes only a file that has changes
                if (rel == "." or mine.startswith(rel + "/")) and (verb not in ("git checkout", "git restore")
                                                                   or kit.git(top, "diff", "--name-only", "HEAD", "--", name).strip()):
                    return name
    return ""


def runner(argv: list) -> bool:
    return len(argv) > 1 and argv[0].startswith("py") and any(word.replace("\\", "/").rsplit("/", 1)[-1] == "flow.py" for word in argv[1:4])


def peeks(top: Path, cwd: str, line: str, slashes: bool) -> bool:
    """A command other than the runner's own names something sealed: as written, or through a wildcard."""
    in_run = "/.flow/" in cwd.replace("\\", "/")
    names = lambda text: bool(SEALED.search(text) or in_run and NEAR.search(text))  # noqa: E731
    for piece in kit.commands_lace(line):           # the text, so that `< sealed/key` is seen
        if names(piece.replace("\\", "/")) and not runner(piece.split()):
            return True
    for argv in kit.commands(line, slashes):
        if runner(argv):
            continue
        for word in argv[1:]:
            found = glob.glob(os.path.join(cwd or str(top), word)) if WILD.search(word) else []
            if names(word.replace("\\", "/")) or any(SEALED.search(inside(top, cwd, hit)) for hit in found):
                return True
    return False


def reply(ev: dict) -> dict | None:
    slashes = os.name == "nt" or ev.get("tool_name") == "PowerShell"
    ev = kit.as_bash(ev)
    tool, ask = str(ev.get("tool_name") or ""), ev.get("tool_input")
    if not isinstance(ask, dict):
        return None
    top = kit.root(ev)
    name, held = running(top)
    if not name:
        return None
    cwd, line = str(ev.get("cwd") or ""), str(ask.get("command") or "")
    sealed = f"guard.frozen: the run {name} sealed that so its result means something. Do the step; the runner opens it."
    if tool in ("Read", "Grep"):
        path = str(ask.get("file_path") or ask.get("path") or "").replace("\\", "/")
        searched = tool == "Grep" and path and inside(top, cwd, path) in (".flow", f".flow/{name}")
        if searched or SEALED.search(path) or "/.flow/" in cwd.replace("\\", "/") and NEAR.search(path):
            return kit.deny(sealed)
    held = {**held, **{f".flow/{part}": "" for part in ("current", f"{name}/state.json", f"{name}/log.jsonl", f"{name}/frozen.json")}}
    writes = kit.writes(tool, ask)
    if tool in kit.EDIT_TOOLS and ask.get("filepath"):       # some agents spell the argument so
        writes = writes + [str(ask["filepath"])]
    if tool == "Bash":
        if peeks(top, cwd, line, slashes):
            return kit.deny(sealed)
        gone = lost(top, cwd, line, slashes, held)
        writes = writes + [str(top / gone)] if gone else writes
    for path in writes:
        rel = inside(top, cwd, path)
        if os.path.normcase(rel) in [os.path.normcase(one) for one in held]:
            return kit.deny(f"guard.frozen: {rel} is locked by the run {name}: it judges this work, so this work may not change it. Change the work. "
                            "If the check itself is wrong, say so to the owner and end the run: `flow.py stop --note \"<what is wrong with it>\"`.")
        if RECORD.search(rel):
            return kit.deny(f"guard.frozen: {rel} is the runner's own record of the run {name}. `flow.py done` writes it.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    run = top / ".flow" / "r1"
    (run / "sealed").mkdir(parents=True)
    ev = lambda tool, cwd=top, **ti: {"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti, "cwd": str(cwd)}  # noqa: E731
    (run / "frozen.json").write_text(json.dumps({"tests/check.py": "0"}), encoding="utf-8")
    (top / ".flow" / "current").write_text("r1", encoding="utf-8")
    (top / "tests").mkdir()
    (run / "sealed" / "key.txt").write_text("k", encoding="utf-8")
    sh = lambda line, **more: ev("Bash", command=line, **more)  # noqa: E731
    gone = [sh(c) for c in ("rm tests/check.py", "rm -r tests", "mv tests old", "mv tests/check.py /tmp/x", "git checkout HEAD~1 -- tests/check.py",
                            "git restore tests/check.py", "git -C . rm tests/check.py", "truncate -s 0 tests/check.py", "patch tests/check.py < d.diff",
                            "dd if=/dev/null of=tests/check.py", "cd tests && rm check.py", "sudo rm -f tests/ch*.py", "rm .flow/current",
                            "echo x > .flow/current", "rm -r .flow/r1", "cat .flow/r1/sealed/key.txt # flow.py", "cat .flow/r1/seal*/key.txt",
                            "python flow.py done; cat .flow/r1/sealed/key.txt")]
    gone += [ev("PowerShell", command="Remove-Item tests/check.py"), ev("Monitor", command="cat .flow/r1/sealed/key.txt"),
             ev("Write", filepath="tests/check.py", content=""), ev("Grep", path=str(run), pattern="x")]
    fine = [sh(c) for c in ("rm app.py", "rm -r build", "mv app.py tests/app.py", "git checkout -b topic", "git restore app.py", "git checkout .",
                            "ls .flow/r1", "cat .flow/r1/state.json", "rm notes/*.tmp", "python flow.py stop --note 'tests/check.py is wrong'")]
    fine += [ev("Grep", path="tests", pattern="x"), ev("Write", filepath="app.py", content="")]
    no = [ev("Edit", file_path=str(top / "tests" / "check.py"), old_string="a", new_string="b"), ev("Write", file_path="tests/check.py", content=""),
          ev("Bash", command="echo pass > tests/check.py"), ev("Bash", command="sed -i 's/1/2/' tests/check.py"), ev("Bash", cwd=top / "tests", command="cp /tmp/x check.py"),
          ev("Write", file_path=str(run / "state.json"), content="{}"), ev("Bash", command="echo '{}' >> .flow/r1/log.jsonl"),
          ev("Write", file_path=str(run / "SUSPECTS.json"), content="[]"),
          ev("Read", file_path=str(run / "sealed" / "key.txt")), ev("Bash", command="cat .flow/r1/sealed/key.txt"), ev("Bash", cwd=run, command="base64 -d sealed/key.txt")] + gone
    yes = [ev("Edit", file_path=str(top / "app.py"), old_string="a", new_string="b"), ev("Read", file_path=str(top / "tests" / "check.py")),
           ev("Bash", command="python tests/check.py"), ev("Write", file_path=str(run / "CASE.json"), content="{}"), ev("Write", file_path=str(run / "review" / "a.py"), content=""),
           ev("Bash", command="python flow.py done --note 'the key is in .flow/r1/sealed/key.txt'"), ev("Bash", command="git log --grep sealed"), {"tool_name": "Edit", "tool_input": 3}, {},
           ev("Bash", command="cat docs/sealed/notes.txt"), ev("Bash", cwd=run, command="cat CASE.json")] + fine      # a folder of that name outside a run; a run's own file
    (run / "state.json").write_text(json.dumps({"id": "r1", "status": "done"}), encoding="utf-8")
    bad = [f"refused though the run is over: {e['tool_input']}" for e in no if reply(e)]
    (run / "state.json").write_text(json.dumps({"id": "r1", "status": "running", "seals": {"SUSPECTS.json": "0"}}), encoding="utf-8")
    bad += [f"let by: {e['tool_name']} {e['tool_input']}" for e in no if not reply(e)]
    bad += [f"refused: {e.get('tool_name')} {e.get('tool_input')}" for e in yes if reply(e)]
    (top / ".flow" / "current").write_text("gone", encoding="utf-8")
    bad += ["a run whose folder is gone stops an edit"] * bool(reply(no[0]))
    return kit.report("guard.frozen", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
