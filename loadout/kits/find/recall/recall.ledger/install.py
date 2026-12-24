"""After a compaction or a /clear, tell the session which files it already read and edited, so it does not pay to learn them again.

    python <GithubMaster>/loadout/kits/find/recall/recall.ledger/install.py <repo> [--edits] [--claims]
    python install.py --selftest

Copies read_ledger.py and kits/hookkit.py to .claude/hooks/ and adds it as a PostToolUse hook on Read, Bash, PowerShell, Edit, Write and
MultiEdit, and as a SessionStart hook (it speaks only for source compact, clear or resume). The ledger lives in
.claude/ledger/, one file a session; the hook lists it once in the clone's own .git/info/exclude (no .gitignore
line, so it runs from a plugin too). Why: REPAY (ticket 25), what a session pays again after it
forgets; in ticket 20's long task the sessions printed 853 files through the shell and read 212 with Read, and a
compaction keeps only a summary of them. nearest: packet.state (a state packet of git, tests and open lines, written
by code at Stop and PreCompact); delta: the reads, file by file with their ranges, which no packet holds. nearest:
compact.base (what the summary must keep, and the uncommitted files); delta: what was read, not only what changed.
Cost every session: nothing at a fresh start; one hook process after each read or edit; after a compaction at most
40 lines; with --edits, only the files edited since the last compaction, at most 10 (read_ledger.py says why).
--claims adds a UserPromptSubmit hook (one process a prompt) that shows the last failed claim matching the prompt (from receipts.recall, folded 2026-12-18).
Stacks on anything. Safe to run again. Measured (ticket 26, a task compacting 5-9 times): COSTS, +35% median on lean-long; what it gives back fills
the context, so the next compaction comes sooner. A stackable, in no preset.
"""

import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/read_ledger.py"'


def install(repo: Path, edits: bool = False, claims: bool = False) -> None:
    """Installed again with the other mode, the SessionStart hook is swapped, not doubled."""
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks" / "read_ledger.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "read_ledger.py", dest)
    settings_merge.place(G / "kits", repo, "hookkit.py")     # the hook keeps its state out of git with it
    start, other = (HOOK + " --edits", HOOK) if edits else (HOOK, HOOK + " --edits")
    target = repo / ".claude" / "settings.json"
    if target.is_file():                                       # drop the other mode's start hook, if an earlier run left it
        settings = json.loads(target.read_text(encoding="utf-8-sig"))
        groups = settings.get("hooks", {}).get("SessionStart", [])
        for group in groups:
            group["hooks"] = [h for h in group.get("hooks", []) if h.get("command") != other]
        if groups:
            settings["hooks"]["SessionStart"] = [g for g in groups if g.get("hooks")]
            settings_merge.save(target, settings)
    wanted = {
        "PostToolUse": [{"matcher": "Read|Bash|PowerShell|Edit|Write|MultiEdit", "hooks": [{"type": "command", "command": HOOK}]}],
        "SessionStart": [{"hooks": [{"type": "command", "command": start}]}]}
    if claims:    # one hook run a prompt, silent unless a failed claim matches
        wanted["UserPromptSubmit"] = [{"hooks": [{"type": "command", "command": HOOK + " --claims"}]}]
    settings_merge.merge(repo, wanted)


def selftest() -> int:
    import subprocess
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    subprocess.run(["git", "init", "-q", str(repo)], capture_output=True)
    install(repo)
    install(repo)
    hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    bad += ["installed twice, a hook is there twice"] * (len(hooks["PostToolUse"]) != 1 or len(hooks["SessionStart"]) != 1)
    script = repo / ".claude" / "hooks" / "read_ledger.py"
    run = lambda event: subprocess.run([sys.executable, "-S", "-B", str(script)], input=json.dumps(event),  # noqa: E731
                                       capture_output=True, text=True, encoding="utf-8").stdout
    run({"hook_event_name": "PostToolUse", "session_id": "s", "tool_name": "Read", "tool_input": {"file_path": "x.py"}})
    bad += ["a fresh start was told something"] * (run({"hook_event_name": "SessionStart", "source": "startup", "session_id": "s"}) != "")
    said = run({"hook_event_name": "SessionStart", "source": "compact", "session_id": "s"})
    bad += ["after a compaction the read was not given back"] * ("x.py: read whole" not in said)
    status = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=repo, capture_output=True,
                            text=True).stdout
    bad += [f"the ledger is not kept out of git: {status!r}"] * (".claude/ledger" in status)
    bad += ["the installer wrote a .gitignore"] * (repo / ".gitignore").exists()
    install(repo, claims=True)
    asks = [h["command"] for g in json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8-sig"))["hooks"]["UserPromptSubmit"]
            for h in g["hooks"]]
    bad += [f"--claims left prompt hooks {asks}"] * (asks != [HOOK + " --claims"])
    install(repo, edits=True)
    starts = [h["command"] for g in json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["SessionStart"]
              for h in g["hooks"]]
    bad += [f"--edits left start hooks {starts}"] * (starts != [HOOK + " --edits"])
    bad += ["the hook script's own test fails"] * subprocess.run(
        [sys.executable, "-S", "-B", str(HERE / "read_ledger.py"), "--selftest"], capture_output=True).returncode
    bad += settings_merge.unmade_repo(Path(__file__))    # no repo, a flag or no folder: refused, nothing written
    for item in bad:
        print("  " + item)
    print("RECALL LEDGER FAILED" if bad else "RECALL LEDGER OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__), edits="--edits" in sys.argv[2:], claims="--claims" in sys.argv[2:])
    print("recall.ledger installed" + (" (--edits)" if "--edits" in sys.argv[2:] else "") + (" (--claims)" if "--claims" in sys.argv[2:] else ""))
