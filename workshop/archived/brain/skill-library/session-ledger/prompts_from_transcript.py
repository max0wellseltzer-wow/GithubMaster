"""prompts_from_transcript - Max's genuine prompts from a Claude Code transcript, INCLUDING the ones typed mid-turn.

A Claude Code transcript is JSON lines. Max's prompts arrive in three shapes:
  * `type: "user"` records whose message.content is a string, or a list of text blocks (not tool_result blocks);
  * `type: "attachment"` records with attachment.type == "queued_command" and the text in attachment.prompt
    (string or text blocks) - a prompt typed while Claude was mid-turn arrives ONLY this way (2026-10-15: 52 of 114);
  * `type: "queue-operation"` records with operation "enqueue" and the text in content (an older shape).
Dropped: tool results, isMeta / isCompactSummary records, command echoes and system notices (text starting with "<",
which covers <task-notification> and Monitor events), "This session is being continued..." summaries, and exact
repeats. With --against, prompts already present in an archive (whitespace-normalised) are dropped too.

    python prompts_from_transcript.py <session>.jsonl [--last N] [--since 2026-10-15T14:00] [--against MAX_PROMPTS.md]
                                      [--out new_prompts.md] [--count]
    python prompts_from_transcript.py --selftest

Each prompt prints as `### L<jsonl line> <timestamp> [mid-turn]` then the verbatim text (credentials redacted with
session-ledger's redact() when prompt_ledger.py sits beside this file, else a built-in minimal redactor).
--count prints only the totals by shape (safe to paste anywhere). Stdlib only; reads the transcript only.
"""
from __future__ import annotations

import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

try:
    from prompt_ledger import redact as _ledger_redact   # session-ledger's redactor, when installed beside it

    def redact(text):
        out = _ledger_redact(text)                # prompt_ledger.redact returns (text, count)
        return out[0] if isinstance(out, tuple) else out
except ImportError:
    _SECRETISH = [re.compile(p) for p in (r"\b[PA]K[A-Z0-9]{18,24}\b", r"\bsk-[A-Za-z0-9_\-]{16,}",
                                          r"Bearer\s+[A-Za-z0-9._\-]{16,}",
                                          r"(?i)\b(key|secret|token|password)\b(\s*[:=]\s*)\S{12,}")]

    def redact(text):
        for rx in _SECRETISH:
            text = rx.sub("[REDACTED: credential]", text)
        return text

_SKIP_START = ("<", "This session is being continued", "Caveat:", "[Request interrupted")


def _text(content) -> str | None:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
            return None
        return "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    return None


def extract(jsonl: Path) -> list:
    """[(line_no, timestamp, shape, text)] in transcript order."""
    out, seen = [], set()
    with Path(jsonl).open(encoding="utf-8", errors="replace") as fh:
        for n, raw in enumerate(fh, 1):
            if '"user"' not in raw and '"attachment"' not in raw and '"queue-operation"' not in raw:
                continue
            try:
                r = json.loads(raw)
            except ValueError:
                continue
            t, shape, text = r.get("type"), None, None
            if t == "user" and not r.get("isMeta") and not r.get("isCompactSummary"):
                shape, text = "user", _text((r.get("message") or {}).get("content"))
            elif t == "attachment" and isinstance(r.get("attachment"), dict) \
                    and r["attachment"].get("type") == "queued_command":
                shape, text = "mid-turn", _text(r["attachment"].get("prompt"))
            elif t == "queue-operation" and r.get("operation") == "enqueue":
                shape, text = "mid-turn(queue-op)", _text(r.get("content"))
            if not text or not text.strip() or text.lstrip().startswith(_SKIP_START) or text in seen:
                continue
            seen.add(text)
            out.append((n, r.get("timestamp", ""), shape, text))
    return out


def _norm(s: str) -> str:
    return " ".join(s.split())


def not_in_archive(prompts: list, archive: Path) -> list:
    have = _norm(Path(archive).read_text(encoding="utf-8", errors="replace"))
    return [p for p in prompts if _norm(redact(p[3])) not in have and _norm(p[3]) not in have]


def render(prompts: list) -> str:
    parts = []
    for n, ts, shape, text in prompts:
        tag = " [mid-turn]" if shape.startswith("mid-turn") else ""
        parts.append(f"### L{n} {ts}{tag}\n{redact(text).rstrip()}\n")
    return "\n".join(parts)


def main(argv: list) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if not argv:
        print(__doc__)
        return 2
    opts, flags, i = {}, set(), 1
    while i < len(argv):
        if argv[i] == "--count":
            flags.add("count")
            i += 1
        else:
            opts[argv[i]] = argv[i + 1]
            i += 2
    ps = extract(Path(argv[0]))
    if "--since" in opts:
        ps = [p for p in ps if p[1] >= opts["--since"]]
    if "--against" in opts:
        ps = not_in_archive(ps, Path(opts["--against"]))
    if "--last" in opts:
        ps = ps[-int(opts["--last"]):]
    if "count" in flags:
        by = {}
        for p in ps:
            by[p[2]] = by.get(p[2], 0) + 1
        print("PROMPTS " + " ".join(f"{k}={v}" for k, v in sorted(by.items())) + f" total={len(ps)}")
        return 0
    text = render(ps)
    if "--out" in opts:
        Path(opts["--out"]).write_text(text, encoding="utf-8", newline="")
        print(f"wrote {len(ps)} prompt(s) to {opts['--out']}")
    else:
        print(text)
    return 0


def _selftest() -> bool:
    ok = {}
    t = Path(tempfile.mkdtemp(prefix="pft_"))
    recs = [
        {"type": "user", "timestamp": "2026-10-15T14:00:00Z", "message": {"content": "remove D70 now"}},
        {"type": "assistant", "message": {"content": [{"type": "text", "text": "ok"}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "content": "x"}]}},
        {"type": "user", "isMeta": True, "message": {"content": "meta"}},
        {"type": "user", "message": {"content": "<command-name>/model</command-name>"}},
        {"type": "attachment", "timestamp": "2026-10-15T14:05:00Z",
         "attachment": {"type": "queued_command", "prompt": "I told you to delete it goofy"}},
        {"type": "attachment", "attachment": {"type": "queued_command",
                                              "prompt": "<task-notification>done</task-notification>"}},
        {"type": "attachment", "attachment": {"type": "queued_command",
                                              "prompt": [{"type": "text", "text": "so no D70?"}]}},
        {"type": "attachment", "attachment": {"type": "file", "prompt": "not a prompt"}},
        {"type": "queue-operation", "operation": "enqueue", "content": "old shape mid-turn"},
        {"type": "user", "message": {"content": [{"type": "text", "text": "remove D70 now"}]}},     # repeat
        {"type": "user", "message": {"content": "my key: PKABCDEFGHIJKLMNOPQRST here"}},
    ]
    j = t / "s.jsonl"
    j.write_text("\n".join(json.dumps(r) for r in recs) + "\nnot json\n", encoding="utf-8")
    ps = extract(j)
    texts = [p[3] for p in ps]
    ok["user text + queued_command (string and blocks) + queue-operation prompts are found, in order"] = texts == [
        "remove D70 now", "I told you to delete it goofy", "so no D70?", "old shape mid-turn",
        "my key: PKABCDEFGHIJKLMNOPQRST here"]
    ok["mid-turn prompts are tagged by shape"] = [p[2] for p in ps][:4] == ["user", "mid-turn", "mid-turn",
                                                                             "mid-turn(queue-op)"]
    ok["line numbers are the transcript's (1-based)"] = [p[0] for p in ps][:2] == [1, 6]
    arch = t / "MAX_PROMPTS.md"
    arch.write_text("### P1\r\nremove  D70\r\nnow\r\n", encoding="utf-8")
    ok["--against drops prompts already archived (whitespace/CRLF-insensitive)"] = (
        [p[3] for p in not_in_archive(ps, arch)][0] == "I told you to delete it goofy")
    out = render(ps)
    ok["rendered prompts carry [mid-turn] and redact a key-shaped string"] = (
        "[mid-turn]" in out and "PKABCDEFGHIJKLMNOPQRST" not in out)
    shutil.rmtree(t, ignore_errors=True)
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
