"""paidfuse.fuse: a shell command that starts a paid Claude call is refused in a loop, and past a fuse count.

    PreToolUse (Bash) hook:  python -S -B .claude/hooks/paidfuse_fuse.py
    python paidfuse_fuse.py --selftest

A paid call is `claude -p` / `claude --print` (any flags between) or a mention of api.anthropic.com. A runaway loop
once made 14 of them before anyone saw it. Two refusals:

    in a loop       the command also has for/while/until ... do, foreach, ForEach-Object or xargs: nobody can see how
                    many calls it makes, so it is refused on sight
    past the fuse   this would be the LIMIT-th (5; GHM_PAIDFUSE_LIMIT in the environment sets it) paid call since the
                    person last spoke, counted from the transcript. The person's next message resets the count

Not paid, let through: a loop with no claude call, `claude mcp list` and other non -p commands, a word that only
contains claude (`grep -r 'claude-p' .`). Not seen: a paid call made from a script file, a tool other than Bash, or a
transcript the hook cannot read (then only the loop rule holds). Cost: no model, no network, no state.
A malformed event leaves the guard silent, never the session stuck.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

PAID = re.compile(r"(?:^|[\s;&|(`$])claude(?:\.exe)?\s+(?:[^|;&]*\s)?(?:-p|--print)\b|api\.anthropic\.com")
LOOP = re.compile(r"(?:^|[\s;&|])(?:for|while|until)\s[^\n]*?\bdo\b|\bForEach-Object\b|\bforeach\s*\(|\bxargs\b")


def limit() -> int:
    try:
        return max(1, int(os.environ.get("GHM_PAIDFUSE_LIMIT", "5")))
    except ValueError:
        return 5


def earlier(ev: dict) -> int:
    """Paid Bash calls made since the person last spoke."""
    count = 0
    for row in kit.transcript(ev):
        msg = row.get("message") if isinstance(row.get("message"), dict) else {}
        if kit.person_row(row):
            count = 0
        body = msg.get("content")
        for part in body if isinstance(body, list) else []:
            ask = part.get("input") if isinstance(part, dict) else None
            if isinstance(ask, dict) and part.get("type") == "tool_use" and part.get("name") == "Bash" \
                    and PAID.search(kit.code_of(str(ask.get("command", "")))):
                count += 1
    return count


def reply(ev: dict) -> dict | None:
    cmd = kit.code_of(kit.command(ev))          # a heredoc written to a file is data, not a call
    if ev.get("tool_name") != "Bash" or not PAID.search(cmd):
        return None
    if LOOP.search(cmd):
        return kit.deny("This command starts paid Claude calls inside a loop, so nobody can see how many it will make. "
                        "Run one call, check its answer, then ask the person before a batch.")
    nth, fuse = earlier(ev) + 1, limit()
    if nth >= fuse:
        return kit.deny(f"This would be paid Claude call number {nth} since the person last spoke (fuse at {fuse}). "
                        "Stop and tell them what the calls are for; their next message resets it.")
    return None


def selftest() -> int:
    top = kit.sandbox()
    use = lambda i, cmd: {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": i, "name": "Bash", "input": {"command": cmd}}]}}
    say = lambda text: {"type": "user", "message": {"content": text}}
    two = [say("summarize these"), use("1", 'claude -p "sum a.md"'), use("2", "ls"),
           use("3", 'claude --model haiku -p "sum b.md"')]

    def ask(cmd, rows=(), fuse=None):
        ev = {"hook_event_name": "PreToolUse", "cwd": str(top), "tool_name": "Bash", "tool_input": {"command": cmd}}
        if rows:
            (top / "t.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
            ev["transcript_path"] = str(top / "t.jsonl")
        os.environ.pop("GHM_PAIDFUSE_LIMIT", None)
        if fuse:
            os.environ["GHM_PAIDFUSE_LIMIT"] = str(fuse)
        got = reply(ev)
        os.environ.pop("GHM_PAIDFUSE_LIMIT", None)
        return got

    bad = []
    bad += ["third call under the default fuse refused"] * (ask('claude -p "sum c.md"', two) is not None)
    got = ask('claude -p "sum c.md"', two, 3)
    bad += ["third call at fuse 3 let through"] * (got is None)
    bad += ["the count is not said"] * ("number 3" not in str(got))
    bad += ["a loop of paid calls let through"] * (ask('for f in *.md; do claude -p "sum $f"; done') is None)
    bad += ["xargs of paid calls let through"] * (ask("ls *.md | xargs -I{} claude -p 'sum {}'") is None)
    bad += ["api call at the fuse let through"] * (ask("curl -s https://api.anthropic.com/v1/messages -d @q.json", two, 3) is None)
    bad += ["fuse not reset when the person spoke"] * (ask('claude -p "x"', two + [say("go on")], 3) is not None)
    results = [{"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "1", "content": "ok"}]}}]
    bad += ["a tool result reset the fuse"] * (ask('claude -p "x"', two + results, 3) is None)
    bad += ["a loop with no claude refused"] * (ask("for f in *.py; do python -m py_compile $f; done") is not None)
    bad += ["claude mcp list refused"] * (ask("claude mcp list", fuse=1) is not None)
    bad += ["a word containing claude refused"] * (ask("grep -r 'claude-p' .", fuse=1) is not None)
    bad += ["Read judged"] * (reply({"tool_name": "Read", "tool_input": {"command": "claude -p x"}}) is not None)
    bad += ["a heredoc written to a file was read as a call"] * (ask("cat > run.sh <<'E'\nclaude -p hi\nE") is not None
                                                                 and ask("cat > run.sh <<'E'\nfor f in *; do claude -p x; done\nE") is not None)
    bad += ["a heredoc fed to bash was not read"] * (ask("bash <<'E'\nfor f in *; do claude -p x; done\nE") is None)
    return kit.report("paidfuse.fuse", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
