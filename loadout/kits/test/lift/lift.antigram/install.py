"""lift.antigram: a Bash command that matches a past incident's rare-trigram signature gets its one-line lesson.

    python -B install.py <repo>          copies lift_antigram.py and hookkit.py to .claude/hooks/, wires PreToolUse:Bash,
                                         makes .claude/antigram.tsv (command TAB lesson) with one example, commented out
    python -B install.py --selftest      the hook's own selftest

Card 068 (test/lift; far parent antigram). The list starts empty and holds this project's own incidents: after a command
did harm here, add a line with the command and what it did. (Until 2026-12-24 it was seeded from GithubMaster's own
workshop/bench/incidents.txt, so every git commit was answered with another project's story.) Nearest neighbour: deny.* and the ask rules refuse a
command by rule; this one only reminds, by similarity (80% of a rare-trigram signature), once a session, and only on a match: no match, no
tokens. A signature that never fires in GHM_ANTIGRAM_N sessions (50) is dropped. Registers .claude/antigram.tsv as an
allowed new file. Cost every session: 0 at start; one hook run a Bash call (reads the tsv, a few milliseconds).
Measured: not measured (the card's floor, no match on 200 ordinary commands, and its kill test, --incidents replayed,
have not been run).
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOADOUT = next(p for p in HERE.parents if p.name == "loadout")
sys.path.insert(0, str(LOADOUT))
import settings_merge  # noqa: E402


EXAMPLE = "# alembic upgrade head\tIt ran every migration at once on the live copy (2026-12-01): go one step at a time with +1."


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_antigram.py", {"PreToolUse": "Bash"}, "--hook")
    settings_merge.allow_new(repo, [".claude/antigram.tsv"], "lift.antigram")
    settings_merge.append_lines(Path(repo) / ".claude" / "antigram.tsv", [EXAMPLE],
                                "# command<TAB>lesson: one line for each command that did harm in this project")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "lift_antigram.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.antigram installed")
