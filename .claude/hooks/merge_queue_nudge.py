"""UserPromptSubmit: when a message is about merging many sessions' work, point the session at /merge-queue.

It fires on the words, not on a guess: a merge word ("merge", "merging", "merged") together with a word about
many pieces of work ("sessions", "queue", "PRs", "everything", "all", "coordinate", "one at a time") within
NEAR characters of it, or a session's report "PR #N ready". It adds one line of context and nothing else; it never blocks.

    python merge_queue_nudge.py --selftest
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hookkit  # noqa: E402

MERGE = re.compile(r"\bmerg(e|es|ed|ing)\b", re.I)
MANY = re.compile(r"\b(sessions?|queue|que|prs|pull requests|everything|all|coordinat\w*|one at a time)\b", re.I)
READY = re.compile(r"\bPR #?\d+ ready\b", re.I)
LINE = ("merge-queue: this is about merging several sessions' work. Follow .claude/skills/merge-queue/SKILL.md: "
        "one session holds the repo, a fixed order, no history rewrite while a PR is open, and merge a PR only "
        "when `python .claude/skills/merge-queue/queue_status.py OWNER/REPO <PR>` says READY.")


NEAR = 60   # characters: the many word must be in the merge word's own phrase, not anywhere in a long message


def wants(text: str) -> bool:
    return bool(READY.search(text) or any(MANY.search(text, max(0, m.start() - NEAR), m.end() + NEAR)
                                          for m in MERGE.finditer(text)))


def reply(ev: dict):
    return hookkit.context("UserPromptSubmit", LINE) if wants(hookkit.prompt(ev)) else None


def selftest() -> int:
    yes = ["get every session on the same page so they can start merging their work coordinated",
           "merge everything in the queue", "PR #118 ready: master merged in, checks green",
           "coordinate the merge of all PRs one at a time"]
    no = ["fix the merge conflict in benchGHM.py", "what sessions are running?", "write the handoff note", "",
          # 2026-12-18: a merge word and a many word far apart in one long message are not about merging work
          "All this while the size decreases. Also we will connect the laptop with the cloud by merging the "
          "absolute best aspects of each and pursuing a minimalist layout"]
    bad = [f"missed: {t!r}" for t in yes if not wants(t)] + [f"fired: {t!r}" for t in no if wants(t)]
    return hookkit.report("MERGE_QUEUE_NUDGE", bad)


if __name__ == "__main__":
    sys.exit(selftest()) if "--selftest" in sys.argv else hookkit.run(reply)
