"""One headless run with the whole lean stack: `claude -p` at about a fifth of its bare cost.

    python lean_p.py "<prompt>" [any other claude -p arguments]      (prints claude's own output)
    python lean_p.py "<task>" --edit [--check "<command>"] [...]   (a coding run: tools that edit; the hybrid below)
    python lean_p.py --selftest

The stack (ticket 22-cards, measured 2026-11-25, haiku, 5 v 5 a side, every answer right in both arms):
a two-line system prompt in place of the default one, no skills, four built-in tools (Bash, Read, Grep, Glob),
effort low, no thinking, and the lean rule appended. 7-question lookup task: median $0.00456 -> $0.00088 (-81%);
a 7-turn session with a big read every turn: -77%. Under the three meter weightings (list, cache read 0.05, 5-minute
writes) the short-task saving stays -79% to -81%. Not measured: hard coding tasks, where low effort and no thinking
may cost right answers. For those use the settings piece (install.py) only, or pass --effort high after the prompt:
a later flag wins.
--edit: tools Bash,Read,Edit,Grep,Glob (Write is not needed to change a file). Measured 2026-11-27 (ticket 23-hard,
haiku, 5 v 5, a parser task with 71 hidden tests): bare $0.0245, these tools + lean rule -47%, + effort low -56%,
+ no thinking as well -56%; every run of every arm passed all 71 (bare too, so the task had no headroom).
--check "<command>": the hybrid. The cheap run goes first; then the command runs in this folder; only if it exits
non-zero is the same session resumed once at effort high with thinking on, told the command's last lines. Cost: the
cheap run, plus the dear one only when the cheap one failed a check the session could have run itself.
"""
import os
import subprocess
import sys
from pathlib import Path

SYSTEM = "You are a coding agent in a shell. Use the tools to check facts; never guess. Reply only with what was asked."
LEAN = ("Work lean: batch independent commands into one Bash call; answer with grep/wc/find pipelines, never read a "
        "whole file when a grep answers; no explanations, only the answer lines asked for.")


def command(prompt: str, more: list) -> list:
    return ["claude", "-p", prompt, "--system-prompt", SYSTEM, "--append-system-prompt", LEAN,
            "--disable-slash-commands", "--tools", "Bash,Read,Grep,Glob", "--effort", "low", *more]


EDIT_TOOLS = "Bash,Read,Edit,Grep,Glob"


def env(thinking: bool = False) -> dict:
    # one run nobody pauses: a 5-minute cache write bills 1.25x input, a 1-hour one 2x (ticket 25); a set value wins
    e = {**os.environ, "CLAUDE_CODE_DISABLE_THINKING": "1", "CLAUDE_CODE_PROMPT_CACHE_TTL": os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL") or "5m"}
    if thinking:
        e.pop("CLAUDE_CODE_DISABLE_THINKING")
    return e


def parse(argv: list) -> tuple:
    """(prompt, more flags, check command or None): --edit becomes the edit tool set, --check is taken out."""
    prompt, rest, check = argv[0], [], None
    it = iter(argv[1:])
    for a in it:
        if a == "--edit":
            rest += ["--tools", EDIT_TOOLS, "--allowedTools", EDIT_TOOLS]   # headless asks nobody: allow, or edits are refused
        elif a == "--check":
            check = next(it)
        else:
            rest.append(a)
    return prompt, rest, check


def escalation(command_tail: str, session: str, more: list) -> list:
    """The one dear retry: same session, effort high (a later flag wins), told what failed."""
    return command("A check failed after your change:\n" + command_tail[-2500:] + "\nFix every failure, then re-check. "
                   "Reply DONE.", [*more, "--effort", "high", "--resume", session, "--output-format", "json"])


def hybrid(prompt: str, more: list, check: str) -> int:
    import json
    first = subprocess.run(command(prompt, [*more, "--output-format", "json"]), env=env(), capture_output=True, text=True,
                           stdin=subprocess.DEVNULL)
    d = json.loads(first.stdout)
    print(d.get("result", ""))
    c = subprocess.run(check, shell=True, capture_output=True, text=True)
    if c.returncode == 0:
        print(f"[lean_p: check passed; cheap run only, ${d.get('total_cost_usd', 0):.5f}]")
        return 0
    second = subprocess.run(escalation(c.stdout + c.stderr, d["session_id"], more), env=env(thinking=True),
                            capture_output=True, text=True, stdin=subprocess.DEVNULL)
    d2 = json.loads(second.stdout)
    print(d2.get("result", ""))
    again = subprocess.run(check, shell=True).returncode
    print(f"[lean_p: check failed, escalated once; ${max(d.get('total_cost_usd', 0), d2.get('total_cost_usd', 0)):.5f}; "   # d2's covers d's
          f"check now {'passes' if again == 0 else 'still fails'}]")
    return again


def selftest() -> int:
    c = command("q", ["--model", "haiku", "--tools", "Bash"])
    bad = []
    bad += ["a one-shot run is not given the 5-minute cache"] * (env().get("CLAUDE_CODE_PROMPT_CACHE_TTL") not in ("5m", os.environ.get("CLAUDE_CODE_PROMPT_CACHE_TTL")))
    bad += ["the prompt is not the -p argument"] * (c[1:3] != ["-p", "q"])
    for flag in ("--system-prompt", "--append-system-prompt", "--disable-slash-commands", "--effort"):
        bad += [f"{flag} is missing"] * (flag not in c)
    bad += ["a caller's flag does not come last, so it cannot win"] * (c[-2:] != ["--tools", "Bash"])
    bad += ["thinking is not off"] * (env().get("CLAUDE_CODE_DISABLE_THINKING") != "1")
    bad += ["the dear retry still has thinking off"] * ("CLAUDE_CODE_DISABLE_THINKING" in env(thinking=True))
    p, more, check = parse(["fix it", "--edit", "--check", "pytest -q", "--model", "haiku"])
    bad += ["--edit is not the edit tool set"] * (more[:2] != ["--tools", EDIT_TOOLS])
    bad += ["--edit does not allow its tools (a headless edit is refused; seen 2026-11-27)"] * (more[2:4] != ["--allowedTools", EDIT_TOOLS])
    bad += ["--check was not taken out"] * (check != "pytest -q" or "--check" in more)
    e = escalation("1 failed", "sid", more)
    bad += ["the retry is not effort high, last"] * (e[e.index("--resume") - 2:e.index("--resume")] != ["--effort", "high"])
    bad += ["the retry does not resume the session"] * (e[e.index("--resume") + 1] != "sid")
    bad += ["a flag the caller gave was dropped"] * (more[-2:] != ["--model", "haiku"])
    bad += ["the failure text is not cut to its last 2,500 characters"] * (escalation("~" * 3000, "s", [])[2].count("~") != 2500)
    bad += ["parse lost the prompt"] * (parse(["only"]) != ("only", [], None) or parse(["a", "b"])[0] != "a")
    if os.name != "nt":                      # a stand-in `claude` on PATH (a script with a #! line): the hybrid's two runs
        import contextlib, io, json, tempfile
        tmp = Path(tempfile.mkdtemp())
        (tmp / "claude").write_text(f"#!{sys.executable}\nimport json, sys\nopen({str(tmp / 'calls')!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
                                    "r = '--resume' in sys.argv\nprint(json.dumps({'result': 'R2' if r else 'R1', 'session_id': 'sid', "
                                    "'total_cost_usd': 0.02 if r else 0.01}))\n", encoding="utf-8", newline="\n")
        (tmp / "claude").chmod(0o755)
        old, os.environ["PATH"] = os.environ["PATH"], f"{tmp}{os.pathsep}{os.environ['PATH']}"
        try:
            for check, code, words in (("true", 0, ["R1", "check passed; cheap run only, $0.01000"]),
                                       ("false", 1, ["R1", "R2", "check failed, escalated once; $0.02000", "still fails"])):
                (tmp / "calls").unlink(missing_ok=True)
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    got = hybrid("task", [], check)
                calls = [json.loads(line) for line in (tmp / "calls").read_text(encoding="utf-8").splitlines()]
                bad += [f"hybrid --check {check}: exit {got}, {len(calls)} runs, said {out.getvalue()!r}"] * (
                    got != code or any(w not in out.getvalue() for w in words) or len(calls) != (1 if code == 0 else 2)
                    or ("sid" in calls[-1]) != (code != 0) or "--resume" in calls[0] or "json" not in calls[0])
        finally:
            os.environ["PATH"] = old
    for b in bad:
        print("  " + b)
    print("LEAN P FAILED" if bad else "LEAN P OK (stack flags, caller wins last, thinking off; --edit, --check hybrid)")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    prompt, more, check = parse(sys.argv[1:])
    if check:
        sys.exit(hybrid(prompt, more, check))
    sys.exit(subprocess.run(command(prompt, more), env=env(), stdin=subprocess.DEVNULL).returncode)
