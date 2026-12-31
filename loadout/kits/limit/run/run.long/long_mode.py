"""lean-long mode: a message that starts with `long:` is done by leanp, and this session's model is never called for it.

    long: build tally.py with usage(path) ...
    ---
    now give it a command line ...
    check: python tally.py --selftest

A UserPromptSubmit hook. The text after `long:` is the job: blocks split by lines of only --- are its messages, sent
one by one to ONE leanp session (python .claude/bin/leanp.py --edit --job, run.lean's long-job mode). A last line
`check: <command>` is run after; if it fails, leanp sends the failure back once at effort high. The prompt is then
blocked: Claude Code shows leanp's answers and its cost line (NOT done and the reason first, when leanp could not run or
the check still fails), and this session spends nothing on the message (a blocked prompt is not sent to the model;
measured headless: total_cost_usd 0).
Why (ticket 22 wave 9, 2026-12-04, the route job, haiku): a session told to hand its job to leanp paid $0.0145 for
writing the file, waiting and checking, on top of leanp's $0.0043; doing the job itself cost $0.0108. leanp's part
alone was -60%: this hook is leanp's part with nothing around it.
What it costs: the session does not see the message or leanp's answers (they are shown to Max, not put in context);
leanp's session id is kept, so `python .claude/bin/leanp.py --more "..."` goes on in it. While leanp works nothing
streams; the hook's timeout is an hour.
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

WORD = "long:"
SHOWN = 6000        # characters of leanp's answers shown; the rest is cut from the middle


def parse(prompt: str):
    """(job text, check command or None), or None if the prompt is not a long job."""
    text = prompt.lstrip()
    if not text[:len(WORD)].lower() == WORD:
        return None
    lines = text[len(WORD):].strip().splitlines()
    check = None
    if lines and lines[-1].strip().lower().startswith("check:"):
        check = lines.pop().split(":", 1)[1].strip() or None
    body = "\n".join(lines).strip()
    return (body, check) if body else None


def shorten(text: str) -> str:
    if len(text) <= SHOWN:
        return text
    half = SHOWN // 2
    return f"{text[:half]}\n[... {len(text) - SHOWN} characters left out ...]\n{text[-half:]}"


def run(body: str, check, repo: Path, leanp: Path) -> str:
    """What the owner is shown: whether the job was done, leanp's answers and its cost line."""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as f:
        f.write(body)
    try:
        cmd = [sys.executable, "-B", str(leanp), "--edit", "--cost", "--job", f.name] + (["--check", check] if check else [])
        done = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=3500)
    finally:
        os.unlink(f.name)
    said = [line for line in done.stderr.splitlines() if line.startswith("[leanp")]
    cost = said[-1] if said else f"[leanp exited {done.returncode}]"
    other = [line.strip() for line in done.stderr.splitlines() if line.strip() and line not in said[-1:]]
    why = (other[-1] if other and "fails" not in cost else cost)[:300]
    head = "leanp did this; this session's model was not called" if done.returncode == 0 else f"NOT done, leanp stopped: {why}"
    return f"lean-long ({head}):\n" + shorten(done.stdout.strip()) + "\n" + cost


def main() -> int:
    event = json.load(sys.stdin)
    got = parse(event.get("prompt") or "")
    if not got:
        return 0
    top = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".")
    leanp = top / ".claude" / "bin" / "leanp.py"
    if not leanp.is_file():
        why = "lean-long: .claude/bin/leanp.py is missing (install run.lean). Nothing was run."
    else:
        why = (run(got[0], got[1], Path(event.get("cwd") or top), leanp)
               + '\nTo go on in leanp\'s session: python .claude/bin/leanp.py --more "<message>"')
    print(json.dumps({"decision": "block", "reason": why}))
    return 0


def selftest() -> int:
    bad = []
    bad += ["a plain message was taken"] * (parse("make it long: please") is not None)
    bad += ["an empty job was taken"] * (parse("long:   ") is not None)
    body, check = parse("  LONG: a\n---\nb\ncheck: pytest -q")
    bad += ["the job or its check was read wrong"] * (body != "a\n---\nb" or check != "pytest -q")
    bad += ["no check was invented"] * (parse("long: a")[1] is not None)
    cut = shorten("x" * (SHOWN + 100))
    bad += ["a long answer was not cut"] * (len(cut) > SHOWN + 80 or "left out" not in cut)
    with tempfile.TemporaryDirectory() as t:
        fake = Path(t) / "leanp.py"
        fake.write_text("import sys; print('done: ' + open(sys.argv[-1]).read()); "
                        "sys.stderr.write('[leanp $0.0040, 2 messages, one session]\\n')")
        out = run("a\n---\nb", None, Path(t), fake)
        bad += ["leanp's answer or cost line is not shown"] * ("done: a" not in out or "$0.0040" not in out)
        bad += ["a job that ran was called not done"] * ("NOT done" in out or "leanp did this" not in out)
        # 2026-12-24: with no claude program nothing ran, and the owner read "leanp did this"
        fake.write_text("raise FileNotFoundError(\"no program 'claude'\")")
        out = run("a", None, Path(t), fake)
        bad += [f"a job that never ran was called done: {out!r}"] * ("NOT done" not in out or "no program 'claude'" not in out or "leanp did" in out)
        fake.write_text("import sys; sys.stderr.write('[leanp: the session ended early]\\n[leanp $0.0000, 0 messages, one session]\\n'); sys.exit(1)")
        out = run("a", None, Path(t), fake)
        bad += [f"the cost line stands where the reason belongs: {out!r}"] * ("stopped: [leanp: the session ended early]" not in out)
        fake.write_text("import sys; print('tried'); sys.stderr.write('[leanp $0.0040, 1 messages, one session; check failed, "
                        "escalated once; check now still fails]\\n'); sys.exit(1)")
        out = run("a", "false", Path(t), fake)
        bad += [f"a failing check was called done: {out!r}"] * ("NOT done" not in out or "still fails" not in out or "tried" not in out)
    for b in bad:
        print("  " + b)
    print("LONG MODE FAILED" if bad else "LONG MODE OK")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(selftest() if sys.argv[1:2] == ["--selftest"] else main())
