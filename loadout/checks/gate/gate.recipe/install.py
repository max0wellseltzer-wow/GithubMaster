"""Install gate.recipe: headless goose that retries until config/checks.txt passes, with the check files sealed.

    python <GithubMaster>/loadout/checks/gate/gate.recipe/install.py <repo>
    python install.py --selftest

Copies gate_recipe.py to <repo>/.ghm/. Then, from the repo:  python .ghm/gate_recipe.py run "<task>"
Adds no hook and no check: nothing runs until it is asked for. Stacks on anything. Safe to run again.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2]))
import settings_merge  # noqa: E402


def install(repo: Path) -> Path:
    to = repo / ".ghm" / "gate_recipe.py"
    to.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "gate_recipe.py", to)
    return to


def selftest() -> int:
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        to = install(repo)
        (repo / "config").mkdir()
        (repo / "config/checks.txt").write_text("git --version\n", encoding="utf-8")
        done = subprocess.run([sys.executable, "-B", str(to), "write", "do it"], cwd=t, capture_output=True, text=True)
        assert done.returncode == 0 and (repo / ".ghm/gate.recipe.json").is_file(), (done.stdout, done.stderr)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    repo = Path(settings_merge.repo_arg(sys.argv[1:], __doc__)).resolve()
    install(repo)
    print('gate.recipe installed: python .ghm/gate_recipe.py run "<task>" (needs goose on PATH)')
