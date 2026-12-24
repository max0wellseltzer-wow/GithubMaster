"""shape - how much of a session's finding could a script have done before the model started?

    python -I -B shape.py <transcript-or-folder>... [--skip-headless]
    python -I -B shape.py --selftest

Each tool call in a find call (roundtrips.py's kind "find") is sorted by what a script could have known in advance:
  run      runs tests or a selftest/check (a script can run them first and hand over the output)
  git      git status/log/diff/show/branch (a script can print repo state first)
  named    Read/cat of a path that appears in the first user message (the ask names it: a script can attach it)
  search   Grep/Glob/find/grep/ls/rg/tree, or ToolSearch (open exploration: a script cannot know the words)
  chained  Read of a path that first appeared in an earlier tool result (known only after a search)
  doc      Read/cat of a path seen in neither (a README, a rule file the model chose to open)
  compute  an inline analysis script (python -c, heredoc): the model computing something, not fetching it
  other    anything else read-only
A compound Bash command (a && b; c | d) is split into segments; its share is split over their buckets.
A find call is priced (usageGHM weights, via roundtrips.price) and its price is split evenly over its tool calls.
"Prefetchable" = run + git + named. That is an upper bound for a driver: it assumes the script would guess right.
--skip-headless leaves out `claude -p` bench runs (first message is a bench question, as in ab.py and drive.py).
"""
from __future__ import annotations

import collections
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "2026-12-04_lace-0-self-autopsy"))
import roundtrips  # noqa: E402
from usageGHM import read_jsonl  # noqa: E402  (roundtrips put loadout on the path)

BUCKETS = ("run", "git", "named", "search", "chained", "doc", "compute", "other")
RUN = re.compile(r"\b(pytest|unittest|--selftest|selftest|test_\w+\.py|check_gate|checkupGHM|npm (run )?test|make test)\b")
GIT = re.compile(r"^\s*git\b(\s+-C\s+\S+)?\s+(status|log|diff|show|branch|rev-parse|ls-files)\b")
SEARCH = re.compile(r"^\s*(grep|rg|find|ls|tree|fd|locate)\b")
PATHISH = re.compile(r"[\w./-]+\.\w{1,5}\b|[\w-]+/[\w./-]+")
HEADLESS = ("Fix the failing tests", "The tests in this folder fail", "These Python tests fail", "Answer in one line",
            "Answer with the number", "List the file paths you found", "say ok")


def first_user_text(path: Path) -> str:
    lines, _ = read_jsonl(path)
    for item in lines:
        m = item.get("message") if isinstance(item.get("message"), dict) else {}
        if item.get("type") == "user":
            c = m.get("content")
            if isinstance(c, str):
                return c
            if isinstance(c, list):
                return " ".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return ""


def target(tool: dict) -> str:
    i = tool.get("input") or {}
    return str(i.get("file_path") or i.get("path") or i.get("command") or i.get("pattern") or i.get("query") or "")


def bash_buckets(cmd: str, ask: str, seen: str) -> list[str]:
    """One bucket per segment of a compound command (cd and VAR= prefixes dropped); inline scripts are compute."""
    cmd = re.sub(r"<<'?(\w+)'?.*?^\1$", "", cmd, flags=re.S | re.M)          # heredoc bodies
    if re.search(r"\bpython3?\s+(-\w+\s+)*-c\b", cmd) and not RUN.search(cmd):
        return ["compute"]                                                     # an ad-hoc analysis script
    out = []
    for seg in re.split(r"&&|\|\||;|\n|\|", cmd):
        seg = re.sub(r"^\s*(\w+=\S*\s+)*(timeout \S+\s+)?", "", seg).strip()
        if re.match(r"^(head|tail|cat|awk|sed|grep -v|grep -c)(\s+-\S+)*\s*('[^']*')?$", seg):
            continue                                                           # a filter in a pipe, not a fetch
        if not seg or re.match(r"^(cd|echo|export|sleep|true|for|do|done|then|fi|if|else|wc|sort|uniq|head -\d+$|tail -\d+$|cut|tr|xargs)\b", seg):
            continue
        if RUN.search(seg):
            out.append("run")
        elif GIT.search(seg):
            out.append("git")
        elif SEARCH.search(seg):
            out.append("search")
        elif m := re.match(r"^(cat|head|tail|sed -n \S+|less)\s+(-\S+\s+)*(\S+)", seg):
            base = Path(m.group(3).strip("'\"")).name
            out.append("named" if base and base in ask else "chained" if base and base in seen else "doc")
        elif re.match(r"^python3?\b", seg):
            out.append("compute")
        else:
            out.append("other")
    return out or ["other"]


def buckets(tool: dict, ask: str, seen: str) -> list[str]:
    name, t = tool.get("name"), target(tool)
    if name == "Bash":
        return bash_buckets(t, ask, seen)
    if name in ("Grep", "Glob", "ToolSearch"):
        return ["search"]
    if name == "Read":
        base = Path(t).name
        return ["named" if base and base in ask else "chained" if base and base in seen else "doc"]
    return ["other"]


def bucket(tool: dict, ask: str, seen: str) -> str:
    """The first bucket (for tests and single commands)."""
    return buckets(tool, ask, seen)[0]


def shape(path: Path) -> dict | None:
    calls = roundtrips.classify(roundtrips.load(path))
    if not calls:
        return None
    ask = first_user_text(path)
    out = collections.Counter()
    n = collections.Counter()
    seen = ""
    results = calls[0]["results"] if calls else {}
    total = 0.0
    for c in calls:
        p = roundtrips.price(c, 5.0)
        total += p
        tools = [t for t in c["tools"] if t.get("name") not in roundtrips.ANSWER_TOOLS]
        if c["kind"] == "find" and tools:
            for t in tools:
                bs = buckets(t, ask, seen)
                for b in bs:
                    out[b] += p / len(tools) / len(bs)
                    n[b] += 1
        seen += " ".join(results.get(str(t.get("id")), "")[:20000] for t in c["tools"])
    return {"file": str(path), "ask": ask[:3000], "total": total, "priced": dict(out), "count": dict(n)}


def headless(ask: str) -> bool:
    return any(h in ask for h in HEADLESS)


def report(rows: list[dict]) -> str:
    total = sum(r["total"] for r in rows)
    find = sum(sum(r["priced"].values()) for r in rows)
    if not find:
        return f"{len(rows)} transcripts, no find calls"
    out = [f"{len(rows)} transcripts, priced total {total:,.0f}, find calls {find:,.0f} ({100 * find / total:.0f}%)",
           "| bucket | tool calls | priced | share of find | share of all |", "|---|---|---|---|---|"]
    for b in BUCKETS:
        p = sum(r["priced"].get(b, 0) for r in rows)
        k = sum(r["count"].get(b, 0) for r in rows)
        out.append(f"| {b} | {k} | {p:,.0f} | {100 * p / find:.1f}% | {100 * p / total:.1f}% |")
    pre = sum(r["priced"].get(b, 0) for r in rows for b in ("run", "git", "named"))
    out.append(f"\nprefetchable (run+git+named): {100 * pre / find:.1f}% of find, {100 * pre / total:.1f}% of all priced")
    return "\n".join(out)


def selftest() -> int:
    bad = []
    ask = "please fix shop/cart.py so tests pass"
    cases = [({"name": "Bash", "input": {"command": "python -m pytest -q"}}, "run"),
             ({"name": "Bash", "input": {"command": "git -C repo status --short"}}, "git"),
             ({"name": "Read", "input": {"file_path": "/x/shop/cart.py"}}, "named"),
             ({"name": "Read", "input": {"file_path": "/x/shop/tax.py"}}, "chained"),
             ({"name": "Read", "input": {"file_path": "/x/README.md"}}, "doc"),
             ({"name": "Bash", "input": {"command": "cd /x && python3 -I -c 'import json'"}}, "compute"),
             ({"name": "Bash", "input": {"command": "cd /x; git status --short | head"}}, "git"),
             ({"name": "Bash", "input": {"command": "cd /x && python3 -B t.py --selftest"}}, "run"),
             ({"name": "Grep", "input": {"pattern": "tax"}}, "search"),
             ({"name": "Bash", "input": {"command": "grep -rn tax ."}}, "search"),
             ({"name": "Bash", "input": {"command": "cat shop/tax.py"}}, "chained")]
    for tool, want in cases:
        got = bucket(tool, ask, "shop/tax.py:3: rate")
        bad += [f"{tool} -> {got} not {want}"] if got != want else []
    bad += ["headless"] if not headless("The tests in this folder fail. Fix...") or headless(ask) else []
    print("shape selftest:", "PASS" if not bad else f"FAIL {bad}")
    return 1 if bad else 0


def main(argv: list[str]) -> int:
    if "--selftest" in argv:
        return selftest()
    paths = [a for a in argv if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return 2
    rows = [r for f in roundtrips.files(paths) if (r := shape(f))]
    if "--skip-headless" in argv:
        rows = [r for r in rows if not headless(r["ask"])]
    print(report(rows) if rows else "no transcripts left")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
