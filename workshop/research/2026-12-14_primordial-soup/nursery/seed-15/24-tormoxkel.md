<!-- rank 24; operator heterosis (L2); generation 1; parents: piece:claims.carry x skill:organism-unclassified-crucible; roots: piece:claims.carry, skill:organism-unclassified-crucible; fitness 0.2825 = novelty 0.305 x heredity 0.783 x (0.6 + density 0.427) x (1 + outcross 0.15) -->
# carry
Copies carry.py to <repo>/.claude/hooks/ (standard library only, runs as `python -S`). python .claude/hooks/carry.py quote ID [config/claims.jsonl]   prints the claim and its limit field, or NO LIMIT.
description: Use this whenever the organism record's class split is quoted, to test it against its own totals.
Why: card 117 (bred from `yes-but-limit-carry` x `ledger.record`): a claim quoted without the limit it was proved under gets over-claimed. It reads and prints only; the one write is the copy.
1. Claims are "UNCLASSIFIED":27 in shared/organism.chain.jsonl and 'D191: fuzz follows the lock to place_real_order' in tv-guard/progress.txt.
claims.carry: Quote a claim together with its limit, or NO LIMIT.
2. Run `python -c "import json;b=json.loads(open('shared/organism.chain.jsonl').readline())['body']['by_class'];print(sum(b.values()),b['UNCLASSIFIED'],max(b,key=b.get))"`.
python <GithubMaster>/loadout/checks/claims/claims.carry/install.py <repo>
Born from: crucible. Lens: Zhuangzi's skilled butcher. Parents: regime-split, bus-gate-claim-crucible.
python install.py --selftest
4. `grep -c place_real_order tv-guard/progress.txt` of 0 discards claim two. Null is full success.
Cost every session: 0 at start; no hook is wired; one run a question. Stacks on anything. Safe to run again.
name: organism-unclassified-crucible
Measured: not measured (it changes no session).
# organism-unclassified-crucible
