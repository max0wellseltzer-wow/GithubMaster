"""'decide: <text>' appends a dated line to docs/decisions.md; new sessions are shown the last five.

    UserPromptSubmit hook:  python -S -B .claude/hooks/decide_log.py --hook     writes '- YYYY-MM-DD <text>'
    SessionStart hook:      python -S -B .claude/hooks/decide_log.py --hook     startup|clear: the last 5, silent if none
    python decide_log.py --selftest

docs/decisions.md is made with a one-line header when missing. It is a tracked file: the owner commits it.
"""

from __future__ import annotations

import datetime
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

FILE = Path("docs") / "decisions.md"


def reply(ev: dict) -> dict | None:
    top, path = kit.root(ev), kit.root(ev) / FILE
    if ev.get("hook_event_name") == "UserPromptSubmit":
        want = kit.prompt(ev).strip()
        if not want.lower().startswith("decide:") or not want[7:].strip():
            return None
        entry = f"- {datetime.date.today().isoformat()} {' '.join(want[7:].split())}"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file():
            path.write_text("# Decisions\n\n", encoding="utf-8")
        with path.open("a", encoding="utf-8") as out:
            out.write(entry + "\n")
        return kit.context("UserPromptSubmit", f"[decide] recorded in {FILE.as_posix()}: {entry[2:]}")
    try:
        found = [x for x in path.read_text(encoding="utf-8").splitlines() if x.startswith("- ")]
    except OSError:
        return None
    return kit.context("SessionStart", "[decide] last decisions:\n" + "\n".join(found[-5:])) if found else None


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda name, **kw: {"hook_event_name": name, "cwd": str(top), **kw}
    bad = ["spoke with no file"] * (reply(ev("SessionStart")) is not None)
    bad += ["spoke on plain prompt"] * (reply(ev("UserPromptSubmit", prompt="hello")) is not None)
    for n in range(7):
        reply(ev("UserPromptSubmit", prompt=f"decide: use thing {n}"))
    body = (top / FILE).read_text(encoding="utf-8").splitlines()
    bad += ["file wrong"] * (body[0] != "# Decisions" or len(body) != 9 or not body[-1].endswith("use thing 6"))
    said = reply(ev("SessionStart"))["hookSpecificOutput"]["additionalContext"].splitlines()
    bad += ["not last five"] * (len(said) != 6 or "thing 2" not in said[1] or "thing 6" not in said[-1])
    return kit.report("DECIDE LOG", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
