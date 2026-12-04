"""acupunctureGHM - at a session's start, reads the last session's pulse and names at most three points where its
usage leaked, each with the one piece (the needle) that closes it. Silent when the pulse is even.

    python <GithubMaster>/loadout/acupunctureGHM.py <repo>                  # the last finished session
    python <GithubMaster>/loadout/acupunctureGHM.py <repo> --session <id>   # one session by its first characters
    python <GithubMaster>/loadout/acupunctureGHM.py --start <repo>          # the SessionStart hook (reads the event)
    python <GithubMaster>/loadout/acupunctureGHM.py --selftest

How it differs from the doctor. doctorGHM asks whether the pieces are there and working: structure, read from
files. This asks where the last session spent more than this workspace usually does: flow, read from Claude Code's
own transcripts (through usageGHM, the one reader of them). A workspace can be ALIVE to the doctor and still leak.

The pulse is taken against the workspace's own norm, never a fixed number: a point is pressed when the last
session is at least twice the median of the BASELINE sessions before it, and above a floor small enough to ignore.
With fewer than MIN_BASELINE sessions before it, the points that need a norm stay silent. Points:
    cold     cache rewrites: the whole history written again after a gap (usageGHM's cold calls)
    results  tool-result kilobytes put in context, and the single largest result, by tool and input
    hooks    hook-output kilobytes, and the event whose hooks said most
    reread   one file read 3+ times whole (no norm needed: a file read that often belongs in a note)
    back     Stop hooks sending the session back 3+ times (no norm needed: a circle)
    helpers  helper (subagent) tokens above the main thread's own
Reads only; writes nothing; no model. At --start it speaks only on a new session (startup or clear), not on a
resume or after a compaction, and reads at most BASELINE + 1 transcripts, newest first.
"""

from __future__ import annotations

import json
import os
import statistics
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import usageGHM  # noqa: E402  (the one reader of transcripts)

BASELINE = 10            # sessions before the last that make its norm
MIN_BASELINE = 3         # fewer than this and no norm is claimed
RATIO = 2.0              # pressed at twice the norm
FLOOR = {"cold": 20_000, "results": 150_000, "hooks": 20_000, "helpers": 200_000}   # tokens, bytes, bytes, tokens
MOST = 3                 # needles said at one start

NEEDLE = {
    "cold": "cache.keep (kits/limit/cache): the cache kept warm across a pause, or /clear before a long break",
    "results": "trim.pointer / trim.shell (kits/shrink/trim): long output kept on disk, a pointer in context",
    "hooks": "that event's hooks in .claude/settings.json: quiet the one that repeats itself",
    "reread": "reads.once / reads.outline (kits/find/reads): a file read once, then by its lines",
    "back": "read what the Stop hook said the first time; the quality stack refuses the same failure thrice",
    "helpers": "subagents.lean (kits/limit/subagents): helpers that start small and return short reports",
}


def extra(path: Path) -> dict:
    """What usageGHM's row does not hold: the largest tool result, files read whole more than once, and hook bytes by event."""
    lines, _ = usageGHM.read_jsonl(path)
    uses, reads, by_event = {}, {}, {}
    largest = (0, "")
    for item in lines:
        message = item.get("message") if isinstance(item.get("message"), dict) else {}
        content = message.get("content")
        if item.get("type") == "assistant" and isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    given = part.get("input") if isinstance(part.get("input"), dict) else {}
                    said = given.get("command") or given.get("file_path") or given.get("pattern") or ""
                    uses[part.get("id")] = f"{part.get('name')} {' '.join(str(said).split())[:60]}".strip()
                    if part.get("name") == "Read" and given.get("file_path") and not given.get("offset"):
                        reads[given["file_path"]] = reads.get(given["file_path"], 0) + 1
        elif item.get("type") == "user" and isinstance(content, list) and not item.get("isSidechain"):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "tool_result":
                    size = len(usageGHM.message_text(part.get("content", "")))
                    if size > largest[0]:
                        largest = (size, uses.get(part.get("tool_use_id"), "a tool"))
        elif item.get("type") == "attachment" and isinstance(item.get("attachment"), dict):
            said = item["attachment"]
            if str(said.get("type", "")).startswith("hook"):
                event = str(said.get("hookEvent") or said.get("hookName") or "?").split(":")[0]
                by_event[event] = by_event.get(event, 0) + len(str(said.get("content") or said.get("stdout") or ""))
    return {"largest": largest, "reads": reads, "by_event": by_event}


def kb(number: float) -> str:
    return f"{number / 1000:.0f} KB" if number >= 1000 else f"{number:.0f} B"


def pulse(last: dict, more: dict, before: list[dict]) -> list[tuple[float, str, str]]:
    """The pressed points of one session against its norm, strongest first: (how far above, what, needle)."""
    points = []
    if len(before) >= MIN_BASELINE:
        for key, field in (("cold", "rewritten"), ("results", "results"), ("hooks", "hooks")):
            value, usual = last[field], statistics.median(row[field] for row in before)
            if value < FLOOR[key] or value < RATIO * max(usual, 1):
                continue
            if key == "cold":
                what = f"cold     {last['cold']} cache rewrite(s), {value:,} tokens written again (usual {usual:,.0f})"
            elif key == "results":
                size, tool = more["largest"]
                what = f"results  {kb(value)} of tool results (usual {kb(usual)}); largest {kb(size)}: {tool}"
            else:
                event, size = max(more["by_event"].items(), key=lambda pair: pair[1], default=("?", 0))
                what = f"hooks    {kb(value)} of hook output (usual {kb(usual)}); most from {event}: {kb(size)}"
            points.append((value / max(usual, 1), what, NEEDLE[key]))
        main = last["in"] + last["write"] + last["read"] + last["out"]
        if last["helper_tokens"] >= FLOOR["helpers"] and last["helper_tokens"] > main:
            points.append((last["helper_tokens"] / max(main, 1), f"helpers  {last['helper_tokens']:,} helper tokens, "
                           f"more than the main thread's {main:,}", NEEDLE["helpers"]))
    file, times = max(more["reads"].items(), key=lambda pair: pair[1], default=("", 0))
    if times >= 3:
        points.append((times / 1.5, f"reread   {Path(file).name} read whole {times} times", NEEDLE["reread"]))
    if last["back"] >= 3:
        points.append((last["back"] / 1.5, f"back     Stop hooks sent the session back {last['back']} times", NEEDLE["back"]))
    return sorted(points, key=lambda point: -point[0])[:MOST]


def transcripts(repo: Path, skip: str = "") -> list[Path]:
    """The workspace's session transcripts, newest first, without the session now starting."""
    paths = [path for folder in usageGHM.project_dirs(repo) for path in folder.glob("*.jsonl") if path.stem != skip]
    return sorted(paths, key=lambda path: path.stat().st_mtime, reverse=True)


def needles(repo: Path, skip: str = "", pick: str = "") -> list[str]:
    """The lines said about one session: nothing when its pulse is even."""
    paths = transcripts(repo, skip)
    if pick:
        at = next((i for i, path in enumerate(paths) if path.stem.startswith(pick)), None)
        if at is None:
            return [f"acupunctureGHM: no session starting {pick} in {repo}"]
        paths = paths[at:]
    if not paths:
        return []
    stubs = usageGHM.stubs(repo)
    last = usageGHM.session_row(paths[0], stubs)
    before = [usageGHM.session_row(path, stubs) for path in paths[1:BASELINE + 1]]
    points = pulse(last, extra(paths[0]), [row for row in before if row["calls"]])
    if not points:
        return []
    head = f"acupunctureGHM: session {last['session']} leaked at {len(points)} point(s), against this workspace's own norm:"
    return [head] + [f"  {what}\n    needle: {needle}" for _, what, needle in points]


def selftest() -> int:
    """Made-up transcripts: four even sessions, then one that leaks; no real session is read."""
    import tempfile

    def session(folder: Path, name: str, result_kb: int, reads: int, hook_kb: int, stamp: int) -> None:
        lines = []
        for i in range(reads):
            lines.append({"type": "assistant", "timestamp": "2026-12-01T10:00:00Z", "message": {
                "id": f"m{i}", "usage": {"input_tokens": 10, "output_tokens": 5},
                "content": [{"type": "tool_use", "id": f"t{i}", "name": "Read", "input": {"file_path": "/w/big.py"}}]}})
            lines.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}",
                                                                   "content": "x" * (result_kb * 1000 // reads)}]}})
        lines.append({"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": "PostToolUse",
                                                           "content": "h" * hook_kb * 1000}})
        path = folder / f"{name}.jsonl"
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        os.utime(path, (stamp, stamp))

    kept = os.environ.get("CLAUDE_CONFIG_DIR")
    with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as repo:
        os.environ["CLAUDE_CONFIG_DIR"] = home
        folder = Path(home) / "projects" / "".join(c if c.isalnum() else "-" for c in str(Path(repo).resolve()))
        folder.mkdir(parents=True)
        for i in range(4):
            session(folder, f"even{i}", 40, 1, 2, 1_000 + i)
        quiet = needles(Path(repo))
        session(folder, "leaky", 400, 4, 50, 2_000)
        text = "\n".join(needles(Path(repo)))
        skipped = needles(Path(repo), skip="leaky")
        picked = needles(Path(repo), pick="even3")
    if kept is None:
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
    else:
        os.environ["CLAUDE_CONFIG_DIR"] = kept
    checks = {
        "an even pulse says nothing": quiet == [],
        "the leaky session is named": "session leaky" in text,
        "results pressed, the largest named": "results" in text and "Read /w/big.py" in text,
        "a file read whole 4 times is pressed": "big.py read whole 4 times" in text,
        "hooks pressed, by event": "most from PostToolUse" in text,
        "at most three points": text.count("needle:") <= MOST,
        "the session now starting is skipped": skipped == [],
        "a picked session is read from there": picked == [],
    }
    for name, ok in checks.items():
        print(f"  {'ok' if ok else 'FAIL'}  {name}")
    print("ACUPUNCTURE OK" if all(checks.values()) else "ACUPUNCTURE FAILED")
    return 0 if all(checks.values()) else 1


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--")]
    if "--start" in sys.argv:
        try:
            event = {} if sys.stdin.isatty() else json.load(sys.stdin)
        except ValueError:
            event = {}
        event = event if isinstance(event, dict) else {}
        if event.get("source") not in (None, "startup", "clear"):
            return 0                    # a resume or a compaction is the same session: its pulse was read at its start
        try:
            lines = needles(Path(args[0] if args else event.get("cwd") or ".").resolve(),
                            skip=str(event.get("session_id") or ""))
        except Exception:               # a start hook never stops a session; the doctor reports broken tools
            return 0
        print("\n".join(lines), end="\n" if lines else "")
        return 0
    if not args:
        print(__doc__)
        return 2
    pick = sys.argv[sys.argv.index("--session") + 1] if "--session" in sys.argv[:-1] else ""
    args = [arg for arg in args if arg != pick]
    lines = needles(Path(args[0]).resolve(), pick=pick)
    print("\n".join(lines) or "acupunctureGHM: the pulse is even: no point above twice this workspace's norm")
    return 0


if __name__ == "__main__":
    sys.exit(main())
