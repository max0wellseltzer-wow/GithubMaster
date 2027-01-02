"""Install proof of voice (claims_voice.py): "I generated `x.wav`" is sent back once when the file is missing, dead, or
too short for the words in x.txt beside it.

    python <GithubMaster>/loadout/checks/claims/claims.voice/install.py <repo>
    python install.py --selftest

Copies claims_voice.py, claims.files' claims_files.py (read, not wired), made.audio's made_audio.py and kits/hookkit.py to .claude/hooks/ and adds a Stop, SubagentStop
and SubagentHandback hook. No tokens unless it blocks, and then once. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parents[1] / "made" / "made.audio", Path(repo), "made_audio.py")
    settings_merge.place(HERE.parent / "claims.files", Path(repo), "claims_files.py")
    settings_merge.kit(HERE, repo, "claims_voice.py", {"Stop": "", "SubagentStop": "", "PreToolUse": "SubagentHandback"})


def selftest() -> int:
    import json
    import subprocess
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        settings = (repo / ".claude" / "settings.json").read_text(encoding="utf-8")
        assert settings.count("hooks/claims_voice.py") == 3, settings
        install(repo)
        assert (repo / ".claude" / "settings.json").read_text(encoding="utf-8") == settings
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["claims_files.py", "claims_voice.py", "hookkit.py", "made_audio.py"]
        # the installed copy, as Claude Code runs it: a missing WAV is sent back
        told = json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": "I generated `n.wav`."}]}})
        (repo / "t.jsonl").write_text(told, encoding="utf-8")
        ran = subprocess.run([sys.executable, "-S", "-B", str(hooks / "claims_voice.py")], capture_output=True, encoding="utf-8",
                             input=json.dumps({"hook_event_name": "Stop", "transcript_path": str(repo / "t.jsonl"), "cwd": t}))
        assert ran.returncode == 0 and "claims.voice" in ran.stdout and "no such file" in ran.stdout, ran
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("claims.voice installed")
