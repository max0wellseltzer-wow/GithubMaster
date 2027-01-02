"""SubagentStop hook: hold a subagent's reply once when it is over the card cap, so it writes the long text to
a file and hands back the path and its findings instead. Installed by subagents.card as
.claude/hooks/subagent_card.py. Standard library only.

A subagent's reply sits in the parent's context and is read again by every later request of the parent.
A reply over CAP bytes (GHM_CARD_BYTES, default 6,000; 0 turns the hold off) is held once with the order to
write the full text to scratch/agents/<agent_id>.md and reply with at most 1,500 bytes. Never held: the
compaction summariser (agent_type ''), a reply already held once (stop_hook_active), an empty reply (an agent
that answered through StructuredOutput). Each reply's size, and whether it was held, is one JSON line in the
ledger <git dir>/ghm-subagent-cards.jsonl; `report` counts them, so the cap can be judged by what it held.

    python .claude/hooks/subagent_card.py report [repo]
    --selftest
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

LEDGER = "ghm-subagent-cards.jsonl"
CARD = 1_500


def cap() -> int:
    try:
        return int(os.environ.get("GHM_CARD_BYTES", "6000") or 0)
    except ValueError:
        return 6_000


def ledger_of(repo: Path) -> Path:
    """The repository's git folder (shared by its worktrees); the repo's .claude folder where there is none."""
    try:
        done = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], cwd=repo,
                              capture_output=True, text=True, timeout=10)
        folder = Path(done.stdout.strip()) if done.returncode == 0 and done.stdout.strip() else None
    except (OSError, subprocess.TimeoutExpired):
        folder = None
    return (folder if folder and folder.is_dir() else repo / ".claude") / LEDGER


def may_write(kind: str, cwd: str) -> bool:
    """False for a helper that was given no way to write a file: Claude Code's Explore and Plan, and a project agent
    whose `tools:` line holds neither Write nor Bash."""
    if kind in ("Explore", "Plan"):
        return False
    try:
        head = (Path(cwd or ".") / ".claude" / "agents" / f"{kind}.md").read_text(encoding="utf-8").split("\n---", 1)[0]
    except (OSError, UnicodeDecodeError):
        return True
    tools = re.search(r"(?m)^tools:(.*)$", head)
    return not tools or bool(re.search(r"\b(Write|Bash)\b", tools.group(1)))


def decide(event: dict) -> tuple[dict | None, dict]:
    """(what to print, the ledger row) for one SubagentStop event."""
    reply = str(event.get("last_assistant_message") or "")
    size, kind, limit = len(reply.encode()), event.get("agent_type"), cap()
    row = {"at": int(time.time()), "agent_type": kind, "agent_id": event.get("agent_id"), "bytes": size, "held": False}
    if kind in (None, "") or event.get("stop_hook_active") or not reply.strip() or limit <= 0 or size <= limit:
        return None, row
    where = f"scratch/agents/{event.get('agent_id') or 'reply'}.md"
    row["held"] = True
    if not may_write(str(kind), str(event.get("cwd") or "")):
        return {"decision": "block", "reason": (
            f"Your reply is {size:,} bytes; the cap for a reply is {limit:,}. Reply again within the cap: the "
            "findings one line each, most important first, and say what you left out.")}, row
    return {"decision": "block", "reason": (
        f"Your reply is {size:,} bytes; the cap for a reply is {limit:,}. Write the full text to {where} "
        f"(make the folder if it is missing), then reply with at most {CARD:,} bytes: that path, and the findings "
        "one line each.")}, row


def report(book: Path) -> str:
    """What the ledger says of each helper type: replies, how many were held, the middle and the largest size."""
    sizes: dict[str, list] = {}
    held: dict[str, int] = {}
    for line in book.read_text(encoding="utf-8", errors="replace").splitlines() if book.is_file() else []:
        try:
            row = json.loads(line)
            kind, size = str(row["agent_type"] or "summariser"), int(row["bytes"])
        except (ValueError, KeyError, TypeError):
            continue
        sizes.setdefault(kind, []).append(size)
        held[kind] = held.get(kind, 0) + bool(row.get("held"))
    lines = [f"{kind}: {len(all_of)} replies, {held[kind]} held at the cap; middle {sorted(all_of)[len(all_of) // 2]:,} bytes, largest {max(all_of):,}"
             for kind, all_of in sorted(sizes.items(), key=lambda kv: -len(kv[1]))]
    return "\n".join(lines) or f"no helper's reply is in {book.as_posix()} yet"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    if sys.argv[1:2] == ["report"]:
        print(report(ledger_of(Path(sys.argv[2] if len(sys.argv) > 2 else "."))))
        return 0
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        return 0
    if not isinstance(event, dict):
        return 0
    answer, row = decide(event)
    repo = Path(event.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    try:
        book = ledger_of(repo)
        book.parent.mkdir(parents=True, exist_ok=True)
        with book.open("a", encoding="utf-8") as out:
            out.write(json.dumps(row) + "\n")
    except OSError:
        pass                                   # a ledger that cannot be written never holds a reply
    if answer:
        print(json.dumps(answer))
    return 0


def selftest() -> int:
    import tempfile
    bad = []
    long = "finding " * 1000
    cases = [
        ("the compaction summariser", {"agent_type": "", "last_assistant_message": long}, False),
        ("a reply held once already", {"agent_type": "reader", "stop_hook_active": True, "last_assistant_message": long}, False),
        ("an empty reply", {"agent_type": "worker", "last_assistant_message": ""}, False),
        ("a short reply", {"agent_type": "reader", "last_assistant_message": "a.py:3 the answer"}, False),
        ("a long reply", {"agent_type": "general-purpose", "agent_id": "a1b2", "last_assistant_message": long}, True),
    ]
    for name, event, held in cases:
        answer, row = decide(event)
        if bool(answer) != held or row["held"] != held or row["bytes"] != len(event["last_assistant_message"].encode()):
            bad.append(f"{name} was {'held' if answer else 'let through'}")
    answer, _ = decide(cases[-1][1])
    if not answer or "scratch/agents/a1b2.md" not in answer["reason"] or answer.get("decision") != "block":
        bad.append("a held reply is not told where to write the full text")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:     # a helper that may not write is not told to
        agents = Path(tmp) / ".claude" / "agents"
        agents.mkdir(parents=True)
        (agents / "looker.md").write_text("---\nname: looker\ntools: Read, Grep\n---\n", encoding="utf-8")
        (agents / "doer.md").write_text("---\nname: doer\ntools: Read, Write\n---\n", encoding="utf-8")
        for kind, writes in (("Explore", False), ("Plan", False), ("looker", False), ("doer", True), ("unknown", True)):
            said = (decide(dict(cases[-1][1], agent_type=kind, cwd=tmp))[0] or {}).get("reason", "")
            bad += [f"{kind}: a long reply was let through"] * (not said)
            bad += [f"{kind} was {'not ' * writes}told to write a file"] * (("scratch/agents/" in said) != writes)
    os.environ["GHM_CARD_BYTES"] = "0"
    if decide(cases[-1][1])[0]:
        bad.append("GHM_CARD_BYTES=0 did not turn the hold off")
    os.environ["GHM_CARD_BYTES"] = "100000"
    if decide(cases[-1][1])[0]:
        bad.append("a raised GHM_CARD_BYTES was not used")
    del os.environ["GHM_CARD_BYTES"]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        event = dict(cases[-1][1], cwd=tmp)
        done = subprocess.run([sys.executable, "-S", "-B", str(Path(__file__).resolve())], input=json.dumps(event),
                              capture_output=True, text=True, timeout=60)
        rows = (Path(tmp) / ".claude" / LEDGER)
        if '"decision": "block"' not in done.stdout:
            bad.append("the hook run on a long reply did not hold it")
        if not rows.is_file() or json.loads(rows.read_text(encoding="utf-8").splitlines()[-1])["held"] is not True:
            bad.append("the hold was not written to the ledger")
        with rows.open("a", encoding="utf-8") as out:
            out.write('{"agent_type": "general-purpose", "bytes": 10, "held": false}\nbroken\n')
        if f"general-purpose: 2 replies, 1 held at the cap; middle {len(long):,} bytes, largest {len(long):,}" != report(rows):
            bad.append(f"the report said {report(rows)!r}")
        if "yet" not in report(Path(tmp) / "none"):
            bad.append("the report on no ledger did not say so")
    for line in bad:
        print("  " + line)
    print("SUBAGENT CARD FAILED" if bad else "SUBAGENT CARD OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
