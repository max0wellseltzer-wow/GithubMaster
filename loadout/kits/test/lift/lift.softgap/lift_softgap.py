"""lift.softgap: at Stop, a soft word with no test result beside it sends the session back once to name the gap.

    Stop hook:  python -S -B .claude/hooks/lift_softgap.py --hook
    softgap-output | python lift_softgap.py --nodes [tests-dir]    one line per gap: `gap | test | falsifier`
    python lift_softgap.py --selftest

Soft words: "should work", "should be fine", "essentially", "to a good approximation", "in principle", "more or
less", "mostly works", "probably works". A line of the last reply that holds one is flagged unless a test result is on
the same line or the next: "N passed", "PASS", "exit 0", "tests ok". Flagged lines are quoted (three at most) and the
session is asked, once per session, to name the gap or show the test. Silent: none flagged, already asked, inside a
block, no reply text. The reply is event["last_assistant_message"], else the last text in the transcript.
Carries gap -> named test (UNTESTED when none; the generic word "test" never matches) from lift.nodes (folded 2026-12-18).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p) for p in HERE.parents if p.name == "kits"][:1]
import hookkit as kit  # noqa: E402

SOFT = re.compile(r"should (?:work|be fine)|essentially|to a good approximation|in principle|more or less|"
                  r"mostly works|probably works", re.I)
PROOF = re.compile(r"\b\d+ (?:tests? )?passed\b|\bPASS(?:ED)?\b|\bexit(?:ed)?(?: code)? 0\b|\btests? (?:ok|pass)", re.I)


GENERIC = {"test", "tests", "tested", "testing"}
DEF = re.compile(r"^\s*(?:async\s+)?def\s+(test\w*)", re.M)


def named_tests(tests: Path) -> dict:
    """{test function name: 'file::name'} for every test function under tests."""
    index: dict = {}
    for path in sorted(tests.rglob("test_*.py")):
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for name in DEF.findall(text):
            index.setdefault(name, path.as_posix() + "::" + name)
    return index


def nodes(lines: list, index: dict) -> list:
    """`gap | test | falsifier` per non-empty gap line; test is UNTESTED unless a test name shares a 4+ letter word
    with the gap (the generic word "test" never counts)."""
    rows = []
    for line in lines:
        gap = line.strip()
        if not gap:
            continue
        have = {w.lower() for w in re.findall(r"[A-Za-z]{4,}", gap)} - GENERIC
        where = next((w for n, w in sorted(index.items())
                      if {p for p in n.lower().split("_") if len(p) >= 4} - GENERIC & have), None)
        rows.append(f"{gap} | {where or 'UNTESTED'} | " + (f"run {where}; it must fail while the gap is present" if where
                    else "no test names this gap; write one that fails while it is present"))
    return rows


def words(ev: dict) -> str:
    if ev.get("last_assistant_message"):
        return str(ev["last_assistant_message"])
    found = ""
    try:
        for raw in Path(str(ev.get("transcript_path") or "")).read_text(encoding="utf-8", errors="replace").splitlines():
            msg = (json.loads(raw).get("message") or {})
            for part in msg.get("content") or [] if msg.get("role") == "assistant" else []:
                found = part.get("text", found) if isinstance(part, dict) and part.get("type") == "text" else found
    except (OSError, ValueError, AttributeError):
        pass
    return found


def gaps(text: str) -> list[str]:
    rows = text.splitlines()
    return [row.strip()[:140] for i, row in enumerate(rows)
            if SOFT.search(row) and not PROOF.search(row + " " + (rows[i + 1] if i + 1 < len(rows) else ""))]


def reply(ev: dict) -> dict | None:
    top = kit.root(ev)
    if ev.get("hook_event_name") != "Stop" or ev.get("stop_hook_active"):
        return None
    flagged, sid = gaps(words(ev)), str(ev.get("session_id", ""))
    said = kit.load(top, "softgap-said.json")
    if not flagged or said.get(sid):
        return None
    kit.save(top, "softgap-said.json", {**said, sid: True})
    return kit.block("lift.softgap: a soft word with no test result beside it:\n- " + "\n- ".join(flagged[:3]) +
                     "\nName the gap in plain words, or run the test and show its result.")


def selftest() -> int:
    top = kit.sandbox()
    ev = lambda text, sid="s", **kw: {"hook_event_name": "Stop", "cwd": str(top), "session_id": sid,
                                       "last_assistant_message": text, **kw}
    bad = ["spoke on a plain report"] * (reply(ev("Done. 12 passed.")) is not None)
    bad += ["flagged a soft word with a test beside it"] * (reply(ev("This should work.\n41 passed in 2 s", "b")) is not None)
    got = reply(ev("Fixed it.\nThe parser is essentially correct.\nNext line.", "c"))
    bad += ["a soft word with no test passed"] * (not got or "essentially correct" not in got["reason"])
    bad += ["said it twice in a session"] * (reply(ev("It should work.", "c")) is not None)
    bad += ["spoke inside a block"] * (reply(ev("should work", "d", stop_hook_active=True)) is not None)
    note = top / "t.jsonl"
    note.write_text(json.dumps({"message": {"role": "assistant", "content": [{"type": "text", "text": "More or less done."}]}}),
                    encoding="utf-8")
    got = reply({"hook_event_name": "Stop", "cwd": str(top), "session_id": "e", "transcript_path": str(note)})
    bad += ["did not read the transcript's last reply"] * (not got)
    tdir = top / "tests"
    tdir.mkdir()
    (tdir / "test_parse.py").write_text("def test_parse_empty():\n    assert True\n", encoding="utf-8")
    got = nodes(["parse gives nothing on empty input", "", "the cache needs a test someday"], named_tests(tdir))
    bad += [f"node lines wrong {got}"] * (len(got) != 2 or "test_parse.py::test_parse_empty" not in got[0] or "must fail" not in got[0])
    bad += ["generic word test matched a gap"] * (len(got) < 2 or "| UNTESTED |" not in got[1])
    return kit.report("lift.softgap", bad)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--nodes"]:
        print("\n".join(nodes(sys.stdin.read().splitlines(), named_tests(Path(sys.argv[2] if len(sys.argv) > 2 else "tests")))))
        sys.exit(0)
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
