"""lean_p: a shim. One headless run with budget.lean's stack, run by leanp (run.lean) as its stack "p4".

    python lean_p.py "<prompt>" [--model M] [any other claude -p arguments]
    python lean_p.py "<task>" --edit [--check "<command>"] [...]
    python lean_p.py --selftest

Kept so every command that called it still works, and so LEAN (the lean rule, which budget.lean writes to
.claude/rules/lean.md and blessGHM reads) has its old import path. One runner since 2026-12-04 (agreed with session 4,
2026-11-28): flags, the --check hybrid and the cost line are leanp's. What changed for a caller: the answer is printed
as text with leanp's cost line, and MCP servers are off (leanp passes --strict-mcp-config).
The stack (ticket 22-cards, 2026-11-25, haiku, 5 v 5, every answer right in both arms): its own two-line system
prompt, the lean rule appended, no skills or slash commands, four tools (Bash, Read, Grep, Glob), effort low, no
thinking. 7-question lookup: -81%; a 7-turn session with a big read every turn: -77%; in wave 7's 5-task bench -57%
16/16. --edit (ticket 23-hard, 2026-11-27, a parser task with 71 hidden tests): -56%, 71/71 in every arm. --check:
the cheap run, then the command; only if it fails, the same session once more at effort high with thinking on.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(next(p for p in Path(__file__).resolve().parents if p.name == "kits") / "limit" / "run" / "run.lean"))
import leanp  # noqa: E402

SYSTEM, LEAN = leanp.P4_SYSTEM, leanp.LEAN


def parse(argv: list) -> tuple:
    """(prompt, model, tools, check, the caller's other flags)."""
    prompt, model, tools, check, rest = argv[0], "haiku", "read", None, []
    it = iter(argv[1:])
    for a in it:
        if a == "--edit":
            tools = "edit"
        elif a == "--check":
            check = next(it)
        elif a == "--model":
            model = next(it)
        else:
            rest.append(a)
    return prompt, model, tools, check, tuple(rest)


def selftest() -> int:
    bad = []
    prompt, model, tools, check, rest = parse(["fix it", "--edit", "--check", "pytest -q", "--model", "sonnet", "--x", "1"])
    bad += ["--edit is not the edit tools"] * (tools != "edit")
    bad += ["--check or --model was not taken out"] * (check != "pytest -q" or model != "sonnet" or rest != ("--x", "1"))
    c = leanp.command(prompt, Path("."), model, tools, rest, "p4")
    bad += ["the caller's flags do not come last"] * (c[-2:] != ["--x", "1"])
    bad += ["not budget.lean's stack"] * (c[c.index("--system-prompt") + 1] != SYSTEM or LEAN not in c
                                         or c[c.index("--effort") + 1] != "low")
    bad += ["thinking is not off"] * (leanp.STACKS["p4"]["env"].get("CLAUDE_CODE_DISABLE_THINKING") != "1")
    for b in bad:
        print("  " + b)
    print("LEAN P FAILED" if bad else "LEAN P OK (a shim: leanp's stack p4, caller's flags last, --edit, --check)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    prompt, model, tools, check, rest = parse(sys.argv[1:])
    sys.exit(leanp.run(prompt, Path.cwd(), model, tools, False, check, "p4", rest))
