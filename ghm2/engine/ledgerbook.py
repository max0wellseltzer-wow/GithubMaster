"""The ledgerbook: what a workspace's Claude Code sessions spent, read from Claude Code's own transcripts.

A transcript is ~/.claude/projects/<folder path, every non-alphanumeric character made '-'>/<session>.jsonl (for the
workspace and each git worktree of it; CLAUDE_CONFIG_DIR moves ~/.claude), with helper sessions under
<session>/subagents/ at any depth. When no session began in the workspace, the nearest folder above it that one
began in holds its sessions (a cloud session over several repos). Lines that cannot be read are skipped and counted.

Two readers sit on it: `ghm usage` (a table per session or per week, then the scoreboard) and `ghm pulse` (where the
last session spent more than every one of the sessions before it, and at least twice their median).
"""

from __future__ import annotations

import json
import os
import re
import statistics
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

from engine import ledger

COLD_FLOOR = 20_000
TTL_1H, TTL_5M = 3600, 300
WRITE_5M, WRITE_1H = 1.25, 2.0
GOAL = re.compile(r"\A\s*goal\s*:", re.I)
HIGH = 100_000
TOKEN_KEYS = ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens")


# ------------------------------------------------------------------ finding transcripts

def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def folders_of(repo: Path) -> list[Path]:
    """The transcript folders of a repo and every git worktree of it."""
    base = Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude") / "projects"
    out = _git(repo, "worktree", "list", "--porcelain").stdout
    trees = [line[9:].strip() for line in out.splitlines() if line.startswith("worktree ")] or [str(repo)]
    names = {re.sub(r"[^A-Za-z0-9]", "-", str(Path(tree).resolve())) for tree in trees + [str(repo)]}
    return sorted(base / name for name in names if (base / name).is_dir())


def holders(repo: Path) -> tuple[Path, list[Path]]:
    """(the folder whose sessions are shown, their transcript folders): the repo's own, else the nearest above it."""
    start = Path(repo).resolve()
    hits = ((folder, folders_of(folder)) for folder in (start, *start.parents))
    return next(((folder, found) for folder, found in hits if found), (start, []))


def stubs(repo: Path) -> set[str]:
    """First 8 characters of each session a shutdown stub was written for."""
    done = _git(repo, "rev-parse", "--git-common-dir")
    common = (Path(repo) / done.stdout.strip()).resolve() if done.returncode == 0 and done.stdout.strip() else None
    if not common:
        return set()
    return {path.stem.split("_", 1)[1] for path in
            [*common.glob("ghm-shutdown/*_*.md"), *common.glob("worktrees/*/ghm-shutdown/*_*.md")]}


# ------------------------------------------------------------------ reading one transcript

def jsonlines(path: Path) -> tuple[list[dict], int]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return [], 1
    out, bad = [], 0
    for line in text.splitlines():
        try:
            item = json.loads(line)
        except (ValueError, RecursionError):
            bad += 1
            continue
        if isinstance(item, dict):
            out.append(item)
    return out, bad


def stamp(item: dict) -> datetime | None:
    raw = str(item.get("timestamp"))
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        at = datetime.fromisoformat(raw)
    except ValueError:
        return None
    return at.replace(tzinfo=at.tzinfo or timezone.utc)


def count(value) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError, OverflowError):
        return 0


def _message(item: dict) -> dict:
    return item.get("message") if isinstance(item.get("message"), dict) else {}


def model_calls(items: list[dict]) -> list[tuple]:
    """(when, usage, model), one per message id (the last line of a streamed reply); synthetic messages skipped."""
    last: dict = {}
    for item in items:
        message = _message(item)
        if item.get("type") == "assistant" and isinstance(message.get("usage"), dict) and message.get("model") != "<synthetic>":
            last[str(message.get("id") or len(last))] = (stamp(item), message["usage"], str(message.get("model", "")))
    return sorted(last.values(), key=lambda c: (c[0] is not None, c[0].timestamp() if c[0] else 0))


def _hour_written(usage: dict) -> int:
    split = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else {}
    return count(split.get("ephemeral_1h_input_tokens"))


def cold(calls: list[tuple]) -> list[tuple]:
    """(when, tokens written) of each call after the cache died that wrote COLD_FLOOR or more."""
    out, before = [], None
    for at, usage, _ in calls:
        wrote = count(usage.get("cache_creation_input_tokens"))
        if before and at and before[0]:
            life = TTL_1H if before[1] else TTL_5M
            if (at - before[0]).total_seconds() > life and wrote >= COLD_FLOOR:
                out.append((at, wrote))
        before = (at, _hour_written(usage) > 0)
    return out


def flat(content) -> str:
    """A message's text, however nested its parts are."""
    if not isinstance(content, (str, list)):
        return ""
    if isinstance(content, str):
        return content
    pieces = []
    for part in filter(lambda p: isinstance(p, dict), content):
        pieces.append(flat(part["content"] if "content" in part else part.get("text", "")))
    return "".join(pieces)


def hook_said(record: dict) -> str:
    """What one hook record added to the model's context (JSON answers add only their additionalContext)."""
    def piece(part) -> str:
        if isinstance(part, str):
            return part
        return str(part.get("text") or "") if isinstance(part, dict) else ""

    content = record.get("content")
    text = "".join(map(piece, content)) if isinstance(content, list) else str(content or "")
    if not text:
        block = record.get("blockingError")
        if isinstance(block, dict):
            block = block.get("blockingError")
        return str(block or "")
    if not text.lstrip().startswith("{"):
        return text
    try:
        told = json.loads(text)
    except ValueError:
        return text
    if not isinstance(told, dict):
        return text
    inner = told.get("hookSpecificOutput")
    return str((inner if isinstance(inner, dict) else {}).get("additionalContext") or "")


def session(path: Path, stubbed: set) -> dict:
    items, bad = jsonlines(path)
    sid = path.stem[:8]
    row = {"session": sid, "began": None, "calls": 0, "in": 0, "write": 0, "read": 0, "out": 0,
           "cold": 0, "rewritten": 0, "weight_write": 0.0, "weight_read": 0.0, "helpers": 0, "helper_tokens": 0,
           "goals": 0, "stub": sid in stubbed, "back": 0, "hooks": 0, "results": 0, "skills": 0,
           "unread": bad, "start": 0, "peak": 0}
    calls = model_calls(items)
    for _, wrote in cold(calls):
        row["cold"] += 1
        row["rewritten"] += wrote
    for at, usage, model in calls:
        fresh, wrote = count(usage.get("input_tokens")), count(usage.get("cache_creation_input_tokens"))
        hit, said = count(usage.get("cache_read_input_tokens")), count(usage.get("output_tokens"))
        hour = _hour_written(usage)
        row["calls"] += 1
        row["in"] += fresh
        row["write"] += wrote
        row["read"] += hit
        row["out"] += said
        carried = fresh + wrote + hit
        row["start"] = row["start"] or carried
        row["peak"] = max(row["peak"], carried)
        row["weight_write"] += WRITE_1H * hour + WRITE_5M * (wrote - hour)
        row["weight_read"] += (0.05 if "5-5" in model else 0.1) * hit
        row["began"] = row["began"] or at
    for item in items:
        kind, message = item.get("type"), _message(item)
        row["began"] = row["began"] or stamp(item)
        if kind == "user" and not item.get("isSidechain"):
            content = message.get("content")
            if isinstance(content, str) and GOAL.match(content):
                row["goals"] += 1
            if "Stop hook feedback" in flat(content):
                row["back"] += 1
            if isinstance(content, list):
                row["results"] += sum(len(flat(p.get("content", ""))) for p in content
                                      if isinstance(p, dict) and p.get("type") == "tool_result")
        elif kind == "assistant" and isinstance(message.get("content"), list):
            row["skills"] += sum(1 for p in message["content"]
                                 if isinstance(p, dict) and p.get("type") == "tool_use" and p.get("name") == "Skill")
        elif kind == "attachment" and isinstance(item.get("attachment"), dict):
            if str(item["attachment"].get("type", "")).startswith("hook"):
                row["hooks"] += len(hook_said(item["attachment"]))
    for helper in sorted((path.parent / path.stem / "subagents").rglob("agent-*.jsonl")):
        row["helpers"] += 1
        for _, usage, _ in model_calls(jsonlines(helper)[0]):
            row["helper_tokens"] += sum(count(usage.get(key)) for key in TOKEN_KEYS)
    return row


# ------------------------------------------------------------------ the shapes `ghm api usage` reads

def transcripts(repo: Path) -> list[Path]:
    return [path for folder in holders(repo)[1] for path in folder.glob("*.jsonl")]


def sittings(repo: Path) -> list[dict]:
    stubbed = stubs(repo)
    rows = [session(path, stubbed) for path in transcripts(repo)]
    return sorted(rows, key=lambda row: row["began"] or datetime.fromtimestamp(0).astimezone())


def weekly(rows: list[dict]) -> list[dict]:
    weeks: dict = {}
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


def short(number: float) -> str:
    for size, mark, form in ((1e6, "M", "{:.1f}"), (1e3, "k", "{:.0f}")):
        if number >= size:
            return form.format(number / size) + mark
    return str(int(number))


def scoreboard(rows: list[dict]) -> list[str]:
    keys = ("cold", "rewritten", "back", "helpers", "helper_tokens", "skills", "hooks", "results", "weight_write", "weight_read")
    total = dict.fromkeys(keys, 0)
    one = many = stubbed = 0
    for row in rows:
        for key in keys:
            total[key] += row[key]
        one += row["goals"] == 1
        many += row["goals"] > 1
        stubbed += bool(row["stub"])
    share = lambda count: 100 * count // (len(rows) or 1)  # noqa: E731
    spent = total["weight_write"] + total["weight_read"]
    cache = (f"  cache writes' share of cache:    {100 * total['weight_write'] / spent:.0f}% of what the cache cost"
             if spent else "  cache writes' share of cache:    -")
    return [f"Scoreboard over {len(rows)} sessions (lead measures; {ledger.owner()} sets any line to hold them to):",
            f"  one goal (a fenced block):       {share(one)}% of sessions; more than one goal: {share(many)}%",
            f"  ended with a shutdown stub:      {share(stubbed)}%",
            f"  cold resumes (rest paid twice):  {total['cold']}, {short(total['rewritten'])} tokens written again",
            cache,
            f"  sent back by a Stop hook:        {total['back']}",
            f"  helpers:                         {total['helpers']}, {short(total['helper_tokens'])} tokens",
            f"  put in context: hook output {short(total['hooks'])}B, tool results {short(total['results'])}B; skills invoked: {total['skills']}"]


COLUMNS = ("when", "session", "calls", "start", "peak", "in", "write", "read", "out", "cold", "rewritten", "w%", "helpers",
           "goals", "stub", "back", "hooks", "results", "skills")


def _share(row: dict) -> str:
    spent = row["weight_write"] + row["weight_read"]
    return f"{100 * row['weight_write'] / spent:.0f}%" if spent else "-"


def table(rows: list[dict], per_session: bool) -> list[str]:
    out = ["| " + " | ".join(COLUMNS) + " |", "|" + "---|" * len(COLUMNS)]
    for row in rows:
        when = row["began"].strftime("%Y-%m-%d %H:%M") if per_session and row["began"] else row.get("label", "?")
        cells = [when, row["session"], str(row["calls"]), short(row["start"] / row.get("count", 1)), short(row["peak"]),
                 short(row["in"]), short(row["write"]), short(row["read"]), short(row["out"]), str(row["cold"]),
                 short(row["rewritten"]), _share(row), f"{row['helpers']} ({short(row['helper_tokens'])})",
                 str(row["goals"]), ("yes" if row["stub"] else "no") if per_session else str(row["stub"]),
                 str(row["back"]), short(row["hooks"]) + "B", short(row["results"]) + "B", str(row["skills"])]
        out.append("| " + " | ".join(cells) + " |")
    return out


# ------------------------------------------------------------------ one session's anatomy, and the owner's replies

def anatomy(path: Path) -> list[str]:
    items, _ = jsonlines(path)
    names, asked, results, biggest, hooks, sent = {}, {}, {}, [], {}, {}
    for item in items:
        kind, content = item.get("type"), _message(item).get("content")
        if kind == "assistant" and isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "tool_use":
                    given = part.get("input") if isinstance(part.get("input"), dict) else {}
                    names[part.get("id")] = str(part.get("name"))
                    asked[part.get("id")] = " ".join(str(given.get("command") or given.get("file_path") or given.get("pattern")
                                                         or given.get("description") or "").split())[:60]
        elif kind == "user" and isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and part.get("type") == "tool_result":
                    size, name = len(flat(part.get("content", ""))), names.get(part.get("tool_use_id"), "?")
                    results[name] = results.get(name, 0) + size
                    biggest.append((size, name, asked.get(part.get("tool_use_id"), "")))
        elif kind == "user" and isinstance(content, str) and not item.get("isMeta") and not item.get("isSidechain"):
            sent.setdefault(content, 1)
        elif kind == "attachment" and isinstance(item.get("attachment"), dict) and str(item["attachment"].get("type", "")).startswith("hook"):
            text = hook_said(item["attachment"])
            if text:
                label = text.strip().split(":")[0].strip()[:24]
                hooks[label] = hooks.get(label, 0) + len(text)
        elif kind == "queue-operation" and item.get("operation") == "enqueue" and isinstance(item.get("content"), str):
            sent[item["content"]] = sent.get(item["content"], 0) + 1
    calls = model_calls(items)
    carried = [sum(count(u.get(key)) for key in TOKEN_KEYS[:3]) for _, u, _ in calls]
    read = sum(count(u.get("cache_read_input_tokens")) for _, u, _ in calls)
    above = sum(max(0, size - HIGH) for size in carried)
    ranked = lambda c: ", ".join(f"{n} {short(s)}B" for n, s in sorted(c.items(), key=lambda p: -p[1])[:6]) or "-"  # noqa: E731
    top = sorted(biggest, reverse=True)[:3]
    colds = [(at.strftime("%H:%M"), wrote) for at, wrote in cold(calls)]
    return [f"Where session {path.stem[:8]}'s context came from (characters put in; every later call reads them again):",
            f"  calls           {len(calls)}; the first carried {short(carried[0] if carried else 0)} tokens, the largest {short(max(carried, default=0))}",
            f"  tool results    {short(sum(results.values()))}B: {ranked(results)}",
            "  the biggest     " + ("; ".join(f"{short(s)}B {n} `{w}`" for s, n, w in top) or "-"),
            f"  hooks added     {short(sum(hooks.values()))}B: {ranked(hooks)}",
            f"  typed or sent   {short(sum(len(t) for t in sent))}B; delivered again (a restart queues a message again) "
            f"{short(sum(len(t) * (c - 1) for t, c in sent.items()))}B",
            "  cold calls      " + ("; ".join(f"{at} wrote {short(w)} tokens again" for at, w in colds) or "none"),
            f"  past {short(HIGH)} tokens {short(above)} tokens were carried above a {short(HIGH)} context, of {short(read)} read from cache"]


REPLY_KINDS = [
    ("frustration", r"\bwtf\b|\bffs\b|what the (hell|fuck)|\bugh\b|!!|\bseriously\b|come on\b|\bstupid\b|\bgoofy\b|\bdumb"),
    ("correction", r"^(no|nope|wrong|not that|stop|don'?t|undo|revert)\b|\bi said\b|\bi told you\b|\bnot what i\b|"
                   r"\bthat'?s not\b|\byou (didn'?t|forgot|missed|ignored)\b|\bwhy did you\b|\bwho told you\b"),
    ("repeat", r"\bagain\b|\balready (said|told|asked|have)\b|\bas i said\b"),
    ("clarification", r"\bi mean[t]?\b|\bwhat i mean\b|\bto clarify\b|\bi was asking\b|\bthe point is\b|\bis that clear\b"),
]
LOGISH = re.compile(r"^\s*(at |file |traceback|error|warning|exit \d|[a-z]:\\|/home/|create mode|\$ |ps |>>>)|exit code \d|\.py:\d+")


def replytype(text: str, before: str) -> str:
    low = text.strip().lower()
    if before and before.strip().lower() == low:
        return "resend"
    filled = list(filter(str.strip, low.splitlines()))
    loggy = len([row for row in filled if LOGISH.search(row)])
    if len(filled) >= 3 and loggy >= max(3, len(filled) // 3):
        return "paste"
    if before and len(low) <= 1200:
        for name, pattern in REPLY_KINDS:
            if re.search(pattern, low[:400]):
                return name
    return ""


def replies(paths: list[Path]) -> list[str]:
    said, total = [], {}
    for path in paths:
        before, cur = "", None
        for item in jsonlines(path)[0]:
            message = _message(item)
            if item.get("isSidechain") or item.get("isMeta"):
                continue
            if item.get("type") == "user":
                content = message.get("content")
                if isinstance(content, list) and any(isinstance(p, dict) and p.get("type") == "tool_result" for p in content):
                    continue
                text = flat(content)
                if not text.strip() or text.lstrip().startswith(("<", "[Request interrupted", "Caveat:")):
                    continue
                kind = replytype(text, before)
                cur = {"at": item.get("timestamp", "")[:16], "kind": kind, "text": " ".join(text.split())[:160], "cost": 0} if kind else None
                if cur:
                    said.append((path, cur))
                before = text
            elif item.get("type") == "assistant" and cur and isinstance(message.get("usage"), dict):
                u = message["usage"]
                cur["cost"] += count(u.get("input_tokens")) + count(u.get("cache_creation_input_tokens")) \
                    + count(u.get("output_tokens")) + count(u.get("cache_read_input_tokens")) // 10
    out = []
    for path, reply in said:
        out.append(f"{path.stem[:8]} {reply['at']} {reply['kind']:13} {short(reply['cost']):>6}  {reply['text']}")
        n, cost = total.get(reply["kind"], (0, 0))
        total[reply["kind"]] = (n + 1, cost + reply["cost"])
    return out + ["", "by kind (tokens of the work each started):"] + [
        f"  {kind:13} {n:4}  {short(cost)}" for kind, (n, cost) in sorted(total.items(), key=lambda kv: -kv[1][1])]


# ------------------------------------------------------------------ the pulse

BASELINE, MIN_BASELINE, RATIO, MOST, COMPACT_MAX = 10, 3, 2.0, 3, 2
PULSE_FLOOR = {"cold": 20_000, "results": 150_000, "hooks": 20_000, "helpers": 200_000}
NEEDLE = {
    "cold": "cache.keep (kits/limit/cache), or /clear before a long break",
    "results": "trim.pointer / trim.shell (kits/shrink/trim): long output on disk, a pointer in context",
    "hooks": "that event's hooks (.claude/settings.json, or its switchboard: `ghm context show`): quiet the one that repeats itself",
    "helpers": "subagents.lean (kits/limit/subagents): helpers that start small and report short",
    "reread": "reads.once / reads.outline (kits/find/reads): read once, then by line ranges",
    "back": "read what the Stop hook said the first time; the quality stack refuses a third repeat",
    "breath": "`python loadout/pulmonologistGHM.py .` for what filled it; one goal per session (goal.line)",
}


def _more(path: Path) -> dict:
    uses, reads, by_event, compactions, largest = {}, {}, {}, 0, (0, "")
    for item in jsonlines(path)[0]:
        content = _message(item).get("content")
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
                    size = len(flat(part.get("content", "")))
                    if size > largest[0]:
                        largest = (size, uses.get(part.get("tool_use_id"), "a tool"))
        elif item.get("type") == "attachment" and isinstance(item.get("attachment"), dict):
            record = item["attachment"]
            if str(record.get("type", "")).startswith("hook"):
                event = str(record.get("hookEvent") or record.get("hookName") or "?").split(":")[0]
                by_event[event] = by_event.get(event, 0) + len(hook_said(record))
    return {"largest": largest, "reads": reads, "by_event": by_event, "compactions": compactions}


def _kb(number: float) -> str:
    return f"{number / 1000:.0f} KB" if number >= 1000 else f"{number:.0f} B"


def _pressed(value: float, before: list, floor: float) -> bool:
    return value >= floor and value > max(before) and value >= RATIO * max(statistics.median(before), 1)


def pulse(repo: Path, pick: str = "", skip: str = "") -> tuple[str, list[str]]:
    """(the session read, its pressed points as lines, strongest first)."""
    paths = sorted((p for folder in folders_of(repo) for p in folder.glob("*.jsonl") if p.stem != skip),
                   key=lambda p: p.stat().st_mtime, reverse=True)
    if pick:
        at = next((i for i, p in enumerate(paths) if p.stem.startswith(pick)), None)
        paths = paths[at:] if at is not None else []
    if not paths:
        return "", []
    stubbed = stubs(repo)
    last, more = session(paths[0], stubbed), _more(paths[0])
    before = [row for row in (session(p, stubbed) for p in paths[1:BASELINE + 1]) if row["calls"]]
    points = []
    if len(before) >= MIN_BASELINE:
        for key, field in (("cold", "rewritten"), ("results", "results"), ("hooks", "hooks")):
            value, history = last[field], [row[field] for row in before]
            if not _pressed(value, history, PULSE_FLOOR[key]):
                continue
            usual = statistics.median(history)
            if key == "cold":
                what = f"{last['cold']} cache rewrite(s), {value:,} tokens written again (usual {usual:,.0f})"
            elif key == "results":
                size, tool = more["largest"]
                what = f"{_kb(value)} of tool results (usual {_kb(usual)}); largest {_kb(size)}: {tool}"
            else:
                event, size = max(more["by_event"].items(), key=lambda p: p[1], default=("?", 0))
                what = f"{_kb(value)} of hook output (usual {_kb(usual)}); most from {event}: {_kb(size)}"
            points.append((value / max(usual, 1), key, what))
    own = last["in"] + last["write"] + last["read"] + last["out"]
    if last["helper_tokens"] >= PULSE_FLOOR["helpers"] and last["helper_tokens"] > own:
        points.append((last["helper_tokens"] / max(own, 1), "helpers",
                       f"{last['helper_tokens']:,} helper tokens, more than the main thread's {own:,}"))
    file, times = max(more["reads"].items(), key=lambda p: p[1], default=("", 0))
    if times >= 3:
        points.append((times / 1.5, "reread", f"{Path(file).name} read whole {times} times"))
    if last["back"] >= 3:
        points.append((last["back"] / 1.5, "back", f"Stop hooks sent the session back {last['back']} times"))
    if more["compactions"] >= COMPACT_MAX:
        points.append((more["compactions"] / 1.5, "breath", f"the session compacted {more['compactions']} times"))
    points.sort(key=lambda p: -p[0])
    return last["session"], [f"{key:11} {what}  needle: {NEEDLE[key]}" for _, key, what in points[:MOST]]
