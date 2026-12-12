---
name: integer-relation-lead-hunt
description: Search for integer relations between a computed constant and a basis with pk.py, and treat every hit as a lead. Use this whenever a numerical value is suspected to be a simple combination of known constants.
---

# integer-relation-lead-hunt

1. Establish how many digits of the value are certified with `pk.py digits VALUE ERROR`.
2. Run `python ../protocol-kit/scripts/pk.py relation VALUE TOL MAX` using a tolerance below the certified digits.
3. Compute the residual of each hit at higher precision.
4. Label surviving hits S2 leads that need a derivation, and do not call them identities.

Parents: computer-scientist (invariants of a tool output) x equivalence-probe (does a changed basis alter the hit) x S6 integer relations as leads

Status: Method using protocol-kit's commands; not yet tested on this project.
