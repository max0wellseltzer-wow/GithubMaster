"""usageGHM - what a workspace's sessions spent, and on what, read from Claude Code's own transcripts. On command
only: no hook, no model, nothing written anywhere.

    python <GithubMaster>/loadout/usageGHM.py <repo>              # the last 15 sessions, then the scoreboard
    python <GithubMaster>/loadout/usageGHM.py <repo> --last 40
    python <GithubMaster>/loadout/usageGHM.py <repo> --week       # one row per week instead of per session
    python <GithubMaster>/loadout/usageGHM.py <repo> --anatomy [<session id>]    # one session: where its context came from
    python <GithubMaster>/loadout/usageGHM.py <repo> --replies    # the owner's replies a session could have prevented
    python <GithubMaster>/loadout/usageGHM.py --selftest

Why it exists. People misjudge their own time: METR's developers felt 20% faster with AI and measured 19% slower
(2025), and time diaries find claimed work hours well above logged ones. A toolkit's builder has the same blind
spot about its pieces. GithubMaster's rule is numbers before any piece warns or refuses, and "no piece measures
whether a piece is used" (perm handoff 2026-11-17, SHORTLIST.md). This is the "rent report" that handoff approved
as on-command only. Thresholds are the owner's: it reports and judges nothing.

Where it reads. ~/.claude/projects/<the folder's path with every other character than a letter or digit made
'-'>/<session>.jsonl, for the repo and each of its git worktrees (CLAUDE_CONFIG_DIR moves ~/.claude), plus each
session's helpers in <session>/subagents/ at any depth (agent-*.jsonl; a workflow keeps its helpers in
subagents/workflows/<run>/, beside a journal that is not a helper). The transcript format is Claude Code's own and can change: a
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
from datetime import datetime, timedelta, timezone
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
        except (ValueError, RecursionError):
            bad += 1
            continue
        if isinstance(item, dict):
            out.append(item)
    return out, bad


def when(item: dict) -> datetime | None:
    """A time with no zone is read as UTC: beside one with a zone it could not be subtracted, and the report died."""
    try:
        at = datetime.fromisoformat(str(item.get("timestamp")).replace("Z", "+00:00"))
    except ValueError:
        return None
    return at if at.tzinfo else at.replace(tzinfo=timezone.utc)


def num(value) -> int:
    """A count from a transcript, or 0 when it is no number ("abc", NaN, a list): one bad line is not the report's end."""
    try:
        return int(value or 0)
    except (TypeError, ValueError, OverflowError):
        return 0


def calls(lines: list[dict]) -> list[tuple[datetime | None, dict, str]]:
    """One (time, usage, model) per model call: the last line of each message id."""
    last: dict[str, tuple] = {}
    for item in lines:
        message = item.get("message") if isinstance(item.get("message"), dict) else {}
        if item.get("type") == "assistant" and isinstance(message.get("usage"), dict) and message.get("model") != "<synthetic>":
            last[str(message.get("id") or len(last))] = (when(item), message["usage"], str(message.get("model", "")))
    return sorted(last.values(), key=lambda call: (call[0] is not None, call[0].timestamp() if call[0] else 0))


def cold_calls(called: list[tuple]) -> list[tuple[datetime, int]]:
    """(when, tokens written) of each call that came after the cache had died and wrote FLOOR or more."""
    out, before = [], None
    for at, usage, _model in called:
        wrote = num(usage.get("cache_creation_input_tokens"))
        split = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else {}
        if before and at and before[0] and (at - before[0]).total_seconds() > (TTL_1H if before[1] else TTL_5M) and wrote >= FLOOR:
            out.append((at, wrote))
        before = (at, num(split.get("ephemeral_1h_input_tokens")) > 0)
    return out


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
    called = calls(lines)
    for _at, wrote in cold_calls(called):
        row["cold"], row["rewritten"] = row["cold"] + 1, row["rewritten"] + wrote
    for at, usage, model in called:
        get = lambda key: num(usage.get(key))      # noqa: E731
        wrote = get("cache_creation_input_tokens")
        split = usage.get("cache_creation") if isinstance(usage.get("cache_creation"), dict) else {}
        hour = num(split.get("ephemeral_1h_input_tokens"))
        row["calls"] += 1
        row["in"], row["write"], row["read"], row["out"] = (row["in"] + get("input_tokens"), row["write"] + wrote,
                                                           row["read"] + get("cache_read_input_tokens"), row["out"] + get("output_tokens"))
        carried = get("input_tokens") + wrote + get("cache_read_input_tokens")
        row["start"], row["peak"] = row["start"] or carried, max(row["peak"], carried)
        row["weight_write"] += WRITE_1H * hour + WRITE_5M * (wrote - hour)
        row["weight_read"] += (0.05 if "5-5" in model else 0.1) * get("cache_read_input_tokens")
        row["began"] = row["began"] or at
    for item in lines:
        kind, message = item.get("type"), item.get("message") if isinstance(item.get("message"), dict) else {}
        row["began"] = row["began"] or when(item)
        if kind == "user" and not item.get("isSidechain") and not item.get("isCompactSummary"):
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
    for helper in sorted((path.parent / path.stem / "subagents").rglob("agent-*.jsonl")):      # a workflow's helpers sit deeper
        row["helpers"] += 1
        for _, usage, _ in calls(read_jsonl(helper)[0]):
            row["helper_tokens"] += sum(num(usage.get(key)) for key in
                                        ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens", "output_tokens"))
    return row


REPLY_KINDS = [   # (kind, pattern) on the reply's first 400 characters, lower-cased; the first match wins
    ("frustration", r"\bwtf\b|\bffs\b|what the (hell|fuck)|\bugh\b|!!|\bseriously\b|come on\b|\bstupid\b|\bgoofy\b|\bdumb"),
    ("correction", r"^(no|nope|wrong|not that|stop|don'?t|undo|revert)\b|\bi said\b|\bi told you\b|\bnot what i\b|"
                   r"\bthat'?s not\b|\byou (didn'?t|forgot|missed|ignored)\b|\bwhy did you\b|\bwho told you\b"),
    ("goal", r"\b(it'?s|that'?s|is) not enough\b|\bisn'?t enough\b|\bsorry\b[^.?!\n]{0,40}\b(unclear|not clear|n'?t (clear|explain))|"
             r"\bwhat i (actually|really) (want|need|meant)"),      # the goal, said once more: the answer was narrower than the ask
    ("repeat", r"\bagain\b|\balready (said|told|asked|have)\b|\bas i said\b"),
    ("clarification", r"\bi mean[t]?\b|\bwhat i mean\b|\bto clarify\b|\bi was asking\b|\bthe point is\b|\bis that clear\b"),
]
LOGISH = re.compile(r"^\s*(at |file |traceback|error|warning|exit \d|[a-z]:\\|/home/|create mode|\$ |ps |>>>)|exit code \d|\.py:\d+")


def reply_kind(text: str, before: str) -> str:
    """Why the owner had to write this: resend, paste, frustration, correction, goal, repeat, clarification, or ''."""
    low = text.strip().lower()
    if before and low == before.strip().lower():
        return "resend"                      # the same words at once: the first try was lost or blocked
    lines = [line for line in low.splitlines() if line.strip()]
    if len(lines) >= 3 and sum(1 for line in lines if LOGISH.search(line)) >= max(3, len(lines) // 3):
        return "paste"                       # output a session could have read itself
    if not before or len(low) > 1200:        # the opening task, or a written-out prompt
        return ""
    return next((name for name, pattern in REPLY_KINDS if re.search(pattern, low[:400])), "")


def replies(path: Path) -> list[dict]:
    """The owner's typed replies that a session could have prevented, each with the tokens of the work it started
    (fresh input, cache writes and output, plus a tenth of cache reads: what preventing it would have saved)."""
    out, before, cur = [], "", None
    for item in read_jsonl(path)[0]:
        message = item.get("message") if isinstance(item.get("message"), dict) else {}
        if item.get("isSidechain") or item.get("isMeta") or item.get("isCompactSummary"):
            continue
        if item.get("type") == "user":
            content = message.get("content")
            if isinstance(content, list) and any(isinstance(p, dict) and p.get("type") == "tool_result" for p in content):
                continue
            text = message_text(content)
            if not text.strip() or text.lstrip().startswith(("<", "[Request interrupted", "Caveat:")):
                continue
            kind = reply_kind(text, before)
            cur = {"at": item.get("timestamp", "")[:16], "kind": kind, "text": " ".join(text.split())[:160], "cost": 0} if kind else None
            out += [cur] if cur else []
            before = text
        elif item.get("type") == "assistant" and cur and isinstance(message.get("usage"), dict):
            u = message["usage"]
            cur["cost"] += num(u.get("input_tokens")) + num(u.get("cache_creation_input_tokens")) + num(u.get("output_tokens")) \
                + num(u.get("cache_read_input_tokens")) // 10
    return out


def replies_lines(paths: list[Path]) -> list[str]:
    said, total = [], {}
    for path in paths:
        for reply in replies(path):
            said.append(f"{path.stem[:8]} {reply['at']} {reply['kind']:13} {k(reply['cost']):>6}  {reply['text']}")
            n, cost = total.get(reply["kind"], (0, 0))
            total[reply["kind"]] = (n + 1, cost + reply["cost"])
    return said + ["", "by kind (tokens of the work each started):"] + [
        f"  {kind:13} {n:4}  {k(cost)}" for kind, (n, cost) in sorted(total.items(), key=lambda kv: -kv[1][1])]


def rows_for(repo: Path) -> list[dict]:
    done_stubs = stubs(repo)
    paths = [path for folder in held_by(repo)[1] for path in folder.glob("*.jsonl")]
    rows = [session_row(path, done_stubs) for path in paths]
    return sorted(rows, key=lambda row: row["began"] or datetime.fromisoformat("1970-01-01T00:00:00+00:00"))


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
    return len(hook_text(said))


def hook_text(said: dict) -> str:
    """What one hook record added to the context, as Claude Code keeps it (read from a 2026-12 transcript):
    - `content` is what the record itself added: plain text, or parts of text
    - a hook that answered in JSON has an empty content and its JSON in stdout; what it adds comes as its OWN
      hook_additional_context record, so stdout is not counted (it was: a session's start brief counted twice)
    - a block (hook_blocking_error) is read by the model as a meta message: its text is added (it was not counted)
    - JSON found in content adds only its additionalContext: not its braces, not a systemMessage (shown to the
      person, not the model), not a reason that comes again as the block above."""
    content = said.get("content")
    if isinstance(content, list):
        text = "".join(part if isinstance(part, str) else str(part.get("text") or "") if isinstance(part, dict) else "" for part in content)
    else:
        text = str(content or "")
    if not text:
        block = said.get("blockingError")
        return str((block.get("blockingError") if isinstance(block, dict) else block) or "")
    try:
        told = json.loads(text) if text.lstrip().startswith("{") else None
    except ValueError:
        told = None
    if isinstance(told, dict):
        inner = told.get("hookSpecificOutput") if isinstance(told.get("hookSpecificOutput"), dict) else {}
        return str(inner.get("additionalContext") or "")
    return text


HIGH = 100_000          # tokens: the anatomy says how much was carried past a context of this size


def anatomy(path: Path, high: int = HIGH) -> dict:
    """Where one session's context came from, in characters put in (each is read again by every later call), and
    what its calls carried. Facts only; which of them is waste is the owner's to say."""
    lines, _ = read_jsonl(path)
    names, asked, results, biggest, hooks, sent = {}, {}, {}, [], {}, {}
    for item in lines:
        kind, message = item.get("type"), item.get("message") if isinstance(item.get("message"), dict) else {}
        content = message.get("content")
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
                    size, name = len(message_text(part.get("content", ""))), names.get(part.get("tool_use_id"), "?")
                    results[name] = results.get(name, 0) + size
                    biggest.append((size, name, asked.get(part.get("tool_use_id"), "")))
        elif kind == "user" and isinstance(content, str) and not any(item.get(k) for k in ("isMeta", "isCompactSummary", "isSidechain")):
            sent.setdefault(content, 1)
        elif kind == "attachment" and isinstance(item.get("attachment"), dict) and str(item["attachment"].get("type", "")).startswith("hook"):
            text = hook_text(item["attachment"])
            label = text.strip().split(":")[0].strip()[:24]
            if text:
                hooks[label] = hooks.get(label, 0) + len(text)
        elif kind == "queue-operation" and item.get("operation") == "enqueue" and isinstance(item.get("content"), str):
            sent[item["content"]] = sent.get(item["content"], 0) + 1      # a message queued while a turn ran; a restart queues it again
    called = calls(lines)
    carried = [sum(num(usage.get(key)) for key in ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens"))
               for _, usage, _ in called]
    return {"session": path.stem[:8], "calls": len(called), "start": carried[0] if carried else 0, "peak": max(carried, default=0),
            "read": sum(num(usage.get("cache_read_input_tokens")) for _, usage, _ in called),
            "above": sum(max(0, size - high) for size in carried), "results": results, "biggest": sorted(biggest, reverse=True)[:3],
            "hooks": hooks, "typed": sum(len(text) for text in sent),
            "again": sum(len(text) * (count - 1) for text, count in sent.items()),
            "cold": [(at.strftime("%H:%M"), wrote) for at, wrote in cold_calls(called)]}


def anatomy_lines(parts: dict, high: int = HIGH) -> list[str]:
    ranked = lambda counts: ", ".join(f"{name} {k(size)}B" for name, size in sorted(counts.items(), key=lambda pair: -pair[1])[:6]) or "-"   # noqa: E731
    return [f"Where session {parts['session']}'s context came from (characters put in; every later call reads them again):",
            f"  calls           {parts['calls']}; the first carried {k(parts['start'])} tokens, the largest {k(parts['peak'])}",
            f"  tool results    {k(sum(parts['results'].values()))}B: {ranked(parts['results'])}",
            "  the biggest     " + ("; ".join(f"{k(size)}B {name} `{what}`" for size, name, what in parts["biggest"]) or "-"),
            f"  hooks added     {k(sum(parts['hooks'].values()))}B: {ranked(parts['hooks'])}",
            f"  typed or sent   {k(parts['typed'])}B; delivered again (a restart queues a message again) {k(parts['again'])}B",
            "  cold calls      " + ("; ".join(f"{at} wrote {k(wrote)} tokens again" for at, wrote in parts["cold"]) or "none"),
            f"  past {k(high)} tokens {k(parts['above'])} tokens were carried above a {k(high)} context, of {k(parts['read'])} read from cache"]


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
    for text, before, want in (("wtf, you broke it", "x", "frustration"), ("no, I said the other file", "x", "correction"),
                               ("same words", "Same words", "resend"), ("A list is not enough, each table needs a number", "x", "goal"), ("fix the parser please", "x", ""),
                               ("fix the parser please", "", "")):
        if reply_kind(text, before) != want:
            problems.append(f"--replies: {text!r} was not read as {want or 'nothing'}")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        record = Path(tmp) / "abcdef1234.jsonl"
        (Path(tmp) / "deep.jsonl").write_text("[" * 100000 + "\n" + '{"a": 1}\n', encoding="utf-8")
        if read_jsonl(Path(tmp) / "deep.jsonl") != ([{"a": 1}], 1):
            problems.append("a transcript line nested 100000 deep crashed the reader, or cost the good line (2026-12-11)")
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
                 {"type": "assistant", "message": {"content": [{"type": "tool_use", "id": "t1", "name": "Bash", "input": {"command": "pytest -q tests"}}]}},
                 {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "t1", "content": "x" * 400}]}},
                 {"type": "queue-operation", "operation": "enqueue", "content": "q" * 50},       # typed once ...
                 {"type": "queue-operation", "operation": "enqueue", "content": "q" * 50},       # ... delivered again by a restart
                 {"type": "queue-operation", "operation": "remove", "content": "q" * 50},
                 {"type": "user", "message": {"content": "Stop hook feedback: a check failed"}},
                 # the summary a compaction leaves: nobody typed it, whatever it quotes
                 {"type": "user", "isCompactSummary": True, "message": {"content": "goal: again. Stop hook feedback: old. Did you test it?"}},
                 {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "Skill"}]}},
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": "y" * 120}},
                 {"type": "attachment", "attachment": {"type": "hook_additional_context", "content": ["lift.decider: " + "z" * 16]}},
                 # a hook that REPLACES (a trimmed result, a rewritten command, an ask) adds nothing of its own
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": json.dumps({"hookSpecificOutput": {
                     "hookEventName": "PostToolUse", "updatedToolOutput": "t" * 500}})}},
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": json.dumps({"hookSpecificOutput": {
                     "hookEventName": "PreToolUse", "updatedInput": {"command": "rtk ls"}, "permissionDecisionReason": "r" * 90}})}},
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": json.dumps({"hookSpecificOutput": {
                     "hookEventName": "SessionStart", "additionalContext": "c" * 40}})}},
                 # as Claude Code records it (2026-12): the hook's JSON is kept in stdout, content is empty, and what it
                 # adds comes as its own hook_additional_context record. Counted once, not twice
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": "", "stdout": json.dumps({"hookSpecificOutput": {
                     "hookEventName": "SessionStart", "additionalContext": "brief: " + "d" * 18}})}},
                 {"type": "attachment", "attachment": {"type": "hook_additional_context", "content": ["brief: " + "d" * 18]}},
                 # a Stop hook's block is read by the model (as a meta message): it is added text
                 {"type": "attachment", "attachment": {"type": "hook_blocking_error", "blockingError": {"blockingError": "gate: " + "b" * 9, "command": "x"}}},
                 # JSON that adds no context adds nothing: not its own braces, not a message shown only to the person
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": json.dumps({"decision": "block", "reason": "q" * 50})}},
                 {"type": "attachment", "attachment": {"type": "hook_success", "content": json.dumps({"hookSpecificOutput": {
                     "hookEventName": "Stop"}, "systemMessage": "s" * 50})}},
                 {"type": "attachment", "attachment": {"type": "hook_additional_context", "content": [{"type": "text", "text": "part: hey"}]}},
                 "not json"]
        record.write_text("\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines), encoding="utf-8")
        (Path(tmp) / "abcdef1234" / "subagents").mkdir(parents=True)
        (Path(tmp) / "abcdef1234" / "subagents" / "agent-1.jsonl").write_text(
            json.dumps(call("h1", "2026-11-20T08:01:00Z", 100, 900)), encoding="utf-8")
        deep = Path(tmp) / "abcdef1234" / "subagents" / "workflows" / "wf_1"
        deep.mkdir(parents=True)
        (deep / "agent-2.jsonl").write_text(json.dumps(call("h2", "2026-11-20T08:02:00Z", 200, 800)), encoding="utf-8")
        (deep / "journal.jsonl").write_text(json.dumps(call("j1", "2026-11-20T08:03:00Z", 9, 9)), encoding="utf-8")
        row = session_row(record, {"abcdef12"})
        for key, want in (("calls", 3), ("write", 61_500), ("read", 30_000), ("cold", 1), ("rewritten", 31_000),
                          ("goals", 1), ("back", 1), ("skills", 1), ("results", 400), ("hooks", 239), ("helpers", 2),
                          ("start", 30_003), ("peak", 31_003),
                          ("helper_tokens", 2026), ("stub", True), ("unread", 1)):       # the journal is not a helper
            if row[key] != want:
                problems.append(f"{key}: wanted {want}, got {row[key]}")
        if share(row) != "99%":          # writes 123,000 x2 against reads 30,000 x0.05 = 1,500
            problems.append(f"the cache writes' share came out {share(row)}, not 99%")
        rendered = "\n".join(table([row], "session") + table(by_week([row]), "week") + scoreboard([row]))
        parts = anatomy(record, high=30_500)
        for key, want in (("results", {"Bash": 400}), ("biggest", [(400, "Bash", "pytest -q tests")]), ("again", 50), ("typed", 107),      # typed: the 50 queued, and the two prompts of 23 and 34
                          ("hooks", {"lift.decider": 30, "y" * 24: 120, "c" * 24: 40, "brief": 25, "gate": 15, "part": 9}), ("above", 506), ("cold", [("10:00", 31_000)])):
            if parts[key] != want:
                problems.append(f"anatomy {key}: wanted {want}, got {parts[key]}")
        told = "\n".join(anatomy_lines(parts, 30_500))
        # one line Claude Code wrote badly must not end the whole report
        odd = [call("o1", "2026-11-20T08:00:00", "abc", 5), call("o2", "2026-11-20T09:30:00Z", 31_000, float("nan"))]
        odd[1]["message"]["usage"]["cache_creation"] = "?"
        try:
            (Path(tmp) / "odd.jsonl").write_text("\n".join(json.dumps(line) for line in odd), encoding="utf-8")
            got = session_row(Path(tmp) / "odd.jsonl", set())
            anatomy(Path(tmp) / "odd.jsonl")
            if (got["calls"], got["cold"]) != (2, 1):
                problems.append(f"a time without a zone was not read as UTC: calls and cold came out {got['calls']}, {got['cold']}")
        except (ValueError, TypeError, AttributeError) as error:
            problems.append(f"a call with a number that is no number, or a time without a zone, ended the report: {error!r}")
        for want in ("Bash", "lift.decider", "delivered again", "10:00", "506"):
            if want not in told:
                problems.append(f"the anatomy does not say {want!r}")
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
    ap.add_argument("--anatomy", nargs="?", const="", metavar="SESSION",
                    help="where one session's context came from (the newest, or the one whose id starts with SESSION)")
    ap.add_argument("--replies", action="store_true", help="the owner's replies a session could have prevented")
    a = ap.parse_args()
    repo = Path(a.repo).resolve()
    if a.replies:
        print("\n".join(replies_lines(sorted((p for folder in held_by(repo)[1] for p in folder.glob("*.jsonl")),
                                             key=lambda p: p.stat().st_mtime)[-a.last:])))
        return 0
    rows = rows_for(repo)
    if not rows:
        print(f"No Claude Code transcripts found for {repo.as_posix()}, its worktrees or any folder above it.")
        return 0
    if held_by(repo)[0] != repo:
        print(f"No session began in {repo.as_posix()}. These began in {held_by(repo)[0].as_posix()}, which holds it "
              "(a session over several repos); what they spent is not split by repo.\n")
    if a.anatomy is not None:
        paths = sorted((path for folder in held_by(repo)[1] for path in folder.glob("*.jsonl") if path.stem.startswith(a.anatomy)),
                       key=lambda path: path.stat().st_mtime)
        print("\n".join(anatomy_lines(anatomy(paths[-1]))) if paths else f"No session whose id starts with {a.anatomy!r}.")
        return 0
    shown = rows[-a.last:]
    print("\n".join(table(by_week(rows), "week") if a.week else table(shown, "session")))
    unread = sum(row["unread"] for row in rows)
    if unread:
        print(f"\n{unread} transcript lines could not be read (the format may have changed); they are left out.")
    print("\n" + "\n".join(scoreboard(rows if a.week else shown)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
