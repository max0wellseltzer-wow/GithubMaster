"""startproof: the selftest of a piece that is one SessionStart line of GithubMaster's own (settings_merge.start_hook).

    import startproof
    return startproof.proof(G / "pharmacistGHM.py", "the words it must say", trouble)

Beside settings_merge and not in it: that file is part of the locked core (loadout/core.seal), and this is only a test's.
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
import sys
from pathlib import Path


def proof(program: Path, want: str, trouble) -> int:
    """`trouble(repo, home, env)` plants what the tool exists to
    report; the installed line, run as a session start runs it, must then say `want`, and say nothing before. Installed
    twice, it stands once. An empty home, so nothing of this PC is read or written. Then the tool's own selftest."""
    import tempfile
    installer = Path(sys.modules["__main__"].__file__).resolve()
    name, bad = installer.parent.name, []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo, home = Path(tmp).resolve() / "repo", Path(tmp).resolve() / "home"
        repo.mkdir()
        home.mkdir()
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        env.update(HOME=str(home), USERPROFILE=str(home), CLAUDE_PROJECT_DIR=str(repo))
        git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
        plain = {**env, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}      # no line-end or signing rule of this PC
        subprocess.run([*git, "init", "-q", "-b", "main"], check=True, env=plain)
        for _ in range(2):
            subprocess.run([sys.executable, "-B", str(installer), str(repo)], check=True, capture_output=True, env=env)
        subprocess.run([*git, "add", "-A"], check=True, capture_output=True, env=plain)
        subprocess.run([*git, "commit", "-qm", "x"], check=True, capture_output=True, env=plain)
        groups = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"].get("SessionStart", [])
        lines = [hook["command"] for group in groups for hook in group["hooks"]]
        bad += [f"installed twice, SessionStart holds {lines}"] * (len(lines) != 1)

        def said() -> str:
            words = [word.replace("$CLAUDE_PROJECT_DIR", str(repo)) for word in shlex.split(lines[0])] if lines else ["python", "-c", ""]
            return subprocess.run([sys.executable, *words[1:]], cwd=repo, env=env, capture_output=True, text=True, encoding="utf-8",
                                  errors="replace", timeout=120, input=json.dumps({"hook_event_name": "SessionStart", "source": "startup",
                                                                                   "session_id": "now", "cwd": str(repo)})).stdout
        quiet = said()
        bad += [f"it spoke in a repo with no trouble: {quiet[:200]!r}"] * bool(quiet.strip())
        trouble(repo, home, env)
        loud = said()
        bad += [f"it did not say {want!r} over planted trouble, but {loud[:200]!r}"] * (want not in loud)
    print("\n".join([*(f"  {item}" for item in bad), f"{name} install {'FAILED' if bad else 'OK'}"]))
    return 1 if bad else subprocess.run([sys.executable, "-B", str(program), "--selftest"]).returncode
