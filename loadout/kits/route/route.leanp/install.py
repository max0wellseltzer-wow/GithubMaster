"""route.leanp: put leanp (cheap one-line answers from separate sessions) in a workspace, and a hook that
suggests it when Max asks a one-line lookup.

    python <GithubMaster>/loadout/kits/route/route.leanp/install.py <repo>
    python install.py --selftest

Copies leanp.py and leanp_suggest.py to <repo>/.claude/hooks/ and wires leanp_suggest.py as a UserPromptSubmit
hook. Hooks are merged with the repo's own; safe to run again.

Cost every session: nothing at start. Per prompt: one hook run (no model call); on a lookup, about 330 bytes
of context. A leanp question itself costs one separate haiku session (about $0.002 for a trivial one).
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = HERE.parents[2]
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/leanp_suggest.py"'


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    settings_merge.place(HERE, repo, "leanp_suggest.py", "leanp.py")
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    wired = [h for g in settings["hooks"].get("UserPromptSubmit", []) for h in g["hooks"] if h["command"] == HOOK]
    bad += ["the hook is not wired exactly once"] * (len(wired) != 1)
    hook = repo / ".claude" / "hooks" / "leanp_suggest.py"
    bad += ["leanp.py was not copied"] * (not (repo / ".claude" / "hooks" / "leanp.py").is_file())

    def said(prompt: str) -> str:
        done = subprocess.run([sys.executable, "-S", "-B", str(hook)], input=json.dumps({"prompt": prompt}),
                              capture_output=True, text=True)
        bad.extend(["the hook crashed"] * (done.returncode != 0))
        return done.stdout.strip()

    bad += ["a lookup was not told"] * ("leanp tip" not in said("where is LIMIT set?"))
    bad += ["a change was told"] * bool(said("fix the gate"))
    for module in ("leanp.py", "leanp_suggest.py"):
        done = subprocess.run([sys.executable, "-S", "-B", str(HERE / module), "--selftest"], capture_output=True, text=True)
        bad += [f"{module} --selftest failed: {done.stdout.strip()}"] * (done.returncode != 0)
    try:
        install(repo / "not-there")
        bad.append("a folder that is not there was not refused")
    except SystemExit:
        pass
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("ROUTE LEANP FAILED" if bad else "ROUTE LEANP OK (2 files placed, 1 hook wired once)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    install(Path(sys.argv[1]))
    print(f"route.leanp installed in {Path(sys.argv[1]).resolve()}")
