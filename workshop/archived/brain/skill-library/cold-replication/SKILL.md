---
name: cold-replication
description: Replicate a result from its recipe alone, blind to the claimed numbers - seal splits it into a public packet (BRIEF.md with the command, input hashes and the names of the numbers to report, never their values) and a sealed claims file; run reruns the recipe in a clean room (declared inputs only, scrubbed environment) or a fresh subagent gets BRIEF.md alone; verify compares each claim (MATCH / MISMATCH / MISSING) and refuses self-replication, a tampered or leaking brief and changed inputs, giving REPLICATED / PARTIAL / FAILED / INVALID. Use this whenever a number is about to be called done, beyond-done, published or relied on, when Max asks whether a result reproduces without the session that made it, or before promoting a backtest or receipt. Pairs with reproduce-before-rejudge, second-source, receipt-report and numbers-pass.
---
# cold-replication

## The problem (2026-10-13, re-found 2026-10-16)
The eager-cray plan required a cold-session replication before anything is called BEYOND_DONE ("Red when a
replication is run by the build session itself"; plans/tv_blend_v3_raw/skills/replicate/SKILL.md, plan BD 13, O80,
K23). It stayed a DRAFT: never registered, never built (deep mine D section 2). A number reproduced by the session
that built it proves little - the builder knows the answer, the warm cache, the hand-edited file, the env var.

## Procedure
1. Write recipe.json (command, inputs) and claims.json (name -> value or {value, tol}).
2. `seal`: the packet folder gets BRIEF.md and recipe.json (hashes); the sealed file stays with the verifier.
3. Replicate, one of:
   - process-cold: `run PKT --root REPO --out got.txt` (fresh dir, only declared inputs, PATH/SYSTEMROOT/TEMP only);
   - agent-cold: spawn a fresh subagent with BRIEF.md as its whole prompt (no transcript, no memory); it writes
     `name = value` lines to got.txt.
4. `verify PKT --sealed s.json --got got.txt --replicator ID --root REPO`. INVALID if the replicator is the builder,
   the brief changed or leaks a claimed value, or an input changed since sealing. Any MISMATCH demotes the item.

## Usage
```
python cold_replicate.py seal --recipe recipe.json --claims claims.json --root REPO --packet pkt --sealed s.json --builder S1
python cold_replicate.py run pkt --root REPO --out got.txt
python cold_replicate.py verify pkt --sealed s.json --got got.txt --replicator S2 --root REPO
claim                        claimed      replicated  result
mean                           2.375           2.375  MATCH
VERDICT REPLICATED
python cold_replicate.py --selftest          # 9 PASS lines
```
Exit: 0 REPLICATED, 1 PARTIAL/FAILED, 2 INVALID or bad input.

## Evidence
Selftest world: a stats script that also reports whether a builder-only env var is visible - the clean-room run does
not see it; an honest replication is REPLICATED, a self-replication INVALID, a wrong number PARTIAL, a changed input
INVALID, a brief edited to leak the value INVALID twice over. Planted 3, caught 3 (case-sensitive self check, full
environment inherited, tolerance widened). No real receipt has been replicated with it yet.

## Provenance
skill-foundry dry run 2026-10-16: "cold-replication: PASSES ALL GATES" (finder top hit reproduce-before-rejudge norm 0.15).
Source: C:\Autotrade\plans\tv_blend_v3_raw\skills\replicate\SKILL.md; deepmine D section 2.

Pairs with reproduce-before-rejudge (rerun the original before swapping a component), second-source,
receipt-report, numbers-pass, subagent-preamble (the brief for the fresh agent).
