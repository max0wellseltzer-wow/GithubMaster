"""One headless run with the whole lean stack: `claude -p` at about a fifth of its bare cost.

    python lean_p.py "<prompt>" [any other claude -p arguments]      (prints claude's own output)
    python lean_p.py --selftest

The stack (ticket 22-cards, measured 2026-11-25, haiku, 5 v 5 a side, every answer right in both arms):
a two-line system prompt in place of the default one, no skills, four built-in tools (Bash, Read, Grep, Glob),
effort low, no thinking, and the lean rule appended. 7-question lookup task: median $0.00456 -> $0.00088 (-81%);
a 7-turn session with a big read every turn: -77%. Under the three meter weightings (list, cache read 0.05, 5-minute
writes) the short-task saving stays -79% to -81%. Not measured: hard coding tasks, where low effort and no thinking
may cost right answers. For those use the settings piece (install.py) only, or pass --effort high after the prompt:
a later flag wins. Tools: add `--tools Bash,Read,Edit,Write,Grep,Glob` after the prompt for a run that edits.
"""
import os
import subprocess
import sys

SYSTEM = "You are a coding agent in a shell. Use the tools to check facts; never guess. Reply only with what was asked."
LEAN = ("Work lean: batch independent commands into one Bash call; answer with grep/wc/find pipelines, never read a "
        "whole file when a grep answers; no explanations, only the answer lines asked for.")


def command(prompt: str, more: list) -> list:
    return ["claude", "-p", prompt, "--system-prompt", SYSTEM, "--append-system-prompt", LEAN,
            "--disable-slash-commands", "--tools", "Bash,Read,Grep,Glob", "--effort", "low", *more]


def env() -> dict:
    # one run nobody pauses: a 5-minute cache write bills 1.25x input, a 1-hour one 2x (ticket 25); a set value wins
    return {**os.environ, "CLAUDE_CODE_DISABLE_THINKING": "1", "CLAUDE_CODE_PROMPT_CACHE_TTL": os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m"}


def selftest() -> int:
    c = command("q", ["--model", "haiku", "--tools", "Bash"])
    bad = []
    bad += ["a one-shot run is not given the 5-minute cache"] * (env().get("CLAUDE_CODE_PROMPT_CACHE_TTL") not in ("5m", os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL")))
    bad += ["the prompt is not the -p argument"] * (c[1:3] != ["-p", "q"])
    for flag in ("--system-prompt", "--append-system-prompt", "--disable-slash-commands", "--effort"):
        bad += [f"{flag} is missing"] * (flag not in c)
    bad += ["a caller's flag does not come last, so it cannot win"] * (c[-2:] != ["--tools", "Bash"])
    bad += ["thinking is not off"] * (env().get("CLAUDE_CODE_DISABLE_THINKING") != "1")
    for b in bad:
        print("  " + b)
    print("LEAN P FAILED" if bad else "LEAN P OK (stack flags, caller wins last, thinking off)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    sys.exit(subprocess.run(command(sys.argv[1], sys.argv[2:]), env=env(), stdin=subprocess.DEVNULL).returncode)
