"""Install skill.twin (skill_twin.py): a new SKILL.md whose body repeats a skill already here is refused.

    python <GithubMaster>/loadout/guards/skill/skill.twin/install.py <repo>
    python install.py --selftest

Copies skill_twin.py and kits/hookkit.py to .claude/hooks/ and adds it as a PreToolUse hook on Write. One process per
Write; it reads other skills only when the file written is a new SKILL.md; no tokens unless it refuses. Safe to run
again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "skill_twin.py", {"PreToolUse": "Write"})


def selftest() -> int:
    import json
    import tempfile
    want = [".claude/hooks/hookkit.py", ".claude/hooks/skill_twin.py", ".claude/settings.json"]
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)

        def tree() -> dict:
            return {p.relative_to(repo).as_posix(): p.read_bytes() for p in sorted(repo.rglob("*")) if p.is_file()}
        install(repo)
        made = tree()
        assert sorted(made) == want, sorted(made)
        assert made[".claude/hooks/skill_twin.py"] == (HERE / "skill_twin.py").read_bytes()
        hooks = json.loads(made[".claude/settings.json"])["hooks"]
        assert "skill_twin.py" in json.dumps(hooks["PreToolUse"]), hooks
        install(repo)
        assert tree() == made, "a second run changed something"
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
    print("skill.twin installed")
