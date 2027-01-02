"""After a resume or a compaction, say which unanswered tool calls took effect, looked up on disk.

    python <GithubMaster>/loadout/checks/coroner/coroner.settle/install.py <repo>
    python install.py --selftest

Copies settle.py and hookkit.py to .claude/hooks/ and adds one SessionStart hook for resume and compact. It says
nothing when every call has a result, and each unanswered call is told once. A fresh start is coroner.base's,
whose `cut` lines use the same verdicts. Stacks on coroner.base. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "settle.py", {"SessionStart": "resume|compact"}, "--hook")


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp).resolve() / "repo"
        repo.mkdir()
        install(repo)
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "settle.py"], list(hooks.iterdir())
        cfg = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        groups = json.loads(cfg)["hooks"]["SessionStart"]
        assert [g["matcher"] for g in groups] == ["resume|compact"], groups
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == cfg
        tx = repo / "s.jsonl"           # the copy in the workspace runs on its own
        tx.write_text(json.dumps({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": "a", "name": "Write", "input": {"file_path": "no.py", "content": "x"}}]}}) + "\n",
            encoding="utf-8")
        event = json.dumps({"source": "compact", "transcript_path": str(tx), "cwd": str(repo)})
        got = subprocess.run([sys.executable, "-S", "-B", str(hooks / "settle.py"), "--hook"], input=event,
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert got.returncode == 0 and "not on disk" in got.stdout, (got.stdout, got.stderr)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("coroner.settle installed")
