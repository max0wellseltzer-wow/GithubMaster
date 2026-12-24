"""Twelve short harnesses, one per kind of job; a hook gives Claude the one that fits each prompt, once.

    python <GithubMaster>/loadout/kits/limit/situations/situations.router/install.py <repo>
    python <GithubMaster>/loadout/kits/limit/situations/situations.router/install.py --selftest

Copies situation.py, model.json and harnesses/ to <repo>/.claude/hooks/situations/ and adds two hooks:
    UserPromptSubmit                 situation.py: picks a situation from the prompt text (no Claude usage), gives
                                     its harness the first time, a one-line pointer when it comes back, nothing
                                     when the situation did not change or the prompt is an ack
    SessionStart, matcher compact    situation.py --reset: after a compaction the harness is given again in full
Adds `.claude/situations/` (the per-session state) to .gitignore.
Not copied: bench_pick.py and corpus/ stay here; they score the pickers (no Claude usage), and --selftest runs them.

nearest: skills.harness (one harness, loaded by file path or as a skill) and skills.forced (one rule at every
start); delta: many harnesses, picked per prompt by what the prompt asks, paid once per situation per session.
Cost every session: nothing at start. Per prompt: a few ms of Python. Context: 430-720 bytes the first time each
situation comes up, about 70 bytes when one comes back. Measured: README.md next to this file (pick accuracy
on a held-out prompt set). NOT measured: that a harness changes a session's quality or usage (a paid bench run).
Safe to run again: files are replaced, hooks are not doubled. Stacks on anything.
"""

import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path.insert(0, str(G))
import settings_merge  # noqa: E402

DEST = Path(".claude") / "hooks" / "situations"
HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/situations/situation.py"'


def install(repo: Path) -> Path:
    repo = Path(repo).resolve()
    dest = repo / DEST
    (dest / "harnesses").mkdir(parents=True, exist_ok=True)
    for name in ("situation.py", "model.json"):
        if (HERE / name).exists():
            shutil.copyfile(HERE / name, dest / name)
    for f in (HERE / "harnesses").glob("*.md"):
        shutil.copyfile(f, dest / "harnesses" / f.name)
    settings_merge.merge(repo, {
        "UserPromptSubmit": [{"hooks": [{"type": "command", "command": HOOK}]}],
        "SessionStart": [{"matcher": "compact", "hooks": [{"type": "command", "command": HOOK + " --reset"}]}],
    })
    settings_merge.ignore(repo, [".claude/situations/"], by="situations.router")
    return dest


def selftest() -> int:
    import json
    import subprocess
    import tempfile
    bad = []
    with tempfile.TemporaryDirectory() as t:
        repo = Path(t)
        install(repo)
        install(repo)
        s = json.loads((repo / ".claude" / "settings.json").read_text())
        ups = [h for g in s["hooks"]["UserPromptSubmit"] for h in g["hooks"] if "situation.py" in h["command"]]
        if len(ups) != 1:
            bad.append(f"UserPromptSubmit hook {len(ups)} times, want 1")
        py = repo / DEST / "situation.py"

        def run(prompt, sid="s1"):
            r = subprocess.run([sys.executable, "-S", "-B", str(py)], input=json.dumps(
                {"session_id": sid, "prompt": prompt, "cwd": str(repo)}), capture_output=True, text=True,
                env={"CLAUDE_PROJECT_DIR": str(repo), "PATH": ""})
            return r.stdout

        a = run("pytest fails: KeyError 'price' in cart.py, harness:debug")
        b = run("same error still")
        if "HARNESS debug" not in a or b.strip():
            bad.append(f"hook output wrong: {a[:80]!r} / {b[:80]!r}")
        subprocess.run([sys.executable, "-S", "-B", str(py), "--reset"], input=json.dumps(
            {"session_id": "s1", "cwd": str(repo)}), text=True, env={"CLAUDE_PROJECT_DIR": str(repo), "PATH": ""})
        if "HARNESS debug" not in run("harness:debug again after compact"):
            bad.append("reset did not make the harness come back in full")
    r = subprocess.run([sys.executable, "-S", "-B", str(HERE / "bench_pick.py"), "--train", str(HERE / "corpus" / "dev.jsonl"),
                        "--eval", str(HERE / "corpus" / "test.jsonl")], capture_output=True, text=True)
    if r.returncode or "best:" not in r.stdout:
        bad.append(f"bench_pick did not score the held-out set: {(r.stdout + r.stderr)[-200:]!r}")
    for line in bad:
        print("FAIL", line)
    print("selftest:", "PASS" if not bad else f"{len(bad)} failed")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    print("situations.router installed in", install(settings_merge.repo_arg(sys.argv[1:], __doc__)))
