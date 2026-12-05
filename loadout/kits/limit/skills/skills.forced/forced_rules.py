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


def text(root: Path) -> str:
    pages = sorted((root / ".claude" / "forced").glob("*.md"))
    parts = [f"\n## {page.stem} (forced)\n" + page.read_text(encoding="utf-8")[:EACH] for page in pages]
    return (HEAD + "".join(parts))[:CAP] if parts else ""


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
        bad += ["HEAD text changed"] * (not out.startswith(HEAD) or out[len(HEAD):len(HEAD) + 15] != "\n## a (forced)\n")
        for n in "cdefg":
            (root / ".claude" / "forced" / f"{n}.md").write_text(n * 10_000, encoding="utf-8")
        big = text(root)
        bad += ["total not cut at CAP"] * (len(big) != CAP)
        bad += ["cap kept the late files"] * ("## g (forced)" in big or not big.startswith(HEAD))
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
