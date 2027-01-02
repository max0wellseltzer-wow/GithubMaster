"""recall.route: a question an exact repo command can answer gets that command's result, with no model asked.

    python <GithubMaster>/loadout/kits/find/recall/recall.route/install.py <repo>
    python install.py --selftest

Copies route.py and kits/hookkit.py to .claude/hooks/ and wires route.py on UserPromptSubmit. How many, list every,
who calls, where is it defined and what changed in a path are answered from git over every file, with the command
named; everything else is silent. Stacks on recall.focus, which gives memory passages and cannot count or list all.
Cost every session: 0 bytes at start, one python -S run a prompt; tokens only when a rule fires. Safe to run again.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402

EVENTS = {"UserPromptSubmit": ""}


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "route.py", EVENTS, "--hook")


def selftest() -> int:
    import json
    import os
    import subprocess
    import tempfile
    sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout") / "kits"))
    import hookkit
    sys.path.insert(0, str(HERE))
    import route as r
    bad, repo = [], hookkit.sandbox()
    (repo / "pkg").mkdir()
    (repo / "pkg" / "a.py").write_text("def load_rules(x):\n    return x\n", encoding="utf-8")
    for i in range(40):
        (repo / "pkg" / f"u{i:02}.py").write_text(f"from a import load_rules\nload_rules({i})\n", encoding="utf-8")
    (repo / ".env").write_text("load_rules=1\n", encoding="utf-8")
    hookkit.git(repo, "add", "pkg")
    hookkit.git(repo, "commit", "-qm", "rules loader")

    (repo / "kept").mkdir()      # tracked, yet matched by an ignore rule: `git grep --untracked` alone skips it
    (repo / "kept" / "k.py").write_text("load_rules(99)\n", encoding="utf-8")
    hookkit.git(repo, "add", "kept")
    (repo / ".gitignore").write_text("kept/\n", encoding="utf-8")
    hookkit.git(repo, "add", ".gitignore")
    hookkit.git(repo, "commit", "-qm", "kept")

    def check(question: str, *wanted: str) -> None:
        got = r.answer(question, repo) or ""
        bad.extend(f"{question!r}: {w!r} not in {got[:200]!r}" for w in wanted if w not in got)

    check("How many files mention load_rules?", "82 matching lines in 42 files", "... and 12 more", "git grep")
    check("where is `load_rules` defined?", "pkg/a.py:1:def load_rules", "1 lines in 1 files")
    check("who calls load_rules()?", "82 lines in 42 files")
    check("list all files that use load_rules in pkg/", "41 files", "under pkg")
    check("what changed in pkg/a.py?", "rules loader")
    check("how many places call missing_name?", "no line matched")
    if ".env" in (r.answer("who calls load_rules?", repo) or "").split("\n", 2)[2]:
        bad.append("a .env line was shown")
    for silent in ("fix the failing test", "how many retries should load_rules do?", "who calls the shots?",
                   "who calls load_rules and why is it slow", "how many files mention load_rules since monday",
                   "rename load_rules to read_rules", "how many files use load_rules or save_rules",
                   "what changed in no/such.py", "who calls load_rules?\nthen delete it",
                   "what is the number of files, not tests, that mention load_rules"):
        if r.answer(silent, repo):
            bad.append(f"should be silent: {silent!r} -> {r.route(silent)}")
    if r.answer("who calls load_rules?", Path(tempfile.mkdtemp())):
        bad.append("outside a repository: an answer, though git could not give one")
    install(repo)
    install(repo)
    wired = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]["UserPromptSubmit"]
    if len(wired) != 1:
        bad.append(f"wired {len(wired)} times")
    done = subprocess.run([sys.executable, "-S", "-B", str(repo / ".claude" / "hooks" / "route.py"), "--hook"],
                          input=json.dumps({"prompt": "where is load_rules defined?", "cwd": str(repo)}),
                          capture_output=True, text=True, encoding="utf-8", env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
    if "pkg/a.py:1" not in done.stdout or done.returncode:
        bad.append(f"the installed hook: {done.returncode} {done.stdout[:200]!r} {done.stderr[-200:]!r}")
    return hookkit.report("RECALL.ROUTE", bad)


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("recall.route installed")
