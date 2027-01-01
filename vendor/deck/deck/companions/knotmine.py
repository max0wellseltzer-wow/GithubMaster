"""knotmine: the deck command chains sessions really run back to back, so the knots worth writing are the ones used.

Companion to Knot (one call chains deck's look blocks). This reads Claude Code transcripts, keeps each session's deck
calls in order (`deck X ...` in Bash, `python -m deck X`, and deck_* MCP tools), and counts the chains of 2-4 deck
calls that ran with no other tool call between them. A chain run N times is N*(len-1) calls a knot would have saved.

  python -m deck.companions knotmine [--dir DIR] [--top 15] [--json]

--dir defaults to ~/.claude/projects (every project's transcripts). Reads only; nothing is sent anywhere.
"""
import collections
import glob
import json
import os
import re
import sys

BASH = re.compile(r"^\s*(?:python3?\s+(?:-\w+\s+)*-m\s+)?deck\s+([a-z][\w-]*)")
MCP = re.compile(r"(?:^|__)deck_([a-z]\w*)$")


def verb(name: str, inp: dict) -> str:
    """The deck command a tool call ran ('' for anything that is not deck)."""
    if name == "Bash":
        cmd = str((inp or {}).get("command", ""))
        first = re.split(r"\s*(?:&&|;|\|\|?)\s*", cmd.strip(), maxsplit=1)[0]
        m = BASH.match(first)
        return m.group(1) if m else ""
    m = MCP.search(name)
    if not m:
        return ""
    if m.group(1) == "tool" and isinstance(inp, dict) and inp.get("name"):  # deck_tool is a door to the other tools
        return str(inp["name"]).removeprefix("deck_")
    return m.group(1)


def runs(path: str) -> list | None:
    """Unbroken runs of deck verbs in one transcript; None when the file cannot be opened."""
    out, cur = [], []
    try:
        f = open(path, encoding="utf-8", errors="replace")
    except OSError:
        return None
    with f:
        for line in f:
            try:
                row = json.loads(line)
            except ValueError:
                continue
            content = (row.get("message") or {}).get("content") if isinstance(row, dict) else None
            for part in content if isinstance(content, list) else []:
                if not isinstance(part, dict) or part.get("type") != "tool_use":
                    continue
                v = verb(str(part.get("name", "")), part.get("input"))
                if v:
                    cur.append(v)
                elif cur:
                    out.append(cur)
                    cur = []
    if cur:
        out.append(cur)
    return out


def mine(paths: list, top: int = 15, unread: list | None = None) -> list:
    count = collections.Counter()
    for p in paths:
        got = runs(p)
        if got is None:
            if unread is not None:
                unread.append(p)
            continue
        for run in got:
            for n in (2, 3, 4):
                for i in range(len(run) - n + 1):
                    gram = tuple(run[i:i + n])
                    if len(set(gram)) > 1:  # `status status` is a retry, not a chain
                        count[gram] += 1
    ranked = sorted(count.items(), key=lambda kv: (-(kv[1] * (len(kv[0]) - 1)), kv[0]))
    return [{"chain": " | ".join(g), "runs": c, "calls_saved": c * (len(g) - 1)} for g, c in ranked[:top]]


def main(argv: list) -> int:
    d = argv[argv.index("--dir") + 1] if "--dir" in argv else os.path.join(os.path.expanduser("~"), ".claude", "projects")
    top = int(argv[argv.index("--top") + 1]) if "--top" in argv else 15
    paths = glob.glob(os.path.join(glob.escape(d), "**", "*.jsonl"), recursive=True)
    unread = []
    rows = mine(paths, top, unread)
    if "--json" in argv:
        print(json.dumps(rows, indent=1))
        return 0
    print(f"{len(paths) - len(unread)} transcripts read from {d}" + (f"; {len(unread)} could not be opened" if unread else ""))
    if not rows:
        print("no deck call ran right after another deck call: nothing to knot yet")
    for r in rows:
        print(f"  {r['calls_saved']:4} calls saved  x{r['runs']:<4} {r['chain']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
