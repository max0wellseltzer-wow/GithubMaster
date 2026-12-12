---
name: Pen Claim Gate
purpose: max-rules
when: Never chain a pen claim to writes with ';' - gate every landing on the claim's exit code
source: C:/Autotrade/claude_components/memory/pen-claim-gate.md
---
---
name: pen-claim-gate
description: "Never chain a pen claim to writes with ';' - gate every landing on the claim's exit code"
metadata:
  node_type: memory
  type: feedback
  originSessionId: bc622bd0-4d25-41f5-857e-5bad6a8a3da9
  modified: 2026-10-20T17:24:05.499Z
---

**SUPERSEDED 2026-10-19: Max removed the process rules, the pen workflow among them (root CLAUDE.md: "The earlier
process rules (design rules v3, the pen workflow, proof gates, protocols) no longer bind"). Sessions now coordinate
landings directly (SendMessage) and fetch/rebase before pushing main. The text below is history.**

**CORRECTION 2026-10-13: the pen is ACTIVE, not dropped.** A 2026-10-10 note claimed D72 dropped it, but as of
2026-10-12/13 the pen (D44 one-writer) is in heavy use again across all sessions — `python -m tv_core.writer
claim/release/status`, merge waves land behind it. Treat it as live; verify the writer before any claim recommendation.

On 2026-10-07 a session ran `python -m tv_core.writer claim ...; ... land.py ...` in one PowerShell
line. The claim failed (another session had just taken the pen), `;` kept going, and land.py
cherry-picked a commit into live tv-harvest without the pen - a D44 one-writer breach.

**Why:** PowerShell's `;` runs the next command even after a failure, and a failed `python -m`
does not stop the line. The pen is contended by three sessions plus clones, so it can change hands
between a status check and a claim.

**How to apply:** claim alone first, then write only behind `if ($LASTEXITCODE -eq 0) { ... }`, or
re-check `python -m tv_core.writer status` names this session before any write. Never put the claim
and the writes on one `;` chain. Land clone commits with the antibody built for this slip (tv-core d4862ce):
`python -m tv_core.land land <live_repo> <clone_repo> --holder "<exact pen label>" [--dry-run]` - it refuses
unless the pen is held by that exact label and re-checks before every pick. Keep the claim id the
claim prints; end a window in D57's order: `writer release <claim id>` -> `state_packet` -> `closure`
(the packet fingerprints the pen, so releasing after regenerating leaves it STALE).

**NEVER force-release on a dead pid (learned 2026-10-13, the hard way).** `writer status` shows a `pid`/`host` for a
one-shot CLI claim but also says "process liveness not meaningful" — because the `writer claim` PROCESS exits
immediately; the claim lives in the chain, not in a running process. So a missing pid (tasklist/ps shows it gone) is
NOT evidence of a stale claim. On 2026-10-13 I force-released a pen held ~2h thinking pid-death = stale; it was a live
session mid-landing a 47-min check. No harm (nothing written in the gap, peer re-claimed) but it was wrong. Rule: a long
hold is usually a long landing. Before `release --force --by ...` on someone else's claim, ASK the holder/coordinator on
the cross-session channel (SendMessage) and wait — force-release is a last resort after they confirm dead, never a
unilateral call off a pid check. Related: [[working-with-max]],
[[run-in-powershell]], [[third-session-role]].
