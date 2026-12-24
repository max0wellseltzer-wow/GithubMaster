---
name: close-asks
kind: do
does: Do the asks that are not proved yet, oldest first.
in: goal, last, PROVEN.md
skill: open-steps-sweep, source-labels
cost: 5
---
Goal: {goal}. Round {round}. The proofs said: {last}.

Work the open asks in {dir}/ASKS.json, oldest first, one at a time. Work that maps to no ask is extra: leave it out, or tell the owner.
A proof may be made sharper, never looser. {dir}/PROVEN.md says which are DONE, NOT DONE or SHAM after each round.
