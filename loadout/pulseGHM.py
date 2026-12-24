"""pulseGHM - the pulse the acupuncturist reads: where the last session spent more than this workspace usually
does, each point with the piece that closes it. Reads transcripts only (through usageGHM, the one reader of them).

    python <GithubMaster>/loadout/pulseGHM.py <repo>                  # the last session (also: ghm pulse)
    python <GithubMaster>/loadout/pulseGHM.py <repo> --session <id>   # one session by its first characters
    python <GithubMaster>/loadout/pulseGHM.py --selftest

At a session start it runs inside acupuncturistGHM (its `flow` meridian), so a workspace has one start hook, one
told-once memory and one block of output: the acupuncturist reads the workspace's state (git, the start load,
scratch), this reads how the last session went. Neither sees what the other does: on 17 planted faults they caught
8 and 6 with no overlap (workshop/research/2026-12-04_clinic-experiment/RESULTS.md).

A point that needs a norm is pressed only when the last session is ABOVE EVERY ONE of the BASELINE sessions before
it AND at least RATIO times their median, and over a floor. "Above every one" bounds false alarms at 1 in
BASELINE + 1 however much sessions vary; 2x the median alone fired on 9% to 29% of ordinary sessions once their
spread passed lognormal sigma 0.5 (same RESULTS.md). With fewer than MIN_BASELINE sessions before it, such points
stay silent. Points:
    cold      cache rewrites: the whole history written again after a gap (usageGHM's cold calls)    norm
    results   tool-result bytes put in context, and the single largest result, by tool and input     norm
    hooks     hook bytes of their own, and the event whose hooks said most                            norm
    helpers   helper (subagent) tokens above the main thread's own                                    absolute
    reread    one file read whole 3+ times                                                            absolute
    back      Stop hooks sending the session back 3+ times                                            absolute
    breath    COMPACT_MAX or more compactions in one session (pulmonologistGHM's breathless)          absolute
Reads only; writes nothing; no model.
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
RATIO = 2.0              # and at least twice their median
FLOOR = {"cold": 20_000, "results": 150_000, "hooks": 20_000, "helpers": 200_000}   # tokens, bytes, bytes, tokens
COMPACT_MAX = 2          # pulmonologistGHM's
MOST = 3                 # points said at one start

NEEDLE = {
    "cold": "cache.keep (kits/limit/cache), or /clear before a long break",
    "results": "trim.pointer / trim.shell (kits/shrink/trim): long output on disk, a pointer in context",
    "hooks": "that event's hooks (.claude/settings.json, or its switchboard: `ghm context show`): quiet the one that repeats itself",
    "helpers": "subagents.lean (kits/limit/subagents): helpers that start small and report short",
    "reread": "reads.once / reads.outline (kits/find/reads): read once, then by line ranges",
    "back": "read what the Stop hook said the first time; the quality stack refuses a third repeat",
    "breath": "`python loadout/pulmonologistGHM.py .` for what filled it; one goal per session (goal.line)",
}


def extra(path: Path) -> dict:
    """What usageGHM's row does not hold: the largest tool result, files read whole, hook bytes by event, compactions."""
    lines, _ = usageGHM.read_jsonl(path)
    uses, reads, by_event, compactions = {}, {}, {}, 0
    largest = (0, "")
    for item in lines:
        message = item.get("message") if isinstance(item.get("message"), dict) else {}
        content = message.get("content")
        if item.get("type") == "system" and item.get("subtype") == "compact_boundary":
            compactions += 1
        elif item.get("type") == "assistant" and isinstance(content, list):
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
                by_event[event] = by_event.get(event, 0) + usageGHM.hook_added(said)
    return {"largest": largest, "reads": reads, "by_event": by_event, "compactions": compactions}


def kb(number: float) -> str:
    return f"{number / 1000:.0f} KB" if number >= 1000 else f"{number:.0f} B"


def pressed(value: float, before: list[float], floor: float) -> bool:
    """Above every session before it, at least RATIO times their median, and over the floor."""
    return value >= floor and value > max(before) and value >= RATIO * max(statistics.median(before), 1)


def pulse(last: dict, more: dict, before: list[dict]) -> list[tuple[float, str]]:
    """The pressed points of one session, strongest first: (how far above, `<point>  <what>  needle: <piece>`)."""
    points = []
    if len(before) >= MIN_BASELINE:
        for key, field in (("cold", "rewritten"), ("results", "results"), ("hooks", "hooks")):
            value, history = last[field], [row[field] for row in before]
            if not pressed(value, history, FLOOR[key]):
                continue
            usual = statistics.median(history)
            if key == "cold":
                what = f"{last['cold']} cache rewrite(s), {value:,} tokens written again (usual {usual:,.0f})"
            elif key == "results":
                size, tool = more["largest"]
                what = f"{kb(value)} of tool results (usual {kb(usual)}); largest {kb(size)}: {tool}"
            else:
                event, size = max(more["by_event"].items(), key=lambda pair: pair[1], default=("?", 0))
                what = f"{kb(value)} of hook output (usual {kb(usual)}); most from {event}: {kb(size)}"
            points.append((value / max(usual, 1), key, what))
    main = last["in"] + last["write"] + last["read"] + last["out"]
    if last["helper_tokens"] >= FLOOR["helpers"] and last["helper_tokens"] > main:
        points.append((last["helper_tokens"] / max(main, 1), "helpers",
                       f"{last['helper_tokens']:,} helper tokens, more than the main thread's {main:,}"))
    file, times = max(more["reads"].items(), key=lambda pair: pair[1], default=("", 0))
    if times >= 3:
        points.append((times / 1.5, "reread", f"{Path(file).name} read whole {times} times"))
    if last["back"] >= 3:
        points.append((last["back"] / 1.5, "back", f"Stop hooks sent the session back {last['back']} times"))
    if more["compactions"] >= COMPACT_MAX:
        points.append((more["compactions"] / 1.5, "breath", f"the session compacted {more['compactions']} times"))
    points.sort(key=lambda point: -point[0])
    return [(ratio, f"{key:11} {what}  needle: {NEEDLE[key]}") for ratio, key, what in points[:MOST]]


def transcripts(repo: Path, skip: str = "") -> list[Path]:
    """The workspace's session transcripts, newest first, without the session now starting."""
    paths = [path for folder in usageGHM.project_dirs(repo) for path in folder.glob("*.jsonl") if path.stem != skip]
    return sorted(paths, key=lambda path: path.stat().st_mtime, reverse=True)


def points(repo: Path, skip: str = "", pick: str = "") -> tuple[str, list[str]]:
    """(the session read, its pressed points as lines). acupuncturistGHM calls this for its `flow` meridian."""
    paths = transcripts(repo, skip)
    if pick:
        at = next((i for i, path in enumerate(paths) if path.stem.startswith(pick)), None)
        paths = paths[at:] if at is not None else []
    if not paths:
        return "", []
    stubs = usageGHM.stubs(repo)
    last = usageGHM.session_row(paths[0], stubs)
    before = [row for row in (usageGHM.session_row(path, stubs) for path in paths[1:BASELINE + 1]) if row["calls"]]
    return last["session"], [line for _, line in pulse(last, extra(paths[0]), before)]


def selftest() -> int:
    """Made-up transcripts: four even sessions, then one that leaks; no real session is read."""
    import tempfile

    def session(folder: Path, name: str, result_kb: int, reads: int, hook_kb: int, stamp: int, compact: int = 0) -> None:
        lines = []
        for i in range(reads):
            lines.append({"type": "assistant", "timestamp": "2026-12-01T10:00:00Z", "message": {
                "id": f"m{i}", "usage": {"input_tokens": 10, "output_tokens": 5},
                "content": [{"type": "tool_use", "id": f"t{i}", "name": "Read", "input": {"file_path": "/w/big.py"}}]}})
            lines.append({"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{i}",
                                                                   "content": "x" * (result_kb * 1000 // reads)}]}})
        lines.append({"type": "attachment", "attachment": {"type": "hook_success", "hookEvent": "PostToolUse",
                                                           "content": "h" * hook_kb * 1000}})
        lines += [{"type": "system", "subtype": "compact_boundary"}] * compact
        path = folder / f"{name}.jsonl"
        path.write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")
        os.utime(path, (stamp, stamp))

    kept = os.environ.get("CLAUDE_CONFIG_DIR")
    with tempfile.TemporaryDirectory() as home, tempfile.TemporaryDirectory() as repo:
        os.environ["CLAUDE_CONFIG_DIR"] = home
        folder = Path(home) / "projects" / "".join(c if c.isalnum() else "-" for c in str(Path(repo).resolve()))
        folder.mkdir(parents=True)
        for i in range(4):
            session(folder, f"even{i}", 40 + 10 * i, 1, 2, 1_000 + i)
        quiet = points(Path(repo))
        session(folder, "leaky", 400, 4, 50, 2_000, compact=2)
        name, said = points(Path(repo))
        text = "\n".join(said)
        skipped = points(Path(repo), skip="leaky")
        picked = points(Path(repo), pick="even3")
    if kept is None:
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
    else:
        os.environ["CLAUDE_CONFIG_DIR"] = kept
    rule = (pressed(300, [100, 120, 90], 0) and not pressed(300, [100, 320, 90], 0)      # not above every one
            and not pressed(150, [100, 120, 90], 0) and not pressed(300, [100, 120, 90], 1000))   # under 2x; floor
    checks = {
        "an even pulse says nothing": quiet[1] == [],
        "the leaky session is the one read": name == "leaky",
        "results pressed, the largest named": "Read /w/big.py" in text,
        "a file read whole 4 times is pressed": "big.py read whole 4 times" in text,
        "at most three points": len(said) <= MOST and text.count("needle:") == len(said),
        "every line is `<point> <what> needle:`": all(line.split()[0] in NEEDLE for line in said),
        "the session now starting is skipped": skipped[1] == [],
        "a picked session is read from there": picked[1] == [],
        "the rule: above every one, 2x the median, the floor": rule,
    }
    for name_, ok in checks.items():
        print(f"  {'ok' if ok else 'FAIL'}  {name_}")
    print("PULSE OK" if all(checks.values()) else "PULSE FAILED")
    return 0 if all(checks.values()) else 1


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    pick = sys.argv[sys.argv.index("--session") + 1] if "--session" in sys.argv[:-1] else ""
    args = [arg for arg in sys.argv[1:] if not arg.startswith("--") and arg != pick]
    if not args:
        print(__doc__)
        return 2
    name, said = points(Path(args[0]).resolve(), pick=pick)
    if not name:
        print("pulseGHM: no session transcript for this workspace" + (f" starting {pick}" if pick else ""))
    elif not said:
        print(f"pulseGHM: session {name}: the pulse is even")
    else:
        print(f"pulseGHM: session {name} leaked at {len(said)} point(s):\n" + "\n".join("  " + line for line in said))
    return 0


if __name__ == "__main__":
    sys.exit(main())
