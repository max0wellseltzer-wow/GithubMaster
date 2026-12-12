---
name: plan-conventions
description: "How the Autotrade plan is sorted, formatted, proved and changed (set with Max 2026-10-18) - read before touching plans/PLANactive.md or ordering any work"
metadata:
  node_type: memory
  type: project
  originSessionId: beadd1d3-e149-402e-8551-b6ae4c7311b2
  modified: 2026-10-19T22:59:12.327Z
---

The sorting formats and preferences Max asked every new instance to keep (2026-10-18: "make sure you can remember
your sorting formats and prefrences ... if we start a new Claude code instance").

**Two files, one plan.** Root `PLAN.md` = the one-screen map (goal, phases 0-9, how projects and Claude sessions
work together, change control with an "enforced by" column, routines). `plans/PLANactive.md` = the only build spec
(§0-§25; §25 is the executor's manual: rules, conventions, exact commands, pre-registration, cards, the forward run,
free live price sources). `plans/plan_appendix/` (large tables copied verbatim) is part of the plan. Copies
elsewhere (cloud branches, plans/Importantformax/) are not the plan. Max (2026-10-18): the plan may depend only on
what is in the plan; every other file it names is provenance (`python plans/outside_check.py` proves it).

**Sorting work.**
- Every card belongs to exactly one phase (§0 table). Re-tag rule (Max's choice): a card that protects the truth of
  the first CONFIRM result is phase 3 even if it lives in tv-blend.
- Phase 3 order = §14 Block B (the O-items O1-O5 -> GT44, GT34, GT03+GT04, GT46, GT37) then Block C.
- Phase 6 order is computed, never typed: `python plans/card_audit.py --waves` -> waves 6a, 6b, ... by dependency
  (Kahn layers), and inside a wave by class TRUST > SAFETY > CONTRACT > CRAFT > SPEED > RESEARCH, then card number.
- A phase-3 card that names a later card says what it does until that card lands.
- Within any list Max sends: one ledger row per item, in his order, with a prefix (X §20, R §21, E §22, I §23),
  proved by `xa_cover.py <source> plans/PLANactive.md <prefix>`; "trim the fat" = a duplicate points to the existing
  row/card instead of a new card.

**Card format.** `### GTnnn: title` then `- repo:` (· class · cost · depends · phase), `- files:`/`- change:`,
`- red tests:` (or `- check:`), `- plants:`, `- done when:`. §0 card defaults fill a missing done-when or plants;
repo shorthands harness/blend/screener/lens/forge/core = tv-tests/tv-blend/tv-screener/tv-lens/tv-forge/tv-core.

**SUGGESTED, NOT REQUIRED (Max 2026-10-19: "always suggest but do not require the proof gates"; see
[[proof-gates-suggest-only]]). Offer these, report what they print, never block a push on them.**
**Proofs (formerly "before landing", all five).** `python plans/plan_proof.py` (PLAN_PROVEN), `python plans/card_audit.py`
(INCONSISTENCIES 0), xa_cover for each of Max's lists (COVERED), `python plans/outside_check.py` (SELF_CONTAINED),
`python plans/plan_proof.py --phases`. Then the real test: a fresh agent given ONLY the plan and the code walks
Block 0 and the first items; zero blockers or it is not done (the self-checks missed 5 blockers on 2026-10-18).
Numbers carry a tag on their own line: (confirmed) (D166 confirmed all former "proposed"), (choice), (from X),
(measured ...). Status words need a sha or receipt (FOUND = located, not run; MET only with a run's sha).

**Max's texts.** Pastes are saved verbatim by script as plans/MAX_<TOPIC>_<date>.md with their sha256; prompts are
archived in MAX_PROMPTS_<date>*.md; quotes in the plan must match his words exactly.

**How Max wants it done.** Small waves, each committed and proven on its own, landed by `tv_core.land` under the pen,
pushed after checks, announced on #41. "Don't start the plan" means perfect the plan only. Report where the plan
lives at the end. "Use /skills" means run SKILL Maestro ([[skill-maestro]]). Honest numbers over flattering ones:
say when a gain did not hold on untouched data.

**Why:** Max wants a new instance to pick up exactly where this one left off without re-deriving the formats.
**How to apply:** read this, then the plan preface, before editing or ordering anything. Related: [[no-silent-limits-in-goals]],
[[search-submodules-too]], [[archive-max-prompts]], [[pen-claim-gate]].

**State 2026-10-19 (end of build session beadd1d3):** process rules removed by Max (root CLAUDE.md keeps only the
three money/terms limits). Cards are outcome + tests form; phase 3 is §26 and EVERY §26 card plus Block B O1-O5 is
built, checked and pushed (root main 276b660; #41 comment 6265818065 lists shas and receipts). Impostor lab: §23 +
§27 (J001-J100, GT180-GT183 are phase 6). Phase 3's exit now waits only on Max: EXPLORE/CONFIRM hypotheses, being the
confirmer, re-creating tv-forward-1h for config/forward_gemini.toml, the anchor code, Coinbase, numpy pin.
