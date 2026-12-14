"""sleep.preanswer: a night job that finds the commands most sessions run in their first three turns and keeps their fresh output.

    python -S -B .claude/hooks/sleep_preanswer.py [transcript.jsonl]    the job sleep.runner runs
    python sleep_preanswer.py --selftest

Reads the session transcripts that sit beside the one in GHM_TRANSCRIPT (the same project), takes each one's first three
Bash commands, and keeps those that start in at least half of the sessions (two at least). Only a read-only command is
ever run: its first words must be one of SAFE and it holds no shell metacharacter. Each runs under 10 seconds, its output
cut to 300 bytes, and the result is saved in <git folder>/ghm-night/preanswer.json stamped with HEAD; sleep.brief shows
it only while HEAD still equals the stamp (an output older than the last commit is never shown). When sleep_brief.py sits
beside, it is run once more so the handbrief holds the new output. Silent with no sibling transcripts.
"""

from __future__ import annotations

import collections
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SAFE = ("git status", "git log", "git diff", "git branch", "git rev-parse", "ls", "pwd")
META = re.compile(r"[;&|<>$`\\(){}*?\n]")


def first_commands(transcript: Path, n: int = 3) -> list:
    out = []
    for raw in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            body = (json.loads(raw).get("message") or {}).get("content")
        except (ValueError, AttributeError):
            continue
        for block in body if isinstance(body, list) else []:
            if isinstance(block, dict) and block.get("name") == "Bash":
                out.append(" ".join(str((block.get("input") or {}).get("command", "")).split()))
        if len(out) >= n:
            break
    return out[:n]


def safe(cmd: str) -> bool:
    return bool(cmd) and not META.search(cmd) and any(cmd == s or cmd.startswith(s + " ") for s in SAFE)


def night(top: Path, transcript: str) -> int:
    path = Path(transcript) if transcript else None
    sessions = sorted(path.parent.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)[-20:] if path and path.is_file() else []
    seen = collections.Counter(c for s in sessions for c in set(first_commands(s)) if safe(c))
    chosen = [c for c, n in sorted(seen.items(), key=lambda x: (-x[1], x[0]))[:3] if n >= 2 and n * 2 >= len(sessions)]
    if not chosen:
        return 0
    items = []
    for cmd in chosen:
        try:
            done = subprocess.run(shlex.split(cmd), cwd=top, capture_output=True, text=True, timeout=10, errors="replace")
            items.append([cmd, done.stdout.strip().encode()[:300].decode("utf-8", "ignore")])
        except (OSError, subprocess.SubprocessError, ValueError):
            continue
    kit.save(top, "ghm-night/preanswer.json", {"commit": kit.git(top, "rev-parse", "HEAD").strip(), "items": items})
    if (HERE / "sleep_brief.py").is_file():
        subprocess.run([sys.executable, "-S", "-B", str(HERE / "sleep_brief.py")], cwd=top, capture_output=True, timeout=30)
    return len(items)


def selftest() -> int:
    import tempfile
    top = kit.sandbox()
    folder = Path(tempfile.mkdtemp())
    use = lambda *cmds: json.dumps({"message": {"content": [{"type": "tool_use", "name": "Bash", "input": {"command": c}} for c in cmds]}})
    for k in range(4):
        (folder / f"s{k}.jsonl").write_text("\n".join([use("git status", "rm -rf x; git status"), use("git log -1", "echo hi > f")]), encoding="utf-8")
    (folder / "lone.jsonl").write_text(use("pwd"), encoding="utf-8")
    bad = ["wrote with no transcript"] * (night(top, "") != 0 or (kit.home(top) / "ghm-night" / "preanswer.json").exists())
    done = night(top, str(folder / "s0.jsonl"))
    saved = kit.load(top, "ghm-night/preanswer.json")
    cmds = [c for c, _ in saved.get("items", [])]
    bad += [f"wrong commands {cmds}"] * (cmds != ["git log -1", "git status"] or done != 2)
    bad += ["not stamped with HEAD"] * (saved.get("commit") != kit.git(top, "rev-parse", "HEAD").strip())
    bad += ["unsafe command kept"] * any(not safe(c) for c in cmds)
    bad += ["rare command kept"] * ("pwd" in cmds)
    bad += ["safe() lets a pipe through"] * safe("git log | sh")
    return kit.report("sleep.preanswer", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    n = night(kit.root({"cwd": os.getcwd()}), sys.argv[1] if len(sys.argv) > 1 else os.environ.get("GHM_TRANSCRIPT", ""))
    print(f"sleep.preanswer: {n} commands kept")
