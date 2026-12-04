"""Install rule_guard.py: sessions cannot write a CLAUDE.md-type file; protected files reported at Stop.

    python <GithubMaster>/loadout/guards/rules/rules.base/install.py <repo>
    python install.py --selftest

Stacks on anything. Safe to run again.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "loadout")))   # loadout/, at any depth
import settings_merge  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import rule_guard  # noqa: E402


def selftest() -> int:
    """Installed into a throwaway git repo: rule_guard.py copied, its three hooks written once, a second install
    changes nothing; the installed hook refuses a Write to CLAUDE.md and says nothing on a Write to README.md."""
    import json
    import subprocess
    import tempfile

    bad = []
    tree = lambda repo: {p.relative_to(repo).as_posix(): p.read_bytes() for p in repo.rglob("*")
                         if p.is_file() and ".git" not in p.relative_to(repo).parts}
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        repo = Path(tmp) / "repo"
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        rule_guard.install(repo)
        copied = repo / rule_guard.SELF
        bad += ["rule_guard.py was not copied"] * (not copied.is_file() or copied.read_bytes() != Path(rule_guard.__file__).read_bytes())
        hooks = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8")).get("hooks", {})
        for event in ("SessionStart", "PreToolUse", "Stop"):
            bad += [f"{event} does not have the guard's hook once"] * (json.dumps(hooks.get(event, [])).count("rule_guard.py") != 1)
        before = tree(repo)
        rule_guard.install(repo)
        bad += ["a second install changed the workspace"] * (tree(repo) != before)

        def ask(name: str) -> str:
            event = {"tool_name": "Write", "tool_input": {"file_path": str(repo / name), "content": "x"}, "cwd": str(repo)}
            return subprocess.run([sys.executable, "-S", "-B", str(copied)], input=json.dumps(event), capture_output=True,
                                  text=True, encoding="utf-8", cwd=repo).stdout
        bad += ["the installed hook let a session write CLAUDE.md"] * ('"deny"' not in ask("CLAUDE.md"))
        bad += ["the installed hook spoke on a Write to README.md"] * bool(ask("README.md").strip())
    for item in bad:
        print("  " + item)
    print("RULES.BASE FAILED" if bad else "RULES.BASE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    rule_guard.install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("rules.base installed")
