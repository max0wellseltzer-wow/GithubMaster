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
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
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
    size = len((top / FILE).read_text(encoding="utf-8"))
    for bare in ("decide:", "decide:   ", "DECIDE:"):
        bad += [f"bare {bare!r} wrote or spoke"] * (reply(ev("UserPromptSubmit", prompt=bare)) is not None)
    bad += ["bare decide: changed the file"] * (len((top / FILE).read_text(encoding="utf-8")) != size)
    got = reply(ev("UserPromptSubmit", prompt="DECIDE:   keep   spaces   tidy  "))
    bad += ["uppercase DECIDE: not recorded"] * (got is None)
    bad += ["whitespace not squeezed"] * (not (top / FILE).read_text(encoding="utf-8").endswith(" keep spaces tidy\n"))
    for odd in ({"hook_event_name": "UserPromptSubmit", "cwd": str(top)}, {"hook_event_name": "UserPromptSubmit",
                "cwd": str(top), "prompt": None}, {"cwd": str(top)}):
        try:
            reply(odd)
        except Exception as exc:  # noqa: BLE001
            bad += [f"malformed event crashed: {exc!r}"]
    return kit.report("DECIDE LOG", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
