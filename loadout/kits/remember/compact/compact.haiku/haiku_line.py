"""haiku_line: a haiku-5-5 session about to cross 100,000 tokens is stopped once, before the message is sent.

    UserPromptSubmit hook:  python -S -B .claude/hooks/haiku_line.py
    python haiku_line.py --selftest

Claude Code's own price table (read by workshop/bench/price.py from its binary) prices a haiku-5-5 request whose
prompt is over 100,000 tokens at 5 times: input, cache reads, cache writes and output. No other model has that line.
A repo's compaction window is one number for every model: GithubMaster's is 300,000 (compact.window, chosen for
opus and fable), so a haiku session there pays 5x from 100,000 until it compacts near 268,000.
Measured (ticket 22 wave 9, the compact job, haiku, 3 v 3, every run 12/12): the window at 100,000 $0.0624; the
repo's own window $0.2691, +313%, 87% of it in requests over 100,000.
What it does: when the newest request of THIS session was a haiku one of LINE tokens or more (90,000: one more turn
can add 10,000), the message is blocked (a blocked prompt is not sent: it costs nothing) and Max is told to /compact
first. Once a session: what he sends next goes through, the same message or another, before a /compact or after it:
the choice stays his. (Until 2026-12-24 every new message was stopped again, and the first one after a /compact was
told the size before it.) Any other model, a smaller session, or one just compacted: nothing happens (one process, the
transcript's last 2 MB read). A single long turn that crosses the line is not seen: it speaks only at a message.
"""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path


def number(name: str, usual: int) -> int:
    """A limit from the environment; words in its place keep the usual one (a hook that ends in a traceback guards nothing)."""
    try:
        return int(os.environ.get(name) or usual)
    except ValueError:
        return usual


LINE = number("GHM_HAIKU_LINE", 90000)
PRICE_LINE = 100000


def newest(transcript: str) -> tuple:
    """(model, prompt tokens) of the newest assistant request in the transcript's last 2 MB; no size after a compaction,
    until the next request shows the new one."""
    model, size = "", 0
    try:
        with open(transcript, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 2_000_000))
            for raw in f:
                if b'"usage"' not in raw and b'compact_boundary' not in raw:
                    continue
                try:
                    row = json.loads(raw)
                    if row.get("subtype") == "compact_boundary":
                        size = 0
                    msg = row.get("message") or {}
                    msg = {} if row.get("isSidechain") or not isinstance(msg, dict) else msg
                except (ValueError, AttributeError):
                    continue
                use = msg.get("usage") or {}
                got = sum(use.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
                if got:
                    model, size = str(msg.get("model") or model), got
    except (OSError, TypeError):
        pass
    return model, size


def seen(session: str) -> bool:
    """True when this session was stopped here before (so everything goes through). Records it otherwise."""
    mark = Path(tempfile.gettempdir()) / f"haiku-line-{hashlib.sha1(session.encode()).hexdigest()[:12]}"
    try:
        if mark.is_file():
            return True
        mark.write_text("told")
    except OSError:
        return True     # no state: never block twice
    return False


def verdict(event: dict) -> dict | None:
    model, size = newest(event.get("transcript_path") or "")
    if "haiku" not in model or size < LINE or seen(str(event.get("session_id") or "?")):
        return None
    over = "is over" if size > PRICE_LINE else "is close to"
    return {"decision": "block", "reason":
            f"haiku-line: this haiku session's last request was {size:,} tokens, which {over} 100,000. Past 100,000 "
            f"every haiku-5-5 request costs 5 times (Claude Code's price table). Type /compact first, then send your "
            f"message again (or /clear and start fresh). To go on as it is, just send it again: this is said once."}


def main() -> int:
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    got = verdict(event if isinstance(event, dict) else {})
    if got:
        print(json.dumps(got))
    return 0


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as t:
        tr = Path(t) / "s.jsonl"

        def write(model, size):
            row = {"type": "assistant", "message": {"model": model, "usage": {
                "input_tokens": 2, "cache_read_input_tokens": size - 2, "cache_creation_input_tokens": 0}}}
            tr.write_text(json.dumps({"type": "user"}) + "\n" + json.dumps(row) + "\n")
        ev = {"transcript_path": str(tr), "session_id": f"selftest-{os.getpid()}", "prompt": "go on"}
        write("claude-haiku-5-5", 95000)
        first = verdict(ev)
        bad += ["a haiku session at 95,000 was not stopped"] * (not first or first.get("decision") != "block")
        bad += ["the same message sent again was stopped"] * (verdict(ev) is not None)
        bad += ["a new message in a session that was told was stopped"] * (verdict({**ev, "prompt": "other"}) is not None)
        bad += ["another session was not stopped"] * (verdict({**ev, "session_id": f"selftest-b-{os.getpid()}"}) is None)
        tr.write_text(tr.read_text() + json.dumps({"type": "system", "subtype": "compact_boundary"}) + "\n")
        bad += ["a session just compacted was stopped"] * (verdict({**ev, "session_id": f"selftest-c-{os.getpid()}"}) is not None)
        write("claude-opus-5-5", 95000)
        helper = {"type": "assistant", "isSidechain": True, "message": {"model": "claude-haiku-5-5", "usage": {"input_tokens": 95000}}}
        tr.write_text(tr.read_text() + json.dumps(helper) + "\n")
        bad += ["a haiku helper's request was taken for the session's"] * (verdict({**ev, "session_id": f"selftest-d-{os.getpid()}"}) is not None)
        write("claude-opus-5-5", 250000)
        bad += ["an opus session was stopped"] * (verdict(ev) is not None)
        write("claude-haiku-5-5", 60000)
        bad += ["a small haiku session was stopped"] * (verdict(ev) is not None)
        bad += ["a missing transcript was not let through"] * (verdict({"prompt": "x"}) is not None)
    for name in "", "b-", "c-", "d-":            # leave no state behind
        key = hashlib.sha1(f"selftest-{name}{os.getpid()}".encode()).hexdigest()[:12]
        (Path(tempfile.gettempdir()) / f"haiku-line-{key}").unlink(missing_ok=True)
    for b in bad:
        print("  " + b)
    print("HAIKU LINE FAILED" if bad else "HAIKU LINE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main())
