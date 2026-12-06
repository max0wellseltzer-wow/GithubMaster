"""receipts.recall: show the last failed claim whose words match the prompt. Card 115 (old-lesson-resurface x recall.ledger).

    UserPromptSubmit hook:  python -S -B .claude/hooks/receipts_recall.py --hook
    python receipts_recall.py --selftest

Reads config/claims.jsonl (rows {"id", "claim", "held": bool}). A row with held false whose claim shares 3 or more
words (4+ letters, case ignored) with the prompt is shown: the last such row, as at most 200 bytes. Silent when
there is no ledger, no failed row, or fewer than 3 shared words.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("config") / "claims.jsonl"
NEED, CAP = 3, 200


def words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]{4,}", text.lower()))


def failed_match(lines: list[str], ask: str) -> str | None:
    want, found = words(ask), None
    for text in lines:
        try:
            row = json.loads(text)
            if row["held"] is False and len(want & words(str(row["claim"]))) >= NEED:
                found = f"[recall] failed before, {row.get('id', '?')}: {row['claim']}"
        except (ValueError, KeyError, TypeError):
            continue
    return found and found.encode("utf-8")[:CAP].decode("utf-8", "ignore")


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    try:
        lines = (kit.root(ev) / FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    said = failed_match(lines, kit.prompt(ev))
    return kit.context("UserPromptSubmit", said) if said else None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text: {"hook_event_name": "UserPromptSubmit", "cwd": str(top), "prompt": text}
    bad = ["spoke with no ledger"] * (reply(ev("cache hit rate improves with warm prefix")) is not None)
    rows = [{"id": "c1", "claim": "the warm prefix cache hit rate improves", "held": False},
            {"id": "c2", "claim": "the warm prefix cache hit rate is stable", "held": False},
            {"id": "c3", "claim": "warm prefix cache works everywhere " + "x" * 300, "held": True},
            {"id": "c4", "claim": "unrelated sorting thing", "held": False}]
    (top / "config").mkdir()
    (top / FILE).write_text("\n".join(json.dumps(r) for r in rows) + "\nnot json\n", encoding="utf-8")
    got = reply(ev("does the warm prefix cache hit rate hold up"))
    text = got["hookSpecificOutput"]["additionalContext"] if got else ""
    bad += [f"wrong row: {text!r}"] * ("c2" not in text)
    bad += ["over 200 bytes"] * (len(text.encode()) > CAP)
    bad += ["spoke on 2 shared words"] * (reply(ev("warm cache please")) is not None)
    bad += ["spoke on a held row"] * (reply(ev("works everywhere cache")) is not None)
    bad += ["spoke on another event"] * (reply({**ev("warm prefix cache hit rate"), "hook_event_name": "Stop"}) is not None)
    return kit.report("RECEIPTS RECALL", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
