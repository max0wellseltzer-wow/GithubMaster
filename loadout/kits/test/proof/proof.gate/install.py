"""proof.gate: Block an edit to a ledger file unless a receipt id was logged this turn.

    python <GithubMaster>/loadout/kits/test/proof/proof.gate/install.py <repo>
    selftest: python <GithubMaster>/loadout/kits/test/proof/proof.gate/proof_gate.py --selftest   (install.py takes only a repo)

PreToolUse on Edit|Write|MultiEdit (and Read, for the 5th-read receipt re-run nudge): refuses (permissionDecision deny) an edit to a ledger file when the turn's transcript holds no `rc-<hex>` id. Copies proof_gate.py and kits/hookkit.py to .claude/hooks/. State lives in the git folder, never tracked.
Why: card 116 (bred from `rule-edit-gate` x `ledger.armer`): a ledger file edited with no receipt in the turn holds a claim nobody proved.
Silent when the transcript is unreadable. The refusal is a deny with one line, not exit 2.
Cost every session: 0 at start (the card's 300 bytes are not spent: nothing is read); one hook run an edit. Stacks on anything. Safe to run again. Measured: not measured.
"""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(next(p for p in HERE.parents if p.name == "loadout")))
import settings_merge  # noqa: E402


def install(repo: Path) -> None:
    settings_merge.kit(HERE, repo, "proof_gate.py", {"PreToolUse": "Edit|Write|MultiEdit|Read"}, "--hook")


if __name__ == "__main__":
    install(settings_merge.repo_arg(sys.argv[1:], __doc__))
    print("proof.gate installed")
