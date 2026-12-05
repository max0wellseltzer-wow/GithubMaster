"""cache.tail: One UserPromptSubmit place where other pieces drop changing text, best item last, capped at 1500 tokens.

    UserPromptSubmit hook:  python -S -B .claude/hooks/cache_tail.py --hook
    a piece hands text over: echo "text" | python .claude/hooks/cache_tail.py put NAME RANK     (RANK: higher is better)
    python cache_tail.py --selftest

Why: card 015 (bred from the meter's per-turn line and the recall bundle). Text that changes every turn, loaded
at start, rewrites the cached prefix; text that arrives with the prompt sits after it and breaks nothing.
Pieces put text in the git folder (`cache-tail/NAME.json`, never tracked); on the next prompt this hook shows all of
it once, in one block, and removes it. Order: the best item last, the second best first, the rest between by rank
(the two ends are what a long context keeps best). Items are taken best first until 1,500 tokens (4 bytes a token,
an estimate) are used; an item that does not fit whole is left out, never cut. Silent when nothing was put.
Builds the core only: it does not move any existing piece's text here; each piece must call `put`.
Cost every session: 0 at start; one hook run a prompt (a directory listing); what it adds is capped at 1,500 tokens.
Measured: not measured.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

CAP = 1500 * 4          # bytes: 1,500 tokens at 4 bytes a token
DIR = "cache-tail"


def put(top, name: str, text: str, rank: float = 0) -> None:
    safe = "".join(c for c in name if c.isalnum() or c in "-_.")[:60] or "item"
    kit.save(top, f"{DIR}/{safe}.json", {"name": safe, "rank": rank, "text": text})


def take(top) -> list[dict]:
    folder, found = kit.home(top) / DIR, []
    for path in sorted(folder.glob("*.json")) if folder.is_dir() else []:
        try:
            item = kit.load(top, f"{DIR}/{path.name}")
            path.unlink()
        except OSError:
            continue
        if isinstance(item.get("text"), str) and item["text"].strip():
            found.append(item)
    return found


def arrange(items: list[dict]) -> list[dict]:
    items = sorted(items, key=lambda i: -float(i.get("rank") or 0))
    kept, used = [], 0
    for item in items:                                  # best first, whole items only
        size = len(item["text"].encode("utf-8"))
        if used + size <= CAP:
            kept.append(item)
            used += size
    return ([kept[1]] + kept[2:] + [kept[0]]) if len(kept) > 1 else kept


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "UserPromptSubmit":
        return None
    items = arrange(take(kit.root(ev)))
    if not items:
        return None
    return kit.context("UserPromptSubmit", "[cache.tail]\n" + "\n".join(i["text"].strip() for i in items))


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "UserPromptSubmit", "cwd": str(top)}
    bad = ["spoke with nothing put"] * (reply(ev) is not None)
    put(top, "low", "LOW", 1)
    put(top, "best", "BEST", 9)
    put(top, "mid", "MID", 5)
    said = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "").split("\n")[1:]
    bad += [f"order wrong: {said}"] * (said != ["MID", "LOW", "BEST"])
    bad += ["spoke twice for the same text"] * (reply(ev) is not None)
    put(top, "big", "x" * (CAP - 10), 5)
    put(top, "huge", "y" * (CAP + 1), 9)
    put(top, "small", "SMALL", 1)
    out = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["an over-cap item was shown or cut"] * ("y" in out)
    bad += ["cap broken"] * (len(out.encode()) > CAP + 100)
    bad += ["a fitting item was lost"] * ("x" * 100 not in out)
    bad += ["reacted to another event"] * (reply({**ev, "hook_event_name": "SessionStart"}) is not None)
    return kit.report("CACHE TAIL", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["put"] and len(sys.argv) >= 3:
        put(kit.root({}), sys.argv[2], sys.stdin.read(), float(sys.argv[3]) if len(sys.argv) > 3 else 0)
    else:
        kit.run(reply)
