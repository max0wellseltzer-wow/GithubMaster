---
name: dimensional-consistency-attack
description: Check every equation in a physics claim for dimensional consistency and for hidden dimensionless constants. Use this whenever a physics claim contains a formula with units or powers of scales.
---

# dimensional-consistency-attack

1. Copy each equation and assign dimensions to every symbol from the source's definitions only.
2. Verify both sides carry the same dimensions, and flag any added quantity of unlike dimension.
3. Flag constants set to 1 and restore them, so a hidden unit choice cannot carry the result.
4. Report which equations pass, which fail and which are undecidable for missing definitions.

Parents: theoretical-physicist (symmetry and scaling arguments) x unit-swap (converting units and spotting mismatches) x VERIFY cheapest falsifier first

Status: Method only: not yet tested on this project.
