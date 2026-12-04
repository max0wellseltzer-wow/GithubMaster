"""At every Stop, push all work that exists only on this machine to hidden refs/backup/<session>/ refs, and name what could not be.

    python <GithubMaster>/loadout/kits/remember/unsaved/unsaved.push/install.py <repo>
    python install.py --selftest

Why: Max said it three times at the end of sessions: "make sure literally all our work is saved" (2026-11-24),
"just make sure all work from this session got completed" (2026-11-28) and "make sure we don't lose any of our work"
(2026-11-30). The remember kits kept work only on the machine (savepoint, undo, shutdown.stub in the git folder);
memory.cloud named only the memory folders. A cloud container that is reclaimed takes the rest with it.
Copies unsaved_push.py and kits/hookkit.py to .claude/hooks/ and wires it at Stop and SessionEnd. What it pushes,
where, what it names and when it stays silent: unsaved_push.py's docstring. Max chose (2026-12-03): push to hidden
refs, skip secrets, a line for what is left; the send-back is its own stackable (unsaved.push+ask).
Cost every session: nothing at start, nothing per tool call, 0 model tokens. At each Stop and at SessionEnd a few git
commands per repo, worktree and branch, and one push per repo only when its set changed: 8.4 s for 13 repos beside
each other in a cloud session (2026-12-03, once). Measured: no bench row. Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

SCRIPT = "unsaved_push.py"


def install(repo: Path, ask: bool = False) -> None:
    repo = Path(repo).resolve()
    settings_merge.kit(HERE, repo, SCRIPT, {"Stop": ""}, "--stop")
    settings_merge.kit(HERE, repo, SCRIPT, {"SessionEnd": ""}, "--end")
    if ask:
        settings_merge.kit(HERE, repo, SCRIPT, {"Stop": ""}, "--ask")


def selftest() -> int:
    import json
    import shutil
    import subprocess
    import tempfile
    repo = Path(tempfile.mkdtemp(prefix="unsaved-install-"))
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    lines = {event: [h["command"] for g in groups for h in g["hooks"] if SCRIPT in h["command"]] for event, groups in hooks.items()}
    bad = [f"not one Stop line: {lines.get('Stop')}"] * (len(lines.get("Stop", [])) != 1)
    bad += [f"not one SessionEnd line: {lines.get('SessionEnd')}"] * (len(lines.get("SessionEnd", [])) != 1)
    bad += ["the hook was not copied"] * (not (repo / ".claude" / "hooks" / SCRIPT).is_file())
    install(repo, ask=True)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    stop = sorted(h["command"].rsplit(" ", 1)[-1] for g in hooks.get("Stop", []) for h in g["hooks"] if SCRIPT in h["command"])
    bad += [f"+ask did not add one --ask line beside --stop: {stop}"] * (stop != ["--ask", "--stop"])
    shutil.rmtree(repo, ignore_errors=True)
    proof = subprocess.run([sys.executable, "-S", "-B", str(HERE / SCRIPT), "--selftest"], capture_output=True, text=True)
    bad += [f"the hook's selftest: {proof.stdout.strip()[-300:]}"] * (proof.returncode != 0)
    for item in bad:
        print("  " + item)
    print("unsaved.push install FAILED" if bad else "unsaved.push install OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2 or sys.argv[1].startswith("-"):
        sys.exit("usage: install.py <repo>")
    install(Path(sys.argv[1]))
    print("unsaved.push installed")
