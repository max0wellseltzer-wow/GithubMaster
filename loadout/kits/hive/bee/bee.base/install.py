"""bee.base: copies hive.py, its bots and hookkit.py to <repo>/.claude/hooks/: small-model workers a session calls.

    python -B install.py <repo>          safe to run twice. Nothing is wired: a bot runs when a session or a person calls it
    python -B install.py <repo> --cue    also tells each session at its start which licensed bots there are (SessionStart)
    python -B install.py <repo> --lab    also copies hive_exam.py and hive_breed.py, to write questions about that repo's
                                         own code and breed and license bots on them there
The script's own selftest is the proof: python -B hive.py --selftest
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path, flags: list | tuple = ()) -> None:
    settings_merge.place(HERE, Path(repo), "hive-bots.json", *["hive_exam.py", "hive_breed.py"] * ("--lab" in flags))
    settings_merge.place(HERE, Path(repo), "hive.py")
    settings_merge.place(next(p for p in HERE.parents if p.name == "kits"), Path(repo), "hookkit.py")
    if "--cue" in flags:
        settings_merge.kit(HERE, Path(repo), "hive.py", {"SessionStart": "startup|clear|compact"}, "cue")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__, ("--cue", "--lab")), sys.argv[2:])
    print("bee.base installed")
