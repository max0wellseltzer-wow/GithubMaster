"""tools.subset: a spawned worker is offered only the tools its task words point at.

    SubagentStart hook:  python -S -B .claude/hooks/tools_subset.py --hook
    python -S -B .claude/hooks/tools_subset.py --selftest

The worker prompt's words are matched against a list of tool names (by a word stem, so "edit" and "edits" both reach
Edit). The matched names are said to the worker as one line of context, never a block. A prompt that names no tool
gets the core four (Read, Grep, Glob, Bash) so the worker is not left with nothing. Stdlib only, no model, no network.
Why: card 226 of breed batch 03, bred from tools.lean (trims the main session) x subagent-loadout-trim (trims what each
worker is offered); grafting the two gives the worker the subset its own task needs. Parents: tools.lean,
subagent-loadout-trim.
Cost every session: one hook run per spawn; about 120 bytes of context. Measured: not measured. The card's floor
(every tool a worker called in 20 past spawns is on its list) is not checked here.
"""

from __future__ import annotations

import re
import sys

from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(next((p for p in HERE.parents if p.name == "kits"), HERE))]   # beside it, or in the source tree
import hookkit as kit  # noqa: E402

TOOLS = {"Read": ["read", "file", "open", "view", "look"], "Edit": ["edit", "change", "fix", "modify", "replace"],
         "Write": ["write", "create", "new", "save"], "Bash": ["run", "test", "build", "install", "command", "shell"],
         "Grep": ["grep", "search", "find", "usage"], "Glob": ["glob", "list", "pattern", "directory"],
         "WebFetch": ["fetch", "url", "web", "http", "download"], "WebSearch": ["search web", "internet", "news"],
         "Task": ["agent", "delegate", "subagent"], "NotebookEdit": ["notebook", "jupyter"]}
CORE = ["Read", "Grep", "Glob", "Bash"]


def stems(prompt: str) -> set:
    return set(re.findall(r"[a-z]+", prompt.lower()))


def subset_for(prompt: str) -> list:
    """The tool names a worker's prompt points at, in the order of TOOLS; CORE when it points at none."""
    words = stems(prompt)
    hits = [name for name, cues in TOOLS.items()
            if any(word.startswith(cue) for cue in cues for word in words if " " not in cue)
            or any(cue in prompt.lower() for cue in cues if " " in cue)]
    return hits or CORE


def reply(ev: dict):
    prompt = str(ev.get("prompt") or ev.get("task") or "")
    if not prompt:
        return None
    return kit.context("SubagentStart", "tools.subset: this task points at " + ", ".join(subset_for(prompt)) + ".")


def selftest() -> int:
    bad = []
    bad += ["an edit task did not get Edit"] * ("Edit" not in subset_for("Fix the typo in the README and edit it"))
    bad += ["a web task did not get WebFetch"] * ("WebFetch" not in subset_for("Download the page at the url"))
    bad += ["a prompt with no tool cue did not get the core four"] * (subset_for("Think about the plan") != CORE)
    bad += ["the empty prompt was answered"] * (reply({"prompt": ""}) is not None)
    answer = reply({"prompt": "Run the tests and grep for the old name"})
    text = answer["hookSpecificOutput"]["additionalContext"] if answer else ""
    bad += ["the answer is not a context line naming Bash and Grep"] * ("Bash" not in text or "Grep" not in text)
    for item in bad:
        print("  " + item)
    print("tools.subset FAILED" if bad else "tools.subset OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    kit.run(reply)
