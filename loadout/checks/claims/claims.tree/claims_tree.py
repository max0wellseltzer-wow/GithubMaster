"""Stop hook, claims.tests with proof: "tests pass" is judged by whether the files are still the ones the last test run saw.

    PostToolUse (Bash|PowerShell), Stop, SubagentStop and PreToolUse (SubagentHandback) hook:  python -S -B .claude/hooks/claims_tree.py
    python claims_tree.py --selftest

Used in place of claims.tests, which calls a run stale when the transcript holds an editing tool or a shell command
it knows writes. A generator, a formatter, `git checkout` or `git pull` read like none of those, and a log written by
a script reads like one. Here, after each command claims.tests counts as a test run, the working folder is written
down as one git tree hash (untracked files in, ignored ones out, through a throwaway index: the real index is never
touched). At the stop that hash decides: another one, and "tests pass" is sent back once with the names of the files
that differ (git walks only the folders whose hashes differ); the same one, and the run stands, whatever wrote in
between. A commit, `git add`, a touched file or an edit taken back leave the hash as it was. Caches, logs, notes and
pictures never count. Everything else claims.tests judges (no run, no tests found, a red run, a part of the suite)
is judged by its own code, as it judges it.

With no git, no run written down for the last test command, or the autotest hook speaking last, it is claims.tests and
nothing else. So it is for a write to a file git ignores (no cache or log), which the hash cannot see. A file the run
itself writes is in the hash (taken after the run); a file written by a later command counts, even data no test reads.
A file outside the checkout is not seen.
Cost every session: no tokens until it blocks. One process per shell command, which ends at once unless the command
runs tests (about 0.1 s here); after a test run about 0.4 s in a checkout of 14,000 files.
The tree hash as the proof of what was tested follows gstack's bin/gstack-wtree (MIT).
"""

from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "claims_tests.py").is_file() and HERE.parent.name != ".claude":   # installed, both lie beside this file
    sys.path += [str(HERE.parent / "claims.tests")]
    sys.path += [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import claims_tests as claims  # noqa: E402
import hookkit as kit  # noqa: E402

STATE, KEEP = "claims-tree.json", 30
NOISE = re.compile(r"(?:^|/)(?:__pycache__|\.pytest_cache|\.mypy_cache|\.ruff_cache|node_modules|htmlcov|coverage|\.claude)/"
                   r"|\.(?:pyc|log|tmp|orig)$|(?:^|/)(?:\.coverage[^/]*|coverage\.(?:xml|json)|\.DS_Store)$", re.I)


def runs(command) -> bool:
    """claims.tests' own test-run words. Its pattern takes seconds on one endless word (a pasted blob), so those go first."""
    return bool(claims.RAN.search(re.sub(r"\w{200,}", "w", str(command or ""))))


def tree(top: Path) -> str:
    """The folder as it stands as a git tree hash, "" without git. The real index is copied with its times (git then
    re-reads a file written in the same second as the last `git add`) into a folder of this call's own: hooks of one
    event run side by side, and two sharing an index would leave one with a tree from before."""
    index = kit.git_path(top, "index")
    if index is None:
        return ""
    with tempfile.TemporaryDirectory() as tmp:
        side = Path(tmp) / "index"
        if index.is_file():
            shutil.copy2(index, side)
        given = {"GIT_INDEX_FILE": str(side)}
        kit.git(top, "add", "-A", given=given)
        return kit.git(top, "write-tree", given=given).strip()


def last_run(lines: list) -> str:
    """The tool_use id of the newest test run in the transcript; "" when the autotest hook spoke after it."""
    found = ""
    for line in lines:
        try:
            row = json.loads(line)
            if (row.get("attachment") or {}).get("type") == "hook_additional_context" and "autotest after this edit" in line:
                found = ""
                continue
            parts = (row.get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        for part in parts if isinstance(parts, list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use" and part.get("name") in kit.SHELL_TOOLS \
                    and runs((part.get("input") or {}).get("command")):
                found = str(part.get("id") or "")
    return found


def claimed(lines: list) -> bool:
    """A "tests pass" that claims.tests holds to be backed by a run."""
    return any(backed and backed not in ("red", "none") and not claims.DATED.search(text)
               and any(claims.CLAIM.search(x) and not claims.NEGATED.search(x) for x in re.split(r"(?<=[.;!?])\s|\n", text))
               for text, backed in claims.scan(lines))


def unseen(top: Path, part: dict) -> bool:
    """A tool call that wrote a file the tree hash cannot see: git ignores it, and it is no cache or log."""
    names = [n for n in kit.writes(part.get("name"), part.get("input") or {}) if not NOISE.search(n) and n[:1] != "("]
    return bool(names) and bool(kit.git(top, "check-ignore", "--", *names).strip())


def without_writes(top: Path, lines: list, run: str) -> list:
    """The rows with the writes after run `run` taken out, so that claims.tests judges all but staleness: the hash does that."""
    out, after = [], False
    for line in lines:
        try:
            row = json.loads(line)
            parts = (row.get("message") or {}).get("content")
        except (ValueError, AttributeError):
            parts = None
        if isinstance(parts, list):
            kept = []
            for part in parts:
                used = isinstance(part, dict) and part.get("type") == "tool_use"
                if not (used and after and part.get("id") != run and not runs((part.get("input") or {}).get("command"))
                        and kit.writes(part.get("name"), part.get("input") or {}) and not unseen(top, part)):
                    kept.append(part)
                after = after or used and part.get("id") == run
            line = json.dumps({**row, "message": {**row["message"], "content": kept}})
        out.append(line)
    return out


def judge(ev: dict, lines: list) -> dict | None:
    """claims.tests' own answer to these rows."""
    real, kit.stopping = kit.stopping, lambda _: lines
    try:
        return claims.reply(ev)
    finally:
        kit.stopping = real


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") == "PostToolUse":
        if ev.get("tool_name") in kit.SHELL_TOOLS and (use := ev.get("tool_use_id")) and runs((ev.get("tool_input") or {}).get("command")):
            top = kit.root(ev)
            if now := tree(top):
                seen = kit.load(top, STATE, {})
                seen.pop(use, None)
                kit.save(top, STATE, dict([*seen.items(), (use, now)][-KEEP:]))
        return None
    if ev.get("stop_hook_active"):
        return None
    try:
        lines = kit.stopping(ev)
    except OSError:
        return None
    top, run = kit.root(ev), last_run(lines)
    then = kit.load(top, STATE, {}).get(run)
    if not then or not (now := tree(top)):
        return judge(ev, lines)
    lines = without_writes(top, lines, run)
    if answer := judge(ev, lines):
        return answer
    if now == then or not claimed(lines):
        return None
    names = kit.git(top, "diff-tree", "-r", "--name-only", "--no-renames", str(then), now).splitlines()
    changed = [n for n in names if not NOISE.search(n) and not claims.STILL.search(n)]
    if not changed:
        return None
    more = f" and {len(changed) - 5} more" if len(changed) > 5 else ""
    return kit.send_back(ev, "claims.tree", f"You said tests or checks pass, but {len(changed)} file(s) differ from what the last "
                         f"test run saw: {', '.join(changed[:5])}{more}. Run the tests again before saying so.", lines)


def selftest() -> int:
    top, bad = kit.sandbox(), []
    log = Path(tempfile.mkdtemp()) / "t.jsonl"
    (top / "app.py").write_text("X = 1\n", encoding="utf-8")
    kit.git(top, "add", "app.py")
    kit.git(top, "commit", "-qm", "app")

    def row(role: str, *parts: dict) -> str:
        return json.dumps({"type": role, "message": {"role": role, "content": list(parts)}})

    run = [row("assistant", {"type": "tool_use", "name": "Bash", "id": "r1", "input": {"command": "pytest -q"}}),
           row("user", {"type": "tool_result", "tool_use_id": "r1", "content": "3 passed in 0.1s"})]
    say = lambda text: row("assistant", {"type": "text", "text": text})  # noqa: E731

    def stop(*rows: str, **more) -> str:
        log.write_text("\n".join(rows), encoding="utf-8")
        return str((reply({"hook_event_name": "Stop", "transcript_path": str(log), "cwd": str(top), **more}) or {}).get("reason", ""))

    after = {"hook_event_name": "PostToolUse", "tool_name": "Bash", "tool_use_id": "r1", "tool_input": {"command": "pytest -q"}, "cwd": str(top)}
    index = (top / ".git" / "index").read_bytes()
    reply(after)
    bad += ["the real index was changed"] * ((top / ".git" / "index").read_bytes() != index)
    claim = [*run, say("All tests pass.")]
    bad += ["spoke with nothing changed"] * bool(stop(*claim))
    (top / "__pycache__").mkdir()
    (top / "__pycache__" / "app.pyc").write_bytes(b"x")
    (top / "server.log").write_text("x\n", encoding="utf-8")
    (top / "NOTES.md").write_text("x\n", encoding="utf-8")
    bad += ["a cache, a log and a note counted"] * bool(stop(*claim))
    (top / "app.py").write_text("X = 2\n", encoding="utf-8")                # what a generator or a formatter does
    told = stop(*claim)
    bad += [f"missed a silent rewrite: {told!r}"] * ("app.py" not in told or "server.log" in told)
    bad += ["refused twice"] * bool(stop(*claim, stop_hook_active=True))
    bad += ["spoke with no claim"] * bool(stop(*run, say("Regenerated app.py.")))
    bad += ["spoke on a claim of the last run"] * bool(stop(*run, say("All tests passed on the last run.")))
    auto = json.dumps({"type": "attachment", "attachment": {"type": "hook_additional_context", "content": ["autotest after this edit: 2 passed"]}})
    bad += ["spoke though autotest ran last"] * bool(stop(*run, auto, say("All tests pass.")))
    reply(after)
    bad += ["spoke after the tests ran again"] * bool(stop(*claim))
    use = lambda name, **i: row("assistant", {"type": "tool_use", "name": name, "id": "w", "input": i})  # noqa: E731
    bad += ["the same tree was sent back for a write"] * bool(stop(*run, use("Bash", command="echo x > server.log; python3 -c 'open(\"NOTES.md\",\"w\")'"), say("All tests pass.")))
    (top / ".gitignore").write_text("local.cfg\n", encoding="utf-8")
    reply(after)
    bad += ["a write the hash cannot see was let through"] * ("none ran since" not in stop(*run, use("Write", file_path=str(top / "local.cfg")), say("All tests pass.")))
    bad += ["no run was let through"] * ("none ran since" not in stop(use("Edit", file_path="app.py"), say("All tests pass.")))
    bad += ["a run never written down is not claims.tests'"] * ("none ran since" not in stop(*[x.replace('"r1"', '"r2"') for x in run], use("Edit", file_path="app.py"), say("All tests pass.")))
    red = [run[0], run[1].replace("3 passed", "1 failed")]
    bad += ["a red run was let through"] * ("failed" not in stop(*red, say("All tests pass.")))
    kit.git(top, "add", "-A")
    kit.git(top, "commit", "-qm", "same content")
    bad += ["a commit of the same content counted"] * bool(stop(*claim))
    (top / "app.py").unlink()
    bad += ["missed a removed file"] * ("app.py" not in stop(*claim))
    bare = Path(tempfile.mkdtemp())
    bad += ["spoke or stored outside git"] * (reply({**after, "cwd": str(bare)}) is not None or any(bare.iterdir()))
    bad += ["slow or wrong on one endless word"] * (runs("echo " + "a" * 200000) or not runs("echo " + "a" * 300 + " && pytest"))
    bad += ["spoke on no input"] * (reply({}) is not None)
    return kit.report("CLAIMS.TREE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
