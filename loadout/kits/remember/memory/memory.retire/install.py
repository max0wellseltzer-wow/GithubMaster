"""memory.retire: copies retire.py to <repo>/.claude/hooks/, beside memory.base's memory.py.

    python -B install.py <repo>      adds the script; safe to run twice. Nothing is wired: it runs when someone runs it.
Refused where memory.base is not installed. The script's own selftest is the proof: python -B retire.py --selftest
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    if not (Path(repo) / ".claude" / "hooks" / "memory.py").is_file():
        raise SystemExit("REFUSED: memory.retire needs memory.base installed first, whose notes it reads. Nothing was written.")
    settings_merge.place(HERE, Path(repo), "retire.py")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("memory.retire installed")
