"""PostToolUse hook (Edit|Write): names the failing tests from the last run, cheapest first.

    PostToolUse hook (Edit|Write):  python -S -B .claude/hooks/falsify_cheap.py --hook
    python falsify_cheap.py --selftest

Why: the last run's failing tests come back in pytest's own order, so the one that breaks the claim fastest can be
rerun last (card 281, crossed from tests.lastfail and cheapest-falsifier-first: lastfail reruns by name only; this
orders them by the seconds each took in scratch/durations.json, which the test run writes). It reads
.pytest_cache/v/cache/lastfailed and scratch/durations.json and writes nothing. Every failing test is named (none
dropped); a test with no recorded duration sorts last. Silent: no output when lastfailed is missing or empty.
Cost every session: one hook run per Edit or Write; about 150 bytes into the session when tests failed.
Measured: not measured.
Builds the full card as written; the durations file is written by whatever tool the repo uses, not by this piece.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE)] + [str(p / "kits") for p in HERE.parents if p.name == "loadout"][:1]
import hookkit as kit  # noqa: E402


def json_file_or(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def cheapest_first(failing: list, seconds: dict) -> list:
    """The failing node ids ordered by recorded seconds, unknown durations last; ties keep the lastfailed order."""
    return sorted(failing, key=lambda node: (node not in seconds, seconds.get(node, 0.0)))


def reply(ev: dict) -> dict | None:
    if ev.get("hook_event_name", "PostToolUse") != "PostToolUse":
        return None
    top = kit.root(ev)
    failed = json_file_or(top / ".pytest_cache" / "v" / "cache" / "lastfailed", {})
    failing = [node for node, flag in failed.items() if flag] if isinstance(failed, dict) else []
    if not failing:
        return None
    seconds = json_file_or(top / "scratch" / "durations.json", {})
    seconds = {k: float(v) for k, v in seconds.items() if isinstance(v, (int, float))} if isinstance(seconds, dict) else {}
    parts = [f"{node} ({seconds[node]:.2f}s)" if node in seconds else node for node in cheapest_first(failing, seconds)]
    return kit.context("PostToolUse", "failing, cheapest first: " + "; ".join(parts))


def selftest() -> int:
    top = kit.sandbox()
    bad = []
    ev = {"hook_event_name": "PostToolUse", "tool_name": "Edit", "cwd": str(top)}
    cache = top / ".pytest_cache" / "v" / "cache"
    cache.mkdir(parents=True)
    (cache / "lastfailed").write_text(json.dumps({"t/a.py::slow": True, "t/a.py::fast": True, "t/a.py::new": True}),
                                      encoding="utf-8")
    (top / "scratch").mkdir()
    (top / "scratch" / "durations.json").write_text(json.dumps({"t/a.py::slow": 4.0, "t/a.py::fast": 0.1}),
                                                    encoding="utf-8")
    text = (reply(ev) or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    order = [text.find(n) for n in ("fast", "slow", "new")]
    bad += [f"not cheapest first: {text!r}"] * (not (0 <= order[0] < order[1] < order[2]))
    bad += ["a failing test was dropped"] * any(n not in text for n in ("slow", "fast", "new"))
    (cache / "lastfailed").write_text("{}", encoding="utf-8")
    bad += ["silent case spoke: empty lastfailed"] * (reply(ev) is not None)
    (cache / "lastfailed").unlink()
    bad += ["silent case spoke: no lastfailed"] * (reply(ev) is not None)
    return kit.report("falsify.cheap", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if sys.argv[1:2] == ["--selftest"] else kit.run(reply)
