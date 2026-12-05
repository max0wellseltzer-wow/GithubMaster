"""Tells a starting session which tests failed on the last pytest run here.

    SessionStart hook (startup|clear|resume):  python -S -B .claude/hooks/tests_lastfail.py
    python tests_lastfail.py --selftest

Reads .pytest_cache/v/cache/lastfailed in the checkout: a JSON object whose keys are the ids of the tests that
failed. With entries, the session reads their count, the first SHOWN ids and the command that reruns them first.
Silent when the file is missing, unreadable or empty.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)]   # installed, then in GithubMaster
if not (HERE / "hookkit.py").is_file() and HERE.parent.name != ".claude":      # beside decides; in GithubMaster the kit's folder, after the standard library
    sys.path += [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SHOWN = 6


def reply(ev: dict) -> dict | None:
    try:
        failed = list(json.loads((kit.root(ev) / ".pytest_cache" / "v" / "cache" / "lastfailed").read_text(encoding="utf-8")))
    except (OSError, ValueError, TypeError):
        return None
    if not failed:
        return None
    return kit.context("SessionStart", f"[tests.lastfail] {len(failed)} tests failed on the last run: "
                       + ", ".join(failed[:SHOWN]) + (" ..." if len(failed) > SHOWN else "") + ". Run them first: pytest --lf -q")


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "SessionStart", "cwd": str(top)}
    bad = ["spoke with no cache"] * (reply(ev) is not None)
    cache = top / ".pytest_cache" / "v" / "cache"
    cache.mkdir(parents=True)
    (cache / "lastfailed").write_text("{}", encoding="utf-8")
    bad += ["spoke with no failures"] * (reply(ev) is not None)
    (cache / "lastfailed").write_text(json.dumps({f"tests/test_a.py::test_{n}": True for n in range(8)}), encoding="utf-8")
    text = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    bad += ["count missing"] * ("8 tests failed on the last run" not in text)
    bad += ["ids wrong"] * ("test_5" not in text or "test_6" in text)
    bad += ["rerun command missing"] * ("pytest --lf -q" not in text)
    (cache / "lastfailed").write_text("not json", encoding="utf-8")
    bad += ["spoke on a broken file"] * (reply(ev) is not None)
    return kit.report("TESTS LASTFAIL", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
