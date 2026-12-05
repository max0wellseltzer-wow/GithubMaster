"""Put a short step recipe in front of a session when its prompt matches one, and at no cost when none does.

    python <GithubMaster>/loadout/kits/find/brace/brace.recipes/install.py <repo>
    python install.py --selftest

From the brain's fractal-memory `.brace` idea (a ready-made reasoning path for a repeat task). Copies brace_prompt.py
and braces.txt to .claude/hooks/ and adds one UserPromptSubmit hook. It prints at most 450 bytes, once per recipe per
session, only when a prompt holds 2 or more of a recipe's trigger words; otherwise nothing. The recipes say: batch
the reads, edit in one message, test once, claim only what ran. braces.txt is the one file to edit; run this again to
copy it. Stacks on anything. Safe to run again.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/brace_prompt.py"'


def install(repo: Path) -> None:
    repo = settings_merge.repo_folder(repo).resolve()
    dest = repo / ".claude" / "hooks"
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("brace_prompt.py", "braces.txt"):
        shutil.copyfile(HERE / name, dest / name)
    settings_merge.merge(repo, {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}]})


def selftest() -> int:
    bad, repo, checks = [], Path(tempfile.mkdtemp()), []
    install(repo)
    install(repo)
    sys.path.insert(0, str(HERE))
    import brace_prompt
    hook = repo / ".claude" / "hooks" / "brace_prompt.py"
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))

    def check(ok, what):
        checks.append(what)
        if not ok:
            bad.append(what)

    def run(prompt, sid=None):
        data = {"prompt": prompt} if sid is None else {"prompt": prompt, "session_id": sid}
        return subprocess.run([sys.executable, "-S", "-B", str(hook)], input=json.dumps(data),
                              capture_output=True, text=True, timeout=20).stdout

    sid = "selftest" + repo.name
    first = run("please fix the failing test and the error in parser", sid)
    check(json.dumps(settings).count("brace_prompt.py") == 1, "hook added exactly once after two installs")
    check("[brace fix-bug]" in first, "fix-bug recipe shown")
    check(len(first.rstrip("\n").encode()) <= 450, "recipe printed is 450 bytes or less")
    check(run("fix the failing test and the error again", sid) == "", "same recipe not shown twice in one session")
    check(run("fix error", sid + "b") == "", "prompt under 4 words gets nothing")
    check(run("tell me a joke about cats and dogs", sid + "c") == "", "no-match prompt gets nothing")
    check(run("please fix my cats and dogs and birds", sid + "d") == "", "one trigger word is not enough")
    check("[brace fix-bug]" in run("these tests keep failing with an error", sid + "e"), "failing/tests match fail/test (stemming)")
    check(run("") == "", "empty prompt and no session id prints nothing")
    for r in brace_prompt.recipes((HERE / "braces.txt").read_text(encoding="utf-8")):
        full = f"[brace {r['name']}] follow unless the task says otherwise:\n" + "\n".join(r["lines"])
        check(len(full.encode()) <= 450, f"recipe {r['name']} fits 450 bytes ({len(full.encode())}): not cut mid-line")
    for line in bad:
        print("FAIL", line)
    print("selftest: " + ("FAILED " + str(len(bad)) if bad else f"{len(checks)}/{len(checks)} passed"))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        raise SystemExit(selftest())
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("brace.recipes installed")
