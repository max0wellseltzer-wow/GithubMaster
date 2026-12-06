"""handoff.redact: masks secret-looking keys in a handoff before it is kept, so no key reaches a handoff file.

Card 257, bred from sleep.handoff x secret scanning.

    python -S -B .claude/hooks/handoff_redact.py --hook     Stop: rewrites handoff.md and docs/handoff.md in place
    python -S -B .claude/hooks/handoff_redact.py FILE       by hand: masks FILE in place, prints each kind it masked
    python -S -B .claude/hooks/handoff_redact.py --selftest

Eight patterns: AWS access key, GitHub token, Anthropic key, OpenAI-style key, Slack token, Google API key, a private
key block, and a password, token or secret assigned a value. Each match becomes [redacted:kind]; no other byte changes.
Why: sleep.handoff (remember) copies a handoff into places a key must not go, and secret scanners find keys by pattern
(far). Grafted onto sleep.handoff's file, so the child keeps the handoff and drops the key. Install: install.py <repo>.
Cost every session: 0 at start; one run per Stop, a read of two small files and a rewrite only when a key is found.
Measured: not measured. Dies if the workspace already blocks keys before they reach a handoff.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILES = ("handoff.md", "docs/handoff.md")
PATTERNS = [
    ("aws", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("github", re.compile(r"gh[pousr]_[A-Za-z0-9]{36}")),
    ("anthropic", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("openai", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("slack", re.compile(r"xox[abprs]-[A-Za-z0-9-]{10,}")),
    ("google", re.compile(r"AIza[0-9A-Za-z_-]{35}")),
    ("private-key", re.compile(r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")),
    ("assignment", re.compile(r"(?i)(?:password|passwd|secret|token)\s*[:=]\s*\S{8,}")),
]


def mask(text: str) -> tuple[str, list]:
    """The text with every key masked, and the kinds found, in order."""
    kinds = []
    for kind, pattern in PATTERNS:
        text, hits = pattern.subn(f"[redacted:{kind}]", text)
        kinds += [kind] * hits
    return text, kinds


def redact_file(path: Path) -> list:
    """Masks one file in place when it holds a key; returns the kinds masked ([] when none or no file)."""
    try:
        before = path.read_text(encoding="utf-8")
    except OSError:
        return []
    after, kinds = mask(before)
    if kinds and after != before:
        path.write_text(after, encoding="utf-8")
    return kinds


def reply(ev: dict) -> dict | None:
    """Stop: masks the handoff files of this checkout. Silent always: the masking is the whole answer."""
    top = kit.root(ev)
    for name in FILES:
        redact_file(top / name)
    return None


def selftest() -> int:
    bad = []
    planted = "key AKIA" + "A" * 16 + " and ghp_" + "b" * 36 + " and token: hunter2hunter2"
    masked, kinds = mask(planted)
    bad += ["AWS key not masked"] * ("AKIA" in masked)
    bad += ["GitHub token not masked"] * ("ghp_" in masked)
    bad += ["assignment not masked"] * ("hunter2" in masked)
    bad += ["kinds wrong: " + ",".join(kinds)] * (kinds != ["aws", "github", "assignment"])
    clean = "# Handoff\n\nWe fixed the parser. Next: tests.\n"
    bad += ["clean text changed"] * (mask(clean)[0] != clean)
    top = kit.sandbox()
    (top / "handoff.md").write_text(planted + "\n", encoding="utf-8")
    reply({"hook_event_name": "Stop", "cwd": str(top)})
    bad += ["Stop hook left the key in handoff.md"] * ("AKIA" in (top / "handoff.md").read_text(encoding="utf-8"))
    return kit.report("HANDOFF REDACT", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] and sys.argv[1] != "--hook":
        found = redact_file(Path(sys.argv[1]))
        print("redacted: " + ", ".join(found) if found else "no key found")
        sys.exit(0)
    kit.run(reply)
