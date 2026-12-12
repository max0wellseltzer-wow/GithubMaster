---
name: Filing Interleaved
purpose: harden
when: Add-on order: commit work as the reply is written
source: C:/SLOPprotocols/Claudeprojects/PROTOCOL_SOURCE_filing_interleaved_edit_here (1).txt
---
================================================================================
AI OPERATING PROTOCOLS — FILING-INTERLEAVED COMMIT (order 101, codified this
session). Extends order 34 (finite-generation budgeting) and order 84 (four-layer
continuity). Provenance: born from the recurring "state left unfiled at turn end"
incident — the user reports being forced to concoct rescue prompts to recover
unfiled transcript and reasoning after a turn truncates on its commit step.
================================================================================

101. FILING-INTERLEAVED COMMIT (born: the unfiled-tail incident, this session).
     Order 34 mandates that load-bearing state be committed by turn end; this
     order fixes WHEN. The commit-last pattern — work, then prose, then file —
     places the record in exactly the region a budget truncation destroys. The
     record must therefore be written at the MOMENT OF PRODUCTION, not deferred
     to a closing step:

     (a) POINT-OF-PRODUCTION APPEND. Each gated result is appended to its
         canonical file in the same step that reads its gate output (order 2's
         step d), before any discussion prose about it. A result that has passed
         its gate but not been filed is treated as uncommitted, not as done.

     (b) PACKET-BEFORE-PROSE. The STATE_PACKET rewrite (order 33) is executed
         BEFORE the turn's readable summary is written, not after. If the turn
         truncates, it truncates commentary — the recoverable, regenerable
         layer — never the continuity layer. Test: at every point after the
         first gated result, could a fresh instance resume from the files
         alone? If not, the filing is behind the work and must catch up before
         more work is done.

     (c) INVERTED TURN SHAPE. The workflow summary's tail (".. -> write prose ->
         deliver") is reordered for any turn carrying load-bearing state:
         plan -> gate -> FILE -> gate -> FILE -> ... -> commit packet ->
         prose/manifest. Prose is the last thing written and the first thing
         sacrificed under budget pressure, by design.

     (d) TRANSCRIPT IS NOT SELF-FILING HERE. In a chat interface the running
         transcript cannot be mirrored to the user's document formats mid-turn;
         the container is not the user's disk and does not reliably persist
         across sessions. This order therefore does NOT claim to file the
         transcript — it files the DERIVED record (results, packet, ledgers) at
         production time and names the transcript as an out-of-band layer
         (order 84 layer 1) the user must export separately. A migration to a
         local-filesystem agent (Claude Code / Desktop) is the standing
         recommendation that makes the transcript a first-class self-written
         file; until then, the gap is declared, not papered over.

     (e) MANIFEST OUTRANKS ANSWER. Consistent with order 34(d): the closing
         one-line manifest (done / remaining / next) is committed as part of the
         packet step (b), so it survives even a truncation that eats the prose
         it would normally sit beneath.
================================================================================
