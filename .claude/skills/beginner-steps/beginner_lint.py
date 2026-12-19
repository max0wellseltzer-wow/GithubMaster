"""beginner_lint - check a how-to answer reads as click-by-click steps for someone who has never done it.

Flags (each with the offending text):
  NO_STEPS        no numbered steps (1. 2. 3.) - a how-to answer should be steps, not a paragraph or bullet menu
  INSIDER         registry keys, hex values, API names, flags, file paths in backticks - diagnostics, not instructions
  TOO_MANY_PATHS  more than 2 alternative ways offered ("or", "alternatively") before the main path is given
  CRAMMED_STEP    one step holding 3+ actions ("then ... then", "and then", several "->")
  NO_FALLBACK     no "if ... do not / don't / does not / did not / can't / cannot / nothing" line telling them what to
                  do when it fails
Exit 1 if any flag. Advisory - a short flag list, never a rewrite.

    python beginner_lint.py <draft.txt | ->     # '-' reads stdin
    python beginner_lint.py --selftest
"""
from __future__ import annotations

import re
import sys

STEP = re.compile(r"^\s*(\d+)[.)]\s+\S", re.M)
INSIDER = [re.compile(p) for p in (r"\bHKCU\\|\bHKLM\\|HKEY_", r"\b0x[0-9A-Fa-f]+\b", r"\b[A-Z][a-z]+[A-Z]\w*\(",
                                     r"\b(CtrlKeyShortcutsDisabled|QuickEdit|ForceV2|InterceptCopyPaste|conhost|GetConsoleMode)\b",
                                     r"(?<![\w-])--[a-z][\w-]+")]
ALT = re.compile(r"(?i)(^|\n)\s*[-*]?\s*(or\b|alternatively\b)|\bor\s+\*\*")
# "If you do not see...", "If you can't...", "If it won't..." are fallback lines too (the 2026-10-24 survey saw a false
# NO_FALLBACK on "If you do not see" because only does not / doesn't / did not were known).
FALLBACK = re.compile(r"(?i)\bif\b[^.\n]*(\b(?:do|does|did|is|are|was|were|has|have|could|would|should) ?n[o']t\b"
                      r"|\bcan(?: ?not|'t)\b|\bwon'?t\b|nothing|fails?|stuck|error|not work)")
CRAM = re.compile(r"(?i)\bthen\b.*\bthen\b|(->|→).*(->|→).*(->|→)")


def lint(text: str) -> list:
    flags = []
    steps = STEP.findall(text)
    if len(steps) < 2:
        flags.append(("NO_STEPS", "fewer than 2 numbered steps"))
    for rx in INSIDER:
        for m in rx.finditer(text):
            flags.append(("INSIDER", m.group(0)))
    first_step = STEP.search(text)
    head = text[:first_step.start()] if first_step else text
    if len(ALT.findall(head)) > 2:
        flags.append(("TOO_MANY_PATHS", f"{len(ALT.findall(head))} alternatives before step 1"))
    for line in text.splitlines():
        if STEP.match(line) and CRAM.search(line):
            flags.append(("CRAMMED_STEP", line.strip()[:80]))
    if not FALLBACK.search(text):
        flags.append(("NO_FALLBACK", "no 'if it does not work' line"))
    return flags


BAD_10_19 = """In a Windows Command Prompt or PowerShell window:
**Paste**
- **Right-click** inside the window - most reliable.
- Or **Ctrl+V** (works on Windows 10 if QuickEdit/new console is enabled).
**Copy**
- Select text by dragging with the mouse, then press **Enter** or **right-click**.
- Or **Ctrl+C** while text is selected.
Registry: HKCU\\Console QuickEdit=1, live mode 0x208."""

GOOD_10_19 = """## To copy text out of the window
1. Look at the very top of the window - the bar with the window's name on it.
2. **Right-click** anywhere on that top bar. A small menu pops up.
3. Point at **Edit**. A second menu slides out.
4. Click **Mark**.
5. Hold down the left mouse button and drag across the text. It turns highlighted.
6. Press **Enter**. The highlight disappears - that means it's copied.
If you get stuck at any step, tell me the step number and what you see."""


def _selftest() -> bool:
    ok = {}
    bad = {k for k, _ in lint(BAD_10_19)}
    ok["the 10-19 first answer is flagged NO_STEPS, INSIDER and NO_FALLBACK"] = {"NO_STEPS", "INSIDER", "NO_FALLBACK"} <= bad
    ok["the 10-19 answer Max accepted passes clean"] = lint(GOOD_10_19) == []
    ok["a crammed step is caught"] = any(k == "CRAMMED_STEP" for k, _ in lint(
        "1. Right-click the bar -> Edit -> Mark -> drag.\n2. Press Enter.\nIf nothing happens, tell me."))
    ok["a --flag in an answer counts as insider text"] = any(v == "--apply" for k, v in lint(
        "1. Run it with --apply.\n2. Wait.\nIf it fails, tell me."))
    tails = ("If you do not see the gear icon, tell me what the menu shows.", "If you don't see it, tell me.",
             "If you can't find it, tell me.", "If it cannot open, tell me.", "If it did not work, tell me.",
             "If it won't open, tell me.")
    ok["survey 2026-10-24: 'If you do not see' / don't / can't / cannot / won't count as the fallback line"] = all(
        not any(k == "NO_FALLBACK" for k, _ in lint(f"1. Click Start.\n2. Click the gear icon.\n{line}"))
        for line in tails) and any(k == "NO_FALLBACK" for k, _ in lint("1. Click Start.\n2. Click the gear icon.\nDone."))
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv) -> int:
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    text = sys.stdin.read() if argv[0] == "-" else open(argv[0], encoding="utf-8").read()
    flags = lint(text)
    for k, v in flags:
        print(f"{k:15} {v}")
    print("CLEAN" if not flags else f"{len(flags)} flag(s)")
    return 1 if flags else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
