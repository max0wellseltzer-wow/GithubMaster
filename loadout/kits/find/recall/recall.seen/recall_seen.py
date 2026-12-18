"""recall.seen: where did I see that, thirty turns ago? A search over this session's chunk store.

    PostToolUse hook:  python -S -B .claude/hooks/recall_seen.py --hook      stores each output's chunks, silent
    search:            python .claude/hooks/recall_seen.py <words>           the chunk and the turn it entered
    python recall_seen.py --selftest

A chunk is a line of 12+ characters of a tool's output. The store is seen.jsonl in the checkout's git folder
(never tracked), one line per new chunk: session, turn, tool, text; capped at 6000 lines. A search takes the
latest session in the store and prints the 5 most recent chunks holding every word (any case).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

NAME, CAP, MIN_LINE, SHOWN = "seen.jsonl", 6000, 12, 5


def seen_stored(top: Path) -> list[dict]:
    out = []
    try:
        for line in (kit.home(top) / NAME).read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def seen_body(resp) -> str:
    if isinstance(resp, str):
        return resp
    if isinstance(resp, dict):
        file = resp.get("file")
        for part in (resp.get("stdout"), file.get("content") if isinstance(file, dict) else None, resp.get("content")):
            if isinstance(part, str):
                return part
    return ""


def reply(ev: dict) -> dict | None:
    text = seen_body(ev.get("tool_response"))
    if ev.get("hook_event_name") != "PostToolUse" or not text:
        return None
    top, sid = kit.root(ev), str(ev.get("session_id") or "")
    state = kit.load(top, "seen-turn.json")
    turn = state.get("turn", 0) + 1 if state.get("sid") == sid else 1
    kit.save(top, "seen-turn.json", {"sid": sid, "turn": turn})
    have = {r.get("text") for r in seen_stored(top) if r.get("sid") == sid}
    new = []
    for line in dict.fromkeys(x.strip() for x in text.splitlines()):
        if len(line) >= MIN_LINE and line[:500] not in have:
            new.append(json.dumps({"sid": sid, "turn": turn, "tool": ev.get("tool_name"), "text": line[:500]}))
    path = kit.home(top) / NAME
    if new:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as out:
            out.write("\n".join(new) + "\n")
        lines = path.read_text(encoding="utf-8").splitlines()
        if len(lines) > CAP:
            path.write_text("\n".join(lines[-CAP:]) + "\n", encoding="utf-8")
    return None


def search(top: Path, words: list[str]) -> list[str]:
    found = seen_stored(top)
    sid = found[-1].get("sid") if found else None
    want = [w.lower() for w in words]
    hits = [r for r in found if r.get("sid") == sid and all(w in str(r.get("text")).lower() for w in want)]
    return [f"turn {r['turn']} [{r.get('tool')}]: {r['text']}" for r in hits[-SHOWN:]][::-1]


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda out, sid="s1": {"hook_event_name": "PostToolUse", "cwd": str(top), "session_id": sid, "tool_name": "Bash",
                                "tool_response": {"stdout": out}}
    bad = ["spoke on a hook run"] * (reply(ev("short\nthe installer writes settings.json here")) is not None)
    for n in range(2, 36):
        reply(ev(f"filler output number {n} with nothing special"))
    got = search(top, ["INSTALLER", "settings.json"])
    bad += ["line from 35 turns ago not found"] * (got != ["turn 1 [Bash]: the installer writes settings.json here"])
    bad += ["found a word never seen"] * bool(search(top, ["zebra"]))
    reply(ev("another session mentions the installer too", "s2"))
    bad += ["search crossed sessions"] * (len(search(top, ["installer"])) != 1)
    return kit.report("recall.seen", bad)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--selftest"]:
        sys.exit(selftest())
    if args and args[0] != "--hook":
        print("\n".join(search(kit.root({}), args)) or "not seen in this session")
    else:
        kit.run(reply)
