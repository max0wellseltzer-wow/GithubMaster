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
(cut), so it can say so to the owner before it starts, and pick the cheap road (name the files, cut the task, a
helper for the wide reading). Silent otherwise. Past sessions are read once each and kept by size and time.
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
                if isinstance(content, str) and content.strip() and not event.get("isMeta") and not content.lstrip().startswith("<"):
                    return content.strip()
    except OSError:
        pass
    return ""


def past(folder: Path, skip: str, home: Path = HOME) -> list[tuple[str, float]]:
    """(first prompt, cost) of every earlier session in the folder, its helpers' cost included."""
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
        if path.name in cache and cache[path.name][0] == mark:
            fresh[path.name] = cache[path.name]
        else:
            cost = sum(row[1] for p in [path, *helpers] for row in usage_window.rows(p))
            fresh[path.name] = [mark, first_prompt(path), cost]
        if fresh[path.name][1] and fresh[path.name][2]:
            out.append((fresh[path.name][1], fresh[path.name][2]))
    home.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(fresh), encoding="utf-8")
    return out


def matches(prompt: str, found: list[tuple[str, float]]) -> list[tuple[str, float]]:
    mine = words(prompt)
    if len(mine) < 3:
        return []
    return [(text, cost) for text, cost in found
            if (theirs := words(text)) and len(mine & theirs) >= MATCH * min(len(mine), len(theirs))]


def reply(told: dict, threshold: int = DEFAULT, home: Path = HOME) -> str:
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
    middle = statistics.median(cost for _, cost in hits)
    if middle < threshold:
        return ""
    dear = max(hits, key=lambda hit: hit[1])
    shown = "\n".join(f"  {cost / 1e6:.1f}M  {' '.join(text.split())[:90]}" for text, cost in sorted(hits, key=lambda h: -h[1])[:3])
    return (f"[budget.price: {len(hits)} earlier sessions here began with a prompt like this one. They cost a median of "
            f"{middle / 1e6:.1f}M input-token equivalents, the dearest {dear[1] / 1e6:.1f}M:\n{shown}\n"
            f"Tell the owner before you start, and take the cheap road: name the files, cut the task, a helper for wide reading.]")


def selftest() -> int:
    bad, root = [], Path(tempfile.mkdtemp())
    folder = root / "projects" / "-r"
    folder.mkdir(parents=True)
    def session(name, prompt, tokens):
        (folder / f"{name}.jsonl").write_text(
            json.dumps({"type": "user", "message": {"role": "user", "content": prompt}}) + "\n"
            + json.dumps({"type": "assistant", "timestamp": "2026-11-20T10:00:00Z",
                          "message": {"id": name, "usage": {"input_tokens": tokens}}}) + "\n", encoding="utf-8")
    for n in range(3):
        session(f"old{n}", f"refactor the billing module and migrate invoices to postgres {n}", 4_000_000 + n)
    session("cheap", "fix the typo in README", 10_000)
    ask = lambda prompt, sid: reply({"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": prompt,  # noqa: E731
                                     "transcript_path": str(folder / f"{sid}.jsonl")}, DEFAULT, root / "state")
    said = ask("please migrate the billing invoices from mysql to postgres", "now1")
    bad += ["a dear task like three before was not priced"] * ("budget.price" not in said)
    bad += ["the second prompt of a session was priced again"] * bool(ask("please migrate the billing invoices", "now1"))
    bad += ["a cheap task was priced"] * bool(ask("fix the typo in the README heading", "now2"))
    bad += ["a task like none before was priced"] * bool(ask("draw a picture of a lighthouse at night", "now3"))
    bad += ["the session's own transcript was counted"] * any(text.endswith(" 0") for text, _ in past(folder, "old0", root / "state"))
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
