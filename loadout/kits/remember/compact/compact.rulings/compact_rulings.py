"""compact.rulings: after a compaction, give back the owner's own rulings, word for word.

    SessionStart (source compact) hook:  python -S -B .claude/hooks/compact_rulings.py --hook
    python compact_rulings.py --selftest

A compaction summary loses rulings ("never push", "only use uv"). On SessionStart with source=compact this reads the
transcript, takes the owner's last 30 typed prompts, and returns, as typed and without repeats, each line that holds
never, always, only, must, don't, do not or not allowed, capped at 1500 bytes (cut at a line end, then "[...]").
What is the owner's: a user row typed as text. Not: a tool result (a user row too, in the transcript), the compaction's own
summary (isCompactSummary), the assistant's rows, and machine-delivered prompt text (hookkit.from_person). Silent when
the source is not compact or no line rules. Env GHM_KEEP_PROMPTS and GHM_KEEP_BYTES replace 30 and 1500.
Cost every session: none at start-up (a hook run on SessionStart, which answers only after a compaction); after one, at
most 1500 bytes (~400 tokens) once. Measured: not measured.
Origin: Forge (max0wellseltzer-wow/forge), forge/pieces/keep.py; Forge sources S130 S144 S155 S156 S157 S444 S270
(docs/06-sources.md: rulings lost at compaction). Beside compact.base, which saves the newest owner words before the summary and gives them back whole (all of them, not only the lines that rule); this one picks the ruling lines of the last 30 prompts.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

RULE = re.compile(r"(?i)\b(never|always|only|must|don'?t|do not|not allowed)\b")


def typed(rows: list) -> list[str]:
    """The owner's typed prompts, oldest first."""
    out = []
    for rec in rows:
        if rec.get("type") != "user" or rec.get("isCompactSummary"):
            continue
        message = rec.get("message")
        content = message.get("content") if isinstance(message, dict) else None
        if isinstance(content, str):
            out.append(kit.from_person(content))
        elif isinstance(content, list) and not any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
            out.append(kit.from_person(" ".join(str(c.get("text", "")) for c in content if isinstance(c, dict))))
    return out


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "SessionStart" or ev.get("source") != "compact":
        return None
    last, cap = int(os.environ.get("GHM_KEEP_PROMPTS") or 30), int(os.environ.get("GHM_KEEP_BYTES") or 1500)
    lines = []
    for text in typed(kit.transcript(ev))[-last:]:
        for line in text.splitlines():
            line = line.strip()
            if line and RULE.search(line) and f"- {line}" not in lines:
                lines.append(f"- {line}")
    if not lines:
        return None
    body = "\n".join(lines)
    if len(body.encode("utf-8")) > cap:
        body = body.encode("utf-8")[:cap].decode("utf-8", "ignore").rsplit("\n", 1)[0] + "\n[...]"
    return kit.context("SessionStart", "The owner's own rulings from before the compaction, word for word:\n" + body)


def selftest() -> int:
    import json
    import tempfile
    top, bad = kit.sandbox(), []
    user = lambda content, **more: {"type": "user", "message": {"role": "user", "content": content}, **more}  # noqa: E731
    def say(rows, source="compact", **env):
        log = Path(tempfile.mkdtemp(dir=top)) / "t.jsonl"
        log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            got = reply({"hook_event_name": "SessionStart", "source": source, "cwd": str(top), "transcript_path": str(log)})
        finally:
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.update({k: v})
        return got and got["hookSpecificOutput"]["additionalContext"]
    got = say([user("fine\nnever push to main\nok"), user("Don't touch config/")])
    bad += ["rulings not given word for word"] * (not (got and "- never push to main" in got and "- Don't touch config/" in got))
    bad += ["a line without a ruling was given"] * ("fine" in str(got) or "- ok" in str(got))
    bad += ["spoke on a start"] * bool(say([user("never x")], source="startup"))
    bad += ["spoke with no ruling"] * bool(say([user("hello there")]))
    bad += ["a tool result counted"] * bool(say([user([{"type": "tool_result", "tool_use_id": "1", "content": "never mind this output"}])]))
    bad += ["the compaction summary counted"] * bool(say([user("never x", isCompactSummary=True)]))
    bad += ["an assistant row counted"] * bool(say([{"type": "assistant", "message": {"content": "never mind"}}]))
    bad += ["typed text blocks not counted"] * ("- only use uv" not in str(say([user([{"type": "text", "text": "only use uv"}])])))
    bad += ["a machine notice counted"] * bool(say([user("<task-notification>never x</task-notification>")]))
    bad += ["a repeat was given twice"] * (str(say([user("never x"), user("never x")])).count("- never x") != 1)
    bad += ["only the last 30 prompts"] * bool(say([user("never old")] + [user("hi")] * 30))
    many = say([user(f"never do thing number {n:03d} ever, and never ask twice about it, ever again")for n in range(40)])
    bad += ["not capped at 1500 bytes"] * (not many or len(many.split(":\n", 1)[1].encode()) > 1500 + 6 or not many.endswith("[...]"))
    bad += ["cap setting ignored"] * ("[...]" not in str(say([user("never a"), user("never b")], GHM_KEEP_BYTES="10")))
    return kit.report("compact.rulings", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
