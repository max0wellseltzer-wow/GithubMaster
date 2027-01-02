"""Give a repo rewrite.facts: a check that a shortened memory file or note still holds its facts.

    python <GithubMaster>/loadout/checks/rewrite/rewrite.facts/install.py <repo>
    python install.py --selftest

Copies rewrite_facts.py, and secrets.write's secrets_write.py and kits/hookkit.py which it reads the key kinds from, to
.claude/hooks/. Wires no hook and costs no tokens: it is run after a rewrite (`python -S -B .claude/hooks/rewrite_facts.py
--git CLAUDE.md`). Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    for folder, name in ((HERE, "rewrite_facts.py"), (G / "guards" / "secrets" / "secrets.write", "secrets_write.py"),
                         (G / "kits", "hookkit.py")):
        settings_merge.place(folder, repo, name)


def selftest() -> int:
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        try:
            install(Path(tmp) / "ghost")
        except SystemExit as e:
            assert str(e).startswith("REFUSED"), e
        else:
            raise AssertionError("a path that is no folder was not refused")
        repo = Path(tmp) / "repo"
        repo.mkdir()
        install(repo)
        install(repo)                                                   # again: the same three files
        hooks = repo / ".claude" / "hooks"
        assert sorted(p.name for p in hooks.iterdir()) == ["hookkit.py", "rewrite_facts.py", "secrets_write.py"]
        (repo / "a.md").write_text("Never push on Friday.\n", encoding="utf-8")
        (repo / "b.md").write_text("Push on Friday.\n", encoding="utf-8")
        got = subprocess.run([sys.executable, "-S", "-B", str(hooks / "rewrite_facts.py"), "a.md", "b.md"], cwd=repo,
                             capture_output=True, text=True, encoding="utf-8")
        assert got.returncode == 1 and '"not"' in got.stdout, (got.returncode, got.stdout, got.stderr)
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rewrite.facts installed")
