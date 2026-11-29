"""Momentum packet: the trail a session leaves, cut from its own transcript, so the next session (or this one after
compaction) can pick the thread up at once.

    python momentum.py snapshot [--transcript FILE] [--prompts 8] [--out MOMENTUM.md] [--thread THREAD.md] [--ledger L.md]
    python momentum.py latest                         # print the newest transcript path for this user

What it extracts (mechanically, nothing guessed):
  - the last N prompts Max typed, verbatim (key-like strings redacted);
  - the assistant's last visible message (where it said it stood);
  - commitments it made in its last messages ("next", "still open", "waiting on", "I'll") - each must be re-checked;
  - files it wrote or edited, newest first;
  - background jobs it started whose completion notice never arrived (possibly still running, or lost);
  - the hand-written THREAD file, if given: the why, the hypothesis, the next moves, the ideas in flight.
The mechanical part cannot hold intent. The THREAD section is what carries momentum; write it before it is needed.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

sys.dont_write_bytecode = True                      # importing a sibling must not leave __pycache__ in its folder
SK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SK / "transcript-miner" / "scripts"))

# transcript parsing shared with transcript-miner (one copy of the redaction rules, in digest.py)
from digest import ASSIGNED, SECRET, collapse_command, redact, text_of  # noqa: E402,F401

PROJECTS = Path.home() / ".claude" / "projects"
PROMISE = re.compile(r"\b(next(?: step)?|still open|waiting (?:on|for)|pending|i'll|i will|not (?:yet )?(?:built|done|run|landed)|"
                     r"todo|queued|blocked)\b", re.I)


def latest() -> Path | None:
    found = sorted(PROJECTS.glob("*/*.jsonl"), key=lambda p: p.stat().st_mtime)
    return found[-1] if found else None


def is_typed_prompt(content) -> bool:
    """A prompt Max typed: not a tool result, not a system reminder or a task notice on its own."""
    if isinstance(content, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
        return False
    t = re.sub(r"<system-reminder>.*?</system-reminder>", "", text_of(content), flags=re.S).strip()
    return bool(t) and "<task-notification>" not in t and not t.startswith("This session is being continued")


def read(path: Path) -> dict:
    prompts: list[tuple[str, str]] = []
    said: list[str] = []
    touched: list[str] = []
    started: dict[str, str] = {}
    finished: set[str] = set()
    queued: set[str] = set()
    for raw in path.open(encoding="utf-8", errors="replace"):
        # completion notices arrive in several record types; match them on the raw line
        finished.update(re.findall(r"<task-id>(\w+)</task-id>.*?<status>(?:completed|failed|killed)", raw))
        try:
            rec = json.loads(raw)
        except ValueError:
            continue
        if rec.get("isSidechain"):
            continue
        msg = rec.get("message") or {}
        content = msg.get("content")
        att = rec.get("attachment") if rec.get("type") == "attachment" else None
        if (isinstance(att, dict) and att.get("type") == "queued_command" and att.get("commandMode") == "prompt"
                and (att.get("origin") or {}).get("kind", "human") == "human" and isinstance(att.get("prompt"), str)):
            t = att["prompt"].strip()               # typed while Claude worked (2026-10-27: was skipped)
            if t and t not in queued:
                queued.add(t)
                prompts.append((rec.get("timestamp", "")[:16], t))
        elif msg.get("role") == "user":
            whole = text_of(content)
            if isinstance(content, list):
                for b in content:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        m = re.search(r"with ID: (\w+)", text_of(b.get("content")))
                        if m and b.get("tool_use_id") in started:
                            started[m.group(1)] = started.pop(b["tool_use_id"])
            if is_typed_prompt(content):
                t = collapse_command(re.sub(r"<system-reminder>.*?</system-reminder>", "", whole, flags=re.S).strip())
                if t not in queued and (not prompts or prompts[-1][1] != t):   # a re-delivered prompt is shown once
                    prompts.append((rec.get("timestamp", "")[:16], t))
        elif msg.get("role") == "assistant" and isinstance(content, list):
            for b in content:
                if b.get("type") == "text" and b.get("text", "").strip():
                    said.append(b["text"].strip())
                elif b.get("type") == "tool_use":
                    inp = b.get("input") or {}
                    if b.get("name") in ("Write", "Edit") and inp.get("file_path"):
                        touched.append(inp["file_path"])
                    if inp.get("run_in_background"):
                        started[b.get("id", "")] = str(inp.get("description") or inp.get("command", ""))[:120]
    open_jobs = {k: v for k, v in started.items() if k not in finished and not k.startswith("toolu_")}
    return {"prompts": prompts, "said": said, "touched": list(dict.fromkeys(reversed(touched))), "open_jobs": open_jobs}


def promises(said: list[str], last: int = 6) -> list[str]:
    out: list[str] = []
    for text in said[-last:]:
        for line in text.splitlines():
            line = line.strip(" -*")
            if PROMISE.search(line) and 12 < len(line) < 400 and line not in out:
                out.append(line)
    return out


def render(path: Path, data: dict, n: int, thread: str | None) -> str:
    now = datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC")
    parts = [f"# Momentum packet ({now})", f"Source transcript: `{path}`",
             "Restore order: THREAD -> last prompts -> where I stood -> re-check every commitment and job against reality "
             "(git status, task output, files) -> continue at the first item not done. Do not redo what the evidence shows done.",
             "", "## THREAD (hand-written: why, hypothesis, next moves, ideas in flight)",
             thread.strip() if thread else "_none written: reconstruct it from the sections below before acting, and write it._",
             "", f"## Last {n} prompts from Max (verbatim, key-like strings redacted)"]
    for ts, t in data["prompts"][-n:]:
        parts.append(f"\n**{ts}**\n\n" + "\n".join("> " + ln for ln in redact(t).splitlines()))
    parts += ["", "## Where I stood (my last visible message)", redact(data["said"][-1]) if data["said"] else "_nothing said_",
              "", "## Commitments in my last messages (each one: done? check, do not assume)"]
    parts += [f"- [ ] {redact(p)}" for p in promises(data["said"])] or ["- none found"]
    parts += ["", "## Files I wrote or edited (newest first)"] + [f"- `{f}`" for f in data["touched"][:30]]
    parts += ["", "## Background jobs started without a completion notice (may still run, may be lost)"]
    parts += [f"- {k}: {redact(v)}" for k, v in data["open_jobs"].items()] or ["- none"]
    return "\n".join(parts) + "\n"


def arg(argv: list[str], name: str, default: str | None = None) -> str | None:
    return argv[argv.index(name) + 1] if name in argv else default


def _selftest() -> bool:
    """Hermetic: a synthetic transcript in a temp dir (never a real one). One PASS/FAIL line per check."""
    import contextlib
    import io
    import shutil
    import tempfile

    key = "PK" + "Z9" * 9                                   # planted key-like string that must never reach the packet
    short = "ab12" * 3
    secret_name = "API_" + "TOK" + "EN"

    def rec(role, content, ts="2026-10-12T04:00:00Z"):
        return json.dumps({"timestamp": ts, "message": {"role": role, "content": content}})

    lines = [
        rec("user", f"use {key} and set {secret_name}={short} then build"),
        rec("assistant", [{"type": "text", "text": "Built it. Next I'll land it after the check."},
                          {"type": "tool_use", "id": "toolu_1", "name": "Bash",
                           "input": {"command": "a.bat", "run_in_background": True, "description": "done job"}},
                          {"type": "tool_use", "id": "toolu_2", "name": "Bash",
                           "input": {"command": "b.bat", "run_in_background": True, "description": "lost job"}},
                          {"type": "tool_use", "id": "toolu_3", "name": "Write", "input": {"file_path": "C:/x/old.py"}},
                          {"type": "tool_use", "id": "toolu_4", "name": "Edit", "input": {"file_path": "C:/x/new.py"}}]),
        rec("user", [{"type": "tool_result", "tool_use_id": "toolu_1", "content": "running in background with ID: bJOB1."}]),
        rec("user", [{"type": "tool_result", "tool_use_id": "toolu_2", "content": "running in background with ID: bJOB2."}]),
        json.dumps({"type": "queue", "content": "<task-notification><task-id>bJOB1</task-id><status>completed</status>"}),
        "not json at all {",
        rec("user", "<command-name>/demo</command-name><command-args>go</command-args>\nskill body text\nARGUMENTS: go\nplus this"),
        rec("user", "<command-name>/demo</command-name><command-args>go</command-args>\nskill body text\nARGUMENTS: go\nplus this"),
        rec("user", "<system-reminder>only a reminder</system-reminder>"),
        json.dumps({"type": "attachment", "timestamp": "2026-10-12T04:01:00Z", "attachment": {
            "type": "queued_command", "prompt": "also the readers", "commandMode": "prompt", "origin": {"kind": "human"}}}),
        rec("assistant", [{"type": "text", "text": "ok"}]),
        rec("user", "also the readers"),
        rec("assistant", [{"type": "text", "text": "All set. Still open: the index counts."}]),
    ]
    tmp = Path(tempfile.mkdtemp(prefix="momentum_selftest_"))
    checks: dict[str, bool] = {}
    try:
        src = tmp / "t.jsonl"
        src.write_text("\n".join(lines) + "\n", encoding="utf-8")
        data = read(src)
        checks["read: typed prompts kept, tool results / reminders / re-deliveries / bad lines dropped"] = (
            [t for _, t in data["prompts"]] == [f"use {key} and set {secret_name}={short} then build",
                                                 "/demo go\n\nplus this", "also the readers"])
        checks["read: finished background job dropped, unfinished one kept"] = data["open_jobs"] == {"bJOB2": "lost job"}
        checks["read: touched files newest first"] = data["touched"] == ["C:/x/new.py", "C:/x/old.py"]
        checks["redact: long key-like string and short value assigned to a key name both redacted"] = (
            redact(f"x {key} y") == "x <redacted> y"
            and redact(f"{secret_name}={short};") == f"{secret_name}=<redacted>;")
        checks["promises: commitments found in the last messages"] = promises(data["said"]) == [
            "Built it. Next I'll land it after the check.", "All set. Still open: the index counts."]
        out, ledger, thread = tmp / "M.md", tmp / "LEDGER.md", tmp / "THREAD.md"
        ledger.write_text("# Ledger\n- old", encoding="utf-8")
        thread.write_text("chasing: the planted thread", encoding="utf-8")
        argv = ["snapshot", "--transcript", str(src), "--out", str(out), "--thread", str(thread), "--ledger", str(ledger)]
        with contextlib.redirect_stdout(io.StringIO()):
            rc1, rc2 = main(argv), main(argv)
            rc_missing = main(["snapshot", "--transcript", str(tmp / "none.jsonl")])
            rc_usage = main([])
        text = out.read_text(encoding="utf-8")
        checks["snapshot: planted secrets do NOT leak into the packet"] = (
            key not in text and short not in text and "<redacted>" in text and "skill body text" not in text)
        checks["snapshot: thread leads, open job listed, finished job absent"] = (
            rc1 == 0 and text.index("chasing: the planted thread") < text.index("## Last")
            and "bJOB2: lost job" in text and "bJOB1" not in text)
        led = ledger.read_text(encoding="utf-8").splitlines()
        checks["ledger: one pointer line appended, never twice"] = (
            rc2 == 0 and len(led) == 3 and led[:2] == ["# Ledger", "- old"] and led[2].startswith("- momentum packet "))
        checks["main: missing transcript exits 1, no args exits 2"] = rc_missing == 1 and rc_usage == 2
    except Exception as e:                                   # a crash is a FAIL line, not a traceback
        checks[f"selftest crashed: {type(e).__name__}: {e}"] = False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for name, ok in checks.items():
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    return all(checks.values())


def main(argv: list[str]) -> int:
    if argv and argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if not argv or argv[0] not in ("snapshot", "latest"):
        print(__doc__)
        return 2
    if argv[0] == "latest":
        p = latest()
        print(p or "no transcript found")
        return 0 if p else 1
    src = Path(arg(argv, "--transcript") or latest() or "")
    if not src.is_file():
        print(f"no transcript at {src}")
        return 1
    n = int(arg(argv, "--prompts", "8") or 8)
    thread_path = arg(argv, "--thread")
    thread = Path(thread_path).read_text(encoding="utf-8") if thread_path and Path(thread_path).is_file() else None
    out = Path(arg(argv, "--out", "MOMENTUM.md") or "MOMENTUM.md")
    out.write_text(render(src, read(src), n, thread), encoding="utf-8")
    print(f"{out} written from {src.name}")
    ledger = arg(argv, "--ledger")
    if ledger:
        link_ledger(Path(ledger), out)
    return 0


def link_ledger(ledger: Path, packet: Path) -> bool:
    """Appends one line pointing at the packet to the ledger (once per packet path per day). Returns True if written.
    The ledger is the durable index; the packet is the fast restart. Append-only: nothing in the ledger is rewritten."""
    if not ledger.is_file():
        print(f"no ledger at {ledger}: not linked")
        return False
    day = datetime.now(UTC).strftime("%Y-%m-%d")
    line = f"- momentum packet {day}: `{packet.resolve()}` (thread + last prompts + open commitments; re-check before use)"
    text = ledger.read_text(encoding="utf-8")
    if line in text:
        return False
    with ledger.open("a", encoding="utf-8") as f:
        f.write(("" if text.endswith("\n") else "\n") + line + "\n")
    print(f"linked from {ledger.name}")
    return True


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
