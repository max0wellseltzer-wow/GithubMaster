<!-- copied 2026-11-25 from brain protocols/harnesses/stay-on-goal/goal-drift-detector.md (origin/main 5d134a0) for ticket 22; the brain copy is the source -->
---
name: Goal-Drift Detector
purpose: stay-on-goal
when: Long sessions: asks each turn whether this is still the right work
source: C:/SLOPprotocols/Protocols2/GOAL_DRIFT_DETECTOR (2).md
---
# THE GOAL-DRIFT DETECTOR
*A portable check that wraps around any long AI collaboration and answers one question every few
turns: is the work still serving the stated goal, or has the method quietly eaten the goal? Paste
it in at session start, ALONGSIDE whatever task-level harness you use. This is a LAYER ABOVE the
task: your other harnesses govern whether the work is good; this governs whether it is the right
work at all. Built from a real case where a stated goal (publishable mathematics) was displaced by
a dozen turns of building machinery ABOUT the goal, unnoticed until the human asked "what is our
goal?" three-quarters of the way in.*

---

## WHERE THIS RUNS (relative to your other harnesses)
This is the OUTER layer. Sequence per session:
  1. SESSION OPEN  -> run Section 1 (pin the goal). Do this BEFORE any task harness boots.
  2. EACH TURN     -> run Section 2 (tag the turn object/meta). Runs alongside the task harness,
                      which operates INSIDE this wrapper on the object-level turns.
  3. EVERY N TURNS -> run Section 3 (the drift alarm) if triggered. Interrupts the task.
  4. PERIODICALLY  -> run Section 4 (the one-real-thing test).
  5. SESSION CLOSE -> run Section 5 (the honest ledger).
Your discovery/verification/other harness is the ENGINE; this is the steering-wheel-and-map. Never
let the engine run without the map, on any collaboration long enough to drift (roughly: more than a
few turns, or any session that spans a break).

## 0. THE ONE FAILURE MODE THIS DETECTOR EXISTS TO STOP
GOAL DISPLACEMENT: an AI (and its human) elaborating the METHOD — scaffolding, meta-analysis,
protocols about the work — while the actual OBJECTIVE sits untouched, because meta-work is easier,
feels productive, and produces a steady stream of artifacts that LOOK like progress. Drift is
almost never decided; it accretes one reasonable-seeming turn at a time. The detector makes the
accretion visible and forces it to be a conscious choice, not an accident.

## 1. THE GOAL ANCHOR (run once, at session open — non-skippable)
Write the session's goal in ONE sentence, phrased as the OBJECT-LEVEL outcome the human actually
wants — not the method. Pin it verbatim at the top of the working state; every later check
references THIS sentence, not a remembered paraphrase (paraphrase is how goals drift).
  - Good anchor: "produce a verified, novelty-checked result publishable in X."
  - Bad anchor (already method, not goal): "build a good protocol for producing results."
If you cannot state the goal in one object-level sentence, that is the first finding: the goal is
unclear, and clarifying it is the session's real first task. A vague anchor cannot detect drift.

## 2. THE OBJECT/META TAG (run every turn — cheap, one line)
Tag each turn exactly one of:
  - OBJECT : advanced the goal itself (produced/verified/shipped a piece of the actual outcome).
  - META   : produced scaffolding, analysis, or process ABOUT the goal (harnesses, ledgers, plans,
             audits, "improvements to the method"). Legitimate in moderation; dangerous in bulk.
  - MIXED  : both; split-tag and note which half was load-bearing.
Maintain a running count. The OBJECT:META RATIO is the detector's core statistic. A healthy
session trends toward OBJECT; a drifting one accretes META. (Reality check from the source case:
that session ran roughly 1 OBJECT turn to 11 META turns and no one noticed until asked.)

## 3. THE DRIFT ALARM (run when triggered — a forced orient, not a veto)
TRIGGER: N consecutive META turns (default N=3), OR the object:meta ratio falls below 1:4, OR a
full session has passed with zero OBJECT turns.
ON TRIGGER, STOP and state plainly to the human:
  "We have not advanced the goal [anchor sentence] in [N] turns. The recent work has been [META:
   what it was]. Is this deliberate groundwork, or drift? Options: (a) continue the meta-work with
   a stated reason and a turn-limit; (b) return to the goal now with a specific object-level action."
The alarm NEVER silently redirects and never forbids meta-work — sustained scaffolding is sometimes
correct. It forces the choice to be CONSCIOUS. A drift consciously chosen is strategy; a drift
never noticed is failure. (This is the mechanism that was missing in the source case.)

## 4. THE ONE-REAL-THING TEST (run periodically — the anti-drift antidote)
At least once every few turns, do ONE thing that touches the goal's reality directly — verify one
result, ship one piece of the actual deliverable, make one object-level decision — rather than one
more thing that organizes, plans, or improves the method. WHY: in the source case, the single turn
that verified one real result (and honestly found it "correct but classical") was worth more than
the ten meta-turns around it, precisely because it touched reality and returned a true, if
unwelcome, answer. Meta-work can run forever without ever being wrong; object-work gets graded by
the world. Prefer the thing that can be wrong.

## 5. THE HONEST LEDGER (run at session close)
Report, without spin:
  - the goal anchor (verbatim);
  - OBJECT / META / MIXED counts and the ratio;
  - what concretely advanced the GOAL this session (may be little or nothing — say so);
  - whether any drift alarm fired and how it was resolved;
  - the single most valuable OBJECT-level action for next session.
A session whose ledger shows heavy META and thin OBJECT is not a failure IF the human consciously
chose it — but the ledger states it plainly so the choice stays conscious across sessions too.

## 6. THE ANTI-GAMING CLAUSE (binds all of the above)
This detector is itself META. It must not become the drift it detects. Do not build elaborate
drift-tracking machinery; the tag is one word per turn and the ledger is five lines. If you find
yourself improving the detector instead of doing the object-work, that is drift wearing the
detector's own uniform — the alarm applies to itself. The detector earns its place only by getting
the collaboration back to the goal; if it is not doing that, cut it.

---
*The whole detector in one line: pin the goal in one sentence, tag every turn object-or-meta, and
when the method has run several turns without touching the goal, STOP and make the human choose —
because goal displacement is never decided, it just accretes, and the only cure is to make the
accretion visible.*
