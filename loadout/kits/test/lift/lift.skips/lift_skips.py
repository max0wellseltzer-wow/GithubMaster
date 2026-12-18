"""lift.skips: at Stop, says when the number of skipped or xfailed tests went up since the last run.

    Stop hook:  python -S -B .claude/hooks/lift_skips.py --hook     silent unless the count rose
    python lift_skips.py --selftest

Card 293 (test/lift; bred from tests.syntax x five-bin-test-triage, mediant: syntax checks parse, the child counts the
skip and xfail marks, so a green run cannot hide a growing hole). It asks: did the number of skipped tests rise?
The marks are counted by regex in test_*.py files of the checkout: @pytest.mark.skip, skipif, xfail, pytest.skip(,
pytest.xfail(. The count is kept in the git folder (never tracked). The first run only records the count, so an old
backlog is not reported; after that, only a rise is printed, as a systemMessage. Cost every session: one hook run at
Stop, a walk of the test files; 0 bytes out when the count is not up. Measured: not measured. The card's kill test
(a rise caught on 10 seeded added skips) has not been run.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402

MARK = re.compile(r"@pytest\.mark\.(?:skip|skipif|xfail)\b|pytest\.(?:skip|xfail)\(")
STATE = "lift-skips.json"


def count_marks(top: Path) -> int:
    total = 0
    for path in top.rglob("test_*.py"):
        if ".git" in path.parts:
            continue
        try:
            total += len(MARK.findall(path.read_text(encoding="utf-8", errors="replace")))
        except OSError:
            continue
    return total


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name") != "Stop":
        return None
    top = kit.root(ev)
    now = count_marks(top)
    before = kit.load(top, STATE, {}).get("marks")
    kit.save(top, STATE, {"marks": now})
    if before is None or now <= before:
        return None
    return {"systemMessage": f"[lift.skips] skip/xfail marks rose from {before} to {now} since the last run"}


def selftest() -> int:
    top = kit.sandbox()
    ev = {"hook_event_name": "Stop", "cwd": str(top)}
    (top / "test_a.py").write_text("import pytest\n@pytest.mark.skip\ndef test_a():\n    pass\n", encoding="utf-8")
    bad = []
    bad += ["first run spoke"] * (reply(ev) is not None)
    bad += ["unchanged count spoke"] * (reply(ev) is not None)
    (top / "test_b.py").write_text("import pytest\n@pytest.mark.xfail\ndef test_b():\n    pytest.skip('x')\n",
                                   encoding="utf-8")
    said = (reply(ev) or {}).get("systemMessage", "")
    bad += ["rise not reported"] * ("rose from 1 to 3" not in said)
    bad += ["spoke on a plain prompt"] * (reply({**ev, "hook_event_name": "UserPromptSubmit"}) is not None)
    return kit.report("LIFT.SKIPS", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
