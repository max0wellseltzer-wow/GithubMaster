"""commit.sieve: commits another agent makes are kept only if the repo's checks still pass and none holds a secret.

    python <GithubMaster>/loadout/guards/commit/commit.sieve/install.py <repo>      adds; safe to run twice
    python -B install.py --selftest                                                 proves it on a temp folder

Copies commit_sieve.py and what it judges with (secrets_githook.py, secrets_write.py, syntax_check.py, check_gate.py,
hookkit.py) to .claude/hooks/. It wires no hook and writes no setting: run it by hand around the other agent.
Cost every session: 0 (on demand). Measured: see commit_sieve.py.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

BESIDE = (("kits", "hookkit.py"), ("guards/secrets/secrets.githook", "secrets_githook.py"),
          ("guards/secrets/secrets.write", "secrets_write.py"), ("kits/test/tests/tests.syntax", "syntax_check.py"),
          ("checks/gate/gate.base", "check_gate.py"))


def install(repo: Path) -> None:
    for folder, name in BESIDE:
        settings_merge.place(G / folder, repo, name)
    settings_merge.place(HERE, repo, "commit_sieve.py")


def selftest() -> int:
    import subprocess
    import tempfile
    repo = Path(tempfile.mkdtemp())
    install(repo)
    install(repo)
    hooks = repo / ".claude" / "hooks"
    names = sorted(p.name for p in hooks.iterdir() if p.is_file())
    bad = [f"copied {names}"] * (names != sorted([name for _folder, name in BESIDE] + ["commit_sieve.py"]))
    bad += ["install wrote settings (it must not)"] * (repo / ".claude" / "settings.json").exists()
    for script in (hooks / "commit_sieve.py", HERE / "commit_sieve.py"):      # the installed copy stands alone
        ran = subprocess.run([sys.executable, "-B", str(script), "--selftest"], cwd=repo, capture_output=True, text=True)
        bad += [f"{script}: {(ran.stdout + ran.stderr).strip()[-600:]}"] * (ran.returncode != 0)
    bad += settings_merge.unmade_repo(Path(__file__))
    for item in bad:
        print("  " + item)
    print("commit.sieve FAILED" if bad else "commit.sieve OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("commit.sieve installed")
