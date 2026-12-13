"""A helper's allowance: every subagent is told how short its reply must be and when to stop, and every
subagent that ends leaves one line.

    python <GithubMaster>/loadout/kits/find/route/route.allowance/install.py <repo> [--lines N] [--calls M]
    python install.py --selftest

Why: a subagent's whole reply is read by the session that sent it, and stays in that session's context to
its end; a helper that answers in pages, or reads on for a hundred tool calls, spends what sending it was
meant to save. allowance.py tells each one at its start: at most N lines (12) under RESULT / FILES / OPEN,
stop after M tool calls (25). It is one more hook beside subagents.base (that one hands a subagent what the
session was told; this one what it may spend) and needs neither it nor anything else. When a subagent ends,
one line goes to .claude/state/helpers.txt (ignored by git): time, type, id, and the token counts the hook
input carries, else UNKNOWN. Claude Code's SubagentStop input carried none when this was written, so expect
UNKNOWN; the file still says how many helpers ran, of which type, and when.

--lines and --calls are written to the workspace's settings (env) and replace an earlier choice; without
them an earlier choice is kept. Refuses, before writing, a folder that is not there and a number under 1.
Hooks are merged with the repo's own; safe to run again.

Cost every session: nothing at session start. Per subagent: about 300 bytes of context, one hook run at
its start and one at its end (no model call), and one line of about 70 bytes in a file no session is shown.
The allowance is asked, not enforced: no hook counts a helper's lines or calls.

Quality floor: on the read task (workshop/vaults/wayfinder/first-whole-preset/read-task) the answers must
score no lower than without this piece, not by one item, and the session must not open again a file a
helper already read for it more often than without. If a 12-line reply costs either, raise --lines.
Not measured on the bench: neither the saving nor the floor.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
G = next(p for p in HERE.parents if p.name == "loadout")   # loadout/, at any depth
sys.path[:0] = [str(G), str(HERE)]
import settings_merge  # noqa: E402
import allowance  # noqa: E402

HOOK = 'python -S -B "$CLAUDE_PROJECT_DIR/.claude/hooks/allowance.py"'
EVENTS = ("SubagentStart", "SubagentStop")


def install(repo: Path, lines: int | None = None, calls: int | None = None) -> None:
    repo = Path(repo).resolve()
    chosen = {name: str(value) for name, value in ((allowance.LINES, lines), (allowance.CALLS, calls)) if value is not None}
    if not repo.is_dir():
        raise SystemExit(f"REFUSED: {repo} is not a folder.")
    if any(int(value) < 1 for value in chosen.values()):
        raise SystemExit("REFUSED: --lines and --calls must be 1 or more.")
    dest = repo / ".claude" / "hooks" / "allowance.py"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(HERE / "allowance.py", dest)
    settings_merge.merge(repo, {event: [{"hooks": [{"type": "command", "command": HOOK}]}] for event in EVENTS})
    if chosen:
        settings_merge.env(repo, chosen, replace=True)
    settings_merge.ignore(repo, [".claude/state/"], "route.allowance")


def selftest() -> int:
    import tempfile
    bad, repo = [], Path(tempfile.mkdtemp())
    hook, log = repo / ".claude" / "hooks" / "allowance.py", repo / allowance.LOG

    def run(text: str, env: dict | None = None, via: list | None = None) -> str:
        done = subprocess.run(via or [sys.executable, "-S", "-B", str(hook)], input=text, capture_output=True, text=True, env=env, cwd=repo)
        bad.extend(["the hook crashed on: " + text[:40]] * (done.returncode != 0 or bool(done.stderr)))
        return done.stdout.strip()

    install(repo)
    install(repo, lines=8)
    settings = json.loads((repo / ".claude" / "settings.json").read_text(encoding="utf-8"))
    bad += [f"{event} is not wired exactly once" for event in EVENTS if len(settings["hooks"].get(event, [])) != 1]
    bad += ["--lines was not written"] * (settings.get("env", {}).get(allowance.LINES) != "8")
    said = run(json.dumps({"hook_event_name": "SubagentStart", "agent_type": "Explore"}), {})
    want = allowance.allowance(12, 25)
    bad += ["the allowance was not given at SubagentStart"] * (
        not said or json.loads(said)["hookSpecificOutput"]["additionalContext"] != want)
    bad += ["the allowance does not name its numbers and headings"] * any(
        part not in want for part in ("12 lines", "25 tool calls", "RESULT", "FILES", "OPEN"))
    eight = run(json.dumps({"hook_event_name": "SubagentStart"}), settings.get("env", {}))
    bad += ["the chosen number did not reach the allowance"] * ("at most 8 lines" not in eight)
    # 2026-12-04: "²" cannot go in an env dict where the file-system encoding is ASCII (LC_ALL=C); the child sets it itself
    put = "import os,runpy,sys;p=sys.argv[1];os.environ[sys.argv[2]]='\\xb2';sys.argv=[p];runpy.run_path(p,run_name='__main__')"
    odd = run(json.dumps({"hook_event_name": "SubagentStart"}), {}, [sys.executable, "-S", "-B", "-c", put, str(hook), allowance.LINES])
    bad += ["a number that is no number did not fall back to the default"] * ("at most 12 lines" not in odd)
    for planted in ("{not json", "", "[1, 2]", '"SubagentStop"', "[" * 100000, json.dumps({"hook_event_name": "Stop"})):
        bad += ["malformed input printed something: " + planted] * bool(run(planted, {}))
    bad += ["malformed input wrote a line"] * log.exists()
    run(json.dumps({"hook_event_name": "SubagentStop", "agent_type": "Explore", "agent_id": "a1"}), {})
    run(json.dumps({"hook_event_name": "SubagentStop", "agent_type": "lean worker", "usage": {"output_tokens": 310},
                    "total_tokens": 4200, "note_tokens": "many"}), {})
    run(json.dumps({"hook_event_name": "SubagentStop", "agent_type": "x", "a\n2026 type=Fake id=z total_tokens": 7}), {})
    rows = log.read_text(encoding="utf-8").splitlines() if log.is_file() else []
    bad += ["SubagentStop did not write one line each"] * (len(rows) != 3)
    if len(rows) == 3:
        bad += ["a missing token count was not written UNKNOWN"] * (not rows[0].endswith("type=Explore id=a1 tokens=UNKNOWN"))
        bad += ["token counts the input carried were lost or guessed"] * (
            not rows[1].endswith("type=leanworker id=UNKNOWN output_tokens=310 total_tokens=4200"))
    try:
        install(repo / "not-there")
        bad.append("a folder that is not there was not refused")
    except SystemExit:
        bad += ["the refusal wrote something"] * (repo / "not-there").exists()
    try:
        install(repo, calls=0)
        bad.append("a number under 1 was not refused")
    except SystemExit:
        pass
    ignored = (repo / ".gitignore").read_text(encoding="utf-8") if (repo / ".gitignore").is_file() else ""
    bad += ["the helpers log folder is not in .gitignore exactly once"] * (ignored.count(".claude/state/") != 1)
    shutil.rmtree(repo, ignore_errors=True)
    for item in bad:
        print("  " + item)
    print("ROUTE ALLOWANCE FAILED" if bad else f"ROUTE ALLOWANCE OK ({len(allowance.allowance(12, 25))} bytes told, 2 hooks wired once)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    ap = argparse.ArgumentParser()
    ap.add_argument("repo", type=Path)
    ap.add_argument("--lines", type=int, help="most lines a helper's reply may have (12)")
    ap.add_argument("--calls", type=int, help="tool calls after which a helper stops (25)")
    a = ap.parse_args()
    install(a.repo, a.lines, a.calls)
    print("route.allowance installed")
