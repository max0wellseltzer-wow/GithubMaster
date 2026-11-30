---
name: peer-verify
description: Before acting on another session's report, re-derive its numbers and its "tests green" from commands - extract every sentence of the peer post that carries a number or a pass/green word into a claims file, attach to each the command that would reproduce it and an expectation (exit code, regex, key=value within a tolerance, exact pytest pass count with no failures), rerun them and mark each claim VERIFIED, CONTRADICTED (showing what the rerun printed), UNRUNNABLE or UNBACKED, with an overall ACT or HOLD. Use this whenever a peer, cloud or subagent session hands over numbers, "all tests pass", "N passed", a Sharpe or a count that Max or the next step will rely on, on "verify the peer", "is that true?", "check their numbers", and before landing work on the strength of someone else's green. Pairs with landing-inbox and doubt-mind.
---
# peer-verify

Catalogue name: `peer-verify` (row 131 of CATALOG_JUDGED.md; SKILLS_FROM_THIS_SESSION.md, "Re-verify a peer
session's claim before acting").

## The problem
Concurrent sessions hand each other numbers all day. The handoff plan section HO.1 ("peer claim") in the tv_blend_v3
session named the habit: re-verify before acting. The 2026-10-16 judgement found landing-inbox checks only
branch@sha, scope and decision-id claims, never a peer's numbers or "tests green". doubt-mind states the habit but
has no tool. A green that was never rerun travels from session to session until something lands on it.

## Procedure
1. `extract` the peer post: each sentence with a number or pass/green word becomes a claim line with an empty
   command. Delete lines that are not claims; split lines that carry two numbers.
2. For each claim fill `label :: command :: expectation`. Expectations: `rc=0`, `re:REGEX`, `num:key=value`,
   `num:key=value~tol`, `pytest:N` (exactly N passed, none failed or errored).
3. `verify`. ACT only when every claim is VERIFIED. A CONTRADICTED claim: reply to the peer with the rerun line.
   UNBACKED: the claim has no command; treat it as hearsay. UNRUNNABLE: the command itself is wrong or missing.
4. Keep the claims file with the receipt; it is the proof of what was checked.

## The tool (example output is illustrative, not a recorded run)
```
python peer_verify.py extract peer_post.txt > claims.txt
python peer_verify.py verify claims.txt
c1         VERIFIED      expected num:sharpe=0.82~0.005; rerun shows sharpe=0.8213
c2         CONTRADICTED  expected pytest:141; rerun shows 140 passed, 1 failed
c3         UNBACKED      no command or expectation - the claim cannot be re-derived
VERIFIED 1/3 -> HOLD
python peer_verify.py --selftest
```
Commands run through the shell; they are the peer's own commands, so read them before running.

## Proof
Selftest 11/11: equal number, wrong number, number inside a stated tolerance, exact pytest count, off-by-one counts
either way, rc=1 sold as green, a claim with no command, a regex, "3 passed, 1 failed" sold as 3 passed, extract keeps
only claim sentences, a missing command is UNRUNNABLE not CONTRADICTED.
Planted 5, caught 5 (failures ignored, tolerance widened to 1.0, UNBACKED turned VERIFIED, exit code ignored,
pass count compared with >=).

## Pairs with
landing-inbox (branch and decision claims), doubt-mind, fugue-verifier (two independent routes to one number),
reproduce-before-rejudge, lot-acceptance (how many of a long list to rerun), mimicry-trust-guard.

## Provenance
- skill-foundry dry run 2026-10-16: `peer-verify: PASSES ALL GATES` (metaphor BUILD; no collision).
- Source: CATALOG_JUDGED.md row 131 (PARTIAL: landing-inbox); C:/Autotrade/plans/tv_blend_v3_raw/SKILLS_FROM_THIS_SESSION.md line 27.
