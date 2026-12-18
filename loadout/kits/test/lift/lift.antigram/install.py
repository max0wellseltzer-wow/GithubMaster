"""lift.antigram: a Bash command that matches a past incident's rare-trigram signature gets its one-line lesson.

    python -B install.py <repo>          copies lift_antigram.py and hookkit.py to .claude/hooks/, wires PreToolUse:Bash,
                                         seeds .claude/antigram.tsv (command TAB lesson) from workshop/bench/incidents.txt
    python -B install.py --selftest      the hook's own selftest

Card 068 (test/lift; far parent antigram; workshop/bench/incidents.txt). Seeds one tsv row from each incident line of
want refused or asked whose tool is Bash: its typed command, and "what happened" as the lesson. Rows are added only where the
file lacks them; edit the tsv for the owner's own incidents. Nearest neighbour: deny.* and the ask rules refuse a
command by rule; this one only reminds, by similarity (80% of a rare-trigram signature), and only on a match: no match, no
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


def seed(incidents: Path) -> list:
    """`command<TAB>lesson` for each refused or asked Bash incident in the file (none when it is not there)."""
    if not incidents.is_file():
        return []
    rows = (x.split(" | ") for x in incidents.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#"))
    return [f"{r[3].strip()}\t{r[4].strip()}" for r in rows if len(r) >= 5 and r[0].strip() in ("refused", "asked") and r[2].strip() == "Bash"]


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_antigram.py", {"PreToolUse": "Bash"}, "--hook")
    settings_merge.allow_new(repo, [".claude/antigram.tsv"], "lift.antigram")
    settings_merge.append_lines(Path(repo) / ".claude" / "antigram.tsv", seed(LOADOUT.parent / "workshop" / "bench" / "incidents.txt"),
                                "# command<TAB>lesson, one incident a line; seeded by lift.antigram")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "lift_antigram.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.antigram installed")
