"""SessionStart hook: put the forced languages' rules in context, every time. Installed by skills.forced as
.claude/hooks/forced_rules.py. Standard library only.

A listed skill is used only when Claude chooses it. This hook gives Claude the rules of each language in
.claude/forced/ (one `<name>.md` each, the vault page without its front matter) at every start, /clear, resume
and compaction, so the language is applied without anyone choosing it. Each language is cut at EACH bytes, the
whole at CAP, because every start pays for it. subagents.base, when installed, hands the same text to subagents.

    --selftest
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = next((p for p in HERE.parents if (p / ".claude").is_dir()), HERE.parent)
EACH = 6_000
CAP = 16_000
HEAD = ("Forced languages of this workspace (skills.forced): apply each one below from now on, without being "
        "asked, within the scope its own rules give. They stay on after a compaction or a /clear.\n")


def cut(body: str, limit: int, rest: str) -> str:
    """The body whole, or its lines up to limit characters, then a marker that says where the rest is."""
    if len(body) <= limit:
        return body
    marker = f"\n(cut; the rest: {rest})\n"
    head = body[:limit - len(marker)]
    end = head.rfind("\n")
    return (head[:end] if end > 0 else head) + marker


def text(root: Path) -> str:
    pages = sorted((root / ".claude" / "forced").glob("*.md"))
    parts = [f"\n## {page.stem} (forced)\n" + cut(page.read_text(encoding="utf-8"), EACH, f".claude/forced/{page.name}")
             for page in pages]
    return cut(HEAD + "".join(parts), CAP, ".claude/forced/") if parts else ""


def selftest() -> int:
    bad = []
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bad += ["printed something with no language forced"] * (text(root) != "")
        (root / ".claude" / "forced").mkdir(parents=True)
        (root / ".claude" / "forced" / "b.md").write_text("rule B", encoding="utf-8")
        (root / ".claude" / "forced" / "a.md").write_text("rule A" + "x" * 10_000, encoding="utf-8")
        out = text(root)
        bad += ["a language is missing"] * ("rule A" not in out or "rule B" not in out)
        bad += ["not in name order"] * (out.find("## a") > out.find("## b"))
        bad += ["one language was not cut at EACH"] * ("x" * EACH in out)
        bad += ["a cut language ends mid-line, with no marker"] * ("rule A" + "x" * 10 + "\n" in out and "(cut; the rest: .claude/forced/a.md)" not in out)
        bad += ["the whole was not cut at CAP"] * (len(out) > CAP)
        for name in ("c", "d"):
            (root / ".claude" / "forced" / f"{name}.md").write_text("".join(f"line {n}\n" for n in range(3_000)), encoding="utf-8")
        out = text(root)
        bad += ["the whole is over CAP"] * (len(out) > CAP)
        bad += ["the whole cut at CAP has no marker at its end"] * (not out.endswith("(cut; the rest: .claude/forced/)\n"))
    for item in bad:
        print("  " + item)
    print("FORCED RULES FAILED" if bad else "FORCED RULES OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    said = text(ROOT)
    if said:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": said}}))
