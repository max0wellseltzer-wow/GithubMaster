"""Give a repo an immune memory: a shell command like one that went wrong here gets that mistake's lesson as context.

    python <GithubMaster>/loadout/kits/remember/antigram/antigram.base/install.py <repo> [--incidents FILE] [--transcripts DIR]
    python install.py --selftest

Copies antigram.py to .claude/hooks/, builds .claude/hooks/antigram.json from the incidents file (default: the repo's
own .claude/incidents.txt; none there: no signatures, and the hook is silent until `antigram.py add` keeps one) and the
transcripts folder (default: ~/.claude/projects), and adds a PreToolUse hook on Bash and PowerShell and a
UserPromptSubmit one (a prompt that says a command must never run again is told of `add`). The hook adds a line of context on a match; it never refuses a call and never
allows one. No transcripts found: every rarity count is 0, so the signatures are weaker, and the install says so.
Safe to run again: the signatures are rebuilt from the same files.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/antigram.py"'
GHM_INCIDENTS = G.parent / "workshop" / "bench" / "incidents.txt"      # GithubMaster's own mistakes: only with --incidents
DEFAULT_TRANSCRIPTS = Path.home() / ".claude" / "projects"


def install(repo: Path, incidents: Path | None = None, transcripts: Path | None = None) -> dict:
    repo = settings_merge.repo_folder(repo).resolve()
    hooks = repo / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "antigram.py", hooks / "antigram.py")
    sys.path.insert(0, str(HERE))
    import antigram  # noqa: E402
    incidents = Path(incidents or repo / ".claude" / antigram.INCIDENTS)
    transcripts = Path(transcripts or DEFAULT_TRANSCRIPTS)
    info = antigram.build(incidents, transcripts, hooks / "antigram.json")
    settings_merge.merge(repo, {"PreToolUse": [{"matcher": "Bash|PowerShell",
                                                "hooks": [{"type": "command", "command": HOOK}]}],
                                "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})
    if not info["corpus_commands"]:
        print("antigram.base: no transcripts found, so every trigram count is 0 and the signatures are weaker")
    return info


def selftest() -> int:
    """Installed twice into a fresh repo: the hook copied, its signatures built, one PreToolUse entry; the install
    warns when no transcripts were found and only then. Then antigram.py's own selftest."""
    import contextlib
    import io
    import json
    import os
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "inc.txt").write_text("asked | project | Bash | git commit -m probe | committed unasked\n", encoding="utf-8")
        (root / "t").mkdir()
        (root / "t" / "a.jsonl").write_text(json.dumps({"message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": "git status"}}]}}), encoding="utf-8")
        (root / "repo").mkdir()
        for transcripts, warned in ((root / "none", True), (root / "t", False)):
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                info = install(root / "repo", root / "inc.txt", transcripts)
            bad += [f"with transcripts at {transcripts.name}, the no-transcripts warning was {'missing' if warned else 'given'}"] * (
                ("no transcripts found" in said.getvalue()) != warned)
            bad += [f"install counted {info}"] * ((info["signatures"], info["corpus_commands"]) != (1, 0 if warned else 1))
        sys.path.insert(0, str(HERE))
        import antigram  # noqa: E402
        # transcripts by default: ~/.claude/projects of a made-up home, never the user's live (growing, shrinking) one
        home = root / "home"
        (home / ".claude" / "projects" / "p").mkdir(parents=True)
        (home / ".claude" / "projects" / "p" / "s.jsonl").write_text("\n".join(json.dumps({"message": {"content": [
            {"type": "tool_use", "name": "Bash", "input": {"command": c}}]}}) for c in ("git status", "ls src")), encoding="utf-8")
        (root / "repo2").mkdir()
        env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}
        run = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(root / "repo2"), "--incidents",
                              str(root / "inc.txt")], capture_output=True, text=True, timeout=60, env=env)
        bad += [f"the default transcripts were not ~/.claude/projects: {run.stdout.strip()!r} {run.stderr.strip()[-200:]!r}"] * (
            run.returncode != 0 or "rarity counted over 2 commands" not in run.stdout)
        if GHM_INCIDENTS.is_file():                                    # GithubMaster's own list, when it is given
            with contextlib.redirect_stdout(io.StringIO()):
                mine = install(root / "repo", GHM_INCIDENTS, root / "t")
            bad += ["--incidents did not read GithubMaster's list"] * (
                mine["shell_incidents"] != len(antigram.read_incidents(GHM_INCIDENTS)[0]) or not mine["shell_incidents"])
        with contextlib.redirect_stdout(io.StringIO()):
            fresh = install(root / "repo2", None, root / "t")
            (root / "repo2" / ".claude" / "incidents.txt").write_text("told | project | Bash | make wipe | lost the data\n", encoding="utf-8")
            own = install(root / "repo2", None, root / "t")
        bad += [f"a new project started with {fresh['signatures']} mistakes that are not its own"] * (fresh["signatures"] != 0)
        bad += [f"the project's own incidents.txt gave {own['signatures']} signatures"] * (own["signatures"] != 1)
        hooks = root / "repo" / ".claude" / "hooks"
        bad += ["antigram.py was not copied"] * ((hooks / "antigram.py").read_bytes() != (HERE / "antigram.py").read_bytes())
        bad += ["antigram.json was not built beside the hook"] * (not (hooks / "antigram.json").is_file())
        pre = json.loads((root / "repo" / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
        bad += [f"PreToolUse is not one Bash|PowerShell entry after two installs: {pre}"] * (
            len(pre) != 1 or pre[0]["matcher"] != "Bash|PowerShell" or "antigram.py" not in pre[0]["hooks"][0]["command"])
    for line in bad:
        print("  " + line)
    print("ANTIGRAM INSTALL FAILED" if bad else "ANTIGRAM INSTALL OK")
    own = subprocess.run([sys.executable, "-S", "-B", str(HERE / "antigram.py"), "--selftest"])
    return 1 if bad else own.returncode


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    args = sys.argv[1:]
    if not args:
        sys.exit("usage: python -B install.py <repo> [--incidents <file>] [--transcripts <folder>]   (or --selftest)\nnext: pass the workspace folder to install into.")
    opt = lambda name: Path(args[args.index(name) + 1]) if name in args else None  # noqa: E731
    result = install(Path(args[0]), opt("--incidents"), opt("--transcripts"))
    print(f"antigram.base installed: {result['signatures']} signatures from {result['shell_incidents']} shell incidents "
          f"({result['other_incidents']} not shell), rarity counted over {result['corpus_commands']} commands")
