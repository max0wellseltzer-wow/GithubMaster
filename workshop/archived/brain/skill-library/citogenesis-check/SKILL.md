---
name: citogenesis-check
description: Walk a claim citation graph (JSONL or "claim <- cite, cite" lines) down to primary evidence - nodes marked primary or cited files that exist, such as receipts and logs - and report for every claim its hop count to the nearest primary, GROUNDED, SINGLE-SOURCE (everything rests on one item), UNGROUNDED, or CIRCULAR when its support only runs into a loop of claims citing each other (citogenesis), plus dangling cites that point at nothing. Use this whenever a report, memory file, mailbox thread or decision brief cites other notes, when Max asks "where does this number actually come from?", "is anyone citing a real run?", "did we just quote ourselves?", when a fact has passed through several sessions, and before a claim is promoted to a rule. Pairs with claim-status-labels and source-labels.
---
# citogenesis-check

## The pitch [IMAGINED]
Citogenesis (the term is from an xkcd strip about Wikipedia): a site states an unsourced fact, a newspaper repeats
it, the site then cites the newspaper. Every link is sourced and nothing touches the world. Concurrent sessions
writing memory files, mailbox posts and briefs that cite each other can build the same loop.

## The mechanism [REAL]
A directed graph from claims to what they cite; primaries are leaves that are evidence (existing files under
`--base`, nodes marked primary, URLs only with `--urls-primary`). Breadth-first search from each claim gives the
shortest hop count to a primary and the set of primaries it rests on; Tarjan's strongly connected components (run
iteratively, so a 3000-deep chain is fine) mark citation loops; a claim with no route to evidence is CIRCULAR when
its support touches a loop, else UNGROUNDED. Closest live skills: ouroboros finds cycles in a dependency graph but
not distance to evidence; source-labels and claim-status-labels check a claim's own label, not where its chain of
citations ends. Where it applies here: facts travel between concurrent sessions through the mailbox (GitHub issue
#41), handoff packs and memory files; how often such a chain ends in a loop is not measured yet [IMAGINED].

## Procedure
1. Write one line per claim: `id <- cite, cite` (or JSONL with `cites`). Cite receipts by path relative to `--base`.
2. Run. CIRCULAR -> the claims hold each other up; find a run or drop them. UNGROUNDED -> the chain ends at a
   missing file or an unaccepted URL (see `dangling`). SINGLE-SOURCE -> fine, but one bad receipt sinks everything
   above it; consider a second source.
3. Use the hop count as a decay signal: a number 4 hops from its run deserves a re-run (peer-verify) before reuse.

## The tool
```
python cito.py claims.txt          # real output on the example graph
memo                         CIRCULAR       hops -    primaries -
post                         CIRCULAR       hops -    primaries -
rumour                       UNGROUNDED     hops -    primaries - dangling: gone.json
note                         SINGLE-SOURCE  hops 1    primaries run1.json
summary                      GROUNDED       hops 1    primaries run1.json, run2.json
headline                     SINGLE-SOURCE  hops 2    primaries run1.json
3/6 claims reach primary evidence
python cito.py claims.jsonl --base C:\Autotrade --urls-primary
python cito.py --selftest
```
Exit 1 when any claim is CIRCULAR or UNGROUNDED.

## Proof
Selftest 12/12: single-source at 1 hop, a 2-hop route beside a loop branch, a two-claim loop CIRCULAR, two primaries
GROUNDED, a missing file and a URL UNGROUNDED with a dangling cite, URLs with the flag, a primary node at 1 and 0 hops,
self-citation CIRCULAR, JSONL input, the shortest route wins over a longer one found first, a 3000-long chain.
Planted 6, caught 6 (self-loops ignored, CIRCULAR merged into UNGROUNDED, SINGLE-SOURCE test inverted, leaf hop not
counted, URLs always primary, depth-first instead of breadth-first order).

## Pairs with
claim-status-labels, source-labels, mimicry-trust-guard (sentences with no pointer at all), ouroboros (cycles in
plans and code), peer-verify, receipt-vault.

## Provenance
- skill-foundry dry run 2026-10-16: `citogenesis-check: PASSES ALL GATES` (finder top hit retire-a-rule norm 0.21 vs 0.6; metaphor BUILD; no collision).
- OUT THERE extra (encyclopedia sourcing folklore and graph theory), built for the N2 claims group.
