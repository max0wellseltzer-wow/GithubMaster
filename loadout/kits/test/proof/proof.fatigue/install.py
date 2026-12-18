"""proof.fatigue: After 5 reads of one receipt, say re-run before citing.

    python <GithubMaster>/loadout/kits/test/proof/proof.fatigue/install.py <repo>

PreToolUse on Read: counts reads of a file whose path says receipt, by path, restarting when the file changes; at the 5th it adds one line. Copies proof_fatigue.py and kits/hookkit.py to .claude/hooks/. State lives in the git folder, never tracked.
Why: card 113 (bred from `metallurgist` x `ledger.warm`): a receipt trusted over and over without a fresh run goes stale, as a part fails by repeat loads.
Cost every session: 0 at start; one hook run a Read, one line on every 5th read of a receipt. Stacks on anything. Safe to run again. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "proof_fatigue.py", {"PreToolUse": "Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("proof.fatigue installed")
