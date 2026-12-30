"""Where this PC stands in its five-hour usage window: what was spent in it, and when it resets.

    UserPromptSubmit hook:  python -S -B .claude/hooks/usage_window.py
    python .claude/hooks/usage_window.py now           the window now, and the last week's windows
    python usage_window.py --selftest

A subscription's usage is counted in windows of five hours that start with the first request after the last window
ended. A heavy task started near a window's end runs into its limit halfway, and the half done is paid again after
the wait (a context rebuilt, files read again). Claude Code shows no window. This hook works it out from the
transcripts every session on this PC wrote (~/.claude/projects/*/, subagents too, the last DAYS days): each
request's usage, weighed by its list price relative to plain input (input 1, cache write 1.25, cache read 0.1,
output 5: "input-token equivalents"), the windows walked from the first request on. Its limit is not known, so the
yardstick is this PC's own: the largest window of the last week. A week whose largest window is under FLOOR (5M) says
nothing about the limit, so there the hook stays silent and budget.price has no yardstick. When the window now passes SHARE of it, the session
is told once per window: spent so far, the week's largest, and the time it resets, so a heavy task can wait for the
reset or be cut smaller. Silent otherwise. A request's own lines are counted once (by message id).
nearest: budget.meter (what the next turn of this session costs) and budget.cap (this session's limit); delta: here
it is the window across every session on the PC, against its own history. Cost every session: no tokens until the
window passes SHARE, then one line, once. State: per transcript, its counted rows, in the system temp folder.
Standard library only.
"""
from __future__ import annotations

import json
import sys
import tempfile
import time
from datetime import datetime
from pathlib import Path

HOURS = 5
DAYS = 7
SHARE = 0.8
FLOOR = 5_000_000
WEIGHT = {"input_tokens": 1.0, "cache_creation_input_tokens": 1.25, "cache_read_input_tokens": 0.1, "output_tokens": 5.0}
HOME = Path(tempfile.gettempdir()) / "ghm-usage-window"


def when(stamp: str) -> float:
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError):
        return 0.0


def rows(path: Path) -> list[list]:
    """[time, weight] for each request in one transcript, each message id once, at its last line: the first is written
    while the reply still streams and holds a few output tokens."""
    seen: dict = {}
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    for line in lines:
        if '"usage"' not in line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        message = event.get("message") if isinstance(event, dict) else None
        usage = message.get("usage") if isinstance(message, dict) else None
        if not isinstance(usage, dict):
            continue
        weight = sum(float(usage.get(part) or 0) * w for part, w in WEIGHT.items())
        if weight > 0:
            key = message.get("id") or len(seen)
            seen[key] = [seen[key][0] if key in seen else when(str(event.get("timestamp") or "")), round(weight)]
    return list(seen.values())


def all_rows(projects: Path, days: int = DAYS, home: Path = HOME, now: float | None = None) -> list[list]:
    """Every request of the last `days` on this PC, oldest first. A transcript unchanged since last time is not re-read."""
    now, out = now or time.time(), []
    cache_path = home / "rows.json"
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    fresh = {}
    for path in projects.glob("**/*.jsonl"):
        try:
            stat = path.stat()
        except OSError:
            continue
        if stat.st_mtime < now - days * 86400:
            continue
        key, mark = str(path), [stat.st_size, stat.st_mtime]
        fresh[key] = cache[key] if key in cache and cache[key][0] == mark else [mark, rows(path)]
        out += [row for row in fresh[key][1] if row[0] >= now - days * 86400]
    home.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(fresh), encoding="utf-8")
    return sorted(out)


def windows(found: list[list]) -> list[list]:
    """[start, spent] for each five-hour window, walked from the first request on."""
    out = []
    for stamp, weight in found:
        if not out or stamp >= out[-1][0] + HOURS * 3600:
            out.append([stamp, 0])
        out[-1][1] += weight
    return out


def current(projects: Path | None = None, home: Path = HOME, now: float | None = None) -> tuple[float, float, float]:
    """(start, spent, the last week's largest window) of the window now; (0, 0, 0) when none is open, and 0 for the
    largest when it is under FLOOR: a light week is no measure of the limit.
    budget.price reads it too: a task whose usual cost is more than the window has left is told the reset time."""
    now = now or time.time()
    found = windows(all_rows(projects or Path.home() / ".claude" / "projects", DAYS, home, now))
    if not found or now >= found[-1][0] + HOURS * 3600:
        return 0.0, 0.0, 0.0
    largest = max((w[1] for w in found[:-1]), default=0)
    return found[-1][0], found[-1][1], largest if largest >= FLOOR else 0


def reply(told: dict, projects: Path | None = None, home: Path = HOME, now: float | None = None) -> str:
    if told.get("hook_event_name") != "UserPromptSubmit":
        return ""
    now = now or time.time()
    start, spent, largest = current(projects, home, now)
    if not start:
        return ""
    told_path = home / "told.json"
    try:
        said = json.loads(told_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        said = {}
    if not largest or spent < SHARE * largest or said.get("start") == start:
        return ""
    told_path.write_text(json.dumps({"start": start}), encoding="utf-8")
    reset = time.strftime("%H:%M", time.localtime(start + HOURS * 3600))
    return (f"[budget.window: this five-hour usage window has spent {spent / 1e6:.1f}M input-token equivalents, "
            f"{spent / largest:.0%} of the largest window of the last {DAYS} days ({largest / 1e6:.1f}M). It resets at "
            f"{reset}. A heavy task started now may meet the limit halfway: tell the owner, and offer to cut it smaller "
            f"or start it after {reset}.]")


def selftest() -> int:
    bad, root = [], Path(tempfile.mkdtemp())
    projects, home = root / "projects", root / "state"
    folder = projects / "-r-a"
    folder.mkdir(parents=True)
    now = time.time()
    def line(stamp, ident, **usage):
        return json.dumps({"type": "assistant", "timestamp": datetime.fromtimestamp(stamp).astimezone().isoformat(),
                           "message": {"id": ident, "usage": usage}}) + "\n"
    old = now - 2 * 86400
    big = "".join(line(old + n * 60, f"o{n}", input_tokens=10, cache_read_input_tokens=10_000_000) for n in range(10))
    (folder / "old.jsonl").write_text(big.replace("10000000", "1000000"), encoding="utf-8")   # a light week: 10 x 100,010
    (folder / "light.jsonl").write_text(line(now - 3600, "l1", cache_read_input_tokens=9_500_000), encoding="utf-8")
    bad += ["95% of a light week's largest window was called near the limit"] * bool(reply({"hook_event_name": "UserPromptSubmit"}, projects, home, now))
    (folder / "light.jsonl").unlink()
    (folder / "old.jsonl").write_text(big, encoding="utf-8")       # a window of 10 x 1,000,010
    small = line(now - 3600, "n1", output_tokens=1) + line(now - 3600, "n1", output_tokens=1000) * 2   # one message, three lines
    (folder / "new.jsonl").write_text(small, encoding="utf-8")
    got = rows(folder / "new.jsonl")
    bad += ["a message's lines were counted more than once"] * (got != [[got[0][0], 5000]] if got else True)
    ask = {"hook_event_name": "UserPromptSubmit"}
    bad += ["a small window was called near its limit"] * bool(reply(ask, projects, home, now))
    more = "".join(line(now - 1800 + n, f"m{n}", cache_read_input_tokens=9_000_000) for n in range(10))
    (folder / "more.jsonl").write_text(more, encoding="utf-8")
    said = reply(ask, projects, home, now)
    bad += ["a window past its share was not told"] * ("resets at" not in said)
    bad += ["the same window was told twice"] * bool(reply(ask, projects, home, now))
    later = now + 6 * 3600
    bad += ["a window that is over was told"] * bool(reply(ask, projects, home, later))
    bad += ["another event was answered"] * bool(reply({"hook_event_name": "Stop"}, projects, home, now))
    for item in bad:
        print("  " + item)
    print("USAGE WINDOW FAILED" if bad else "USAGE WINDOW OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    if sys.argv[1:2] == ["now"]:
        found = windows(all_rows(Path.home() / ".claude" / "projects"))
        for start, spent in found:
            print(f"{time.strftime('%a %H:%M', time.localtime(start))}  {spent / 1e6:8.2f}M")
        if found and time.time() < found[-1][0] + HOURS * 3600:
            print(f"now: {found[-1][1] / 1e6:.2f}M, resets {time.strftime('%H:%M', time.localtime(found[-1][0] + HOURS * 3600))}")
        sys.exit(0)
    try:
        event = json.loads(sys.stdin.read() or "{}")
        event = event if isinstance(event, dict) else {}
        said = reply(event)
        if said:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(said)
    except Exception:                                        # no line is better than a wrong one
        pass
    sys.exit(0)
