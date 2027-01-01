"""census: every place in every repo that can start a PAID Claude call, and whether something gates it.

Companion to the fuse: the fuse only guards the calls that go through it, so this lists the ones that might not.
A site is a line that imports the Anthropic SDK, names api.anthropic.com, or runs `claude -p` / `claude --print`
(as an argv list in code, or as a shell line); prose that only mentions `claude -p` is not a site.
A file counts as GATED when it also mentions a gate (deck.sessions.paid's on(), a fuse, a budget or a spend cap).

  python -m deck.companions census [REPO|FOLDER ...] [--ungated] [--strict] [--json]

--strict exits 1 while any ungated site is left. Reads files only; calls nothing.
"""
import json
import re
import sys

from deck.companions import _scan

KINDS = [
    ("sdk", re.compile(r"^\s*(?:import\s+anthropic\b|from\s+anthropic\b)")),
    ("http", re.compile(r"api\.anthropic\.com")),
    ("cli", re.compile(r"""["']claude["']\s*,\s*["'](?:-p|--print)["']""")),  # argv list form
    ("cli", re.compile(r"^\s*(?:[&$>]\s*)?claude(?:\.exe)?\s+(?:-p|--print)\b")),  # a shell line that runs it
    ("cli", re.compile(r"""\[\s*[\w.]+\s*,\s*["'](?:-p|--print)["']""")),  # [exe, "-p", ...] where exe is claude's path
]
GATE = re.compile(r"\bpaid\.on\(|\bfuse\b|\bFuse\b|\bbudget\b|\bspend_cap\b|\bmax_spend\b", re.I)
EXTS = (".py", ".ps1", ".sh", ".bat", ".cmd", ".js", ".ts", ".mjs")


def scan(root: str) -> list:
    rows = []
    for rel in _scan.files(root, EXTS):
        text = _scan.read(root, rel)
        if "anthropic" not in text and '"claude"' not in text and "claude " not in text:
            continue
        gated = bool(GATE.search(text))
        for n, line in enumerate(text.splitlines(), 1):
            for kind, rx in KINDS:
                if rx.search(line):
                    rows.append({"file": rel, "line": n, "kind": kind, "gated": gated, "text": line.strip()[:100]})
                    break
    return rows


def main(argv: list) -> int:
    flags = {a for a in argv if a.startswith("--")}
    every = {name: scan(root) for name, root in _scan.roots([a for a in argv if not a.startswith("--")]).items()}
    if "--ungated" in flags:
        every = {k: [r for r in v if not r["gated"]] for k, v in every.items()}
    if "--json" in flags:
        print(json.dumps(every, indent=1))
    else:
        for name, rows in every.items():
            if not rows:
                continue
            open_ = sum(not r["gated"] for r in rows)
            print(f"{name}: {len(rows)} paid-call sites, {open_} ungated")
            for r in rows[:40]:
                print(f"  {'  ' if r['gated'] else '! '}{r['kind']:4} {r['file']}:{r['line']}  {r['text']}")
            if len(rows) > 40:
                print(f"  ... {len(rows) - 40} more (--json for all)")
        print("! = no gate in that file. A fuse covers a site only if the call goes through it.")
    ungated = sum(not r["gated"] for rows in every.values() for r in rows)
    return 1 if "--strict" in flags and ungated else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
