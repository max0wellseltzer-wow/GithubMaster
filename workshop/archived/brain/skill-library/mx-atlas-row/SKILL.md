---
name: mx-atlas-row
description: Keep an append-only atlas of mathematical concepts where every row is bound to a plan item, a job and an oracle - add normalises the name (accents, case, possessives, plurals) and refuses a duplicate or near-duplicate, a missing or malformed binding (or one absent from the plan), a missing job and an oracle that names no checking method; check lints the whole atlas. Use this whenever a theorem, bound, transform or other math concept is brought into a plan or code, when Max asks which math the project actually uses and where, and before citing a concept that may already be in the atlas under another spelling.
---
# mx-atlas-row

## The problem
The eager-cray plan's §MX (2026-10-13) was meant to be an atlas of mathematical concepts, each bound to a plan item
and a job with an oracle that can falsify its use; the red line was "a concept is added with no binding or no oracle".
The MX agents were stopped after 72-334 characters (`agents_partial/`) and §MX is NOT STARTED. Without a gate the
same concept enters twice under two spellings ("Newman's lemma", "newmans lemma") and concepts get cited with no job.

## Procedure
1. `add` the concept with `--binding` (an item id or §section), `--job` (what it does there) and `--oracle` (how a wrong
   use would be caught - name the method); pass `--plan` so the binding must exist.
2. On NEAR_DUPLICATE read the named row; reuse it, or `--force-new` when it is genuinely different (the near match is
   recorded in the new row).
3. `check` the atlas after merges; the file is append-only, so corrections are new rows.

## Tool
```
python mx_atlas.py add atlas.jsonl --name "Newman's lemma" --binding K12 --job "certify canon confluence" --oracle "brute-force every critical pair on k <= 6 and compare" --plan THE_ONE_PLAN_2026-10-13.md
  ADDED "Newman's lemma" (norm 'newman lemma') -> K12
python mx_atlas.py check atlas.jsonl --plan THE_ONE_PLAN_2026-10-13.md
python mx_atlas.py --selftest      # 10 PASS lines
```
No atlas exists yet; the tool has run on its selftest atlas only. Exit 0 added / clean, 1 refused / problems,
2 bad arguments.

## Proof
Selftest 10/10. Planted 6, caught 6 (`_work/p_mx.json`: plural folding, near threshold, plan binding, weak oracle,
refused add leaves the file byte-identical, duplicate rows in check).

## Provenance
skill-foundry dry run 2026-10-16: `mx-atlas-row: PASSES ALL GATES (dry run - nothing created)` (top finder hit
convergence-detector norm 0.22). Source [REAL: C:\Autotrade\plans\tv_blend_v3_raw\skills\mx-atlas-row\SKILL.md, §HO.2 MX row].

Pairs with concept-card (the full card for root concepts), textbook-handshake, test-expectation-oracle and
research-integrity.
