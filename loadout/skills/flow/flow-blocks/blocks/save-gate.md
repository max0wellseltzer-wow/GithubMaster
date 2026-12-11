---
name: save-gate
kind: decide
does: Is the work good enough: SAVE or MERGE (pass), LOOP AGAIN (fail), or DROP (drop)?
in: goal, LANDED.md
out:
exits: pass, fail, drop
cost: 1
---
Goal: {goal}. Round {round}. Last step: {last}.

Follow the `save-gate` skill (installed as .claude/skills/save-gate, or open
{{GHM}}/loadout/skills/flow/save-gate/save-gate.base/SKILL.md). Fill its checklist with evidence per line.
SAVE or MERGE -> exit pass. LOOP AGAIN -> exit fail (say what the next round must fix). DROP -> exit drop.
Never merge here: MERGE means ready for the owner, who merges.
