"""Install the audio gate (made_audio.py): says whether a sound file that was produced holds sound.

    python <GithubMaster>/loadout/checks/made/made.audio/install.py <repo>
    python install.py --selftest

Copies made_audio.py to <repo>/.claude/hooks/. Adds nothing to settings: the script is run on demand. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, Path(repo), "made_audio.py")


def selftest() -> int:
    import tempfile

    with tempfile.TemporaryDirectory() as t:
        install(Path(t))
        install(Path(t))
        copied = Path(t) / ".claude" / "hooks" / "made_audio.py"
        assert copied.read_bytes() == (HERE / "made_audio.py").read_bytes()
        assert not (Path(t) / ".claude" / "settings.json").exists()
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("made.audio installed")
