"""intent - sort each sentence of Max's message: question, order, conditional order, approval with a limit, approval.

"A question is a question, not an order." This splits a message into sentences and tags each:
  QUESTION        ends in "?" or opens with what/why/how/can/could/would/should/is/are/do/does/did ...
                  (a "can you X?" is still a QUESTION - answer it; do X only if the rest of the message orders it)
  CONDITIONAL     an order behind if/when/once/unless/after/as long as ("3-yes if you understand ...")
  APPROVAL-LIMIT  yes/ok/go/do it with a limit (only, but, except, not, no more than, just)
  APPROVAL        yes/ok/go ahead/do it/approved, alone
  ORDER           an imperative verb first, or "you will / I want you to / please / make sure"
  STATEMENT       anything else (information, feelings, context)
Numbered answers ("1-yes 2-no 3-yes if ...") are split per number.

    python intent.py "TEXT"            or   echo TEXT | python intent.py -
    python intent.py --last [N]        # the last N messages Max typed in the newest transcript
    python intent.py --selftest
Stdlib only. Tags are hints for reading Max's words; they never replace reading them.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

PROJECTS = Path.home() / ".claude" / "projects"
Q_START = re.compile(r"^(what|why|how|where|when|which|who|whom|whose|can|could|would|should|is|are|was|were|do|does|"
                     r"did|will|have|has|any|isn't|aren't|don't|doesn't)\b", re.I)
COND = re.compile(r"\b(if|when|once|unless|after|as long as|provided|only after|as soon as)\b", re.I)
YES = re.compile(r"^(yes|yep|yeah|ok|okay|sure|go|go ahead|do it|approved|approve|fine|agreed|y)\b", re.I)
LIMIT = re.compile(r"\b(only|but|except|not|no more than|just|without|never)\b", re.I)
ORDER_START = re.compile(r"^(please\s+)?(add|build|make|fix|run|delete|remove|stop|start|write|create|commit|push|post|"
                         r"find|check|look|read|install|uninstall|use|put|move|copy|give|show|tell|list|update|change|"
                         r"rename|merge|close|open|keep|continue|finish|scan|test|explain|do|send|set|turn|switch|"
                         r"archive|clean|go|get|try|replace|sort|summarize|compare|ask|answer|never|always|don't)\b", re.I)
ORDER_ANY = re.compile(r"\b(you will|you need to|you must|i want you to|make sure|you should)\b", re.I)


def sentences(text: str) -> list:
    text = re.sub(r"\s+", " ", text.strip())
    parts = re.split(r"(?<=[.?!])\s+|\s+(?=\d+\s*[-).:]\s*\w)", text)
    return [p.strip() for p in parts if p and p.strip()]


def tag(s: str) -> str:
    core = re.sub(r"^\d+\s*[-).:]\s*", "", s).strip()
    if core.endswith("?") or (Q_START.match(core) and not ORDER_ANY.search(core)):
        return "QUESTION"
    if YES.match(core):
        rest = YES.sub("", core, count=1)
        if COND.search(rest):
            return "CONDITIONAL"
        return "APPROVAL-LIMIT" if LIMIT.search(rest) else "APPROVAL"
    if ORDER_START.match(core) or ORDER_ANY.search(core):
        return "CONDITIONAL" if COND.search(core) else "ORDER"
    return "STATEMENT"


def typed_in(f) -> list:
    """Max's typed messages in one transcript: user rows, and prompts he typed while Claude worked
    (queued_command attachments; skipped before 2026-10-27). A queued prompt replayed as a user row counts once."""
    out, queued = [], set()
    for line in f.open(encoding="utf-8", errors="replace"):
        flat = line.replace(" ", "")
        if '"type":"user"' not in flat and '"queued_command"' not in flat:
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("isSidechain") or rec.get("isMeta"):
            continue
        a = rec.get("attachment") if rec.get("type") == "attachment" else None
        if isinstance(a, dict):
            if (a.get("type") == "queued_command" and a.get("commandMode") == "prompt"
                    and (a.get("origin") or {}).get("kind", "human") == "human"
                    and isinstance(a.get("prompt"), str) and a["prompt"].strip() not in queued):
                queued.add(a["prompt"].strip())
                out.append(a["prompt"].strip())
            continue
        if rec.get("type") != "user":
            continue
        c = (rec.get("message") or {}).get("content")
        if isinstance(c, str) and not c.lstrip().startswith(("<", "This session is being continued", "Base directory")):
            if c.strip() not in queued:
                out.append(c.strip())
    return out


def last_typed(n: int) -> list:
    files = sorted(PROJECTS.glob("*/*.jsonl"), key=lambda f: -f.stat().st_mtime)
    return typed_in(files[0])[-n:] if files else []


def _selftest() -> bool:
    cases = {
        "can you check the logs?": "QUESTION",
        "what does pulse do": "QUESTION",
        "build every skill you suggested": "ORDER",
        "you will build every skill you suggested in the last 10 responses": "ORDER",
        "yes": "APPROVAL",
        "yes but only the first two": "APPROVAL-LIMIT",
        "3-yes if you understand what the Kraken forward test is for": "CONDITIONAL",
        "delete them once they are archived": "CONDITIONAL",
        "the nightly failed again": "STATEMENT",
    }
    ok = {f"{k!r} -> {v}": tag(k) == v for k, v in cases.items()}
    ok["numbered answers split"] = [tag(s) for s in sentences("1-yes 2-Yes 3-yes if you understand it")] == \
        ["APPROVAL", "APPROVAL", "CONDITIONAL"]
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "t.jsonl"
        q = {"type": "attachment", "attachment": {"type": "queued_command", "prompt": "fix the readers too",
                                                  "commandMode": "prompt", "origin": {"kind": "human"}}}
        recs = [{"type": "user", "message": {"content": "go"}}, q,
                {"type": "user", "message": {"content": "fix the readers too"}},
                {"type": "user", "message": {"content": "<system-reminder>x</system-reminder>"}}]
        p.write_text("\n".join(json.dumps(r) for r in recs), encoding="utf-8")
        ok["a prompt typed while Claude worked is read, once"] = typed_in(p) == ["go", "fix the readers too"]
    for k, v in ok.items():
        print(("PASS " if v else "FAIL ") + k)
    return all(ok.values())


def main(argv: list) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not argv or argv[0] == "--selftest":
        return 0 if _selftest() else 1
    if argv[0] == "--last":
        msgs = last_typed(int(argv[1]) if len(argv) > 1 else 3)
    else:
        msgs = [sys.stdin.read() if argv[0] == "-" else " ".join(argv)]
    for m in msgs:
        print("---")
        for s in sentences(m):
            print(f"  {tag(s):<15} {s[:150]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
