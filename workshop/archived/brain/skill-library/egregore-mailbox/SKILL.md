---
name: egregore-mailbox
description: Turn many sessions' mailbox posts into a graded collective belief per claim - posts as JSONL or a text export with FROM lines and "CLAIM key SUPPORTS or REFUTES [grade]" lines, a session's LATEST post replaces its earlier ones (a change of mind, not a second vote), sessions citing the SAME source count as one voice, weights REAL 1 / numeric as given / IMAGINED 0.2 / FABRICATED 0, belief = sigmoid of the weighted stance sum, labelled BELIEVED, DOUBTED, CONTESTED (both sides carry real weight) or OPEN, plus ECHO when more sessions spoke than independent sources. Use this whenever Max asks what the sessions collectively believe, whether a finding on issue 41 is settled or contested, before acting on a claim several Claudes repeated, or when cloud and PC sessions disagree. Pairs with mailbox-post, source-labels, second-source and calibration-check.
---

# egregore-mailbox

Catalogue name: `egregore-mailbox` (#64 / #83 superorganism-fleet; #61 in the 2026-10-13 doc: "it already half-exists; grading is the missing half").

## The problem

CATALOG_JUDGED.md row 64/83 (2026-10-16) is PARTIAL. mailbox-post sends findings to issue #41 and session-roster lists who is running, but nothing adds the posts up. When three sessions repost one blog number, it reads like three confirmations. When a session revises its view, the old post still counts. The lane verdicts of 2026-10-13 (PM calibrated with no bias, reversion cost-killed, trend replicates on crypto) were spread across posts from several sessions, so "what do we believe now?" had to be rebuilt by hand.

## Procedure

1. Export the posts. Use JSONL `{"session","claim","stance","grade","source","ts"}`, or a text dump where each post is separated by `---` and has a `FROM: <session>` line and lines like `CLAIM pm-calibrated: SUPPORTS [REAL: spine 10-13]`.
2. Run the tool. Read CONTESTED and ECHO first: those are where the collective belief is weakest.
3. Before acting on a BELIEVED claim, check that its voices are independent (the voices count).

## Tool

```
python egregore.py posts.jsonl|mailbox.txt [--unit 1.0] [--json]
python egregore.py --selftest
```
Output: `0.953 BELIEVED  trend-crypto  +3.0 -0.0 (3 sessions, 3 independent voices)` and `0.731 OPEN ECHO  echo  +1.0 -0.0 (3 sessions, 1 independent voices)`.

Selftest: 8 checks (3 REAL supports BELIEVED, the latest post replaces earlier ones, one source is one voice with ECHO, CONTESTED at p 0.5, FABRICATED weightless, text export parse, text weights 1 + 0.6, JSONL load). **Planted 1, caught 1.** Letting the first post win instead of the latest failed the change-of-mind check.

## Limits

Stance is binary. The weights and the log-odds unit are judgement calls. The tool does not fetch from GitHub; export the posts first (gh issue view 41 --comments).

Pairs with mailbox-post, source-labels, second-source and calibration-check.

## Provenance

`skill-foundry dry run 2026-10-16: egregore-mailbox: PASSES ALL GATES`. Finder top hit: mailbox-post, norm 0.23.
