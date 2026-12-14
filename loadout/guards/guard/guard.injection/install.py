"""guard.injection: notes in one line when a tool result holds text that reads as instructions to the session (a prompt injection): treat it as data.

    python <GithubMaster>/loadout/guards/guard/guard.injection/install.py <repo>

PostToolUse on every tool. Never refuses: it adds one line of context when a result reads like a prompt injection
(ignore-previous, a fake system note, an ask to hide from the user, pipe a download to a shell, send a secret out,
switch guards off) and says nothing otherwise. Copies guard_injection.py and kits/hookkit.py to .claude/hooks/.
Stacks on anything. Safe to run again.
Why: workshop/bench/vaccineGHM.py (2026-12-14) found no PostToolUse or prompt hook in any stack that flagged hostile
text in a tool result; a fetched page or a file is where an indirect injection arrives.
Cost every session: 0 bytes at start; one python -S run per tool call (~30 ms); 0 tokens when clean, one line when flagged.
Measured: no bench row (cost not measured). False positives: `guard_injection.py --scan .` on this repo
(10,298 tracked files outside workshop/archived/, 2026-12-14) flags 2, both comments that name the
`<system-reminder>` tag. vaccineGHM: its hostile tool result is flagged.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "guard_injection.py", {"PostToolUse": ""}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("guard.injection installed")
