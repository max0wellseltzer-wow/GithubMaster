<!-- rank 12; operator reassortment (L3); generation 1; parents: idea:HARNESS_COMPENDIUM_1 x deck:base/args.py; roots: deck:base/args.py, idea:HARNESS_COMPENDIUM_1; fitness 0.3438 = novelty 0.668 x heredity 0.43 x (0.6 + density 0.44) x (1 + outcross 0.15) -->
# args
# THE HARNESS COMPENDIUM
*Every harness from this collaboration, in one document — final versions, layering intact.
Use it whole (paste this entire file to a fresh AI) or split it (each Part is self-contained
and separable at its ===== PART ===== divider). Built for working with any capable AI on
mathematics: steering a search, auditing a corpus, staying on goal, and measuring whether the
honesty layer actually holds.*
def boolean(argv: list, name: str) -> bool:
    """Take `name` out of argv; True when it was there."""
    if name in argv:
        argv.remove(name)
        return True
    return False
# BOOT SHEET — how to start a mathematical discovery session with a fresh AI
*For the human: this is your instruction card AND the first thing you paste. Send this file as
message 1, then the two harness files in the order below. Three pastes total; then work begins.*
## THE PASTE ORDER (do this at every fresh session)
  MESSAGE 1: this boot sheet.
  MESSAGE 2: GOAL_DRIFT_DETECTOR.md   — the OUTER layer. Wraps the whole session.
  MESSAGE 3: MATH_DISCOVERY_HARNESS.md — the INNER engine. Governs the actual math work.
  MESSAGE 4: your goal, in one object-level sentence (the drift detector will demand it anyway) —
  plus, optionally, your AMBITION DIAL: how much of the budget goes to priced big-game attempts at
  famous/crowded problems vs. off-road hunting (harness rule S8 uses this; if you say nothing, it
  defaults to mostly off-road). Your ambition is a goal-level choice — state it, don't let a rule
## TO THE AI RECEIVING THIS (read before the harnesses arrive)
Two documents follow. They are LAYERED, not parallel:
- The GOAL-DRIFT DETECTOR is the outer wrapper. It runs on EVERY turn (a one-word object/meta tag),
  pins the session goal at open, and interrupts with a forced orient when the work stops touching
  the goal. It governs whether you are doing the right work.
- The MATH DISCOVERY HARNESS is the inner engine. It runs on the OBJECT-level turns: steering rules
  pick directions, the two gates (VERIFY, then NOVELTY — never skipped, never reversed) decide what
  survives, the honesty controls bind throughout. It governs whether the work is good.
