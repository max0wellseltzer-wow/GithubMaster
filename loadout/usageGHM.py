"""usageGHM - what a workspace's sessions spent, and on what, read from Claude Code's own transcripts. On command
only: no hook, no model, nothing written anywhere.

    python <GithubMaster>/loadout/usageGHM.py <repo>              # the last 15 sessions, then the scoreboard
    python <GithubMaster>/loadout/usageGHM.py <repo> --last 40
    python <GithubMaster>/loadout/usageGHM.py <repo> --week       # one row per week instead of per session
    python <GithubMaster>/loadout/usageGHM.py --selftest

Why it exists. People misjudge their own time: METR's developers felt 20% faster with AI and measured 19% slower
(2025), and time diaries find claimed work hours well above logged ones. A toolkit's builder has the same blind
spot about its pieces. GithubMaster's rule is numbers before any piece warns or refuses, and "no piece measures
whether a piece is used" (perm handoff 2026-11-17, SHORTLIST.md). This is the "rent report" that handoff approved
as on-command only. Thresholds are the owner's: it reports and judges nothing.

Where it reads. ~/.claude/projects/<the folder's path with every other character than a letter or digit made
'-'>/<session>.jsonl, for the repo and each of its git worktrees (CLAUDE_CONFIG_DIR moves ~/.claude), plus each
session's helpers in <session>/subagents/*.jsonl. The transcript format is Claude Code's own and can change: a
line it cannot read is skipped and counted, never guessed.

Per session:
    calls      model calls (one per message id; a reply streamed over several lines is one call). A message Claude
               Code wrote itself (model "<synthetic>", after a restart) is no call: until 2026-12-04 it was counted,
               and one standing 20 s before a cold call hid a 167k-token rewrite, the dearest call of its session
    start      tokens of the first call: what a session costs before it has done anything (a week: the average)
    peak       the largest context any call carried: every later call reads about this much (a week: the largest)
    in / write / read / out   tokens: fresh input, written to the prompt cache, read from it, output
    cold       a call that came after a gap longer than the cache's life (1 h when the call before wrote to the
               1-hour cache, else 5 min) and wrote FLOOR or more tokens: the whole history paid for again
    rewritten  the tokens those cold calls wrote
    w%         the cache writes' share of what the cache cost: writes x1.25 (5 min) or x2 (1 h) against reads
               x0.1 (x0.05 on the 5.5 models). Prices: platform.claude.com prompt-caching page, read 2026-11-20
    helpers    helper sessions (subagents) and the tokens they used, all kinds together
    goals      goals set with `goal:` (kits/limit/goal/goal.line). More than one is a session that switched tasks
    stub       a shutdown stub was written for it (kits/remember/shutdown/shutdown.stub)
    back       times a Stop hook sent the session back (the gate's checks failing)
    hooks / results   kilobytes hooks ADDED to the session's context, and kilobytes of tool results in it. A hook
               that replaces (a trimmed result, a rewritten command, an ask) adds nothing of its own: its result is
               under `results` already. Until 2026-12-04 those were counted too: 42 of one session's 66 kB
    skills     skills the session invoked
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.dont_write_bytecode = True     # it loads other tools, and must leave no cache among the code, even when run without -B
sys.path.insert(0, str(Path(__file__).resolve().parent))
import settings_merge  # noqa: E402  (the owner's name: the scoreboard's lines are theirs to set)

FLOOR = 20_000          # a cold call smaller than this is not worth naming (cache.keep's floor)
TTL_1H, TTL_5M = 3600, 300
WRITE_5M, WRITE_1H = 1.25, 2.0
GOAL = re.compile(r"\A\s*goal\s*:", re.I)


def project_dirs(repo: Path) -> list[Path]:
    """The transcript folders of the repo and of every git worktree of it."""
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    done = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"], capture_output=True, text=True,
                          encoding="utf-8", errors="replace")
    trees = [line[9:].strip() for line in done.stdout.splitlines() if line.startswith("worktree ")] or [str(repo)]
    names = {re.sub(r"[^A-Za-z0-9]", "-", str(Path(tree).resolve())) for tree in trees + [str(repo)]}
    return sorted(base / name for name in names if (base / name).is_dir())


def stubs(repo: Path) -> set[str]:
    """The first 8 characters of every session a shutdown stub was written for, in the repo and its worktrees."""
    done = subprocess.run(["git", "-C", str(repo), "rev-parse", "--git-common-dir"], capture_output=True, text=True)
    common = (Path(repo) / done.stdout.strip()).resolve() if done.returncode == 0 and done.stdout.strip() else None
    found = [*common.glob("ghm-shutdown/*_*.md"), *common.glob("worktrees/*/ghm-shutdown/*_*.md")] if common else []
    return {path.stem.split("_", 1)[1] for path in found}


def read_jsonl(path: Path) -> tuple[list[dict], int]:
    """The lines of a transcript, and how many could not be read."""
    out, bad = [], 0
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return [], 1
    for line in text.splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            bad += 1
            continue
        if isinstance(item, dict):
            out.append(item)
    return out, bad


def when(item: dict) -> datetime | None:
    try:
        return datetime.fromisoformat(str(item.get("timestamp")).replace("Z", "+00:00"))
    except ValueError:
        return None


def calls(lines: list[dict]) -> list[tuple[datetime | None, dict, str]]:
    """One (time, usage, model) per model call: the last line of each message id."""
    last: dict[str, tuple] = {}
    for item in lines:
        message = item.get("message") if isinstance(item.get("message"), dict) else {}
        if item.get("type") == "assistant" and isinstance(message.get("usage"), dict) and message.get("model") != "<synthetic>":
            last[str(message.get("id") or len(last))] = (when(item), message["usage"], str(message.get("model", "")))
    return sorted(last.values(), key=lambda call: (call[0] is not None, call[0].timestamp() if call[0] else 0))


def message_text(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(message_text(part.get("content", part.get("text", ""))) for part in content if isinstance(part, dict))
    return ""


def session_row(path: Path, done_stubs: set[str]) -> dict:
    lines, bad = read_jsonl(path)
    row = {"session": path.stem[:8], "began": None, "calls": 0, "in": 0, "write": 0, "read": 0, "out": 0,
           "cold": 0, "rewritten": 0, "weight_write": 0.0, "weight_read": 0.0, "helpers": 0, "helper_tokens": 0,
           "goals": 0, "stub": path.stem[:8] in done_stubs, "back": 0, "hooks": 0, "results": 0, "skills": 0,
           "unread": bad, "start": 0, "peak": 0}
    before = None
    for at, usage, model in calls(lines):
        get = lambda key: int(usage.get(key) or 0)      # noqa: E731
        wrote = get("cache_creation_input_tokens")
        split = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else {}
        hour = int(split.get("ephemeral_1h_input_tokens") or 0)
        row["calls"] += 1
        row["in"], row["write"], row["read"], row["out"] = (row["in"] + get("input_tokens"), row["write"] + wrote,
                                                           row["read"] + get("cache_read_input_tokens"), row["out"] + get("output_tokens"))
        carried = get("input_tokens") + wrote + get("cache_read_input_tokens")
        row["start"], row["peak"] = row["start"] or carried, max(row["peak"], carried)
        row["weight_write"] += WRITE_1H * hour + WRITE_5M * (wrote - hour)
        row["weight_read"] += (0.05 if "5-5" in model else 0.1) * get("cache_read_input_tokens")
        if before and at and before[0]:
            life = TTL_1H if before[1] else TTL_5M
            if (at - before[0]).total_seconds() > life and wrote >= FLOOR:
                row["cold"] += 1
                row["rewritten"] += wrote
        before = (at, hour > 0)
        row["began"] = row["began"] or at
    for item in lines:
        kind, message = item.get("type"), item.get("message") if isinstance(item.get("message"), dict) else {}
        row["began"] = row["began"] or when(item)
        if kind == "user" and not item.get("isSidechain"):
            content = message.get("content")
            if isinstance(content, str) and GOAL.match(content):
                row["goals"] += 1
            if "Stop hook feedback" in message_text(content):
                row["back"] += 1
            if isinstance(content, list):
                row["results"] += sum(len(message_text(part.get("content", ""))) for part in content
                                      if isinstance(part, dict) and part.get("type") == "tool_result")
        elif kind == "assistant" and isinstance(message.get("content"), list):
            row["skills"] += sum(1 for part in message["content"] if isinstance(part, dict)
                                 and part.get("type") == "tool_use" and part.get("name") == "Skill")
        elif kind == "attachment" and isinstance(item.get("attachment"), dict):
            said = item["attachment"]
            if str(said.get("type", "")).startswith("hook"):
                row["hooks"] += hook_added(said)
    for helper in sorted((path.parent / path.stem / "subagents").glob("*.jsonl")):
        row["helpers"] += 1
        for _, usage, _ in calls(read_jsonl(helper)[0]):
            row["helper_tokens"] += sum(int(usage.get(key) or 0) for key in
                                        ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    return row


def rows_for(repo: Path) -> list[dict]:
    done_stubs = stubs(repo)
    paths = [path for folder in held_by(repo)[1] for path in folder.glob("*.jsonl")]
    rows = [session_row(path, done_stubs) for path in paths]
    return sorted(rows, key=lambda row: row["began"] or datetime.fromtimestamp(0).astimezone())


def held_by(repo: Path) -> tuple[Path, list[Path]]:
    """(the folder whose sessions are shown, their transcript folders): the repo's own, or else those of the nearest
    folder above it that a session began in. A cloud session over several repos begins in the folder that holds
    them, so asked about any one of them this tool said "no transcripts" while that session was running."""
    repo = Path(repo).resolve()
    for folder in (repo, *repo.parents):
        found = project_dirs(folder)
        if found:
            return folder, found
    return repo, []


def hook_added(said: dict) -> int:
    """Characters one hook attachment added to the context: its additionalContext, or its plain output."""
    content = said.get("content") or said.get("stdout") or ""
    text = "".join(str(part) for part in content) if isinstance(content, list) else str(content)
    try:
        told = json.loads(text) if text.lstrip().startswith("{") else None
    except ValueError:
        told = None
    if isinstance(told, dict) and isinstance(told.get("hookSpecificOutput"), dict):
        return len(str(told["hookSpecificOutput"].get("additionalContext") or "")) + len(str(told.get("systemMessage") or ""))
    return len(text)


def k(number: float) -> str:
    return f"{number / 1e6:.1f}M" if number >= 1e6 else f"{number / 1e3:.0f}k" if number >= 1e3 else str(int(number))


def share(row: dict) -> str:
    spent = row["weight_write"] + row["weight_read"]
    return f"{100 * row['weight_write'] / spent:.0f}%" if spent else "-"


COLUMNS = ("when", "session", "calls", "start", "peak", "in", "write", "read", "out", "cold", "rewritten", "w%", "helpers", "goals",
           "stub", "back", "hooks", "results", "skills")


def table(rows: list[dict], label: str) -> list[str]:
    out = ["| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    for row in rows:
        cells = [row["began"].strftime("%Y-%m-%d %H:%M") if label == "session" and row["began"] else row.get("label", "?"),
                 row["session"], str(row["calls"]), k(row["start"] / row.get("count", 1)), k(row["peak"]), k(row["in"]), k(row["write"]), k(row["read"]), k(row["out"]),
                 str(row["cold"]), k(row["rewritten"]), share(row), f"{row['helpers']} ({k(row['helper_tokens'])})",
                 str(row["goals"]), ("yes" if row["stub"] else "no") if label == "session" else str(row["stub"]),
                 str(row["back"]), k(row["hooks"]) + "B", k(row["results"]) + "B", str(row["skills"])]
        out.append("| " + " | ".join(cells) + " |")
    return out


def by_week(rows: list[dict]) -> list[dict]:
    weeks: dict[str, dict] = {}
    for row in rows:
        began = row["began"]
        label = (began - timedelta(days=began.weekday())).strftime("week of %Y-%m-%d") if began else "undated"
        week = weeks.setdefault(label, {key: 0 for key in row} | {"label": label, "session": "", "began": began})
        for key, value in row.items():
            if key == "peak":
                week[key] = max(week[key], value)
            elif isinstance(value, (int, float)) and key != "began":
                week[key] += value
        week["count"] = week.get("count", 0) + 1
        week["session"] = f"{week['count']} sessions"
    return list(weeks.values())


def scoreboard(rows: list[dict]) -> list[str]:
    """Lead measures, as Newport (and 4DX) use them: things a session can change today. No thresholds: the owner sets them."""
    n = len(rows) or 1
    total = {key: sum(row[key] for row in rows) for key in ("cold", "rewritten", "back", "helpers", "helper_tokens",
                                                             "skills", "hooks", "results", "weight_write", "weight_read")}
    one = sum(1 for row in rows if row["goals"] == 1)
    many = sum(1 for row in rows if row["goals"] > 1)
    stubbed = sum(1 for row in rows if row["stub"])
    spent = total["weight_write"] + total["weight_read"]
    return [f"Scoreboard over {len(rows)} sessions (lead measures; {settings_merge.owner()} sets any line to hold them to):",
            f"  one goal (a fenced block):       {100 * one // n}% of sessions; more than one goal: {100 * many // n}%",
            f"  ended with a shutdown stub:      {100 * stubbed // n}%",
            f"  cold resumes (rest paid twice):  {total['cold']}, {k(total['rewritten'])} tokens written again",
            f"  cache writes' share of cache:    {100 * total['weight_write'] / spent:.0f}% of what the cache cost" if spent else
            "  cache writes' share of cache:    -",
            f"  sent back by a Stop hook:        {total['back']}",
            f"  helpers:                         {total['helpers']}, {k(total['helper_tokens'])} tokens",
            f"  put in context: hook output {k(total['hooks'])}B, tool results {k(total['results'])}B; skills invoked: {total['skills']}"]


def selftest() -> int:
    import tempfile
    problems = []
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        record = Path(tmp) / "abcdef1234.jsonl"
        call = lambda mid, at, write, read, hour=True, model="claude-opus-5-5": {   # noqa: E731
            "type": "assistant", "timestamp": at, "message": {"id": mid, "model": model, "content": [], "usage": {
                "input_tokens": 3, "cache_creation_input_tokens": write, "cache_read_input_tokens": read, "output_tokens": 10,
                "cache_creation": {"ephemeral_1h_input_tokens": write if hour else 0}}}}
        lines = [{"type": "user", "timestamp": "2026-11-20T08:00:00Z", "message": {"content": "goal: ship it | done: x"}},
                 call("m1", "2026-11-20T08:00:05Z", 30_000, 0), call("m1", "2026-11-20T08:00:06Z", 30_000, 0),
                 call("m2", "2026-11-20T08:10:00Z", 500, 30_000),
                 # what Claude Code writes itself after a restart ("No response requested."): no model call, no cache
                 {"type": "assistant", "timestamp": "2026-11-20T09:59:40Z", "message": {"id": "s1", "model": "<synthetic>",
                  "content": [], "usage": {"input_tokens": 0, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 0}}},
                 call("m3", "2026-11-20T10:00:00Z", 31_000, 0),            # two hours later, past the 1-hour cache: cold
                 {"type": "user", "message": {"content": [{"type": "tool_result", "content": "x" * 400}]}},
                 {"type": "user", "message": {"content": "Stop hook feedback: a check failed"}},
                 {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill"}]}},
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": "y" * 120}},
                 {"type": "attachment", "attachment": {"type": "hook_additional_context", "content": ["z" * 30]}},
                 # a hook that REPLACES (a trimmed result, a rewritten command, an ask) adds nothing of its own
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": json.dumps({"hookSpecificOutput": {
                     "hookEventName": "PostToolUse", "updatedToolOutput": "t" * 500}})}},
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": json.dumps({"hookSpecificOutput": {
                     "hookEventName": "PreToolUse", "updatedInput": {"command": "rtk ls"}, "permissionDecisionReason": "r" * 90}})}},
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": json.dumps({"hookSpecificOutput": {
                     "hookEventName": "SessionStart", "additionalContext": "c" * 40}})}},
                 "not json"]
        record.write_text("\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines), encoding="utf-8")
        (Path(tmp) / "abcdef1234" / "subagents").mkdir(parents=True)
        (Path(tmp) / "abcdef1234" / "subagents" / "agent-1.jsonl").write_text(
            json.dumps(call("h1", "2026-11-20T08:01:00Z", 100, 900)), encoding="utf-8")
        row = session_row(record, {"abcdef12"})
        for key, want in (("calls", 3), ("write", 61_500), ("read", 30_000), ("cold", 1), ("rewritten", 31_000),
                          ("goals", 1), ("back", 1), ("skills", 1), ("results", 400), ("hooks", 190), ("helpers", 1),
                          ("start", 30_003), ("peak", 31_003),
                          ("helper_tokens", 1013), ("stub", True), ("unread", 1)):
            if row[key] != want:
                problems.append(f"{key}: wanted {want}, got {row[key]}")
        if share(row) != "99%":          # writes 123,000 x2 against reads 30,000 x0.05 = 1,500
            problems.append(f"the cache writes' share came out {share(row)}, not 99%")
        rendered = "\n".join(table([row], "session") + table(by_week([row]), "week") + scoreboard([row]))
        both = by_week([row, dict(row, start=10_003, peak=90_000)])[0]
        if (both["start"], both["peak"], both["calls"]) != (40_006, 90_000, 6):
            problems.append(f"a week's start is not the sum to average and its peak not the largest: {both['start']}, {both['peak']}")
        if "| 20k | 90k |" not in "\n".join(table([both], "week")):
            problems.append("a week's row does not show the average start and the largest peak")
        old, os.environ["CLAUDE_CONFIG_DIR"] = os.environ.get("CLAUDE_CONFIG_DIR"), tmp     # a session begun in the folder above
        try:
            inner = Path(tmp) / "many" / "one"
            inner.mkdir(parents=True)
            above = Path(tmp) / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(inner.parent.resolve()))
            above.mkdir(parents=True)
            if held_by(inner) != (inner.parent.resolve(), [above]):
                problems.append(f"a repo inside the folder a session began in was not found: {held_by(inner)}")
            if held_by(Path(tmp) / "projects")[1]:
                problems.append("a folder no session began in or above was given sessions")
        finally:
            os.environ.pop("CLAUDE_CONFIG_DIR") if old is None else os.environ.__setitem__("CLAUDE_CONFIG_DIR", old)
        for want in ("2026-11-20 08:00", "week of 2026-11-16", "one goal (a fenced block):       100%", "1 sessions"):
            if want not in rendered:
                problems.append(f"the report does not say {want!r}")
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("USAGE " + ("FAILED" if problems else "OK"))
    return 1 if problems else 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser(description="what a workspace's sessions spent, from Claude Code's transcripts")
    ap.add_argument("repo")
    ap.add_argument("--last", type=int, default=15, help="sessions shown (default 15)")
    ap.add_argument("--week", action="store_true", help="one row per week")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    rows = rows_for(repo)
    if not rows:
        print(f"No Claude Code transcripts found for {repo.as_posix()}, its worktrees or any folder above it.")
        return 0
    if held_by(repo)[0] != repo:
        print(f"No session began in {repo.as_posix()}. These began in {held_by(repo)[0].as_posix()}, which holds it "
              "(a session over several repos); what they spent is not split by repo.\n")
    shown = rows[-a.last:]
    print("\n".join(table(by_week(rows), "week") if a.week else table(shown, "session")))
    unread = sum(row["unread"] for row in rows)
    if unread:
        print(f"\n{unread} transcript lines could not be read (the format may have changed); they are left out.")
    print("\n" + "\n".join(scoreboard(rows if a.week else shown)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
