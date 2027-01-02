"""Install graft.mirrorcheck (mirrorcheck.py): does each other agent's hook really stop a bad call here?

    python <GithubMaster>/loadout/checks/graft/graft.mirrorcheck/install.py <repo>
    python install.py --selftest

Copies mirrorcheck.py to <repo>/.ghm/graft/ and prints what it finds. mirror.graft's installer does both itself, so
this is for a repo grafted earlier or wired by hand. No hook, nothing read at session start. Stacks on anything. Safe to
run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
sys.path.insert(1, str(HERE))
import mirrorcheck  # noqa: E402
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    home = repo / ".ghm" / "graft"
    home.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "mirrorcheck.py", home / "mirrorcheck.py")


def selftest() -> int:
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        install(Path(t))
        install(Path(t))
        assert [p.name for p in Path(t).rglob("*.py")] == ["mirrorcheck.py"]
        assert "no other agent's hook" in mirrorcheck.report(Path(t))
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    repo = Path(settings_merge.repo_arg(sys.argv[1:], __doc__)).resolve()
    install(repo)
    print("graft.mirrorcheck installed at .ghm/graft/mirrorcheck.py\n" + mirrorcheck.report(repo))
