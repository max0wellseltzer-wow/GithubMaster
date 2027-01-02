"""wordcage.py: write under a cage of words. A text may use only the words of a session, each no more often than it was said.

  python -I -B wordcage.py budget TRANSCRIPT.jsonl                 the words Max typed and Claude replied, with counts
  python -I -B wordcage.py check  TRANSCRIPT.jsonl DRAFT.txt       exit 0 if the draft stays inside the cage; else each word that breaks it
  python -I -B wordcage.py check  TRANSCRIPT.jsonl DRAFT.txt --prompts-only     the stricter cage: only the words Max typed, at his counts
  python -I -B wordcage.py check  TRANSCRIPT.jsonl DRAFT.txt --strict           any word of either; a word Max typed is capped at his count

The transcript is a Claude Code session file (one JSON object per line). A user line counts when it is typed text, not a
tool result or a system notice; an assistant line counts for its visible text, not its tool calls or its thinking.
A message Max typed while Claude was working reaches the transcript inside a tool result; those are read too.
A word is a run of letters, lower-cased; an apostrophe inside a word is kept. Standard library. Reads; writes nothing.
"""
import collections as C
import json
import pathlib
import re
import sys

WORD = re.compile(r"[a-z]+(?:'[a-z]+)?")
MIDTURN = re.compile(r"The user sent a new message while you were working:\s*(.*?)\s*This is how Claude Code surfaces", re.S)
NOISE = re.compile(r"<system-reminder>.*?</system-reminder>|<local-command-\w+>.*?</local-command-\w+>|<command-\w+>.*?</command-\w+>|<task-notification>.*?</task-notification>", re.S)


def said(path):
    """(Counter of the words Max typed, Counter of the words Claude replied) from a session transcript."""
    mine, yours = C.Counter(), C.Counter()
    for line in pathlib.Path(path).read_text(encoding="utf8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        msg = row.get("message") or {}
        parts = msg.get("content")
        if isinstance(parts, str):
            parts = [{"type": "text", "text": parts}]
        for p in parts or []:                       # typed mid-turn: carried inside a tool result
            if isinstance(p, dict) and p.get("type") == "tool_result":
                inner = p.get("content")
                inner = inner if isinstance(inner, str) else " ".join(x.get("text", "") for x in inner or [] if isinstance(x, dict))
                for m in MIDTURN.findall(inner):
                    yours.update(WORD.findall(m.lower()))
        text = " ".join(p.get("text", "") for p in parts or [] if isinstance(p, dict) and p.get("type") == "text")
        text = NOISE.sub(" ", text)
        if "[SYSTEM NOTIFICATION" in text or row.get("isMeta"):
            continue
        if row.get("type") == "user":
            yours.update(WORD.findall(text.lower()))
        elif row.get("type") == "assistant":
            mine.update(WORD.findall(text.lower()))
    return yours, mine


def check(budget, draft):
    """[(word, used, allowed)] for every word the draft uses more often than the budget allows."""
    used = C.Counter(WORD.findall(draft.lower()))
    return sorted((w, n, budget.get(w, 0)) for w, n in used.items() if n > budget.get(w, 0))


def main(argv):
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    if len(argv) < 2 or argv[0] not in ("budget", "check"):
        print(__doc__)
        return 2
    yours, mine = said(argv[1])
    budget = yours if "--prompts-only" in argv else yours + mine
    if "--strict" in argv:
        budget = C.Counter({w: (yours[w] if w in yours else mine[w]) for w in set(yours) | set(mine)})
    if argv[0] == "budget":
        print(f"{sum(yours.values())} words typed by Max ({len(yours)} distinct); {sum(mine.values())} replied by Claude ({len(mine)} distinct); {len(budget)} distinct in the cage")
        print(" ".join(f"{w}:{n}" for w, n in budget.most_common(400)))
        return 0
    draft = pathlib.Path(argv[2]).read_text(encoding="utf8")
    over = check(budget, draft)
    n = len(WORD.findall(draft.lower()))
    for w, used, allowed in over:
        print(f"OUT  {w!r}: used {used}, said {allowed}")
    print(f"{n} words, {len(set(WORD.findall(draft.lower())))} distinct: " + ("INSIDE THE CAGE" if not over else f"{len(over)} words break it"))
    return 1 if over else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
