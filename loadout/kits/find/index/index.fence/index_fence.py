"""index.fence: Refuses a Bash command that runs a query script while a sealed index no longer matches its seal.

    PreToolUse (Bash) hook:  python -S -B .claude/hooks/index_fence.py --hook
    python index_fence.py --selftest

Reads index.seal.json from the git folder (written by index.seal: {"files": {path: sha256}, "queries": [names]}).
A Bash command counts as a query run when one of its words is a name in "queries". Then each sealed file is hashed
again; if one is gone or differs, the command is refused with one line and does not run. Any other command, and a
checkout with no seal, passes silently.
Why: card 187 (index.hash x forward-spec-hash-verify, symbiogenesis): a changed index cannot be used silently.
Parents: index.hash (the digest) and forward-spec-hash-verify (the frozen spec the seal stands for).
Cost every session: one hook process before each Bash call, under 15 ms (not measured); output only on a refusal.
Quality floor (card 187): no false block on 100 unchanged runs (not measured). Kill test: a one-byte change not
blocked in 20 of 20 trials.
Measured: not measured.
Builds the core only: the query test is a word match against the seal's list, not a parse of the shell command, and
the digest is a plain sha256 of the file bytes.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RECORD = "index.seal.json"


def fence_stale(top: Path, record: dict) -> list:
    return [rel for rel, want in record.get("files", {}).items()
            if not (top / rel).is_file() or hashlib.sha256((top / rel).read_bytes()).hexdigest() != want]


def reply(ev: dict) -> dict | None:
    if ev.get("tool_name") != "Bash":
        return None
    top = kit.root(ev)
    record = kit.load(top, RECORD)
    if not set(record.get("queries", [])) & set(re.findall(r"[\w.-]+", kit.command(ev))):
        return None
    stale = fence_stale(top, record)
    if not stale:
        return None
    return kit.deny(f"index.fence: {', '.join(stale)} changed since index.seal sealed it; "
                    "re-seal with index_seal.py write first.")


def fence_seal(top: Path, text: str) -> None:
    (top / "idx.md").write_text(text, encoding="utf-8", newline="\n")
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    kit.save(top, RECORD, {"files": {"idx.md": digest}, "queries": ["find.py"]})


def fence_event(top: Path, command: str) -> dict:
    return {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command},
            "cwd": str(top)}


def selftest() -> int:
    top, bad = kit.sandbox().resolve(), []
    fence_seal(top, "alpha\n")
    if any(reply(fence_event(top, "python3 find.py alpha")) is not None for _ in range(20)):
        bad.append("an unchanged index was refused in a query run")
    (top / "idx.md").write_text("alpha!\n", encoding="utf-8", newline="\n")
    got = reply(fence_event(top, "python3 find.py alpha")) or {}
    if got.get("hookSpecificOutput", {}).get("permissionDecision") != "deny":
        bad.append("a one-byte change was not refused")
    if reply(fence_event(top, "ls -la")) is not None:
        bad.append("a command that runs no query was refused")
    if reply(fence_event(kit.sandbox().resolve(), "python3 find.py alpha")) is not None:
        bad.append("a checkout with no seal was refused")
    return kit.report("index.fence", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
