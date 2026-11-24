"""The decider first: a session names the cheapest test that could prove its change wrong, and runs it before "done".

    python <GithubMaster>/loadout/kits/lift/lift.decider/install.py <repo>
    python install.py --selftest

Copies decider.py, and memory.recipes' recipes.py as its transcript reader (not wired: memory.recipes' own hooks are
not added), to <repo>/.claude/hooks/, and wires decider.py as a UserPromptSubmit and a Stop hook. Each prompt gets two
lines asking for `Falsifier: <command>` before a change; at the reply's end a session that changed files is sent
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
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/decider.py"'
READER = G / "kits" / "memory" / "memory.recipes" / "recipes.py"


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(READER, hooks / "recipes.py")
    shutil.copyfile(HERE / "decider.py", hooks / "decider.py")
    hook = [{"type": "command", "command": HOOK}]
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": hook}], "Stop": [{"hooks": hook}]})
    return hooks / "decider.py"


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
                              text=True, cwd=repo).stdout

    def ask() -> str:
        return subprocess.run([sys.executable, "-S", "-B", str(tool)], capture_output=True, text=True, cwd=repo,
                              input=json.dumps({"hook_event_name": "UserPromptSubmit", "cwd": str(repo), "prompt": "x"})).stdout

    edit = ("Edit", {"file_path": str(repo / "a.py")})
    run = ("Bash", {"command": "cd sub &&  python -m pytest -q tests/test_a.py"})
    bad += ["the prompt was not asked for a falsifier"] * ("Falsifier: <command>" not in ask())
    bad += ["an edit with no falsifier was let go"] * ('"block"' not in stop("done", [edit]))
    bad += ["a falsifier named and never run was let go"] * (
        "ran no command" not in stop("Falsifier: `python -m pytest -q tests/test_b.py`", [edit, run]))
    bad += ["a falsifier named and run was sent back"] * bool(stop("**Falsifier:** `python -m pytest -q tests/test_a.py`", [edit, run]))
    bad += ["a reply that changed nothing was sent back"] * bool(stop("the answer is 4", [("Bash", {"command": "ls"})]))
    bad += ["a session already sent back was sent back again"] * bool(stop("done", [edit], active=True))
    ask()
    (repo / "b.py").write_text("x = 1\n", encoding="utf-8")       # an edit made by shell: no Edit tool in the transcript
    bad += ["a change made by shell, with no falsifier, was let go"] * ('"block"' not in stop("done", [("Bash", {"command": "echo x > b.py"})]))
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
