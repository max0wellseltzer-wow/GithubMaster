"""A price tag on a task before it starts: what tasks asked in like words cost this repo's sessions before.

    UserPromptSubmit hook:  python -S -B .claude/hooks/price_tag.py
    python .claude/hooks/price_tag.py "<a prompt>"      the sessions it matches and what each cost
    python price_tag.py --selftest

Nobody knows what a task will cost until it has cost it. This repo's own transcripts know what the tasks before it
cost: each session's first prompt, and every request's usage weighed by list price relative to plain input
(usage_window.py's weights, "input-token equivalents"; budget.window's file, copied beside this one). At a session's
first prompt (and the first after a /clear), its words (four letters or more, common words left out) are matched
against every earlier session's first prompt in this repo's transcript folder; a past session matches when at least
MATCH of the smaller set of words is shared. When three or more match and their median cost is at least
GHM_PRICE_TAG (default 3M), the session is told once: the median, the dearest match, and the prompts they answered
(cut), so it can say so to the owner before it starts. It is also told the cheaper road those sessions show: when
the cheapest match cost less than half the median, what it did that the dearest did not (its model, its helpers, its
Reads: counted from the transcripts); else the plain list (plan first, name the files, a small-model helper for the
wide reading, /clear between parts). When the median is more than this PC's five-hour usage window has left (budget
.window's yardstick: the last week's largest window), it is told the window's share spent and its reset time, so the
task can start after it and not stop halfway. That is told even under GHM_PRICE_TAG. Silent otherwise. Past sessions are read once each and kept by size and time.
nearest: memory.recipes (a like prompt is handed the recipe that solved it); delta: here it is the price, and it is
read from the transcripts, not written by a session. budget.meter prices the next turn; this prices the task.
Cost every session: no tokens unless a dear task matches, then a few lines, once. Standard library only.
"""

import json
import os
import re
import statistics
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "budget.window")]          # installed, then in GithubMaster
import usage_window  # noqa: E402

MATCH = 0.5
LEAST = 3
DEFAULT = 3_000_000
HOME = Path(tempfile.gettempdir()) / "ghm-price-tag"
COMMON = set("this that with from have what when where which there their them they then than will would could should "
             "about into your just like make some more also only very want need please lets file files code".split())


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z][a-z0-9_]{3,}", text.lower()) if w not in COMMON}


def first_prompt(path: Path) -> str:
    try:
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if '"user"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                content = (event.get("message") or {}).get("content") if event.get("type") == "user" else None
                if isinstance(content, list):
                    content = " ".join(part.get("text", "") for part in content if isinstance(part, dict) and part.get("type") == "text")
                if event.get("isMeta") or event.get("isCompactSummary"):      # a compaction's summary: nobody typed it
                    continue
                if isinstance(content, str) and content.strip() and not content.lstrip().startswith("<"):
                    return content.strip()
    except OSError:
        pass
    return ""


def traits(path: Path, helpers: list[Path]) -> dict:
    """What a session did that can make it cheap or dear: its main model, its helpers, its Reads and tool calls."""
    models: dict[str, int] = {}
    reads = calls = 0
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        lines = []
    for line in lines:
        if '"assistant"' not in line:
            continue
        try:
            message = json.loads(line).get("message") or {}
        except (ValueError, AttributeError):
            continue
        if not isinstance(message, dict):
            continue
        if message.get("model") and not str(message["model"]).startswith("<"):
            models[message["model"]] = models.get(message["model"], 0) + 1
        for part in message.get("content") or [] if isinstance(message.get("content"), list) else []:
            if isinstance(part, dict) and part.get("type") == "tool_use":
                calls += 1
                reads += part.get("name") == "Read"
    return {"model": max(models, key=models.get) if models else "", "helpers": len(helpers), "reads": reads, "calls": calls}


def past(folder: Path, skip: str, home: Path = HOME) -> list[tuple[str, float, dict]]:
    """(first prompt, cost, traits) of every earlier session in the folder, its helpers' cost included."""
    cache_path = home / (re.sub(r"[^A-Za-z0-9_-]", "-", str(folder))[-120:] + ".json")
    try:
        cache = json.loads(cache_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    out, fresh = [], {}
    for path in folder.glob("*.jsonl"):
        if path.stem == skip:
            continue
        helpers = list((folder / path.stem / "subagents").glob("*.jsonl"))
        mark = [sum(p.stat().st_size for p in [path, *helpers]), max(p.stat().st_mtime for p in [path, *helpers])]
        if path.name in cache and cache[path.name][0] == mark and len(cache[path.name]) == 4:
            fresh[path.name] = cache[path.name]
        else:
            cost = sum(row[1] for p in [path, *helpers] for row in usage_window.rows(p))
            fresh[path.name] = [mark, first_prompt(path), cost, traits(path, helpers)]
        if fresh[path.name][1] and fresh[path.name][2]:
            out.append((fresh[path.name][1], fresh[path.name][2], fresh[path.name][3]))
    home.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(fresh), encoding="utf-8")
    return out


def matches(prompt: str, found: list[tuple]) -> list[tuple]:
    mine = words(prompt)
    if len(mine) < 3:
        return []
    return [hit for hit in found if (theirs := words(hit[0])) and len(mine & theirs) >= MATCH * min(len(mine), len(theirs))]


PLAIN = "plan first, name the files, a small-model helper for the wide reading, /clear between parts"


def road(hits: list[tuple], middle: float) -> str:
    """The cheaper road the matches show: what the cheapest did that the dearest did not; else PLAIN."""
    cheap, dear = min(hits, key=lambda h: h[1]), max(hits, key=lambda h: h[1])
    if cheap[1] >= middle / 2:
        return PLAIN
    a, b = cheap[2] or {}, dear[2] or {}
    seen = []
    if a.get("model") and a.get("model") != b.get("model"):
        seen.append(f"{a['model']}, not {b.get('model') or 'another model'}")
    if a.get("helpers", 0) > b.get("helpers", 0):
        seen.append(f"{a['helpers']} helpers to {b.get('helpers', 0)}")
    if a.get("reads", 0) < b.get("reads", 0):
        seen.append(f"{a['reads']} Reads to {b['reads']}")
    if a.get("calls", 0) < b.get("calls", 0) and (a.get("calls") != a.get("reads") or b.get("calls") != b.get("reads")):
        seen.append(f"{a['calls']} tool calls to {b['calls']}")
    if not seen:
        return PLAIN
    return f"the cheapest like one cost {cheap[1] / 1e6:.1f}M with " + "; ".join(seen) + " (its prompt: " + \
        " ".join(cheap[0].split())[:70] + ")"


def fit(middle: float, window: tuple[float, float, float]) -> str:
    """A line when the task's usual cost is more than the five-hour window has left; else ''."""
    start, spent, largest = window
    if not start or not largest or spent + middle <= largest:
        return ""
    reset = usage_window.time.strftime("%H:%M", usage_window.time.localtime(start + usage_window.HOURS * 3600))
    return (f"This five-hour usage window has spent {spent / largest:.0%} of the last week's largest window "
            f"({largest / 1e6:.1f}M) and resets at {reset}; this task's usual cost would pass it. Starting after "
            f"{reset} avoids a stop halfway.")


def reply(told: dict, threshold: int = DEFAULT, home: Path = HOME, window: tuple | None = None) -> str:
    transcript = Path(str(told.get("transcript_path") or ""))
    if told.get("hook_event_name") != "UserPromptSubmit" or not transcript.name or not transcript.parent.is_dir():
        return ""
    flag = home / "asked" / (re.sub(r"[^A-Za-z0-9_-]", "", str(told.get("session_id") or ""))[:80] or "none")
    if flag.exists():
        return ""
    flag.parent.mkdir(parents=True, exist_ok=True)
    flag.write_text("", encoding="utf-8")
    hits = matches(str(told.get("prompt") or ""), past(transcript.parent, transcript.stem, home))
    if len(hits) < LEAST:
        return ""
    middle = statistics.median(hit[1] for hit in hits)
    late = fit(middle, window if window is not None else usage_window.current())
    if middle < threshold and not late:
        return ""
    dear = max(hits, key=lambda hit: hit[1])
    shown = "\n".join(f"  {hit[1] / 1e6:.1f}M  {' '.join(hit[0].split())[:90]}" for hit in sorted(hits, key=lambda h: -h[1])[:3])
    return (f"[budget.price: {len(hits)} earlier sessions here began with a prompt like this one. They cost a median of "
            f"{middle / 1e6:.1f}M input-token equivalents, the dearest {dear[1] / 1e6:.1f}M:\n{shown}\n"
            f"Tell the owner before you start. The cheaper road: {road(hits, middle)}." + (f"\n{late}" if late else "") + "]")


def selftest() -> int:
    bad, root = [], Path(tempfile.mkdtemp())
    folder = root / "projects" / "-r"
    folder.mkdir(parents=True)
    def session(name, prompt, tokens, model="claude-opus", reads=0):
        use = [{"type": "tool_use", "name": "Read", "input": {}}] * reads
        (folder / f"{name}.jsonl").write_text(
            json.dumps({"type": "user", "message": {"role": "user", "content": prompt}}) + "\n"
            + json.dumps({"type": "assistant", "timestamp": "2026-11-20T10:00:00Z",
                          "message": {"id": name, "model": model, "content": use, "usage": {"input_tokens": tokens}}}) + "\n",
            encoding="utf-8")
    for n in range(3):
        session(f"old{n}", f"refactor the billing module and migrate invoices to postgres {n}", 4_000_000 + n, reads=40)
    session("cheap", "fix the typo in README", 10_000)
    no_window = (0.0, 0.0, 0.0)
    ask = lambda prompt, sid, window=no_window: reply({"hook_event_name": "UserPromptSubmit", "session_id": sid,  # noqa: E731
                                                       "prompt": prompt, "transcript_path": str(folder / f"{sid}.jsonl")},
                                                      DEFAULT, root / "state", window)
    said = ask("please migrate the billing invoices from mysql to postgres", "now1")
    bad += ["a dear task like three before was not priced"] * ("budget.price" not in said)
    bad += ["like-cost matches were not handed the plain road"] * (PLAIN not in said)
    bad += ["a window with room was told it has none"] * ("resets at" in said)
    bad += ["the second prompt of a session was priced again"] * bool(ask("please migrate the billing invoices", "now1"))
    bad += ["a cheap task was priced"] * bool(ask("fix the typo in the README heading", "now2"))
    bad += ["a task like none before was priced"] * bool(ask("draw a picture of a lighthouse at night", "now3"))
    bad += ["the session's own transcript was counted"] * any(hit[0].endswith(" 0") for hit in past(folder, "old0", root / "state"))
    session("old3", "migrate billing invoices to postgres with a plan", 300_000, model="claude-sonnet", reads=4)
    said = ask("please migrate the billing invoices from mysql to postgres", "now4")
    bad += ["the cheapest match's road was not named"] * ("claude-sonnet, not claude-opus" not in said or "4 Reads to 40" not in said)
    full = (usage_window.time.time() - 3600, 9_000_000.0, 10_000_000.0)
    said = ask("please migrate the billing invoices from mysql to postgres", "now5", full)
    bad += ["a task past what the window has left was not told the reset"] * ("resets at" not in said or "90%" not in said)
    session("small", "rename the billing helper in postgres invoices", 50_000)
    for n in range(4):
        (folder / f"old{n}.jsonl").unlink()
    for n in range(3):
        session(f"s{n}", f"rename the billing helper in postgres invoices {n}", 900_000)
    said = ask("rename the billing helper for postgres invoices", "now6", (usage_window.time.time() - 60, 9_500_000.0, 10_000_000.0))
    bad += ["a cheap task past what the window has left was not told"] * ("resets at" not in said)
    bad += ["a cheap task with room was priced"] * bool(ask("rename the billing helper for postgres invoices", "now7"))
    # a session continued after a compaction can hold the summary before any typed prompt: it is no prompt
    (folder / "cont.jsonl").write_text(
        json.dumps({"type": "user", "message": {"role": "user", "content": "<command-name>/compact</command-name>"}}) + "\n"
        + json.dumps({"type": "user", "isCompactSummary": True, "isVisibleInTranscriptOnly": True, "message": {
            "role": "user", "content": "This session is being continued from a previous conversation: billing invoices postgres"}}) + "\n"
        + json.dumps({"type": "user", "message": {"role": "user", "content": "draw a lighthouse"}}) + "\n", encoding="utf-8")
    got = first_prompt(folder / "cont.jsonl")
    bad += [f"a compaction's summary was read as the first prompt: {got[:40]!r}"] * (got != "draw a lighthouse")
    for item in bad:
        print("  " + item)
    print("PRICE TAG FAILED" if bad else "PRICE TAG OK")
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:2] == ["--selftest"]:
        sys.exit(selftest())
    try:
        threshold = int(os.environ.get("GHM_PRICE_TAG") or DEFAULT)
    except ValueError:
        threshold = DEFAULT
    if sys.argv[1:] and not sys.argv[1].startswith("-"):
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(Path(os.environ.get("CLAUDE_PROJECT_DIR") or ".").resolve()))
        for text, cost in matches(" ".join(sys.argv[1:]), past(Path.home() / ".claude" / "projects" / slug, "")):
            print(f"{cost / 1e6:6.2f}M  {' '.join(text.split())[:110]}")
        sys.exit(0)
    try:
        said = reply(json.loads(sys.stdin.read() or "{}"), threshold)
        if said:
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            print(said)
    except Exception:                                        # no tag is better than a wrong one
        pass
    sys.exit(0)
