type: result (what building GithubMaster costs: the transcripts of the session that builds it)
status: done for the four items; $0 paid; one bug fixed in budget.bill; atlas written
branch: w-selfbill (worktree /home/user/GithubMaster/.claude/worktrees/w-selfbill)

# 31: what building this costs

**GOAL ANCHOR:** "Cut a long multi-session project's billed tokens by more than 50% against bare, with answers still right, proven 5 v 5."

## Snapshot (every number here is from this)
The live transcript was copied first: `~/.claude/projects/-home-user/c10f0e1d-6eb8-5aad-a9ce-16bd98cb684c.jsonl` and its
`subagents/` folder, at 2026-11-28 13:47:58 UTC: 1,142 lines, 177 lead requests (all `claude-fable-5-2`), 14 helper
transcripts with 363 requests (283 haiku-5-5, 57 fable-5-2, 23 opus-5-5). The same folder had grown to 1,217 lines and
more helper requests by 13:56 UTC: a live session moves under any reader (see the finding below). Scripts: `scratchpad/w31/`.

## Results table
| Item | Result | Number | Kind |
|---|---|---|---|
| 1 bill | whole session at table prices | $63.66 (lead $48.27, helpers $15.38, helpers 24%) | RESULT (computed from the file) |
| 1 bill | by kind, all requests | output $19.19 (30%), cache read $18.27 (29%), cache write 1h $19.89 (31%), write 5m $6.31 (10%), fresh input $0.00 | RESULT |
| 1 bill | context past 200k / 400k / 600k (lead spend from that request on) | 92% / 71% / 40% of the lead's $48.27 | RESULT |
| 1 bill | fresh sessions cut at 200k, 5k handoff each (lead only) | $36.17: -25% on the lead, -19% on the whole session (5 cuts, 6 sessions) | ESTIMATE (model below) |
| 2 breaks | requests that broke the cache | 1 (request 157): $9.28 of excess | RESULT |
| 3 helpers | 5 of 14 helpers returned a report into the lead's context | helper cost $0.05 to $5.85; $/returned token $0.00002 (haiku) to $0.00121 (fable) | RESULT for the file; ESTIMATE for the carry |
| 4 atlas | `workshop/maps/ATLAS.html`, `workshop/bench/atlasGHM.py` | 111 kit pieces: 65 receipt (in a stack STACKS.md marks holding), 46 never run, 0 costs | RESULT |
| fix | `budget.bill` read a stale running total | bill said $48.57, requests summed to $63.66 | BUG, FIXED with selftest |

## Item 1: where the money went
Lead $48.27, helpers $15.38, total $63.66 (table: `claude-fable-5-2` 8 in / 40 out / 0.20 read / 16 write-1h per million;
haiku 0.10 / 0.50 / 0.01, with its tier over 100k; opus-5-5 4 / 20 / 0.20). Re-reading the context (cache read, $18.27)
and new work (output, $19.19) cost about the same; writing new context into the cache ($26.20, 41%) is the largest line.
Tenths by request order (54 requests each, lead and helpers together):

| tenth | period (UTC) | lead $ | helper $ | read $ | write $ | output $ | lead prompt max |
|---|---|---|---|---|---|---|---|
| 1 | 11-24 08:34 to 08:49 | 8.56 | 1.62 | 2.12 | 4.46 | 3.61 | 280k |
| 2 | 11-24 08:49 to 09:05 | 8.01 | 3.72 | 3.00 | 4.13 | 4.60 | 426k |
| 3 | 11-24 09:05 to 09:27 | 8.68 | 3.25 | 4.12 | 3.37 | 4.45 | 540k |
| 4 | 11-24 09:27 to 09:37 | 6.01 | 3.22 | 3.46 | 2.35 | 3.42 | 626k |
| 5 | 11-24 09:38 to 11-28 13:37 | 14.50 | 0.26 | 3.05 | 10.37 | 1.35 | 686k |
| 6 | 11-28 13:37 to 13:45 | 2.11 | 1.43 | 1.40 | 0.97 | 1.17 | 708k |
| 7 | 13:45 | 0.41 | 0.09 | 0.20 | 0.26 | 0.05 | 723k |
| 8 to 10 | 13:45 to 13:47 | 0.00 | 1.78 | 0.93 | 0.29 | 0.56 | (helpers only) |

Wall-clock tenths are no use: 225 requests fall in the first tenth of the time span and 315 in the last, because the
session paused for 4.2 days (request 157). The tenths above are by request order.
Context: the lead's prompt started at 72,366 tokens and peaked at 723,467. Its spend from the first request at or over
200k (request 17) is $44.21 (92%); from 400k (request 73) $34.03 (71%); from 600k (request 141) $19.07 (40%).

**Fresh-session estimate (item 1, the sum asked).** Model used, stated plainly: the lead's requests are priced at the
`claude-fable-5-2` rows (its own model; no model switch). A fresh session starts with the lead's first-request base
(72,366 tokens, written at the 1-hour rate, since a fresh session reads nothing it has not written) plus a 5,000-token
handoff. The old session pays the handoff as output (5,000 at $40 per million) and a read of its prompt. In the fresh
session each request reads the prefix it has and writes its new tokens, as the original did. Assumptions: no file is
re-read after a cut; the handoff carries what matters; the 4-day pause is paid in both (its cold rewrite is kept).
Results: cut at 200k, 5 cuts, lead $36.17 (-25%); cut at 400k, 2 cuts, $39.41 (-18%); cut at 600k, 1 cut, $37.82 (-22%).
Sensitivity: if a fresh session's start reads the 65k base from a warm prefix (the first request here did, and helper
starts read 52,819 of 64k from one), the 200k cut falls to $31.02 (-36% on the lead). The cut only pays when the context
is long; the 200k cut is the one that wins here.

## Item 2: the cache-break detective
Rule: a request that read back under half of the prompt before it, on the same model, at 2,000 tokens or more (bill.py),
plus every request whose cache write is over 30% of its prompt. Lead: 177 requests, 1 break, 0 over-30% writes other than
it. Helpers: 2 requests over 30% write, neither a break (the read held).

| cause (what came just before) | count | dollars |
|---|---|---|
| pause past the 1-hour cache life: 5,990 minutes (4.2 days) before request 157, with a `deferred_tools_delta` (tool list change) and a new `date` attachment in the same request | 1 | $9.28 of excess (writes 587,745 tokens at $16 per million; held it would have been $0.17) |
| model change | 0 (the one `model` attachment is line 24, the session's first) | 0 |
| compaction | 0 (no compact boundary in this file) | 0 |
| helper returning into the lead | 0 breaks among the 14 returns | 0 |
| tool list change alone | 0 (always with the pause above) | 0 |
| helper: large new content (a 44k write, a `command_permissions` attachment, read held) | 1 | $0.71 (fable helper, request 7) |
| helper: large new content (34k write, `total_tokens_reminder`, read held) | 1 | $0.01 (haiku helper, request 8) |

Which cause costs most: the 4-day pause, $9.28. Avoidable by a piece that exists: `budget.fresh` / `cache.handoff` (a
fresh start with a handoff written when the pause is known; the same resume would have cost about $1.2 in a fresh
session of 77k tokens, the arithmetic of item 1). Not avoidable by a piece that exists: the tool list change at the same
request (`tools.lean` shortens the list but does not pin it across a resume; the ticket for a pinned list, `cache.same`,
is OPEN). The 1-hour cache life itself is the platform's.

## Item 3: the helper receipt
14 helpers. Per returned report, from the transcripts (report tokens = characters / 4, an estimate; read tokens = the
helper's tool-result characters / 4): "carry" is the report's tokens times (2x write + 0.2 read x the lead's remaining
requests after the report arrived), at the lead's fable rows. "Lead holds the reads" is the same formula on the tokens
the helper read, for the lead's requests after the helper launched (what the lead would pay to read them itself).

| helper | model | helper $ | read tokens | report tokens | $ per returned token | carry $ | helper + carry $ | lead holds the reads $ | verdict |
|---|---|---|---|---|---|---|---|---|---|
| a78b | fable | 2.527 | 17,842 | 3,521 | 0.000718 | 0.138 | 2.665 | 0.782 | lead cheaper |
| a642 | fable | 3.388 | 23,148 | 3,970 | 0.000853 | 0.131 | 3.519 | 0.847 | lead cheaper |
| a5b5 | fable | 5.853 | 42,010 | 4,821 | 0.001214 | 0.113 | 5.966 | 1.227 | lead cheaper |
| ae07 | haiku | 0.051 | 47,185 | 2,445 | 0.000021 | 0.058 | 0.109 | 1.161 | helper cheaper |
| a97e | opus | 1.221 | 33,258 | 1,961 | 0.000623 | 0.033 | 1.254 | 0.572 | lead cheaper |

The other nine helpers have no report in this transcript (they launched at the very end; their reports had not come back
when the file was read). Their cost: haiku $0.05 to $0.70 each (11 to 64 requests), except a45597 (64 requests, $0.70).
Why a fable helper is dear: each start writes its 64k base at the fable write rate, $1.03 cold; the haiku helpers
start on the same 64k base for $0.01 at the haiku rate, which is why the cheap-model helper is the only one that
beats the lead. Answer: a helper is cheaper than the lead reading the same material only when it runs a cheap model on
a large read and returns a small report. The fable helpers were 3 to 5 times dearer than the lead's own reading here (the opus one 2 times).
Estimate, not measurement: the chars-per-token rule, and one session.

## Item 4: the atlas
`workshop/bench/atlasGHM.py` writes `workshop/maps/ATLAS.html` (49 KB, inline CSS and SVG, no script, font or image,
light and dark, phone width). Sections: the five kit groups with their pieces (colour = standing); the presets to use and
what each holds, with the measured row of the same name; the best measured results (arm against bare on the same sheet
and model, 3 runs a side or more, every run right, void sheets out); what is not proven (from TESTS.md). Each section
names its file; the page names the files with line counts and short sha256, and the generation time.
Standing rule (on the page): costs = its arm's median is above bare's on the same sheet; receipt = a measured saving, or
the piece is in a stack that STACKS.md's "proven and measured" table marks as holding; never run = anything else (a
piece whose arm has rows but no bare on its sheet is marked a lead).
Result: 0 pieces cost on a same-sheet comparison. The 13 measured pieces (reads.*, trim.*, budget.fresh, packet.*,
compact.indra, memory.recipes) have rows only on sheet `x-stacks long-cloud-exam.toml`, which has no bare on its key, so
they are leads. The COSTS verdicts in 17 and 22-cards (reads.fence, reads.once) rest on the void sheet b3d04fd9397b.
Selftest: a made-up repo; every kit piece once in its own group; a start kept out; a void sheet never a result; a
measured preset; no external asset. Mutations, six in two rounds, each failed the selftest: void sheet kept; costs shown as
receipt; test group dropped (round 1); stack receipts dropped (round 2).

## Fix: budget.bill read a stale running total
`read()` took the last `cost-state` (the running total) as the session's total and subtracted every request from it.
On this live session the last `cost-state` is 178 lines before the last request. Its "unseen" went negative (read
-46.6M on the snapshot) and `priced()` subtracted $15.09: the bill said $48.57 where its requests sum to $63.66.
Fix (`bill.py`): the running total counts only when it is written after the last request; a total that holds fewer
tokens than the requests is not used either; the report says "running total not used". Selftest case added in
`install.py` (an early total: not used, dollars equal the requests', named in the report). Mutations: no positional
check, no check at all, no report line: each failed. Selftest of budget.bill: OK. Other tools: usageGHM and cache.probe
agree with bill on the snapshot (177 lead calls, 363 helper calls, 44.0M helper tokens; cache.probe read the same request 1).

## Findings about the transcripts themselves
- A live session moves: the lead file grew from 1,142 to 1,217 lines, and the helper requests from 247 (the first count) to 363 (the snapshot), in about 20 minutes. Any figure
  must cite its snapshot time. usageGHM run on the live folder gave 186 calls and 109.9M helper tokens for the same session.
- The brief said the largest transcript is over 10 MB: the main file is 5.1 MB; with its `subagents/` folder it is 12.7 MB.
- Helper starts: 64k tokens each. Fable helpers pay the write at $16 per million: $1.03 per start.

## Bins
SAVES-NEW 0 / SAVES-KNOWN 0 / COSTS 1 (fable helpers, 3 to 5 times the lead's own reading) / UNMEASURABLE-AS-STATED 1
(the COSTS verdicts of reads.fence and reads.once: they rest on the void sheet) / OPEN 2: the fresh-session cut (estimated
-25% on the lead; the decider is the paid 5 v 5 below; `budget.fresh` is the piece that would run it), and `cache.same`
(the one break had a tool-list change in it, not separable). Decider met for `budget.helpers`: five helpers priced beside
the lead (a receipt for the file, not a 5 v 5).

## Weakest point
The fresh-session number is a model over one session's requests, not a run: it prices what a fresh session would have
cost, and assumes no file is read again after a cut. A session that re-reads files after each cut could erase the saving.

## Next decider
A paid 5 v 5 (not run here: $0 cap): the same long task, once in one session and once cut at 200k with a 5,000-token
handoff, on fable, priced by bill.py. It can kill the 25%.

## Re-check, 2026-11-30

This ticket was written on 2026-11-28 against the master of that day. The work was then ported onto a master that had changed a great deal (206 pieces against 128, other presets, a longer usage file). A second pass re-ran the free commands behind this ticket's claims on the ported branch, and a skeptic re-ran each mismatch before it was kept. Where a line below and the text above disagree, the line below is the later reading. Unless a line says FIXED, nothing above was edited.

- Claim: The 13 measured pieces (reads.*, trim.*, budget.fresh, packet.*, compact.indra, memory.recipes) have rows only on sheet x-stacks long-cloud-exam.toml, so they are leads
  Later reading: Replace 'have rows only on sheet x-stacks long-cloud-exam.toml' with a per-piece sheet list: x-stacks for budget.fresh, packet.delta, compact.indra, memory.recipes, trim.diff and most reads.*; void b3d04 and c8fc for reads.*; long-exam 65a30be80a6f for trim.pointer and reads.once; two-session-carry and resume-exam for packet.state.
- Claim: workshop/maps/ATLAS.html (49 KB, inline CSS and SVG)
  Later reading: Change '49 KB' to '52,661 bytes (51 KiB)'.
- Claim: the largest transcript is over 10 MB: the main file is 5.1 MB; with its subagents/ folder it is 12.7 MB
  Later reading: Change to 'with its subagents/ folder it is 15.9 MB at the 13:47 UTC snapshot (subagents 10.75 MB)'.

