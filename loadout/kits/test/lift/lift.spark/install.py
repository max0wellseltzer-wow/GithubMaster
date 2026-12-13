"""lift.spark: the five SPARK standing behaviours in the cached start, text only.

    python -B install.py <repo>          copies lift_spark.py, spark.md and hookkit.py to .claude/hooks/, wires SessionStart
    python -B install.py --selftest      the hook's own selftest

Card 064 (test/lift; the harness start/spark.md, v0.1). spark.md here is that harness's text from its first rule's
banner on (the front matter left out), 1,850 bytes by `wc -c`: every number computed or cited, graded claims, the cheapest
independent check, a last pass over the draft, no process talk. Its header gives a pilot result (+14 over control
for a 3 KB file); that number is the harness's own and is not checked here. Nearest neighbour: the SessionStart rules of
caveman.core (a reply style); this one is claims discipline. Cost every session: its 1,850 bytes at each startup, /clear and
compaction (about 460 tokens by the 4-bytes-a-token rule of thumb, not counted). Measured: not measured.
"""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "lift_spark.py", {"SessionStart": "startup|clear|compact"}, "--hook")
    settings_merge.place(HERE, repo, "spark.md")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(subprocess.call([sys.executable, "-B", str(HERE / "lift_spark.py"), "--selftest"]))
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("lift.spark installed")
