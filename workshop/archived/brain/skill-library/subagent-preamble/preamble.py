"""preamble.py - give every subagent the session's learned rules before its task: emit the standard preamble
(preamble.md beside this file, filled with the scratch folder and the parent's open denials), check that a prompt
carries it, or run as a PreToolUse hook on the Agent tool that blocks a prompt without it.

    python preamble.py emit --scratch <dir> [--denials denials.txt]      # print the block to paste first in the prompt
    python preamble.py check prompt.txt                                  # exit 1 + reason if the block is missing/stale
    python preamble.py --hook < event.json                               # PreToolUse: exit 2 blocks, 0 allows
    python preamble.py --selftest

Hook rules: only tool_name Agent or Task is judged; subagent_type "fork" is exempt (a fork inherits the parent's
whole context, rules included); a prompt must hold the current version's first-line marker and END-PREAMBLE in that
order. The hook never blocks on its own error (unreadable event -> allow). Installing it is Max's choice (SKILL.md).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "preamble.md"
END = "END-PREAMBLE"


def template() -> str:
    return TEMPLATE.read_text(encoding="utf-8")


def marker(tpl: str) -> str:
    """'SUBAGENT-PREAMBLE v1' - the first two words of the template's first line."""
    return " ".join(tpl.splitlines()[0].split()[:2])


def emit(scratch: str, denials: list[str]) -> str:
    lines = [f"- {d.strip()}" for d in denials if d.strip()] or ["- none recorded"]
    return template().replace("{scratch}", scratch).replace("{denials}", "\n".join(lines))


def problems(prompt: str, tpl: str | None = None) -> list[str]:
    tpl = tpl or template()
    mk = marker(tpl)
    name = mk.split()[0]
    if mk not in prompt:
        if name in prompt:
            return [f"the prompt carries an older {name}; emit the current one ({mk})"]
        return [f"the prompt does not start with the subagent preamble ({mk}): run preamble.py emit and put it first"]
    if END not in prompt[prompt.index(mk):]:
        return [f"the preamble is cut off: {END} missing after {mk}"]
    if "{scratch}" in prompt or "{denials}" in prompt:
        return ["the preamble was pasted unfilled: {scratch} / {denials} still in it (use emit)"]
    return []


def hook(stdin_text: str) -> tuple[int, str]:
    try:
        ev = json.loads(stdin_text)
        if ev.get("tool_name") not in ("Agent", "Task"):
            return 0, ""
        ti = ev.get("tool_input") or {}
        if (ti.get("subagent_type") or "").lower() == "fork":
            return 0, ""
        why = problems(ti.get("prompt") or "")
    except Exception:  # a hook must never block because it failed to read the event
        return 0, ""
    if why:
        return 2, "subagent-preamble: " + why[0]
    return 0, ""


def _selftest() -> bool:
    ok = {}
    tpl = template()
    ok["template has marker and end"] = marker(tpl) == "SUBAGENT-PREAMBLE v1" and END in tpl
    block = emit("C:/tmp/job", ["10-16T02:28 escape-proof: heredoc with a doubled backslash"])
    ok["emit fills scratch and denials"] = "C:/tmp/job" in block and "escape-proof" in block and "{scratch}" not in block
    ok["emit with no denials says so"] = "- none recorded" in emit("d", [])
    good = block + "\n\nYour task: build X."
    ok["a prompt with the block passes"] = problems(good) == []
    ok["a bare prompt fails"] = "does not start with" in problems("Build X.")[0]
    ok["an older version fails"] = "older" in problems(good.replace("PREAMBLE v1", "PREAMBLE v0"))[0]
    ok["a cut-off block fails"] = "cut off" in problems(block.split(END)[0])[0]
    ok["an unfilled paste fails"] = "unfilled" in problems(tpl)[0]

    def ev(tool, prompt, st=None):
        ti = {"prompt": prompt, "description": "d"}
        if st:
            ti["subagent_type"] = st
        return json.dumps({"hook_event_name": "PreToolUse", "tool_name": tool, "tool_input": ti})

    ok["hook: Agent with the block -> 0"] = hook(ev("Agent", good))[0] == 0
    code, msg = hook(ev("Agent", "Build X."))
    ok["hook: Agent without it -> 2 with the reason"] = code == 2 and "preamble.py emit" in msg
    ok["hook: Task (old name) without it -> 2"] = hook(ev("Task", "Build X."))[0] == 2
    ok["hook: fork is exempt"] = hook(ev("Agent", "Build X.", "fork"))[0] == 0
    ok["hook: other tools ignored"] = hook(ev("Bash", "rm -rf /"))[0] == 0
    ok["hook: garbage event never blocks"] = hook("{not json")[0] == 0
    for k, good_ in ok.items():
        print(("PASS " if good_ else "FAIL ") + k)
    return all(ok.values())


def main(argv: list[str]) -> int:
    if argv[:1] == ["--selftest"]:
        return 0 if _selftest() else 1
    if argv[:1] == ["--hook"]:
        code, msg = hook(sys.stdin.read())
        if msg:
            print(msg, file=sys.stderr)
        return code
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd")
    e = sub.add_parser("emit")
    e.add_argument("--scratch", required=True)
    e.add_argument("--denials")
    c = sub.add_parser("check")
    c.add_argument("prompt_file")
    a = ap.parse_args(argv)
    if a.cmd == "emit":
        den = Path(a.denials).read_text(encoding="utf-8").splitlines() if a.denials else []
        print(emit(a.scratch, den))
        return 0
    if a.cmd == "check":
        why = problems(Path(a.prompt_file).read_text(encoding="utf-8"))
        print("\n".join(why) if why else "ok: the prompt carries the current preamble")
        return 1 if why else 0
    ap.print_usage()
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
