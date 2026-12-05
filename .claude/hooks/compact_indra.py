"""PreCompact hook: the summary of a long session is written as an indra memory. Installed by compact.indra as
.claude/hooks/compact_indra.py. Standard library only.

What a PreCompact hook prints becomes instructions for the summary (Claude Code hooks reference, PreCompact).
compact.base says WHAT to keep; this says the FORM, from the indra language (workshop/vaults/languages/indra.md):
a one-line core, live decisions each with its reason, and details by pointer (file:line, a command) instead of
copied text, so the summary is small and what it points to can be read again exactly (ticket 13, #4).

    --selftest
"""

from __future__ import annotations

import sys

FORM = """Write this summary as an indra memory, in sutra (terse English, every fact kept):
L0: one line: what this session is doing and where it stands now.
L1: one line a live decision or rule, tagged [id]: `[id] value; was OLD because WHY`. Every decision keeps its
reason. Current value of everything still in play: each task asked, done or open, and what is left of it.
L2: details by pointer, not copied: `[id] path:line` or the command that shows it. Code, paths, numbers and
the owner's words verbatim. End L1 with `index:` naming the L2 ids.
Drop: what was tried and dropped with no decision, tool output that can be run again, greetings, recaps."""


def selftest() -> int:
    bad = [f"the form does not name {layer}" for layer in ("L0:", "L1:", "L2:", "index:") if layer not in FORM]
    bad += ["the form is over 900 bytes: it is read at every compaction"] * (len(FORM.encode()) > 900)
    import io
    import runpy
    import contextlib
    buf, argv = io.StringIO(), sys.argv
    try:
        sys.argv = [argv[0]]
        with contextlib.redirect_stdout(buf):
            runpy.run_path(__file__, run_name="__main__")
    finally:
        sys.argv = argv
    bad += ["the hook did not print exactly FORM"] * (buf.getvalue() != FORM + "\n")
    bad += ["the hook lost the reason line"] * ("Every decision keeps its reason" not in " ".join(buf.getvalue().split()))
    bad += ["the hook lost the Drop: line"] * ("\nDrop:" not in buf.getvalue())
    for line in bad:
        print("  " + line)
    print("COMPACT INDRA FAILED" if bad else f"COMPACT INDRA OK ({len(FORM.encode())} bytes)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    print(FORM)
