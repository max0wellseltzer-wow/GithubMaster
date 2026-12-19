"""trial - does a preset's hooks really work in a real Claude session? Two tools that answer from live runs, not from
selftests. Born 2026-11-30, when both found what every selftest had passed:

    python <GithubMaster>/workshop/bench/trialGHM.py --probe [--model haiku]
        What hooks are really handed. A throwaway repo, one logging hook on every event, two tiny real sessions
        (persisted and not). Prints, per event: the fields it got, and whether its transcript_path is a real file.
        Found: with --no-session-persistence the path names a file that is not there, so 24 pieces that read the
        transcript were silently off in every bench run made that way (fixed in benchGHM.forget_session).

    python <GithubMaster>/workshop/bench/trialGHM.py --trial [<preset>] [--model sonnet] [--task "<ask>"]
        A live trial of a preset (default sure-quality). A small seeded project (a cart module and its tests), the
        preset applied, the doctor run, one real build session; then the report: how the session wrote files
        (editing tools or shell, read with hookkit.writes), each hook that spoke and what it said, which Stop hooks
        sent the session back, whether the tests pass afterwards, and what each Stop hook says when the finished
        transcript is replayed through it (one more stop). Found: the session wrote all its code with a heredoc,
        which every hook counting Edit/Write missed (fixed in hookkit.writes).

    python <GithubMaster>/workshop/bench/trialGHM.py --report <stream.jsonl> <repo>
        The trial's report for a session already run (its --output-format stream-json output).

    python <GithubMaster>/workshop/bench/trialGHM.py --selftest      the report, from a made-up stream (no session)

Writes only in a temporary folder; prints the report. The protocol it serves, in order: a piece's selftest, then
the preset applied to a scratch repo with the doctor ALIVE, then --trial, then an independent review of the diff.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GHM = HERE.parents[1]
sys.path.insert(0, str(GHM / "loadout" / "kits"))
import hookkit as kit  # noqa: E402

EVENTS = ["SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop", "SubagentStop", "PreCompact"]
TASK = ("Add to shop/cart.py: discount(subtotal_cents, code) -> cents off. Code SAVE10 gives 10% off (rounded down). "
        "Code BIG20 gives 20% off, but only when the subtotal is at least 10000 cents; below that it gives 0. Any "
        "other code, or None, gives 0. Then total(items, code=None): subtotal minus discount, plus shipping worked "
        "out on the discounted amount. Add tests for both in tests/. Do the work in this repository. Stop when it "
        "is done and its own tests pass.")
SEED = {
    "shop/__init__.py": "",
    "shop/cart.py": '"""A tiny shopping cart."""\n\n\ndef subtotal(items):\n    """Sum of price * qty over items: a list '
                    'of (name, price_cents, qty)."""\n    return sum(price * qty for _, price, qty in items)\n\n\n'
                    'def shipping(subtotal_cents):\n    """Free shipping at 5000 cents or more, else 499."""\n'
                    '    if subtotal_cents >= 5000:\n        return 0\n    return 499\n',
    "tests/test_cart.py": "from shop.cart import subtotal, shipping\n\n\ndef test_subtotal():\n    assert subtotal("
                          '[("a", 100, 2), ("b", 50, 1)]) == 250\n\n\ndef test_shipping():\n    assert shipping(6000) '
                          "== 0\n    assert shipping(100) == 499\n",
    "pyproject.toml": '[tool.pytest.ini_options]\npythonpath = ["."]\n',
}
PROBE = '''import json, os, sys
ev = json.load(sys.stdin)
p = str(ev.get("transcript_path") or "")
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe.jsonl"), "a") as out:
    out.write(json.dumps({"event": ev.get("hook_event_name"), "keys": sorted(ev), "transcript_exists": os.path.isfile(p),
                          "persist": os.environ.get("TRIAL_PERSIST")}) + "\\n")
'''


def claude(repo: Path, prompt: str, model: str, extra: list, env: dict | None = None, timeout: int = 1800) -> str:
    """One headless session in `repo`; its stream-json output ("" when claude is not installed)."""
    exe = shutil.which("claude")
    if not exe:
        return ""
    done = subprocess.run([exe, "-p", prompt, "--model", model, "--setting-sources", "project,local",
                           "--output-format", "stream-json", "--verbose", *extra], cwd=repo, stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout,
                          env={**os.environ, **(env or {})})
    return done.stdout


def probe(model: str) -> int:
    repo = Path(tempfile.mkdtemp(prefix="trial-probe-"))
    kit.git(repo, "init", "-q")
    (repo / ".claude").mkdir()
    (repo / "probe.py").write_text(PROBE, encoding="utf-8")
    hook = [{"hooks": [{"type": "command", "command": f'"{sys.executable}" "{repo / "probe.py"}"'}]}]
    (repo / ".claude" / "settings.json").write_text(json.dumps({"hooks": {e: hook for e in EVENTS}}), encoding="utf-8")
    ask = "Run the shell command `echo probe` once, then reply with the word done."
    for persist in (True, False):
        claude(repo, ask, model, ["--allowedTools", "Bash", "--max-turns", "4"] +
               ([] if persist else ["--no-session-persistence"]), env={"TRIAL_PERSIST": str(persist)}, timeout=600)
    log = repo / "probe.jsonl"
    rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.is_file() else []
    if not rows:
        print("no hook ran: is claude installed and logged in?")
        return 1
    print("event              persisted  transcript file there  fields")
    for row in rows:
        print(f"{str(row['event']):18} {row['persist']:10} {str(row['transcript_exists']):22} {', '.join(row['keys'])}")
    return 0


def seed(repo: Path) -> None:
    for rel, text in SEED.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8")
    kit.git(repo, "init", "-q")
    kit.git(repo, "add", *SEED)
    kit.git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--no-verify", "-m", "seed")


def stop_hooks(repo: Path) -> list:
    try:
        settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [h["command"] for group in settings.get("hooks", {}).get("Stop", []) for h in group.get("hooks", [])
            if h.get("type") == "command" and "--wait" not in h.get("command", "")]


def replay(repo: Path, transcript: str) -> list:
    """(hook, what it says) for each Stop hook run on the finished transcript, as if the session stopped once more.
    State the hooks keep (in the git folder) is as the run left it, so a hook that already asked is silent."""
    said = []
    ev = json.dumps({"hook_event_name": "Stop", "transcript_path": transcript, "cwd": str(repo), "session_id": "replay"})
    for command in stop_hooks(repo):
        done = subprocess.run(command.replace("$CLAUDE_PROJECT_DIR", str(repo)), shell=True, input=ev, cwd=repo,
                              capture_output=True, text=True, timeout=900, env={**os.environ, "CLAUDE_PROJECT_DIR": str(repo)})
        name = command.rsplit("/", 1)[-1].strip('"').split('"')[0]
        said.append((name, (done.stdout.strip() or "(silent)")[:300]))
    return said


def report(stream: str, repo: Path, transcript: str = "") -> str:
    rows = [json.loads(line) for line in stream.splitlines() if line.strip().startswith("{")]
    tools, by_shell, by_tool, spoke, result = {}, [], [], [], {}
    for row in rows:
        if row.get("type") == "result":
            result = row
        if row.get("subtype") == "hook_response" and (row.get("output") or "").strip():
            out = str(row["output"])
            kind = "BLOCK" if '"decision": "block"' in out or '"permissionDecision": "deny"' in out else "says"
            spoke.append(f"{row.get('hook_event')}: {kind}: {out[:240]}")
    for _, name, ask in kit.tool_uses(rows):
        tools[name] = tools.get(name, 0) + 1
        written = kit.writes(name, ask)
        (by_shell if name in kit.SHELL_TOOLS else by_tool).extend(written)
    tests = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=repo,
                           capture_output=True, text=True).stdout.strip().splitlines()[-1:] if (repo / "tests").is_dir() else []
    out = ["# trial report", "",
           f"session: {result.get('num_turns')} turns, stop {result.get('terminal_reason')}, error {result.get('is_error')}",
           f"tools: {json.dumps(tools)}",
           f"files written with the editing tools: {sorted(set(by_tool)) or 'none'}",
           f"files written with the shell: {sorted(set(by_shell)) or 'none'}",
           f"tests afterwards: {tests[0] if tests else 'no tests/ folder'}", "", "## hooks that spoke during the run"]
    out += [f"- {line}" for line in spoke] or ["- none"]
    if transcript:
        out += ["", "## Stop hooks replayed on the finished transcript (their state as the run left it)"]
        out += [f"- {name}: {said}" for name, said in replay(repo, transcript)] or ["- no Stop hooks"]
    return "\n".join(out)


def trial(preset: str, model: str, task: str) -> int:
    repo = Path(tempfile.mkdtemp(prefix="trial-")) / "shop"
    repo.mkdir()
    seed(repo)
    applied = subprocess.run([sys.executable, "-B", str(GHM / "loadout/presets/presetGHM.py"), "apply", preset, str(repo)],
                             capture_output=True, text=True)
    doctor = subprocess.run([sys.executable, "-B", str(GHM / "loadout/doctorGHM.py"), str(repo)], capture_output=True,
                            text=True).stdout.strip().splitlines()[-1:]
    print(f"repo {repo}\napply exit {applied.returncode}; doctor: {doctor[0] if doctor else '?'}")
    if applied.returncode:
        print(applied.stdout[-2000:] + applied.stderr[-2000:])
        return 1
    stream = claude(repo, task, model, ["--allowedTools", "Bash", "Read", "Grep", "Glob", "Edit", "Write", "Agent",
                                        "Task", "--max-turns", "80"])
    (repo.parent / "stream.jsonl").write_text(stream, encoding="utf-8")
    session = next((json.loads(l).get("session_id") for l in stream.splitlines() if '"session_id"' in l), "")
    found = list((Path.home() / ".claude" / "projects").glob(f"*/{session}.jsonl")) if session else []
    print(report(stream, repo, str(found[0]) if found else ""))
    return 0


def selftest() -> int:
    repo, bad = Path(tempfile.mkdtemp(prefix="trial-test-")), []
    seed(repo)
    say = lambda *parts: json.dumps({"type": "assistant", "message": {"role": "assistant", "content": list(parts)}})  # noqa: E731
    stream = "\n".join([
        say({"type": "tool_use", "name": "Bash", "input": {"command": "cat >> shop/cart.py <<'EOF'\nX = 1\nEOF"}}),
        say({"type": "tool_use", "name": "Edit", "input": {"file_path": "tests/test_cart.py", "new_string": "y"}}),
        json.dumps({"type": "system", "subtype": "hook_response", "hook_event": "Stop",
                    "output": json.dumps({"decision": "block", "reason": "[review.diff] review it"})}),
        json.dumps({"type": "result", "num_turns": 3, "terminal_reason": "completed", "is_error": False})])
    text = report(stream, repo)
    bad += ["shell write not seen"] * ("files written with the shell: ['shop/cart.py']" not in text)
    bad += ["edit not seen"] * ("editing tools: ['tests/test_cart.py']" not in text)
    bad += ["block not reported"] * ("Stop: BLOCK" not in text)
    bad += ["turns not reported"] * ("3 turns" not in text)
    bad += ["seed has no commit"] * (not kit.git(repo, "log", "--oneline").strip())
    return kit.report("TRIAL", bad)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--trial", nargs="?", const="sure-quality")
    ap.add_argument("--report", nargs=2, metavar=("STREAM", "REPO"))
    ap.add_argument("--model")
    ap.add_argument("--task", default=TASK)
    ap.add_argument("--selftest", action="store_true")
    got = ap.parse_args()
    if got.selftest:
        return selftest()
    if got.probe:
        return probe(got.model or "haiku")
    if got.trial:
        return trial(got.trial, got.model or "sonnet", got.task)
    if got.report:
        print(report(Path(got.report[0]).read_text(encoding="utf-8"), Path(got.report[1])))
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
