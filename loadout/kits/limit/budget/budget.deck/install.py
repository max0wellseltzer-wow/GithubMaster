"""budget.deck: Deck, the CPU and RAM for many Claude sessions at once, desktop and cloud: one session holds the slot (file writes, and the deck's instructions given mid-response) while the rest read and plan; facts live in the deck, not in each context; bloated sessions are retired into fresh ones that carry only what their task needs.

Why: Max, 2026-12-05: "Deck will act as the CPU... only one Claude session can do deep work at a time. And Deck will
rapidly switch between which is allowed and which is not... archive old sessions and start up new ones almost entirely
for the purpose of optimizing context"; "it needs to be millisecond quick communication. A repo does not accomplish
that"; "deck needs to operate on both desktop and cloud claude code sessions".
Cost every session: about 1 KB at start (slot, task, the task's notes; capped at 1.5 KB of notes); then nothing read
unless the deck speaks (a refusal, an instruction, a bloat line). Hook runs: one per prompt, per write, per tool call
(PostToolUse, the mid-response channel), per Stop: each one Python start plus one HTTP round trip (8.5 ms in process
on loopback, budget_deck.py --selftest, 2026-12-05).
Measured: not measured as a bench row. Its --selftest is the proof: one slot across a desktop and a cloud session,
the hand-over at end of turn, instructions given only to the holder mid-response, notes chosen by task, the bloat
line once, retire/next start messages, fail open when the deck is down.
The deck itself is a process: `python -S -B .claude/hooks/budget_deck.py serve` (budget_deck.py's docstring).
Bloat is budget.fresh's rule (fresh_start.py), copied beside it, not rewritten.

    python -B install.py <repo>          copies budget_deck.py, fresh_start.py and hookkit.py to .claude/hooks/, wires the hooks
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.place(HERE.parent / "budget.fresh", repo, "fresh_start.py")
    settings_merge.kit(HERE, repo, "budget_deck.py", {"SessionStart": "", "UserPromptSubmit": "",
                                                      "PreToolUse": "Write|Edit|MultiEdit|NotebookEdit",
                                                      "PostToolUse": "", "Stop": "", "SessionEnd": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("budget.deck installed")
