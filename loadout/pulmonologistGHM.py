"""pulmonologistGHM, GithubMaster's pulmonologist (GHM marks a tool that lives in GithubMaster). Looks at how a
workspace's sessions BREATHE: how full a session's context got, its single biggest breaths (tool results), and how
often it ran out of breath (compacted). It reads only: it changes nothing, ever. On demand only: no start hook.

    python <GithubMaster>/loadout/pulmonologistGHM.py <repo> [--last N]   a table of the newest sessions, then findings
    python <GithubMaster>/loadout/pulmonologistGHM.py --selftest

It reads the Claude Code transcripts of the repo and of its git worktrees (usageGHM.project_dirs), the newest LAST
main sessions. Subagent transcripts are counted apart, as "helpers", and never mixed into a session's row.

What it does not report: tokens per session, cold cache calls and weekly rows (usageGHM's), nor how much of what
tools return was already shown earlier in the same session (workshop/bench/repeatsGHM.py). This counts the CAPACITY
(peak context), the SIZE of single intakes, and the same intake swallowed again in other sessions.

Columns: date, session id[:8], model calls, peak context in k tokens, compactions, biggest breath (bytes, tool,
target). Peak context is the largest input_tokens + cache_creation_input_tokens + cache_read_input_tokens of any
model call. A compaction is a `system` line with subtype `compact_boundary`, or a user line with isCompactSummary
true; any other shape counts 0. A breath is one tool_result's size in bytes, joined to its tool_use (name and
target: file_path, the first 60 characters of command, or pattern).

Findings (each line reads `<point>  <what>  needle: <smallest fix>`):
  breathless  a session compacted COMPACT_MAX or more times: it ran out of room again and again
  shallow     the median peak context over the sessions is over SHALLOW_TOKENS: every session runs near full
  gulp        a single tool_result is over GULP bytes. Grouped by (tool, target); the top GULP_TOP by total bytes
  reflux      the same (tool, target) gulped in REFLUX_SESSIONS or more sessions: the same big intake swallowed anew

Every threshold below is the owner's to change: none is measured, each is a round number.
Cost to a session: 0 tokens. Nothing is loaded at a start; the report is read only when asked for.
"""

from __future__ import annotations

import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import usageGHM  # noqa: E402

LAST = 20
COMPACT_MAX = 2
SHALLOW_TOKENS = 150_000
GULP = 40_000               # bytes
GULP_TOP = 8
REFLUX_SESSIONS = 3

NEEDLES = {
    "Read": "pass offset/limit",
    "Bash": "pipe to head/grep or run a trimmed command",
    "Grep": "narrower pattern/glob/head_limit",
    "Agent": "ask the helper for a shorter report",
    "Task": "ask the helper for a shorter report",
}


def target(name: str, args) -> str:
    args = args if isinstance(args, dict) else {}
    if args.get("file_path"):
        return str(args["file_path"])
    if args.get("command"):
        return " ".join(str(args["command"]).split())[:60]
    if args.get("pattern"):
        return str(args["pattern"])
    return ""


def text_bytes(content) -> int:
    if isinstance(content, str):
        return len(content.encode("utf-8", errors="replace"))
    if isinstance(content, list):
        return sum(text_bytes(p.get("text", "")) for p in content if isinstance(p, dict) and p.get("type") == "text")
    return 0


def examine(path: Path) -> dict:
    """One transcript: its peak context, compactions, calls and every breath (bytes, tool, target)."""
    lines, bad = usageGHM.read_jsonl(path)
    row = {"id": path.stem[:8], "date": "", "calls": 0, "peak": 0, "compactions": 0, "breaths": [], "bad": bad}
    for _, usage, _ in usageGHM.calls(lines):
        row["calls"] += 1
        row["peak"] = max(row["peak"], sum(int(usage.get(k) or 0) for k in
                                           ("input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")))
    uses: dict[str, tuple[str, str]] = {}
    for item in lines:
        row["date"] = row["date"] or str(item.get("timestamp") or "")[:10]
        message = item.get("message") if isinstance(item.get("message"), dict) else {}
        content = message.get("content")
        if item.get("type") == "system" and item.get("subtype") == "compact_boundary":
            row["compactions"] += 1
        elif item.get("type") == "user" and item.get("isCompactSummary") is True:
            row["compactions"] += 1
        if not isinstance(content, list):
            continue
        for part in content:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use":
                name = str(part.get("name", "?"))
                uses[str(part.get("id"))] = (name, target(name, part.get("input")))
            elif part.get("type") == "tool_result":
                name, tgt = uses.get(str(part.get("tool_use_id")), ("?", ""))
                row["breaths"].append((text_bytes(part.get("content")), name, tgt))
    row["biggest"] = max(row["breaths"], default=(0, "", ""))
    return row


def newest(repo: Path, last: int = LAST) -> tuple[list[Path], list[Path]]:
    """The newest `last` main transcripts of the repo and its worktrees, and the helper transcripts under them."""
    found = [p for d in usageGHM.project_dirs(repo) for p in d.glob("*.jsonl")]
    found = sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)[:last]
    helpers = [h for p in found for h in sorted((p.parent / p.stem / "subagents").glob("*.jsonl"))]
    return found, helpers


def kb(n: float) -> str:
    return f"{n / 1_000_000:.1f} MB" if n >= 1_000_000 else f"{n / 1000:.1f} KB"


def findings(rows: list[dict]) -> list[str]:
    out = []
    for r in rows:
        if r["compactions"] >= COMPACT_MAX:
            out.append(f"breathless  {r['id']} compacted {r['compactions']} times  "
                       "needle: split the work into sessions, start a new one per task")
    if rows:
        med = statistics.median(r["peak"] for r in rows)
        if med > SHALLOW_TOKENS:
            by_tool: dict[str, int] = defaultdict(int)
            for r in rows:
                for size, name, _ in r["breaths"]:
                    by_tool[name] += size
            top = sorted(by_tool.items(), key=lambda kv: -kv[1])[:3]
            kinds = ", ".join(f"{n} ({kb(b)})" for n, b in top) or "none seen"
            out.append(f"shallow     median peak context is {med / 1000:.0f}k tokens, over {SHALLOW_TOKENS // 1000}k  "
                       f"needle: trim the 3 largest recurring intake kinds: {kinds}")
    groups: dict[tuple[str, str], dict] = {}
    for r in rows:
        for size, name, tgt in r["breaths"]:
            if size > GULP:
                g = groups.setdefault((name, tgt), {"bytes": 0, "n": 0, "sessions": set()})
                g["bytes"] += size
                g["n"] += 1
                g["sessions"].add(r["id"])
    for (name, tgt), g in sorted(groups.items(), key=lambda kv: -kv[1]["bytes"])[:GULP_TOP]:
        out.append(f"gulp        {name} {tgt}: {g['n']}x, {kb(g['bytes'])} in all  "
                   f"needle: {NEEDLES.get(name, 'ask for less of it')}")
    for (name, tgt), g in sorted(groups.items(), key=lambda kv: -len(kv[1]["sessions"])):
        if len(g["sessions"]) >= REFLUX_SESSIONS:
            out.append(f"reflux      {name} {tgt} gulped in {len(g['sessions'])} sessions  "
                       "needle: a cached summary, a card, or a CLAUDE.md pointer to it")
    return out


def render(rows: list[dict], helpers: list[Path], bad: int) -> str:
    if not rows:
        return "no transcripts found for this workspace: nothing to examine"
    out = ["date        id        calls  peak(k)  compact  biggest breath"]
    for r in rows:
        size, name, tgt = r["biggest"]
        big = f"{size} B {name} {tgt}".strip() if size else "-"
        out.append(f"{r['date'] or '?':<11} {r['id']:<9} {r['calls']:>5}  {r['peak'] / 1000:>7.0f}  {r['compactions']:>7}  {big}")
    out.append(f"helpers: {len(helpers)} subagent transcripts (counted apart)")
    if bad:
        out.append(f"skipped {bad} malformed lines")
    return "\n".join(out)


def run(paths: list[Path], helpers: list[Path] | None = None) -> tuple[str, list[str], int]:
    """The core: a list of transcript paths in, the table, the findings and the skipped-line count out."""
    rows = [examine(p) for p in paths]
    bad = sum(r["bad"] for r in rows)
    return render(rows, helpers or [], bad), findings(rows), bad


def selftest() -> int:
    import json
    import tempfile
    cases = []

    def write(path: Path, items: list, junk: bool = False) -> Path:
        path.write_text("\n".join(json.dumps(i) for i in items) + ("\nnot json{" if junk else "") + "\n", encoding="utf-8")
        return path

    def turn(n: int, ctx: int, tool: str, args: dict, result: str, day: str = "2026-12-01") -> list:
        return [
            {"type": "assistant", "timestamp": f"{day}T10:00:0{n}Z",
             "message": {"id": f"m{n}", "model": "x", "usage": {"input_tokens": 1, "cache_creation_input_tokens": 0,
                                                              "cache_read_input_tokens": ctx},
                         "content": [{"type": "tool_use", "id": f"t{n}", "name": tool, "input": args}]}},
            {"type": "user", "timestamp": f"{day}T10:00:0{n}Z",
             "message": {"content": [{"type": "tool_result", "tool_use_id": f"t{n}",
                                      "content": [{"type": "text", "text": result}]}]}},
        ]

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        big = "x" * (GULP + 1)
        sick = [write(tmp / f"s{i}.jsonl",
                      turn(1, 200_000, "Read", {"file_path": "/a/big.md"}, big)
                      + turn(2, 210_000, "Bash", {"command": "cat huge"}, "y" * 10)
                      + [{"type": "system", "subtype": "compact_boundary"},
                         {"type": "user", "isCompactSummary": True, "message": {"content": "sum"}},
                         {"type": "system", "subtype": "weird"}], junk=(i == 0)) for i in range(3)]
        table, found, bad = run(sick)
        names = [f.split()[0] for f in found]
        cases.append(("compactions of both shapes are counted, unknown shapes are 0",
                      names.count("breathless") == 3 and examine(sick[0])["compactions"] == 2))
        cases.append(("a median peak over the line is shallow", "shallow" in names))
        cases.append(("a big result is a gulp, grouped by tool and target",
                      names.count("gulp") == 1 and any("Read /a/big.md: 3x" in f for f in found)))
        cases.append(("the same gulp in 3 sessions is reflux", "reflux" in names))
        cases.append(("malformed lines are skipped and counted", bad == 1 and "skipped 1 malformed" in table))
        cases.append(("the table shows peak and biggest breath", "210" in table and f"{GULP + 1} B Read /a/big.md" in table))
        clean = write(tmp / "c.jsonl", turn(1, 50_000, "Grep", {"pattern": "foo"}, "ok"))
        table, found, bad = run([clean])
        cases.append(("a clean session shows no finding", found == [] and bad == 0))
        cases.append(("no transcripts is said plainly", "no transcripts found" in run([])[0]))
    problems = [label for label, held in cases if not held]
    for line in problems:
        print("  " + line, file=sys.stderr)
    print("PULMONOLOGIST " + ("FAILED" if problems else f"OK ({len(cases)} cases)"))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    argv = sys.argv[1:]
    last = LAST
    if "--last" in argv:
        i = argv.index("--last")
        try:
            last = int(argv[i + 1])
        except (IndexError, ValueError):
            sys.exit("--last needs a number")
        del argv[i:i + 2]
    args = [a for a in argv if not a.startswith("--")]
    if not args:
        print(__doc__)
        sys.exit(0)
    paths, helpers = newest(Path(args[0]), last)
    table, found, _ = run(paths, helpers)
    print(table)
    print("\n".join(found) if found else ("no finding: the sessions breathe freely" if paths else ""))
    sys.exit(1 if found else 0)
