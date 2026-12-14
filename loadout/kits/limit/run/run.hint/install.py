"""run.hint: when Max asks a one-line lookup question, the session is told run.lean's leanp can answer it cheaply.

    python <GithubMaster>/loadout/kits/limit/run/run.hint/install.py <repo>
    python install.py --selftest

Puts leanp in the workspace first (run.lean's own install, so there is one leanp: .claude/bin/leanp.py), then
copies leanp_suggest.py to <repo>/.claude/hooks/ and wires it as a UserPromptSubmit hook. Hooks are merged
with the repo's own; safe to run again.

Cost every session: nothing at start. Per prompt: one hook run (no model call); on a lookup, about 330 bytes
of context. A leanp question itself is one separate haiku session (about $0.002 for a trivial one).
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/leanp_suggest.py"'
LEAN = HERE.parent / "run.lean" / "install.py"


def install(repo: Path) -> None:
    repo = Path(repo).resolve()
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    settings_merge.piece(LEAN).install(repo)
    settings_merge.place(HERE, repo, "leanp_suggest.py")
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    bad, repo = [], Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    wired = [h for g in settings["hooks"].get("UserPromptSubmit", []) for h in g["hooks"] if h["command"] == HOOK]
    bad += ["the hook is not wired exactly once"] * (len(wired) != 1)
    bad += ["run.lean's leanp was not put in .claude/bin"] * (not (repo / ".claude" / "bin" / "leanp.py").is_file())
    hook = repo / ".claude" / "hooks" / "leanp_suggest.py"

    def said(prompt: str) -> str:
        done = subprocess.run([sys.executable, "-S", "-B", str(hook)], input=json.dumps({"prompt": prompt}),
                              capture_output=True, text=True)
        bad.extend(["the hook crashed"] * (done.returncode != 0))
        return done.stdout.strip()

    bad += ["a lookup was not told"] * ("leanp tip" not in said("where is LIMIT set?"))
    bad += ["a change was told"] * bool(said("fix the gate"))
    done = subprocess.run([sys.executable, "-S", "-B", str(HERE / "leanp_suggest.py"), "--selftest"], capture_output=True, text=True)
    bad += [f"leanp_suggest.py --selftest failed: {done.stdout.strip()}"] * (done.returncode != 0)
    try:
        install(repo / "not-there")
        bad.append("a folder that is not there was not refused")
    except SystemExit:
        pass
    bad += settings_merge.unmade_repo(Path(__file__))
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("RUN HINT FAILED" if bad else "RUN HINT OK (leanp placed by run.lean, 1 hook wired once)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    repo = settings_merge.repo_arg(sys.argv[1:], __doc__)
    install(repo)
    print(f"run.hint installed in {repo.resolve()}")
