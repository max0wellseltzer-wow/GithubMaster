"""The decider first: a session names the cheapest test that could prove its change wrong, and runs it before "done".

    python <GithubMaster>/loadout/kits/test/lift/lift.decider/install.py <repo>
    python install.py --selftest

Copies decider.py, and memory.recipes' recipes.py as its transcript reader (not wired: memory.recipes' own hooks are
not added), to <repo>/.claude/hooks/, and wires decider.py as a UserPromptSubmit and a Stop hook. Each prompt gets two
lines asking for `Falsifier: <command>` before a change (read also with backticks and words after, after "run", as a
bullet, in bold); caches a command leaves and files git ignores are not a change; at the reply's end a session that changed files is sent
back once when it named none, or when no command it ran holds the one it named. Why: Max's order 75, the decider
first (ticket 16, row 31): a test chosen before the build is chosen to fail it, one chosen after to pass it.
Cost every session: nothing at start; ASK, 193 bytes, with every prompt; one extra turn when it sends a reply back.
Quality floor (the card's, on cost): at most 5% added. Kill test: no rise in right answers on the headroom task.
Neither is measured: the headroom task does not exist yet (ticket 19, "Before wave 1"), so this piece has no
bench row and is not proven to lift anything.
Seen on real data, 2026-11-24, the seven Claude Code transcripts on the machine that built it (a lead and six
helpers building pieces, none with this hook; Stop judged on each as it stood, outside git): the six helpers had
edited with the Edit or Write tool (7 to 11 files each); five named no falsifier and would have been sent back
once; the one that built this piece wrote `Falsifier: <its selftest>` and ran it, and passes (it had already
edited two other pieces before that line: the hook checks the test was named and run, not that it came first);
the lead had edited nothing since its last prompt, and passes.
Safe to run again.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/decider.py"'
READER = settings_merge.find_piece("memory.recipes") / "recipes.py"


def install(repo: Path) -> Path:
    repo = settings_merge.repo_folder(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(READER, hooks / "recipes.py")
    shutil.copyfile(HERE / "decider.py", hooks / "decider.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")   # its shell-write reader
    hook = lambda: [{"type": "command", "command": HOOK}]  # noqa: E731  one dict a group: each gets its own timeout
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": hook()}], "Stop": [{"hooks": hook()}]})
    return hooks / "decider.py"


def quiet(repo: Path, tool: Path, log: Path) -> list:
    """Caches and ignored files a command leaves are no change; a falsifier from an earlier prompt does not count."""
    bad, git = [], lambda *args: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=repo, capture_output=True)  # noqa: E731
    hook = lambda told: subprocess.run([sys.executable, "-S", "-B", str(tool)], input=json.dumps(dict(told, cwd=str(repo))),  # noqa: E731
                                       capture_output=True, text=True, cwd=repo).stdout
    (repo / ".gitignore").write_text("build/\n", encoding="utf-8")
    git("add", "-A"), git("commit", "-qm", "base")
    hook({"hook_event_name": "UserPromptSubmit", "prompt": "x"})
    for name in ("__pycache__/a.cpython-312.pyc", ".pytest_cache/v/cache/nodeids", "sub/__pycache__/b.pyc", "old.pyc", ".coverage.box", "build/out.txt"):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_bytes(b"x")
    events = [{"type": "user", "message": {"content": "what is 2+2?"}},
              {"type": "assistant", "message": {"content": [{"type": "text", "text": "4"},
               {"type": "tool_use", "id": "t0", "name": "Bash", "input": {"command": "python3 -m pytest -q"}}]}}]
    log.write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
    said = hook({"hook_event_name": "Stop", "transcript_path": str(log)})
    bad += [f"caches and ignored files a command left were taken as a change: {said}"] * bool(said)
    run = {"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "python3 -m pytest -q"}}
    edit = {"type": "tool_use", "id": "t2", "name": "Edit", "input": {"file_path": str(repo / "a.py")}}
    events = [{"type": "user", "message": {"content": "first"}},
              {"type": "assistant", "message": {"content": [{"type": "text", "text": "Falsifier: `python3 -m pytest -q`"}, run]}},
              {"type": "user", "message": {"content": "second"}},
              {"type": "assistant", "message": {"content": [{"type": "text", "text": "done"}, edit, run]}}]
    log.write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
    said = hook({"hook_event_name": "Stop", "transcript_path": str(log)})
    bad += [f"a falsifier named before the last prompt was counted: {said!r}"] * ("named no" not in said)
    events.insert(3, {"type": "user", "message": {"content": "<task-notification>\nFalsifier: `python3 -m pytest -q`\n</task-notification>"}})
    log.write_text("\n".join(map(json.dumps, events)), encoding="utf-8")
    said = hook({"hook_event_name": "Stop", "transcript_path": str(log)})
    bad += [f"a falsifier the session did not write itself was counted: {said!r}"] * ("named no" not in said)
    return bad


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q"], cwd=repo)
    tool = install(repo)
    install(repo)
    wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    bad += ["the hooks are missing or doubled"] * (len(wired["Stop"]) != 1 or len(wired["UserPromptSubmit"]) != 1)
    log = repo.parent / (repo.name + ".jsonl")

    def stop(said: str, calls: list, active: bool = False) -> str:
        blocks = [{"type": "text", "text": said}] + [{"type": "tool_use", "id": f"t{i}", "name": name, "input": given}
                                                     for i, (name, given) in enumerate(calls)]
        log.write_text("\n".join(json.dumps(e) for e in [{"type": "user", "message": {"content": "make the change"}},
                                                         {"type": "assistant", "message": {"content": blocks}}]), encoding="utf-8")
        told = {"hook_event_name": "Stop", "cwd": str(repo), "transcript_path": str(log), "stop_hook_active": active}
        return subprocess.run([sys.executable, "-S", "-B", str(tool)], input=json.dumps(told), capture_output=True,
                              text=True, cwd=repo.parent).stdout       # the event's cwd is the repo, not the hook's own

    def ask(hook: Path = tool, at: Path = repo) -> str:
        return subprocess.run([sys.executable, "-S", "-B", str(hook)], capture_output=True, text=True, cwd=at,
                              input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(at), "prompt": "x"})).stdout

    edit = ("Edit", {"file_path": str(repo / "a.py")})
    run = ("Bash", {"command": "cd sub &&  python -m pytest -q tests/test_a.py"})
    bad += ["the prompt was not asked for a falsifier"] * ("Falsifier: <command>" not in ask())
    with tempfile.TemporaryDirectory() as plain:
        bad += ["a folder git does not hold was not asked for a falsifier"] * ("Falsifier: <command>" not in ask(at=Path(plain)))
    bad += ["run from GithubMaster's own folder, not installed, it asks nothing"] * ("Falsifier: <command>" not in ask(HERE / "decider.py"))
    # as the hook on the PC's console: stdin is cp1252 there, the prompt is UTF-8 bytes, and those of a closing curly quote
    # hold 0x9D, which cp1252 cannot read. Read as text that raised, was swallowed, and the prompt was asked for nothing
    told = json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "prompt": "fix the \u201cparser\u201d"}, ensure_ascii=False)
    pc = subprocess.run([sys.executable, "-S", "-B", str(tool)], input=told.encode("utf-8"), capture_output=True, cwd=repo, timeout=60,
                        env={**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"})
    bad += ["on a cp1252 console a prompt with curly quotes in it was not asked for a falsifier"] * (b"Falsifier: <command>" not in pc.stdout)
    bad += ["an edit with no falsifier was let go"] * ('"block"' not in stop("done", [edit]))
    bad += ["a falsifier named and never run was let go"] * (
        "ran no command" not in stop("Falsifier: `python -m pytest -q tests/test_b.py`", [edit, run])
        or "ran no command" not in stop("Falsifier: run python -m pytest -q tests/test_b.py", [edit, run]))
    bad += ["a falsifier named and run was sent back"] * bool(stop("**Falsifier:** `python -m pytest -q tests/test_a.py`", [edit, run]))
    bad += ["a reply that changed nothing was sent back"] * bool(stop("the answer is 4", [("Bash", {"command": "ls"})]))
    kept = repo / ".git" / "decider-tree"
    bad += ["the tree was not kept beside git's own files"] * (not kept.is_file())
    kept.unlink(missing_ok=True)                                  # a session that began before the piece was installed
    bad += ["an edit with no falsifier, and no tree kept at the prompt, was let go"] * ('"block"' not in stop("done", [edit]))
    bad += ["a session already sent back was sent back again"] * bool(stop("done", [edit], active=True))
    ask()
    (repo / "b.py").write_text("x = 1\n", encoding="utf-8")       # an edit made by shell: no Edit tool in the transcript
    bad += ["a change only the tree shows, with no falsifier, was let go"] * ('"block"' not in stop("done", [("Bash", {"command": "python gen.py"})]))
    ask()
    bad += ["a write read in the shell command (hookkit's reader), with no falsifier, was let go"] * (
        '"block"' not in stop("done", [("Bash", {"command": "echo x > build.log"})]))
    test = ("Bash", {"command": "python -m pytest -q tests/test_a.py"})
    for form in ("Falsifier: `python -m pytest -q tests/test_a.py` (fails if a.py is wrong)",
                 "Falsifier: run `python -m pytest -q tests/test_a.py`", "- Falsifier: `python -m pytest -q tests/test_a.py`",
                 "**Falsifier**: `python -m pytest -q tests/test_a.py`", "Falsifier: run python -m pytest -q tests/test_a.py"):
        bad += [f"a falsifier named and run as {form!r} was sent back"] * bool(stop(form, [edit, test]))
    stamp = settings_merge.LIMITS.get("Stop", settings_merge.LIMIT)
    bad += [f"the Stop hook does not have its own timeout ({stamp})"] * (wired["Stop"][0]["hooks"][0].get("timeout") != stamp
                                                                       or wired["Stop"][0]["hooks"] is wired["UserPromptSubmit"][0]["hooks"])
    gaps = repo / "gaps.md"
    gaps.write_text("gap: docs are stale\ngap: login loses the session | test: test_login | falsifier: break the cookie\n"
                    "not a gap\ngap: cache misses | test: test_cache\ngap: export is slow | falsifier: time it\n", encoding="utf-8")
    queue = subprocess.run([sys.executable, "-S", "-B", str(tool), "--queue", str(gaps)], capture_output=True, text=True, cwd=repo).stdout.splitlines()
    bad += [f"gap queue wrong: {queue}"] * (len(queue) != 4 or [q.split(". ", 1)[1].split(" |")[0] for q in queue] !=
                                          ["login loses the session", "export is slow", "cache misses", "docs are stale"]
                                          or not queue[3].endswith("falsifier: NONE"))
    bad += quiet(repo, tool, log)
    shutil.rmtree(repo, ignore_errors=True)
    log.unlink()
    for item in bad:
        print("  " + item)
    print("LIFT DECIDER FAILED" if bad else "LIFT DECIDER OK (asked at each prompt; no falsifier, or one not run, sent back once)")
    return 1 if bad else 0


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", nargs="?", type=Path)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.repo is None:
        ap.error("a repo is required (or --selftest)")
    install(a.repo)
    print("lift.decider installed")
