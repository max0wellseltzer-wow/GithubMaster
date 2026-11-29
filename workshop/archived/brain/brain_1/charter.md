# brain_1, the witness: its constitution (bred 2026-11-05 from `brain/`)

Parent: `brain/` (Max's charter, `brain/_me/charter.md`). Operator: mutation under selection pressure.
Pressure: measured 2026-11-05, `shared/agent_actions.chain.jsonl` has 0 lines. The parent brain records nothing about
what agents did while they did it; every memory it holds was written afterwards, by a session looking back.

What is different, constitutionally:
1. **It is written during, never after.** The only memory brain_1 has is `chain/agent_actions.chain.jsonl`, and the
   only way in is `witness.py note` at the moment of the act. There is no handoff, no review, no sleep. A thing not
   witnessed when it happened is not in brain_1 and will not be reconstructed later.
2. **One line, one act, hash-chained.** The recipe is the repo's own (`shared/*.chain.jsonl`: sha256 over the sorted
   compact JSON of the entry, `prev` linking back to genesis), so a tool that verifies those chains verifies this one.
3. **A commitment is never larger than what it commits to.** Trillian's warning, found in this repo as
   `output_sha256` values bigger than their payloads. An attachment under 64 bytes goes in whole; only a larger one
   earns a hash.
4. **It is read mid-task, in one call.** `witness.py read -n 5` returns the last five acts, one line each, under a
   fixed budget. It prints nothing at session start.
5. **It does not grow by thought.** No ideas folder is filled by brain_1 itself; `ideas/` is where a reader puts
   what the chain made them think, and it is kept empty until then.

Genes kept from the parent: plain wording, a receipt for every claim, append only, nothing requires Max.
How to know it worked (stated before trying): after one real session, the chain verifies OK with at least one
line per agent action, while the parent's `shared/agent_actions.chain.jsonl` still has 0.
