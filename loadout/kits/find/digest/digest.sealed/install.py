"""Install sealed_digest.py: packs a folder into one text digest with secret files and keys left out and named.

    python <GithubMaster>/loadout/kits/find/digest/digest.sealed/install.py <repo>
    python install.py --selftest

Copies sealed_digest.py, secrets_write.py (it names the key shapes) and hookkit.py to .claude/hooks/. Run it on
demand: python -S -B .claude/hooks/sealed_digest.py . -o digest.txt. No hook, no tokens. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3]))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE, repo, "sealed_digest.py")
    settings_merge.place(settings_merge.LOADOUT / "guards" / "secrets" / "secrets.write", repo, "secrets_write.py")
    settings_merge.place(settings_merge.LOADOUT / "kits", repo, "hookkit.py")


def selftest() -> int:
    import subprocess
    import tempfile
    want = [".claude/hooks/hookkit.py", ".claude/hooks/sealed_digest.py", ".claude/hooks/secrets_write.py"]
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        def tree() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
        install(repo)
        made = tree()
        assert sorted(made) == want, sorted(made)
        install(repo)
        assert tree() == made, "a second run changed something"
        ran = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "sealed_digest.py"), str(repo)],
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert ran.returncode == 0 and "Files packed:" in ran.stdout, ran.stderr
        try:
            install(repo / "ghost-dir")
        except SystemExit as stop:
            assert str(stop.code).startswith("REFUSED"), stop.code
        else:
            raise AssertionError("a path that is no folder was not refused")
        assert not (repo / "ghost-dir").exists()
    print("selftest ok")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("digest.sealed installed")
