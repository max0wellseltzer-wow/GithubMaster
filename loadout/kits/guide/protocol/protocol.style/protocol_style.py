"""Stop check for protocol.style: a substantial reply under a protocol output style must carry that protocol's
required lines; one that lacks them is sent back once, naming what is missing.

    Stop hook:   python -S -B .claude/hooks/protocol_style.py --hook
    python protocol_style.py check <protocol> <file>     dry run: what a reply in <file> lacks (exit 1 if anything)
    python protocol_style.py --selftest

The protocol in force is the workspace's outputStyle (.claude/settings.local.json wins over settings.json): Crucible,
Controlled Fire or Keystone; any other style, silent. A reply under SUBSTANTIAL characters (a question back, a
one-line answer) is not held to it. Sent back at most once per stop chain (stop_hook_active): the session is never
looped. The reply is the event's last_assistant_message, else the transcript's last assistant text.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SUBSTANTIAL = 800
LABEL = (r"\bS[0-3]\b", "a grade S0-S3 on at least one claim")
REQUIRED = {
    "Crucible": [LABEL, (r"FIXED POINT REACHED|\bNOT REACHED\b", "a closing FIXED POINT REACHED or NOT REACHED line")],
    "Controlled Fire": [(r"Controlled Fire active", "the opening line 'Controlled Fire active.'"),
                        (r"Controlled objects\s*:", "a 'Controlled objects:' line"),
                        (r"Single gate\s*:", "a 'Single gate:' line"),
                        (r"Gate closed\s*:|Next gate\s*:", "a closing 'Gate closed:' or 'Next gate:' line"), LABEL],
    "Keystone": [(r"(?m)^\W*Target\s*:", "a 'Target:' line"), (r"(?m)^\W*Proof first\s*:", "a 'Proof first:' line"),
                 (r"(?m)^\W*Attack\s*:", "an 'Attack:' line"), (r"(?m)^\W*Next\s*:", "a 'Next:' line"), LABEL],
}


def protocol(top: Path) -> str:
    style = ""
    for name in ("settings.json", "settings.local.json"):          # local last: it wins
        try:
            style = json.loads((top / ".claude" / name).read_text(encoding="utf-8-sig")).get("outputStyle") or style
        except (OSError, ValueError, AttributeError):
            pass
    return style if style in REQUIRED else ""


def missing(name: str, reply: str) -> list:
    if name not in REQUIRED or len(reply) < SUBSTANTIAL:
        return []
    return [what for pattern, what in REQUIRED[name] if not re.search(pattern, reply)]


def protocol_reply(ev: dict) -> str:
    if isinstance(ev.get("last_assistant_message"), str):
        return ev["last_assistant_message"]
    for row in reversed(kit.transcript(ev)):
        msg = row.get("message") or {}
        if isinstance(msg, dict) and msg.get("role") == "assistant":
            parts = msg.get("content")
            text = parts if isinstance(parts, str) else "".join(p.get("text", "") for p in parts or [] if isinstance(p, dict))
            if text.strip():
                return text
    return ""


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    name = protocol(kit.root(ev))
    lacks = missing(name, protocol_reply(ev)) if name else []
    if not lacks:
        return None
    return kit.block(f"[protocol.style] This workspace runs the {name} protocol; the reply lacks: " + "; ".join(lacks)
                     + ". Add them (one short block is enough), then stop.")


def selftest() -> int:
    top = kit.sandbox()
    (top / ".claude").mkdir(exist_ok=True)
    pad = "x " * SUBSTANTIAL
    ev = lambda text, **kw: {"hook_event_name": "Stop", "cwd": str(top), "last_assistant_message": text, **kw}  # noqa: E731
    bad = ["spoke with no protocol style"] * (reply(ev(pad)) is not None)
    (top / ".claude" / "settings.json").write_text('{"outputStyle": "Crucible"}', encoding="utf-8")
    bad += ["a bare long reply under Crucible passed"] * (reply(ev(pad)) is None)
    bad += ["a short reply was held"] * (reply(ev("Which file?")) is not None)
    bad += ["a complete Crucible reply was held"] * (reply(ev(pad + "\nThe fix is S1.\nFIXED POINT REACHED")) is not None)
    bad += ["held twice in one stop chain"] * (reply(ev(pad, stop_hook_active=True)) is not None)
    (top / ".claude" / "settings.local.json").write_text('{"outputStyle": "Keystone"}', encoding="utf-8")
    said = (reply(ev(pad + "\nS1\nFIXED POINT REACHED")) or {}).get("reason", "")
    bad += ["settings.local.json did not win, or Keystone's lines were not named"] * ("Keystone" not in said or "Proof first" not in said)
    full = pad + "\nTarget: a\nProof first: red\nBuilt: b\nAttack: c (S1)\nNext: d\n"
    bad += ["a complete Keystone report was held"] * (reply(ev(full)) is not None)
    fire = "Controlled Fire active.\nControlled objects: a.py\nSingle gate: tests pass\n" + pad + "S1\nNext gate: run x"
    bad += ["a complete Controlled Fire reply was judged wrong"] * (missing("Controlled Fire", fire) != [] or missing("Controlled Fire", pad) == [])
    (top / ".claude" / "settings.local.json").write_text('{"outputStyle": "Max"}', encoding="utf-8")
    bad += ["a style that is no protocol was held"] * (reply(ev(pad)) is not None)
    for style in ("crucible.md", "fire.md", "keystone.md"):
        text = (HERE / style).read_text(encoding="utf-8") if (HERE / style).is_file() else ""
        name = re.search(r"(?m)^name: (.+)$", text)
        bad += [f"{style}: its name is not a protocol this check knows"] * (not name or name.group(1).strip() not in REQUIRED)
    return kit.report("PROTOCOL STYLE", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["check"] and len(sys.argv) == 4:
        lacks = missing(sys.argv[2], Path(sys.argv[3]).read_text(encoding="utf-8", errors="replace"))
        print("\n".join(lacks) or "all required lines present (or the reply is short)")
        sys.exit(1 if lacks else 0)
    kit.run(reply)
